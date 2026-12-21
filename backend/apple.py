"""Mac and iPhone apps on Linux. The honest order: the same app for Linux, a compatibility layer, or the real system."""
import os
import re

import formats as F
from core import (DOWNLOADS, T, WORK, OmnisError, Registry, Route, Step, desktop_entry, download, fetch_json, out, shutil, slug, which)
from linux import flatpak_install, fresh_dir, swap
from system import ARCH, need, os_release, pm
from android import lunaria_route
from windows import vm_steps, vm_why

DARLING = "darlinghq/darling"
MAC_IMAGE = "docker.io/dockurr/macos:latest"


def darling_why():
    if which("darling"):
        return None
    if ARCH != "x86_64":
        return T("Darling solo funciona en procesadores Intel o AMD.", "Darling only works on Intel or AMD processors.")
    if pm().name != "apt":
        return T("Darling solo publica paquetes para Debian, Ubuntu y Mint; en tu distro hay que compilarlo.", "Darling only publishes packages for Debian, Ubuntu and Mint; on your distro it must be built.")
    return None


def get_darling(ctx):
    from core import as_root
    if which("darling"):
        ctx.log("✓ darling")
        return
    rel = fetch_json(f"https://api.github.com/repos/{DARLING}/releases?per_page=5", max_age=6 * 3600)
    a = next((a for r in rel for a in r["assets"] if re.match(r"debs_.*\.zip$", a["name"]) and a.get("digest")), None)
    if not a:
        raise OmnisError("Darling no tiene ahora paquetes listos.", "Darling has no ready packages right now.")
    z = download(ctx, a["browser_download_url"], DOWNLOADS / a["name"], a["digest"])
    d = WORK / "darling"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    F.extract_zip(z, d, ctx)
    code = os_release().get("UBUNTU_CODENAME") or os_release().get("VERSION_CODENAME") or ""
    debs = [p for p in d.rglob("*.deb")]
    mine = [p for p in debs if code and code in str(p)] or debs
    main = [p for p in mine if re.match(r"darling_", p.name)] or [p for p in mine if p.name.startswith("darling") and "dev" not in p.name]
    if not main:
        raise OmnisError("No encuentro el paquete de Darling para tu versión.", "No Darling package was found for your version.")
    try:
        ctx.run(as_root([["apt-get", "install", "-y", *map(str, sorted(main)[:1 if len(main) > 3 else 3])]], ctx.terminal))
    finally:
        shutil.rmtree(d, ignore_errors=True)
        z.unlink()


def darling_steps(card):
    app_id = "mac." + slug(card["name"]).lower()

    def go(ctx):
        if card["kind"] == "macpkg":
            ctx.run(["darling", "shell", "installer", "-pkg", "/Volumes/SystemRoot" + card["path"], "-target", "/"])
            Registry.put(app_id, name=card["name"], kind="mac", launch=None, paths=[])
            ctx.result = {"app": app_id, "message": T("Instalado dentro de Darling. Úsalo con «darling shell».", "Installed inside Darling. Use it with «darling shell».")}
            return
        d, tmp = fresh_dir(ctx, app_id)
        F.extract_zip(card["path"], tmp, ctx) if F.zipfile.is_zipfile(card["path"]) else F.extract_7z(ctx, card["path"], tmp)
        app = next((p for p in sorted(tmp.rglob("*.app"), key=lambda p: len(p.parts)) if (p / "Contents/MacOS").is_dir()), None)
        if not app:
            shutil.rmtree(tmp, ignore_errors=True)
            raise OmnisError("Dentro no hay ninguna app de Mac (.app).", "There is no Mac app (.app) inside.")
        rel = app.relative_to(tmp)
        shutil.rmtree(swap(d, tmp), ignore_errors=True)
        exe = next(iter(sorted((d / rel / "Contents/MacOS").iterdir(), key=lambda p: (p.name.lower() != app.stem.lower(), p.name))))
        exe.chmod(0o755)
        argv = ["darling", "shell", "/Volumes/SystemRoot" + str(exe)]
        menu = desktop_entry(app_id, card["name"], argv, "application-x-executable", terminal=True)
        Registry.put(app_id, name=card["name"], kind="mac", version=card["version"], launch=argv, terminal=True, paths=[str(d), str(menu)])
        ctx.result = {"app": app_id, "message": T(f"{card['name']} está preparada. Si no abre su ventana, usa «macOS completo»: Darling aún está verde con las apps gráficas.",
                                                  f"{card['name']} is ready. If its window does not open, use «Complete macOS»: Darling is still immature with graphical apps.")}
    return [*([] if F.seven_zip() else need("7z", "7zip", "p7zip-full", "p7zip")), Step(T("Preparar la capa de macOS (Darling)", "Prepare the macOS layer (Darling)"), fn=get_darling),
            Step(T("Sacar la app y añadirla al menú", "Extract the app and add it to the menu"), fn=go)]


def mac_vm_route(card):
    return Route("macvm", T("macOS completo, dentro de Linux", "Complete macOS, inside Linux"),
                 T("Un macOS entero en un contenedor: la vía que sí ejecuta apps de Mac con ventana. Unos 40 GB. La licencia de Apple solo permite usar macOS en equipos Apple.",
                   "A whole macOS in a container: the way that does run Mac apps with windows. About 40 GB. Apple's licence only allows macOS on Apple hardware."), "good",
                 lambda o: vm_steps(card, MAC_IMAGE, "omnis-macos", 8007, "15", "macOS"), vm_why(avx2=True))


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
                                      T("Buena para herramientas de terminal; las apps con ventana casi nunca abren todavía.", "Good for terminal tools; apps with windows rarely open yet."), "experimental", lambda o: darling_steps(card), darling_why())]


__all__ = ["routes", "out"]
