# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Adobe's programs (Photoshop, Illustrator, Premiere…) with their official installer and the person's own Adobe account.

Measured in December 2026: on the usual Wine, Adobe's installer opens its window and stays on «Loading…». LinDobe, a free project that
packs a Wine made for it as a Flatpak, reaches Adobe's «Sign in». LinDobe asks for the whole home folder and for running orders on the
PC: Omninstall takes that away before it starts for the first time, and writes the menu entries itself.
"""
import configparser
import functools
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import formats as F
from core import (DOWNLOADS, HOME, ICONS, Job, OmninstallError, Registry, Route, Step, T, desktop_entry, download, human, joined, launch, new_types, out, own_command,
                  remove_paths, slug, type_of)
from linux import flatpak_ready, flatpak_run
from system import ARCH, cpu_has, free_gb
from windows import own_dir, release, vm_route, web_app

ID, REPO = "io.github.le_birnes.LinDobe", "le-birnes/LinDobe"
APP, NAME = "flatpak." + ID, "Adobe Creative Cloud"
BOX = HOME / ".var/app" / ID
PREFIX = BOX / "data/lindobe/prefix"
SETUP = BOX / "data/Set-Up.exe"
LINDOBE = ["flatpak", "run", "--user", "--command=lindobe", ID]
OPENER = BOX / "data/omninstall-open.py"
FROM_MENU = '[ -x "$0" ] && exec "$0" adobe; exec "$@"'   # if Omninstall leaves and the apps stay, it still opens
OFFICIAL = "https://prod-rel-ffc-ccm.oobesaas.adobe.com/adobe-ffc-external/core/v1/wam/download?sapCode=KCCC&productName=Creative%20Cloud&os=win"
SHARED = ("xdg-download", "xdg-pictures", "xdg-videos", "xdg-music")   # what its programs see of yours; the rest, with «Open with»
CLOUD = "Adobe Creative Cloud/ACC/Creative Cloud.exe"
LOOK = 20   # seconds between looks at what Creative Cloud has installed
# LinDobe's order, its file in Program Files/Adobe, where it goes in the menu, what it opens
PROGRAMS = [
    ("photoshop", "Adobe Photoshop 20[0-9][0-9]/Photoshop.exe", "Graphics;2DGraphics;RasterGraphics;", "psd psb png jpg tif"),
    ("illustrator", "Adobe Illustrator 20[0-9][0-9]/Support Files/Contents/Windows/Illustrator.exe", "Graphics;2DGraphics;VectorGraphics;", "ai eps svg pdf"),
    ("indesign", "Adobe InDesign 20[0-9][0-9]/InDesign.exe", "Graphics;Publishing;", "indd idml"),
    ("incopy", "Adobe InCopy 20[0-9][0-9]/InCopy.exe", "Graphics;Publishing;", "icml"),
    ("premiere", "Adobe Premiere Pro 20[0-9][0-9]/Adobe Premiere Pro.exe", "AudioVideo;Video;AudioVideoEditing;", "prproj"),
    ("aftereffects", "Adobe After Effects 20[0-9][0-9]/Support Files/AfterFX.exe", "AudioVideo;Video;AudioVideoEditing;", "aep"),
    ("audition", "Adobe Audition 20[0-9][0-9]/Adobe Audition.exe", "AudioVideo;Audio;AudioVideoEditing;", "sesx wav mp3 flac"),
    ("encoder", "Adobe Media Encoder 20[0-9][0-9]/Adobe Media Encoder.exe", "AudioVideo;Video;", ""),
    ("animate", "Adobe Animate 20[0-9][0-9]/Animate.exe", "Graphics;2DGraphics;VectorGraphics;", "fla"),
    ("bridge", "Adobe Bridge 20[0-9][0-9]/Adobe Bridge.exe", "Graphics;Viewer;", ""),
    ("lightroomclassic", "Adobe Lightroom Classic/Lightroom.exe", "Graphics;Photography;", "lrcat"),
    ("lightroom", "Adobe Lightroom CC/lightroom.exe", "Graphics;Photography;", ""),
    ("acrobat", "Acrobat DC/Acrobat/Acrobat.exe", "Office;Viewer;", "pdf"),
]


# Goes inside the box. LinDobe closes by force a program that is open «without a window» before opening the next document, and it only sees
# the windows that are neither minimized nor in a frame of the desktop: seen in December 2026, with the window in plain sight. What was not
# saved would be lost. So this one looks well, and what is alive receives the document instead («lindobe run» closes nothing).
OPEN = """import os
import subprocess
import sys

cmd, exe, files = sys.argv[1], sys.argv[2], sys.argv[3:]
name = exe.replace("\\\\", "/").rsplit("/", 1)[-1].lower()


def running():
    try:
        return name in subprocess.run(["lindobe", "pipe", "tasklist"], stdout=subprocess.PIPE, timeout=60).stdout.decode("utf-8", "replace").lower()
    except (OSError, subprocess.SubprocessError):
        return True


def has_window():
    try:
        from Xlib import X, display
        d = display.Display()
        state, todo = d.intern_atom("WM_STATE"), [d.screen().root]
        while todo:
            w = todo.pop()
            try:
                c, s = w.get_wm_class(), w.get_full_property(state, X.AnyPropertyType)
                if c and name in [x.lower() for x in c] and s and s.value[0]:   # 1: in sight, 3: minimized
                    return True
                todo += w.query_tree().children
            except Exception:   # it closed while it was being looked at
                pass
        return False
    except Exception:   # it cannot be known: nothing is closed
        return True


alive = cmd != "run" and running() and (cmd == "cc" or has_window())   # Creative Cloud goes on installing with its window closed
os.execvp("lindobe", ["lindobe", "run", exe, *files] if cmd == "run" or alive else ["lindobe", cmd, *files])
"""


def is_installer(card):
    """The small official installer of Creative Cloud, Photoshop… Acrobat Reader and other programs of Adobe have a normal one."""
    said = [str((card.get(k) or {}).get("en", "") if isinstance(card.get(k), dict) else card.get(k) or "") for k in ("publisher", "description")]
    return card.get("kind") == "exe" and said[0].startswith("Adobe") and said[1] == "Adobe Installer"


# --------------------------------------------------------------------------- what this PC can do
VULKAN = """
import ctypes as c
class Info(c.Structure):
    _fields_ = [("type", c.c_uint32), ("next", c.c_void_p), ("flags", c.c_uint32), ("app", c.c_void_p), ("n", c.c_uint32), ("layers", c.c_void_p), ("m", c.c_uint32), ("exts", c.c_void_p)]
vk, inst, n = c.CDLL("libvulkan.so.1"), c.c_void_p(), c.c_uint32()
if vk.vkCreateInstance(c.byref(Info(type=1)), None, c.byref(inst)) == 0:
    vk.vkEnumeratePhysicalDevices(inst, c.byref(n), None)
    cards = (c.c_void_p * n.value)()
    vk.vkEnumeratePhysicalDevices(inst, c.byref(n), cards)
    for card in cards:
        p = (c.c_uint32 * 1024)()
        vk.vkGetPhysicalDeviceProperties(c.c_void_p(card), p)
        if p[4] != 4:   # 4: a processor pretending to be a graphics card
            print(p[0] >> 22 & 127, p[0] >> 12 & 1023)
"""


@functools.lru_cache(1)
def vulkan():
    """The highest Vulkan of the graphics cards, as (1, 3), or None if it cannot be known. In another process: a bad driver takes it down."""
    try:
        p = subprocess.run([sys.executable, "-I", "-c", VULKAN], capture_output=True, text=True, timeout=20, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return max((tuple(map(int, x.split())) for x in p.stdout.splitlines() if re.fullmatch(r"\d+ \d+", x)), default=None)


def lacks():
    """What Adobe asks for and this PC does not have, said before downloading anything."""
    if not cpu_has("avx2"):
        return T("Ojo: el procesador de este PC no tiene AVX2. Sin él, Adobe no deja instalar Photoshop 2025 ni posteriores, tampoco en un Windows de verdad.",
                 "Careful: this PC's processor has no AVX2. Without it, Adobe does not let you install Photoshop 2025 or later, not even on a real Windows.")
    v = vulkan()
    if v and v < (1, 3):
        return T(f"Ojo: la gráfica de este PC llega a Vulkan {v[0]}.{v[1]} y hace falta 1.3: puede que sus programas no se vean bien.",
                 f"Careful: this PC's graphics card reaches Vulkan {v[0]}.{v[1]} and 1.3 is needed: its programs may not display well.")
    return None


def there():
    return bool(shutil.which("flatpak")) and subprocess.run(["flatpak", "info", "--user", ID], capture_output=True, timeout=30, check=False).returncode == 0


def why_not():
    if ARCH != "x86_64":
        return T("Solo en procesadores Intel o AMD de 64 bits.", "Only on 64-bit Intel or AMD processors.")
    if APP in Registry.all():
        return None
    if there():   # the person's own: neither its permissions nor its programs are Omninstall's business
        return T("Ya tienes LinDobe en este PC: abre los programas de Adobe desde ahí.", "You already have LinDobe on this PC: open Adobe's programs from there.")
    if free_gb() < 30:
        return T(f"Hacen falta 30 GB libres y quedan {free_gb():.0f}.", f"It needs 30 GB free and {free_gb():.0f} are left.")
    return None


# --------------------------------------------------------------------------- install
def close_box(ctx):
    """LinDobe asks for your whole home, your disks and to run orders outside its box. Whatever this version asks for is taken away, and it only
    gets the folders of creative work and the graphics card. Then it is checked: if anything were left open, nothing starts."""
    def ask(what):
        c = configparser.ConfigParser(interpolation=None, strict=False, delimiters=("=",))
        c.optionxform = str
        c.read_string(out(["flatpak", "info", "--user", what, ID], 30))
        files = {x.rsplit(":", 1)[0] if re.search(r":(ro|rw|create)$", x) else x for x in c.get("Context", "filesystems", fallback="").split(";") if x and x[0] != "!"}
        buses = [{k for k, v in (c.items(s) if c.has_section(s) else ()) if v in ("talk", "own") and not k.startswith(ID)} for s in ("Session Bus Policy", "System Bus Policy")]
        return files, buses[0] - {"org.freedesktop.Notifications"}, buses[1]
    files, session, system = ask("--show-metadata")
    ctx.run(["flatpak", "override", "--user", *(f"--nofilesystem={x}" for x in sorted(files)), *(f"--no-talk-name={x}" for x in sorted(session)),
             *(f"--system-no-talk-name={x}" for x in sorted(system)), "--nodevice=all", "--device=dri", *(f"--filesystem={x}" for x in SHARED), ID])
    files, session, system = ask("--show-permissions")
    if files - set(SHARED) or session or system:
        raise OmninstallError("No se han podido recortar los permisos de LinDobe: no se abre.", "LinDobe's permissions could not be cut down: it will not be opened.")


def clear(ctx):
    """Out with it, its permissions and its Windows (a job that failed: there is nothing of yours in it yet)."""
    for argv in (["kill", ID], ["uninstall", "--user", "-y", "--noninteractive", ID], ["override", "--user", "--reset", ID]):
        subprocess.run(["flatpak", *argv], capture_output=True, timeout=300, check=False)
    ctx.log(f"🗑 {BOX}")
    shutil.rmtree(BOX, ignore_errors=True)


def put(f, data):
    """A file of Omninstall's in its box. What runs in there could leave in its place a link to a file of yours: it is never followed."""
    own_dir(BOX, "data")
    f.unlink(missing_ok=True)
    with open(f, "xb") as h:
        h.write(data)


def steps(card=None, renew=False):
    """renew: only a newer LinDobe, without opening anything."""
    def get(ctx):
        tag, files = release(REPO)
        a = next((a for a in files if a["name"].endswith(".flatpak")), None)
        if not a or not a.get("digest"):
            raise OmninstallError("No se pudo descargar LinDobe. Comprueba la conexión.", "LinDobe could not be downloaded. Check your connection.")
        new = not there()
        ctx.data["adobe"] = tag, new or Registry.all().get(APP, {}).get("version") != tag
        if ctx.data["adobe"][1]:
            f = download(ctx, a["browser_download_url"], DOWNLOADS / f"lindobe-{slug(tag)}.flatpak", a["digest"])
            flatpak_run(ctx, ["flatpak", "install", "--user", "-y", "--noninteractive", str(f)])
            f.unlink()
            if new:
                ctx.undo.append(lambda: clear(ctx))
        close_box(ctx)

    def make(ctx):
        if ctx.data["adobe"][1] or not (PREFIX / "drive_c").is_dir():
            ctx.run([*LINDOBE, "setup"])

    def note(ctx):
        tag = ctx.data["adobe"][0]
        Registry.put(APP, **{**Registry.all()[APP], "version": tag, "source": origin(tag)})
        ctx.result = {"app": APP, "message": T(f"{NAME}: al día.", f"{NAME}: up to date.")}

    def start(ctx):
        data = Path(card["path"] if card else download(ctx, OFFICIAL, DOWNLOADS / "adobe-setup.exe")).read_bytes()   # no fingerprint of it: always the one Adobe gives today
        if data[:2] != b"MZ":
            raise OmninstallError("Adobe no ha dado su instalador. Prueba más tarde.", "Adobe did not hand over its installer. Try later.")
        SETUP.parent.mkdir(parents=True, exist_ok=True)
        put(SETUP, data)
        Registry.put(APP, name=NAME, kind="flatpak", ref=ID, version=ctx.data["adobe"][0], source=origin(ctx.data["adobe"][0]), launch=[own_command(), "adobe"], paths=[str(BOX)],
                     description=T("Photoshop, Illustrator, Premiere… con tu cuenta de Adobe.", "Photoshop, Illustrator, Premiere… with your Adobe account."))
        menu()
        launch([own_command(), "adobe"])
        ctx.result = {"app": APP, "message": T("Se abre el instalador de Adobe: inicia sesión con tu cuenta e instala lo que quieras. Cada programa aparecerá solo en tu menú.",
                                               "Adobe's installer opens: sign in with your account and install what you want. Each program will appear in your menu by itself.")}
    return [*flatpak_ready(), Step(T("Descargar LinDobe y quitarle los permisos que sobran", "Download LinDobe and take away the permissions it does not need"), fn=get),
            Step(T("Preparar su Windows (de 10 a 20 minutos)", "Prepare its Windows (10 to 20 minutes)"), [*LINDOBE, "setup"], fn=make),
            Step(T("Actualizar", "Update"), fn=note) if renew else
            Step(T("Abrir el instalador oficial de Adobe", "Open Adobe's official installer"), fn=start)]


def origin(tag):
    return {"ref": "special:adobe", "mark": tag, "route": "adobe"}


def routes(card=None):
    note = T("Con su instalador oficial y tu cuenta de Adobe (de pago, o la prueba de 7 días). Usa LinDobe, un proyecto libre todavía joven. Unos 25 GB.",
             "With its official installer and your Adobe account (paid, or the 7-day trial). It uses LinDobe, a free project that is still young. About 25 GB.")
    lack = lacks()
    web = Route("photopea", T("Photopea, en la web, como app", "Photopea, on the web, as an app"), T("Parecido a Photoshop: abre y edita .psd en cualquier PC. Gratis, con anuncios.", "Similar to Photoshop: it opens and edits .psd on any PC. Free, with ads."),
                "best" if lack else "good", lambda o: web_app("web.photopea", "Photopea", "https://www.photopea.com/", "Graphics;"))
    return [Route("adobe", T("Programas de Adobe en Linux", "Adobe's programs on Linux"), joined(" ", note, lack) if lack else note, "manual" if lack else "experimental", lambda o: steps(card, o.get("renew") is True), why_not()),
            web, vm_route(card)]


# --------------------------------------------------------------------------- like any other program of the system
def installed():
    """[(order, name, file, categories, extensions)] of the Adobe programs that are there now: the newest of each."""
    base = PREFIX / "drive_c/Program Files/Adobe"
    res = []
    for cmd, where, cats, exts in PROGRAMS:
        exe = max((p for p in base.glob(where) if p.is_file()), default=None)
        if exe:
            res.append((cmd, exe.relative_to(base).parts[0], exe, cats, exts.split()))
    return res


def opening(cmd, exe, forward=()):
    """The order that opens one of its programs, by way of OPEN."""
    drive = PREFIX / "drive_c"
    return ["flatpak", "run", "--user", *forward, "--command=python3", ID, str(OPENER), cmd, "C:\\" + "\\".join(exe.relative_to(drive).parts) if drive in exe.parents else str(exe)]


def menu():
    """An entry in the menu for each program that Creative Cloud has installed, with its icon and «Open with»; the ones that left lose it."""
    e = Registry.all().get(APP)
    if not e:
        return
    if OPENER.parent.is_dir() and (OPENER.is_symlink() or not OPENER.is_file() or OPENER.read_bytes() != OPEN.encode()):
        put(OPENER, OPEN.encode())
    cloud = PREFIX / "drive_c/Program Files/Adobe" / CLOUD
    items = [("", NAME, cloud if cloud.is_file() else SETUP, "Graphics;", []), *installed()]
    if [str(x[2]) for x in items] == e.get("seen") and all(map(os.path.exists, e["paths"])):
        return
    paths, progs = [str(BOX)], []
    for cmd, title, exe, cats, exts in items:
        sid = "adobe." + cmd if cmd else APP
        try:
            pic = F.pe_icon(str(exe))
        except OSError:
            pic = None
        icon = ICONS / f"{slug(sid)}.{pic[0]}" if pic else None
        if pic:
            icon.parent.mkdir(parents=True, exist_ok=True)
            icon.write_bytes(pic[1])
            paths.append(str(icon))
        argv = opening(cmd, exe, ["--file-forwarding"]) if cmd else ["sh", "-c", FROM_MENU, own_command(), *opening("cc" if exe == cloud else "run", exe)]
        mine, types = new_types(sid, title, exts)
        paths += [types] if types else []
        paths.append(str(desktop_entry(sid, title, argv, icon, "Adobe", cats, exe.name.lower(), field="@@ %F @@" if cmd else "",
                                       mime=[*mine, *(t for t in map(type_of, exts) if t)], owner=APP)))
        progs.append({"name": title, "launch": argv, "icon": str(icon) if icon else None})
    Registry.put(APP, **{**e, "paths": paths, "programs": progs, "icon": progs[0]["icon"], "seen": [str(x[2]) for x in items]})
    remove_paths(Job(T("", ""), []), [p for p in e["paths"] if p not in paths])


def open_cloud():
    """From the menu: Creative Cloud (the first time, Adobe's installer). While it is open, what it installs appears in the menu."""
    cloud = PREFIX / "drive_c/Program Files/Adobe" / CLOUD
    menu()
    p = subprocess.Popen(opening("cc", cloud) if cloud.is_file() else opening("run", SETUP))
    while p.poll() is None or ID in out(["flatpak", "ps", "--columns=application"], 30, fail="").split():   # it goes on inside after its first window
        time.sleep(LOOK)
        menu()
    return p.returncode


def leave(ctx):
    """After Flatpak removed it: its permissions, and its Windows to the Trash (it may hold documents of yours)."""
    from uninstaller import size_of, trash
    subprocess.run(["flatpak", "kill", ID], capture_output=True, timeout=30, check=False)
    subprocess.run(["flatpak", "override", "--user", "--reset", ID], capture_output=True, timeout=30, check=False)
    if BOX.is_dir():
        ctx.log(f"🗑 {BOX} · {human(size_of(BOX)[0])}")
        trash(BOX)
