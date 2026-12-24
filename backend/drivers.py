# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""The drivers of this PC: which one each device uses, its version, whose it is, whether it is up to date, and how to update it.

Looking never changes anything. What is there comes from the kernel itself (/sys, modinfo) and the names from udev; what is new
comes from the official channel of each piece: the package manager of the distro, `ubuntu-drivers` and `fwupd` (LVFS).
Nothing is «up to date» unless the lists that say so were read, and recently: otherwise the answer is «not known».
"""
import json
import os
import re
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import core
from core import OmninstallError, Step, T, lenient, out, settings, tr, which
from system import APT, APT_STATE, VALID, pm

SYS, PROC, MODULES, DKMS, BOOT = map(Path, ("/sys", "/proc", "/lib/modules", "/var/lib/dkms", "/boot"))
LVFS = Path("/var/lib/fwupd/metadata")
WEEK = 7 * 86400
KINDS = {
    "gpu": T("Gráfica", "Graphics"), "wifi": T("Wi-Fi", "Wi-Fi"), "net": T("Red por cable", "Wired network"), "bluetooth": T("Bluetooth", "Bluetooth"),
    "audio": T("Sonido", "Sound"), "camera": T("Cámara y vídeo", "Camera and video"), "disk": T("Discos", "Storage"),
    "input": T("Teclado, ratón y táctil", "Keyboard, mouse and touch"), "reader": T("Lector de tarjetas", "Card reader"),
    "printer": T("Impresora", "Printer"), "npu": T("Acelerador de IA", "AI accelerator"), "usb": T("Puertos USB", "USB ports"),
    "other": T("Otro dispositivo", "Other device"), "board": T("Placa base", "Motherboard")}
# The packages that carry drivers, in the order they are looked up: «linux-firmware-nvidia…» is firmware, «linux-modules-nvidia…» is NVIDIA's.
GROUPS = [
    ("microcode", r"((intel|amd64)-microcode|microcode_ctl|ucode-(intel|amd)|(intel|amd)-ucode(-firmware)?|linux-firmware-amd)$", T("Microcódigo del procesador", "Processor microcode")),
    ("firmware", r"(linux-firmware|kernel-firmware|alsa-(sof-)?firmware|sof-firmware|firmware-(?!manager|updater|packager)|wireless-regdb).*|(?!python)[a-z0-9]+(-[a-z0-9]+)?-firmware$", T("Firmware de los dispositivos", "Device firmware")),
    ("nvidia", r"(?!.*(container|cuda-toolkit|docker)).*nvidia.*", T("Driver de NVIDIA", "NVIDIA driver")),
    ("kernel", r"linux-(image|modules|headers|generic|lowlatency|oem|virtual|raspi|aws|azure|gcp|kvm|signed)(-.*)?$|linux(\d[\d.]*)?(-(lts|zen|hardened|rt|rt-lts|virt|edge|rpi\d?|aarch64|xanmod.*|cachyos.*))?(-headers|-dev)?$"
               r"|kernel(-(core|modules|modules-core|modules-extra|default|default-base|longterm|uek|uek-core|lt|ml|devel|headers))?$", T("Kernel de Linux (trae casi todos los drivers)", "Linux kernel (it brings most drivers)")),
    ("mesa", r"(mesa|libgl1-mesa|libglx-mesa|libegl-mesa|libglapi-mesa|libgbm1|libdrm|xserver-xorg-video-|xorg-x11-drv-|xf86-video-|vulkan-(radeon|intel|nouveau|swrast)|intel-media-|intel-(vaapi|gpu)|i965-va|libvulkan_|mesa).*|Mesa.*",
     T("Gráficos de Intel, AMD y Nouveau (Mesa)", "Intel, AMD and Nouveau graphics (Mesa)")),
    ("modules", r".*-dkms$|dkms$|a?kmod-.*|broadcom-(wl|sta).*|.*-kmp-(default|longterm)$", T("Módulos añadidos", "Added modules")),
]
GROUPS = [(g, re.compile(p), t) for g, p, t in GROUPS]
BASE = {"firmware": ("linux-firmware", "firmware-linux-nonfree", "firmware-misc-nonfree", "kernel-firmware-all", "kernel-firmware"),
        "mesa": ("libgl1-mesa-dri", "mesa-dri-drivers", "Mesa-dri", "mesa-dri-gallium", "mesa-dri", "mesa"),
        "microcode": ("intel-microcode", "microcode_ctl", "ucode-intel", "intel-ucode", "amd64-microcode", "amd-ucode-firmware", "ucode-amd", "amd-ucode", "linux-firmware-amd")}
STATES = {
    "missing": T("Sin driver", "No driver"), "firmware": T("Le falta el firmware", "Firmware missing"), "restart": T("Listo al reiniciar", "Ready after a restart"),
    "update": T("Hay versión nueva", "New version"), "better": T("Hay un driver mejor", "Better driver"), "blocked": T("Versión nueva retenida", "New version held back"),
    "unknown": T("No se sabe si está al día", "Not known if up to date"), "checking": T("Comprobando…", "Checking…"), "ok": T("Al día", "Up to date"),
    "program": T("Lo usa un programa", "Used by a program"), "reserved": T("Reservado", "Set aside"), "none": T("No necesita driver", "Needs no driver")}
ORDER = ["missing", "firmware", "restart", "update", "better", "blocked", "unknown", "checking", "ok", "program", "reserved", "none"]


# --------------------------------------------------------------------------- reading the kernel's own answers
def read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


def link(p):
    return os.path.basename(os.path.realpath(p)) if os.path.islink(p) else ""


def plain(s, limit=120):
    """A device says its own name: whatever a USB stick writes there must not move the cursor of a terminal nor break a line."""
    return re.sub(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+", " ", str(s or "")).strip()[:limit]


def code(p):
    try:
        return int(read(p) or "0", 16)
    except ValueError:
        return 0


def vkey(v):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def uname():
    return os.uname().release


def booted():
    m = re.search(r"^btime (\d+)", read(PROC / "stat"), re.M)
    return int(m[1]) if m else 0


def secure_boot():
    for f in (SYS / "firmware/efi/efivars").glob("SecureBoot-*"):
        try:
            return f.read_bytes()[4:5] == b"\x01"
        except OSError:
            return None
    return False


def names():
    """{device folder: its properties}, from udev's database of names: one question for all of them."""
    res, path = {}, None
    for line in out(["udevadm", "info", "--export-db"], 30).splitlines():
        if line.startswith("P: "):
            path = line[3:].strip()
        elif path and line.startswith("E: ID_") and "_FROM_DATABASE=" in line:
            k, _, v = line[3:].partition("=")
            res.setdefault(path, {})[k] = v
    return res


_info = {}


def module(name):
    """What a module says about itself, and whether it came with the kernel or from outside."""
    key = (name, uname())
    if name and key not in _info:
        d = {}
        for line in out([which("modinfo") or "modinfo", name]).splitlines():
            k, _, v = line.partition(":")
            d.setdefault(k.strip(), v.strip())
        f = d.get("filename", "")
        f = f if f.startswith("/") else ""      # «(builtin)»: inside the kernel
        proprietary = "nvidia" in d.get("license", "").lower() or "proprietary" in d.get("license", "").lower()
        outside = bool(f) and d.get("intree") != "Y" and ("/kernel/" not in f or proprietary)
        _info[key] = {"file": f, "version": d.get("version", ""), "license": d.get("license", ""), "srcversion": d.get("srcversion", ""),
                      "signed": bool(d.get("signer")), "outside": outside}
    got = dict(_info.get(key, {"file": "", "version": "", "license": "", "srcversion": "", "signed": False, "outside": False}))
    live = SYS / "module" / name if name else None
    if live and "O" in read(live / "taint"):    # the kernel itself marks the modules that are not its own
        got["outside"] = True
    if live and got["outside"]:
        loaded = read(live / "srcversion")
        got["stale"] = bool(loaded and got["srcversion"] and loaded != got["srcversion"])
        got["version"] = read(live / "version") or got["version"]
    return got


def dkms_of(name, kernel=None):
    """(name, version) of the DKMS source that built this module for this kernel, or None."""
    for d in DKMS.glob(f"*/*/{kernel or uname()}/*/module"):
        if any(re.split(r"\.ko", f.name)[0].replace("-", "_") == name.replace("-", "_") for f in d.glob("*.ko*")):
            return d.parts[-5], d.parts[-4]
    return None


_owners = {}


def owner(mod, info):
    """The package that brings a module from outside the kernel (None: no package claims it), and its DKMS source."""
    def ask(path):
        if path not in _owners:   # two seconds each in a slow PC, and NVIDIA's modules share the answer
            _owners[path] = pm().owner(path)
        return _owners[path]
    built = dkms_of(mod)
    return built and ask(f"/usr/src/{built[0]}-{built[1]}/dkms.conf") or info["file"] and ask(info["file"]) or None, built


# --------------------------------------------------------------------------- the devices
def real_device(path):
    """The device a function of the kernel (a network card, a screen, a sound card) belongs to: its folder and its bus."""
    spare, p = None, Path(os.path.realpath(path))
    while p != p.parent and p != SYS:
        bus = link(p / "subsystem")
        if bus == "pci" or (bus == "usb" and (p / "idVendor").exists()):
            return p, bus
        if bus in ("i2c", "serio", "sdio", "spi", "vmbus", "serial", "rmi4", "xen") and (p / "driver").is_symlink():
            return p, bus
        if bus in ("platform", "virtio", "of_platform") and (p / "driver").is_symlink():
            spare = spare or (p, bus)
        p = p.parent
    return spare


def functions():
    """{device folder: (bus, {"net", "wifi", "drm"…})}: what works today, told by what the kernel offers from each device."""
    found = {}
    for cls in ("net", "drm", "sound", "bluetooth", "video4linux", "input"):
        for x in sorted((SYS / "class" / cls).glob("*")):
            if cls == "input" and not x.name.startswith("input") or not (x / "device").exists():
                continue
            at = real_device(x / "device")
            if not at or cls == "input" and at[1] not in ("serio", "i2c", "spi", "rmi4", "usb"):
                continue
            what = "wifi" if cls == "net" and ((x / "wireless").exists() or (x / "phy80211").exists()) else cls
            found.setdefault(str(at[0]), (at[1], set()))[1].add(what)
    return found


FROM_WORK = [("wifi", "wifi"), ("video4linux", "camera"), ("drm", "gpu"), ("bluetooth", "bluetooth"), ("net", "net"), ("sound", "audio"), ("input", "input")]


def by_name(name):
    for kind, words in (("bluetooth", r"bluetooth"), ("wifi", r"wi-?fi|wireless|wlan|802\.11"), ("camera", r"camera|webcam|imaging|\bipu\b"), ("reader", r"card ?reader"),
                        ("net", r"ethernet|gigabit|\blan\b"), ("audio", r"audio|sound|headset"), ("gpu", r"displaylink"), ("printer", r"printer")):
        if re.search(words, name, re.I):
            return kind
    return None


def pci_kind(cls, drivers, work, name):
    base, sub = cls >> 16, cls >> 8 & 0xFF
    if any(re.match(r"rtsx|sdhci|jmb38x|tifm|alcor", d) for d in drivers) or (base, sub) == (8, 5):
        return "reader"
    if base == 3:
        return "gpu"
    if base == 2 or base == 0x0D:
        return "wifi" if "wifi" in work or base == 2 and sub == 0x80 or base == 0x0D and sub != 0x11 else "bluetooth" if base == 0x0D else "net"
    if base == 4:
        return "camera" if "video4linux" in work or sub == 0 else "audio" if "sound" in work or sub in (1, 3) else by_name(name) or "audio"
    return {1: "disk", 0x12: "npu"}.get(base) or ("usb" if (base, sub) == (0x0C, 3) else by_name(name) or "other" if base == 0xFF else "board")


def known(alias):
    """The modules of this kernel that say they are for this device."""
    return [m for m in out([which("modprobe") or "modprobe", "-R", alias]).split() if re.match(r"^[\w-]+$", m)] if alias else []


LISTS = [Path(x) for x in ("/usr/share/hwdata", "/usr/share/misc", "/var/lib/pciutils", "/usr/share")]


def listed(bus, vendor, model):
    """Maker and model from pci.ids or usb.ids, where udev brings no names of its own (Alpine, Void, a container)."""
    f = next((x / f"{bus}.ids" for x in LISTS if (x / f"{bus}.ids").is_file()), None)
    maker = ""
    for line in f.read_text(encoding="utf-8", errors="replace").split("\n") if f else ():
        if maker and line[:1] == "\t":
            if line.startswith(f"\t{model}  "):
                return maker, plain(line[len(model) + 3:])
        elif maker and line[:1] not in ("#", ""):
            break
        elif line.startswith(vendor + "  "):
            maker = plain(line[len(vendor) + 2:])
    return maker, ""


def pci_devices(work, db):
    found = []
    for d in sorted((SYS / "bus/pci/devices").glob("*")):
        cls, prop = code(d / "class"), db.get(os.path.realpath(d)[len(str(SYS)):], {})
        used = [(link(x / "driver"), link(x / "driver/module")) for x in ([*d.glob("virtio*")] or [d]) if (x / "driver").is_symlink()]
        used = used or ([(link(d / "driver"), link(d / "driver/module"))] if (d / "driver").is_symlink() else [])
        name = plain(prop.get("ID_MODEL_FROM_DATABASE") or prop.get("ID_PCI_SUBCLASS_FROM_DATABASE") or prop.get("ID_PCI_CLASS_FROM_DATABASE"))
        ids = f"{code(d / 'vendor'):04x}:{code(d / 'device'):04x}"
        maker, model = ("", "") if prop.get("ID_MODEL_FROM_DATABASE") else listed("pci", *ids.split(":"))
        if not (name or model):   # a model that nobody has listed: at least what it is ("C 01" is a class)
            model = listed("pci", f"C {cls >> 16:02x}", f"{cls >> 8 & 255:02x}")[1]
        name, does = model or name, work.get(os.path.realpath(d), ("", set()))[1]
        found.append({"id": "pci:" + d.name, "bus": "pci", "ids": ids, "name": name, "vendor": plain(prop.get("ID_VENDOR_FROM_DATABASE")) or maker,
                      "kind": pci_kind(cls, [x for _, x in used], does, name), "used": used, "work": does, "alias": [read(d / "modalias")], "cls": cls})
    for x in found:   # a second function of a chip that already works through the first one (old Intel graphics, AMD's audio helper) lacks nothing
        slot = x["id"].rpartition(".")[0]
        x["part"] = not x["used"] and any(y["used"] and y["id"].rpartition(".")[0] == slot and y["ids"][:4] == x["ids"][:4] and y["cls"] >> 16 == x["cls"] >> 16 for y in found)
    return found


USB_NEEDS = {0x01, 0x02, 0x03, 0x08, 0x0A, 0x0E, 0xE0}   # sound, network and modem, keyboard and mouse, storage, data, video, wireless: only a driver makes them work
USB_KINDS = [(0x0E, "camera"), (0x01, "audio"), (0x08, "disk"), (0x07, "printer"), (0x06, "camera"), (0x03, "input")]


def usb_devices(work, db):
    found = []
    for d in sorted((SYS / "bus/usb/devices").glob("*")):
        if ":" in d.name or d.name.startswith("usb") or code(d / "bDeviceClass") == 9:   # interfaces, the ports themselves and hubs
            continue
        faces = [x for x in d.glob(d.name + ":*")]
        classes = {code(x / "bInterfaceClass") for x in faces}
        used, app = [], False
        for x in faces:
            drv = link(x / "driver")
            app = app or drv == "usbfs"
            if drv and drv not in ("usb", "hub", "usbfs"):
                used.append((drv, link(x / "driver/module")))
                used += [(link(h / "driver"), link(h / "driver/module")) for h in x.glob("[0-9A-F]*:*.*") if link(h / "driver") not in ("", "hid-generic")]
        prop = db.get(os.path.realpath(d)[len(str(SYS)):], {})
        vendor = plain(prop.get("ID_VENDOR_FROM_DATABASE") or read(d / "manufacturer"))
        name = plain(read(d / "product") or prop.get("ID_MODEL_FROM_DATABASE"))
        if not name:
            maker, name = listed("usb", read(d / "idVendor"), read(d / "idProduct"))
            vendor = vendor or maker
        does = work.get(os.path.realpath(d), ("", set()))[1]
        said = f"{name} {plain(prop.get('ID_MODEL_FROM_DATABASE'))}"
        kind = next((k for w, k in FROM_WORK if w in does and w != "input"), None)
        kind = kind or next((k for c, k in USB_KINDS if c in classes), None)
        if 0xE0 in classes and not kind:
            kind = by_name(said) or "bluetooth"
        if 0x02 in classes and not kind:   # network adapters speak class 2, and also modems and boards such as Arduino
            kind = "net" if any(code(x / "bInterfaceClass") == 2 and code(x / "bInterfaceSubClass") in (6, 0x0D, 0x0E) for x in faces) else "other"
        found.append({"id": "usb:" + d.name, "bus": "usb", "ids": f"{read(d / 'idVendor')}:{read(d / 'idProduct')}", "name": name, "vendor": vendor,
                      "kind": kind or by_name(said) or "other", "used": list(dict.fromkeys(used)), "work": does, "alias": [read(x / "modalias") for x in faces], "classes": classes, "app": app})
    return found


def other_devices(work):
    """What hangs from neither PCI nor USB: PS/2 and I²C touchpads, SDIO Wi-Fi, the pieces of an ARM board or of a virtual machine."""
    found = []
    for path, (bus, does) in sorted(work.items()):
        if bus in ("pci", "usb"):
            continue
        d = Path(path)
        label = plain(next((read(x) for x in sorted(d.glob("input/input*/name")) + sorted(d.glob("*/input/input*/name"))), "") or read(d / "name") or read(d / "description") or (f"Hyper-V · {link(d / 'driver')}" if bus == "vmbus" else d.name))
        found.append({"id": f"{bus}:{d.name}", "bus": bus, "ids": "", "name": label, "vendor": "", "kind": next(k for w, k in FROM_WORK if w in does),
                      "used": [(link(d / "driver"), link(d / "driver/module"))], "work": does, "alias": []})
    return found


def firmware_asked(address):
    """The firmware file the kernel looked for and did not find for a device, from its own messages of this start."""
    global _journal
    if _journal is None:
        _journal = [x for x in out(["journalctl", "-k", "-b", "--no-pager", "-o", "cat"], 20).splitlines() if "irmware" in x]
    m = [re.search(r"(?:Direct firmware load for|failed to load(?: firmware)?|firmware: failed to load) (\S+)", x) for x in _journal if address in x and re.search("fail", x)]
    return plain(next((x[1] for x in m if x), ""))


_journal = None


def judge(d):
    """Is there a driver, and does it do its work? Fills status, notes and the drivers of the device."""
    notes, drivers = [], []
    for drv, mod in dict.fromkeys(d.pop("used")):
        i = module(mod) if mod else {"file": "", "version": "", "license": "", "outside": False, "signed": True}
        pkg, built = owner(mod, i) if i["outside"] else (None, None)
        drivers.append({"name": mod or drv, "from": "package" if pkg else "hand" if i["outside"] else "kernel", "version": (i["version"] or (built[1] if built else "")) if i["outside"] else uname(),
                        "package": pkg, "dkms": built[0] if built else None, "stale": i.get("stale", False), "license": i["license"]})
    d["drivers"], work, classes = drivers, d.pop("work"), d.pop("classes", set())
    status = "ok"
    if any(x["name"] in ("vfio_pci", "vfio-pci", "pci-stub", "pci_stub") for x in drivers):
        status, note = "reserved", T("Reservado para una máquina virtual: este sistema no lo usa.", "Set aside for a virtual machine: this system does not use it.")
        notes.append(note)
    elif not drivers and (d["kind"] == "board" or d.get("part")):
        status = "none"
        notes.append(T("No necesita driver: es una pieza interna que ya funciona así.", "It needs no driver: it is an internal piece that already works like this."))
    elif not drivers:
        have = sorted({m for a in d["alias"] for m in known(a)})
        if d["bus"] != "usb" or classes & USB_NEEDS and not d.get("app") or have:
            status = "missing"
            if have:
                notes.append(T(f"Tu Linux trae un driver para esto ({', '.join(have[:3])}), pero no está en marcha: puede estar desactivado en /etc/modprobe.d o faltarle una pieza.",
                               f"Your Linux has a driver for this ({', '.join(have[:3])}), but it is not running: it may be turned off in /etc/modprobe.d or lack a piece."))
            else:
                notes.append(T("Tu Linux no trae ningún driver para este dispositivo.", "Your Linux has no driver for this device."))
        else:
            status = "program"
            notes.append(T("No usa un driver del sistema: funciona con un programa (impresoras, lectores de huellas, móviles…).",
                           "It uses no system driver: it works through a program (printers, fingerprint readers, phones…)."))
    elif d["kind"] in ("wifi", "net", "bluetooth", "audio", "gpu", "camera") and not work and d["bus"] in ("pci", "usb"):
        lost = firmware_asked(d["id"].partition(":")[2])
        if lost:
            status = "firmware"
            notes.append(T(f"Tiene driver, pero le falta su archivo de firmware: {lost}", f"It has a driver, but its firmware file is missing: {lost}"))
    if any(x["from"] == "hand" for x in drivers):
        notes.append(T("Este driver viene de fuera del kernel y ningún paquete dice ser suyo (quizá se instaló a mano): no se puede saber si hay uno más nuevo.",
                       "This driver comes from outside the kernel and no package claims it (it may have been installed by hand): it cannot be known whether there is a newer one."))
    d["name"] = d["name"] or d["ids"] or d["id"]
    d["help"] = f"https://linux-hardware.org/?id={d['bus']}:{d['ids'].replace(':', '-')}" if d["ids"] and status in ("missing", "firmware") else None
    d.update(status=status, notes=notes)
    for k in ("alias", "part", "app", "cls"):
        d.pop(k, None)
    return d


def devices():
    global _journal
    _journal = None
    work, db = functions(), names()
    found = [judge(d) for d in pci_devices(work, db) + usb_devices(work, db) + other_devices(work)]
    kinds = list(KINDS)
    return sorted(found, key=lambda d: (d["status"] not in ("missing", "firmware"), kinds.index(d["kind"]), d["name"].lower()))


# --------------------------------------------------------------------------- the kernel, and whether a restart is needed
def kernel_state():
    """The kernel that runs, the one that will start next time, and the added drivers that the next one does not have."""
    run, boot = uname(), booted()
    flavour = lambda v: re.sub(r"[\d._-]+", "", v)
    new = []
    for f in [*BOOT.glob("vmlinuz-*"), *MODULES.glob("*/vmlinuz")]:
        v = f.name[8:] if f.name.startswith("vmlinuz-") else f.parent.name
        try:
            if boot and f.stat().st_ctime > boot and flavour(v) == flavour(run) and vkey(v) >= vkey(run):
                new.append(v)
        except OSError:
            pass
    gone = MODULES.is_dir() and any(MODULES.iterdir()) and not (MODULES / run).is_dir()
    nxt = max(new, key=vkey) if new else None
    lacks = []
    if nxt and nxt != run:
        for d in DKMS.glob(f"*/kernel-{run}-*"):
            if not any(d.parent.glob(f"kernel-{nxt}-*")):
                lacks.append(d.parent.name)
    return {"running": run, "next": nxt, "gone": gone, "lacks": sorted(set(lacks))}


def cpu():
    t = read(PROC / "cpuinfo")
    vendor = "intel" if "GenuineIntel" in t else "amd" if "AuthenticAMD" in t else ""
    m = re.search(r"^microcode\s*:\s*(\S+)", t, re.M)
    return vendor, m[1] if m else ""


def group_of(pkg):
    n = pkg.split(":")[0]
    return next((g for g, p, _ in GROUPS if p.match(n)), None)


def outsiders(devs):
    """The added modules that run without a device of their own (v4l2loopback, VirtualBox…)."""
    seen = {x["package"] or x["dkms"] or x["name"] for d in devs for x in d["drivers"]}
    res = []
    for m in sorted((SYS / "module").glob("*")):
        if "O" not in read(m / "taint"):
            continue
        i = module(m.name)
        pkg, built = owner(m.name, i)
        if (pkg or (built[0] if built else m.name)) in seen:
            continue
        seen.add(pkg or (built[0] if built else m.name))
        res.append({"name": m.name, "version": i["version"] or (built[1] if built else ""), "package": pkg, "from": "package" if pkg else "hand", "stale": i.get("stale", False)})
    return res


# --------------------------------------------------------------------------- what is new (slow: it asks other programs)
def checked_at():
    """When the lists of new versions were last read, or None. dnf, xbps and checkupdates read them now, each time they are asked."""
    n = pm().name
    if n in ("dnf", "yum", "xbps") or n == "pacman" and which("checkupdates"):
        return time.time()
    spots = {"apt": ["/var/lib/apt/periodic/update-success-stamp", "/var/lib/apt/lists"], "pacman": sorted(Path("/var/lib/pacman/sync").glob("*.db")),
             "zypper": sorted(Path("/var/cache/zypp/raw").glob("*")), "apk": [*Path("/lib/apk/db").glob("installed"), *Path("/var/cache/apk").glob("APKINDEX*")][1:]}.get(n, [])
    times = [os.stat(p).st_mtime for p in spots if os.path.exists(p)]
    if n == "apt" and not any(Path("/var/lib/apt/lists").glob("*Packages*")):   # a system just installed has the folder and no lists
        return None
    return max(times) if times else None


def ubuntu_options():
    """{device folder: [driver packages the distro offers for it]}, from `ubuntu-drivers` (Ubuntu, Mint, Pop!_OS, Zorin…)."""
    exe, res, at = which("ubuntu-drivers"), {}, None
    for line in out([exe, "devices"], 240).splitlines() if exe else []:
        if line.startswith("== "):
            at = os.path.basename(line.strip("= \n"))
        k, _, v = line.partition(":")
        p = v.split()
        if at and k.strip() == "driver" and p and VALID.match(p[0]):
            res.setdefault(at, []).append({"package": p[0], "recommended": "recommended" in p, "free": "non-free" not in p, "builtin": "builtin" in p})
    return res


def fwupd():
    """The devices whose own firmware can be updated (BIOS, disks, docks…), from the LVFS. None: this system has no fwupd."""
    exe = which("fwupdmgr")
    if not exe:
        return None

    def ask(*argv):
        r = out([exe, *argv, "--json"], 90, fail=None, ok=(0, 2))   # 2: nothing to do
        try:
            return (json.loads(r) if r and r.strip() else {}).get("Devices") or [] if r is not None else None
        except (ValueError, AttributeError):
            return None
    have, new = ask("get-devices"), ask("get-updates", "--no-metadata-check", "--no-unreported-check")
    stamps = [p.stat().st_mtime for p in LVFS.glob("*/*") if p.is_file()]
    fresh = bool(stamps) and time.time() - max(stamps) < 30 * 86400
    ups = {d.get("DeviceId"): (d.get("Releases") or [{}])[0] for d in new or []}
    res = []
    for d in have or []:
        flags, i = d.get("Flags") or [], str(d.get("DeviceId", ""))
        if "updatable" not in flags or not re.match(r"^[0-9a-f]{40}$", i):
            continue
        r = ups.get(i) or {}
        res.append({"id": i, "name": plain(d.get("Name") or d.get("Plugin")), "vendor": plain(d.get("Vendor")), "version": plain(d.get("Version")), "new": plain(r.get("Version")),
                    "about": plain(r.get("Summary"), 200), "urgent": r.get("Urgency") in ("high", "critical"), "status": "update" if r else "ok" if fresh and new is not None else "unknown",
                    "mains": "require-ac" in flags})
    return res


def try_out(pkgs):
    """Would apt update just these, removing nothing? It only rehearses."""
    return out([*APT, "-s", "install", "--only-upgrade", "--no-remove", "-y", *pkgs], 90, fail=None) is not None


def news():
    """Everything that needs asking other programs. Seconds, or a minute in a slow PC."""
    with ThreadPoolExecutor(3) as pool:   # three programs that do not wait for each other
        options, firmware, held = pool.submit(ubuntu_options), pool.submit(fwupd), pool.submit(pm().held)
        new, options, firmware, held = pm().newer(), options.result(), firmware.result(), held.result()
    groups, blocked = {}, {}
    for p, v in (new or {}).items():
        g = group_of(p)
        if g:
            groups.setdefault(g, {})[p] = v
    if pm().name == "apt":
        for g, pk in groups.items():
            free = [p for p in pk if p.split(":")[0] not in held]
            if not free or not try_out(free):
                blocked[g] = sorted(p for p in held if group_of(p) == g) or sorted(held)
    return {"known": new is not None, "checked": checked_at(), "groups": groups, "held": held, "blocked": blocked, "options": options, "firmware": firmware}


# --------------------------------------------------------------------------- the whole picture
_lock = threading.Lock()
_news = {"at": 0, "stamp": None, "data": None}


def stamp():
    return tuple(os.stat(p).st_mtime_ns if os.path.exists(p) else 0 for p in (*APT_STATE, "/var/lib/rpm", "/usr/lib/sysimage/rpm", "/var/lib/pacman/local", "/lib/apk/db/installed"))


def current():
    return _news["data"] is not None and time.time() - _news["at"] < 1800 and _news["stamp"] == stamp()


def fetch(fresh=False):
    with _lock:
        if fresh or not current():
            at = stamp()
            _news.update(data=news(), at=time.time(), stamp=at)
        return _news["data"]


def ready():
    """Is what is new already known? If not, it starts to be asked and nobody waits for it."""
    if not current() and not _lock.locked():
        threading.Thread(target=fetch, daemon=True).start()
    return current()


def piece(gid, title, version, n, used_by, stale=False, packages=()):
    """One thing that is updated in one go: the kernel, NVIDIA's driver, the firmware…"""
    row = {"id": gid, "name": title, "version": version, "new": "", "packages": sorted(packages), "held": [], "devices": used_by, "status": "checking", "notes": []}
    if n is None:
        return row
    got = {p: v for p, v in n["groups"].get(gid, {}).items()}
    row["held"] = sorted(p for p in n["held"] if group_of(p) == gid)
    recent = n["known"] and n["checked"] and time.time() - n["checked"] < WEEK
    if got:
        lead = next((p for p in (*packages, *BASE.get(gid, ())) if p in got), None) or min(got, key=len)
        row.update(new=got[lead], packages=sorted(got), status="blocked" if gid in n["blocked"] else "update")
    else:
        row["status"] = "ok" if recent else "unknown"
    if row["status"] == "blocked":
        by = ", ".join(n["blocked"][gid])
        row["notes"].append(T(f"Hay versión nueva, pero no se puede poner: {by} está retenido (alguien pidió que no se actualizara). Para soltarlo: sudo apt-mark unhold {by.replace(',', '')}",
                              f"There is a new version, but it cannot be installed: {by} is held back (somebody asked not to update it). To release it: sudo apt-mark unhold {by.replace(',', '')}") if by else
                            T("Hay versión nueva, pero tus repositorios no permiten ponerla sin quitar otra cosa: no se toca.", "There is a new version, but your repositories do not allow it without removing something else: it is left alone."))
    if stale:
        row["status"] = "restart" if row["status"] in ("ok", "unknown", "checking") else row["status"]
        row["notes"].append(T("Ya está actualizado en el disco: se usará al reiniciar.", "It is already updated on the disk: it will be used after a restart."))
    return row


def branch(s):
    m = re.search(r"(?<!\d)(\d{3})(?!\d)", s)
    return m[1] if m else ""


def choose(d, options):
    """Mark which driver package is in use and whether the distro recommends another one."""
    for o in options:
        used = next((x for x in d["drivers"] if x["from"] != "hand" and x["package"] and (x["package"] == o["package"] or "nvidia" in x["name"] and "nvidia" in o["package"] and branch(x["version"]) == branch(o["package"]))), None)
        o["used"] = bool(used) or o["builtin"] and any(x["from"] == "kernel" for x in d["drivers"])
        o["installed"] = o["used"] or not o["builtin"] and pm().installed(o["package"])
    d["options"] = options
    best = next((o for o in options if o["recommended"]), None) or d["status"] == "missing" and next((o for o in options if not o["builtin"]), None)
    if not best or best["used"] or best["builtin"]:
        return
    if best["installed"]:
        d["status"] = "restart"
        d["notes"].append(T(f"El driver recomendado ({best['package']}) ya está instalado: se usará al reiniciar.", f"The recommended driver ({best['package']}) is already installed: it will be used after a restart."))
        return
    if d["status"] not in ("missing", "firmware"):
        d["status"] = "better"
    best["best"] = True
    d["notes"].append(T(f"Tu distribución tiene un driver mejor para este dispositivo: {best['package']}", f"Your distribution has a better driver for this device: {best['package']}"))


def look(wait=True, fresh=False):
    """The list the app, the terminal and the reminder show."""
    n = fetch(fresh) if wait else _news["data"] if ready() else None
    devs, k, secure = devices(), kernel_state(), secure_boot()
    extra, vendor_code = outsiders(devs), cpu()
    by_kernel = [d["name"] for d in devs if any(x["from"] == "kernel" for x in d["drivers"]) and d["kind"] != "board"]
    pieces = [piece("kernel", dict(GROUPS[3][2]), k["running"], n, by_kernel, bool(k["next"] or k["gone"]))]
    mine = {}   # the drivers from outside the kernel, by the group that updates them
    for x, d in [(x, d["name"]) for d in devs for x in d["drivers"]] + [(x, None) for x in extra]:
        if x["from"] == "package":
            g = "nvidia" if "nvidia" in x["name"] else "modules"
            mine.setdefault(g, []).append((x, d))
    for g, xs in mine.items():
        title = next(t for i, _, t in GROUPS if i == g)
        version = xs[0][0]["version"] if g == "nvidia" else ", ".join(dict.fromkeys(f"{x['name']} {x['version']}".strip() for x, _ in xs))
        pieces.append(piece(g, title, version, n, sorted({d for _, d in xs if d}), any(x["stale"] for x, _ in xs), [x["package"] for x, _ in xs]))
    for g in ("mesa", "firmware", "microcode"):
        pkg = next((p for p in BASE[g] if (g != "microcode" or not vendor_code[0] or vendor_code[0] in p or p == "microcode_ctl") and pm().installed(p)), None)
        if pkg:
            v = pm().version(pkg)
            pieces.append(piece(g, next(t for i, _, t in GROUPS if i == g), f"{v} ({vendor_code[1]})" if g == "microcode" and vendor_code[1] else v, n, [], packages=[pkg]))
    state = {p["id"]: p["status"] for p in pieces}
    for d in devs:
        if d["status"] == "ok":
            uses = {"kernel" if x["from"] == "kernel" else "hand" if x["from"] == "hand" else "nvidia" if "nvidia" in x["name"] else "modules" for x in d["drivers"]}
            d["status"] = min(("unknown" if u == "hand" else state.get(u, "unknown") for u in uses), key=ORDER.index)
        choose(d, [dict(o) for o in n["options"].get(d["id"].partition(":")[2], [])] if n else [])
        d["type"] = KINDS[d["kind"]]
    fw = n["firmware"] if n else None
    for x in [*devs, *pieces, *(fw or [])]:
        x["state"] = STATES[x["status"]]
    for d in devs:   # one new kernel is one thing to update, not as many as devices use it
        if d["status"] == "update" and all(x["from"] == "kernel" for x in d["drivers"]):
            d["state"] = T("Se actualiza con el kernel", "Updated with the kernel")
    notes = []
    if k["lacks"]:
        notes.append(T(f"⚠ El kernel nuevo ({k['next']}) no tiene preparado este driver: {', '.join(k['lacks'])}. Si reinicias, lo que depende de él puede no funcionar; el kernel de ahora sigue en el menú de arranque.",
                       f"⚠ The new kernel ({k['next']}) does not have this driver ready: {', '.join(k['lacks'])}. If you restart, what depends on it may not work; today's kernel stays in the start-up menu."))
    if k["gone"]:
        notes.append(T("El kernel en marcha ya no está en el disco: hasta que reinicies no se puede cargar ningún driver más.", "The running kernel is no longer on the disk: no other driver can be loaded until you restart."))
    if secure and mine:
        notes.append(T("El arranque seguro está activo: un driver añadido solo se carga si está firmado. Al instalarlo, tu sistema te pedirá una clave y te la volverá a pedir al reiniciar (pantalla azul «MOK»).",
                       "Secure Boot is on: an added driver only loads if it is signed. When installing it, your system asks for a password and asks for it again at the restart (blue «MOK» screen)."))
    have = [d["status"] for d in devs if d["kind"] != "board"]
    ups = [p["id"] for p in pieces if p["status"] == "update"]
    return {"ready": n is not None, "devices": devs, "pieces": pieces, "firmware": fw, "extra": extra, "notes": notes, "manager": pm().name, "known": n and n["known"], "whole": pm().only([]) is None,
            "system": {"kernel": k["running"], "next": k["next"], "secure_boot": secure, "checked": n and n["checked"], "fresh": bool(n and n["known"] and n["checked"] and time.time() - n["checked"] < WEEK)},
            "notify": autostart().exists(),
            "summary": {"devices": len(have), "working": sum(s not in ("missing", "firmware") for s in have), "missing": sum(s in ("missing", "firmware") for s in have),
                        "updates": len(ups) + sum(f["status"] == "update" for f in fw or []), "better": have.count("better"), "blocked": sum(p["status"] == "blocked" for p in pieces),
                        "restart": bool(k["next"] or k["gone"]) or "restart" in have or any(p["status"] == "restart" for p in pieces)}}


# --------------------------------------------------------------------------- actions (as steps)
def again(message):
    """The last step: look again, so what is said at the end is what there is, not what was meant to be."""
    def fn(ctx):
        _info.clear()
        _owners.clear()
        v = look(fresh=True)
        ctx.result = {"message": message(v)}
        if v["summary"]["restart"]:
            ctx.notes.append(T("Reinicia el PC para empezar a usar lo nuevo.", "Restart the PC to start using what is new."))
        ctx.notes += v["notes"]
    return Step(T("Comprobar cómo ha quedado", "Check the result"), fn=fn)


def told(v):
    s = v["summary"]
    if s["updates"]:
        return T(f"Hay {s['updates']} cosas por actualizar.", f"{s['updates']} things can be updated.")
    if v["known"] is False or not v["system"]["fresh"] and v["manager"] == "pacman" and not which("checkupdates"):   # Arch: without pacman-contrib nobody asks
        return T("Tu gestor de paquetes no dice si hay drivers nuevos: actualiza el sistema entero en «Al día».", "Your package manager does not say whether there are new drivers: update the whole system in «Up to date».")
    if not v["system"]["fresh"]:
        return T("No se ha podido saber si hay versiones nuevas: mira tu conexión y vuelve a intentarlo.", "It was not possible to know whether there are new versions: check your connection and try again.")
    return T("No queda ningún driver por actualizar.", "There is no driver left to update.")


def refresh():
    steps, t = [], pm().t
    if t.get("refresh"):
        steps.append(Step(T("Preguntar a tus repositorios qué hay nuevo", "Ask your repositories what is new"), root=[lenient(t["refresh"])], shown=[t["refresh"]], ok=pm().ok))
    if which("fwupdmgr"):
        steps.append(Step(T("Preguntar por firmware nuevo (LVFS)", "Ask for new firmware (LVFS)"), ["fwupdmgr", "refresh"], optional=True, ok=(0, 2)))
    return steps


def room(ctx):
    free = shutil.disk_usage(BOOT).free if BOOT.is_dir() else 1 << 40
    if free < 400_000_000:
        raise OmninstallError("Falta sitio en /boot para el kernel nuevo. Quita antes los kernels viejos en «Al día» → «Limpiar» (piezas que ya nadie usa).",
                              "There is no room in /boot for the new kernel. First remove the old kernels in «Up to date» → «Clean» (pieces nobody uses).")


def update_steps(ids=()):
    """Update the drivers, and only them where the package manager allows it. ids: some of the pieces; none: all of them."""
    v = look()
    chosen = [p for p in v["pieces"] if p["status"] == "update" and (not ids or p["id"] in ids)]
    if not chosen:
        raise OmninstallError("No hay drivers que actualizar ahora mismo.", "There are no drivers to update right now.")
    pkgs = [x for p in chosen for x in p["packages"] if x.split(":")[0] not in p["held"]]
    steps = [Step(T("Mirar si hay sitio", "Check the free space"), fn=room)] if any(p["id"] == "kernel" for p in chosen) else []
    argv = pm().only(pkgs)
    if argv:
        steps.append(Step(T("Actualizar los drivers", "Update the drivers"), root=[argv], ok=pm().ok))
    elif pm().t.get("upgrade"):
        steps.append(Step(T("Actualizar el sistema entero (aquí los drivers no se pueden actualizar sueltos)", "Update the whole system (here drivers cannot be updated on their own)"), root=[pm().t["upgrade"]], ok=pm().ok))
    return [*steps, again(told)]


def install_steps(device, package):
    """Install one of the driver packages the distro offers for a device: only from its own list."""
    d = next((d for d in look()["devices"] if d["id"] == device), None)
    o = next((o for o in (d or {}).get("options", []) if o["package"] == package and not o["builtin"]), None)
    if not o:
        raise OmninstallError("Ese driver no está en la lista de tu distribución para ese dispositivo.", "That driver is not in your distribution's list for that device.")
    pkgs, m = [package], re.match(r"nvidia-driver-(\S+)$", package)
    ready_made = f"linux-modules-nvidia-{m[1]}-{uname().rpartition('-')[2]}" if m else None
    if ready_made and pm().has(ready_made):   # already built and signed by the distro: nothing to compile, and it works with Secure Boot
        pkgs.append(ready_made)
    if out([*APT, "-s", "install", "-y", *pkgs], 90, fail=None) is None:
        held = ", ".join(sorted(pm().held()))
        raise OmninstallError(f"Tus repositorios no permiten poner {package} ahora mismo." + (f" Hay paquetes retenidos: {held}" if held else ""),
                              f"Your repositories do not allow {package} right now." + (f" There are packages held back: {held}" if held else ""))
    return [pm().install(pkgs, T(f"Instalar el driver {package}", f"Install the driver {package}")), again(lambda v: T(f"Driver instalado: {package}", f"Driver installed: {package}"))]


def firmware_steps(ids):
    """Update the firmware of these devices with fwupd, one by one."""
    found = [f for f in look()["firmware"] or [] if f["status"] == "update" and f["id"] in ids]
    if not found:
        raise OmninstallError("No hay firmware nuevo para ese dispositivo.", "There is no new firmware for that device.")
    return [*[Step(T(f"Actualizar el firmware de {f['name']} a la {f['new']}", f"Update the firmware of {f['name']} to {f['new']}"),
                   root=[["fwupdmgr", "update", f["id"], "-y", "--no-reboot-check"]], ok=(0, 2)) for f in found], again(told)]


# --------------------------------------------------------------------------- the weekly reminder
def autostart():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart/omninstall-drivers.desktop"


def notify(on):
    """Turn the reminder on or off: a small check when you log in, once a week at most, that only speaks if there is something."""
    f = autostart()
    if not on:
        f.unlink(missing_ok=True)
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    exe = core.exec_quote(Path(__file__).resolve().parent.parent / "bin/omninstall")
    f.write_text("\n".join(["[Desktop Entry]", "Type=Application", "Name=Omninstall drivers", *core.in_every("Comment", T("Te avisa una vez por semana si hay drivers nuevos", "Tells you once a week if there are new drivers")),
                            f"Exec={exe} drivers --remind", "Icon=omninstall", "NoDisplay=true",
                            "X-GNOME-Autostart-Delay=120", ""]), "utf-8")


def remind():
    """What the reminder does. Returns what it said, or None."""
    last = settings().get("drivers_told")
    if isinstance(last, (int, float)) and 0 <= time.time() - last < WEEK:
        return None
    settings(drivers_told=int(time.time()))
    s = look()["summary"]
    says = [T(f"Hay {s['updates']} actualizaciones de drivers.", f"There are {s['updates']} driver updates.")] if s["updates"] else []
    says += [T(f"Dispositivos sin driver: {s['missing']}.", f"Devices without a driver: {s['missing']}.")] if s["missing"] else []
    if not says:
        return None
    text = " ".join(map(tr, says))
    if which("notify-send"):
        out(["notify-send", "-a", "Omninstall", "-i", "omninstall", "Omninstall", text], 10)
    return text
