# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows programs on Linux.

Each app lives in its own Wine folder (prefix). The Wine engine is a portable build that Omninstall downloads and verifies, so it
works on any glibc distro without 32-bit packages. If Wine is not enough: Bottles, or a real Windows in a container.
"""
import contextlib
import glob
import itertools
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse
import zipfile
from pathlib import Path

import formats as F
import i18n
import jail
from core import drop_unused_engines as core_drop_unused_engines
from core import (APPS, DATA, DOWNLOADS, ENGINES, HOME, ICONS, MENU, PREFIXES, T, WINDOWS, WORK, OmninstallError, Registry, ours, Route, Step, desktop_entry, download, fetch, fetch_json, file_slug, human,
                  launch, out, remove_paths, sha256, slug, tr, which, warn)
from linux import container_ready, flatpak_get, flatpak_install, flatpak_ready, fresh_dir, swap
from system import ARCH, box_on, cpu_has, free_gb, is_musl, kvm, need, ram_gb

WINE_REPO = "Kron4ek/Wine-Builds"
BOTTLES = "com.usebottles.bottles"
# Office needs CrossOver's Wine (LGPL): built from CodeWeavers' sources by GitHub Actions in arfshl/winecx-bottles
CX = ("winecx-24.0.6", "winecx-crossover-24.0.6-32bitonly.tar.xz", "https://github.com/arfshl/winecx-bottles/releases/download/winecx-24.0.6/winecx-crossover-24.0.6-32bitonly.tar.xz")
WINETRICKS = ("20260125", "431f82fc74000e6c864409f1d8fb495d696c03928808e3e8acffc45179312a7b")   # a version and its SHA-256: it is a program that runs
OFFICE_SETUP = "https://officecdn.microsoft.com/pr/wsus/setup.exe"
OFFICE_VERSION = "16.0.12527.22286"   # the last one for Windows 7: the one that runs well on Wine
VM_IMAGE, VM_NAME, VM_PORT = "docker.io/dockurr/windows:latest", "omninstall-windows", 8006
SILENT = {"nsis": ["/S"], "inno": ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-"], "burn": ["/quiet", "/norestart"], "msi": ["/qn", "/norestart"],
          "icarus": ["/silent"], "7zip": ["/S"]}
COMPONENTS = {"dotnet": (T(".NET Framework 4.8", ".NET Framework 4.8"), ["dotnet48"]), "vcrun": (T("Visual C++ 2015-2022", "Visual C++ 2015-2022"), ["vcrun2022"]),
              "fonts": (T("Tipos de letra de Microsoft", "Microsoft fonts"), ["corefonts"]), "directx": (T("DirectX 9 a 11 (DXVK)", "DirectX 9 to 11 (DXVK)"), ["d3dx9", "d3dcompiler_47", "dxvk"]),
              "gdi": (T("Texto nítido y formularios", "Sharp text and forms"), ["gdiplus", "riched20", "msxml6"])}


# --------------------------------------------------------------------------- GitHub releases (shared with links.py)
def releases(repo, per_page=15):
    return fetch_json(f"https://api.github.com/repos/{repo}/releases?per_page={per_page}", max_age=6 * 3600)


def assets_html(repo, tag):
    """Without the API (it allows 60 queries an hour): read the public release page."""
    h = fetch(f"https://github.com/{repo}/releases/expanded_assets/{tag}", max_age=6 * 3600).decode("utf-8", "replace")
    res = []
    for m in re.finditer(r'href="(/[^"]+/releases/download/[^"]+)"(.*?)(?=href="/[^"]+/releases/download/|\Z)', h, re.S):
        d = re.search(r"sha256:([0-9a-f]{64})", m[2])
        res.append({"name": m[1].rsplit("/", 1)[1].replace("%2B", "+"), "browser_download_url": "https://github.com" + m[1], "digest": d and "sha256:" + d[1], "size": 0})
    return res


# --------------------------------------------------------------------------- engine
def engine_dir():
    """The newest engine already downloaded, or None."""
    for d in sorted(ENGINES.glob("wine-*"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.name)], reverse=True):
        if (d / "bin/wine").exists():
            return d
    return None


def system_wine():
    w = which("wine")
    m = re.search(r"(\d+)\.(\d+)", out([w, "--version"], 10)) if w else None
    return (w, int(m[1])) if m else (None, 0)


def wine_bin(entry=None):
    if entry and entry.get("wine") and os.path.exists(entry["wine"]):
        return entry["wine"]
    d = engine_dir()
    if d:
        return str(d / "bin/wine")
    w, major = system_wine()
    return w if major >= 8 else None


def why_no_wine():
    if ARCH != "x86_64":
        return T(f"Los programas de Windows piden un procesador Intel o AMD, y este equipo es {ARCH}.", f"Windows programs need an Intel or AMD processor, and this PC is {ARCH}.")
    if is_musl():
        return T("Tu distro usa musl: usa Bottles, que trae todo dentro.", "Your distro uses musl: use Bottles, which brings everything inside.")
    return None


def get_engine(ctx):
    box_on(ctx)   # the password first, not after a long download
    if engine_dir():
        ctx.log("✓ " + engine_dir().name)
        return
    try:
        rel = next(r for r in releases(WINE_REPO) if re.fullmatch(r"\d+\.\d+(\.\d+)?", r["tag_name"]))
        tag, assets = rel["tag_name"], rel["assets"]
        if not any(a["name"].endswith("-amd64-wow64.tar.xz") for a in assets):
            assets = assets_html(WINE_REPO, tag)
        a = next(a for a in assets if a["name"] == f"wine-{tag}-amd64-wow64.tar.xz")
    except (OmninstallError, StopIteration, KeyError, TypeError, AttributeError):
        w, major = system_wine()
        if major >= 8:
            ctx.log(f"✓ {w}")
            return
        raise OmninstallError("No se pudo descargar el motor de Windows. Comprueba la conexión.", "The Windows engine could not be downloaded. Check your connection.") from None
    if not a.get("digest"):
        raise OmninstallError("El motor de Windows no publica su SHA-256: descarga anulada.", "The Windows engine has no published SHA-256: download aborted.")
    unpack_engine(ctx, a["browser_download_url"], a["digest"], f"wine-{tag}")


def unpack_engine(ctx, url, digest, name):
    f = download(ctx, url, DOWNLOADS / url.rsplit("/", 1)[1], digest)
    tmp = ENGINES / (name + ".new")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    ctx.progress(None, name)
    with open(f, "rb") as h:
        F.extract_tar(F.open_stream(h), tmp, ctx)
    top = next((d.parent.parent for d in tmp.rglob("bin/wine")), None)
    if not top:
        shutil.rmtree(tmp, ignore_errors=True)
        raise OmninstallError("El motor de Windows descargado está incompleto.", "The downloaded Windows engine is incomplete.")
    shutil.rmtree(ENGINES / name, ignore_errors=True)
    top.rename(ENGINES / name)
    shutil.rmtree(tmp, ignore_errors=True)
    f.unlink()
    ctx.log("✓ " + name)
    return ENGINES / name


# --------------------------------------------------------------------------- one prefix per app
def env_for(prefix, wine, extra=None):
    b = os.path.dirname(wine)
    e = {"WINEPREFIX": str(prefix), "WINE": wine, "WINESERVER": os.path.join(b, "wineserver") if os.path.exists(os.path.join(b, "wineserver")) else "wineserver",
         "WINEDEBUG": "-all", "WINEDLLOVERRIDES": "winemenubuilder.exe=d", "PATH": b + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin")}
    e.update(extra or {})
    return e


def make_prefix(ctx, prefix, wine, arch=None, windows="win10"):
    prefix = Path(prefix)
    if (prefix / "system.reg").exists():
        return
    prefix.mkdir(parents=True, exist_ok=True)

    def undo():   # the job failed: its new Windows goes, unless an installed app uses it
        jail.stop(prefix, wine)
        if ours(prefix) and not any(str(x.get("prefix")) == str(prefix) for x in Registry.all().values()):
            shutil.rmtree(prefix, ignore_errors=True)
    if hasattr(ctx, "undo"):
        ctx.undo.append(undo)
    ctx.progress(None, T("Creando su Windows…", "Creating its Windows…"))
    env = env_for(prefix, wine, {"WINEDLLOVERRIDES": "winemenubuilder.exe=d;mscoree=d;mshtml=d"})   # Mono and Gecko are added only if the app asks
    if arch:
        env["WINEARCH"] = arch
    wine_run(ctx, prefix, [wine, "wineboot", "-u"], env)
    if windows:
        wine_run(ctx, prefix, [wine, "winecfg", "-v", windows], env, ok=range(256))
    settle(ctx, prefix, wine)


def mono_wanted(wine):
    """(version, {sha256…}) of the .NET this Wine was made for: both are written in its appwiz.cpl (the hashes of Gecko too)."""
    for root in dict.fromkeys(os.path.dirname(os.path.dirname(w)) for w in (wine, os.path.realpath(wine))):
        for dll in sorted(glob.glob(root + "/lib*/wine/*/appwiz.cpl") + glob.glob(root + "/lib*/*/wine/*/appwiz.cpl")):
            data = Path(dll).read_bytes()
            m = re.search(rb"w\0i\0n\0e\0-\0m\0o\0n\0o\0-\0((?:[\d.]\0)+)-\0x\x008\x006\0\.\0m\0s\0i\0", data)
            sums = {h.decode() for h in re.findall(rb"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])", data)}
            if m and sums:
                return m[1].decode("utf-16-le"), sums
    return None


def add_mono(ctx, wine, prefix):
    """Wine's own .NET, for the programs that need it, inside the Windows of the app (which already exists)."""
    want = mono_wanted(wine)
    if (Path(prefix) / "drive_c/windows/mono").is_dir() or not want:
        return
    name = f"wine-mono-{want[0]}-x86.msi"
    f = download(ctx, f"https://dl.winehq.org/wine/wine-mono/{want[0]}/{name}", DOWNLOADS / name, want[1])
    wine_run(ctx, prefix, [wine, "msiexec", "/i", str(f), "/qn"], env_for(prefix, wine), [f])
    settle(ctx, prefix, wine)


def programs(prefix):
    """Programs of the prefix that a person would open: [(name, windows path, unix path, args)] from its shortcuts."""
    c, res, seen = Path(prefix) / "drive_c", [], set()
    places = [*c.glob("ProgramData/Microsoft/Windows/Start Menu/**/*.lnk"), *c.glob("users/*/AppData/Roaming/Microsoft/Windows/Start Menu/**/*.lnk"), *c.glob("users/*/Desktop/*.lnk"), *c.glob("users/*/Start Menu/**/*.lnk")]
    for f in places:
        try:
            target, args = F.lnk_target(f) or (None, "")
        except (OSError, ValueError, IndexError, F.struct.error):
            continue
        if not target or not target.lower().endswith(".exe") or re.search(r"(?i)unins|uninstall|desinstal|readme|help|license|website|manual", f.stem + target.rsplit("\\", 1)[-1]):
            continue
        u = unix_path(prefix, target)
        if u and (u, args) not in seen and "/windows/" not in u.lower().replace(str(prefix).lower(), ""):
            seen.add((u, args))
            res.append((f.stem, target, u, args))
    return res


def unix_path(prefix, win):
    """C:\\Program Files\\App\\a.exe -> real path, ignoring upper/lower case."""
    if not re.match(r"(?i)^c:\\", win):
        return None
    p = Path(prefix) / "drive_c"
    for part in win[3:].split("\\"):
        if part in ("", ".", ".."):
            continue
        if not (p / part).exists():
            try:
                part = next(x for x in os.listdir(p) if x.lower() == part.lower())
            except (StopIteration, OSError):
                return None
        p = p / part
    return str(p) if p.is_file() else None


def exes(prefix):
    c = Path(prefix) / "drive_c"
    return {str(p) for base in ("Program Files", "Program Files (x86)", "users", "omninstall") for p in (c / base).rglob("*.[eE][xX][eE]") if p.is_file()}


def stamp(prefix):
    """To know whether an installer changed anything."""
    return {(p, os.path.getmtime(p), os.path.getsize(p)) for p in exes(prefix)}


def own_dir(prefix, where):
    """A folder of this Windows, really inside it: a program can turn its folders into links to anywhere."""
    if os.path.realpath(prefix / where) != os.path.join(os.path.realpath(prefix), where):
        raise OmninstallError("Una carpeta de este Windows es un enlace a otro sitio: desinstala la app y vuelve a instalarla.",
                              "A folder of this Windows is a link to somewhere else: uninstall the app and install it again.")
    return prefix / where


def lay_over(new, d):
    """Put the files of `new` over those of `d`: what the program saved next to itself (settings, games) stays. A link in
    the way is replaced, never followed: the program could have made it to write outside its Windows."""
    for root, dirs, files in os.walk(new):
        to = Path(d) / os.path.relpath(root, new)
        for n in dirs + files:
            p, goes = to / n, n in dirs and not os.path.islink(os.path.join(root, n))
            if os.path.lexists(p) and (p.is_symlink() or p.is_dir() != goes):
                shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
            if goes:
                p.mkdir(exist_ok=True)
            else:
                os.replace(os.path.join(root, n), p)
    shutil.rmtree(new, ignore_errors=True)


def biggest_exe(paths, hint):
    key = re.sub(r"[^a-z0-9]", "", hint.lower())
    best = None
    for p in paths:
        n = os.path.basename(p)
        if re.search(r"(?i)unins|uninstall|update|crash|helper|setup|install|vc_?redist|dxsetup|dotnet|iexplore|wmplayer|wordpad", n) or "/Internet Explorer/" in p or "/Windows " in p:
            continue
        pe = F.pe_info(p)
        if not pe or not pe.get("gui", True):
            continue
        stem = re.sub(r"[^a-z0-9]", "", n[:-4].lower())
        score = (10 if stem == key else 6 if stem and (stem in key or key in stem) else 0) + min(os.path.getsize(p) / 2e7, 3)
        if best is None or score > best[0]:
            best = (score, p)
    return best and best[1]


# --------------------------------------------------------------------------- sandbox
def sandbox(prefix, files=()):
    """The command that opens a Windows program in its box (jail.py): the system read-only and, of your folder, only its Windows
    and your Desktop, Downloads, Documents, Music, Pictures and Videos. Not ~/.ssh, browsers, other disks or the session bus."""
    try:
        jail.check(prefix, [str(f)[3:] if str(f).startswith("rw:") else f for f in files])
    except RuntimeError as e:
        raise OmninstallError(*e.args) from None
    return [sys.executable, "-I", "-B", jail.__file__, "run", str(prefix), *map(str, files), "--"]


def wine_run(ctx, prefix, argv, env, files=(), **k):
    """Every order for Wine goes through here, or through run_setup: always in the box. files: what else it may read (rw: write)."""
    box_on(ctx)
    ctx.log("$ " + shlex.join(map(str, argv)))
    return ctx.run([*sandbox(prefix, files), *argv], env=env, quiet=True, **k)


def settle(ctx, prefix, wine, seconds=60):
    """Until nothing of this Windows is running: its server saves the registry when it leaves, a few seconds after the last program."""
    end = time.time() + seconds
    while jail.alive(prefix):
        ctx.check()
        if time.time() > end:
            jail.stop(prefix, wine)
            break
        time.sleep(0.2)


def opener():
    """The menu opens Windows apps with this copy of the box, so they still open if Omninstall goes away."""
    f, new = DATA / "jail.py", Path(jail.__file__).read_bytes()
    if not f.exists() or f.read_bytes() != new:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name("jail.new")
        tmp.write_bytes(new)
        tmp.chmod(0o755)
        os.replace(tmp, f)
    said = [en for en in i18n.book("fr")[0] if en in new.decode("utf-8")]   # why it does not open, in every language
    text = json.dumps({x: {en: i18n.translate(en, x) for en in said} for x in i18n.NAMES if x not in ("es", "en")}).encode()
    f = f.with_name("jail.json")
    if not f.exists() or f.read_bytes() != text:
        f.write_bytes(text)
    return str(f.with_name("jail.py"))


def register(ctx, app_id, name, prefix, wine, items, version="", extra_env=None, kind="windows"):
    """Icons, menu entries and registry for the programs [(name, unix path, args)]."""
    paths, progs, had = [str(prefix)], [], Registry.all().get(app_id, {}).get("paths", [])
    run = opener()
    env = {k: v for k, v in env_for(prefix, wine, extra_env).items() if k not in ("PATH", "WINE", "WINESERVER")}
    for i, (title, exe, args) in enumerate(items[:8]):
        sid = app_id if i == 0 else f"{app_id}-{slug(title).lower()}"
        icon = None
        try:
            ic = F.pe_icon(exe)
        except OSError:
            ic = None
        if ic:
            ICONS.mkdir(parents=True, exist_ok=True)
            icon = str(ICONS / f"{slug(sid)}.{ic[0]}")
            Path(icon).write_bytes(ic[1])
            paths.append(icon)
        argv = [run, "open", str(prefix), wine, exe, *args, "--"]   # what comes after «--» is the document it opens
        paths.append(str(desktop_entry(sid, title, argv, icon or "wine", T("Programa de Windows", "Windows program"), "Utility;", os.path.basename(exe).lower(), field="%f" if not args else "", env=env)))
        progs.append({"name": title, "launch": argv, "icon": icon})
    Registry.put(app_id, name=name, kind=kind, version=version, wine=wine, prefix=str(prefix), env=env, icon=progs[0]["icon"] if progs else None,
                 launch=progs[0]["launch"] if progs else None, programs=progs, paths=paths)
    remove_paths(ctx, [p for p in had if p not in paths and Path(p).parent in (ICONS, MENU)])   # entries of the version before that this one lacks
    ctx.result = {"app": app_id, "message": T(f"{name} ya está en tu menú.", f"{name} is now in your menu.")}


STUCK = (300, 30)   # seconds without writing anything, how often it looks (Office stops at 94 % on Wine, error 1603)
CALM = 20   # seconds with the program there and nothing being written: what is still open is the app itself


def run_setup(ctx, argv, env, prefix, before, silent, near=()):
    """Run an installer and wait until it really ends: many start a second process and exit. near: what it needs next to it."""
    ctx.log("$ " + " ".join(map(str, argv)))
    wine = env["WINE"]
    box_on(ctx)
    jail.wait(prefix, 15)   # what the previous step left running is about to end
    seen = [a for a in dict.fromkeys(map(str, [*near, *argv[1:]])) if a.startswith("/") and os.path.exists(a) and not a.startswith(str(prefix) + "/")]
    home = next((os.path.dirname(a) for a in map(str, argv[1:]) if a.startswith("/") and os.path.isfile(a)), None)   # as Windows does: Office's Setup.exe asks for «Office\\setup64.exe»
    argv = [*sandbox(prefix, seen), *argv]
    ctx.log("  🔒 " + tr(T("aislado: solo ve su Windows y tus carpetas personales", "isolated: it only sees its Windows and your personal folders")))
    try:
        log = subprocess.DEVNULL
        p = subprocess.Popen([str(a) for a in argv], env={**os.environ, **env}, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True, cwd=home)
        ctx.proc = p
        t0, calm, look, still, had, free = time.time(), 0, time.time(), 0, {}, shutil.disk_usage(prefix).free

        def busy():   # more than 1 MB written since the last time it was asked
            nonlocal had, free
            old, had, was, free = had, jail.written(prefix), free, shutil.disk_usage(prefix).free
            return (sum(max(0, n - old.get(k, 0)) for k, n in had.items()) if had else abs(free - was)) > 1 << 20   # where the system does not say who writes, the free space does
        while p.poll() is None:
            ctx.check()
            time.sleep(0.5)
            if time.time() - look >= STUCK[1]:   # nothing written for a while and the program is there: it hung at the end
                look, still = time.time(), 0 if busy() else still + STUCK[1]
                if still >= STUCK[0] and (programs(prefix) or exes(prefix) - before):
                    ctx.log(T("  El instalador se quedó parado con el programa ya instalado: se cierra.", "  The installer stopped with the program already installed: it is closed."))
                    jail.stop(prefix, wine)
                    p.wait(timeout=30)
                    break
                if silent and (still >= 3 * STUCK[0] or time.time() - t0 > 7200):   # slow is not stuck: a big one on an old disk keeps writing
                    raise OmninstallError("El instalador no responde.", "The installer is not responding.")
        # The installed app may open by itself at the end and stay open: do not wait for the user to close it.
        while jail.alive(prefix):
            ctx.check()
            time.sleep(1)
            quiet = not busy()   # a second process may still be copying files
            calm = calm + 1 if quiet and (programs(prefix) or exes(prefix) - before) else 0
            if calm > CALM or quiet and time.time() - t0 > 3600:
                break
    except BaseException:   # cancelled, or it does not answer: nothing of it stays running
        jail.stop(prefix, wine)
        raise
    ctx.proc = None
    return p.returncode


NATIVE_FS = {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs", "tmpfs", "zfs", "bcachefs", "overlay", "jfs", "reiserfs", "nilfs2"}


def fs_type(path):
    """File system of a path (ext4, ntfs3, fuseblk…), from /proc/self/mountinfo: the longest mount point that holds it."""
    path, best, kind = os.path.abspath(path), "", ""
    try:
        with open("/proc/self/mountinfo", encoding="utf-8", errors="replace") as f:
            for line in f:
                p = line.split()
                mp = re.sub(r"\\(\d{3})", lambda m: chr(int(m[1], 8)), p[4])
                if (path == mp or path.startswith(mp.rstrip("/") + "/")) and len(mp) >= len(best):
                    best, kind = mp, p[p.index("-") + 1]
    except (OSError, ValueError, IndexError):
        pass
    return kind


PARTS = re.compile(r"(?i)\.(cab|hdr|bin|ms[ipt]|ini|inf|dat|dll|pak|7z|\d{3})$")


def beside(path):
    """What an installer needs next to it (data1.cab, setup-1.bin…): its whole folder when it is clearly its own, or else
    those files. In your home, your Downloads… or the root of a drive, only what is surely its own: the rest is private."""
    src = Path(os.path.abspath(path))
    d, stem = src.parent, src.stem.lower()
    if d == WORK / "setup":   # Omninstall's own copy
        return [str(d)]
    mine = [HOME, Path("/tmp"), Path("/var/tmp"), *map(Path, jail.user_dirs())]
    private = d in mine or any(d in x.parents for x in mine) or (os.path.ismount(d) and fs_type(d) not in ("iso9660", "udf"))
    try:
        files = [p for p in sorted(d.iterdir()) if p != src and not p.is_symlink()]
    except OSError:
        return []
    if not private and any(p.suffix.lower() in (".cab", ".hdr") or p.name.lower() == "autorun.inf" for p in files):
        return [str(d)]
    return [str(p) for p in files if p.is_file() and PARTS.search(p.name)
            and (not private or p.suffix.lower() in (".cab", ".hdr") or p.name.lower().startswith(stem))][:200]


def runnable(ctx, path, near=None):
    """Wine cannot map a program that lives on an NTFS, exFAT or network drive (c0000017, «not enough memory»):
    run a copy, with what it needs next to it, from Omninstall's temporary folder, which is emptied after the job."""
    if fs_type(path) in NATIVE_FS or not fs_type(path):
        return path
    dest, near = WORK / "setup", beside(path) if near is None else near
    whole = near == [os.path.dirname(os.path.abspath(path))]
    files = [os.path.join(r, n) for r, _d, names in os.walk(near[0]) for n in names] if whole else [path, *near]
    files = [f for f in files if not os.path.islink(f)]
    size = sum(os.path.getsize(f) for f in files)
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    if size + 300_000_000 > shutil.disk_usage(dest).free:
        raise OmninstallError(f"No hay sitio para copiar el instalador ({human(size)}).", f"There is no room to copy the installer ({human(size)}).")
    ctx.log(T(f"Copiando el instalador a una carpeta de Linux (está en un disco {fs_type(path)})", f"Copying the installer to a Linux folder (it is on a {fs_type(path)} drive)"))
    for f in files:
        ctx.check()
        to = dest / (os.path.relpath(f, near[0]) if whole else os.path.basename(f))
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, to)
    return str(dest / os.path.basename(path))


FINE = (0, None, 3010 & 255, 1641 & 255)   # how a good installer ends: well, still open, or asking to restart (Linux keeps 8 bits)


def exe_steps(card, silent=None, args=None):
    """Install (or simply keep, if it is portable) a Windows program in its own prefix."""
    app_id = "win." + slug(card["name"]).lower()
    prefix = WINDOWS / slug(card["name"]).lower()
    inst = "msi" if card["kind"] == "msi" else card["extra"].get("installer")

    def prepare(ctx):
        wine = wine_bin()
        if not wine:
            raise OmninstallError("No hay motor de Windows.", "There is no Windows engine.")
        make_prefix(ctx, prefix, wine)
        if card["extra"].get("dotnet"):
            add_mono(ctx, wine, prefix)
        if card["file"].lower().endswith(".ps1"):   # Wine has no PowerShell of its own
            components_install(ctx, wine, prefix, ["powershell"])

    def go(ctx):
        wine = wine_bin()
        env, before, disc = env_for(prefix, wine), exes(prefix), card["extra"].get("root")   # disc: a whole unpacked image
        src = card["path"] if disc else runnable(ctx, card["path"])
        near = [disc] if disc else beside(src)
        quiet = args if args is not None else SILENT.get(inst, []) if silent is not False else []

        def attempt(extra):
            if card["kind"] == "msi":
                return run_setup(ctx, [wine, "msiexec", "/i", src, *extra], env, prefix, before, bool(extra), near)
            if src.lower().endswith((".bat", ".cmd")):
                return run_setup(ctx, [wine, "cmd", "/c", src], env, prefix, before, False, near)
            if src.lower().endswith(".vbs"):
                return run_setup(ctx, [wine, "wscript", src], env, prefix, before, False, near)
            if src.lower().endswith(".ps1"):
                return run_setup(ctx, [wine, "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", src], env, prefix, before, False, near)
            return run_setup(ctx, [wine, src, *extra], env, prefix, before, bool(extra), near)
        if inst or args or card["kind"] == "winscript" or re.search(r"(?i)setup|install", card["file"]):
            was = stamp(prefix)
            code = attempt(quiet)
            if quiet and stamp(prefix) == was and (code not in FINE or not programs(prefix)):   # the silent mode did nothing: show the normal window
                ctx.log(f"… ({code})")
                code = attempt([])
            if code not in FINE and stamp(prefix) == was and app_id in Registry.all():
                raise OmninstallError(f"El instalador terminó con el error {code} y no cambió nada: sigues con la versión que tenías.",
                                      f"The installer ended with error {code} and changed nothing: you still have the version you had.")
            finish(ctx, before, code)
        else:
            keep_portable(ctx, wine)

    def finish(ctx, before, code):
        found = [(n, u, a.split() if a else []) for n, _w, u, a in programs(prefix)]
        if not found:
            main = biggest_exe(exes(prefix) - before or (exes(prefix) if app_id in Registry.all() else ()), card["name"])   # installed again: nothing is new
            found = [(card["name"], main, [])] if main else []
        if not found:
            shutil.rmtree(prefix, ignore_errors=True) if not Registry.all().get(app_id) else None
            raise OmninstallError(f"El instalador terminó (código {code}) sin dejar ningún programa. Prueba con «Bottles» o con «Windows de verdad».",
                             f"The installer ended (code {code}) without leaving any program. Try «Bottles» or «Real Windows».")
        key = card["name"].lower()
        found.sort(key=lambda x: (x[0].lower() != key, key.split()[0] not in x[0].lower(), len(x[0])))
        register(ctx, app_id, card["name"], prefix, wine_bin(), found, card["version"])

    def keep_portable(ctx, wine):
        d, tmp = fresh_dir(ctx, "omninstall", own_dir(prefix, "drive_c"))   # complete before it touches the version you had
        d.mkdir(exist_ok=True)
        own_dir(prefix, "drive_c/omninstall")
        if card["kind"] == "winzip":
            F.extract_7z(ctx, card["path"], tmp) if card["path"].lower().endswith((".7z", ".rar")) else F.extract_zip(card["path"], tmp, ctx)
            setup = next((p.relative_to(tmp) for p in sorted(tmp.rglob("*")) if re.fullmatch(r"(?i)(setup|install(er)?)\.(exe|msi)", p.name)), None)
            main = biggest_exe({str(p) for p in tmp.rglob("*.[eE][xX][eE]")}, card["name"])
            if main or setup:
                lay_over(tmp, d)
            main = main and str(d / os.path.relpath(main, tmp))
            if setup and not main:
                setup = d / setup
                env, before = env_for(prefix, wine), exes(prefix)
                return finish(ctx, before, run_setup(ctx, [wine, *(["msiexec", "/i"] if setup.suffix.lower() == ".msi" else []), setup], env, prefix, before, False))
        else:
            main = str(d / card["file"])
            shutil.copyfile(card["path"], tmp / card["file"])
            lay_over(tmp, d)
        if not main:
            raise OmninstallError("Dentro no hay ningún programa de Windows que abrir.", "There is no Windows program to open inside.")
        register(ctx, app_id, card["name"], prefix, wine, [(card["name"], main, [])], card["version"])
    return [Step(T("Preparar el motor de Windows", "Prepare the Windows engine"), fn=get_engine), Step(T("Crear un Windows propio para esta app", "Create a Windows of its own for this app"), fn=prepare),
            Step(T("Instalar el programa (si se abre una ventana, sigue sus pasos)", "Install the program (if a window opens, follow its steps)"), fn=go)]


def iso_steps(card):
    """A disc image (for example an Office or game ISO): unpack it, run its installer and delete the copy."""
    tmp = WORK / ("iso-" + slug(card["name"]).lower())
    inner = {}

    def openit(ctx):
        if free_gb(DATA) * 1e9 < card["bytes"] * 2.2:
            raise OmninstallError(f"Hacen falta {human(card['bytes'] * 2.2)} libres.", f"{human(card['bytes'] * 2.2)} of free space are needed.")
        shutil.rmtree(tmp, ignore_errors=True)
        F.extract_7z(ctx, card["path"], tmp)
        setup = None
        auto = next((p for p in tmp.iterdir() if p.name.lower() == "autorun.inf"), None)
        if auto:
            m = re.search(r"(?im)^\s*open\s*=\s*\"?([^\"\r\n]+?\.exe)", auto.read_text("latin-1"))
            if m:
                setup = next((p for p in tmp.rglob("*") if str(p.relative_to(tmp)).lower() == m[1].strip().replace("\\", "/").lower()), None)
        setup = setup or next((p for d in (tmp, *sorted(x for x in tmp.iterdir() if x.is_dir())) for p in sorted(d.iterdir()) if re.fullmatch(r"(?i)(setup|install(er)?|autorun|start)\.(exe|msi)", p.name)), None)
        if not setup:
            raise OmninstallError("Esta imagen no trae un instalador de Windows. Si es un sistema operativo, ábrela con una máquina virtual.", "This image has no Windows installer. If it is an operating system, open it with a virtual machine.")
        ctx.log("✓ " + setup.name)
        office = any(re.search(r"(?i)office|proplus|pro\.ww|word\.ww", p.name) for p in list(tmp.iterdir())[:80])
        inner["steps"] = exe_steps({**card, "path": str(setup), "file": setup.name, "kind": "msi" if setup.suffix.lower() == ".msi" else "exe", "extra": {"installer": None, "root": str(tmp)}}, silent=False)
        inner["office"] = office

    def go(ctx):
        try:
            inner["steps"][1].fn(ctx)
            if inner["office"] and which("cabextract"):
                components_install(ctx, wine_bin(), WINDOWS / slug(card["name"]).lower(), ["corefonts", "msxml6", "riched20", "gdiplus"])
            inner["steps"][2].fn(ctx)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return [Step(T("Preparar el motor de Windows", "Prepare the Windows engine"), fn=get_engine), *([] if F.seven_zip() else need("7z", "7zip", "p7zip-full", "p7zip")), *need("cabextract"),
            Step(T("Abrir el disco", "Open the disc"), fn=openit), Step(T("Ejecutar su instalador", "Run its installer"), fn=go)]


# --------------------------------------------------------------------------- extra components (winetricks)
def components_install(ctx, wine, prefix, verbs):
    if not verbs:
        return
    script = download(ctx, f"https://raw.githubusercontent.com/Winetricks/winetricks/{WINETRICKS[0]}/src/winetricks", ENGINES / "winetricks", WINETRICKS[1])
    script.chmod(0o755)
    cache = WORK / "winetricks"   # not ~/.cache/winetricks: this one is emptied after the job
    cache.mkdir(parents=True, exist_ok=True)
    wine_run(ctx, prefix, [str(script), "-q", *verbs], env_for(prefix, wine, {"WINETRICKS_LATEST_VERSION_CHECK": "disabled", "W_CACHE": str(cache)}), [script, f"rw:{cache}"])
    settle(ctx, prefix, wine)


def not_kept(entry):
    """The Office that was here before Omninstall is not Omninstall's to change."""
    from uninstaller import KEPT, is_kept
    if entry.get("kind") == "adopted" or is_kept(entry["prefix"]):
        raise OmninstallError.of(KEPT)


def component_steps(entry, key):
    not_kept(entry)
    title, verbs = COMPONENTS[key]
    return [*need("cabextract"), Step(T(f"Añadir {title['es']} a {entry['name']}", f"Add {title['en']} to {entry['name']}"), fn=lambda ctx: components_install(ctx, wine_bin(entry), entry["prefix"], verbs))]


# --------------------------------------------------------------------------- Microsoft 365 / Office
OFFICE_APPS = [("WINWORD.EXE", "Microsoft Word", "Office;WordProcessor;"), ("EXCEL.EXE", "Microsoft Excel", "Office;Spreadsheet;"), ("POWERPNT.EXE", "Microsoft PowerPoint", "Office;Presentation;"),
               ("OUTLOOK.EXE", "Microsoft Outlook", "Office;Email;"), ("MSACCESS.EXE", "Microsoft Access", "Office;Database;"), ("MSPUB.EXE", "Microsoft Publisher", "Office;Publishing;")]


def office_engine():
    """CrossOver's Wine: the copy of this PC (/opt/winecx) or the one Omninstall downloads."""
    for w in ("/opt/winecx/bin/wine", str(ENGINES / CX[0] / "bin/wine")):
        if os.path.exists(w):
            return w
    return None


OFFICE_LANGS = """en-us es-es fr-fr de-de it-it pt-pt pt-br nl-nl ar-sa bg-bg zh-cn zh-tw hr-hr cs-cz da-dk et-ee fi-fi el-gr he-il hi-in hu-hu id-id ja-jp kk-kz
ko-kr lv-lv lt-lt ms-my nb-no pl-pl ro-ro ru-ru sr-latn-rs sk-sk sl-si sv-se th-th tr-tr uk-ua vi-vn""".split()


def office_lang(value):
    """The language of Office for a $LANG: OFFICE_VERSION does not have es-MX, en-GB nor fr-CA (they came with 2108), and asking for one it lacks installs nothing."""
    lang = value.split(".")[0].split("@")[0].replace("_", "-").lower()
    if lang in ("zh-hk", "zh-mo"):
        return "zh-tw"
    short = {"no": "nb", "nn": "nb"}.get(lang[:2], lang[:2])
    return lang if lang in OFFICE_LANGS else next((x for x in OFFICE_LANGS if x.split("-")[0] == short), "en-us")


def office_steps(options=None):
    """Microsoft's own installer, from Microsoft's servers, in the version that works on Wine. The user signs in with their licence."""
    options = options or {}
    app_id, prefix = "win.microsoft-365", WINDOWS / "microsoft-365"
    lang = office_lang(os.environ.get("LANG") or "")

    def engine(ctx):
        box_on(ctx)
        if office_engine():
            ctx.log("✓ " + office_engine())
            return
        a = next((a for a in assets_html("arfshl/winecx-bottles", CX[0]) if a["name"] == CX[1]), None)
        if not a or not a["digest"]:
            raise OmninstallError("El motor para Office no está disponible ahora.", "The Office engine is not available right now.")
        unpack_engine(ctx, CX[2], a["digest"], CX[0])

    def prepare(ctx):
        if free_gb(DATA) < 9:
            raise OmninstallError("Office necesita unos 9 GB libres.", "Office needs about 9 GB free.")
        w = office_engine()
        make_prefix(ctx, prefix, w, "win32", "win7")
        components_install(ctx, w, prefix, ["corefonts", "msxml6", "riched20", "gdiplus"])
        env = env_for(prefix, w)
        for key, name, kind, val in (("Direct2D", "max_version_factory", "REG_DWORD", "0"), ("Direct3D", "cb_access_map_w", "REG_DWORD", "1"),
                                     ("DllOverrides", "msxml6", "REG_SZ", "native,builtin"), ("DllOverrides", "riched20", "REG_SZ", "native,builtin"),
                                     ("DllOverrides", "sppc", "REG_SZ", "")):   # without it the licensing MSI hangs and Word says the install failed
            wine_run(ctx, prefix, [w, "reg", "add", rf"HKCU\Software\Wine\{key}", "/v", name, "/t", kind, "/d", val, "/f"], env)

    def install(ctx):
        w, env = office_engine(), None
        env = env_for(prefix, w)
        setup = download(ctx, OFFICE_SETUP, prefix / "drive_c/omninstall/setup.exe")
        product = "O365HomePremRetail" if options.get("home", True) else "O365BusinessRetail"
        (setup.parent / "omninstall.xml").write_text(
            f'<Configuration><Add OfficeClientEdition="32" Channel="SemiAnnual" Version="{OFFICE_VERSION}"><Product ID="{product}"><Language ID="{lang}"/>'
            '<ExcludeApp ID="Groove"/><ExcludeApp ID="Lync"/><ExcludeApp ID="OneDrive"/><ExcludeApp ID="Teams"/><ExcludeApp ID="Bing"/></Product></Add>'
            '<Updates Enabled="FALSE"/><Display Level="Full" AcceptEULA="FALSE"/></Configuration>', "utf-8")
        before = exes(prefix)
        code = run_setup(ctx, [w, str(setup), "/configure", r"C:\omninstall\omninstall.xml"], env, prefix, before, False)
        root = prefix / "drive_c/Program Files/Microsoft Office/root/Office16"
        found = [(n, str(root / e), []) for e, n, _c in OFFICE_APPS if (root / e).exists()]
        if not found:
            raise OmninstallError(f"El instalador de Microsoft terminó con el código {code} sin instalar Office. Prueba «Windows de verdad» u «Office en la web».",
                             f"Microsoft's installer ended with code {code} without installing Office. Try «Real Windows» or «Office on the web».")
        register(ctx, app_id, "Microsoft 365", prefix, w, found, OFFICE_VERSION, kind="office")
    return [*need("cabextract"), Step(T("Preparar el motor especial para Office", "Prepare the special engine for Office"), fn=engine), Step(T("Crear su Windows y sus tipos de letra", "Create its Windows and fonts"), fn=prepare),
            Step(T("Descargar e instalar Office desde Microsoft (unos 2 GB)", "Download and install Office from Microsoft (about 2 GB)"), fn=install)]


def adopt_steps():
    """An Office already installed by the old office365-linux project: bring it into «My apps» without touching its files."""
    prefix = HOME / ".Microsoft_Office_365"

    def do(ctx):
        root = prefix / "drive_c/Program Files/Microsoft Office/root/Office16"
        w = office_engine()
        progs = [{"name": n, "launch": [w, str(root / e)], "icon": None} for e, n, _c in OFFICE_APPS if (root / e).exists()]
        env = {"WINEPREFIX": str(prefix), "WINEDEBUG": "-all", "LANG": "C.UTF-8"}
        Registry.put("win.office-adopted", name="Microsoft 365", kind="adopted", wine=w, prefix=str(prefix), env=env, launch=progs[0]["launch"], programs=progs, paths=[])
        ctx.result = {"app": "win.office-adopted", "message": T("Tu Office ya aparece en «Mis apps».", "Your Office now appears in «My apps».")}
    return [Step(T("Añadir el Office que ya tienes", "Add the Office you already have"), fn=do)]


def old_office():
    return (HOME / ".Microsoft_Office_365/drive_c/Program Files/Microsoft Office/root/Office16/WINWORD.EXE").exists() and office_engine() is not None


def web_app(app_id, name, url, cats="Office;"):
    """A website in its own window, with its own menu entry."""
    def do(ctx):
        b = which("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "brave-browser", "microsoft-edge", "vivaldi")
        argv = [b, "--app=" + url] if b else [which("xdg-open") or "xdg-open", url]
        icon, paths = "applications-internet", []
        guesses = ["/apple-touch-icon.png", "/favicon.png"]
        try:   # the icons the page itself declares, biggest first
            page = fetch(url, limit=1_000_000).decode("utf-8", "replace")
            tags = re.findall(r"<link\b[^>]*>", page, re.I)
            found = [re.search(r'href=["\']([^"\']+\.png)', t, re.I) for t in tags if re.search(r'rel=["\'][^"\']*icon', t, re.I)]
            sizes = [int((re.search(r'sizes=["\'](\d+)', t) or [0, 0])[1]) for t in tags if re.search(r'rel=["\'][^"\']*icon', t, re.I)]
            guesses = [m[1] for _s, m in sorted(zip(sizes, found), key=lambda x: -x[0]) if m] + guesses
        except OmninstallError:
            pass
        for guess in guesses[:6]:   # the site's own icon, when it publishes one
            try:
                link = urllib.parse.urljoin(url, guess)
                if not link.startswith("https://"):
                    continue
                data = fetch(link, limit=2_000_000)
            except (OmninstallError, ValueError):
                continue
            if data[:8] == b"\x89PNG\r\n\x1a\n":
                f = ICONS / f"{app_id}.png"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
                icon, paths = str(f), [str(f)]
                break
        menu = desktop_entry(app_id, name, argv, icon, url, cats)
        Registry.put(app_id, name=name, kind="web", launch=argv, icon=None if icon.startswith("applications") else icon, paths=[str(menu), *paths])
        ctx.result = {"app": app_id, "message": T(f"{name} ya está en tu menú.", f"{name} is now in your menu.")}
    return [Step(T("Crear el acceso", "Create the launcher"), fn=do)]


def office_routes():
    why = why_no_wine()
    if not why and not office_engine() and not os.path.exists("/lib/ld-linux.so.2"):
        why = T("Este Office es de 32 bits y a tu sistema le faltan esas librerías. En Debian/Ubuntu/Mint: instala «wine32:i386» y vuelve.",
                "This Office is 32-bit and your system lacks those libraries. On Debian/Ubuntu/Mint: install «wine32:i386» and come back.")
    res = [Route("adopt", T("Usar el Office que ya tienes instalado", "Use the Office you already have installed"), T("Omninstall ha encontrado uno en este PC.", "Omninstall found one on this PC."), "best", lambda o: adopt_steps())] if old_office() else []
    return res + [
        Route("office-wine", T("Office de escritorio en Linux", "Desktop Office on Linux"), T("Word, Excel, PowerPoint… con el instalador oficial de Microsoft. Inicia sesión con tu suscripción a Microsoft 365. Unos 5 GB.",
                                                                                              "Word, Excel, PowerPoint… with Microsoft's official installer. Sign in with your Microsoft 365 subscription. About 5 GB."), "experimental", office_steps, why),
        Route("office-web", T("Office en la web, como app", "Office on the web, as an app"), T("Gratis con una cuenta de Microsoft; listo en un segundo.", "Free with a Microsoft account; ready in a second."), "good",
              lambda o: web_app("web.microsoft-365", "Microsoft 365", "https://www.microsoft365.com/")),
        vm_route(None)]


# --------------------------------------------------------------------------- Bottles
BOTTLE_HOME = HOME / ".var/app" / BOTTLES / "data/bottles/bottles"


def bottles(name):
    """The folders of the bottles with that name: when it is taken, Bottles calls the next one «name__123»."""
    try:
        return {p.name for p in BOTTLE_HOME.iterdir() if p.is_dir() and not p.is_symlink() and re.fullmatch(re.escape(name) + r"(__\d+)?", p.name)}
    except OSError:
        return set()


def bottles_steps(card):
    base = slug(card["name"])
    app_id = "bottles." + base.lower()
    mine = Registry.all().get(app_id, {})   # installed again: in the bottle it already has; never in one of yours that is called the same
    name = mine["bottle"] if mine.get("folder") in bottles(mine.get("bottle") or base) else next(n for n in (f"{base}-{i}" if i > 1 else base for i in itertools.count(1)) if not bottles(n))
    cli = ["flatpak", "run", "--command=bottles-cli", f"--filesystem={os.path.dirname(card['path'])}:ro", BOTTLES]

    def create(ctx):
        before = bottles(name)
        if before:
            ctx.data["bottle"] = mine["folder"]
            return
        ctx.undo.append(lambda: [shutil.rmtree(BOTTLE_HOME / n, ignore_errors=True) for n in bottles(name) - before])
        ctx.run(new)
        ctx.data["bottle"] = next(iter(bottles(name) - before), None)

    def done(ctx):
        Registry.put(app_id, name=card["name"], kind="bottles", version=card["version"], bottle=name, folder=ctx.data.get("bottle"), launch=["flatpak", "run", BOTTLES, "-b", name])
        ctx.result = {"app": app_id, "message": T(f"{card['name']} está en Bottles, en la botella «{name}».", f"{card['name']} is in Bottles, in the bottle «{name}».")}
    new = [*cli, "new", "--bottle-name", name, "--environment", "application"]
    return [*flatpak_ready(), flatpak_get(T("Instalar Bottles", "Install Bottles"), ["flatpak", "install", "--user", "-y", "--noninteractive", "flathub", BOTTLES]),
            Step(T("Crear una botella para la app", "Create a bottle for the app"), new, fn=create),
            Step(T("Ejecutar el instalador dentro", "Run the installer inside"), [*cli, "run", "-b", name, "-e", card["path"]]), Step(T("Añadir a «Mis apps»", "Add to «My apps»"), fn=done)]


# --------------------------------------------------------------------------- a real Windows (dockur/windows, KVM)
def vm_why(avx2=False):
    if ARCH != "x86_64":
        return T("Solo en procesadores Intel o AMD de 64 bits.", "Only on 64-bit Intel or AMD processors.")
    if not os.path.exists("/dev/kvm"):
        return T("Activa la virtualización (VT-x o AMD-V) en la BIOS de este PC.", "Turn on virtualization (VT-x or AMD-V) in this PC's BIOS.")
    if not kvm():
        return T("Tu usuario no puede usar /dev/kvm: añádelo al grupo «kvm» y reinicia la sesión.", "Your user cannot use /dev/kvm: add it to the «kvm» group and log in again.")
    if ram_gb() < 7:
        return T(f"Hacen falta 8 GB de memoria y este PC tiene {ram_gb()}.", f"It needs 8 GB of memory and this PC has {ram_gb()}.")
    if free_gb() < 40:
        return T(f"Hacen falta 40 GB libres y quedan {free_gb():.0f}.", f"It needs 40 GB free and {free_gb():.0f} are left.")
    if avx2 and not cpu_has("avx2"):
        return T("macOS pide un procesador con AVX2 (Intel de 2013 o AMD Ryzen en adelante) y este no lo tiene.", "macOS needs a processor with AVX2 (Intel from 2013 or AMD Ryzen onwards) and this one lacks it.")
    return None


def oci():
    return which("podman", "docker") or "podman"


def containers():
    """Names of this PC's containers. If Docker or Podman does not answer it is an error: «it is gone» would be a guess."""
    if not which("podman", "docker"):
        return set()
    p = subprocess.run([oci(), "ps", "-a", "--format", "{{.Names}}"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30, check=False)
    if p.returncode:
        raise OmninstallError(f"{os.path.basename(oci())} no responde. Arráncalo y vuelve a intentarlo.", f"{os.path.basename(oci())} does not answer. Start it and try again.")
    return set(p.stdout.split())


def has_image(image):
    return subprocess.run([oci(), "image", "inspect", image], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=False).returncode == 0


def drop_container(ctx, name, image=None):
    """Remove a container Omninstall made and the image it downloaded for it (without force: another container may use it)."""
    if name in containers():
        ctx.run([oci(), "rm", "-f", name], ok=range(256))
        if name in containers():
            raise OmninstallError(f"No se pudo quitar el contenedor «{name}».", f"The container «{name}» could not be removed.")
    if image and which("podman", "docker") and has_image(image):
        ctx.run([oci(), "rmi", image], ok=range(256))


def vm_state(name=VM_NAME):
    return out([oci(), "inspect", "-f", "{{.State.Status}}", name], 8).strip() if which("podman", "docker") else ""


def vm_port(name, first):
    """Where its window is served: where the machine already has it, or a free port that no other one of Omninstall uses (one that is off does not show)."""
    m = re.search(r'"HostPort":\s*"(\d+)"', out([oci(), "inspect", "-f", "{{json .HostConfig.PortBindings}}", name], 8)) if vm_state(name) else None
    if m:
        return int(m[1])
    used = {int(p) for e in Registry.all().values() if e.get("kind") == "vm" for p in re.findall(r"^http://127\.0\.0\.1:(\d+)/", str((e.get("launch") or [""])[-1]))}
    for port in range(first, first + 200):
        with contextlib.suppress(OSError), socket.socket() as s:
            if port not in used:
                s.bind(("127.0.0.1", port))
                return port
    raise OmninstallError("No queda ningún puerto libre para su ventana.", "There is no free port left for its window.")


# After a restart, or once it was shut down from inside, its window is a dead page: turn it on and wait until it answers
VM_OPEN = '"$1" start "$2"; i=0; until "$1" exec "$2" nc -z 127.0.0.1 8006 || [ $i -ge 30 ]; do i=$((i+1)); sleep 1; done; exec "$3" "$4"'
VM_LANGS = "ar bg cs da de el en et fi fr he hr hu it ja ko lt lv nb nl nn no pl pt ro ru sk sl sr sv th tr uk zh".split()


def vm_lang(value):
    """The language of that Windows for a $LANG. One the container does not know stops it; the Spanish of America has its own Windows and keyboard."""
    lang = value.split(".")[0].split("@")[0].replace("_", "-").lower()
    if lang.split("-")[0] == "es":
        return "es" if lang in ("es", "es-es") else "es-mx"
    return lang if lang.split("-")[0] in VM_LANGS else "en"


def vm_steps(card, image=VM_IMAGE, name=VM_NAME, port=VM_PORT, version="11", label="Windows", iso=False):
    if iso:   # your own Windows ISO: a separate machine, so the main one is never touched
        name, port, label = f"{VM_NAME}-{slug(card['name']).lower()[:30]}", port + 2, card["name"]
    share, store = HOME / f"Omninstall-{slug(label)}", DATA / name
    app_id = "vm." + slug(label).lower()
    mine = {"image": Registry.all().get(app_id, {}).get("image")}   # the image, only if it was Omninstall who downloaded it

    def ready(ctx):
        mine["new"] = not store.exists()
        share.mkdir(exist_ok=True)
        store.mkdir(parents=True, exist_ok=True)
        copy = share / card["file"] if card and not iso else None
        if copy and not (copy.exists() and copy.samefile(card["path"])):   # it may be opened from that very folder
            size = os.path.getsize(card["path"]) * 1.1
            if free_gb(share) * 1e9 < size:
                raise OmninstallError(f"Hacen falta {human(size)} libres.", f"{human(size)} of free space are needed.")
            ctx.log(f"{card['file']} → {share}")
            if not copy.exists():
                ctx.undo.append(lambda: copy.unlink() if copy.exists() else None)
            shutil.copy2(card["path"], copy)
        if iso:
            card["path"] = keep_media(card, store)

    def start(ctx):
        mine["port"] = vm_port(name, port)
        st = vm_state(name)
        if st == "running":
            return
        ram, cpus = max(4, min(16, int(ram_gb() // 2))), max(2, (os.cpu_count() or 4) // 2)
        left = ram_gb("MemAvailable")
        if left and left < ram + 1:
            warn(ctx, f"Solo quedan {left} GB de memoria libre: cierra otros programas o {label} irá muy lento.", f"Only {left} GB of memory are free: close other programs or {label} will be very slow.")
        if st:
            ctx.run([oci(), "start", name])
            alive(ctx)
            return
        mine["image"] = mine["image"] or (None if has_image(image) else image)

        def undo():   # it did not start: nothing of it stays (a Windows from before, yes)
            drop_container(ctx, name, mine["image"])
            if mine["new"]:
                shutil.rmtree(store, ignore_errors=True)
        ctx.undo.append(undo)
        # Ports only on this PC (127.0.0.1): the viewer has no password
        media = ["-v", f"{card['path']}:/boot.iso:ro"] if iso else ["-e", f"VERSION={version}"]
        if image == VM_IMAGE and not iso:
            media += ["-e", "LANGUAGE=" + vm_lang(os.environ.get("LANG") or "")]
        ctx.run([oci(), "run", "-d", "--name", name, *media, "-e", f"RAM_SIZE={ram}G", "-e", f"CPU_CORES={cpus}", "-p", f"127.0.0.1:{mine['port']}:8006",
                 "--device=/dev/kvm", "--device=/dev/net/tun", "--cap-add", "NET_ADMIN",
                 "-v", f"{store}:/storage", "-v", f"{share}:/shared", "--stop-timeout", "120", image])
        alive(ctx)

    def alive(ctx):   # «run» answers as soon as it is created: a machine that gives up at once must not be announced
        for _ in range(6):
            ctx.check()
            time.sleep(1)
            if vm_state(name) not in ("running", "created", "initialized"):
                ctx.run([oci(), "logs", "--tail", "15", name], ok=range(256))
                raise OmninstallError(f"{label} se apagó nada más arrancar: el motivo está en la consola.", f"{label} shut down as soon as it started: the console says why.")

    def done(ctx):
        url = f"http://127.0.0.1:{mine['port']}/"
        argv = ["sh", "-c", VM_OPEN, "omninstall-vm", oci(), name, which("xdg-open") or "xdg-open", url]   # vm_port reads the address at the end
        menu = desktop_entry(app_id, f"{label} (Omninstall)", argv, "computer", categories="System;")
        Registry.put(app_id, name=f"{label} (Omninstall)", kind="vm", container=name, store=str(store), share=str(share), image=mine["image"], launch=argv, paths=[str(menu)])
        launch(argv)
        ctx.result = {"app": app_id, "message": T(f"{label} se está instalando solo en la ventana que se ha abierto (la primera vez, de 20 minutos a hora y media según el PC)."
                                                  + ("" if iso else " Tu archivo está dentro, en la carpeta «Shared».") + " Cerrar la ventana no lo apaga: apágalo desde dentro.",
                                                  f"{label} is installing itself in the window that just opened (the first time, from 20 minutes to an hour and a half depending on the PC)."
                                                  + ("" if iso else " Your file is inside, in the «Shared» folder.") + " Closing the window does not turn it off: shut it down from inside.")}
    return [*([] if which("podman", "docker") else container_ready()[:1]), Step(T("Preparar la carpeta compartida", "Prepare the shared folder"), fn=ready),
            Step(T(f"Arrancar {label} (la primera vez descarga unos 8 GB)", f"Start {label} (the first time it downloads about 8 GB)"), fn=start), Step(T("Abrir la ventana", "Open the window"), fn=done)]


def vm_route(card):
    return Route("vm", T("Windows de verdad, dentro de Linux", "Real Windows, inside Linux"),
                 T("Un Windows completo en un contenedor: funciona casi todo. Ocupa unos 40 GB y necesitas tu propia licencia de Windows.",
                   "A complete Windows in a container: almost everything works. It takes about 40 GB and you need your own Windows licence."), "manual", lambda o: vm_steps(card), vm_why())


# --------------------------------------------------------------------------- routes for a file
# --------------------------------------------------------------------------- Windows Store packages, patches and MS-DOS
def msix_steps(card):
    """An .msix/.appx (or the right package of a bundle) unpacked into its own Windows; .appinstaller first downloads it."""
    app_id, prefix, x = "win." + slug(card["name"]).lower(), WINDOWS / slug(card["name"]).lower(), dict(card["extra"])
    pkg = {"path": card["path"]}

    def fetch_pkg(ctx):
        import inspector
        url = x["appinstaller"]
        f = download(ctx, url, DOWNLOADS / slug(card["name"]) / file_slug(urllib.parse.unquote(url.rsplit("/", 1)[-1]), "app.msix"))
        new = inspector.inspect(str(f))
        if new["kind"] != "msix" or not zipfile.is_zipfile(f):
            raise OmninstallError("El enlace del .appinstaller no lleva a un paquete de Windows.", "The .appinstaller link does not lead to a Windows package.")
        pkg["path"] = str(f)
        x.update(new["extra"])

    def prepare(ctx):
        make_prefix(ctx, prefix, wine_bin())

    def unpack(ctx):
        if not x.get("exe"):
            raise OmninstallError("Es una app «universal» (UWP): Wine no puede abrirla. Usa «Windows de verdad».",
                             "It is a «universal» app (UWP): Wine cannot open it. Use «Real Windows».")
        d, tmp = fresh_dir(ctx, card["name"], own_dir(prefix, "drive_c/Program Files"))
        src = pkg["path"]
        if x.get("inner"):   # a bundle: copy out the package for this PC (its name was checked: no folders)
            WORK.mkdir(parents=True, exist_ok=True)
            src = WORK / "inner.msix"
            with zipfile.ZipFile(pkg["path"]) as z, z.open(x["inner"]) as a, open(src, "wb") as b:
                shutil.copyfileobj(a, b, 1 << 20)
        F.extract_zip(src, tmp, ctx)
        for root, dirs, files in os.walk(tmp, topdown=False):   # package names are %-encoded (OPC)
            for n in dirs + files:
                real = urllib.parse.unquote(n)
                if real != n and "/" not in real and real not in (".", ".."):
                    os.rename(os.path.join(root, n), os.path.join(root, real))
        main = (tmp / x["exe"].replace("\\", "/")).resolve()
        if tmp.resolve() not in main.parents or not main.is_file():
            raise OmninstallError("El paquete no trae el programa que dice su manifiesto.", "The package lacks the program its manifest names.")
        swap(ctx, d, tmp, app_id)
        main = d / main.relative_to(tmp.resolve())
        register(ctx, app_id, card["name"], prefix, wine_bin(), [(card["name"], str(main), [])], card["version"])
    return [Step(T("Preparar el motor de Windows", "Prepare the Windows engine"), fn=get_engine),
            *([Step(T("Descargar el paquete", "Download the package"), fn=fetch_pkg)] if x.get("appinstaller") else []),
            Step(T("Crear un Windows propio para esta app", "Create a Windows of its own for this app"), fn=prepare),
            Step(T("Desempaquetar la app y añadirla al menú", "Unpack the app and add it to the menu"), fn=unpack)]


def patch_steps(card, e):
    """Apply an .msp update or import a .reg file into the Windows of an app installed with Omninstall."""
    not_kept(e)
    reg = card["extra"].get("patch") == "reg"

    def go(ctx):
        wine, prefix = e.get("wine") or wine_bin(), Path(e["prefix"])
        src = runnable(ctx, card["path"], [])
        argv = [wine, "regedit", "/S", src] if reg else [wine, "msiexec", "/p", src, "/qb", "REINSTALLMODE=omus", "REINSTALL=ALL"]
        wine_run(ctx, prefix, argv, env_for(prefix, wine), [src], ok=(0, 1641 & 255, 3010 & 255))   # 3010/1641: done, «restart» asked (Linux keeps 8 bits)
        ctx.result = {"app": e["id"], "message": T(f"Aplicado a {e['name']}.", f"Applied to {e['name']}.")}
    return [Step(T(f"Aplicarlo a {e['name']}", f"Apply it to {e['name']}"), fn=go)]


def patch_routes(card):
    if card["extra"].get("patch") == "mst":
        return [Route("apply", T("Usarlo al instalar su .msi", "Use it when installing its .msi"), T("Es una «transformación» de un instalador .msi.", "It is a «transform» of an .msi installer."),
                      "best", lambda o: [], T("Un .mst no se instala solo: abre con Omninstall el .msi al que acompaña.", "An .mst is not installed on its own: open with Omninstall the .msi it goes with."))]
    if card["extra"].get("patch") == "msu":
        return [Route("vm", T("En un Windows de verdad", "In a real Windows"), T("Las actualizaciones de Windows (.msu) solo sirven para Windows: Omninstall lo deja en su carpeta compartida.",
                                                                                     "Windows updates (.msu) only work on Windows: Omninstall leaves it in its shared folder."), "manual", lambda o: vm_steps(card), vm_why())]
    apps = [e for e in Registry.all().values() if e.get("kind") in ("windows", "office") and e.get("prefix")]
    res = [Route("apply-" + slug(e["id"]).lower(), T(f"Aplicarlo a {e['name']}", f"Apply it to {e['name']}"),
                 T("Dentro del Windows propio de esa app.", "Inside that app's own Windows."), "best" if i == 0 else "good", lambda o, e=e: patch_steps(card, e), why_no_wine())
           for i, e in enumerate(apps[:10])]
    if not res:
        res = [Route("apply", T("Aplicarlo a una app de Windows", "Apply it to a Windows app"), T("Es un parche o un ajuste para un programa.", "It is a patch or a setting for a program."), "best",
                     lambda o: [], T("Primero instala con Omninstall el programa al que pertenece; luego vuelve a abrir este archivo.",
                                     "First install with Omninstall the program it belongs to; then open this file again."))]
    return res + [vm_route(card)]


DOSBOX = "io.github.dosbox-staging"


def dos_steps(card):
    app_id = "dos." + slug(card["name"]).lower()
    d = APPS / app_id

    def keep(ctx):
        d.mkdir(parents=True, exist_ok=True)
        f = Path(card["file"])
        short = (re.sub(r"[^A-Z0-9]", "", f.stem.upper())[:8] or "PROGRAMA") + re.sub(r"[^A-Z0-9.]", "", f.suffix.upper())[:4]   # a name DOS understands
        shutil.copyfile(card["path"], d / short)
        # Like a DOS PC: its folder is C:, it runs, and the C:\> prompt stays (with a path, DOSBox Staging quits at the end)
        argv = ["flatpak", "run", f"--filesystem={d}", DOSBOX, "-c", f'MOUNT C "{d}"', "-c", "C:", "-c", short]
        menu = desktop_entry(app_id, card["name"], argv, DOSBOX, T("Programa de MS-DOS", "MS-DOS program"), "Game;")
        Registry.put(app_id, name=card["name"], kind="dos", launch=argv, paths=[str(d), str(menu)])
        ctx.result = {"app": app_id, "message": T(f"{card['name']} ya está en tu menú (se abre con DOSBox).", f"{card['name']} is now in your menu (it opens with DOSBox).")}
    have = which("flatpak") and DOSBOX in out(["flatpak", "list", "--app", "--columns=application"]).split()
    return [*([] if have else flatpak_install(DOSBOX, "DOSBox Staging")), Step(T("Guardarlo y añadirlo al menú", "Keep it and add it to the menu"), fn=keep)]


# --------------------------------------------------------------------------- operating system images (ISO, IMG, VHD…)
BOXES = "org.gnome.Boxes"


def keep_media(card, folder):
    """A dropped image lives in the cache, which is emptied: move it next to the machine that boots it."""
    from core import CACHE
    p = Path(card["path"])
    if CACHE not in p.parents:
        return str(p)
    Path(folder).mkdir(parents=True, exist_ok=True)
    dest = Path(folder) / file_slug(p.name, "image")   # no «:» or «,»: those break the options of podman and QEMU
    shutil.move(str(p), dest)
    return str(dest)


def qemu_steps(card):
    """Boot the image in a window. The disc is read-only and a disk image runs in «snapshot» mode: nothing is written to it."""
    app_id = "machine." + slug(card["name"]).lower()

    def go(ctx):
        q = which("qemu-system-x86_64")
        card["path"] = keep_media(card, APPS / app_id)
        ram = max(2, min(8, int(ram_gb() // 3)))
        media = ["-cdrom", card["path"], "-boot", "d"] if not card["extra"].get("disk") else ["-drive", f"file={card['path'].replace(',', ',,')},snapshot=on"]
        argv = [q, *(["-enable-kvm", "-cpu", "host"] if kvm() else []), "-m", f"{ram}G", "-smp", str(max(2, (os.cpu_count() or 2) // 2)),
                "-name", card["name"], "-usb", "-device", "usb-tablet", *media]   # QEMU picks the window it has (GTK, SDL…)
        menu = desktop_entry(app_id, card["name"], argv, "computer", T("Sistema en una máquina virtual", "System in a virtual machine"), "System;")
        Registry.put(app_id, name=card["name"], kind="machine", launch=argv, paths=[str(menu)] + ([str(APPS / app_id)] if (APPS / app_id).exists() else []))
        launch(argv)
        ctx.result = {"app": app_id, "message": T(f"{card['name']} se ha abierto en una ventana. Tu sistema no se toca.", f"{card['name']} opened in a window. Your system is not touched.")}
    return [*need("qemu-system-x86_64", "qemu-system-x86", "qemu-x86", "qemu-desktop", "qemu-system-x86_64", "qemu"), Step(T("Arrancarlo en una ventana", "Boot it in a window"), fn=go)]


def boxes_steps(card):
    app_id = "machine." + slug(card["name"]).lower()

    def go(ctx):
        card["path"] = keep_media(card, APPS / app_id)   # Boxes keeps using the image: out of the cache, which is emptied
        argv = ["flatpak", "run", BOXES]
        Registry.put(app_id, name=card["name"], kind="machine", launch=argv, paths=[str(APPS / app_id)] if (APPS / app_id).exists() else [])
        launch(["flatpak", "run", BOXES])   # Boxes started with a file never opens its assistant: it starts first, then gets the file
        for _ in range(60):
            if "true" in out(["gdbus", "call", "--session", "--dest", "org.freedesktop.DBus", "--object-path", "/org/freedesktop/DBus",
                              "--method", "org.freedesktop.DBus.NameHasOwner", BOXES]):
                break
            ctx.check()
            time.sleep(0.5)
        launch(["flatpak", "run", "--file-forwarding", BOXES, "@@", card["path"], "@@"])
        ctx.result = {"app": "flatpak." + BOXES, "message": T("GNOME Boxes se ha abierto con tu imagen: sigue su asistente.", "GNOME Boxes opened with your image: follow its assistant.")}
    have = which("flatpak") and BOXES in out(["flatpak", "list", "--app", "--columns=application"]).split()
    return [*([] if have else flatpak_install(BOXES, "GNOME Boxes")), Step(T("Abrir la imagen en GNOME Boxes", "Open the image in GNOME Boxes"), fn=go)]


def image_routes(card):
    os_ = card["extra"].get("os")
    noqemu = (T("En este procesador, usa GNOME Boxes.", "On this processor, use GNOME Boxes.") if ARCH != "x86_64" else None if kvm() else
              T("Sin virtualización (KVM) irá muy lento: actívala en la BIOS.", "Without virtualization (KVM) it will be very slow: turn it on in the BIOS."))
    res = []
    if os_ == "windows" and not card["extra"].get("disk"):
        res.append(Route("vm", T("Instalar este Windows en una ventana", "Install this Windows in a window"),
                         T("Omninstall arranca tu ISO en un Windows propio (dockur): se instala solo. Unos 40 GB y tu licencia.",
                           "Omninstall boots your ISO in a Windows of its own (dockur): it installs itself. About 40 GB and your licence."), "best", lambda o: vm_steps(card, iso=True), vm_why()))
    if os_ == "macos":
        import apple
        res.append(apple.mac_vm_route(card))
    res += [Route("boxes", T("Probarlo o instalarlo con GNOME Boxes", "Try or install it with GNOME Boxes"),
                  T("Máquinas virtuales fáciles, con su ventana y sus discos.", "Easy virtual machines, with their window and disks."), "best" if not res else "good",
                  lambda o: boxes_steps(card), None if ARCH in ("x86_64", "aarch64") else T(f"No hay versión para {ARCH}.", f"There is no version for {ARCH}.")),
            Route("qemu", T("Arrancarlo ahora en una ventana", "Boot it now in a window"),
                  T("Sin instalar nada en el disco de la imagen: al cerrar, todo vuelve a como estaba.", "Nothing is written to the image: when you close it, everything is as before."), "good",
                  lambda o: qemu_steps(card), noqemu)]
    return res


def routes(card, args=None):
    why, k = why_no_wine(), card["kind"]
    if k == "msix":
        return [Route("wine", T("Instalar con un clic", "One-click install"), T("Desempaqueta la app en un Windows propio. Las apps «universales» (UWP) necesitan Windows de verdad.",
                                                                                "Unpacks the app into a Windows of its own. «Universal» apps (UWP) need real Windows."),
                      "experimental", lambda o: msix_steps(card), why or (None if card["extra"].get("exe") or card["extra"].get("appinstaller") else
                                                                         T("Es una app «universal» (UWP): Wine no puede abrirla.", "It is a «universal» app (UWP): Wine cannot open it."))), vm_route(card)]
    if k == "winpatch":
        return patch_routes(card)
    if k == "dos":
        return [Route("dosbox", T("Abrirlo con DOSBox", "Open it with DOSBox"), T("Un PC de MS-DOS en una ventana, ideal para juegos clásicos.", "An MS-DOS PC in a window, ideal for classic games."),
                      "best", lambda o: dos_steps(card), None if ARCH in ("x86_64", "aarch64") else T(f"No hay versión para {ARCH}.", f"There is no version for {ARCH}."))]
    if k == "winscript":
        ps = card["file"].lower().endswith(".ps1")
        return [Route("wine", T("Ejecutarlo en un Windows propio", "Run it in a Windows of its own"),
                      T("Con PowerShell para Wine (experimental)." if ps else "Como en Windows, sin tocar tu sistema.", "With PowerShell for Wine (experimental)." if ps else "As on Windows, without touching your system."),
                      "experimental" if ps else "best", lambda o: exe_steps(card), why), vm_route(card)]
    if k in ("exe", "winzip") and card["arch"] == "aarch64" and ARCH == "x86_64":
        why = T("Es la versión para Windows ARM: baja la de 64 bits normal (x64).", "This is the Windows ARM version: download the regular 64-bit one (x64).")
    if k == "iso" and not why and "setup" in card["extra"] and not card["extra"]["setup"]:   # known before unpacking gigabytes
        why = T("Este disco no trae instalador: no hay nada que instalar.", "This disc has no installer: there is nothing to install.")
    if card["extra"].get("installer") == "icarus" and not why:   # measured: CCleaner 7 ends with 44003 on Wine 11.23
        res = routes(dict(card, extra=dict(card["extra"], installer=None)), args)
        for r in res:
            if r.id == "wine":
                r.level = "experimental"
                r.note = T("Los instaladores de Gen Digital (CCleaner, Avast, AVG) no arrancan en Wine. Busca el programa en Omninstall: su versión «Slim» o portátil sí.",
                           "Gen Digital's installers (CCleaner, Avast, AVG) do not start on Wine. Search for the program in Omninstall: its «Slim» or portable build does.")
        return res
    if k == "iso" and card["extra"].get("office"):
        # Measured with Office 2024 on Wine 11.23: it copies everything and dies at the end, because sppc.dll (Windows' licence
        # service) has no SLInstallLicense in Wine. A fake one would be an activation crack, so this way is not offered.
        disc = Route("wine", T("Desde este disco", "From this disc"), T("Con la clave de este disco, usa «Windows de verdad».", "With this disc's key, use «Real Windows»."), "experimental", lambda o: iso_steps(card),
                     T("Este Office guarda su licencia en un servicio de Windows que Wine no tiene, y la instalación se corta al final. Con una suscripción a Microsoft 365, usa «Office de escritorio»; con la clave de este disco, «Windows de verdad».",
                       "This Office keeps its licence in a Windows service that Wine does not have, and the installation stops at the end. With a Microsoft 365 subscription, use «Desktop Office»; with this disc's key, «Real Windows»."))
        return [*[r for r in office_routes() if r.id != "vm"], disc, vm_route(card)]
    if k == "iso":
        return [Route("wine", T("Instalar con un clic", "One-click install"), T("Abre el disco y lanza su instalador en un Windows propio.", "Opens the disc and runs its installer in a Windows of its own."), "best", lambda o: iso_steps(card), why), vm_route(card)]
    res = [Route("wine", T("Instalar con un clic", "One-click install"), T("En un Windows propio para esta app: no toca nada más y se quita entera.", "In a Windows of its own for this app: it touches nothing else and is removed completely."), "best", lambda o: exe_steps(card, args=args), why)]
    if card["extra"].get("installer") and not args:
        res.append(Route("wine-manual", T("Instalar eligiendo las opciones", "Install choosing the options"), T("Muestra las ventanas del instalador.", "Shows the installer's windows."), "good", lambda o: exe_steps(card, silent=False), why))
    if k != "winzip":
        res.append(Route("bottles", T("Con Bottles", "With Bottles"), T("Aislado con Flatpak; funciona también en distros raras. Bueno para juegos.", "Isolated with Flatpak; also works on unusual distros. Good for games."), "best" if why else "good", lambda o: bottles_steps(card),
                         why if ARCH != "x86_64" else None))
    return res + [vm_route(card)]


drop_unused_engines = core_drop_unused_engines   # kept here for the tests and older callers


def uninstall(e):
    def do(ctx):
        k, note = e["kind"], T("", "")
        if k in ("windows", "office"):
            if os.path.isdir(e["prefix"]):
                jail.stop(e["prefix"], e["wine"])
        elif k == "vm":
            drop_container(ctx, e["container"], e.get("image"))
            store, share = Path(e["store"]), Path(e.get("share") or HOME / ("Omnis-" + e["name"].split(" (")[0]))
            if store.parent == DATA and store.name.startswith(PREFIXES):
                shutil.rmtree(store, ignore_errors=True)
                if store.exists():   # Docker as root wrote it
                    warn(ctx, f"Queda {store}: bórrala como administrador.", f"{store} is left: delete it as administrator.")
            if share.parent == HOME and share.name.lower().startswith(PREFIXES) and share.is_dir() and not share.is_symlink():
                if any(share.iterdir()):   # it may hold your documents: to the Trash, not deleted
                    from uninstaller import trash
                    ctx.log(f"🗑 {share}")
                    trash(share)
                else:
                    share.rmdir()
        elif k == "bottles":
            if e.get("folder") in bottles(e["bottle"]):   # the one Omninstall made; it may hold your documents: to the Trash
                from uninstaller import trash
                ctx.log(f"🗑 {BOTTLE_HOME / e['folder']}")
                trash(BOTTLE_HOME / e["folder"])
            elif bottles(e["bottle"]):
                note = T(" Su botella sigue en Bottles: bórrala desde ahí si ya no la quieres.", " Its bottle is still in Bottles: delete it there if you no longer want it.")
        remove_paths(ctx, e.get("paths", []))
        Registry.drop(e["id"])
        ctx.result = {"message": T(f"{e['name']} se ha quitado.{note['es']}", f"{e['name']} was removed.{note['en']}")}
    return [Step(T("Quitar la app y todo su Windows", "Remove the app and its whole Windows") if e["kind"] != "adopted" else T("Quitarlo de la lista (tu Office no se toca)", "Remove it from the list (your Office is untouched)"), fn=do)]


__all__ = ["routes", "office_routes", "uninstall", "sha256"]
