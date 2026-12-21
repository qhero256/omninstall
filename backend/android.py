"""Android apps on Linux: without an emulator when possible, with a full Android when needed."""
import os
import re
import zipfile
from pathlib import Path

import formats as F
import core
from core import (DATA, DOWNLOADS, ENGINES, HOME, T, WORK, OmnisError, as_root, inspect_steps, Registry, Route, Step, desktop_entry, download, fetch_json, out, shutil, slug, which)
from linux import flatpak_ready, flatpak_run, fresh_dir, swap
from system import ARCH, immutable, is_musl, need, os_release, pm, session
from windows import assets_html

STARTER = "io.github.Jimbambuli.ApkStarter"
STARTER_REF = "https://jimbambuli.github.io/apk-starter/io.github.Jimbambuli.ApkStarter.flatpakref"
LUNARIA = "yui0/lunaria"


def starter_installed():
    return STARTER in out(["flatpak", "list", "--app", "--columns=application"]).split()


def starter_steps(card):
    pkg = card["extra"].get("package")

    def get_ref(ctx):
        if not starter_installed():
            ref = download(ctx, STARTER_REF, DOWNLOADS / "ApkStarter.flatpakref")
            flatpak_run(ctx, ["flatpak", "install", "--user", "-y", "--noninteractive", "--from", str(ref)])
            Registry.put("flatpak." + STARTER, name="APK Starter", kind="flatpak", ref=STARTER, launch=["flatpak", "run", STARTER])   # visible, removable

    def done(ctx):
        # APK Starter creates its own menu entry through the desktop portal
        name = card["name"]
        run = ["flatpak", "run", STARTER] + ([pkg] if pkg else [])
        app_id = "android." + (pkg or slug(name)).lower()
        Registry.put(app_id, name=name, kind="android", version=card["version"], pkg=pkg, launch=run, paths=[])
        ctx.result = {"app": app_id, "message": T(f"{name} está instalada. La tienes en tu menú y en «APK Starter».", f"{name} is installed. Find it in your menu and in «APK Starter».")}
    return [*flatpak_ready(), Step(T("Instalar la capa de Android (APK Starter)", "Install the Android layer (APK Starter)"), fn=get_ref),
            Step(T("Instalar la app (acepta el aviso para añadirla al menú)", "Install the app (accept the prompt to add it to the menu)"),
                 ["flatpak", "run", "--file-forwarding", STARTER, "--install", "@@", card["path"], "@@"]),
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
        raise OmnisError("No encuentro una descarga verificada de Lunaria.", "No verified Lunaria download was found.") from None
    f = download(ctx, a["browser_download_url"], DOWNLOADS / a["name"], a["digest"])
    d, tmp = fresh_dir(ctx, "lunaria", ENGINES)
    with open(f, "rb") as h:
        F.extract_tar(F.open_stream(h), tmp, ctx)
    from linux import flatten
    flatten(tmp)
    if not (tmp / "lunaria").exists():
        raise OmnisError("La descarga de Lunaria ha cambiado de forma.", "Lunaria's download has changed its layout.")
    (tmp / "lunaria").chmod(0o755)
    shutil.rmtree(swap(d, tmp), ignore_errors=True)
    f.unlink()


def lunaria_steps(card):
    app_id = ("ios." if card["kind"] == "ipa" else "android.") + slug(card["name"]).lower()

    def keep(ctx):
        d, tmp = fresh_dir(ctx, app_id)
        f = tmp / slug(card["file"])
        shutil.copyfile(card["path"], f)
        shutil.rmtree(swap(d, tmp), ignore_errors=True)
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


def waydroid_repo():
    """Extra repository when the distro does not ship Waydroid (Ubuntu, Mint and Debian of older versions)."""
    code = os_release().get("UBUNTU_CODENAME") or os_release().get("VERSION_CODENAME") or ""
    if pm().name != "apt" or pm().has("waydroid") or not re.fullmatch(r"[a-z]+", code):
        return []
    key, lst = "/usr/share/keyrings/waydroid.gpg", "/etc/apt/sources.list.d/waydroid.list"
    tmp = DOWNLOADS / "waydroid.gpg"

    def get(ctx):
        download(ctx, "https://repo.waydro.id/waydroid.gpg", tmp)
    return [Step(T("Descargar la firma de Waydroid", "Download Waydroid's signature"), fn=get),
            Step(T("Añadir el repositorio oficial de Waydroid", "Add Waydroid's official repository"),
                 root=[["install", "-m", "644", str(tmp), key], ["sh", "-c", f'echo "deb [signed-by={key}] https://repo.waydro.id/ {code} main" > {lst}'], ["apt-get", "update"]])]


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
            res = []
            for i, n in enumerate(names[:60]):
                f = Path(dest) / f"{i:02d}-{slug(os.path.basename(n))}"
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
    ks = ENGINES / "android-debug.keystore"   # Omnis' own signing key, never the user's ~/.android; it goes with the last app it signed

    def convert(ctx):
        rel = fetch_json(f"https://api.github.com/repos/{BUNDLETOOL}/releases/latest", max_age=86400)
        a = next((a for a in rel.get("assets", []) if re.fullmatch(r"bundletool-all-[\d.]+\.jar", a["name"])), None)
        if not a:
            raise OmnisError("No se encontró bundletool.", "bundletool was not found.")
        jar = WORK / "bundletool" / a["name"]   # only needed while converting: emptied after the job
        if not jar.exists():
            download(ctx, a["browser_download_url"], jar, a.get("digest"))
        if not ks.exists():
            ks.parent.mkdir(parents=True, exist_ok=True)
            ctx.run(["keytool", "-genkeypair", "-keystore", str(ks), "-storepass", "android", "-keypass", "android", "-alias", "omnis",
                     "-dname", "CN=Omnis", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000"])
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        ctx.run(["java", "-jar", str(jar), "build-apks", f"--bundle={card['path']}", f"--output={tmp / 'app.apks'}", "--mode=universal",
                 f"--ks={ks}", "--ks-pass=pass:android", "--ks-key-alias=omnis", "--key-pass=pass:android"])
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
    show = [str(HOME / ".local/bin/omnis-android")] if nested else ["waydroid", "show-full-ui"]

    def launcher(ctx):
        if nested:   # Waydroid needs Wayland: on X11 it runs inside a small Wayland window
            f = Path(show[0])
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("#!/bin/sh\n# omnis android\nwaydroid session stop 2>/dev/null\nexec cage -- waydroid show-full-ui\n", "utf-8")
            f.chmod(0o755)
        menu = desktop_entry("android", "Android (Omnis)", show, "phone", categories="System;")
        Registry.put("waydroid", name="Android (Waydroid)", kind="waydroid", launch=show, paths=[str(menu)] + (show if nested else []))
        from core import launch
        launch(show)

    def install(ctx):
        import time
        for _ in range(60):
            ctx.check()
            if "RUNNING" in out(["waydroid", "status"]).split("Container")[0]:
                break
            time.sleep(2)
        else:
            raise OmnisError("Android no terminó de arrancar. Ábrelo desde el menú («Android (Omnis)») y repite.", "Android did not finish starting. Open it from the menu («Android (Omnis)») and try again.")
        parts = split_apks(card["path"], WORK / "splits")
        if len(parts) > 1:   # base + split APKs: one install session inside Android
            ctx.run(as_root([["sh", "-c", SPLIT_INSTALL, "omnis", str(os.getuid()), *map(str, parts)]], ctx.terminal))
        else:
            ctx.run(["waydroid", "app", "install", str(parts[0]) if parts else card["path"]])
        ctx.result = {"app": "waydroid", "message": T(f"{card['name']} está dentro de Android.", f"{card['name']} is inside Android.")}
    init = [] if os.path.exists("/var/lib/waydroid/waydroid.cfg") else [Step(T("Descargar Android (1 GB, solo la primera vez)", "Download Android (1 GB, first time only)"), root=[["waydroid", "init"], ["sh", "-c", "systemctl enable --now waydroid-container 2>/dev/null || true"]])]
    return [*([] if which("waydroid") else [*waydroid_repo(), pm().install(["waydroid"])]), *(need("cage") if nested else []), *init,
            Step(T("Arrancar Android", "Start Android"), fn=launcher), Step(T("Instalar la app", "Install the app"), fn=install)]


def routes(card):
    if card["kind"] == "aab":
        return [Route("aab", T("Convertirlo en .apk e instalarlo", "Turn it into an .apk and install it"),
                      T("Un .aab es el paquete que se sube a Google Play. Omnis lo convierte con la herramienta oficial de Google (bundletool, usa Java).",
                        "An .aab is the bundle uploaded to Google Play. Omnis converts it with Google's official tool (bundletool, uses Java)."), "experimental", lambda o: aab_steps(card))]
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
        first = [Step(T("Quitar la app de Android", "Remove the Android app"), ["flatpak", "run", STARTER, "--remove", e["pkg"], "--purge"], optional=True)]
    elif e["kind"] == "waydroid":
        first = [Step(T("Parar Android", "Stop Android"), ["waydroid", "session", "stop"], optional=True)]
    return first + base({**e, "kind": "portable"})
