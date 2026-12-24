# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""«omninstall drivers» against lspci and lsusb, on a real machine or inside a container (GitHub Actions runs it on 7 systems)."""
import json
import re
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "bin/omninstall"


def text(*cmd):
    try:
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True, timeout=120).stdout
    except FileNotFoundError:
        return ""


p = subprocess.run([sys.executable, "-B", str(APP), "drivers", "--json"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=300)
assert not p.returncode, p.stderr
v = json.loads(p.stdout)
print(v["system"], v["manager"], v["summary"], "known:", v["known"])
mine = {d["id"]: d for d in v["devices"]}
for d in v["devices"]:
    print(" ", d["status"], "|", d["type"]["en"], "|", d["name"], "|", ", ".join(f"{x['name']} {x['version']}" for x in d["drivers"]))

pci = {}
for block in re.split(r"\n(?=\S)", text("lspci", "-kD")):
    slot = block.split(" ", 1)[0]
    used = re.search(r"Kernel driver in use: (\S+)", block)
    if slot:
        pci["pci:" + slot] = used and used.group(1)


def same(name, x):   # lspci says the name of the driver; the file it lives in (its module) can have another
    module = Path("/sys/bus/pci/drivers", name, "module")
    return x["name"].replace("-", "_") in (name.replace("-", "_"), module.resolve().name if module.exists() else "")


wrong = [f"{k}: lspci says {drv}, Omninstall {[x['name'] for x in mine[k]['drivers']] if k in mine else 'nothing'}" for k, drv in pci.items()
         if k not in mine or drv and not any(same(drv, x) for x in mine[k]["drivers"]) or not drv and mine[k]["status"] == "ok" and mine[k]["drivers"]]
print(f"lspci: {len(pci)} devices, {len(wrong)} differences")
assert not wrong, "\n".join(wrong)
nameless = [d["ids"] for d in v["devices"] if re.match(r"^([0-9a-f]{4}:[0-9a-f]{4}|[0-9a-f]{8}-.*|)$", d["name"])]
assert not nameless, f"without a name: {nameless}"
print("OK")
