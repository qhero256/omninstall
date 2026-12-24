# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Android apps on Linux: without an emulator when possible, with a full Android when needed."""
import os
import re
import subprocess
import zipfile
from pathlib import Path

import formats as F
import core
from core import (DATA, DOWNLOADS, ENGINES, HOME, ICONS, LANG, T, WORK, OmninstallError, as_root, inspect_steps, Registry, Route, Step, desktop_entry, download, fetch_json, lenient, out, shutil, file_slug, slug, which)
from linux import flatpak_ready, flatpak_run, fresh_dir, swap
from system import ARCH, codename, immutable, is_musl, need, pm, session
from windows import assets_html

STARTER = "io.github.Jimbambuli.ApkStarter"
STARTER_REF = "https://jimbambuli.github.io/apk-starter/io.github.Jimbambuli.ApkStarter.flatpakref"
LUNARIA = "yui0/lunaria"


def starter_installed():
    return STARTER in out(["flatpak", "list", "--app", "--columns=application"]).split()


def starter_run(pkg=None):
    """NVIDIA's own driver takes the low memory where Android's runtime puts its heap: the app died at once («Failed
    anonymous mmap… Cannot allocate memory»). On those PCs the app runs without the GPU and GTK draws in software."""
    gpu = [] if not os.path.exists("/proc/driver/nvidia/version") else ["--nodevice=dri", "--env=GSK_RENDERER=cairo", "--env=GDK_DISABLE=gl,vulkan"]
    return ["flatpak", "run", *gpu, STARTER] + ([pkg] if pkg else [])


def starter_steps(card):
    pkg = card["extra"].get("package")

    def get_ref(ctx):
        if not starter_installed():
            ref = download(ctx, STARTER_REF, DOWNLOADS / "ApkStarter.flatpakref")
            flatpak_run(ctx, ["flatpak", "install", "--user", "-y", "--noninteractive", "--from", str(ref)])
            Registry.put("flatpak." + STARTER, name="APK Starter", kind="flatpak", ref=STARTER, launch=["flatpak", "run", STARTER])   # visible, removable

    name = card["name"]
    run = starter_run(pkg)
    app_id = "android." + (pkg or slug(name)).lower()
    made = []
    argv = ["flatpak", "run", "--file-forwarding", STARTER, "--install", "@@", card["path"], "@@"]

    def install(ctx):
        # a failed job takes the app back out of APK Starter, unless it was already there (with your data in it)
        if pkg and app_id not in Registry.all() and pkg not in out(["flatpak", "run", STARTER, "--list"], 60).split():
            ctx.undo.append(lambda: subprocess.run(["flatpak", "run", STARTER, "--remove", pkg, "--purge"], capture_output=True, timeout=120))
        if not ctx.run(argv, ok=(0, 1)) and run[2] == STARTER:
            return   # APK Starter made its menu entry through the desktop portal (with NVIDIA, Omninstall's own entry is the one that opens)
        # The app is in, but the portal refused its menu entry (on Ubuntu 24.04 and Mint 22 its icon checker cannot start
        # its sandbox): Omninstall makes the entry, with the icon APK Starter took out of the app.
        if not pkg or pkg not in out(["flatpak", "run", STARTER, "--list"], 60, check=False).split():
            raise OmninstallError("APK Starter no pudo instalar la app.", "APK Starter could not install the app.")
        icon = HOME / ".var/app" / STARTER / "data/apps" / f"{pkg}.png"
        mine = ICONS / f"{app_id}.png"
        if icon.is_file() and not icon.is_symlink() and icon.stat().st_size < 4_000_000 and icon.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n":
            mine.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(icon, mine)
            made.append(str(mine))
        made.append(str(desktop_entry(app_id, name, run, str(mine) if made else "phone", T("App de Android", "Android app"), "Utility;")))

    def done(ctx):
        Registry.put(app_id, name=name, kind="android", version=card["version"], pkg=pkg, launch=run, paths=made)
        ctx.result = {"app": app_id, "message": T(f"{name} está instalada. La tienes en tu menú y en «APK Starter».", f"{name} is installed. Find it in your menu and in «APK Starter».")}
    return [*flatpak_ready(), Step(T("Instalar la capa de Android (APK Starter)", "Install the Android layer (APK Starter)"), fn=get_ref),
            Step(T("Instalar la app (acepta el aviso para añadirla al menú)", "Install the app (accept the prompt to add it to the menu)"), argv, fn=install),
            Step(T("Añadir a «Mis apps»", "Add to «My apps»"), fn=done)]


def lunaria_why():
    if ARCH not in ("x86_64", "aarch64"):
        return T(f"No hay versión para {ARCH}.", f"There is no version for {ARCH}.")
    if is_musl():
        return T("Tu distro usa musl y esta capa pide glibc.", "Your distro uses musl and this layer needs glibc.")
    return None


def get_lunaria(ctx):
    d = ENGINES / "lunaria"
    if (d / "lunaria").exists():
        ctx.log("✓ lunaria")
        return
    try:
        rel = fetch_json(f"https://api.github.com/repos/{LUNARIA}/releases/latest", max_age=6 * 3600)
        assets = rel["assets"] or assets_html(LUNARIA, rel["tag_name"])
        a = next(a for a in assets if re.search(rf"linux-{ARCH}\.tar\.gz$", a["name"]) and a.get("digest"))
    except (KeyError, StopIteration):
        raise OmninstallError("No encuentro una descarga verificada de Lunaria.", "No verified Lunaria download was found.") from None
    f = download(ctx, a["browser_download_url"], DOWNLOADS / a["name"], a["digest"])
    d, tmp = fresh_dir(ctx, "lunaria", ENGINES)
    with open(f, "rb") as h:
        F.extract_tar(F.open_stream(h), tmp, ctx)
    from linux import flatten
    flatten(tmp)
    if not (tmp / "lunaria").exists():
        raise OmninstallError("La descarga de Lunaria ha cambiado de forma.", "Lunaria's download has changed its layout.")
    (tmp / "lunaria").chmod(0o755)
    swap(ctx, d, tmp)
    f.unlink()


def lunaria_steps(card):
    app_id = ("ios." if card["kind"] == "ipa" else "android.") + slug(card["name"]).lower()

    def keep(ctx):
        d, tmp = fresh_dir(ctx, app_id)
        f = tmp / file_slug(card["file"])
        shutil.copyfile(card["path"], f)
        swap(ctx, d, tmp, app_id)
        argv = [str(ENGINES / "lunaria/lunaria"), str(d / f.name)]
        menu = desktop_entry(app_id, card["name"], argv, "phone", categories="Game;")
        Registry.put(app_id, name=card["name"], kind="lunaria", version=card["version"], launch=argv, paths=[str(d), str(menu)])
        ctx.result = {"app": app_id, "message": T(f"{card['name']} ya está en tu menú. Ábrela para ver si es compatible.", f"{card['name']} is now in your menu. Open it to see if it is compatible.")}
    return [Step(T("Preparar la capa de juegos móviles (Lunaria)", "Prepare the mobile game layer (Lunaria)"), fn=get_lunaria), Step(T("Guardar la app y añadirla al menú", "Save the app and add it to the menu"), fn=keep)]


def lunaria_route(card, level):
    return Route("lunaria", T("Capa para juegos móviles (Lunaria)", "Mobile game layer (Lunaria)"),
                 T("Ejecuta apps y juegos de iPhone y Android con código ARM. Experimental: unos juegos funcionan y otros no.",
                   "Runs iPhone and Android apps and games with ARM code. Experimental: some games work and others do not."), level, lambda o: lunaria_steps(card), lunaria_why())


# --------------------------------------------------------------------------- Waydroid: a whole Android
def waydroid_why():
    if ARCH not in ("x86_64", "aarch64"):
        return T(f"No hay Android para {ARCH}.", f"There is no Android for {ARCH}.")
    if immutable() and not which("waydroid"):
        return T("Tu sistema es de solo lectura: instala «waydroid» como indique tu distro y vuelve.", "Your system is read-only: install «waydroid» as your distro explains and come back.")
    return None


WAYDROID_KEY, WAYDROID_LIST = "/usr/share/keyrings/waydroid.gpg", "/etc/apt/sources.list.d/waydroid.list"


def waydroid_repo():
    """Root commands for Waydroid's own repository when the distro does not ship it (Ubuntu, Mint, older Debian)."""
    code = codename()
    if pm().name != "apt" or pm().has("waydroid") or not re.fullmatch(r"[a-z]+", code):
        return []
    return [["/usr/lib/apt/apt-helper", "download-file", "https://repo.waydro.id/waydroid.gpg", WAYDROID_KEY],   # by root itself: it never passes through your folder
            ["sh", "-c", f'chmod 644 {WAYDROID_KEY} && echo "deb [signed-by={WAYDROID_KEY}] https://repo.waydro.id/ {code} main" > {WAYDROID_LIST}'], lenient(pm().t["refresh"])]


def waydroid_show():
    """Waydroid needs Wayland: on X11 it runs inside a small Wayland window (cage)."""
    return [str(HOME / ".local/bin/omninstall-android")] if session() == "x11" else ["waydroid", "show-full-ui"]


# Waydroid needs Wayland. On X11 it opens inside a Wayland window: cage when the screen allows it (DRI3), and weston,
# which draws in software, when it does not (NVIDIA's own driver announces DRI3 but gives no device: cage cannot start).
NESTED = """#!/bin/sh
# omninstall android
waydroid session stop 2>/dev/null
if command -v cage >/dev/null 2>&1 && cage -- true 2>/dev/null; then
  exec cage -- waydroid show-full-ui
fi
command -v weston >/dev/null 2>&1 || { echo "Omninstall: falta weston / weston is missing" >&2; exit 1; }
S="omninstall-android-$$"
weston --backend=x11-backend.so --use-pixman --shell=kiosk-shell.so --socket="$S" --width=1024 --height=640 &
W=$!
i=0
while [ ! -S "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/$S" ] && [ $i -lt 40 ]; do sleep 0.25; i=$((i + 1)); done
WAYLAND_DISPLAY="$S" waydroid show-full-ui
waydroid session stop 2>/dev/null
kill "$W" 2>/dev/null
"""


def waydroid_running():
    return which("waydroid") and "RUNNING" in out(["waydroid", "status"], check=False).split("Container")[0]


def waydroid_wait(ctx):
    import time
    for _ in range(150):   # the first boot of an old PC takes minutes
        ctx.check()
        if waydroid_running():
            return
        time.sleep(2)
    raise OmninstallError("Android no terminó de arrancar. Ábrelo desde el menú («Android (Omninstall)») y repite.",
                     "Android did not finish starting. Open it from the menu («Android (Omninstall)») and try again.")


def waydroid_purge_cmds(e, pkgs):
    """Root commands that take back exactly what Omninstall added for Waydroid; nothing if it was all there before."""
    cmds = []
    if "waydroid" in pkgs or e.get("images"):
        cmds.append(["sh", "-c", "systemctl disable --now waydroid-container 2>/dev/null; true"])
    if pkgs:
        cmds.append([*pm().t["remove"], *pkgs])
    if e.get("images"):
        cmds.append(["rm", "-rf", "--one-file-system", "/var/lib/waydroid"])
    if "waydroid" in pkgs or e.get("images"):   # Android leaves files of root and of its own users in your folder: they come back to you,
        cmds.append(["sh", "-c", 'd="$1"; [ -d "$d" ] && [ ! -L "$d" ] && chown -hR "$2" "$d"; true', "omninstall",   # so the Trash can be emptied
                     str(HOME / ".local/share/waydroid"), f"{os.getuid()}:{os.getgid()}"])
    if e.get("repo"):
        cmds += [["rm", "-f", WAYDROID_KEY, WAYDROID_LIST], ["sh", "-c", "apt-get update; true"]]
    return cmds


def waydroid_purge(ctx, e):
    from uninstaller import safe_to_purge
    cmds = waydroid_purge_cmds(e, safe_to_purge(e.get("pkgs", []), ctx))
    if cmds:
        ctx.run(as_root(cmds, ctx.terminal))


def waydroid_has(pkg):
    return f"packageName: {pkg}" in [x.strip() for x in out(["waydroid", "app", "list"], 60, check=False).splitlines()]


def waydroid_app_remove(ctx, pkg):
    """The app is removed from inside Android, which has to be running for it, and Omninstall checks that it is gone."""
    if not re.fullmatch(r"[A-Za-z][\w]*(\.[A-Za-z][\w]*)+", pkg or ""):
        raise OmninstallError("Nombre de app de Android no válido.", "Invalid Android app name.")
    if not which("waydroid"):
        return   # Android is gone, and the app with it
    started = not waydroid_running()
    if started:
        from core import launch
        launch(waydroid_show())
        waydroid_wait(ctx)
    try:
        ctx.run(["waydroid", "app", "remove", pkg], ok=(0, 1))
        if waydroid_has(pkg):   # Waydroid answers «Failed with code: -3» and still exits 0: Android's own pm, as root
            ctx.run(as_root([["waydroid", "shell", "--", "pm", "uninstall", pkg]], ctx.terminal))
        if waydroid_has(pkg):
            raise OmninstallError("Android no ha dejado quitar la app. Quítala desde sus Ajustes › Apps.",
                             "Android did not let the app go. Remove it from its Settings › Apps.")
    finally:
        if started:
            ctx.run(["waydroid", "session", "stop"], ok=(0, 1))


ABI = {"x86_64": ["x86_64", "x86"], "aarch64": ["arm64_v8a", "armeabi_v7a"], "armv7l": ["armeabi_v7a"]}.get(ARCH, [])
SPLIT_INSTALL = """set -e
u=$1; shift
for f in "$@"; do [ -f "$f" ] && [ ! -L "$f" ] && [ "$(stat -c %u "$f")" = "$u" ] || { echo "not a plain file of yours: $f" >&2; exit 1; }; done
total=0; for f in "$@"; do total=$((total + $(stat -c %s "$f"))); done
s=$(waydroid shell -- pm install-create -r -S "$total" | tr -dc 0-9)
i=0; for f in "$@"; do i=$((i + 1)); waydroid shell -- pm install-write -S "$(stat -c %s "$f")" "$s" "part$i.apk" - < "$f"; done
waydroid shell -- pm install-commit "$s"
"""


def split_apks(path, dest):
    """The APKs inside an .xapk/.apks/.apkm (base first, only this processor's splits), or [] for a plain .apk."""
    try:
        with zipfile.ZipFile(path) as z:
            if "AndroidManifest.xml" in z.namelist():
                return []
            names = [n for n in z.namelist() if n.lower().endswith(".apk") and not n.endswith("/")]
            if "universal.apk" in names or "standalones/universal.apk" in names:
                names = [next(n for n in names if n.endswith("universal.apk"))]
            abi = [n for n in names if re.search(r"(arm64_v8a|armeabi_v7a|x86_64|x86)(\.apk|$)", n.replace("-", "_"))]
            mine = [n for n in abi if any(a in n.replace("-", "_") for a in ABI[:1])] or [n for n in abi if any(a in n.replace("-", "_") for a in ABI)]
            if mine:
                names = [n for n in names if n not in abi or n in mine]
            names.sort(key=lambda n: (not re.search(r"(^|/)(base|base-master|universal)\.apk$", n), n))
            shutil.rmtree(dest, ignore_errors=True)
            Path(dest).mkdir(parents=True)
            names = names[:60]
            F._measure(len(names), sum(z.getinfo(n).file_size for n in names), F._budget(dest))
            res = []
            for i, n in enumerate(names):
                f = Path(dest) / f"{i:02d}-{file_slug(os.path.basename(n))}"
                with z.open(n) as a, open(f, "wb") as b:
                    shutil.copyfileobj(a, b, 1 << 20)
                res.append(f)
            return res
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError):   # damaged, or encrypted (new .apkm)
        return []


BUNDLETOOL = "google/bundletool"


def aab_steps(card):
    """An .aab (the bundle developers upload to Google Play) turned into an installable APK with Google's bundletool."""
    tmp = WORK / "aab"
    ks = ENGINES / "android-debug.keystore"   # Omninstall's own signing key, never the user's ~/.android; it goes with the last app it signed

    def convert(ctx):
        rel = fetch_json(f"https://api.github.com/repos/{BUNDLETOOL}/releases/latest", max_age=86400)
        a = next((a for a in rel.get("assets", []) if re.fullmatch(r"bundletool-all-[\d.]+\.jar", a["name"])), None)
        if not a:
            raise OmninstallError("No se encontró bundletool.", "bundletool was not found.")
        jar = WORK / "bundletool" / a["name"]   # only needed while converting: emptied after the job
        if not jar.exists():
            download(ctx, a["browser_download_url"], jar, a.get("digest"))
        if not ks.exists():
            ks.parent.mkdir(parents=True, exist_ok=True)
            ctx.run(["keytool", "-genkeypair", "-keystore", str(ks), "-storepass", "android", "-keypass", "android", "-alias", "omninstall",
                     "-dname", "CN=Omninstall", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000"])
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        ctx.run(["java", "-jar", str(jar), "build-apks", f"--bundle={card['path']}", f"--output={tmp / 'app.apks'}", "--mode=universal",
                 f"--ks={ks}", "--ks-pass=pass:android", "--ks-key-alias=omninstall", "--key-pass=pass:android"])
        apk = tmp / (slug(card["name"]) + ".apk")
        with zipfile.ZipFile(tmp / "app.apks") as z, z.open("universal.apk") as src, open(apk, "wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        job = getattr(core.CURRENT, "job", None)
        if job is not None:
            job.meta["keystore"] = str(ks)   # the registry keeps it: updates need the same signature
        inspect_steps(ctx, apk, lambda c: starter_steps(c))
    return [*need("java", "default-jre-headless", "java-latest-openjdk-headless", "jre-openjdk-headless", "openjdk21-jre-headless", "openjdk17-jre-headless"),
            Step(T("Convertirlo en .apk e instalarlo", "Turn it into an .apk and install it"), fn=convert)]


def waydroid_steps(card):
    nested = session() == "x11"
    show = waydroid_show()
    repo_cmds = [] if which("waydroid") else waydroid_repo()
    pkgs = ([] if which("waydroid") else ["waydroid"]) + [x for x in (("cage", "weston") if nested else ()) if not which(x)]
    images = not os.path.exists("/var/lib/waydroid/waydroid.cfg")
    get = pm().install(pkgs) if pkgs else None
    cmds = [*repo_cmds, *((get.root or [get.argv]) if get else []),
            *([["waydroid", "init"], ["sh", "-c", "systemctl enable --now waydroid-container 2>/dev/null || true"]] if images else [])]

    def system(ctx):
        """One password for all of it. What it adds is noted at once: «Desinstalar» takes it back even if a later step fails."""
        from uninstaller import installed_packages
        before = installed_packages()
        try:
            ctx.run(as_root(cmds, ctx.terminal))
        finally:
            old = Registry.all().get("waydroid", {})
            note = {"pkgs": sorted(set(old.get("pkgs", [])) | (installed_packages() - before)),
                    "repo": bool(old.get("repo") or repo_cmds and os.path.exists(WAYDROID_LIST)),
                    "images": bool(old.get("images") or images and os.path.exists("/var/lib/waydroid"))}
            if note["pkgs"] or note["repo"] or note["images"]:
                Registry.put("waydroid", name="Android (Waydroid)", kind="waydroid", launch=show, paths=old.get("paths", []), **note)

    def launcher(ctx):
        if nested:
            f = Path(show[0])
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(NESTED, "utf-8")
            f.chmod(0o755)
        menu = desktop_entry("android", "Android (Omninstall)", show, "phone", categories="System;")
        old = {k: v for k, v in Registry.all().get("waydroid", {}).items() if k in ("pkgs", "repo", "images")}
        Registry.put("waydroid", name="Android (Waydroid)", kind="waydroid", launch=show, paths=[str(menu)] + (show if nested else []), **old)
        if not waydroid_running():
            from core import launch
            launch(show)

    def install(ctx):
        waydroid_wait(ctx)
        parts = split_apks(card["path"], WORK / "splits")
        if len(parts) > 1:   # base + split APKs: one install session inside Android
            ctx.run(as_root([["sh", "-c", SPLIT_INSTALL, "omninstall", str(os.getuid()), *map(str, parts)]], ctx.terminal))
        else:
            ctx.run(["waydroid", "app", "install", str(parts[0]) if parts else card["path"]])
        pkg = card["extra"].get("package")
        app_id = "waydroid." + pkg.lower() if pkg else "waydroid"
        if pkg:   # its own line in «Desinstalar»: it can go without taking Android with it
            Registry.put(app_id, name=card["name"], kind="waydroid-app", version=card.get("version") or "", pkg=pkg, launch=show, paths=[])
        ctx.result = {"app": app_id, "message": T(f"{card['name']} está dentro de Android.", f"{card['name']} is inside Android.")}
    title = (T("Instalar Android: Waydroid y su sistema (1 GB, solo la primera vez)", "Install Android: Waydroid and its system (1 GB, first time only)")
             if images else T("Preparar Android", "Prepare Android"))
    return [*([Step(title, root=cmds, fn=system)] if cmds else []),
            Step(T("Arrancar Android", "Start Android"), fn=launcher), Step(T("Instalar la app", "Install the app"), fn=install)]


def routes(card):
    if card["kind"] == "aab":
        return [Route("aab", T("Convertirlo en .apk e instalarlo", "Turn it into an .apk and install it"),
                      T("Un .aab es el paquete que se sube a Google Play. Omninstall lo convierte con la herramienta oficial de Google (bundletool, usa Java).",
                        "An .aab is the bundle uploaded to Google Play. Omninstall converts it with Google's official tool (bundletool, uses Java)."), "experimental", lambda o: aab_steps(card))]
    x = card["extra"]
    flat_why = None if ARCH in ("x86_64", "aarch64") else T(f"No hay versión para {ARCH}.", f"There is no version for {ARCH}.")
    if ARCH == "aarch64" and x.get("abis") and not {"arm64-v8a", "armeabi-v7a"} & set(x["abis"]):
        flat_why = T("Esta app solo trae código para Intel.", "This app only has Intel code.")
    bundle = card["file"].lower().endswith(".apkm")
    return [Route("starter", T("Como una app más de Linux", "Like any other Linux app"),
                  T("Sin emulador ni máquina virtual: cada app en su ventana (APK Starter). La mayoría de apps funcionan; no todas.",
                    "No emulator or virtual machine: each app in its own window (APK Starter). Most apps work; not all."), "good" if bundle else "best", lambda o: starter_steps(card), flat_why),
            lunaria_route(card, "experimental"),
            Route("waydroid", T("Un Android completo (Waydroid)", "A complete Android (Waydroid)"),
                  T("El más compatible, con Android entero en una ventana. Pide contraseña y 1 GB de descarga.", "The most compatible, with a whole Android in a window. Needs a password and a 1 GB download."), "good", lambda o: waydroid_steps(card), waydroid_why())]


def uninstall(e):
    from linux import uninstall as base
    first = []
    if e["kind"] == "android" and e.get("pkg"):
        argv = ["flatpak", "run", STARTER, "--remove", e["pkg"], "--purge"]

        def drop(ctx):
            if starter_installed():   # without APK Starter, its apps are gone too
                ctx.run(argv, ok=range(256))
                if e["pkg"] in out(["flatpak", "run", STARTER, "--list"], 60, check=False).split():
                    raise OmninstallError(f"APK Starter no pudo quitar {e['name']}. Ciérrala y vuelve a intentarlo.", f"APK Starter could not remove {e['name']}. Close it and try again.")
        first = [Step(T("Quitar la app de Android", "Remove the Android app"), argv, fn=drop)]
    elif e["kind"] == "waydroid-app":
        first = [Step(T("Quitar la app de dentro de Android", "Remove the app from inside Android"), ["waydroid", "app", "remove", e["pkg"]],
                      fn=lambda ctx: waydroid_app_remove(ctx, e["pkg"]))]
    elif e["kind"] == "waydroid":
        def apps(ctx):   # the Android apps leave with Android
            for k, v in Registry.all().items():
                if v.get("kind") == "waydroid-app":
                    Registry.drop(k)
        first = [Step(T("Parar Android", "Stop Android"), ["waydroid", "session", "stop"], optional=True)]
        cmds = waydroid_purge_cmds(e, e.get("pkgs", []))
        if cmds:
            first.append(Step(T("Quitar Android del sistema: Waydroid, sus imágenes y su repositorio", "Remove Android from the system: Waydroid, its images and its repository"),
                              root=cmds, fn=lambda ctx: waydroid_purge(ctx, e)))
        first.append(Step(T("Quitar sus apps de la lista", "Remove its apps from the list"), fn=apps))
    return first + base({**e, "kind": "portable"})
