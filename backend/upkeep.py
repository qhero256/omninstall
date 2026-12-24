# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep the PC up to date and clean, on any distro."""
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import jail
import store
from core import (CACHE, DOWNLOADS, HOME, T, WORK, Job, OmninstallError, Registry, Step, human, lenient, out, which)
from system import pm

PKG_CACHE = {"apt": "/var/cache/apt/archives", "pacman": "/var/cache/pacman/pkg", "dnf": "/var/cache/libdnf5" if os.path.isdir("/var/cache/libdnf5") else "/var/cache/dnf", "yum": "/var/cache/yum", "zypper": "/var/cache/zypp/packages",
             "apk": "/var/cache/apk", "xbps": "/var/cache/xbps"}


def size_of(path, limit=200_000):
    total, n = 0, 0
    for d, dirs, files in os.walk(path, onerror=lambda e: None):
        for f in files:
            n += 1
            if n > limit:
                return total
            try:
                total += os.lstat(os.path.join(d, f)).st_size
            except OSError:
                pass
    return total


def flatpak_updates():
    if not which("flatpak"):
        return []
    res = []
    for scope in ("--user", "--system"):
        res += [x.split("\t")[0] for x in out(["flatpak", "remote-ls", scope, "--updates", "--columns=application"], 40).splitlines() if x.strip()]
    return res


def snap_updates():
    return [x.split()[0] for x in out(["snap", "refresh", "--list"], 40).splitlines()[1:] if x.strip()] if which("snap") else []


def mine():
    """What Omninstall installed from GitHub, winget, F-Droid or Homebrew and has a newer version: nobody else looks for it."""
    def one(item):
        app_id, e = item
        try:
            now = store.latest(e["source"], e["name"])
        except Exception:   # its website is down, or that entry is odd: the others come out all the same
            return None
        return {"id": app_id, "name": e["name"], "old": e.get("version") or "", "new": now[1]} if now and now[0] != e["source"]["mark"] else None
    with ThreadPoolExecutor(8) as ex:
        return [x for x in ex.map(one, [(i, e) for i, e in Registry.all().items() if e.get("source")]) if x]


def renew_job(app_id):
    """One job for each app: a job that fails takes back all it did, and one must not take the others with it."""
    e = Registry.all().get(app_id) or {}
    if not e.get("source"):
        raise OmninstallError("Esa app ya no está en la lista.", "That app is no longer on the list.")
    way = store.again(e["source"], e["name"])
    if not way:
        raise OmninstallError(f"{e['name']} ya no se publica de la misma forma: búscala otra vez en la tienda.", f"{e['name']} is no longer published in the same way: search for it again in the store.")

    def closed(ctx):
        if e.get("prefix") and jail.alive(e["prefix"]):
            raise OmninstallError(f"Cierra {e['name']} y vuelve a intentarlo.", f"Close {e['name']} and try again.")
    job = Job(T(f"Actualizar {e['name']}", f"Update {e['name']}"), [Step(T("Comprobar que está cerrada", "Check that it is closed"), fn=closed), *way.build({"renew": True})])
    job.meta = {**{k: e[k] for k in ("description", "publisher") if e.get(k)}, "version": store.latest(e["source"], e["name"])[1]}
    return job


def updates():
    sysup, fp, sn, own = pm().updates(), flatpak_updates(), snap_updates(), mine()
    return {"system": sysup or [], "unknown": sysup is None, "flatpak": fp, "snap": sn, "apps": own, "total": len(sysup or []) + len(fp) + len(sn) + len(own), "manager": pm().name}


def update_steps():
    steps = []
    t = pm().t
    if t.get("upgrade"):
        steps.append(Step(T(f"Actualizar el sistema ({pm().name})", f"Update the system ({pm().name})"),
                          root=[*([lenient(t["refresh"])] if t.get("refresh") else []), t["upgrade"]], shown=[c for c in (t.get("refresh"), t["upgrade"]) if c], ok=pm().ok))
    if which("flatpak"):
        steps.append(Step(T("Actualizar las apps Flatpak", "Update Flatpak apps"), ["flatpak", "update", "-y", "--noninteractive"], optional=True))
    if which("snap") and out(["snap", "list"]).count("\n") > 1:
        steps.append(Step(T("Actualizar los Snaps", "Update Snaps"), root=[["snap", "refresh"]], optional=True))
    for box in sorted({e["box"] for e in Registry.all().values() if e.get("kind") == "box" and e.get("box")}):   # another distro inside: nothing of this system updates it
        steps.append(Step(T(f"Actualizar el contenedor {box}", f"Update the container {box}"), ["distrobox", "upgrade", box], optional=True))
    if not steps:
        steps.append(Step(T("Nada que actualizar", "Nothing to update"), ["true"]))
    return steps


# --------------------------------------------------------------------------- cleaning
def leftovers():
    """Data folders of Flatpak apps that are no longer installed."""
    base = HOME / ".var/app"
    if not base.is_dir() or not which("flatpak"):
        return []
    installed = set(out(["sh", "-c", "flatpak list --app --columns=application && echo ok."], 30).split())
    if "ok." not in installed:   # Flatpak did not answer: the data of every app would look left over
        return []
    return [{"path": str(p), "name": p.name, "size": human(size_of(p))} for p in sorted(base.iterdir()) if p.is_dir() and p.name not in installed]


def scan():
    items = []
    n = pm().name
    if n == "apt":
        rc = [x.split()[1] for x in out(["dpkg", "-l"]).splitlines() if x.startswith("rc ")]
        if rc:
            items.append({"id": "rc", "title": T("Restos de configuración de programas borrados", "Settings left by removed programs"), "detail": ", ".join(rc[:12]), "count": len(rc), "root": True})
        orphans = [x.split()[1] for x in out(["apt-get", "-s", "autoremove"], 30).splitlines() if x.startswith("Remv ")]
        if orphans:
            items.append({"id": "orphans", "title": T("Piezas que ya nadie usa", "Pieces nobody uses any more"), "detail": ", ".join(orphans[:12]), "count": len(orphans), "root": True})
    elif n == "pacman":
        orphans = out(["pacman", "-Qdtq"]).split()
        if orphans:
            items.append({"id": "orphans", "title": T("Piezas que ya nadie usa", "Pieces nobody uses any more"), "detail": ", ".join(orphans[:12]), "count": len(orphans), "root": True})
    elif pm().t.get("orphans"):
        items.append({"id": "orphans", "title": T("Piezas que ya nadie usa", "Pieces nobody uses any more"), "detail": T("Lo comprobará el gestor de paquetes.", "The package manager will check."), "count": None, "root": True})
    c = PKG_CACHE.get(n)
    if c and os.path.isdir(c) and pm().t.get("clean"):
        s = size_of(c)
        if s > 20_000_000:
            items.append({"id": "pkgcache", "title": T("Paquetes ya instalados que siguen descargados", "Installed packages still kept as downloads"), "detail": human(s), "bytes": s, "root": True})
    if which("flatpak"):
        from linux import flatpak_unused
        unused = flatpak_unused(None)   # «--assumeno» does not exist in Flatpak 1.14 (Mint 22): this never found anything
        if unused:
            items.append({"id": "flatpak", "title": T("Componentes de Flatpak sin usar", "Unused Flatpak components"), "detail": f"{len(unused)}", "count": len(unused), "root": False})
    own = [p for p in (DOWNLOADS, WORK, CACHE / "uploads", CACHE / "http") if p.exists()]
    s = sum(size_of(p) for p in own)
    if s > 1_000_000:
        items.append({"id": "omninstall", "title": T("Descargas temporales de Omninstall", "Omninstall temporary downloads"), "detail": human(s), "bytes": s, "root": False})
    th = HOME / ".cache/thumbnails"
    if th.is_dir():
        s = size_of(th)
        if s > 50_000_000:
            items.append({"id": "thumbs", "title": T("Miniaturas de imágenes guardadas", "Saved picture thumbnails"), "detail": human(s), "bytes": s, "root": False})
    return {"items": items, "leftovers": leftovers()}


def clean_steps(ids, paths=()):
    n, t, steps = pm().name, pm().t, []
    if "rc" in ids and n == "apt":
        steps.append(Step(T("Borrar restos de configuración", "Delete leftover settings"), root=[["sh", "-c", "dpkg -l | awk '/^rc/{print $2}' | xargs -r dpkg --purge"]]))
    if "orphans" in ids and t.get("orphans"):
        steps.append(Step(T("Quitar piezas que nadie usa", "Remove unused pieces"), root=[t["orphans"]], ok=pm().ok))
    if "pkgcache" in ids and t.get("clean"):
        steps.append(Step(T("Vaciar la caché de paquetes", "Empty the package cache"), root=[t["clean"]], ok=pm().ok))
    if "flatpak" in ids:
        steps.append(Step(T("Quitar componentes de Flatpak sin usar", "Remove unused Flatpak components"), ["flatpak", "uninstall", "--unused", "-y", "--noninteractive"], optional=True))

    def own(ctx):
        for p in (DOWNLOADS, WORK, CACHE / "uploads", CACHE / "http"):
            shutil.rmtree(p, ignore_errors=True)
    if "omninstall" in ids:
        steps.append(Step(T("Borrar descargas temporales de Omninstall", "Delete Omninstall temporary downloads"), fn=own))
    if "thumbs" in ids:
        steps.append(Step(T("Borrar miniaturas", "Delete thumbnails"), fn=lambda ctx: shutil.rmtree(HOME / ".cache/thumbnails", ignore_errors=True)))
    valid = {x["path"] for x in leftovers()}
    chosen = [p for p in paths if p in valid]   # only folders the scan found, nothing the page invents

    def old(ctx):   # a browser's passwords, saved games…: they can be taken back, as in the uninstaller
        from uninstaller import trash
        for p in chosen:
            ctx.log("🗑 " + p)
            trash(p)
    if chosen:
        steps.append(Step(T("Mandar a la Papelera los datos de apps ya desinstaladas", "Move the data of uninstalled apps to the Trash"), fn=old))
    if not steps:
        steps.append(Step(T("Nada que limpiar", "Nothing to clean"), ["true"]))
    return steps


__all__ = ["updates", "update_steps", "scan", "clean_steps", "Registry", "Path"]
