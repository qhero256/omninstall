# Copyright (C) 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""The 12 languages. Spanish and English are written in the code, T("es", "en"); the others live in ui/lang/<code>.json, with the
English sentence as the key and {0}, {1}… where the program puts something in. What is missing is said in English."""
import functools
import json
import re
from pathlib import Path

NAMES = {"es": "Español", "en": "English", "pt": "Português", "fr": "Français", "it": "Italiano", "de": "Deutsch",
         "ru": "Русский", "ar": "العربية", "hi": "हिन्दी", "ja": "日本語", "ko": "한국어", "zh": "中文"}
FOLDER = Path(__file__).resolve().parent.parent / "ui" / "lang"
MARK = re.compile(r"(?:[⚠✓✗🔒🗑▸!]\ufe0f?\s*|\s+)*")   # what a line may start with: it is not part of the sentence


def of_locale(value):
    """The language of a $LANG, or English."""
    code = re.split(r"[_.@-]", value or "")[0].lower()
    return code if code in NAMES else "en"


def bare(text):
    """(symbols it starts with, the sentence)."""
    mark = MARK.match(text)[0]
    return mark, text[len(mark):]


@functools.lru_cache(maxsize=None)
def book(lang):
    """(sentences, [(longest fixed piece, regex, translation)]), the most precise first. Without its file, a language is English."""
    try:
        msg = json.loads((FOLDER / f"{lang}.json").read_text("utf-8"))["msg"]
    except (OSError, ValueError, KeyError):
        return {}, []
    forms = []
    for en, text in msg.items():
        fixed = re.split(r"\{\d\}", en)
        if len(fixed) > 1:
            forms.append((len("".join(fixed)), max(fixed, key=len), re.compile("(.*?)".join(map(re.escape, fixed)), re.S), text))
    return msg, [f[1:] for f in sorted(forms, key=lambda f: -f[0])]


@functools.lru_cache(maxsize=4096)
def translate(text, lang):
    """An English sentence of Omninstall in another language. What the program put in stays as it is, unless it is also ours."""
    msg, forms = book(lang)
    mark, said = bare(text)
    if said in msg:
        return mark + msg[said]
    if len(said) < 4000:
        for piece, form, there in forms:
            m = piece in said and form.fullmatch(said)
            if m:
                put = [x if not x else translate(x, lang) if x[-1] in ".!?" else msg.get(x, x) for x in m.groups()]
                return mark + re.sub(r"\{(\d)\}", lambda h: put[int(h[1])], there)
    return text


def tr(x, lang):
    """A text {"es", "en"} in a language. The ones that came from outside («raw»: the summary of a store) are not ours to translate."""
    if not isinstance(x, dict):
        return str(x)
    if lang in x:
        return x[lang]
    if "parts" in x:
        sep = x["parts"][0]
        return ("" if sep == " " and lang in ("ja", "zh") else sep).join(tr(p, lang) for p in x["parts"][1:])   # they put no space between sentences
    return x["en"] if x.get("raw") or x["en"] == x["es"] else translate(x["en"], lang)


def localize(x, lang):
    """The same data, where every text also has that language."""
    if isinstance(x, dict):
        y = {k: localize(v, lang) for k, v in x.items() if k != "parts"}
        if "es" in x and "en" in x:
            y[lang] = tr(x, lang)
        return y
    return [localize(v, lang) for v in x] if isinstance(x, (list, tuple)) else x
