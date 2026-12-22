# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Anything pasted in the search box that is not a name: a GitHub repo, a link to a file, a store page, a PPA."""
import re
from urllib.parse import unquote, urlparse

import android
import apple
import formats as F
import linux
import windows
from core import (DOWNLOADS, T, OmninstallError, Route, Step, download, fetch, fetch_json, inspect_steps, file_slug, slug, tr, which)
from system import ARCH, DEB_ARCH, VALID, is_musl, pm

ARCH_WORDS = {"x86_64": r"x86[_-]?64|amd64|x64|linux64|64bit|intel", "aarch64": r"aarch64|arm64|armv8"}
OTHER_ARCH = r"(?i)(aarch64|arm64|armv7|armhf|armel|i[36]86|386|x86(?![_-]?64)|ppc64|s390x|riscv|mips|loong)" if ARCH == "x86_64" else r"(?i)(x86[_-]?64|amd64|x64|i[36]86|ppc64|s390x|riscv)"


def file_routes(card):
    fam = card["family"]
    if card["kind"] == "baddisk":    # damaged or unknown disk image: nothing can open it
        return []
    if fam == "windows":
        return windows.routes(card)
    if fam == "android":
        return android.routes(card)
    if fam == "apple":
        return apple.routes(card)
    if fam == "system":
        return windows.image_routes(card)
    return linux.routes(card)


# Ways that set up a whole system (virtual machine, Boxes, QEMU, Android, macOS layer, another distro's container):
# big downloads, a password or a machine booting. Only when the person picks them.
MACHINES = {"vm", "macvm", "boxes", "qemu", "waydroid", "darling", "box"}


def automatic(r):
    """Routes Omninstall may take without asking: never a whole system nor a manual one."""
    return not r.why and r.level != "manual" and r.id not in MACHINES


def best_route_steps(card, route_id=None):
    for r in file_routes(card):
        if (r.id == route_id and not r.why) if route_id else automatic(r):
            return r.build({})
    first = next(iter(file_routes(card)), None)
    raise OmninstallError(f"No hay forma de instalar este archivo aquí. {tr(first.why) if first and first.why else ''}",
                     f"This file cannot be installed here. {first.why['en'] if first and first.why else ''}")


def download_route(rid, title, note, level, url, name, digest=None, why=None, size=0, version=""):
    def build(o):
        def go(ctx):
            fname = file_slug(unquote(urlparse(url).path.rsplit("/", 1)[-1]), "download")
            f = download(ctx, url, DOWNLOADS / slug(name) / fname, digest)
            trusted = {"level": "verified", "text": T("Descargado del proyecto y comprobado con la huella (SHA-256) que publica GitHub.", "Downloaded from the project and checked with the fingerprint (SHA-256) GitHub publishes.")} if digest else None
            def named(card):
                if card["family"] == "linux" and card["kind"] in ("archive", "appimage", "elf") and name != unquote(urlparse(url).path.rsplit("/", 1)[-1]):
                    card = {**card, "name": name}
                return best_route_steps({**card, "version": card.get("version") or version.lstrip("vV")})
            inspect_steps(ctx, f, named, trusted)
        return [Step(T(f"Descargar {name}", f"Download {name}") if not size else T(f"Descargar {name} ({size // 1048576} MB)", f"Download {name} ({size // 1048576} MB)"), fn=go)]
    return Route(rid, title, note, level, build, why)


# --------------------------------------------------------------------------- GitHub
def release(repo):
    """Latest release assets: through the API, or the public page when the API limit is reached."""
    try:
        rel = fetch_json(f"https://api.github.com/repos/{repo}/releases/latest", max_age=3600)
        return rel["tag_name"], [a for a in rel.get("assets") or [] if a["name"] and a["browser_download_url"]] or windows.assets_html(repo, rel["tag_name"])
    except (OmninstallError, KeyError, TypeError, AttributeError):   # no answer, or not the one expected
        pass
    try:
        page = fetch(f"https://github.com/{repo}/releases/latest", max_age=3600).decode("utf-8", "replace")
        tag = re.search(rf'/{re.escape(repo)}/releases/tag/([^"?#]+)"', page)
        return (unquote(tag[1]), windows.assets_html(repo, tag[1])) if tag else (None, [])
    except OmninstallError:
        return None, []


def score_asset(name):
    """(score, family) of a release file for this PC; None if it is not for us."""
    n = name.lower()
    if re.search(r"\.(sha\d+|sig|asc|sum|md5|txt|json|yml|yaml|blockmap|zsync|pem|sbom|spdx|intoto\.jsonl)$|sha256sums|checksums|debug|symbols|dbgsym|wasm|emscripten|wasi", n):
        return None
    arch_ok = bool(re.search(ARCH_WORDS.get(ARCH, ARCH), n))
    foreign = bool(re.search(OTHER_ARCH, n)) and not arch_ok
    if n.endswith(".apk") and not re.search(r"\.(pkg|tar)", n):
        return (40 + ("universal" in n) * 5 + ("arm64" in n) * 2, "android") if not re.search(r"x86(?!_64)", n) else None
    if n.endswith((".dmg", ".pkg")) or re.search(r"(macos|darwin|osx|mac)[^a-z]", n) and not n.endswith((".exe", ".msi")):
        return (20, "apple") if n.endswith((".dmg", ".pkg", ".zip")) else None
    if n.endswith((".exe", ".msi")) or re.search(r"win(dows)?(32|64)?[^a-z]", n) and n.endswith(".zip"):
        if foreign and not re.search(r"x64|amd64|x86_64|win64", n):
            return None
        return (30 + ("setup" in n or "install" in n) * 4 + n.endswith(".msi") + (n.endswith(".zip") * -3), "windows")
    if foreign:
        return None
    s = None
    if n.endswith(".appimage"):
        s = 95 if not is_musl() else 5
    elif n.endswith(".flatpak"):
        s = 85
    elif n.endswith(".deb"):
        s = 90 if pm().name == "apt" else 60
        if not arch_ok and not n.endswith(("_all.deb", "-all.deb")) and DEB_ARCH not in n:
            s -= 30
    elif n.endswith(".rpm"):
        s = 90 if pm().native == ".rpm" else 55
        if n.endswith(".src.rpm"):
            return None
    elif re.search(r"\.pkg\.tar\.(zst|xz)$", n):
        s = 90 if pm().name == "pacman" else 50
    elif re.search(r"\.(tar\.(gz|xz|bz2|zst)|tgz|txz|zip|7z)$", n):
        if re.search(r"source|src", n):
            return None
        s = 75 if "linux" in n else 35
    elif n.endswith((".run", ".sh", ".bin")):
        s = 40
    elif not "." in n.rsplit("/", 1)[-1][-6:] and "linux" in n:
        s = 70   # a bare program
    if s is None:
        return None
    return (s + arch_ok * 6 + ("musl" in n) * (6 if is_musl() else -20), "linux")


def github_routes(repo):
    tag, assets = release(repo)
    name = repo.split("/")[1]
    scored = [(score_asset(a["name"]), a) for a in assets]
    has_win = any(f == "windows" for (_s, f), _a in ((x, a) for x, a in scored if x))
    has_linux = any(f == "linux" and re.search(r"linux|\.(appimage|deb|rpm|flatpak)$|\.pkg\.tar", a["name"].lower()) for (_s, f), a in ((x, a) for x, a in scored if x))
    # An archive that says nothing about Linux, in a project with Windows installers and no Linux files, is for Windows
    scored = [((25, "windows") if s and s[1] == "linux" and has_win and not has_linux else s, a) for s, a in scored]
    scored = sorted(((s, a) for s, a in scored if s), key=lambda x: -x[0][0])
    res, seen = [], set()
    for (score, fam), a in scored:
        if fam in seen and (fam != "linux" or len([r for r in res if r.family == "linux"]) >= 3):
            continue
        seen.add(fam)
        level = "best" if fam == "linux" and not res else "good" if fam == "linux" else "manual" if any(r.family == "linux" for r in res) else "good"
        label = {"linux": T(f"Descargar {a['name']}", f"Download {a['name']}"), "windows": T(f"Versión de Windows ({a['name']})", f"Windows version ({a['name']})"),
                 "android": T(f"Versión de Android ({a['name']})", f"Android version ({a['name']})"), "apple": T(f"Versión de Mac ({a['name']})", f"Mac version ({a['name']})")}[fam]
        r = download_route(f"asset{len(res)}", label, T(f"Última versión publicada ({tag}). Omninstall la instala de la mejor forma para tu sistema.", f"Latest published version ({tag}). Omninstall installs it the best way for your system."),
                           level, a["browser_download_url"], name, a.get("digest"), size=a.get("size") or 0, version=tag or "")
        r.family = fam
        res.append(r)

    def source(o):
        def get(ctx, dest):
            f = download(ctx, f"https://codeload.github.com/{repo}/tar.gz/{tag or 'HEAD'}", DOWNLOADS / f"{slug(name)}-src.tar.gz")
            with open(f, "rb") as h:
                F.extract_tar(F.open_stream(h), str(dest), ctx)
            linux.flatten(dest)
            f.unlink()
        return linux.build_steps({"name": name, "version": tag or "", "path": ""}, get)
    src = Route("build", T("Compilar el código fuente", "Build from source code"), T("Omninstall detecta cómo se compila y lo instala en su carpeta, sin tocar el sistema.", "Omninstall detects how it is built and installs it into its own folder, without touching the system."),
                "manual" if res else "good", source)
    src.family = "linux"
    return name, res + [src]


# --------------------------------------------------------------------------- everything else
# Other repositories may fail: that is not its fault. If it is this one that does not answer (or has nothing for this version), it goes away again.
PPA_ADD = """add-apt-repository -y "$1" || exit 1
t=$(mktemp); LC_ALL=C apt-get update 2>&1 | tee "$t"
grep -E "^(E:|W: Failed to fetch)" "$t" | grep -qF "/${1#ppa:}/"; bad=$?; rm -f "$t"
[ "$bad" -ne 0 ] || { add-apt-repository -y --remove "$1"; echo "$1 no tiene programas para tu sistema o no contesta: se ha quitado / has no programs for your system or does not answer: it was removed"; exit 1; }"""


def ppa_route(ppa):
    why = None if pm().name == "apt" and which("add-apt-repository") else T("Los PPA son solo para Ubuntu y derivadas (Mint, Pop!_OS, Zorin…).", "PPAs are only for Ubuntu and its derivatives (Mint, Pop!_OS, Zorin…).")
    return Route("ppa", T(f"Añadir el repositorio {ppa}", f"Add the repository {ppa}"), T("Después busca aquí sus programas: se actualizarán con el sistema.", "Then search its programs here: they will update with the system."), "good",
                 lambda o: [Step(T("Añadir el PPA", "Add the PPA"), root=[["/bin/sh", "-c", PPA_ADD, "sh", ppa]],
                                    shown=[["add-apt-repository", "-y", ppa], ["apt-get", "update"]])], why)


def resolve(text):
    """{'name', 'routes'} for a pasted link or id, or None when it is a plain search."""
    t = text.strip()
    m = re.fullmatch(r"ppa:([a-z0-9][\w.+-]*/[\w.+-]+)", t)
    if m:
        return t, [ppa_route(t)]
    if not re.match(r"https?://", t):
        m = re.fullmatch(r"(?:github\.com/)?([A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100})", t)
        if m and "/" in t and not t.endswith((".deb", ".rpm")) and (t.startswith("github.com/") or re.fullmatch(r"[\w-]+/[\w.-]+", t) and not re.fullmatch(r"\d", t[0])):
            return github_routes(re.sub(r"\.git$", "", m[1]))
        return None
    u = urlparse(t)
    host, parts = re.sub(r"^www\.", "", u.netloc.lower()), [p for p in u.path.split("/") if p]
    if host == "github.com" and len(parts) >= 2:
        if len(parts) >= 5 and parts[2] == "releases" and parts[3] == "download":
            return parts[-1], [download_route("direct", T(f"Descargar {parts[-1]}", f"Download {parts[-1]}"), T("Archivo publicado en GitHub.", "File published on GitHub."), "best", t, parts[1])]
        return github_routes(f"{parts[0]}/{re.sub(r'[.]git$', '', parts[1])}")
    if host == "flathub.org" and parts and VALID.match(parts[-1]) and "." in parts[-1]:
        return parts[-1], [linux.flatpak_route(parts[-1], parts[-1])]
    if host == "f-droid.org" and "packages" in parts and VALID.match(parts[-1]):
        import store
        return parts[-1], store.routes_for(["fdroid:" + parts[-1]], parts[-1])
    if host == "play.google.com":
        pkg = re.search(r"[?&]id=([\w.]+)", t)
        import store
        r = store.special_routes("aurora")
        r[0].note = T(f"Google no deja descargar apps fuera de Android. Con Aurora Store (gratis, sin cuenta) busca «{pkg[1] if pkg else ''}» y se instala.",
                      f"Google does not allow downloading apps outside Android. With Aurora Store (free, no account) search «{pkg[1] if pkg else ''}» and it installs.")
        return pkg[1] if pkg else "Google Play", r
    if host == "snapcraft.io" and parts:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", parts[-1]):   # it becomes an argument of a root command
            raise OmninstallError("Ese enlace de Snap no es válido.", "That Snap link is not valid.")
        return parts[-1], [Route("snap", T("Instalar con Snap", "Install with Snap"), T("Desde la tienda de Canonical.", "From Canonical's store."), "good",
                                 lambda o: [Step(T("Instalar", "Install"), root=[["snap", "install", parts[-1]]])], None if which("snap") else T("Este sistema no usa Snap: busca el nombre de la app aquí.", "This system does not use Snap: search the app's name here."))]
    if u.scheme == "https" and re.search(r"\.(deb|rpm|appimage|exe|msi|apk|xapk|ipa|dmg|pkg|zip|tar\.\w+|tgz|7z|flatpakref|flatpak|run|sh|jar|iso)$", u.path, re.I):
        name = unquote(parts[-1])
        return name, [download_route("direct", T(f"Descargar e instalar {name}", f"Download and install {name}"), T(f"Desde {host}. Instálalo solo si confías en esa web.", f"From {host}. Install it only if you trust that website."), "best", t, name)]
    if u.scheme == "https":
        labels = re.sub(r"^www\.", "", host).split(".")
        nice = labels[-2] if len(labels) > 1 else labels[0]
        nice = nice.capitalize() if nice.islower() else nice
        return nice, [windows.Route("web", T("Convertir esta web en una app", "Turn this website into an app"), T("Con su ventana propia y su icono en el menú.", "With its own window and menu icon."), "good",
                                    lambda o: windows.web_app("web." + slug(host).lower(), nice, t, "Network;"))]
    raise OmninstallError("Solo se aceptan enlaces https.", "Only https links are accepted.")
