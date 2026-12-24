# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Where did this program come from, who updates it and how is it removed? On any distro."""
import os
import re
import shlex
from pathlib import Path

from core import APPS, ENGINES, HOME, WINDOWS, Registry, T, out, which
from system import pm


def crate(command):
    """The Rust package that brings this command: «rg» comes in «ripgrep», and cargo only removes it by that name."""
    try:
        text = (HOME / ".cargo/.crates.toml").read_text("utf-8", "replace")
    except OSError:
        return command
    return next((m[1] for m in re.finditer(r'(?m)^"([\w-]+) [^"]*" = \[([^\]]*)\]', text) if f'"{command}"' in m[2]), command)


def diagnose(name):
    name = name.strip()
    if not re.fullmatch(r"[\w.+@-]{1,80}", name):
        return {"found": False, "error": T("Escribe solo el nombre de un programa (por ejemplo: vlc).", "Type just a program name (for example: vlc).")}
    r = {"query": name, "found": False, "path": None, "real": None, "origin": T("Desconocido", "Unknown"), "updates": T("Nadie: a mano", "Nobody: by hand"),
         "version": "", "remove": None, "update_cmd": None, "remove_cmd": None, "data": []}
    reg = Registry.all()
    hit = next((e for e in reg.values() if name.lower() in (e["name"].lower(), e["id"].lower(), e["id"].split(".", 1)[-1].lower())), None)
    path = which(name)
    if path:
        r.update(found=True, path=path, real=os.path.realpath(path))
        real = r["real"]
        snap = path.startswith("/snap/") or real.startswith("/snap/")   # /snap/bin/firefox is a link to /usr/bin/snap: its owner is
        owner = None if snap else pm().owner(real) or pm().owner(path)   # «snapd», and removing that takes every Snap with it
        if snap:
            link = os.readlink(path) if os.path.islink(path) else ""   # an alias: npm → node.npm
            app = (name if "/" in link or not link else link).split(".")[0]
            r.update(origin=T(f"Snap: {app}", f"Snap: {app}"), updates=T("Snap, solo y en segundo plano", "Snap, by itself in the background"), remove={"kind": "snap", "ref": app}, remove_cmd=f"snap remove --purge {app}")
        elif owner:
            r.update(origin=T(f"Paquete del sistema ({pm().name}): {owner}", f"System package ({pm().name}): {owner}"), updates=T("El sistema, con sus actualizaciones", "The system, with its updates"),
                     version=pm().version(owner), remove={"kind": "native", "pkg": owner}, remove_cmd=" ".join(pm().t.get("remove", [])) + " " + owner)
        elif "/flatpak/" in real or "/exports/bin/" in path:
            app = os.path.basename(path)
            r.update(origin=T(f"Flatpak: {app}", f"Flatpak: {app}"), updates=T("Flatpak", "Flatpak"), remove={"kind": "flatpak", "ref": app}, remove_cmd=f"flatpak uninstall {app}")
        elif str(APPS) in real or str(ENGINES) in real or str(WINDOWS) in real:
            r.update(origin=T("Instalado con Omninstall", "Installed with Omninstall"), updates=T("Omninstall", "Omninstall"))
        elif "/uv/tools/" in real:
            tool = real.split("/uv/tools/")[1].split("/")[0]
            r.update(origin=T(f"Herramienta de Python (uv): {tool}", f"Python tool (uv): {tool}"), updates=T("uv tool upgrade", "uv tool upgrade"), remove_cmd=f"uv tool uninstall {tool}")
        elif "/.cargo/" in real:
            r.update(origin=T("Rust (cargo)", "Rust (cargo)"), updates=T("cargo install", "cargo install"), remove_cmd=f"cargo uninstall {crate(name)}")
        elif "/pipx/" in real or "/.local/share/pipx" in real:
            r.update(origin=T("Python (pipx)", "Python (pipx)"), updates=T("pipx upgrade", "pipx upgrade"), remove_cmd="pipx uninstall " + shlex.quote((re.search(r"/venvs/([^/]+)/", real) or ["", name])[1]))
        elif "/node_modules/" in real:
            r.update(origin=T("Node.js (npm)", "Node.js (npm)"), updates=T("npm update -g", "npm update -g"), remove_cmd="npm uninstall -g " + shlex.quote((re.search(r"/node_modules/((?:@[^/]+/)?[^/]+)/", real) or ["", name])[1]))
        elif "/go/bin/" in real:
            r.update(origin=T("Go (go install)", "Go (go install)"), remove_cmd="rm " + shlex.quote(real))
        elif "/linuxbrew/" in real or "/homebrew/" in real:
            r.update(origin=T("Homebrew", "Homebrew"), updates=T("brew upgrade", "brew upgrade"), remove_cmd=f"brew uninstall {name}")
        elif "/nix/store/" in real:
            r.update(origin=T("Nix", "Nix"), updates=T("nix profile upgrade", "nix profile upgrade"))
        elif real.lower().endswith(".appimage"):
            r.update(origin=T("AppImage suelta", "Loose AppImage"), remove_cmd="rm " + shlex.quote(real))
        elif real.startswith(("/opt/", "/usr/local/")):
            r.update(origin=T(f"Instalado a mano en {os.path.dirname(real)}", f"Installed by hand in {os.path.dirname(real)}"))
        elif real.startswith((f"{HOME}/", os.path.realpath(HOME) + "/")):   # on Fedora Silverblue /home is a link to /var/home
            r.update(origin=T("Copiado a mano en tu carpeta personal", "Copied by hand into your home folder"), remove_cmd="rm " + shlex.quote(real))
    if hit:
        r.update(found=True, origin=T(f"Instalado con Omninstall ({hit['kind']})", f"Installed with Omninstall ({hit['kind']})"), updates=T("Omninstall", "Omninstall"), remove={"kind": "omninstall", "id": hit["id"]}, version=hit.get("version", ""))
    if not r["found"] and which("flatpak"):
        for line in out(["flatpak", "list", "--app", "--columns=application,name,version"]).splitlines():
            p = line.split("\t")
            if len(p) >= 2 and (name.lower() in p[0].lower().rsplit(".", 1)[-1] or name.lower() == p[1].lower()):
                r.update(found=True, path=p[0], origin=T(f"Flatpak: {p[0]}", f"Flatpak: {p[0]}"), updates=T("Flatpak", "Flatpak"), version=p[2] if len(p) > 2 else "",
                         remove={"kind": "flatpak", "ref": p[0]}, remove_cmd=f"flatpak uninstall {p[0]}")
                break
    for d in (HOME / ".config" / name, HOME / ".local/share" / name, HOME / ".cache" / name, HOME / f".{name}"):
        if d.exists():
            r["data"].append(str(d))
    if r["remove"] and r["remove"]["kind"] == "flatpak" and (HOME / ".var/app" / r["remove"]["ref"]).exists():
        r["data"].append(str(HOME / ".var/app" / r["remove"]["ref"]))
    return r


__all__ = ["diagnose", "Path"]
