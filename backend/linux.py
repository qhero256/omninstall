# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Linux packages of any distro on any distro: native, portable (no root), Flatpak or a container."""
import base64
import configparser
import ctypes.util
import json
import os
import re
import shlex
import shutil
import stat
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

import formats as F
import jail
from core import (RUN, aside, joined, leave_own, as_root, APPS, BIN, CACHES, DATA, HOME, ICONS, MENU, OLD, SHARE, T, WORK, OmninstallError, Registry, Route, Step, checked, desktop_entry, fetch_json, out, refresh_menu, remove_paths, file_slug, slug, tr, which)
from system import ARCH, VALID, box_on, dep, immutable, is_musl, need, pm

FONTS = SHARE / "fonts/omninstall"
FLATHUB = "https://dl.flathub.org/repo/flathub.flatpakrepo"
BOXES = {"deb": ("omninstall-ubuntu", "quay.io/toolbx/ubuntu-toolbox:24.04", "apt-get update && apt-get install -y"),
         "rpm": ("omninstall-fedora", "registry.fedoraproject.org/fedora-toolbox:latest", "dnf install -y"),
         "archpkg": ("omninstall-arch", "quay.io/toolbx/arch-toolbox:latest", "pacman -Sy --noconfirm && pacman -U --noconfirm")}
TERMINALS = (("x-terminal-emulator", "-e"), ("gnome-terminal", "--"), ("ptyxis", "--"), ("kgx", "--"), ("konsole", "-e"), ("xfce4-terminal", "-x"), ("mate-terminal", "-x"),
             ("lxterminal", "-e"), ("tilix", "-e"), ("alacritty", "-e"), ("kitty", ""), ("foot", ""), ("wezterm", "start"), ("xterm", "-e"))


# --------------------------------------------------------------------------- Flatpak
def flatpak_ready():
    """Steps to have Flatpak and Flathub in the user's space (no root once Flatpak exists)."""
    steps = need("flatpak", "sys-apps/flatpak" if pm().name == "emerge" else "flatpak")
    if steps or "flathub" not in out(["flatpak", "remotes", "--user", "--columns=name"]):
        steps.append(Step(T("Conectar con Flathub", "Connect to Flathub"), ["flatpak", "remote-add", "--user", "--if-not-exists", "flathub", FLATHUB]))
    return steps


# Runtimes (GNOME Platform, GL, codecs…) that came along with an app Omninstall installed: they leave with the last app that
# uses them. Those the person already had are never in this list, so they are never touched.
BROUGHT = DATA / "flatpak-runtimes.json"
TOOLS = DATA / "container-tools.json"   # the same, for the system packages that containers need
# Containers or images made with «sudo podman»: only root can see them, so it looks before removing anything
ROOT_UNUSED = ["sh", "-c", "! grep -qs '\"id\"' /var/lib/containers/storage/*-containers/containers.json /var/lib/containers/storage/*-images/images.json"]


def user_runtimes():
    return set(out(["flatpak", "list", "--user", "--runtime", "--columns=ref"], 30, check=False).split()) if which("flatpak") else set()


def brought(refs=None, file=None):
    f = file or BROUGHT
    if refs is None:
        try:
            return set(json.loads(f.read_text()))
        except (OSError, ValueError, TypeError):
            return set()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(sorted(refs)))
    return set(refs)


def flatpak_unused(scope="--user"):
    """What Flatpak would remove as unused, as (id, branch). Flatpak 1.14 has no --assumeno: it is asked and told «n»."""
    if not which("flatpak"):
        return set()
    try:
        p = subprocess.run(["flatpak", "uninstall", *([scope] if scope else []), "--unused"], input="n\nn\n", capture_output=True,
                           text=True, timeout=60, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return set()
    return {m.groups() for m in re.finditer(r"^\s*\d+\.\s+([\w.-]+)\s+(\S+)\s+\S+\s*$", p.stdout, re.M)}


def flatpak_run(ctx, argv):
    """flatpak install, noting the runtimes it brings. If the job fails, they go back out."""
    before = user_runtimes()
    ctx.undo.append(lambda: drop_unused_runtimes(ctx))
    try:
        ctx.run(argv)
    finally:
        new = user_runtimes() - before
        if new:
            brought(brought() | new)


def flatpak_get(title, argv):
    return Step(title, argv, fn=lambda ctx: flatpak_run(ctx, argv))   # argv only shows the command in the preview


DOCS = ["gdbus", "call", "--session", "--dest", "org.freedesktop.portal.Documents", "--object-path", "/org/freedesktop/portal/documents", "--method"]


def drop_documents(ctx, ref):
    """Files handed to a Flatpak app stay granted to it in the document portal after it is gone: those grants go too."""
    app = ref.split("/")[1] if ref.count("/") >= 2 else ref
    if not VALID.match(app):
        return
    for line in out(["flatpak", "documents", "--columns=id,application"]).splitlines():
        doc = (line.split() or [""])[0]
        if not re.fullmatch(r"[0-9a-f]{6,16}", doc) or app not in line:
            continue
        info = out([*DOCS, "org.freedesktop.portal.Documents.Info", doc])
        apps = re.findall(r"'([^']+)': \[", info[info.rfind("{"):])   # after the path, which may contain anything
        if apps == [app]:
            ctx.run([*DOCS, "org.freedesktop.portal.Documents.Delete", doc], ok=(0, 1))   # «document-unexport --doc-id» wants a file in Flatpak 1.14
        elif app in apps:   # shared with another app: only this one loses it
            ctx.run([*DOCS, "org.freedesktop.portal.Documents.RevokePermissions", doc, app, "['read', 'write', 'grant-permissions', 'delete']"], ok=(0, 1))


def drop_unused_runtimes(ctx):
    """Remove the runtimes Omninstall brought that no app uses any more (never the person's own)."""
    mine = brought()
    if not mine:
        return
    unused = flatpak_unused()
    for ref in sorted(mine):
        if tuple(ref.split("/")[0::2]) in unused and ref in user_runtimes():   # a related one may have left with another
            ctx.run(["flatpak", "uninstall", "--user", "-y", "--noninteractive", ref], ok=(0, 1))
    brought(mine & user_runtimes())


def flatpak_install(app_id, name=None):
    if not VALID.match(app_id):
        raise OmninstallError("Identificador de Flatpak no válido.", "Invalid Flatpak id.")

    def done(ctx):
        Registry.put("flatpak." + app_id, name=name or app_id, kind="flatpak", ref=app_id, launch=["flatpak", "run", app_id])
        ctx.result = {"app": "flatpak." + app_id, "message": T(f"{name or app_id} ya está en tu menú.", f"{name or app_id} is now in your menu.")}
    return [*flatpak_ready(), flatpak_get(T(f"Instalar {name or app_id}", f"Install {name or app_id}"), ["flatpak", "install", "--user", "-y", "--noninteractive", "flathub", app_id]),
            Step(T("Añadir a «Mis apps»", "Add to «My apps»"), fn=done)]


def no_flatpak(app_id):
    """Why Flathub has nothing for this PC, or None. Many apps (Bottles, Steam) are only made for Intel and AMD."""
    if ARCH not in ("x86_64", "aarch64"):
        return T(f"Flathub no tiene apps para {ARCH}.", f"Flathub has no apps for {ARCH}.")
    if ARCH != "x86_64":
        try:
            arches = fetch_json(f"https://flathub.org/api/v2/summary/{app_id}", max_age=86400, timeout=8).get("arches")
        except (OmninstallError, AttributeError):   # no answer: Flatpak itself will say
            return None
        if arches and ARCH not in arches:
            return T(f"Su autor no la publica para procesadores {ARCH}.", f"Its author does not publish it for {ARCH} processors.")
    return None


def flatpak_route(app_id, name, verified=False, level="best"):
    return Route("flatpak", T("Flatpak de Flathub", "Flatpak from Flathub"),
                 T("Funciona en todas las distros, aislada del sistema y se actualiza sola.", "Works on every distro, isolated from the system, and updates itself."),
                 level, lambda o: flatpak_install(app_id, name), no_flatpak(app_id))


# --------------------------------------------------------------------------- Snap
SNAPD = Path("/var/lib/snapd")


SNAP = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")   # it becomes an argument of a root command


def snap_route(snap, title, level="good"):
    if not SNAP.fullmatch(snap):
        raise OmninstallError("Ese nombre de Snap no es válido.", "That Snap name is not valid.")
    return Route("snap", T("Instalar con Snap", "Install with Snap"), T("Desde la tienda de Canonical.", "From Canonical's store."), level,
                 lambda o: [Step(T("Instalar", "Install"), root=[["snap", "install", snap]]), snap_register(snap, title)],
                 None if which("snap") else T("Este sistema no usa Snap: busca el nombre de la app aquí.", "This system does not use Snap: search the app's name here."))


def snap_register(name, title):
    """A Snap in «My apps». `name` None: it came in a file."""
    def fn(ctx):
        snap = name
        if not snap:   # snapd keeps its own copy, «name_x1.snap»: the newest one is this
            mine = sorted((SNAPD / "snaps").glob("*_x*.snap"), key=lambda p: p.stat().st_mtime)
            snap = mine[-1].name.rsplit("_", 1)[0] if mine else ""
        if not VALID.match(snap):
            return
        app = next((f.stem.split("_", 1)[1] for f in sorted((SNAPD / "desktop/applications").glob(snap + "_*.desktop"))), None)
        Registry.put("snap." + snap, name=title or snap, kind="snap", snap=snap, launch=["snap", "run", snap if app == snap else f"{snap}.{app}"] if app else None)
        ctx.result = {"app": "snap." + snap, "message": T(f"{title or snap} ya está en tu menú.", f"{title or snap} is now in your menu.")}
    return Step(T("Añadir a «Mis apps»", "Add to «My apps»"), fn=fn)


# --------------------------------------------------------------------------- native package manager
def native_register(pkg, name, desktop=None, file=False):
    """file: it was a file, not a package of a repository: the system will not look for its next version."""
    def fn(ctx):
        entry = desktop or next((x for x in _pkg_files(pkg) if x.endswith(".desktop") and "/applications/" in x), None)
        launch_cmd = desktop_argv(entry) if entry else None
        Registry.put("native." + pkg, name=name or pkg, kind="native", pkg=pkg, launch=launch_cmd, source=ctx.source if file else None)
        ctx.result = {"app": "native." + pkg, "message": T(f"{name or pkg} está instalado.", f"{name or pkg} is installed.")}
    return Step(T("Añadir a «Mis apps»", "Add to «My apps»"), fn=fn)


def _pkg_files(pkg):
    q = {"apt": ["dpkg", "-L", pkg], "pacman": ["pacman", "-Qql", pkg], "apk": ["apk", "info", "-qL", pkg], "xbps": ["xbps-query", "-f", pkg]}.get(pm().name, ["rpm", "-ql", pkg])
    return ["/" + x.strip().lstrip("/") for x in out(q).splitlines()]


def desktop_argv(path):
    """Exec= of a .desktop file without its field codes."""
    d = F.keyfile(path, "Desktop Entry")
    try:
        return None if d.get("NoDisplay", "").lower() == "true" else [a for a in shlex.split(d.get("Exec", "").replace("%%", "%")) if not re.fullmatch(r"%[a-zA-Z]", a)] or None
    except ValueError:
        return None


def native_route(pkg, name=None, level="good"):
    note = T("Del repositorio oficial de tu distro; se actualiza con el sistema.", "From your distro's official repository; it updates with the system.")
    if immutable() and pm().name != "nix":
        level, note = "manual", T("Tu sistema es de solo lectura: quedará listo tras reiniciar.", "Your system is read-only: it will be ready after a restart.")
    return Route("native", T(f"Paquete de {pm().name}", f"{pm().name} package"), note, level, lambda o: [pm().install([pkg]), native_register(pkg, name)])


# --------------------------------------------------------------------------- portable apps
SKIP_EXE = re.compile(r"(?i)(unins|uninstall|crashpad|crash_?handler|crashreport|chrome-sandbox|chrome_sandbox|updater?$|helper|ffmpeg|ffprobe|\.so(\.|$)|\.dll$|\.(png|svg|txt|json|html|desktop)$|7za?$|xdg-|install\.sh$)")


def find_main(root, hint):
    """The program to open inside an unpacked folder."""
    root, best = Path(root), None
    key = re.sub(r"[^a-z0-9]", "", hint.lower())
    for d, dirs, files in os.walk(root):
        rel = Path(d).relative_to(root)
        dirs[:] = [x for x in dirs if x not in ("node_modules", "share", "doc", "docs", "include", "locales", "resources", "site-packages")]
        if len(rel.parts) > 5:
            dirs[:] = []
        for n in files:
            p = Path(d) / n
            if SKIP_EXE.search(n) or p.is_symlink() and not p.exists():
                continue
            st = p.stat()
            with open(p, "rb") as f:
                head = f.read(4)
            elf = head == b"\x7fELF"
            if not elf and head[:2] != b"#!":
                continue
            if elf and (F.elf_info(p) or {}).get("arch") not in (ARCH, "i386" if ARCH == "x86_64" else ARCH):
                continue
            stem = re.sub(r"[^a-z0-9]", "", re.sub(r"\.(sh|bin|AppRun|x86_64|x86|run)$", "", n).lower())
            score = (6 if stem and stem == key else 3 if stem and key and (stem in key or key in stem) else 0) + (2 if st.st_mode & 0o111 else 0) + (3 if n == "AppRun" else 0)
            score += (2 if d.endswith("bin") else 0) + (2 if elf else 1) - len(rel.parts) * 0.7 + min(st.st_size / 5e7, 1.5)
            if best is None or score > best[0]:
                best = (score, p)
    return best[1] if best else None


def find_icon(root, names):
    """Best icon among the unpacked files: svg, then the largest png."""
    best, top = None, os.path.realpath(root) + os.sep
    names = [n.lower() for n in names if n]
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ("node_modules", "locales")]
        for n in files:
            stem, _, ext = n.rpartition(".")
            if ext not in ("svg", "png", "xpm") and n != ".DirIcon":
                continue
            p = os.path.realpath(os.path.join(d, n))   # icons are often links: only real files inside the app count
            if not p.startswith(top) or not os.path.isfile(p):
                continue
            m = re.search(r"/(\d+)x\d+/", p)
            score = (100 if stem.lower() in names else 40 if any(stem.lower().startswith(x[:8]) for x in names) else 0) + (20 if ext == "svg" else 0) + min(int(m[1]) if m else 0, 512) / 30
            score += min(os.path.getsize(p), 100_000) / 50_000 - (30 if "symbolic" in p else 0)
            if best is None or score > best[0]:
                best = (score, p)
    return best[1] if best and best[0] > 1 else None


def keep_icon(app_id, src):
    if not src or not os.path.isfile(src):
        return None
    ICONS.mkdir(parents=True, exist_ok=True)
    ext = os.path.splitext(src)[1]
    if not ext:
        with open(src, "rb") as f:
            ext = ".png" if f.read(4) == b"\x89PNG" else ".svg"
    dst = ICONS / f"{slug(app_id)}{ext}"
    shutil.copyfile(src, dst)
    return str(dst)


def wrapper(root, target, app_id):
    """A tiny launcher that lets the program find its own libraries and data."""
    libs = [str(p) for p in (root / "usr/lib", root / "usr/lib64", root / "lib", root / "lib64") if p.is_dir()]
    libs += [str(p) for p in (root / "usr/lib").glob("*-linux-gnu*")] if (root / "usr/lib").is_dir() else []
    q = "'" + str(target).replace("'", "'\\''") + "'"
    run = root / ".omninstall-run"
    lines = ["#!/bin/sh", "# omninstall " + app_id]
    if libs:
        lines.append("export LD_LIBRARY_PATH='" + ":".join(libs).replace("'", "'\\''") + "'${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}")
    if (root / "usr/share").is_dir():
        lines.append("export XDG_DATA_DIRS='" + str(root / "usr/share").replace("'", "'\\''") + "':${XDG_DATA_DIRS:-/usr/local/share:/usr/share}")
    lines.append(f"exec {q} \"$@\"")
    run.write_text("\n".join(lines) + "\n", "utf-8", "surrogateescape")
    run.chmod(0o755)
    return run


def system_libs(b64):
    """Library names the system already has, for 64- or 32-bit programs."""
    names = set()
    text = out(["ldconfig", "-p"], 15, check=False) if which("ldconfig") else ""
    if not text and Path("/sbin/ldconfig").exists():
        text = out(["/sbin/ldconfig", "-p"], 15, check=False)
    for m in re.finditer(r"^\s*(\S+) \(([^)]*)\)", text, re.M):
        if ("64" in m.group(2)) == b64:
            names.add(m.group(1))
    if not names:   # musl, NixOS…: look at the usual folders
        for d in ("/lib", "/usr/lib", "/lib64", "/usr/lib64", "/usr/local/lib", f"/usr/lib/{ARCH}-linux-gnu", f"/lib/{ARCH}-linux-gnu"):
            try:
                names.update(os.listdir(d))
            except OSError:
                pass
    return names


def missing_libs(root, binary):
    """Libraries the program (or a library it brings) needs and nobody provides. Read from the ELF files,
    never by running them."""
    info = F.elf_needed(binary)
    if not info:
        return []
    bundled = [p for p in Path(root).rglob("*.so*") if p.is_file()][:300]
    have = {p.name for p in bundled} | system_libs(info["64"])
    want = set(info["needed"])
    for lib in bundled:
        want.update((F.elf_needed(lib) or {}).get("needed", []))
    loader = re.compile(r"^(ld-linux|ld64|libc\.so|libm\.so|libdl\.so|libpthread\.so|librt\.so)")
    return sorted(n for n in want - have if not loader.match(n))


def is_gui(path):
    """Does the program open windows? Decided by the libraries it names."""
    with open(path, "rb") as f:
        head = f.read(4)
        if head[:2] == b"#!":
            return True
        data = head + f.read(80_000_000)
    return re.search(rb"libX11|libxcb|libwayland|libgtk|libQt|libSDL|libGL|libEGL|glfw|libwebkit|libxkbcommon|appimage", data) is not None


def integrate(ctx, app_id, name, root, hint, version="", comment="", main=None):
    """Menu entry, command and icon for an app unpacked in root. main: its program, when it is known."""
    root = Path(root)
    entries = [p for p in list(root.glob("usr/share/applications/*.desktop")) + list(root.glob("*.desktop")) + list(root.glob("*/*.desktop")) + list(root.glob("*/share/applications/*.desktop"))
               if desktop_argv(p)]
    target, icon_name, wm, cats, args, console, mime = None, None, None, "Utility;", [], False, None
    if entries:
        entries.sort(key=lambda p: (slug(hint).lower() not in p.name.lower(), len(p.name)))
        c = configparser.RawConfigParser(strict=False, delimiters=("=",), interpolation=None)
        c.optionxform = str
        c.read_string(entries[0].read_text("utf-8", "replace"))
        get = lambda k, d="": c.get("Desktop Entry", k, fallback=d)   # noqa: E731
        name, icon_name, wm, cats, comment = get("Name", name), get("Icon"), get("StartupWMClass") or None, get("Categories", cats), get("Comment", comment)
        console, mime = get("Terminal", "false").strip().lower() == "true", get("MimeType")
        argv = desktop_argv(entries[0])
        while argv and (argv[0] == "env" or re.match(r"^\w+=", argv[0])):
            argv.pop(0)
        if argv:
            exe, args = argv[0], argv[1:]
            for cand in ([root / exe.lstrip("/")] if "/" in exe else [root / d / exe for d in ("usr/bin", "bin", "usr/games", ".")]):
                if cand.exists():
                    target = cand
    target = target or main or find_main(root, hint)
    if not target:
        return None
    real = Path(os.path.realpath(target))
    if Path(os.path.realpath(root)) not in real.parents:
        raise OmninstallError("El programa apunta fuera de su carpeta.", "The program points outside its folder.")
    real.chmod(real.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    elf = F.elf_info(real)
    if elf:
        lost = missing_libs(root, real)
        if lost:
            raise OmninstallError(f"A este equipo le faltan piezas que la app necesita: {', '.join(lost[:6])}. Prueba con la vía «Contenedor».",
                             f"This PC lacks pieces the app needs: {', '.join(lost[:6])}. Try the «Container» route.")
    run = wrapper(root, target, app_id)
    icon = keep_icon(app_id, icon_name if icon_name and icon_name.startswith("/") and os.path.isfile(icon_name) else find_icon(root, [icon_name, real.name, hint]))
    gui = not console and (bool(entries) or not elf or is_gui(real))
    menu = desktop_entry(app_id, name, [run, *args], icon, comment, cats, wm, terminal=not gui, field="%U" if entries else "", mime=mime)
    link = BIN / slug(real.stem if real.suffix in (".sh", ".AppImage") else real.name).lower()
    paths = [str(root), str(menu)] + ([icon] if icon else [])
    order = shlex.quote(str(run))
    if command(app_id, link, run):
        paths.append(str(link))
        order = link.name
    Registry.put(app_id, name=name, kind="portable", version=version, icon=icon, launch=[str(run), *args], terminal=not gui, paths=paths)
    ctx.result = {"app": app_id, "message": T(f"{name} ya está en tu menú.", f"{name} is now in your menu.") if gui
                  else T(f"{name} está listo. En la terminal: {order}", f"{name} is ready. In a terminal: {order}")}
    return target


def fresh_dir(ctx, app_id, base=APPS):
    """An empty folder for the app. If there was a previous version it is replaced only when the new one is unpacked."""
    d = base / slug(app_id)
    tmp = base / (slug(app_id) + ".new")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    ctx.undo.append(lambda: shutil.rmtree(tmp, ignore_errors=True))
    return d, tmp


def swap(ctx, d, tmp, app_id=None):
    """The new version takes the place of the one before, which comes back if the job does not finish."""
    aside(ctx, d, app_id)
    tmp.rename(d)


def command(app_id, link, run):
    """Its command in ~/.local/bin, unless another program has that name. Installed again, its own one is renewed. False: not made."""
    if link.is_symlink() and str(link) in Registry.all().get(app_id, {}).get("paths", []):
        link.unlink()
    if os.path.lexists(link) or which(link.name):
        return False
    BIN.mkdir(parents=True, exist_ok=True)
    link.symlink_to(run)
    return True


def flatten(root):
    """Archives usually have a single top folder: lift its content."""
    items = list(Path(root).iterdir())
    if len(items) == 1 and items[0].is_dir() and not items[0].is_symlink() and items[0].name not in ("usr", "opt", "bin"):
        inner = items[0].rename(Path(root) / ".omninstall-top")
        for x in list(inner.iterdir()):
            x.rename(Path(root) / x.name)
        inner.rmdir()


def unpack(ctx, card, dest):
    k, path = card["kind"], card["path"]
    if k == "deb":
        with open(path, "rb") as f:
            F.extract_tar(F.deb_data(f), dest, ctx, root_links=True)
    elif k == "rpm":
        _meta, f = F.rpm_open(path)
        with f:
            F.extract_cpio(F.open_stream(f), dest, ctx)
    elif k in ("archpkg", "alpinepkg", "xbps"):
        with open(path, "rb") as f:
            F.extract_tar(F.open_stream(f), dest, ctx, root_links=True)
    elif path.lower().endswith((".7z", ".rar")):
        F.extract_7z(ctx, path, dest)
    elif F.zipfile.is_zipfile(path):
        F.extract_zip(path, dest, ctx)
    else:
        with open(path, "rb") as f:
            F.extract_tar(F.open_stream(f), dest, ctx)
    ctx.log("✓ " + str(dest))


def portable_steps(card):
    app_id = slug(card["name"]).lower()

    def do(ctx):
        d, tmp = fresh_dir(ctx, app_id)
        unpack(ctx, card, tmp)
        if card["kind"] in ("archive", "source"):
            flatten(tmp)
        swap(ctx, d, tmp, app_id)
        if not integrate(ctx, app_id, card["name"], d, card["name"], card["version"], card["description"].splitlines()[0] if card["description"] else ""):
            raise OmninstallError("Dentro no hay ningún programa que abrir. Si es código fuente o una librería, usa otra vía.",
                             "There is no program to open inside. If it is source code or a library, use another route.")
    return [Step(T("Desempaquetar en su carpeta y añadirla al menú", "Unpack into its folder and add it to the menu"), fn=do)]


def has_fuse(f, end):
    """Can this AppImage mount itself? Most still need the old libfuse.so.2, which new systems (Ubuntu 24.04…) no longer bring.
    If it cannot, it unpacks itself each time it starts: slower, but it opens."""
    if not (os.path.exists("/dev/fuse") and which("fusermount3", "fusermount")):
        return False
    with open(f, "rb") as h:
        return b"libfuse.so.2" not in h.read(end or 1 << 20) or bool(ctypes.util.find_library("fuse"))


def appimage_steps(card):
    app_id = slug(card["name"]).lower()

    def do(ctx):
        d, tmp = fresh_dir(ctx, app_id)
        f = tmp / (slug(card["name"]) + ".AppImage")
        shutil.copyfile(card["path"], f)
        f.chmod(0o755)
        meta = tmp / "squashfs-root"
        tool, end = which("unsquashfs"), (F.elf_info(f) or {}).get("end", 0)
        if tool and end:   # read the icon and the menu entry without running the app
            ctx.run([tool, "-q", "-n", "-no-xattrs", "-o", end, "-d", meta, f, "*.desktop", ".DirIcon", "*.png", "*.svg", "usr/share/pixmaps",
                     *(f"usr/share/icons/hicolor/{x}" for x in ("scalable", "512x512", "256x256", "128x128"))], ok=range(256))
        swap(ctx, d, tmp, app_id)
        f, meta = d / f.name, d / meta.name
        name, cats, wm, comment, icon, args, console, cmd, mime = card["name"], "Utility;", None, "", None, [], False, "", None
        if meta.is_dir():
            entry = next(iter(sorted(meta.glob("*.desktop"))), None)
            if entry:
                c = F.keyfile(entry, "Desktop Entry")   # {} when it is badly written: the app is installed all the same
                g = lambda k, x="": c.get(k, x)   # noqa: E731
                name, cats, wm, comment, icon, mime = g("Name") or name, g("Categories", cats), g("StartupWMClass") or None, g("Comment"), g("Icon"), g("MimeType")
                argv = desktop_argv(entry) or [""]
                args, console, cmd = argv[1:], g("Terminal", "false").strip().lower() == "true", os.path.basename(argv[0])
            icon = keep_icon(app_id, find_icon(meta, [icon, card["name"]]))
            shutil.rmtree(meta, ignore_errors=True)
        env = {} if has_fuse(f, end) else {"APPIMAGE_EXTRACT_AND_RUN": "1"}
        menu = desktop_entry(app_id, name, [f, *args], icon, comment, cats, wm, terminal=console, field="%U", env=env, mime=mime)
        paths = [str(d), str(menu)] + ([icon] if icon else [])
        link = BIN / slug(cmd or app_id).lower()
        if console and not env and command(app_id, link, f):
            paths.append(str(link))
        Registry.put(app_id, name=name, kind="appimage", version=card["version"], icon=icon, launch=[str(f), *args], env=env, terminal=console, paths=paths)
        ctx.result = {"app": app_id, "message": T(f"{name} ya está en tu menú.", f"{name} is now in your menu.") if str(link) not in paths
                      else T(f"{name} está listo. En la terminal: {link.name}", f"{name} is ready. In a terminal: {link.name}")}
    return [Step(T("Guardar la app y añadirla al menú", "Save the app and add it to the menu"), fn=do)]


# --------------------------------------------------------------------------- containers: any distro inside yours
def container_ready():
    steps = [] if which("podman") or which("docker") else need("podman", "app-containers/podman" if pm().name == "emerge" else "podman")
    return [noted(s) if s.root else s for s in steps + need("distrobox")]


def noted(step):
    """This install step notes the packages it adds (Podman and the 14 it needs): drop_container_tools takes them back."""
    def go(ctx):
        from uninstaller import installed_packages
        before = installed_packages()
        ctx.log(step.preview())
        try:
            ctx.run(as_root(step.root, ctx.terminal), ok=step.ok, quiet=True)
        finally:
            if before:
                brought(brought(file=TOOLS) | (installed_packages() - before), TOOLS)
    step.fn = go
    return step


def container_tools_used():
    """Does anything still need Podman: an app of Omninstall, or a container, an image or a volume of yours? Not knowing is a yes."""
    if any(e.get("kind") in ("vm", "box") for e in Registry.all().values()):
        return True
    podman = which("podman")
    return bool(podman) and any(out([podman, *q], 30, fail="?").strip() for q in (["ps", "-aq", "--external"], ["images", "-aq"], ["volume", "ls", "-q"]))


def drop_container_tools(ctx):
    """Podman and what came with it leave with the last container, only if it was Omninstall who brought them."""
    from uninstaller import installed_packages, safe_to_purge, trash
    if container_tools_used():
        return
    pkgs = safe_to_purge(brought(file=TOOLS), ctx)
    if pkgs:
        if which("podman"):
            ctx.run([which("podman"), "system", "migrate"], ok=range(256))   # ends the process Podman leaves waiting in your session
        try:
            ctx.run(as_root([ROOT_UNUSED, [*pm().t["remove"], *pkgs]], ctx.terminal), ok=pm().ok)
        except OmninstallError:   # no password, or there are containers of root: the app is gone all the same
            ctx.notes.append(T("Las herramientas de contenedores (Podman) siguen instaladas.", "The container tools (Podman) are still installed."))
            raise
    brought(brought(file=TOOLS) & installed_packages(), TOOLS)
    if pkgs and not which("podman"):
        for d in (SHARE / "containers", CACHES / "containers"):   # its empty store
            if d.is_dir() and not d.is_symlink():
                trash(d)


# Distrobox 1.7 (Ubuntu 24.04, Mint 22) starts a container by giving your user a throwaway password that is not a real hash, and empties it in the
# next line. The images of 2026 (shadow 4.20: Fedora, Arch) refuse that first one and the container never starts: here that refusal is not the end.
BOX_HOOK = "chpasswd() { command chpasswd -e || :; }"


def new_box(box, image):
    return ["distrobox", "create", "--yes", "--name", box, "--image", image, "--pre-init-hooks", BOX_HOOK]


def make_box(ctx, box, image):
    """Create the container, noting the image if it is Omninstall who downloads it. If the job fails, both go."""
    from windows import containers, drop_container, has_image
    if box in containers():
        return
    if not has_image(image):
        ctx.data["image"] = image
    ctx.undo.append(lambda: drop_container(ctx, box, ctx.data.get("image")))
    ctx.run(new_box(box, image))


def box_argv(box, script, *args):
    """The order as a person reads it: what the preview and the log show."""
    return ["distrobox", "enter", box, "--", "sh", "-c", script, "omninstall", *args]


def run_in_box(ctx, box, script, *args, ok=(0,)):
    """Distrobox 1.7 (Ubuntu 24.04, Mint 22) puts the order between double quotes and evaluates it on this PC, not inside: each $ of the script is lost,
    and a file named «$(something)» would run that something out here. Through there go only letters and numbers, that are read inside."""
    ctx.log("$ " + shlex.join(box_argv(box, script, *args)))
    text = "{ set -- " + " ".join(map(shlex.quote, args)) + f"\n{script}\n}} </dev/null\n"   # whole before it starts: nothing inside eats the rest of the script
    return ctx.run(["distrobox", "enter", box, "--", "sh", "-c", f"echo {base64.b64encode(text.encode()).decode()}|base64 -d|sh"], ok=ok, quiet=True)


# «app FILE.desktop [--delete]», inside: Distrobox 1.8 takes that path. The ones before search for a name, and in the wrong folders: they are shown one with
# only that file, by the name of its program.
BOX_APP = ('app() { distrobox-export --app "$@" 2>/dev/null && return; t=$(mktemp -d) || return; mkdir "$t/applications"; cp "$1" "$t/applications/"; '
           'k=$(sed -n "s/^Exec=//p" "$1" | head -n 1 | sed "s/^env  *//; s/^\\([A-Za-z_]*=[^ ]* *\\)*//; s/ .*//; s/[\\"]//g; s|.*/||"); '
           'XDG_DATA_HOME="$t/none" XDG_DATA_DIRS="$t" distrobox-export --app "$k" $2; r=$?; rm -r "$t"; return $r; }; ')


def leave_box(ctx, e, script):
    """Take the app out of its container; the last one takes the container with it."""
    from windows import containers, drop_container
    box = e["box"]
    if box not in containers():
        return
    others = [v for i, v in Registry.all().items() if i != e["id"] and v.get("box") == box]
    code = run_in_box(ctx, box, script, e["pkg"], ok=range(256))
    if code and others:
        raise OmninstallError(f"«{box}» no dejó quitar {e['pkg']}: no se ha quitado de la lista.", f"«{box}» did not let {e['pkg']} be removed: it stays in the list.")
    if not others:
        ctx.run(["distrobox", "rm", "--force", box], ok=range(256))   # also what it exported to the menu
        drop_container(ctx, box, e.get("image"))


def in_home(path):
    return str(path).startswith(str(HOME) + os.sep)


def box_steps(card):
    box, image, cmd = BOXES[card["kind"]]
    pkg = card["extra"].get("package") or card["name"]
    app_id = slug(f"{box}.{pkg}")
    listing = {"deb": "dpkg -L", "rpm": "rpm -ql", "archpkg": "pacman -Qql"}[card["kind"]]
    host = card["path"] if in_home(card["path"]) else "/run/host" + card["path"]
    if not card["path"]:   # from Arch's own repositories: by its name
        cmd, host = "pacman -Syu --noconfirm --needed", pkg
    script = (f'{BOX_APP}set -e; sudo sh -c \'{cmd} "$1"\' x "$1"; found=0; for d in $({listing} "$2" | grep -E "/applications/[^/]+\\.desktop$" || true); do '
              'app "$d" && found=1; done; if [ $found = 0 ]; then mkdir -p "$HOME/.local/bin"; '
              f'for b in $({listing} "$2" | grep -E "^/usr/bin/[^/]+$" | head -5); do distrobox-export --bin "$b" --export-path "$HOME/.local/bin"; done; fi')

    def done(ctx):
        image = ctx.data.get("image") or next((v["image"] for v in Registry.all().values() if v.get("box") == box and v.get("image")), None)
        Registry.put(app_id, name=card["name"], kind="box", version=card["version"], box=box, pkg=pkg, image=image)
        ctx.result = {"app": app_id, "message": T(f"{card['name']} ya está en tu menú (dentro de «{box}»).", f"{card['name']} is now in your menu (inside «{box}»).")}
    return [*container_ready(),
            Step(T("Crear el contenedor (solo la primera vez)", "Create the container (first time only)"), new_box(box, image), fn=lambda ctx: make_box(ctx, box, image)),
            Step(T("Instalar dentro del contenedor y añadir al menú", "Install inside the container and add to the menu"),
                 box_argv(box, script, host, pkg), fn=lambda ctx: run_in_box(ctx, box, script, host, pkg)),
            Step(T("Añadir a «Mis apps»", "Add to «My apps»"), fn=done)]


def arch_route(pkg, name, level="good"):
    if not VALID.match(pkg):
        raise OmninstallError("Referencia no válida.", "Invalid reference.")
    return Route("arch", T("Desde Arch Linux, en un contenedor", "From Arch Linux, in a container"),
                 T("De sus repositorios oficiales, integrada en tu menú y sin tocar tu sistema. La primera vez descarga unos 500 MB.", "From its official repositories, integrated in your menu and without touching your system. The first time it downloads about 500 MB."), level,
                 lambda o: box_steps({"kind": "archpkg", "name": name or pkg, "path": "", "version": "", "extra": {"package": pkg}}),
                 None if ARCH == "x86_64" else T("Arch Linux solo publica para procesadores Intel o AMD.", "Arch Linux only publishes for Intel or AMD processors."))


# --------------------------------------------------------------------------- scripts, fonts, java, python, source code
def terminal_argv(argv):
    for t, flag in TERMINALS:
        if which(t):
            return [t, *([flag] if flag else []), *map(str, argv)]
    raise OmninstallError("No encuentro ninguna terminal gráfica en este sistema.", "No graphical terminal was found on this system.")


# $2: where it says that it started (its number) and how it ended. Closing the window or Ctrl+C also end it.
PAUSE = ('echo $$ > "$2/pid" || exit 1; trap : INT; trap "exit 129" HUP TERM; cd "$(dirname "$1")"; {run} "$1"; c=$?; echo $c > "$2/end"; '
         'echo; if [ $c = 0 ]; then echo "✅ OK"; else echo "✗ $c"; fi; printf "Enter… "; read x; exit $c')


def in_terminal(ctx, path, run):
    """Many terminals answer at once and go on by themselves: without waiting for the script, what was downloaded would be deleted under its feet."""
    WORK.mkdir(parents=True, exist_ok=True)
    mark, pid, t0 = Path(tempfile.mkdtemp(prefix="term-", dir=WORK)), None, time.time()
    proc = subprocess.Popen(terminal_argv(["sh", "-c", PAUSE.format(run=run), "omninstall", path, str(mark)]), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        while not (mark / "end").exists() or not (mark / "end").read_text().strip():
            ctx.check()
            time.sleep(0.3)
            if not pid:
                pid = int((mark / "pid").read_text().strip() or 0) if (mark / "pid").exists() else None
                if not pid and time.time() - t0 > (3 if proc.poll() else 60):
                    raise OmninstallError("La ventana de terminal no se ha abierto.", "The terminal window did not open.")
            elif not os.path.exists(f"/proc/{pid}") and not (mark / "end").exists():
                raise OmninstallError("Se cerró la ventana antes de que el script acabara.", "The window was closed before the script ended.")
    except BaseException:
        gone = mark.with_name(mark.name + "-off")
        os.rename(mark, gone)   # from here on, a window that is still opening finds no folder and does not start the script
        pid = pid or int((gone / "pid").read_text().strip() or 0) if (gone / "pid").exists() else pid
        if pid and os.path.exists(f"/proc/{pid}"):
            os.killpg(os.getpgid(pid), signal.SIGHUP)   # cancelled: like closing its window
        shutil.rmtree(gone, ignore_errors=True)
        raise
    code = (mark / "end").read_text().strip()
    shutil.rmtree(mark, ignore_errors=True)
    if code != "0":
        raise OmninstallError(f"El script terminó con el error {code}. Mira lo que dice en su ventana.", f"The script ended with error {code}. See what it says in its window.")


def script_routes(card):
    path = card["path"]
    run = "" if F.elf_info(path) else "bash"
    bad = card["trust"]["level"] == "danger"

    def term(o):
        return [Step(T("Dar permiso de ejecución", "Allow it to run"), ["chmod", "u+x", path]),
                Step(T("Abrirlo en una terminal: contesta allí si pregunta algo", "Open it in a terminal: answer there if it asks something"),
                     terminal_argv([*([run] if run else []), path]), fn=lambda ctx: in_terminal(ctx, path, run))]
    return [Route("terminal", T("Ejecutarlo en una ventana de terminal", "Run it in a terminal window"),
                  T("Se ejecuta con tu usuario, nunca como administrador. Si el script lo necesita, te pedirá la contraseña él mismo.",
                    "It runs as your user, never as administrator. If the script needs it, it will ask for the password itself."), "manual" if bad else "best", term),
            Route("silent", T("Ejecutarlo aquí, sin preguntas", "Run it here, without questions"),
                  T("Verás lo que hace en directo. Vale si el script no pregunta nada.", "You will see what it does live. Fine if the script asks nothing."), "manual" if bad else "good",
                  lambda o: [Step(T("Dar permiso de ejecución", "Allow it to run"), ["chmod", "u+x", path]),
                             Step(T("Ejecutar el script", "Run the script"), [path] if not run else ["bash", path], cwd=os.path.dirname(path))])]


def font_steps(card):
    def do(ctx):
        app_id = "font." + slug(card["name"]).lower()
        old = Path(Registry.all().get(app_id, {}).get("folder", "/"))   # «Roboto» and «roboto» are the same entry: also the same folder
        d, tmp = fresh_dir(ctx, old.name if old.parent == FONTS else app_id[5:], FONTS)
        if card["file"].lower().endswith((".ttf", ".otf", ".ttc")):
            shutil.copyfile(card["path"], tmp / file_slug(card["file"]))
        else:
            unpack(ctx, {**card, "kind": "archive"}, tmp)
        swap(ctx, d, tmp, app_id)
        if which("fc-cache"):
            ctx.run(["fc-cache", "-f", str(d)])
        Registry.put(app_id, name=card["name"], kind="font", folder=str(d))
        ctx.result = {"app": app_id, "message": T("El tipo de letra ya se puede usar en tus programas.", "The font can now be used in your programs.")}
    return [Step(T("Instalar el tipo de letra", "Install the font"), fn=do)]


def jar_steps(card):
    app_id = slug(card["name"]).lower()

    def do(ctx):
        d, tmp = fresh_dir(ctx, app_id)
        jar = file_slug(card["file"])
        shutil.copyfile(card["path"], tmp / jar)
        swap(ctx, d, tmp, app_id)
        menu = desktop_entry(app_id, card["name"], [which("java") or "java", "-jar", d / jar], "application-x-java-archive", field="%F")
        Registry.put(app_id, name=card["name"], kind="jar", launch=["java", "-jar", str(d / jar)], paths=[str(d), str(menu)])
        ctx.result = {"app": app_id, "message": T(f"{card['name']} ya está en tu menú.", f"{card['name']} is now in your menu.")}
    return [*need("java", "default-jre", "java-latest-openjdk", "java-21-openjdk", "jre-openjdk", "openjdk21-jre", "openjdk21"), Step(T("Guardar la app y añadirla al menú", "Save the app and add it to the menu"), fn=do)]


BUILD = [("Cargo.toml", "cargo", ("cargo", "rust"), 'cargo install --path . --root "$P" --locked || cargo install --path . --root "$P"'),
         ("go.mod", "go", ("golang", "golang-go", "go"), 'mkdir -p "$P/bin" && GOBIN="$P/bin" go install ./...'),
         ("pyproject.toml", "python3", ("python3",), 'python3 -m venv "$P/venv" && "$P/venv/bin/pip" install -q . && mkdir -p "$P/bin" && find "$P/venv/bin" -type f -newer "$P/venv/pyvenv.cfg" ! -name "pip*" ! -name "python*" ! -name "[Aa]ctivate*" -exec ln -sf {} "$P/bin/" \\;'),
         ("setup.py", "python3", ("python3",), 'python3 -m venv "$P/venv" && "$P/venv/bin/pip" install -q . && mkdir -p "$P/bin" && find "$P/venv/bin" -type f -newer "$P/venv/pyvenv.cfg" ! -name "pip*" ! -name "python*" ! -name "[Aa]ctivate*" -exec ln -sf {} "$P/bin/" \\;'),
         ("package.json", "npm", ("npm", "nodejs-npm", "nodejs"), 'npm install -g --prefix "$P" .'),
         ("CMakeLists.txt", "cmake", ("cmake",), 'cmake -S . -B .omninstall-build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$P" && cmake --build .omninstall-build -j"$J" && cmake --install .omninstall-build'),
         ("meson.build", "meson", ("meson",), 'meson setup .omninstall-build --prefix "$P" --buildtype release && meson compile -C .omninstall-build -j "$J" && meson install -C .omninstall-build'),
         ("configure", "make", ("make",), './configure --prefix="$P" && make -j"$J" && make install'),
         ("autogen.sh", "make", ("make",), './autogen.sh --prefix="$P" && ./configure --prefix="$P" && make -j"$J" && make install'),
         ("Makefile", "make", ("make",), 'make -j"$J" && (make install PREFIX="$P" || make install prefix="$P" || true); [ -d "$P/bin" ] || { mkdir -p "$P/bin"; find . -maxdepth 2 -type f -perm -u+x -newer Makefile ! -name "*.sh" ! -name "*.o" -exec cp {} "$P/bin/" \\; ; }')]


NEEDS_NET = {"cargo", "go", "npm", "python3", "cmake", "meson"}   # they download the project's dependencies while building
def build_jail(src, dest, net):
    """Building runs the project's own scripts: in their box (jail.py) they see the system read-only, write only the code and its
    folder, and never your home (~/.ssh, browsers, tokens); make and configure, without network too."""
    tools = [HOME / t for t in (".cargo/bin", ".rustup", ".nvm", ".local/bin", ".local/lib")]   # compilers installed in the home folder
    return jail.box((), read=tools, write=[src, dest], net=net, chdir=src)


def build_steps(card, folder=None):
    """Compile source code into its own folder, never into the system. folder(ctx) returns the source tree."""
    app_id = slug(card["name"]).lower()
    src = WORK / app_id

    def get(ctx):
        shutil.rmtree(src, ignore_errors=True)
        src.mkdir(parents=True)
        if folder:
            folder(ctx, src)
        else:
            unpack(ctx, {**card, "kind": "archive"}, src)
            flatten(src)
        ctx.data["build"] = next((b for b in BUILD if (src / b[0]).exists()), None)
        if not ctx.data["build"]:
            raise OmninstallError("No reconozco cómo se compila este proyecto. Mira su README: suele tener un paquete ya hecho.",
                             "I do not recognise how this project is built. Check its README: it usually offers a ready package.")
        ctx.log("✓ " + ctx.data["build"][0])

    def tools(ctx):
        from core import as_root
        _f, prog, pkgs, _c = ctx.data["build"]
        want = [] if which(prog) else [dep(*pkgs)]
        if prog in ("cmake", "make", "meson", "cargo") and not which("cc", "gcc", "clang"):
            want += {"apt": ["build-essential", "pkg-config"], "pacman": ["base-devel"], "apk": ["build-base", "pkgconf"], "zypper": ["gcc", "gcc-c++", "pkg-config"], "xbps": ["base-devel"]}.get(pm().name, ["gcc", "gcc-c++", "pkgconf"])
        if prog == "python3" and pm().name == "apt" and not _venv_ok():
            want.append("python3-venv")
        if want:
            for c in pm().install(want).root or []:
                ctx.run(as_root([c], ctx.terminal), ok=pm().ok)

    def compile_(ctx):
        d, tmp = fresh_dir(ctx, app_id)
        swap(ctx, d, tmp, app_id)   # programs remember their install path, so it is built in the final folder
        try:
            box_on(ctx)
            ctx.log("  🔒 " + tr(T("compilando aislado: no ve tu carpeta personal", "building isolated: it cannot see your home folder")))
            ctx.run([*build_jail(src, d, ctx.data["build"][1] in NEEDS_NET), "sh", "-c", ctx.data["build"][3]], env={"P": str(d), "J": str(max(1, (os.cpu_count() or 2) - 1))}, cwd=str(src))
            if not integrate(ctx, app_id, card["name"], d, card["name"], card["version"]):
                raise OmninstallError("Se compiló, pero no produjo ningún programa que abrir (será una librería).", "It was built, but produced no program to open (it may be a library).")
        finally:
            shutil.rmtree(src, ignore_errors=True)
    return [Step(T("Preparar el código", "Prepare the code"), fn=get), Step(T("Conseguir las herramientas para compilar", "Get the build tools"), fn=tools),
            Step(T("Compilar e instalar en su carpeta", "Build and install in its folder"), fn=compile_)]


def _venv_ok():
    return bool(out(["python3", "-c", "import ensurepip, venv; print(1)"]))


# --------------------------------------------------------------------------- routes for a file
def routes(card):
    k, x, wrong = card["kind"], card["extra"], card["extra"].get("wrong_arch")
    opens = T("Un clic, sin contraseña: se abre ya y se queda en tu menú.", "One click, no password: it opens now and stays in your menu.")
    arch_why = T(f"Está hecho para {card['arch']} y este equipo es {ARCH}.", f"It is made for {card['arch']} and this PC is {ARCH}.") if wrong else None
    res = []
    if k in ("deb", "rpm", "archpkg", "alpinepkg", "xbps"):
        mine = {"deb": ".deb", "rpm": ".rpm", "archpkg": ".pkg.tar", "alpinepkg": ".apk", "xbps": ".xbps"}[k] == pm().native and pm().t.get("file")
        if mine:
            there = pm().version(card["name"]) if k == "deb" and VALID.match(card["name"]) and re.fullmatch(r"\d[\w.+~:-]*", card["version"]) else ""
            if there and subprocess.run(["dpkg", "--compare-versions", card["version"], "lt", there], check=False).returncode == 0:   # apt says no to it too, but late and in its own words
                arch_why = arch_why or T(f"Ya tienes una versión más nueva ({there}) que la de este archivo ({card['version']}). Si quieres volver a esta, quita antes la otra en «Desinstalar».",
                                         f"You already have a newer version ({there}) than the one in this file ({card['version']}). If you want to go back to this one, remove the other first in «Uninstall».")
            res.append(Route("native", T(f"Instalar con {pm().name}", f"Install with {pm().name}"),
                             T("Es el formato de tu distro: resuelve solo lo que falte.", "It is your distro's own format: missing pieces are added automatically."),
                             "manual" if immutable() else "best", lambda o: [pm().install_file(card["path"], card["sha256"]), native_register(x.get("package") or card["name"], card["name"], file=True)], arch_why))
        else:
            res.append(Route("portable", T("Convertirla en app portátil", "Turn it into a portable app"),
                             T("No es el formato de tu distro, pero da igual: Omninstall la desempaqueta en su propia carpeta, sin contraseña.",
                               "It is not your distro's format, but no matter: Omninstall unpacks it into its own folder, with no password."), "good", lambda o: portable_steps(card), arch_why))
        if k in BOXES and not mine:
            res.append(Route("box", T("Contenedor de su distro", "Container of its own distro"),
                             T("La app corre en su distro original, integrada en tu menú. La más compatible; la primera vez descarga unos 500 MB.",
                               "The app runs in its original distro, integrated in your menu. The most compatible; the first time it downloads about 500 MB."), "good", lambda o: box_steps(card), arch_why))
        if mine:
            res.append(Route("portable", T("App portátil, sin contraseña", "Portable app, no password"),
                             T("En tu carpeta, sin tocar el sistema.", "In your folder, without touching the system."), "manual", lambda o: portable_steps(card), arch_why))
    elif k == "appimage":
        why = arch_why or (T("Tu distro usa musl y las AppImage piden glibc: busca la app en la tienda (Flatpak).", "Your distro uses musl and AppImages need glibc: look for the app in the store (Flatpak).") if is_musl() else None)
        res.append(Route("appimage", RUN, opens, "best", lambda o: appimage_steps(card), why, run=True))
    elif k in ("flatpakref", "flatpak"):
        def fp(o):
            def done(ctx):
                ref = x.get("Name") or card["name"]
                Registry.put("flatpak." + ref, name=card["name"], kind="flatpak", ref=ref, launch=["flatpak", "run", ref], source=ctx.source if k == "flatpak" else None)
                ctx.result = {"app": "flatpak." + ref, "message": T(f"{card['name']} ya está en tu menú.", f"{card['name']} is now in your menu.")}
            return [*flatpak_ready(), flatpak_get(T("Instalar la app", "Install the app"), ["flatpak", "install", "--user", "-y", "--noninteractive", *(["--from"] if k == "flatpakref" else ["--bundle"]), card["path"]]),
                    Step(T("Añadir a «Mis apps»", "Add to «My apps»"), fn=done)]
        res.append(Route("flatpak", T("Instalar con Flatpak", "Install with Flatpak"), T("Aislada del sistema y con actualizaciones.", "Isolated from the system and with updates."), "best", fp))
    elif k == "flatpakrepo":
        res.append(Route("repo", T("Añadir esta tienda a Flatpak", "Add this store to Flatpak"), T("Sus apps aparecerán con las demás.", "Its apps will show up with the others."), "best",
                         lambda o: [*flatpak_ready(), Step(T("Añadir el repositorio", "Add the repository"), ["flatpak", "remote-add", "--user", "--if-not-exists", "--from", repo_name(card), card["path"]])]))
    elif k == "snap":
        res.append(Route("snap", T("Instalar con Snap", "Install with Snap"), T("Paquete local, sin la firma de la tienda.", "Local package, without the store's signature."), "good",
                         lambda o: [Step(T("Instalar el Snap", "Install the Snap"), root=[checked(["snap", "install", "--dangerous"], [(card["path"], card["sha256"])])], shown=[["snap", "install", "--dangerous", card["path"]]]), snap_register(None, card["name"])],
                         None if which("snap") else T("Este sistema no usa Snap. Abajo tienes la misma app en otros formatos, si existe.", "This system does not use Snap. Below is the same app in other formats, if it exists.")))
    elif k == "archive":
        res.append(Route("portable", T("Instalar en su propia carpeta", "Install in its own folder"), T("La descomprime, encuentra el programa y lo pone en el menú.", "Unpacks it, finds the program and adds it to the menu."), "best", lambda o: portable_steps(card)))
        res.append(Route("build", T("Compilar el código", "Build the code"), T("Si es código fuente.", "If it is source code."), "manual", lambda o: build_steps(card)))
    elif k == "source":
        res.append(Route("build", T("Compilar e instalar", "Build and install"), T("Omninstall detecta el sistema de compilación y lo instala en su carpeta, sin tocar el sistema.",
                                                                                  "Omninstall detects the build system and installs into its own folder, without touching the system."), "good", lambda o: build_steps(card)))
        res.append(Route("portable", T("Instalar sin compilar", "Install without building"), T("Si ya trae el programa hecho.", "If the program is already built."), "manual", lambda o: portable_steps(card)))
    elif k == "elf":
        res.append(Route("elf", RUN, joined(" ", opens, T("Si es un programa de terminal, te dice con qué orden se abre.", "If it is a terminal program, it tells you the command that opens it.")), "best", lambda o: elf_steps(card), arch_why, run=True))
    elif k == "script":
        res += script_routes(card)
    elif k == "font":
        res.append(Route("font", T("Instalar el tipo de letra", "Install the font"), T("Solo para tu usuario, sin contraseña.", "Only for your user, no password."), "best", lambda o: font_steps(card)))
    elif k == "jar":
        res.append(Route("jar", RUN, joined(" ", opens, T("Pone Java si falta.", "Adds Java if missing.")), "best", lambda o: jar_steps(card), run=True))
    elif k == "wheel":
        res.append(Route("pipx", T("Instalar con pipx", "Install with pipx"), T("En su propio entorno de Python.", "In its own Python environment."), "best", lambda o: pipx_steps(card)))
    elif k == "desktop":
        res.append(Route("desktop", T("Añadir al menú", "Add to the menu"), T(f"Abrirá: {shlex.join(x.get('argv') or ['?'])}", f"It will open: {shlex.join(x.get('argv') or ['?'])}"), "manual", lambda o: desktop_steps(card)))
    return res


def repo_name(card):
    """Its own name, but never «flathub» if it comes from another place."""
    name, host = slug(card["name"]).lower(), urlparse(card["extra"].get("Url", "")).hostname or ""
    return name if "flathub" not in name or host.endswith(".flathub.org") else slug("repo-" + host)


def pipx_apps():
    try:   # it ends in error when any environment is broken, and tells the others all the same
        return json.loads(out(["pipx", "list", "--json"], 60, check=False) or "{}").get("venvs", {})
    except ValueError:
        return {}


def pipx_venv(name):
    """The folder of that environment, whole or broken: it says whether pipx has the app."""
    said = out(["pipx", "environment", "--value", "PIPX_LOCAL_VENVS"], 30).strip()
    homes = [Path(said)] if said.startswith("/") else [SHARE / "pipx/venvs", HOME / ".local/pipx/venvs"]
    return next((h / name for h in homes if (h / name).is_dir()), homes[0] / name)


def pipx_steps(card):
    def norm(s):
        return re.sub(r"[-_.]+", "-", s).lower()
    argv, name = ["pipx", "install", "--force", card["path"]], norm(os.path.basename(card["path"]).split("-")[0])   # a wheel is called name-version-….whl

    def do(ctx):
        venv = pipx_venv(name)
        if venv.is_dir():   # pipx deletes the environment when an installation fails, also the one that worked
            kept = WORK / "pipx"
            shutil.rmtree(kept, ignore_errors=True)
            shutil.copytree(venv, kept, symlinks=True)

            def back():
                shutil.rmtree(venv, ignore_errors=True)
                shutil.move(str(kept), str(venv))
            ctx.undo.append(back)
        else:
            ctx.undo.append(lambda: ctx.run(["pipx", "uninstall", name], ok=range(256)))
        ctx.run(argv)
        pkg, venv = next(((k, v) for k, v in pipx_apps().items() if norm(k) == name), (name, {}))
        main = venv.get("metadata", {}).get("main_package", {})
        cmds = [str(which(a) or BIN / a) for a in main.get("apps") or []]
        app_id = "pipx." + slug(pkg).lower()
        Registry.put(app_id, name=pkg, kind="pipx", pkg=pkg, version=main.get("package_version") or card["version"], launch=cmds[:1], terminal=True, paths=[])
        ctx.result = {"app": app_id, "message": T(f"{pkg} está listo. En la terminal: {', '.join(os.path.basename(c) for c in cmds) or pkg}",
                                                  f"{pkg} is ready. In a terminal: {', '.join(os.path.basename(c) for c in cmds) or pkg}")}
    return [*need("pipx"), Step(T("Instalar", "Install"), argv, fn=do)]


def elf_steps(card):
    app_id = slug(card["name"]).lower()

    def do(ctx):
        d, tmp = fresh_dir(ctx, app_id)
        shutil.copyfile(card["path"], tmp / file_slug(card["file"]))
        swap(ctx, d, tmp, app_id)
        integrate(ctx, app_id, card["name"], d, file_slug(card["file"]), card["version"], main=d / file_slug(card["file"]))
    return [Step(T("Copiar el programa y crear el acceso", "Copy the program and create the launcher"), fn=do)]


def desktop_steps(card):
    app_id = slug(card["name"]).lower()
    if Registry.all().get(app_id, {}).get("kind") != "desktop":   # with a name of its own: it took the place of the app it opens
        app_id = "desktop." + app_id

    def do(ctx):
        argv = card["extra"].get("argv")   # the same that the window showed
        if not argv:
            raise OmninstallError("El acceso directo no dice qué abrir.", "The launcher does not say what to open.")
        x = card["extra"]   # as its author made it: a terminal program without its terminal opens nothing you can see
        menu = desktop_entry(app_id, card["name"], argv, x.get("icon"), categories=x.get("categories") or "Utility;", terminal=bool(x.get("terminal")))
        Registry.put(app_id, name=card["name"], kind="desktop", launch=argv, terminal=bool(x.get("terminal")), paths=[str(menu)])
        ctx.result = {"app": app_id, "message": T("Añadido al menú.", "Added to the menu.")}
    return [Step(T("Añadir al menú", "Add to the menu"), fn=do)]


# --------------------------------------------------------------------------- uninstall
def snap_remove(name):
    """Snap deletes for ever what the app kept in ~/snap, which is offered to the person as a leftover: meanwhile, it steps aside."""
    d = HOME / "snap" / name
    away, argv = d.with_name(name + ".omninstall"), [["snap", "remove", "--purge", name]]

    def back():
        if away.is_dir():
            if os.path.lexists(d):   # the app was open and made it again
                trash(d)
            away.rename(d)

    def do(ctx):
        if os.path.lexists(away):   # a power cut left it there
            trash(away)
        if d.is_dir() and not d.is_symlink():
            ctx.undo.append(back)
            d.rename(away)
        ctx.run(as_root(argv, ctx.terminal), quiet=True)
        back()
    from uninstaller import trash
    return Step(T("Quitar con Snap", "Remove with Snap"), root=argv, fn=do)


def uninstall(e):
    """Steps to remove an app of the registry."""
    k = e["kind"]
    name = e["name"]

    def forget(ctx):
        note = [n for p in map(Path, e.get("paths", [])) if k != "machine" and p.parent == APPS and p.is_dir() and not p.is_symlink() for n in leave_own(ctx, p, e)]
        remove_paths(ctx, e.get("paths", []))
        if k == "font":
            d = Path(e["folder"])
            if d.parent in (FONTS, FONTS.with_name(OLD)):
                shutil.rmtree(d, ignore_errors=True)
        Registry.drop(e["id"])
        refresh_menu()
        ctx.result = {"message": joined("", T(f"{name} se ha quitado por completo.", f"{name} was completely removed."), *note)}
    last = Step(T("Borrar sus archivos y accesos", "Delete its files and launchers"), fn=forget)
    if k == "native":
        from uninstaller import gone
        return [last] if gone(e["pkg"]) else [pm().remove(e["pkg"]), last]
    if k == "snap":
        there = out(["snap", "list"], 15, fail=None) if which("snap") else ""
        if there is not None and e["snap"] not in {x.split()[0] for x in there.splitlines() if x.strip()}:
            return [last]   # removed from outside Omninstall
        return [snap_remove(e["snap"]), last]
    if k == "flatpak":
        import adobe
        argv = ["flatpak", "uninstall", "--user", "-y", "--noninteractive", e["ref"]]

        def drop(ctx):
            if which("flatpak") and subprocess.run(["flatpak", "info", "--user", e["ref"]], capture_output=True, timeout=30, check=False).returncode == 0:
                ctx.run(argv)   # if it fails, the app stays in the list
        return [Step(T("Quitar con Flatpak", "Remove with Flatpak"), argv, fn=drop),
                Step(T("Quitarle los archivos que se le pasaron", "Take back the files it was handed"), fn=lambda ctx: drop_documents(ctx, e["ref"])),
                *([Step(T("Llevar sus datos a la Papelera", "Take its data to the Trash"), fn=adobe.leave)] if e["ref"] == adobe.ID else []), last]
    if k == "pipx":
        argv = ["pipx", "uninstall", e["pkg"]]

        def leave(ctx):
            venv = pipx_venv(e["pkg"])
            if which("pipx"):
                ctx.run(argv, ok=range(256))   # it complains when it was already gone
                if e["pkg"] in pipx_apps() or venv.is_dir():    # it stays in the list too
                    raise OmninstallError(f"pipx no ha podido quitar {name}.", f"pipx could not remove {name}.")
            elif VALID.match(venv.name) and (venv / "pyvenv.cfg").is_file():   # pipx itself was removed: its environments and commands are still here
                for p in BIN.iterdir() if BIN.is_dir() else ():
                    if p.is_symlink() and os.readlink(p).startswith(f"{venv}/"):
                        p.unlink()
                ctx.log(f"🗑 {venv}")
                shutil.rmtree(venv)
        return [Step(T("Quitar con pipx", "Remove with pipx"), argv, fn=leave), last]
    if k == "box":
        cmd, lst = {"ubuntu": ("sudo apt-get purge -y", "dpkg -L"), "fedora": ("sudo dnf remove -y", "rpm -ql"),
                    "arch": ("sudo pacman -Rns --noconfirm", "pacman -Qql")}[e["box"].rsplit("-", 1)[-1]]
        s = (f'{BOX_APP}for d in $({lst} "$1" | grep -E "/applications/[^/]+\\.desktop$"); do app "$d" --delete; done; '
             f'for b in $({lst} "$1" | grep -E "^/usr/bin/[^/]+$" | head -5); do distrobox-export --bin "$b" --export-path "$HOME/.local/bin" --delete 2>/dev/null; done; {cmd} "$1"; ! {lst} "$1" >/dev/null 2>&1')
        return [Step(T("Quitar del contenedor", "Remove from the container"), box_argv(e["box"], s, e["pkg"]), fn=lambda ctx: leave_box(ctx, e, s)), last]
    return [last]


__all__ = ["routes", "uninstall", "snap_remove", "snap_register", "no_flatpak", "flatpak_install", "flatpak_get", "flatpak_run", "flatpak_unused", "drop_unused_runtimes", "flatpak_route", "native_route", "flatpak_ready", "container_ready", "MENU"]
