#!/usr/bin/env python3
# Copyright (C) 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Every sentence Omninstall can say, read from its own code, and what each language file lacks.

    python3 tests/idiomas.py            what each language lacks or has left over
    python3 tests/idiomas.py list       the sentences, numbered, in the order of the code

Spanish and English are written in the code: T("es", "en"). The other languages live in ui/lang/<code>.json with the English
sentence as the key; {0}, {1}… stand for what the program puts in (a name, a number, a path). The files of drivers/ carry theirs inside.
"""
import ast
import itertools
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
import i18n  # noqa: E402

SOURCES = [*(f for f in sorted((ROOT / "backend").glob("*.py")) if f.name != "i18n.py"), ROOT / "bin/omninstall"]
CALLS = {"T": 0, "OmninstallError": 0, "say": 0, "Closed": 0, "warn": 1, "fail": 1}   # where the Spanish one goes; the English one follows
TABLES = {"DANGER": ".", "DANGER_WIN": ".", "PICKS": "", "HELP": ""}   # rows that end in "es", "en", and what the program adds to them
HOLE = "\0"


def expand(node):
    """Every shape a text can take, with HOLE where the program puts something in. «a if x else b» counts twice."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.JoinedStr):
        return join([expand(v) for v in node.values])
    if isinstance(node, ast.FormattedValue):
        return expand(node.value)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return join([expand(node.left), expand(node.right)])
    if isinstance(node, ast.IfExp):
        return [*expand(node.body), *expand(node.orelse)]
    return [HOLE]


def join(options):
    return ["".join(x) for x in itertools.product(*options)]


def key(text):
    """The key of a text: without the symbol it starts with, and its holes numbered."""
    text = i18n.bare(re.sub(HOLE + "+", HOLE, text))[1]
    n = itertools.count()
    return re.sub(HOLE, lambda _: "{%d}" % next(n), text)


def says(k):
    return re.search(r"[A-Za-z]{2}", re.sub(r"\{\d\}", "", k))


def pairs(tree):
    """(line, Spanish, English) of every text of a file."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            name = n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else ""
            at = CALLS.get(name)
            if at is not None and len(n.args) >= at + 2:
                yield n.lineno, n.args[at], n.args[at + 1]
        elif isinstance(n, ast.Dict):
            d = {k.value: v for k, v in zip(n.keys, n.values) if isinstance(k, ast.Constant)}
            if "es" in d and "en" in d:
                yield n.lineno, d["es"], d["en"]
        elif isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in TABLES:
            end = TABLES[n.targets[0].id]
            for row in n.value.elts:
                yield (row.lineno, *(ast.Constant(x.value + end) for x in row.elts[-2:]))


def sentences():
    """{key: (file, line, Spanish)} of all the code, in order."""
    res = {}
    for f in SOURCES:
        found = sorted(pairs(ast.parse(f.read_text("utf-8"))), key=lambda p: p[0])
        for line, es, en in found:
            a, b = list(dict.fromkeys(expand(es))), list(dict.fromkeys(expand(en)))
            for i, text in enumerate(b):
                k = key(text)
                twin = key(a[i]) if len(a) == len(b) else key(a[0])
                if says(k) and k != twin:
                    res.setdefault(k, (f.name, line, twin))
    return res


def window(lang):
    """The texts of the window written in ui/app.js (es, en), as data."""
    js = (ROOT / "ui/app.js").read_text("utf-8")
    js = js[js.index("const S = {") + 10:js.index("\n};\n") + 2]
    parts = re.split(r'("(?:[^"\\]|\\.)*")', js)
    parts[::2] = [re.sub(r"(\w+)(?=\s*:)", r'"\1"', re.sub(r"/\*.*?\*/|//[^\n]*", "", x, flags=re.S)) for x in parts[::2]]
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", "".join(parts)))[lang]


def flat(x, at=""):
    """{place: text} of the texts of the window, whatever their shape."""
    if isinstance(x, str):
        return {at: x}
    return {k: v for i, y in (x.items() if isinstance(x, dict) else enumerate(x)) for k, v in flat(y, f"{at}/{i}").items()}


def alone():
    """{file: {language: {name: text}}} of the two files of drivers/, which travel alone and carry their 12 languages inside."""
    res = {}
    for name, quoted, is_ in (("Omninstall-Drivers-Windows.cmd", r"'(?:[^'\u2018-\u201b]|'')*'|\"[^\"$\u201c-\u201e]*\"", " = "),
                              ("Omninstall-Drivers-Mac.js", r"'(?:[^'\\\n]|\\.)*'", ": ")):
        s = (ROOT / "drivers" / name).read_text("utf-8")
        res[name] = {}
        for lang, block in re.findall(r"(?ms)^  (\w\w)(?: = @|: )\{\n(.*?)^  \},?\n", s):
            head, kinds = re.split(r"\bk(?: = @|: )\{", block)
            res[name][lang] = d = {}
            for at, part in (("", head), ("k.", kinds)):
                d.update((at + k, v) for k, v in re.findall(rf"(\w+){is_}({quoted})", part))
                left = re.sub(rf"\w+{is_}(?:{quoted})", "", part)
                if re.search(r"[^\s,;}]", left):
                    d["broken"] = left.strip()   # a quote that ends the text before its time
    return res


def faults(lang, said=None):
    """What is wrong in the file of a language: what it lacks, what is left over, and what would come out broken."""
    said, en = said or sentences(), flat(window("en"))
    book = json.loads((i18n.FOLDER / f"{lang}.json").read_text("utf-8"))
    ui, msg, res = flat(book["ui"]), book["msg"], []
    for want, have in ((en, ui), (said, msg)):
        res += [f"missing: {k}" for k in want if k not in have] + [f"left over: {k}" for k in have if k not in want]
    for k, a, b in [*((k, en[k], v) for k, v in ui.items() if k in en), *((k, k, v) for k, v in msg.items())]:
        for what, rx in (("variables", r"\{@?[\w.]+\}"), ("lines", r"\n"), ("mark", r"^(?:[#?$-]|\d+\.) |^💡|^⚠️"), ("options", r"(?<![\w-])--[a-z][a-z-]*|\[y/N\]|apt-mark unhold|apparmor_parser -R|sudo rm -r")):
            if sorted(re.findall(rx, a)) != sorted(re.findall(rx, b)):
                res.append(f"{what}: {k}")
        if k.startswith("/gd/"):   # the manual calls each thing by the name it has in the app
            res += [f"name «{msg[q]}»: {k}" for q in re.findall("«(.+?)»", a) if q in msg and msg[q] not in b]
            res += [f"arrow: {k}"] if a[:2] in ("? ", "$ ") and " → " not in b else []
        if a.strip() and not b.strip():
            res.append(f"empty: {k}")
        if re.search("[\u200b\u202a-\u202e\u2066-\u2069\ufeff]", b) or k in msg and re.search("[\u200e\u200f]-|-[a-z-]+[\u200e\u200f]", b):
            res.append(f"invisible mark: {k}")   # in the terminal it would travel with the option that someone copies
    for name, books in alone().items():
        a, b = books["en"], books.get(lang, {})
        res += [f"{name}: {k}" for k in {**a, **b} if k not in a or not b.get(k, "")[1:-1].strip()
                or sorted(re.findall(r"\{\d\}|`n", a[k])) != sorted(re.findall(r"\{\d\}|`n", b[k]))]
    return res


if __name__ == "__main__":
    all_ = sentences()
    if sys.argv[1:2] == ["list"]:
        for i, (k, (f, line, es)) in enumerate(all_.items()):
            print(f"{i}\t{f}:{line}\t{json.dumps(k, ensure_ascii=False)}\t{json.dumps(es, ensure_ascii=False)}")
    else:
        wrong = {lang: faults(lang, all_) for lang in i18n.NAMES if lang not in ("es", "en")}
        for lang, res in wrong.items():
            print(f"{lang}: {len(res) or 'complete'}", *res, sep="\n    ")
        sys.exit(any(wrong.values()))
