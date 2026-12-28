# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Uninstaller: every app on this PC, what removing it takes and what it leaves behind (a step beyond Revo Uninstaller).

Two lists: what Omninstall installed (installed.json) and what was already here: system packages with a menu entry, Flatpak,
Snap, Windows programs inside Wine, Steam games, loose menu entries and AppImages. Removing one is shown first:
  1. what goes: the package manager simulates it, and nothing the system needs to start is ever removed;
  2. the uninstall itself, with the right tool (one password prompt at most);
  3. the leftovers (settings, caches, data, autostart and menu entries) that match the app and no other installed app.
     They go to the Trash, never straight to deletion, so a mistake can be undone.
The page only ever sends ids made here (an app id, a preview token, leftover keys): never a path or a command.
"""
import base64
import errno
import hashlib
import os
import re
import secrets
import shlex
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import core
from core import T, OmninstallError, Registry, Step, human, norm, out, unreg, which
from system import VALID, pm

HOME = core.HOME          # module globals (tests point them at a throw-away folder)
MENU = core.MENU
SYSTEM_MENUS = [Path("/usr/share/applications"), Path("/usr/local/share/applications")]
SNAP_MENU = Path("/var/lib/snapd/desktop/applications")
ASK_WAIT = 1800   # half an hour for you to answer an uninstaller that asks (Wine, Steam)
RPM = ("dnf", "yum", "zypper", "rpm-ostree", "transactional")

# Removing any of these (or something that drags them along) could leave the PC without a desktop, network or boot.
PROTECTED = re.compile(
    r"^(cinnamon|cinnamon-core|cinnamon-session|muffin|mate-desktop|mate-session-manager|mate-panel|marco|xfce4|xfce4-session|"
    r"xfce4-panel|xfwm4|xfdesktop4|gnome-shell|gnome-session|gnome-session-bin|mutter|plasma-workspace|plasma-desktop|kwin.*|"
    r"budgie-desktop|lxqt-session|lxsession|openbox|xorg|xserver-xorg|xserver-xorg-core|xwayland|lightdm|slick-greeter|gdm3?|sddm|"
    r"network-manager|networkmanager|systemd|systemd-sysv|udev|dbus|dbus-broker|polkitd|policykit-1|polkit|pkexec|sudo|apt|dpkg|"
    r"rpm|dnf|pacman|zypper|libc6|glibc|bash|coreutils|grub-.*|grub2.*|shim-signed|linux|linux-image-.*|linux-generic.*|kernel|"
    r"kernel-core|initramfs-tools|dracut|python3|python3\.\d+|perl|perl-base|mintsystem|mintupdate|mint-common|ubuntu-minimal|"
    r"ubuntu-standard|ubuntu-desktop.*|mint-meta-.*|.*-desktop-environment|plymouth|pipewire|pulseaudio|wireplumber|flatpak|snapd)$")
# Shown with a lock in the list: parts of the desktop itself (the simulation decides anyway).
CORE = re.compile(r"^(cinnamon|nemo|muffin|mate-(desktop|panel|session|control-center|settings-daemon)|caja|xfce4-(panel|session|settings)|"
                  r"xfdesktop4|thunar|gnome-(shell|session|control-center|settings-daemon)|nautilus|plasma-|kwin|systemsettings|lxqt-|budgie-)")
# Folders never offered as leftovers, whatever app is removed: they belong to the desktop or to everyone.
NEVER = {re.sub(r"[^a-z0-9]", "", x) for x in (
    "autostart applications icons themes fonts mime Trash flatpak snap systemd dconf gtk-2.0 gtk-3.0 gtk-4.0 pulse pipewire "
    "wireplumber fontconfig menus keyrings gnupg ssh pki local config cache share state bin omninstall omnis user-dirs.dirs mimeapps.list "
    "recently-used.xbel desktop-directories ibus fcitx fcitx5 environment.d nautilus nemo cinnamon caja mate xfce4 kde plasma kwin "
    "gnome-session evolution-data-server goa-1.0 tracker tracker3 gvfs-metadata session wine var password-store java npm cargo "
    "rustup pip pki nvidia mesa_shader_cache thumbnails vulkan gstreamer-1.0 sessions xdg-desktop-portal").split()}
ALIASES = {"code": {"vscode"}, "firefox": {"mozilla"}, "googlechromestable": {"googlechrome"}, "chromiumbrowser": {"chromium"},
           "bravebrowser": {"bravesoftware"}, "microsoftedgestable": {"microsoftedge"},
           "vivaldistable": {"vivaldi"}, "operastable": {"opera"}, "codium": {"vscodium", "vscodiumoss"}, "obs": {"obsstudio"}}
BIG = 500_000_000
USER_DIRS = {"desktop", "escritorio", "documents", "documentos", "downloads", "descargas", "music", "música", "pictures", "imágenes", "videos",
             "vídeos", "public", "público", "templates", "plantillas", "bin", "apps", "applications", "aplicaciones", "opt", "games", "juegos"}         # leftovers bigger than this are offered unticked
KINDS = {"windows": T("Programa de Windows (con Wine)", "Windows program (with Wine)"), "office": T("Microsoft Office (con Wine)", "Microsoft Office (with Wine)"),
         "adopted": T("Microsoft Office que ya tenías", "The Microsoft Office you already had"), "android": T("App de Android", "Android app"),
         "waydroid": T("Android dentro de Linux (Waydroid)", "Android inside Linux (Waydroid)"), "waydroid-app": T("App de Android (en Waydroid)", "Android app (in Waydroid)"), "vm": T("Windows en una máquina virtual", "Windows in a virtual machine"),
         "machine": T("Sistema operativo en una máquina virtual", "Operating system in a virtual machine"), "mac": T("App de Apple", "Apple app"), "darling": T("Capa de macOS (Darling)", "macOS layer (Darling)"),
         "lunaria": T("Juego o app de Android", "Android game or app"), "flatpak": T("App de Flatpak", "Flatpak app"), "native": T("Paquete del sistema", "System package"),
         "font": T("Tipo de letra", "Font"), "web": T("App web", "Web app"), "dos": T("Programa de MS-DOS (DOSBox)", "MS-DOS program (DOSBox)"),
         "appimage": T("App portátil (AppImage)", "Portable app (AppImage)"), "portable": T("Programa portátil", "Portable program"),
         "box": T("Programa de otra distro (contenedor)", "Program from another distro (container)"), "jar": T("Programa de Java", "Java program"), "pipx": T("Programa de Python (pipx)", "Python program (pipx)"),
         "desktop": T("Acceso en el menú", "Menu entry"), "bottles": T("Programa de Windows (Bottles)", "Windows program (Bottles)"),
         "pkg": T("Paquete del sistema", "System package"), "snap": T("App de Snap", "Snap app"), "wine": T("Programa de Windows (Wine)", "Windows program (Wine)"),
         "steam": T("Juego de Steam", "Steam game"), "menu": T("Instalado a mano", "Installed by hand")}
KEPT = T("Es el Office que ya tenías en este PC (o la pieza que lo hace funcionar): Omninstall no lo toca. Solo se quita desde su propia ficha, en «Desinstalar».",
        "It is the Office this PC already had (or the piece that makes it work): Omninstall does not touch it. It only goes from its own card, in «Uninstall».")
OFFICE_NAME = "Microsoft 365 (Office)"   # as the store calls it: that is how it gets its tick there, and how «office» finds it here
WINECX = Path("/opt/winecx")             # the Wine that the office365-linux project installs, and the pictures of its menu entries
HICOLOR = Path("/usr/share/icons/hicolor")
NO_VERSION = T("sin versión", "no version")
SYSTEM_ENTRY = re.compile(r"/usr(/local)?/share/applications/[^/]+\.desktop")

_lock = threading.Lock()
_cache = {"at": 0.0, "data": None}
_icons = {}
_regs = {}
PREVIEWS = {}             # token -> what the user saw: the page can only pick among these


# --------------------------------------------------------------------------- the Office this PC already had
def office_folder():
    return HOME / ".Microsoft_Office_365"


def kept_paths():
    """The Office that was here before Omninstall and its Wine: nothing else takes them along nor changes them. They only go from their own card, when the person asks."""
    office, wine, apps = office_folder(), WINECX, Registry.all().values()
    used = office.is_dir() or any(str(e.get("wine", "")).startswith(str(wine) + "/") for e in apps)
    return ([wine, office] if used else []) + [Path(e["prefix"]) for e in apps if e.get("kind") == "adopted" and e.get("prefix")]


def is_kept(p, kept=None):
    """Inside one of those folders, one of them, or a folder that contains them (also through links)."""
    kept = kept_paths() if kept is None else kept
    if not p or not kept:
        return False
    return any(k == q or k in q.parents or q in k.parents for q in {Path(os.path.abspath(p)), Path(os.path.realpath(p))} for k in kept)


def on_winecx(x):
    return str(x or "").startswith(f"{WINECX}/")


def office_parts(it):
    """What the Office this PC already had is made of: its folder, its files in the system, the package of its Wine and who else uses that Wine (then it stays)."""
    folder = office_folder()
    users = sorted({e["name"] for e in Registry.all().values() if e.get("kind") != "adopted" and on_winecx(e.get("wine"))}
                   | {x["name"] for x in inventory()["pc"] if on_winecx(x.get("real")) and not x.get("office")})
    icons = [str(p) for p in sorted(HICOLOR.glob("*/apps/*365.*")) if p.suffix in (".svg", ".png")]
    own = owners([*icons, WINECX])
    files = [p for p in it.get("main", []) if SYSTEM_ENTRY.fullmatch(p)] + [p for p in icons if p not in own]
    return folder if folder.is_dir() else None, files, None if users else own.get(str(WINECX)), users


def office_open(folder):
    """Is one of its programs on screen? Its server and its services stay on after closing it: they do not count."""
    from windows import OFFICE_APPS
    names = {n for n, _name, _cats in OFFICE_APPS} | {"ONENOTE.EXE"}
    for d in Path("/proc").glob("[0-9]*"):
        try:
            if d.stat().st_uid != os.getuid() or f"WINEPREFIX={folder}".encode() not in (d / "environ").read_bytes().split(b"\0"):
                continue
            if re.split(rb"[\\/]", (d / "cmdline").read_bytes().split(b"\0")[0])[-1].decode("utf-8", "replace").upper() in names:
                return True
        except OSError:   # it ended meanwhile
            continue
    return False


def office_steps(it, orphans=False):
    """Remove the Office this PC already had, all of it: only when the person asks for it by its card."""
    folder, files, pkg, users = office_parts(it)

    def close(ctx):
        import jail
        if office_open(folder):
            raise OmninstallError("Tienes abierto un programa de Office. Guarda lo que estés haciendo, ciérralo y vuelve a probar. No se ha quitado nada.",
                                  "An Office program is open. Save what you are doing, close it and try again. Nothing was removed.")
        jail.stop(folder, str(WINECX / "bin/wine"))
        server = WINECX / "bin/wineserver"
        if jail.in_use(folder) and server.exists():   # opened from its own menu entries, outside a box
            subprocess.run([str(server), "-k"], env={**os.environ, "WINEPREFIX": str(folder)}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=False)
        end = time.time() + 10
        while jail.in_use(folder):
            ctx.check()
            if time.time() > end:
                raise OmninstallError("Office sigue abierto por dentro y no se deja cerrar. Reinicia el PC y vuelve a probar. No se ha quitado nada.",
                                      "Office is still running inside and cannot be closed. Restart the PC and try again. Nothing was removed.")
            time.sleep(0.2)

    def away(ctx):
        for p in [x for x in it.get("main", []) if inside_home(x)]:
            if os.path.lexists(p):
                trash(p)
        if folder:
            ctx.log(f"🗑 {folder}")
            trash(folder, asked=True)
        for e in list(Registry.all().values()):
            if e.get("kind") == "adopted" and Path(e.get("prefix") or "/") == office_folder():
                Registry.drop(e["id"])
    cmds = [remove_argv(pkg, orphans)] if pkg else []
    if not users and WINECX.is_dir():   # also what its package does not know of: the programs that open Word, Excel…
        cmds.append(["rm", "-rf", "--one-file-system", "--", str(WINECX)])
    if files:
        cmds.append(["rm", "-f", "--", *files])
    return [*([Step(T("Comprobar que Office está cerrado", "Check that Office is closed"), fn=close)] if folder else []),
            *([Step(T("Quitar sus accesos del menú y su motor", "Remove its menu entries and its engine"), root=cmds)] if cmds else []),
            Step(T("Mandar su carpeta a la Papelera", "Move its folder to the Trash"), fn=away)]


# --------------------------------------------------------------------------- menu entries
def read_desktop(p):
    """Keys of the [Desktop Entry] group of a .desktop file."""
    d, on = {}, False
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read(65536)
    except OSError:
        return {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            if on:
                break
            on = line == "[Desktop Entry]"
        elif on and "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            d.setdefault(k.strip(), v.strip())
    return d


def visible(d):
    return d.get("Type", "Application") == "Application" and d.get("NoDisplay", "").lower() != "true" and d.get("Hidden", "").lower() != "true"


def loc(d, key):
    """What a menu entry says in each language it speaks («raw»: it is not ours to translate)."""
    said = {}
    for k, v in d.items():
        m = re.fullmatch(re.escape(key) + r"\[([a-z]{2})([_@].*)?\]", k)
        if m and v and m[1] in core.i18n.NAMES and (m[1] not in said or not m[2]):
            said[m[1]] = v
    return {**T(d.get(key, ""), d.get(key, "")), **said, "en": d.get(key, ""), "raw": True}


def exec_argv(d):
    """The program a menu entry starts (without 'env VAR=…' and field codes)."""
    try:
        argv = [a for a in shlex.split(d.get("Exec", "")) if not re.fullmatch(r"%[a-zA-Z]", a)]
    except ValueError:
        return [], {}
    env = {}
    if argv[:1] == ["env"]:
        argv = argv[1:]
        while argv and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", argv[0]):
            k, _, v = argv.pop(0).partition("=")
            env[k] = v
    return argv, env


def icon_file(name, roots=()):
    if not name:
        return None
    if name.startswith("/"):
        p = Path(name)
        return p if p.suffix.lower() in (".png", ".svg") and p.is_file() else None
    if "/" in name:
        return None
    for root in (*roots, HOME / ".local/share/icons", Path("/usr/share/icons")):
        for size in ("48x48", "64x64", "128x128", "32x32", "96x96", "256x256", "scalable"):
            for ext in (".png", ".svg"):
                p = root / "hicolor" / size / "apps" / (name + ext)
                if p.is_file():
                    return p
    for ext in (".png", ".svg"):
        p = Path("/usr/share/pixmaps") / (name + ext)
        if p.is_file():
            return p
    for theme in themes():
        for sub in ("48x48/apps", "apps/48", "48/apps", "64x64/apps", "scalable/apps"):
            for ext in (".png", ".svg"):
                p = Path("/usr/share/icons", theme, sub, name + ext)
                if p.is_file():
                    return p
    return None


def themes():
    if "themes" not in _icons:
        try:
            _icons["themes"] = [d for d in sorted(os.listdir("/usr/share/icons")) if d != "hicolor" and os.path.isdir(f"/usr/share/icons/{d}")][:40]
        except OSError:
            _icons["themes"] = []
    return _icons["themes"]


def icon_data(p):
    """Small icons travel inside the list as data: URIs (the page cannot read local files)."""
    if not p:
        return None
    try:
        st = p.stat()
        key = (str(p), st.st_mtime)
        if key not in _icons:
            kind = {".png": "png", ".svg": "svg+xml"}.get(p.suffix.lower())
            _icons[key] = f"data:image/{kind};base64," + base64.b64encode(p.read_bytes()).decode() if kind and st.st_size < 120_000 else None
        return _icons[key]
    except OSError:
        return None


def keys_of(*words):
    """Names a leftover folder of this app could have (normalized; too-short ones are ignored)."""
    k = set()
    for w in words:
        if not w:
            continue
        w = str(w)
        for x in (w, w.rsplit(".", 1)[-1] if re.fullmatch(r"[\w-]+(\.[\w-]+){2,}", w) else "", os.path.basename(w)):
            n = norm(x)
            if len(n) >= 3:
                k.add(n)
                k |= ALIASES.get(n, set())
    return k


# --------------------------------------------------------------------------- package managers
def owners(paths):
    """{menu entry: package} for the entries that belong to a system package."""
    res, n = {}, pm().name
    paths = [str(p) for p in paths]
    if not paths:
        return res
    if n == "apt":
        for line in out(["dpkg", "-S", *paths], 40, check=False).splitlines():
            pkgs, sep, path = line.partition(": /")
            if sep and not pkgs.startswith("diversion"):
                res["/" + path] = pkgs.split(",")[0].split(":")[0].strip()
    elif n in RPM:
        lines = out(["rpm", "-qf", "--qf", "%{NAME}\n", *paths], 40, check=False).splitlines()
        if len(lines) == len(paths):
            res = {p: x.strip() for p, x in zip(paths, lines) if x.strip() and " " not in x.strip()}
    elif n == "pacman":
        for line in out(["pacman", "-Qo", *paths], 40, check=False).splitlines():
            m = re.match(r"(/.+?) is owned by (\S+) ", line)
            if m:
                res[m[1]] = m[2]
    else:
        for p in paths[:300]:
            o = pm().owner(p)
            if o:
                res[p] = o
    return res


def pkg_info(pkgs):
    """{package: {version, bytes, summary, system}} in one query."""
    info, n = {}, pm().name
    pkgs = sorted({p for p in pkgs if VALID.match(p)})
    if not pkgs:
        return info
    if n == "apt":
        f = "-f=${Package}\t${Version}\t${Installed-Size}\t${Priority}\t${Essential}\t${db:Status-Abbrev}\t${binary:Summary}\n"
        for line in out(["dpkg-query", "-W", f, *pkgs], 20, check=False).splitlines():
            p = line.split("\t")
            if len(p) >= 7 and p[5][1:2] == "i":
                info[p[0]] = {"version": p[1], "bytes": int(p[2]) * 1024 if p[2].isdigit() else 0, "summary": p[6],
                              "system": p[4] == "yes" or p[3] in ("required", "important")}
    elif n in RPM:
        for line in out(["rpm", "-q", "--qf", "%{NAME}\t%{VERSION}-%{RELEASE}\t%{SIZE}\t%{SUMMARY}\n", *pkgs], 20, check=False).splitlines():
            p = line.split("\t")
            if len(p) >= 4:
                info[p[0]] = {"version": p[1], "bytes": int(p[2]) if p[2].isdigit() else 0, "summary": p[3], "system": False}
    elif n == "pacman":
        for block in out(["pacman", "-Qi", *pkgs], 20, check=False).split("\n\n"):
            f = dict((a.strip(), b.strip()) for a, _, b in (x.partition(" : ") for x in block.splitlines()) if a.strip())
            if f.get("Name"):
                m = re.match(r"([\d.]+)\s*([KMG]?i?B)", f.get("Installed Size", ""))
                size = int(float(m[1]) * {"B": 1, "KiB": 1024, "MiB": 1 << 20, "GiB": 1 << 30}.get(m[2], 1)) if m else 0
                info[f["Name"]] = {"version": f.get("Version", ""), "bytes": size, "summary": f.get("Description", ""), "system": False}
    else:
        for p in pkgs[:200]:
            v = pm().version(p)
            if v:
                info[p] = {"version": v, "bytes": 0, "summary": "", "system": False}
    for p, i in info.items():
        i["system"] = i["system"] or bool(PROTECTED.match(p))
    return info


def installed_packages():
    n = pm().name
    if n == "apt":
        return {x[3:].strip().split(":")[0] for x in out(["dpkg-query", "-W", "-f=${db:Status-Abbrev} ${Package}\n"], 20).splitlines() if x[1:3] == "i "}   # «hi»: installed and held back by somebody
    if n in RPM:
        return set(out(["rpm", "-qa", "--qf", "%{NAME}\n"], 20).split())
    if n == "pacman":
        return set(out(["pacman", "-Qq"], 20).split())
    if n == "apk":
        return set(out(["apk", "info"], 20).split())
    if n == "xbps":
        return {re.sub(r"-[^-]*_\d+$", "", x.split()[1]) for x in out(["xbps-query", "-l"], 20).splitlines() if len(x.split()) > 1}
    if n == "eopkg":     # nano-8.2-190
        return {p.name.rsplit("-", 2)[0] for p in Path("/var/lib/eopkg/package").glob("*-*-*")}
    if n == "emerge":    # app-editors/nano-8.2-r1: with its category and without it
        names = [re.sub(r"-\d[^-]*(-r\d+)?$", "", f"{p.parent.name}/{p.name}") for p in Path("/var/db/pkg").glob("*/*-*")]
        return {*names, *(x.split("/")[1] for x in names)}
    return set()


def gone(pkg):
    """Was that package removed from outside Omninstall? Not knowing is a no."""
    have = installed_packages()
    if not have or pkg.split(":")[0] in have or pm().installed(pkg):
        return False
    return pm().name not in RPM or not out(["rpm", "-q", "--whatprovides", pkg]).strip()   # «vim» is there as «vim-enhanced»


def safe_to_purge(pkgs, ctx=None):
    """Of the packages Omninstall added, those still here whose removal takes nothing else with it (a later app may need some)."""
    mine = set(pkgs) & installed_packages()
    keep = sorted(mine)
    if keep and pm().name in ("apt", "pacman", *RPM):
        goes, simulated = simulate(keep)
        if simulated and set(goes) - mine:
            keep = [x for x in keep if set(simulate([x])[0]) <= mine]
            if ctx:
                ctx.log(core.tr(T(f"Se quedan porque otras apps los usan: {', '.join(sorted(mine - set(keep)))}",
                          f"They stay because other apps use them: {', '.join(sorted(mine - set(keep)))}")))
    return keep


def rpm_dependents(pkgs):
    """The installed packages that cannot stay without these, however far. dnf and zypper only simulate as root; rpm answers anybody."""
    def ask(*a):
        text = out(["rpm", "-q", *a], 60, check=False)
        if not text.strip() and a[0] != "--requires":   # it always says something, even if only that there is nothing
            raise OSError("rpm")
        return [x.split()[0] for x in text.splitlines() if x.strip()]

    def names(what, *caps):
        return {x[2:] for x in ask("--qf", "N:%{NAME}\\n", what, *caps) if x.startswith("N:")}
    gone, new, caps, maybe, givers = set(pkgs), set(pkgs), set(), set(), {}
    while new:
        more = {*ask("--provides", *new), *(f for f in ask("-l", *new) if re.match(r"/(usr/)?s?bin/", f))} - caps
        caps |= more
        maybe |= names("--whatrequires", *more) if more else set()
        new = set()
        for p in maybe - gone:
            for c in caps.intersection(ask("--requires", p)):
                if c not in givers:
                    givers[c] = names("--whatprovides", c)
                if not givers[c] - gone:   # nobody else gives it
                    new.add(p)
        gone |= new
    return [*pkgs, *sorted(gone - set(pkgs))]


def simulate(pkgs, orphans=False):
    """([packages that would go], simulated?) asking the package manager, which changes nothing."""
    n = pm().name
    if n in RPM and which("rpm"):
        try:
            return rpm_dependents(pkgs), True
        except OSError:   # it did not answer: never claim that nothing else goes
            return list(pkgs), False
    argv = (["apt-get", "-s", "purge", *(["--autoremove"] if orphans else []), *pkgs] if n == "apt"
            else ["pacman", "-Rsp", "--print-format", "%n", *pkgs] if n == "pacman" else None)   # -n and -p do not mix in pacman 7
    if not argv:
        return list(pkgs), False
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=60, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.TimeoutExpired):
        return list(pkgs), False
    if r.returncode:   # it could not simulate: never claim «nothing to remove» because of that
        return list(pkgs), False
    if n == "apt":
        return [x.split()[1] for x in r.stdout.splitlines() if x.startswith(("Purg ", "Remv "))], True
    return r.stdout.split(), True


def parse_size(text):
    m = re.match(r"([\d.,]+)\s*([kKMGT]?)B", text.strip())
    return int(float(m[1].replace(",", ".")) * {"": 1, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12}[m[2]]) if m else 0


# --------------------------------------------------------------------------- Windows programs inside Wine
REG_KEY = re.compile(r"^\[Software\\\\(?:Wow6432Node\\\\)?Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\(.+?)\]", re.I)
REG_VAL = re.compile(r'^"([^"]+)"=(?:"((?:[^"\\]|\\.)*)"|dword:([0-9a-fA-F]{8}))')
SAFE_KEY = re.compile(r"^[\w{}().+&@,' -]{1,120}$")


def wine_programs(prefix):
    """[{key, name, version, publisher, bytes}] of the Windows 'Add or remove programs' list of a Wine prefix."""
    res = {p["key"]: p for f in ("user.reg", "system.reg") for p in _programs(Path(prefix) / f)}   # «only for me» (Discord, Spotify…) and for everybody
    return list(res.values())


def _programs(reg):
    try:
        st = reg.stat()
    except OSError:
        return []
    k = (str(reg), st.st_mtime)
    if k not in _regs:
        progs, cur = {}, None
        with open(reg, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("["):
                    m = REG_KEY.match(line)
                    cur = progs.setdefault(unreg(m[1]), {}) if m and "\\\\" not in m[1] else None
                elif cur is not None:
                    m = REG_VAL.match(line)
                    if m:
                        cur[m[1]] = unreg(m[2]) if m[2] is not None else int(m[3], 16)
        _regs[k] = [{"key": key, "name": v["DisplayName"], "version": v.get("DisplayVersion", ""), "publisher": v.get("Publisher", ""),
                     "bytes": v.get("EstimatedSize", 0) * 1024 if isinstance(v.get("EstimatedSize"), int) else 0,
                     "quiet": v.get("QuietUninstallString", "") if isinstance(v.get("QuietUninstallString"), str) else ""}
                    for key, v in progs.items()
                    if v.get("DisplayName") and v.get("SystemComponent") != 1 and SAFE_KEY.match(key) and not key.startswith("-")
                    and not re.match(r"Wine (Mono|Gecko)", v["DisplayName"])]
    return _regs[k]


def win_command(s):
    """'"C:\\Program Files\\A\\unins000.exe" /SILENT' -> [exe, '/SILENT']: registry text, so never through a shell, and
    only a program on a Windows drive (anything else -> [], and the normal uninstaller opens)."""
    m = re.match(r'\s*"([^"]+)"\s*(.*)$', s) or re.match(r"\s*(\S+)\s*(.*)$", s)
    if not m or not re.match(r"(?i)^([a-z]:\\[^\x00-\x1f]+\.exe|msiexec(\.exe)?)$", m[1]):
        return []
    return [m[1], *m[2].split()]


def program_key(name):
    """'7-Zip 23.01 (x64)' -> '7zip': the name without version or bitness, to find its folders."""
    name = re.sub(r"(?i)\(.*?\)|\bv?\d+(\.\d+)+\b|\b(x64|x86|64-bit|32-bit|versi[oó]n|version)\b", " ", name)
    return norm(re.sub(r"\s+\d+\s*$", "", name))   # «Inno Setup 6» (its folder) = «Inno Setup versión 6.7.3» (its name)


# --------------------------------------------------------------------------- the inventory
def item(group, iid, name, kind, version="", description=None, size=0, icon=None, keys=(), **extra):
    return {"id": iid, "group": group, "name": name, "kind": kind, "version": version or NO_VERSION,
            "description": description if description and (description.get("es") or description.get("en")) else KINDS.get(kind, T("", "")),
            "source": KINDS.get(kind, T(kind, kind)), "bytes": size or 0, "size": human(size) if size else "", "icon": icon_data(icon),
            "keys": sorted(set(keys)), **extra}


def omninstall_items(reg, flat, sn=()):
    res = []
    info = pkg_info([e["pkg"] for e in reg.values() if e.get("kind") == "native" and e.get("pkg")])
    fl, sp = {x["ref"]: x for x in flat}, {x["snap"]: x for x in sn}
    for e in reg.values():
        known = info.get(e.get("pkg"), {}) if e.get("kind") == "native" else {}
        if e.get("kind") == "flatpak" and e.get("ref") in fl:
            known = {"version": fl[e["ref"]]["version"], "summary": fl[e["ref"]]["description"]["en"]}
        if e.get("kind") == "snap" and e.get("snap") in sp:
            known = {"version": sp[e["snap"]]["version"], "summary": sp[e["snap"]]["description"]["en"]}
        icon = Path(e["icon"]) if e.get("icon") and core.ICONS in Path(e["icon"]).parents else None
        desc = e.get("description")
        desc = desc if isinstance(desc, dict) else T(desc, desc) if desc else T(known.get("summary", ""), known.get("summary", ""))
        res.append(item("omninstall", "omninstall:" + e["id"], e["name"], e["kind"], e.get("version") or known.get("version", ""), desc, icon=icon,
                        keys=keys_of(e["name"], e.get("pkg"), e.get("ref"), e["id"].split(".", 1)[-1]), date=e.get("date", ""),
                        programs=[p["name"] for p in e.get("programs") or [] if p.get("name")], pkg=e.get("pkg"), ref=e.get("ref"), **({"snap": e["snap"]} if e.get("snap") else {})))
    return res


def current():
    return bool(_cache["data"]) and time.time() - _cache["at"] < 30 and _cache.get("changes") == Registry.changes


def ready():
    """Is the list of installed apps up to date? If not, a new one starts to be made and nobody waits for it: with a slow disk it takes 20 s."""
    if not current() and not _lock.locked():
        threading.Thread(target=inventory, daemon=True).start()
    return current()


def inventory(fresh=False):
    """{"omninstall": [...], "pc": [...]}: every app with its name, version, description, size and how it is removed."""
    with _lock:
        if not fresh and current():
            return _cache["data"]
        reg = Registry.all()
        ours = {os.path.abspath(p) for e in reg.values() for p in e.get("paths", [])} | {str(MENU / "omninstall.desktop")}
        omninstall_prefixes = {os.path.abspath(e["prefix"]) for e in reg.values() if e.get("prefix")}
        omninstall_pkgs = {e["pkg"] for e in reg.values() if e.get("kind") == "native" and e.get("pkg")}
        omninstall_refs = {e["ref"] for e in reg.values() if e.get("kind") == "flatpak" and e.get("ref")}
        pc, entries, prefixes = [], {}, {}
        # 1. menu entries of the system and of the user
        for d in [*SYSTEM_MENUS, MENU]:
            try:
                files = sorted(d.glob("*.desktop")) + (sorted((d / "wine").rglob("*.desktop")) if d == MENU else [])
            except OSError:
                continue
            for f in files:
                if str(f) in ours or (d == MENU and f.name in entries):
                    continue
                kv = read_desktop(f)
                argv, env = exec_argv(kv)
                if env.get("WINEPREFIX") and os.path.isdir(env["WINEPREFIX"]):
                    prefixes.setdefault(os.path.abspath(env["WINEPREFIX"]), next((a for a in argv if os.path.basename(a).startswith("wine")), None))
                if visible(kv) and "/wine/" not in str(f.relative_to(d.parent)) and not f.name.startswith("wine-"):
                    entries.setdefault(f.name, (f, kv, argv))
        flat, sn = flatpaks(), snaps()
        flat_ids = {x["ref"] for x in flat}
        snap_names = {x["snap"] for x in sn}
        system_files = [str(f) for f, _, _ in entries.values() if f.parent != MENU]
        kept = kept_paths()
        own = owners(system_files + [k for k in kept if k.exists()])   # one question for all: each one reads the whole dpkg database
        kept_pkgs = {own[str(k)] for k in kept if str(k) in own}
        info = pkg_info(set(own.values()))
        by_pkg, loose = {}, []
        for name, (f, kv, argv) in entries.items():
            stem = f.name[:-8]
            if stem in flat_ids or stem.split("_")[0] in snap_names:
                continue
            pkg = own.get(str(f))
            if pkg:
                by_pkg.setdefault(pkg, []).append((f, kv, argv))
                continue
            if f.parent == MENU and stem.startswith(core.PREFIXES) and stem.split("-", 1)[1] in reg:
                continue
            loose.append(loose_item(f, kv, argv))
        pc += merge(loose)
        for x in pc:
            if x["kind"] == "menu" and x["group_key"] == str(WINECX) and (office_folder().is_dir() or "Microsoft" in x["name"]):
                x.update(office=True, name=OFFICE_NAME, source=KINDS["adopted"])
        for pkg, lst in by_pkg.items():
            if pkg in omninstall_pkgs:
                continue
            i = info.get(pkg, {})
            f, kv, argv = lst[0]
            pc.append(item("pc", "pkg:" + pkg, core.tr(loc(kv, "Name")) or pkg, "pkg", i.get("version", ""),
                           loc(kv, "Comment") if kv.get("Comment") else T(i.get("summary", ""), i.get("summary", "")), i.get("bytes", 0),
                           icon_file(kv.get("Icon")), keys_of(pkg, *(x[0].name[:-8] for x in lst), kv.get("Name"), kv.get("StartupWMClass"), *(os.path.basename(y[2][0]) for y in lst if y[2])),
                           pkg=pkg, programs=[core.tr(loc(x[1], "Name")) for x in lst], system=bool(i.get("system") or CORE.match(pkg)), kept=pkg in kept_pkgs))
        pc += [x for x in flat if x["ref"] not in omninstall_refs] + [x for x in sn if "snap." + x["snap"] not in reg]
        # 2. Windows programs inside Wine prefixes that Omninstall did not make
        default = HOME / ".wine"
        if default.is_dir():
            prefixes.setdefault(str(default), None)
        for p in (HOME / ".local/share/wineprefixes").glob("*/system.reg"):
            prefixes.setdefault(str(p.parent), None)
        for prefix, wine in prefixes.items():
            if prefix in omninstall_prefixes or Path(core.WINDOWS) in Path(prefix).parents:
                continue
            if Path(prefix) == office_folder() and any(x.get("office") for x in pc):   # its card already has it whole
                continue
            h = hashlib.sha1(os.fsencode(prefix)).hexdigest()[:8]
            for w in wine_programs(prefix):
                pc.append(item("pc", f"wine:{h}:{w['key']}", w["name"], "wine", w["version"],
                               T(f"Programa de Windows de {w['publisher'] or '?'} · en {prefix}", f"Windows program by {w['publisher'] or '?'} · in {prefix}"),
                               w["bytes"], keys=keys_of(program_key(w["name"])), prefix=prefix, wine=wine or which("wine"), key=w["key"], quiet=w["quiet"]))
        for x in pc:
            x["kept"] = x.get("kept") or any(is_kept(p, kept) for p in (x.get("real"), x.get("prefix")) if p)
        omninstall = omninstall_items(reg, flat, sn)
        for x in omninstall:
            if x["kind"] in ("office", "adopted"):
                x["name"] = OFFICE_NAME
        for lst in (omninstall, pc):
            lst.sort(key=lambda x: str(x["name"]).lower())
        _cache.update(at=time.time(), changes=Registry.changes, data={"omninstall": omninstall, "pc": pc})
        return _cache["data"]


def loose_item(f, kv, argv):
    """A menu entry no package owns: an AppImage, a Steam game, a web app or a program copied by hand."""
    stem = f.name[:-8]
    if argv and re.fullmatch(r"(python[\d.]*|bash|sh|dash|java|node|perl|ruby)", os.path.basename(argv[0])):
        argv = [a for a in argv[1:] if a.startswith("/")][:1] or argv
    target = argv[0] if argv else ""
    found = target if target.startswith("/") else which(target) if target else None
    real = os.path.realpath(found) if found else ""
    kind, extra, main = "menu", {}, [str(f)]
    group = "/opt/" + Path(real).parts[2] if real.startswith("/opt/") and len(Path(real).parts) > 3 else str(f)
    if on_winecx(real):   # another Windows program may borrow Office's Wine: that one is an app of its own
        group = str(WINECX) if Path(exec_argv(kv)[1].get("WINEPREFIX") or office_folder()) == office_folder() else str(f)
    m = re.search(r"steam://rungameid/(\d+)", kv.get("Exec", ""))
    if m:
        kind, extra = "steam", {"game": m[1]}
    elif real.lower().endswith(".appimage"):
        kind = "appimage"
        if inside_home(real):
            main.append(real)
    elif stem.lower().startswith("webapp-") or kv.get("X-WebApp-Browser") or re.search(r"\s--app(-id=|=[\"']?https?:)", kv.get("Exec", "")):
        kind, group, real = "web", str(f), ""   # each one is an app of its own, and the browser that opens it is not part of any
        extra = {"webapp": stem[7:]} if re.fullmatch(r"(?i)webapp-\w[\w.-]*", stem) else {}
    version = kv.get("X-AppImage-Version") or (re.search(r"[-_]v?(\d+(\.\d+)+)", os.path.basename(real)) or [None, ""])[1]
    root = f.parent != MENU
    return item("pc", "menu:" + hashlib.sha1(str(f).encode()).hexdigest()[:12], core.tr(loc(kv, "Name")) or stem, kind, version,
                loc(kv, "Comment") if kv.get("Comment") else T(f"Abre {real or target}", f"Opens {real or target}"), icon=icon_file(kv.get("Icon")),
                keys=keys_of(stem, kv.get("Name"), kv.get("StartupWMClass"), os.path.basename(real)), main=main, real=real, root=root, group_key=group,
                programs=[core.tr(loc(kv, "Name")) or stem], **extra)


def merge(items):
    """Several menu entries of one program copied by hand (/opt/office: Word, Excel…) are one app."""
    by, res = {}, []
    for x in items:
        g = by.get(x["group_key"])
        if not g:
            by[x["group_key"]] = x
            res.append(x)
            continue
        g["main"] += x["main"]
        g["programs"] += x["programs"]
        g["keys"] = sorted(set(g["keys"]) | set(x["keys"]))
        g["root"] = g["root"] or x["root"]
        words = [w for w in g["programs"][0].split() if all(w in p.split() for p in g["programs"])]
        g["name"] = " ".join(words) if words else g["programs"][0]
        g["description"] = T(f"{len(g['programs'])} programas: " + ", ".join(g["programs"]), f"{len(g['programs'])} programs: " + ", ".join(g["programs"]))
        g["id"] = "menu:" + hashlib.sha1(os.fsencode(x["group_key"])).hexdigest()[:12]
    return res


def flatpaks():
    if not which("flatpak"):
        return []
    res = []
    rows = out(["flatpak", "list", "--app", "--columns=application,name,version,installation,size,description"], 20)
    for line in rows.splitlines():
        p = line.split("\t")
        if len(p) < 6 or not VALID.match(p[0]):
            continue
        roots = [Path("/var/lib/flatpak/exports/share/icons"), HOME / ".local/share/flatpak/exports/share/icons"]
        res.append(item("pc", "flatpak:" + p[0], p[1] or p[0], "flatpak", p[2], T(p[5], p[5]), parse_size(p[4]),
                        icon_file(p[0], roots), keys_of(p[0], p[1]), ref=p[0], user=p[3] == "user"))
    return res


def snaps():
    if not SNAP_MENU.is_dir() or not which("snap"):
        return []
    vers = {x.split()[0]: x.split()[1] for x in out(["snap", "list"], 15).splitlines()[1:] if len(x.split()) > 1}
    res, seen = [], set()
    for f in sorted(SNAP_MENU.glob("*.desktop")):
        name = f.name.split("_")[0]
        if name in seen or not VALID.match(name) or name not in vers:
            continue
        seen.add(name)
        kv = read_desktop(f)
        res.append(item("pc", "snap:" + name, core.tr(loc(kv, "Name")) or name, "snap", vers[name], loc(kv, "Comment"),
                        icon=icon_file(kv.get("Icon")), keys=keys_of(name, kv.get("Name")), snap=name))
    return res


def find(iid):
    iid = str(iid)
    for lst in inventory().values():
        for x in lst:
            if x["id"] == iid:
                return x
    kind, _, val = iid.partition(":")
    if kind == "pkg" and VALID.match(val) and pm().installed(val):   # a package without a menu entry (from search or diagnosis)
        i = pkg_info([val]).get(val, {})
        return item("pc", iid, val, "pkg", i.get("version", ""), T(i.get("summary", ""), i.get("summary", "")), i.get("bytes", 0), keys=keys_of(val), pkg=val,
                    system=bool(i.get("system")))
    if kind == "snap" and VALID.match(val) and which("snap") and out(["snap", "list", val], 15).strip():   # the same, a Snap for the terminal
        return item("pc", iid, val, "snap", keys=keys_of(val), snap=val)
    raise OmninstallError("Esa app ya no está en la lista: vuelve a abrirla.", "That app is no longer on the list: open it again.")


# --------------------------------------------------------------------------- what Omninstall search results already are on this PC
_have = {}


def mark(results, wait=True):
    """Tick the search results already installed, with the id that removes them. Without `wait`, with the last list made (none at first)."""
    inv = inventory() if wait else _cache["data"]
    if not inv:
        return [r.update(have=None) or r for r in results]
    if _have.get("inv") is not inv:
        names = {}
        for x in inv["omninstall"] + inv["pc"]:
            names.setdefault(norm(x["name"]), x["id"])
        _have.update(inv=inv, pkgs=installed_packages(), flat={x["ref"] for x in inv["pc"] if x["kind"] == "flatpak"}, names=names,
                     omninstall={x["id"].split(":", 1)[1] for x in inv["omninstall"]},
                     refs={e["source"]["ref"]: "omninstall:" + i for i, e in Registry.all().items() if e.get("source")})
    for r in results:
        have = None
        for ref in r.get("refs", []):
            k, _, v = ref.partition(":")
            if ref in _have["refs"]:
                have = _have["refs"][ref]
            elif k in ("native", "flatpak", "snap", "web") and f"{k}.{v}" in _have["omninstall"]:   # first: the list only shows that one
                have = f"omninstall:{k}.{v}"
            elif k == "native" and v in _have["pkgs"]:
                have = "pkg:" + v
            elif k == "flatpak" and v in _have["flat"]:
                have = "flatpak:" + v
            if have:
                break
        k = norm(r.get("name", ""))
        r["have"] = have or (k and _have["names"].get(k)) or None
    return results


def forget():
    """After installing or removing something, the next list is read again."""
    _cache["at"] = 0.0


# --------------------------------------------------------------------------- leftovers and the Trash
def inside_home(p):
    p = Path(os.path.abspath(p))
    return any(p != h and h in p.parents for h in {HOME, Path(os.path.realpath(HOME))})   # on Fedora Silverblue /home is a link to /var/home


def size_of(p, limit=20000):
    """(bytes, complete) of a file or folder, counting at most `limit` entries (a disk in bad shape must not be read whole)."""
    try:
        st = os.lstat(p)
    except OSError:
        return 0, True
    if not os.path.isdir(p) or os.path.islink(p):
        return st.st_size, True
    total, n, stack = 0, 0, [str(p)]
    while stack and n < limit:
        try:
            with os.scandir(stack.pop()) as it:
                for e in it:
                    n += 1
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            total += e.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total, not stack


def sized(n, complete):
    return human(n) if complete else "≥ " + human(n)


def links_to(program, folder):
    """The links in a folder of commands that lead to that program, or into its folder."""
    top = Path(os.path.realpath(program))
    try:
        return sorted(str(p) for p in folder.iterdir() if p.is_symlink() and (Path(os.path.realpath(p)) == top or top in Path(os.path.realpath(p)).parents))
    except OSError:
        return []


def leftovers(it, others=()):
    """Files and folders the app leaves in the user's folder. `others`: keys of apps that stay installed."""
    keys = set(it.get("keys", []))
    found, kept = {}, kept_paths()

    def add(p, kind, shared=False, sure=True):
        p = Path(p)
        if str(p) in found or not (p.exists() or p.is_symlink()) or p.is_symlink() or os.path.ismount(p) or not inside_home(p) or is_kept(p, kept):
            return
        size, complete = size_of(p)
        found[str(p)] = {"path": str(p), "kind": kind, "bytes": size, "size": sized(size, complete), "shared": shared,
                         "checked": sure and not shared and complete and size < BIG, "root": False}

    for root, kind in ((HOME / ".config", "config"), (HOME / ".local/share", "data"), (HOME / ".cache", "cache"), (HOME / ".local/state", "data"), (HOME, "config")):
        try:
            names = os.listdir(root)
        except OSError:
            continue
        for n in names:
            if root == HOME and not n.startswith("."):
                continue
            k = norm(n)
            if len(k) >= 3 and k not in NEVER and k in keys:
                add(root / n, kind, k in others)
    for folder, kind in ((HOME / ".config/autostart", "autostart"), (MENU, "menu")):
        for f in sorted(folder.glob("*.desktop")) if folder.is_dir() else []:
            argv, _ = exec_argv(read_desktop(f)) if kind == "autostart" else ([], {})
            mine = keys & (keys_of(f.name[:-8]) | keys_of(os.path.basename(argv[0]) if argv else ""))
            mine = mine or any(f.name.lower().startswith(k + ".") for k in keys if len(k) >= 4)   # waydroid.com.android.contacts.desktop
            if mine and f.name != "omninstall.desktop":
                add(f, kind)
    if it["kind"] == "flatpak":
        add(HOME / ".var/app" / it["ref"], "data")
    if it["kind"] == "snap":
        add(HOME / "snap" / it["snap"], "data")
    if it["kind"] == "wine":
        drive = Path(it["prefix"]) / "drive_c"
        k = program_key(it["name"])
        for d in [*drive.glob("Program Files*"), *drive.glob("users/*/AppData/Roaming"), *drive.glob("users/*/AppData/Local")]:
            for x in (d.iterdir() if d.is_dir() else []):
                if program_key(x.name) == k and len(k) >= 3:
                    add(x, "data")
        for f in (MENU / "wine").rglob("*") if (MENU / "wine").is_dir() else []:   # Wine's menu entries: its folder or its file
            if program_key(f.name[:-8] if f.name.endswith(".desktop") else f.name) == k and len(k) >= 3 and (f.is_dir() or f.suffix == ".desktop"):
                add(f, "menu")
    if it.get("webapp"):   # the profile Mint's «Web Apps» made for it: its cookies and its session
        ice = HOME / ".local/share/ice"
        for d in (ice / "profiles", ice / "firefox", ice / "falkon", *sorted((HOME / ".var/app").glob("*/data/ice/*"))):
            add(d / it["webapp"], "data")
        add(ice / "epiphany" / ("org.gnome.Epiphany.WebApp-" + it["webapp"]), "data")
    if it["kind"] in ("menu", "steam") and it.get("real") and not it.get("root"):
        real = Path(it["real"])
        folder = real.parent
        if inside_home(real):
            # Its own folder only when it is named like the app (~/Apps/Antigravity); otherwise just the program file,
            # offered unticked: a menu entry may point into a folder of yours (~/Documents/projects/run.sh).
            def named(f):
                n = norm(f.name)
                return (inside_home(f) and f.parent != f and len(n) >= 3 and n not in NEVER and f.name.lower() not in USER_DIRS
                        and any(k in n or (len(n) >= 4 and n in k) for k in keys))
            while folder.name.lower() in ("bin", "usr", "lib", "app", "x64", "linux", "linux-x64", "lib64") and inside_home(folder.parent):
                folder = folder.parent
            if named(folder):
                while named(folder.parent):
                    folder = folder.parent
                add(folder, "program")
            else:
                add(real, "program", sure=any(k in norm(real.name) for k in keys))
    real = it.get("real", "") if it["kind"] in ("menu", "appimage") and not it.get("office") else ""
    tops = [Path("/opt", Path(real).parts[2])] if real.startswith("/opt/") and len(Path(real).parts) > 3 else [Path(real)] if re.fullmatch(r"/usr/local/bin/[^/]+", real) else []
    for top in tops:
        if top.exists() and not top.is_symlink() and not is_kept(top, kept) and not owners([str(top)]):
            size, complete = size_of(top)
            found[str(top)] = {"path": str(top), "kind": "program", "bytes": size, "size": sized(size, complete), "shared": False, "checked": False, "root": True}
    for x in it.get("main", []):
        found.pop(x, None)    # the app itself is not a leftover
    for x in found.values():   # the commands that open it go with it: alone they would point to nothing
        if x["kind"] == "program":
            x["links"] = links_to(x["path"], Path("/usr/local/bin") if x["root"] else HOME / ".local/bin")
    return sorted(found.values(), key=lambda x: (x["kind"], x["path"]))


def trash(p, asked=False):
    """Move to the Trash of the desktop (freedesktop.org spec): the user can restore it from the file manager. `asked`: the person asked for this very folder."""
    p = Path(os.path.abspath(p))
    if not inside_home(p):
        raise OmninstallError(f"{p} no está en tu carpeta personal.", f"{p} is not in your home folder.")
    if is_kept(p) and not (asked and p == office_folder()):
        raise OmninstallError.of(KEPT)
    base = HOME / ".local/share/Trash"
    (base / "files").mkdir(parents=True, exist_ok=True)
    (base / "info").mkdir(parents=True, exist_ok=True)
    full = p.name if len(os.fsencode(p.name)) < 235 else os.fsencode(p.name)[:230].decode("utf-8", "ignore")   # «.trashinfo» has to fit in 255 bytes
    name, i = full, 1
    while True:
        info = base / "info" / (name + ".trashinfo")
        try:
            with open(info, "x", encoding="utf-8") as f:
                f.write(f"[Trash Info]\nPath={quote(os.fsencode(p))}\nDeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
            break
        except FileExistsError:
            i += 1
            name = f"{full}.{i}"
    try:
        os.rename(p, base / "files" / name)
    except OSError as e:
        info.unlink()
        if e.errno != errno.EXDEV or not which("gio"):
            raise
        subprocess.run(["gio", "trash", "--", str(p)], check=True, timeout=600)


# --------------------------------------------------------------------------- preview and uninstall
def preview(iid):
    """What removing this app would do, without doing anything. The token is what /run accepts."""
    it = find(iid)
    for t, pv in list(PREVIEWS.items()):
        if time.time() - pv["at"] > 900:
            PREVIEWS.pop(t, None)
    removes, extra, simulated, blocked, warn = [], [], False, None, None
    folder, files, engine, users = office_parts(it) if it.get("office") else (None, [], None, [])
    pkg = it.get("pkg") if it["kind"] in ("pkg", "native") else engine
    if pkg and it["kind"] == "native" and gone(pkg):   # nothing left to ask the package manager: only its entry goes
        pkg = None
    if pkg:
        with ThreadPoolExecutor(2) as ex:     # each apt simulation takes seconds: both at once
            base = ex.submit(simulate, [pkg])
            more = ex.submit(simulate, [pkg], True) if pm().name == "apt" else None
            removes, simulated = base.result()
            with_orphans = more.result()[0] if more else []
        extra = [x for x in with_orphans if x not in removes]
        info = pkg_info(removes + extra)
        bad = [x for x in removes if info.get(x, {}).get("system") or PROTECTED.match(x)]
        if bad:
            blocked = T(f"No se puede: quitarlo se llevaría partes que el sistema necesita ({', '.join(bad[:8])}).",
                        f"Not possible: removing it would take parts the system needs ({', '.join(bad[:8])}).")
        extra = [x for x in extra if not (info.get(x, {}).get("system") or PROTECTED.match(x))]
        if simulated and not removes:
            blocked = T("El gestor de paquetes dice que no hay nada que quitar.", "The package manager says there is nothing to remove.")
    asked = bool(it.get("kept") or it.get("office"))   # what was here before goes only from its own card, and never along with another app
    if not asked and set(owners(kept_paths()).values()) & set(removes + [pkg]):
        blocked = KEPT
    inv = inventory()
    main = it.get("main", [])
    if it.get("office"):
        main = [*([f"{folder} ({sized(*size_of(folder))})"] if folder else []), *([str(WINECX)] if WINECX.is_dir() and not users else []), *files, *(p for p in main if inside_home(p))]
        warn = T("Es el Office que ya tenías antes de Omninstall: Word, Excel y los demás dejarán de estar. Su carpeta va a la Papelera con lo que hubiera guardado dentro; "
                 "tu carpeta Documentos no se toca. Para volver a tenerlo habría que instalarlo otra vez.",
                 "It is the Office you had before Omninstall: Word, Excel and the others will be gone. Its folder goes to the Trash with anything saved inside it; "
                 "your Documents folder is not touched. To have it again you would have to install it again.")
        if users:
            warn = core.joined(" ", warn, T(f"Su motor ({WINECX}) se queda, porque también lo usa: {', '.join(users)}.", f"Its engine ({WINECX}) stays, because this uses it too: {', '.join(users)}."))
    elif asked and it["kind"] != "menu":   # another program that borrows its Wine only loses its menu entry
        warn = T("Ya estaba en tu PC antes de Omninstall y tu Office funciona con ello. Quítalo solo si ya no lo quieres.", "It was on your PC before Omninstall and your Office works with it. Remove it only if you no longer want it.")
    elif it["kind"] == "adopted" and any(x.get("office") for x in inv["pc"]):
        warn = T("Solo se quita de «Mis apps»: tu Office sigue instalado. Para desinstalarlo de verdad, búscalo en «Ya estaban en tu PC».",
                 "It only leaves «My apps»: your Office stays installed. To really uninstall it, look for it in «Already on your PC».")
    e = (Registry.all().get(it["id"].split(":", 1)[1]) or {}) if it["group"] == "omninstall" else {}
    lost = __import__("windows").vm_lost(e) if e.get("kind") == "vm" else None
    warn = warn or lost
    own = e.get("pkgs", [])   # Waydroid, Darling…: their packages go too
    apps = it.get("programs") or []
    whole = [it["name"], *(x for x in apps if x != it["name"])] if it["group"] == "omninstall" and it["kind"] != "adopted" and len(apps) > 1 else [it["name"]]   # Photoshop leaves with Creative Cloud
    going = {it["id"]} | {"pkg:" + x for x in removes + own}
    others = {k for x in inv["omninstall"] + inv["pc"] if x["id"] not in going for k in x.get("keys", [])}
    left = leftovers(it, others)
    token = secrets.token_hex(12)
    PREVIEWS[token] = {"at": time.time(), "item": it, "removes": removes, "extra": extra, "blocked": blocked, "asked": asked, "lost": lost, "left": {str(i): x for i, x in enumerate(left)}}
    return {"token": token, "item": {k: v for k, v in it.items() if k not in ("keys",)}, "removes": removes, "extra": extra, "simulated": simulated,
            "blocked": blocked, "warn": warn, "lost": lost, "confirm": bool(asked or lost or len(removes) > 1), "main": main, "goes": [*removes, *main] if asked else removes or main or whole, "steps": [s.title for s in uninstall_steps(it, [])],
            "commands": [s.preview() for s in uninstall_steps(it, []) if s.preview()],
            "leftovers": [dict(x, key=str(i)) for i, x in enumerate(left)], "total": human(sum(x["bytes"] for x in left))}


def remove_argv(pkg, orphans):
    if not pm().t:
        raise OmninstallError("Omninstall no conoce el gestor de paquetes de este sistema.", "Omninstall does not know this system's package manager.")
    return [*pm().t["remove"], *(["--autoremove"] if orphans and pm().name == "apt" else []), pkg]


def uninstall_steps(it, orphans):
    k = it["kind"]
    if it.get("office"):
        return office_steps(it, orphans)
    if it["group"] == "omninstall":
        import android
        import apple
        import linux
        import windows
        e = Registry.all().get(it["id"].split(":", 1)[1])
        if not e:
            raise OmninstallError("Esa app ya no está en la lista.", "That app is no longer on the list.")
        kind = e["kind"]
        steps = (windows.uninstall(e) if kind in ("windows", "office", "vm", "bottles", "adopted") else android.uninstall(e) if kind in ("android", "waydroid", "waydroid-app")
                 else apple.uninstall(e) if kind in ("darling", "mac") else linux.uninstall(e))
        if kind == "native" and orphans and pm().name == "apt":
            steps.insert(1, Step(T("Quitar las piezas que ya nadie usa", "Remove the pieces nobody uses any more"), root=[pm().t["orphans"]], ok=pm().ok))
        return steps
    if k == "pkg":
        return [Step(T(f"Desinstalar {it['name']}", f"Uninstall {it['name']}"), root=[remove_argv(it["pkg"], orphans)], ok=pm().ok)]
    if k == "flatpak":
        argv = ["flatpak", "uninstall", "-y", "--noninteractive", "--user" if it.get("user") else "--system", it["ref"]]
        import linux
        return [Step(T("Quitar con Flatpak", "Remove with Flatpak"), argv if it.get("user") else None, root=None if it.get("user") else [argv]),
                Step(T("Quitarle los archivos que se le pasaron", "Take back the files it was handed"), fn=lambda ctx: linux.drop_documents(ctx, it["ref"]))]
    if k == "snap":
        import linux
        return [linux.snap_remove(it["snap"])]
    if k == "wine":
        if not it.get("wine"):
            raise OmninstallError("Hace falta Wine para quitar este programa de Windows.", "Wine is needed to remove this Windows program.")
        env = {"WINEPREFIX": it["prefix"], "WINEDEBUG": "-all"}
        quiet = win_command(it.get("quiet") or "")
        if quiet:   # the program says how to remove it without questions (Inno Setup, MSI…)
            return [Step(T("Desinstalar con su propio desinstalador, sin preguntas", "Uninstall with its own uninstaller, without questions"), [it["wine"], *quiet],
                         fn=lambda ctx: wine_uninstall(ctx, it, [it["wine"], *quiet], env))]
        return [Step(T("Abrir el desinstalador del programa (sigue sus pasos)", "Open the program's own uninstaller (follow its steps)"), [it["wine"], "uninstaller", "--remove", it["key"]],
                     fn=lambda ctx: wine_uninstall(ctx, it, [it["wine"], "uninstaller", "--remove", it["key"]], env))]
    steps = []
    if k == "steam":
        steps.append(Step(T("Pedir a Steam que lo desinstale (confírmalo en Steam)", "Ask Steam to uninstall it (confirm it in Steam)"), fn=lambda ctx: steam_uninstall(ctx, it["game"])))
    user = [p for p in it.get("main", []) if inside_home(p)]
    system = [p for p in it.get("main", []) if SYSTEM_ENTRY.fullmatch(p)]
    if system:
        steps.append(Step(T("Quitar su acceso del menú del sistema", "Remove its entry from the system menu"), root=[["rm", "-f", "--", *system]]))
    if user:
        steps.append(Step(T("Mandar la app a la Papelera", "Move the app to the Trash"), fn=lambda ctx: [trash(p) for p in user if os.path.lexists(p)]))
    return steps


def wine_uninstall(ctx, it, argv, env):
    """The program's own uninstaller, in its box (it is that program's code). Its exit code says little, and many go on in a second
    process: it is gone when Windows no longer lists it. Closed half way, it is still installed and none of its data may go."""
    import jail
    import windows
    windows.wine_run(ctx, it["prefix"], argv, env, ok=range(256))
    ctx.progress(None, T("Sigue los pasos de su desinstalador. Si lo has cerrado, pulsa Cancelar.", "Follow the steps of its uninstaller. If you closed it, press Cancel."))
    end = time.time() + ASK_WAIT
    while any(p["key"] == it["key"] for p in wine_programs(it["prefix"])):   # Wine writes it down every 30 seconds and when it closes
        ctx.check()
        if not jail.alive(it["prefix"]) or time.time() > end:
            if any(p["key"] == it["key"] for p in wine_programs(it["prefix"])):   # it may have been written as it closed
                raise OmninstallError(f"{it['name']} sigue instalado: su desinstalador se canceló o falló. No se ha borrado nada suyo.",
                                      f"{it['name']} is still installed: its uninstaller was cancelled or failed. Nothing of it was deleted.")
        time.sleep(0.5)


def steam_libs():
    """The folders where Steam keeps games, also on other disks."""
    libs = {}
    for base in (HOME / d for d in (".local/share/Steam", ".steam/steam", ".var/app/com.valvesoftware.Steam/.local/share/Steam")):
        libs[os.path.realpath(base)] = True
        try:
            text = (base / "steamapps/libraryfolders.vdf").read_text("utf-8", "replace")
        except OSError:
            continue
        libs.update((os.path.realpath(p), True) for p in re.findall(r'"path"\s+"(/[^"]*)"', text))
    return list(libs)


def steam_notes(game):
    """Steam's note of that game in each of its libraries: while there is one, the game is installed."""
    return [n for n in (os.path.join(d, f"steamapps/appmanifest_{game}.acf") for d in steam_libs()) if os.path.exists(n)]


def steam_uninstall(ctx, game):
    """Only Steam removes its games, after asking. The game is gone when its note is; if you say no, nothing else goes either."""
    notes = steam_notes(game)
    if not notes:
        away = [d for d in steam_libs() if not d.startswith(str(HOME) + "/") and not os.path.isdir(d)]
        if away:   # a disk that is not plugged in: the game may well be there
            raise OmninstallError(f"El juego puede estar en un disco que ahora no está conectado: {', '.join(away)}. Conéctalo y vuelve a probar.",
                                  f"The game may be on a disk that is not connected now: {', '.join(away)}. Connect it and try again.")
        ctx.log(T("Steam ya no lo tiene instalado.", "Steam no longer has it installed."))
        return
    flat = "/.var/app/" in notes[0] or not which("steam")
    argv = ["flatpak", "run", "com.valvesoftware.Steam"] if flat and which("flatpak") else [which("steam")]
    if not argv[0]:
        raise OmninstallError(f"Steam no está en este PC, pero el juego sí: {os.path.dirname(notes[0])}", f"Steam is not on this PC, but the game is: {os.path.dirname(notes[0])}")
    core.launch([*argv, f"steam://uninstall/{game}"])
    ctx.progress(None, T("Confírmalo en la ventana de Steam. Si has dicho que no, pulsa Cancelar.", "Confirm it in Steam's window. If you said no, press Cancel."))
    end = time.time() + ASK_WAIT
    while steam_notes(game):
        ctx.check()
        if time.time() > end:
            raise OmninstallError("Steam no lo ha desinstalado: sigue en su biblioteca. No se ha borrado nada suyo.", "Steam did not uninstall it: it is still in its library. Nothing of it was deleted.")
        time.sleep(1)


def run(token, chosen, orphans=False, confirmed=False):
    """(title, steps) of the uninstall the user saw in the preview `token`, with the leftovers they ticked."""
    pv = PREVIEWS.pop(str(token), None)
    if not pv or time.time() - pv["at"] > 900:
        raise OmninstallError("La vista previa ha caducado: vuelve a pulsar «Desinstalar».", "The preview has expired: press «Uninstall» again.")
    if pv["blocked"]:
        raise OmninstallError.of(pv["blocked"])
    if pv.get("asked") and confirmed is not True:
        raise OmninstallError("Esto ya estaba en tu PC antes de Omninstall: confirma antes que lo quieres quitar.", "This was on your PC before Omninstall: confirm first that you want to remove it.")
    if pv.get("lost") and confirmed is not True:
        raise OmninstallError.of(pv["lost"])
    if len(pv["removes"]) > 1 and confirmed is not True:
        raise OmninstallError("Se quitarán varios paquetes: confírmalo antes.", "Several packages will be removed: confirm it first.")
    it = pv["item"]
    had = bool(it.get("office")) and office_folder().is_dir()
    steps = uninstall_steps(it, pv["extra"] if orphans else [])
    picked = [pv["left"][k] for k in dict.fromkeys(map(str, chosen)) if k in pv["left"]]   # only what the preview found
    root = [p for x in picked for p in [x["path"], *x.get("links", [])] if x["root"] and re.fullmatch(r"/opt/[^/]+|/usr/local/bin/[^/]+", p) and not is_kept(p)]
    user = [x for x in picked if not x["root"]]
    if root:
        steps.append(Step(T("Borrar su carpeta del sistema", "Delete its system folder"), root=[["rm", "-rf", "--one-file-system", "--", *root]]))

    def sweep(ctx):
        n, freed = 0, 0
        for x in user:
            p = Path(x["path"])
            if not os.path.lexists(p):
                continue
            if p.is_symlink() or not inside_home(p):
                ctx.log(f"! {p}")
                continue
            try:
                trash(p)
                for link in x.get("links", []):
                    if os.path.islink(link):
                        trash(link)
                        ctx.log(f"🗑 {link}")
            except (OSError, subprocess.SubprocessError, OmninstallError) as e:   # one stubborn leftover must not stop the others
                ctx.log(f"! {p}: {e}")
                continue
            ctx.log(f"🗑 {p}")
            n, freed = n + 1, freed + x["bytes"]
        forget()
        core.refresh_menu()
        said = [T(f"{it['name']} se ha desinstalado.", f"{it['name']} was uninstalled.")]
        if had:
            said.append(T("Su carpeta está en la Papelera: vacíala para recuperar el espacio.", "Its folder is in the Trash: empty it to get the space back."))
        if n:
            said.append(T(f"En la Papelera, por si quieres recuperar algo: {n} {'resto' if n == 1 else 'restos'} ({human(freed)}).",
                          f"In the Trash, in case you want something back: {n} {'leftover' if n == 1 else 'leftovers'} ({human(freed)})."))
        ctx.result = {"message": core.joined(" ", *said)}
    if it["group"] == "omninstall":
        steps.append(Step(T("Quitar los motores que ya no usa ninguna app", "Remove the engines no app uses any more"), fn=core.drop_unused_engines))
    import linux
    if it["group"] == "omninstall" and it["kind"] in ("vm", "box") and linux.brought(file=linux.TOOLS):
        steps.append(Step(T("Quitar las herramientas de contenedores que trajo Omninstall, si ya nadie las usa", "Remove the container tools Omninstall brought, if nobody uses them"),
                          fn=linux.drop_container_tools, optional=True))
    if linux.brought():   # GNOME Platform, GL, codecs… that came with an app and nobody uses any more; never the person's own
        steps.append(Step(T("Quitar los runtimes de Flatpak que trajo Omninstall y ya nadie usa", "Remove the Flatpak runtimes Omninstall brought that nobody uses"), fn=linux.drop_unused_runtimes))
    steps.append(Step(T("Mandar los restos a la Papelera", "Move the leftovers to the Trash"), fn=sweep))
    return it["name"], steps


__all__ = ["inventory", "preview", "run", "mark", "forget", "leftovers", "trash", "wine_programs", "PROTECTED"]
