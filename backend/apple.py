# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Mac and iPhone apps on Linux. The honest order: the same app for Linux, a compatibility layer, or the real system."""
import os
import plistlib
import re
from pathlib import Path

import formats as F
from core import (DOWNLOADS, HOME, T, WORK, OmninstallError, Registry, Route, Step, as_root, checked, desktop_entry, download, fetch_json, out, remove_paths, shutil, slug, which)
from linux import flatpak_install, fresh_dir, swap
from system import ARCH, codename, need, pm
from android import lunaria_route
from windows import vm_steps, vm_why

DARLING = "darlinghq/darling"
PREFIX, LOWER = HOME / ".darling", Path("/usr/libexec/darling")   # Darling's writable layer of macOS, and the base its packages bring
NOISE = ("private/tmp", "private/var/tmp", "private/var/run", "private/var/log", "private/var/folders", ".init.pid", ".darlingserver.sock")
SHM_LAYERS = ["sh", "-c", 'while [ "$(grep -c " /dev/shm " /proc/self/mountinfo)" -gt 1 ] && [ -z "$(ls -A /dev/shm | grep -v "^com\\.apple\\.")" ]; '
              'do umount -l /dev/shm || break; done; true']   # a layer where other programs already keep files stays until you restart


def shm_layers():
    try:
        return sum(1 for line in open("/proc/self/mountinfo") if line.split()[4] == "/dev/shm")
    except OSError:
        return 1
MAC_IMAGE = "docker.io/dockurr/macos:latest"


def darling_why():
    if which("darling"):
        return None
    if ARCH != "x86_64":
        return T("Darling solo funciona en procesadores Intel o AMD.", "Darling only works on Intel or AMD processors.")
    if pm().name != "apt":
        return T("Darling solo publica paquetes para Debian, Ubuntu y Mint; en tu distro hay que compilarlo.", "Darling only publishes packages for Debian, Ubuntu and Mint; on your distro it must be built.")
    return None


def deb_closure(debs, top="darling"):
    """The .deb files of the zip that «top» needs: apt only looks for the rest in the distro's repositories."""
    info = {}
    for p in debs:
        f = lambda k: out(["dpkg-deb", "-f", str(p), k]).strip()
        info[f("Package")] = (p, f("Depends"))
    need_, todo = {}, [top]
    while todo:
        n = todo.pop()
        if n in info and n not in need_:
            need_[n] = info[n][0]
            todo += [re.split(r"[\s(:]", alt.strip())[0] for dep in info[n][1].split(",") for alt in dep.split("|")]
    return sorted(need_.values())


def prefix_files():
    seen = set()
    for root, dirs, files in os.walk(PREFIX):
        r = os.path.relpath(root, PREFIX)
        seen.update(os.path.normpath(os.path.join(r, n)) for n in dirs + files)
    return seen


def added(before, after):
    """What a .pkg added to macOS: new in Darling's folder and not part of its base (deleting that would hide the base)."""
    new = {p for p in after - before if not any(p == n or p.startswith(n + "/") for n in NOISE)}
    fresh = lambda p: p in new and not os.path.lexists(LOWER / p)
    return sorted(p for p in new if fresh(p) and not fresh(os.path.dirname(p)))


def get_darling(ctx):
    if which("darling"):
        ctx.log("✓ darling")
        return
    rel = fetch_json(f"https://api.github.com/repos/{DARLING}/releases?per_page=5", max_age=6 * 3600)
    a = next((a for r in rel for a in r["assets"] if re.match(r"debs_.*\.zip$", a["name"]) and a.get("digest")), None)
    if not a:
        raise OmninstallError("Darling no tiene ahora paquetes listos.", "Darling has no ready packages right now.")
    z = download(ctx, a["browser_download_url"], DOWNLOADS / a["name"], a["digest"])
    d = WORK / "darling"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    F.extract_zip(z, d, ctx)
    code = codename()
    debs = [p for p in d.rglob("*.deb")]
    mine = [p for p in debs if code and code in str(p)] or debs
    main = deb_closure(mine)
    if not main:
        raise OmninstallError("No encuentro el paquete de Darling para tu versión.", "No Darling package was found for your version.")
    from uninstaller import installed_packages
    before = installed_packages()
    try:
        ctx.run(as_root([checked(pm().t["file"], [(str(p), None) for p in main])], ctx.terminal))
    finally:
        shutil.rmtree(d, ignore_errors=True)
        z.unlink()
        new = installed_packages() - before   # noted at once: «Desinstalar» takes it back even if a later step fails
        if new:
            old = Registry.all().get("darling", {})
            Registry.put("darling", name="macOS (Darling)", kind="darling", launch=["darling", "shell"], terminal=True, paths=[],
                         pkgs=sorted(set(old.get("pkgs", [])) | new))


def mac_program(app):
    """The program a .app opens: its Info.plist says which. By its name alone, «Sublime Text» opened its crash_handler."""
    try:
        with open(app / "Contents/Info.plist", "rb") as f:
            said = str(plistlib.load(f).get("CFBundleExecutable") or "")
    except Exception:   # missing or damaged (plistlib raises whatever the XML reader finds)
        said = ""
    files = [p for p in (app / "Contents/MacOS").iterdir() if p.is_file() and app.resolve() in p.resolve().parents]
    if not files:
        raise OmninstallError("Dentro no hay ninguna app de Mac (.app).", "There is no Mac app (.app) inside.")
    return min(files, key=lambda p: (p.name != said, p.name.lower() != app.stem.lower(), p.name))


def darling_steps(card):
    app_id = "mac." + slug(card["name"]).lower()

    def go(ctx):
        if card["kind"] == "macpkg":
            box = "/private/tmp/omninstall-install.pkg"   # Darling has its own /dev/shm and may not see the file: it is sent in
            ctx.run(["darling", "shell", "true"])   # the first time, this is what creates its folder: that is macOS, not part of the app
            before = prefix_files()

            def back():   # failed or cancelled: macOS is shut down (its installer may still be going) and half an install leaves nothing
                ctx.run(["darling", "shutdown"], ok=range(256))
                drop_from_prefix(ctx, [*added(before, prefix_files()), box.lstrip("/")])
            ctx.undo.append(back)
            ctx.run(["darling", "shell", "sh", "-c", f"cat > {box}"], stdin=card["path"])
            ctx.run(["darling", "shell", "installer", "-pkg", box, "-target", "/"])
            ctx.run(["darling", "shell", "rm", "-f", box], ok=(0, 1))
            Registry.put(app_id, name=card["name"], kind="mac", launch=["darling", "shell"], terminal=True, paths=[],
                         darling=sorted({*Registry.all().get(app_id, {}).get("darling", []), *added(before, prefix_files())}))   # installed again: what it already had is still its own
            ctx.result = {"app": app_id, "message": T("Instalado dentro de Darling. Úsalo con «darling shell».", "Installed inside Darling. Use it with «darling shell».")}
            return
        d, tmp = fresh_dir(ctx, app_id)
        F.extract_zip(card["path"], tmp, ctx) if F.zipfile.is_zipfile(card["path"]) else F.extract_7z(ctx, card["path"], tmp)
        app = next((p for p in sorted(tmp.rglob("*.app"), key=lambda p: len(p.parts)) if (p / "Contents/MacOS").is_dir()), None)
        if not app:
            raise OmninstallError("Dentro no hay ninguna app de Mac (.app).", "There is no Mac app (.app) inside.")
        rel = app.relative_to(tmp)
        swap(ctx, d, tmp, app_id)
        exe = mac_program(d / rel)
        exe.chmod(0o755)
        argv = ["darling", "shell", "/Volumes/SystemRoot" + str(exe)]
        menu = desktop_entry(app_id, card["name"], argv, "application-x-executable", terminal=True)
        Registry.put(app_id, name=card["name"], kind="mac", version=card["version"], launch=argv, terminal=True, paths=[str(d), str(menu)])
        ctx.result = {"app": app_id, "message": T(f"{card['name']} está preparada. Si no abre su ventana, usa «macOS completo»: Darling aún está verde con las apps gráficas.",
                                                  f"{card['name']} is ready. If its window does not open, use «Complete macOS»: Darling is still immature with graphical apps.")}
    return [*([] if F.seven_zip() else need("7z", "7zip", "p7zip-full", "p7zip")), Step(T("Preparar la capa de macOS (Darling)", "Prepare the macOS layer (Darling)"), fn=get_darling),
            Step(T("Sacar la app y añadirla al menú", "Extract the app and add it to the menu"), fn=go)]


def drop_from_prefix(ctx, files):
    """Darling is shut down, so its folder can be changed: only what the .pkg added goes."""
    for f in files:
        p = Path(os.path.abspath(PREFIX / f))
        if PREFIX not in p.parents or not os.path.lexists(p):
            continue
        ctx.log(f"🗑 {p}")
        shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()


def darling_root_cmds(pkgs):
    """Root commands: its packages, its overlay work folder, your macOS folder back to you, and the /dev/shm it left on top."""
    return [[*pm().t["remove"], *pkgs], ["rm", "-rf", "--one-file-system", "--", str(HOME / ".darling.workdir")],
            ["sh", "-c", 'd="$1"; [ -d "$d" ] && [ ! -L "$d" ] && chown -hR "$2" "$d"; true', "omninstall", str(PREFIX), f"{os.getuid()}:{os.getgid()}"],
            SHM_LAYERS]


def uninstall(e):
    """Darling leaves with its packages (only those nothing else needs), its macOS folder (to the Trash) and the Mac apps in it."""
    from linux import uninstall as base
    shut = Step(T("Cerrar macOS", "Shut macOS down"), ["darling", "shutdown"], optional=True)
    if e["kind"] == "mac":
        return [shut, Step(T("Quitarla de macOS", "Remove it from macOS"), fn=lambda ctx: drop_from_prefix(ctx, e.get("darling", [])))] + base({**e, "kind": "portable"})

    def purge(ctx):
        from uninstaller import safe_to_purge
        pkgs = safe_to_purge(e.get("pkgs", []), ctx)
        if pkgs:
            ctx.run(as_root(darling_root_cmds(pkgs), ctx.terminal))

    def apps(ctx):
        from uninstaller import trash
        for k, v in Registry.all().items():
            if v.get("kind") == "mac":
                remove_paths(ctx, v.get("paths", []))
                Registry.drop(k)
        if e.get("pkgs") and PREFIX.is_dir() and not PREFIX.is_symlink():
            ctx.log(f"🗑 {PREFIX}")
            trash(PREFIX)
    steps = [shut]
    if e.get("pkgs"):
        steps.append(Step(T("Quitar Darling del sistema", "Remove Darling from the system"), root=darling_root_cmds(e["pkgs"]), fn=purge))
    def note(ctx):
        if shm_layers() > 1:
            ctx.notes.append(T("Reinicia el PC cuando puedas: Darling dejó tapada la /dev/shm de Linux y hay programas usándola.",
                               "Restart the PC when you can: Darling left Linux's /dev/shm covered and programs are using it."))
            ctx.log("! /dev/shm")
    return (steps + [Step(T("Quitar sus apps de Mac y su carpeta", "Remove its Mac apps and its folder"), fn=apps)] + base({**e, "kind": "portable"})
            + [Step(T("Comprobar /dev/shm", "Check /dev/shm"), fn=note)])


def mac_vm_route(card):
    return Route("macvm", T("macOS completo, dentro de Linux", "Complete macOS, inside Linux"),
                 T("Un macOS entero en un contenedor: la vía que sí ejecuta apps de Mac con ventana. Unos 40 GB. La licencia de Apple solo permite usar macOS en equipos Apple.",
                   "A whole macOS in a container: the way that does run Mac apps with windows. About 40 GB. Apple's licence only allows macOS on Apple hardware."), "good",
                 lambda o: vm_steps(card, MAC_IMAGE, "omninstall-macos", 8007, "15", "macOS"), vm_why(avx2=True))


def iphone_route(card):
    return Route("iphone", T("Instalarla en tu iPhone desde Linux", "Install it on your iPhone from Linux"),
                 T("Conecta el iPhone por cable y elige el archivo en Impactor. Usa tu cuenta de Apple; con cuenta gratis dura 7 días.",
                   "Plug the iPhone in and pick the file in Impactor. It uses your Apple account; with a free account it lasts 7 days."), "good",
                 lambda o: [*flatpak_install("dev.khcrysalis.PlumeImpactor", "Impactor"), Step(T("Abrir Impactor", "Open Impactor"), fn=lambda ctx: _open_impactor(ctx, card))])


def _open_impactor(ctx, card):
    from core import launch
    launch(["flatpak", "run", f"--filesystem={os.path.dirname(card['path'])}:ro", "dev.khcrysalis.PlumeImpactor"])
    ctx.result = {"app": "flatpak.dev.khcrysalis.PlumeImpactor", "message": T(f"Impactor está abierto. Elige {card['path']}", f"Impactor is open. Choose {card['path']}")}


def routes(card):
    if card["kind"] == "ipa":
        return [lunaria_route(card, "experimental"), iphone_route(card)]
    return [mac_vm_route(card), Route("darling", T("Capa de macOS (Darling)", "macOS layer (Darling)"),
                                      T("Buena para herramientas de terminal; las apps con ventana casi nunca abren todavía. Cada vez que arranca, Darling tapa la /dev/shm de Linux hasta que reinicias; Omninstall la deja como estaba al quitar Darling.", "Good for terminal tools; apps with windows rarely open yet. Each time it starts, Darling covers Linux's /dev/shm until you restart; Omninstall restores it when removing Darling."), "experimental", lambda o: darling_steps(card), darling_why())]


__all__ = ["routes", "out"]
