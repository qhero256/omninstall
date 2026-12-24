# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""What is this file? Decided by its content, not only its extension. Never executes anything."""
import base64
import os
import lzma
import re
import struct
import tarfile
import zipfile
import zlib
from urllib.parse import urlparse

import formats as F
from core import OmninstallError, T, human, joined, readable, sha256, tr
from system import ARCH

DANGER = [
    (r"\brm[ \t]+(?:-\S+[ \t]+)*(?:-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)[ \t]+(?:-\S+[ \t]+)*[\"']?(/|~/?|\$\{?HOME\}?/?)[\"']?/?\s*($|[;&|*]|--no-pres)", "borra carpetas enteras del sistema o personales", "deletes whole system or personal folders"),
    (r"(curl|wget)\b[^\n|]*\|\s*(sudo\s+(-\S+\s+)*)?(ba|z|da)?sh\b|\b((ba|z|da)?sh|eval|source)\s+(-c\s+)?[\"']?(<\(|\$\()\s*(curl|wget)\b", "descarga y ejecuta otro programa sin enseñarlo", "downloads and runs another program without showing it"),
    (r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", "bloquea el equipo (fork bomb)", "freezes the computer (fork bomb)"),
    (r"\bdd\b[^\n]*\bof=/dev/(sd|nvme|vd|hd|mmcblk)", "escribe directamente en un disco", "writes directly to a disk"),
    (r"\bmkfs(\.\w+)?\s", "formatea discos", "formats disks"),
    (r">\s*/dev/(sd|nvme|vd|hd)", "sobrescribe un disco", "overwrites a disk"),
    (r"base64\s+(-d|--decode)[^\n]*\|\s*(ba)?sh", "ejecuta código escondido", "runs hidden code"),
    (r"\bchmod\s+-?R?\s*777\s+/", "quita la protección de carpetas del sistema", "removes the protection of system folders"),
    (r"/etc/(shadow|sudoers)", "toca contraseñas o permisos de administrador", "touches passwords or administrator rights"),
]
SOURCE = ("CMakeLists.txt", "configure", "configure.ac", "meson.build", "Makefile", "Cargo.toml", "go.mod", "pyproject.toml", "setup.py", "package.json", "autogen.sh")
KINDS = {
    "deb": T("Paquete de Debian/Ubuntu/Mint", "Debian/Ubuntu/Mint package"), "rpm": T("Paquete de Fedora/openSUSE", "Fedora/openSUSE package"),
    "archpkg": T("Paquete de Arch Linux", "Arch Linux package"), "alpinepkg": T("Paquete de Alpine", "Alpine package"),
    "xbps": T("Paquete de Void Linux", "Void Linux package"), "snap": T("Paquete Snap", "Snap package"),
    "appimage": T("AppImage (app portátil)", "AppImage (portable app)"), "flatpakref": T("App Flatpak", "Flatpak app"),
    "flatpakrepo": T("Repositorio Flatpak", "Flatpak repository"), "flatpak": T("Paquete Flatpak", "Flatpak bundle"),
    "archive": T("App comprimida", "Compressed app"), "source": T("Código fuente", "Source code"), "winzip": T("App de Windows comprimida", "Compressed Windows app"),
    "script": T("Script de instalación", "Installation script"), "elf": T("Programa de Linux", "Linux program"),
    "exe": T("Programa de Windows", "Windows program"), "msi": T("Instalador de Windows", "Windows installer"), "iso": T("Imagen de disco", "Disc image"),
    "apk": T("App de Android", "Android app"), "ipa": T("App de iPhone/iPad", "iPhone/iPad app"), "dmg": T("App de Mac", "Mac app"),
    "macpkg": T("Instalador de Mac", "Mac installer"), "jar": T("App de Java", "Java app"), "wheel": T("App de Python", "Python app"),
    "font": T("Tipo de letra", "Font"), "desktop": T("Acceso directo", "Launcher"), "unknown": T("Archivo sin identificar", "Unidentified file"),
    "baddisk": T("Imagen de disco dañada o desconocida", "Damaged or unknown disk image"),
    "msix": T("App de la tienda de Windows (MSIX/APPX)", "Windows Store app (MSIX/APPX)"), "winscript": T("Script de Windows", "Windows script"),
    "winpatch": T("Parche o ajuste de Windows", "Windows patch or setting"), "dos": T("Programa de MS-DOS", "MS-DOS program"),
    "osimage": T("Sistema operativo (imagen de disco)", "Operating system (disk image)"), "aab": T("Paquete de Google Play (AAB)", "Google Play bundle (AAB)"),
}
FAMILY = {**{k: "linux" for k in KINDS}, "exe": "windows", "msi": "windows", "winzip": "windows", "iso": "windows", "msix": "windows",
          "winscript": "windows", "winpatch": "windows", "dos": "windows", "apk": "android", "aab": "android",
          "ipa": "apple", "dmg": "apple", "macpkg": "apple", "osimage": "system", "baddisk": "system"}
DANGER_WIN = [
    (r"(?i)\bformat\s+[a-z]:", "formatea un disco", "formats a disk"),
    (r"(?i)\b(del|erase)\s+(/[a-z]\s+)*[a-z]:\\", "borra archivos de una unidad entera", "deletes files of a whole drive"),
    (r"(?i)\b(rd|rmdir)\s+/s", "borra carpetas enteras", "deletes whole folders"),
    (r"(?i)\breg(\.exe)?\s+delete\s+HKLM|^\s*\[-HKEY_LOCAL_MACHINE", "borra ajustes del sistema", "deletes system settings"),
    (r"(?i)\b(bcdedit|vssadmin\s+delete|cipher\s+/w)", "toca el arranque o las copias del sistema", "touches the boot or the system backups"),
    (r"(?i)\b(iex|invoke-expression)\b|downloadstring|-enc(odedcommand)?\s", "descarga o esconde código y lo ejecuta", "downloads or hides code and runs it"),
    (r"(?i)set-mppreference|disable(realtime|behavior)monitoring", "apaga el antivirus", "turns the antivirus off"),
    (r"(?i)\bz:\\", "toca tu carpeta personal de Linux (unidad Z:)", "touches your Linux home folder (drive Z:)"),
    (r"(?i)\\CurrentVersion\\(Run|RunOnce|Winlogon)\b|\\Start Menu\\Programs\\Startup", "se deja arrancando solo cada vez", "makes itself start every time"),
]
WIN_TEXT = (".bat", ".cmd", ".vbs", ".ps1")


def detect(path):
    """Kind of file. The first bytes rule; the extension only breaks ties."""
    name = os.path.basename(path).lower()
    if os.path.isdir(path):
        return "source" if any(os.path.exists(os.path.join(path, s)) for s in SOURCE) else "archive"
    with open(path, "rb") as f:
        h = f.read(600)
        f.seek(0x8001)
        iso = f.read(5) == b"CD001"
        f.seek(0x438)
        ext = f.read(2) == b"\x53\xef"
        f.seek(-min(512, os.path.getsize(path)), 2)
        tail = f.read(8)
        koly, vhd = tail[:4] == b"koly", tail == b"conectix"
    if h[:8] == b"!<arch>\n" and b"debian-binary" in h[:80]:
        return "deb"
    if h[:4] == b"\xed\xab\xee\xdb":
        return "rpm"
    if h[:4] == b"\x7fELF":
        if h[8:10] == b"AI" or name.endswith(".appimage"):
            return "appimage"
        return "script" if name.endswith((".run", ".bin", ".sh")) else "elf"
    if h[:2] == b"MZ":
        return "exe" if _is_pe(path, h) else "dos"
    if h[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "winpatch" if name.endswith((".msp", ".mst")) else "msi"
    if h[:4] == b"MSCF":
        return "winpatch" if name.endswith(".msu") else "winzip"
    if h[:4] == b"xar!":
        return "macpkg"
    if koly or name.endswith(".dmg"):
        return "dmg"
    if h[:4] in (b"hsqs", b"sqsh"):
        return "snap"
    if iso:
        return _iso_kind(path)
    if h[:4] in (b"QFI\xfb", b"KDMV") or h[:8] == b"vhdxfile" or vhd:
        return "osimage"
    if name.endswith(DISC_EXT):
        names = listing(path)       # UDF discs (Office, Adobe…) have no ISO 9660 part, but 7-Zip opens them
        if names:
            return _iso_kind(path, names)
        if h[510:512] == b"\x55\xaa" or h[512:520] == b"EFI PART" or ext:
            return "osimage"        # a whole disk: partition table or file system
        return "osimage" if getattr(F.ASKED, "box", False) else "baddisk"
    if h[:7] == b"flatpak" or name.endswith(".flatpak"):
        return "flatpak"
    if h[:2] == b"PK":
        return _zip_kind(path, name)
    text = h.lstrip(b"\xef\xbb\xbf")
    wide = h[2:].decode("utf-16-le", "replace") if h[:2] == b"\xff\xfe" else ""
    if text.startswith((b"Windows Registry Editor", b"REGEDIT4")) or wide.startswith(("Windows Registry Editor", "REGEDIT4")) or name.endswith(".reg"):
        return "winpatch"
    if name.endswith(WIN_TEXT):
        return "winscript"
    if b"<AppInstaller" in h or name.endswith(".appinstaller"):
        return "msix"
    if name.endswith(".com") and os.path.getsize(path) < 65280 and b"\0" in h[:200]:
        return "dos"
    if text.startswith(b"[Flatpak Ref]") or name.endswith(".flatpakref"):
        return "flatpakref"
    if text.startswith(b"[Flatpak Repo]") or name.endswith(".flatpakrepo"):
        return "flatpakrepo"
    if b"[Desktop Entry]" in h or name.endswith(".desktop"):
        return "desktop"
    if h[:4] in (b"\0\1\0\0", b"OTTO", b"ttcf", b"true"):
        return "font"
    if h[:2] == b"#!" or name.endswith((".sh", ".run", ".bash")):
        return "script"
    if name.endswith((".pkg.tar.zst", ".pkg.tar.xz", ".pkg.tar.gz")):
        return "archpkg"
    if name.endswith(".xbps"):
        return "xbps"
    if h[:2] == b"\x1f\x8b" and name.endswith(".apk"):
        return "alpinepkg"
    if h[:2] == b"\x1f\x8b" or h[:6] in (b"\xfd7zXZ\0", SEVEN, RAR) or h[:3] == b"BZh" or h[:4] == b"\x28\xb5\x2f\xfd" or h[257:262] == b"ustar" \
            or name.endswith((".tar", ".7z", ".rar")):
        return _names_kind(peek(path))
    return "unknown"


SEVEN, RAR = b"7z\xbc\xaf\x27\x1c", b"Rar!\x1a\x07"
# Volume names of operating-system discs, for when 7-Zip is not there to look inside
OS_LABEL = r"(?i)^(win|ccc?oma|cpba|sss_|ir\d_)|(?<![a-z])(ubuntu|mint|debian|fedora|arch|manjaro|opensuse|suse|pop_os|elementary|kali|zorin|mx[-_ ]|endeavour|" \
           r"centos|rocky|alma|rhel|nixos|void|alpine|gentoo|slackware|solus|deepin|kubuntu|xubuntu|lubuntu|neon|tails|garuda|cachyos|bazzite|freebsd|macos|haiku|reactos)"


def _is_pe(path, h):
    """MZ files are Windows programs only with a PE header; without it they are MS-DOS (or 16-bit) programs."""
    off = int.from_bytes(h[0x3C:0x40], "little")
    if off <= 0 or off > 16 * 1024 * 1024:
        return False
    with open(path, "rb") as f:
        f.seek(off)
        return f.read(4) == b"PE\0\0"


DISC_EXT = (".img", ".vhd", ".vhdx", ".qcow2", ".vmdk", ".raw", ".udf", ".iso")
_LISTS = {}


def listing(path, limit=4000):
    """Names inside a disc image (7-Zip, in its sandbox), read once per file."""
    try:
        st = os.stat(path)
    except OSError:
        return []
    k = (os.path.abspath(path), st.st_size, st.st_mtime)
    if k not in _LISTS:
        if len(_LISTS) > 20:
            _LISTS.clear()
        names = F.list_7z(path, limit)
        if F.ASKED.box:   # not looked inside yet: nothing to remember
            return names
        _LISTS[k] = names
    return _LISTS[k]


def folded(path):
    """More than 4 GiB, and nothing but zeros from there on: in the «compressed» folders of an NTFS disk, Linux (ntfs3) writes the
    rest over the beginning, without any error. Seen in kernel 6.8 with a 5.5 GB disc of Office."""
    cut, size = 1 << 32, os.path.getsize(path)
    if size <= cut + 65536:
        return False
    with open(path, "rb") as f:
        for i in range(33):
            f.seek(min(cut + (size - cut) * i // 32, size - 65536))
            if any(f.read(65536)):
                return False
    return True


SETUPS = (r"(?:[^/]+/)?(setup|install(er)?)\.(exe|msi)", r"(?!.*uninst)[^/]*(setup|install)[^/]*\.(exe|msi)", r"(autorun|autoplay|start)\.exe", r"[^/]+\.msi")


def disc_setup(names):
    """The installer of a disc or a folder, the clearest one first: setup.exe near the top, Program_Setup.exe, autorun.exe, an .msi… or what autorun.inf says."""
    names = sorted((n.replace("\\", "/") for n in names), key=lambda n: (n.count("/"), n.lower()))
    hit = next((n for rule in SETUPS for n in names if re.fullmatch("(?i)" + rule, n)), None)
    return hit or next((n for n in names if n.lower() == "autorun.inf"), None)


def ready_programs(names, hint):
    """The programs of a disc or a folder that can be opened as they are: first the one with its name, then the least hidden."""
    key = re.sub(r"[^a-z0-9]", "", hint.lower())

    def rank(n):
        stem = re.sub(r"[^a-z0-9]", "", n.rsplit("/", 1)[-1][:-4].lower())
        return not (len(stem) > 2 and (stem in key or key and key in stem)), n.count("/"), len(n), n
    names = [n.replace("\\", "/") for n in names if n.lower().endswith(".exe")]
    return sorted((n for n in names if not re.search(r"(?i)unins|updat|crash|helper|setup|install|redist|dotnet|autorun|autoplay", n.rsplit("/", 1)[-1])), key=rank)[:4]


def _iso_kind(path, names=None):
    """A disc can carry a program (setup.exe) or a whole operating system."""
    names = [n.replace("\\", "/").lower() for n in (names if names is not None else listing(path))]
    if not names:
        return "osimage" if re.search(OS_LABEL, F.iso_label(path)) else "iso"
    tops = {n.split("/")[0] for n in names}
    if any(re.match(r"sources/(install|boot)\.(wim|esd|swm)$", n) for n in names):
        return "osimage"   # Windows setup media
    if tops & {"autorun.inf", "setup.exe", "setup.msi", "install.exe"}:
        return "iso"
    if tops & {"casper", "live", "isolinux", "liveos", "arch", "boot", "efi", "images", "syslinux", "system.sfs", "install.amd"}:
        return "osimage"
    return "iso"


def _zip_kind(path, name):
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
    except (zipfile.BadZipFile, OSError, ValueError, EOFError, struct.error, NotImplementedError):   # the last one: a damaged byte asks for «zip version 13.6»
        return "unknown"
    s = set(names)
    if name.endswith(".aab") or "BundleConfig.pb" in s:
        return "aab"
    if "AndroidManifest.xml" in s or name.endswith((".apk", ".xapk", ".apks", ".apkm")):
        return "apk"
    if any(re.match(r"Payload/[^/]+\.app/", n) for n in names) or name.endswith(".ipa"):
        return "ipa"
    if any(re.match(r"[^/]+\.app/Contents/", n) for n in names):
        return "dmg"
    if name.endswith((".msix", ".appx", ".msixbundle", ".appxbundle")) or s & {"AppxManifest.xml", "AppxMetadata/AppxBundleManifest.xml"}:
        return "msix"
    if name.endswith(".whl"):
        return "wheel"
    if name.endswith(".jar") or ("META-INF/MANIFEST.MF" in s and any(n.endswith(".class") for n in names)):
        return "jar"
    return _names_kind(names)


def peek(path, limit=3000):
    """Names inside a tar/7z without unpacking it."""
    with open(path, "rb") as f:
        magic = f.read(6)
    if str(path).lower().endswith((".7z", ".rar")) or magic in (SEVEN, RAR):
        return F.list_7z(path)
    names = []
    try:
        with open(path, "rb") as f, tarfile.open(fileobj=F.Brief(F.open_stream(f), 2 << 30), mode="r|") as t:
            for m in t:
                names.append(m.name + ("/" if m.isdir() else ""))
                if len(names) >= limit:
                    break
    except Exception:   # damaged: each compressor complains in its own way (zlib, lzma, zstd…). What was read is what there is
        pass
    return names


def _names_kind(names):
    files = [n.lstrip("./") for n in names if not n.endswith("/")]
    if files and all(re.search(r"\.(ttf|otf|ttc|txt|md|html?|pdf)$", n, re.I) for n in files) and any(re.search(r"\.(ttf|otf|ttc)$", n, re.I) for n in files):
        return "font"
    exes = [n for n in files if n.lower().endswith((".exe", ".msi"))]
    linux = [n for n in files if n.endswith((".desktop", ".so", ".AppImage")) or re.search(r"(^|/)bin/[^/.]+$|\.so\.\d", n)]
    if exes and not linux:
        return "winzip"
    depth = min((n.count("/") for n in files), default=0)
    if not linux and any(os.path.basename(n) in SOURCE and n.count("/") <= depth + 1 for n in files):
        return "source"
    return "archive"


def _nice(filename):
    n = re.sub(r"\.(tar\.\w+|pkg\.tar\.\w+|\w{1,10})$", "", filename)
    n = re.sub(r"(?i)[-_. ]*(x86[-_]64|amd64|x64|win(dows)?(32|64)?|linux(64|32)?|macos|osx|darwin|universal|aarch64|arm64|i[36]86|setup|installer|portable|release|latest).*$", "", n)
    n = re.sub(r"[-_. ]+v?\d+(\.\d+)*.*$", "", n) or n
    return re.sub(r"[-_]+", " ", n).strip() or filename


def inspect(path, trusted=None):
    """Card for the UI: kind, name, version, warnings and the six questions."""
    path = os.path.abspath(os.path.expanduser(str(path)))
    if not os.path.exists(path):
        raise OmninstallError(f"No existe: {path}", f"Not found: {path}")
    base = readable(os.path.basename(path))
    size = 0 if os.path.isdir(path) else os.path.getsize(path)
    if not os.path.isdir(path) and not size:
        raise OmninstallError("El archivo está vacío: la descarga no terminó.", "The file is empty: the download did not finish.")
    F.ASKED.box = False
    kind, head = detect(path), b""
    if kind == "unknown" and not os.path.isdir(path):
        with open(path, "rb") as f:
            head = f.read(512)
    r = {"path": path, "file": base, "kind": kind, "family": FAMILY[kind], "type": KINDS[kind], "name": _nice(base), "version": "", "arch": "",
         "description": "", "publisher": "", "size": human(size), "bytes": size, "sha256": sha256(path) if 0 < size < 700_000_000 else "",
         "warnings": [], "icon": None, "extra": {}}
    try:
        {"deb": _deb, "rpm": _rpm, "archpkg": _arch, "exe": _exe, "script": _script, "apk": _apk, "elf": _elf, "appimage": _elf, "flatpakref": _flatpakref, "flatpakrepo": _flatpakref, "flatpak": _flatpak,
         "desktop": _desktop, "dmg": _dmg, "msix": _msix, "winscript": _winscript, "winpatch": _winpatch, "osimage": _osimage, "iso": _osimage, "winzip": _winzip}.get(kind, lambda p, r: None)(path, r)
    except OmninstallError as e:   # it says better than the line below what is wrong
        r["warnings"].append(e.text)
    except (OSError, ValueError, LookupError, StopIteration, tarfile.TarError, zipfile.BadZipFile, EOFError, struct.error, zlib.error, lzma.LZMAError, RuntimeError, NotImplementedError, MemoryError):
        r["warnings"].append(T("No se pudo leer entero: puede estar dañado o a medio descargar.", "It could not be fully read: it may be damaged or half downloaded."))
    if r["arch"] and r["arch"] not in (ARCH, "all", "noarch", "any") and not (r["arch"] == "i386" and ARCH == "x86_64") and r["family"] == "linux":
        r["warnings"].append(T(f"Es para procesadores {r['arch']} y este equipo es {ARCH}.", f"It is for {r['arch']} processors and this PC is {ARCH}."))
        r["extra"]["wrong_arch"] = True
    r["trust"] = trusted or {"level": "unknown", "text": T("No se puede saber quién lo hizo: instálalo solo si lo bajaste de su web oficial.",
                                                          "Its author cannot be verified: install it only if you got it from its official website.")}
    if kind in ("baddisk", "unknown") and folded(path):
        r["warnings"].append(T("Este archivo se dañó al guardarlo: a partir de los 4 GB está vacío. Le pasa a los archivos de más de 4 GB que Linux guarda en una "
                               "carpeta «comprimida» de un disco de Windows (NTFS), y no avisa. Bájalo otra vez y guárdalo en tu carpeta personal.",
                               "This file was damaged when it was saved: after the first 4 GB it is empty. It happens to files over 4 GB that Linux saves in a "
                               "«compressed» folder of a Windows (NTFS) disk, and it gives no error. Download it again and save it in your home folder."))
    elif kind == "baddisk":
        r["warnings"].append(T("Dice ser una imagen de disco, pero no tiene la firma de ninguna (ISO, UDF, tabla de particiones…): parece dañada, "
                               "incompleta o cifrada. Vuelve a bajarla de su web oficial. Si es Microsoft Office, búscalo en Omninstall: lo baja de Microsoft.",
                               "It claims to be a disk image but has the signature of none (ISO, UDF, partition table…): it looks damaged, incomplete "
                               "or encrypted. Download it again from its official site. If it is Microsoft Office, search for it in Omninstall: it gets it from Microsoft."))
    elif kind == "unknown" and head.lstrip(b"\xef\xbb\xbf \t\r\n").lower().startswith((b"<!doctype html", b"<html")):
        r["warnings"].append(T("Esto es una página web, no un programa: la descarga no salió bien (a veces piden iniciar sesión antes). Vuelve a bajarlo de su web oficial.",
                               "This is a web page, not a program: the download went wrong (some sites ask you to sign in first). Download it again from its official site."))
    elif kind == "unknown" and head[:4] == b"PK\3\4" and not zipfile.is_zipfile(path):   # .apk, .zip, .msix, .jar…: their index is at the end
        r["warnings"].append(T("El archivo está dañado o su descarga se cortó: le falta el final. Bájalo otra vez.", "The file is damaged or its download was cut: its end is missing. Download it again."))
    elif kind == "unknown":
        r["warnings"].append(T("Omninstall no reconoce este archivo: no parece un programa ni un instalador. Si es de un programa, busca su nombre en Omninstall.",
                               "Omninstall does not recognise this file: it does not look like a program or an installer. If it belongs to a program, search for its name in Omninstall."))
    if F.ASKED.box:   # what the lines above say comes from not having looked inside
        r["extra"]["needs_box"] = True
        r["warnings"] = [w for w in r["warnings"] if w.get("danger")]
    if any(w.get("danger") for w in r["warnings"]):
        r["trust"] = {"level": "danger", "text": T("Este archivo hace cosas peligrosas. No lo instales si no confías del todo en su autor.",
                                                   "This file does dangerous things. Do not install it unless you fully trust its author.")}
    r["questions"] = questions(r)
    return r


ARCHES = {"amd64": "x86_64", "arm64": "aarch64", "armhf": "armv7l", "i686": "i386", "i586": "i386"}


def _msix(p, r):
    if not zipfile.is_zipfile(p):   # .appinstaller: a small XML that points to the real package
        with open(p, "rb") as f:
            text = f.read(200_000).decode("utf-8", "replace")
        m = re.search(r'<Main(?:Package|Bundle)\b[^>]*\bUri\s*=\s*"(https://[^"]+)"', text)
        r["extra"] = {"appinstaller": m[1] if m else None}
        n = re.search(r'<Main(?:Package|Bundle)\b[^>]*\bName\s*=\s*"([^"]+)"', text)
        r["name"] = (n[1].split(".")[-1] if n else r["name"])
        return
    m = F.msix_info(p)
    exe = next((a for a in m["apps"] if a["exe"].lower().endswith(".exe")), None)
    r.update(name=m["display"] if m["display"] and not m["display"].startswith("ms-resource:") else m["name"].split(".")[-1] or r["name"],
             version=m["version"], publisher=m["publisher"], arch={"x64": "x86_64", "x86": "i386", "arm64": "aarch64"}.get(m["arch"], m["arch"]))
    r["extra"] = {"exe": exe["exe"] if exe else None, "entry": exe["entry"] if exe else (m["apps"][0]["entry"] if m["apps"] else ""), "inner": m["inner"]}
    if not exe:
        r["warnings"].append(T("Es una app «universal» de la tienda de Windows: solo funciona en un Windows de verdad.",
                               "It is a «universal» Windows Store app: it only works in a real Windows."))


LOOK, SHOWN = 8 << 20, 20000


def dangers(text, rules, r, what=T("Este script", "This script")):
    for rx, es, en in rules:
        if re.search(rx, text, re.M | re.A):
            r["warnings"].append({**joined(" ", what, T(es + ".", en + ".")), "danger": True})


def script_text(p, rules, r):
    """What a script says, with a warning for each dangerous thing it does: a lot of padding before it does not hide it."""
    with open(p, "rb") as f:
        data = f.read(LOOK + 1)
    wide = data[:2] == b"\xff\xfe"
    plain = data[2:].decode("utf-16-le", "replace") if wide else data.replace(b"\0", b"").decode("latin-1")   # the shell skips the zeros too
    dangers(plain, rules, r)
    if len(data) > LOOK:
        if wide or b"\0" not in data:   # text only, nothing packed inside: nobody writes a script that long
            r["warnings"].append({**T("Este script es tan largo que no se puede revisar entero: puede esconder algo.", "This script is too long to be checked whole: it may be hiding something."), "danger": True})
        else:
            r["warnings"].append(T("Lleva un programa dentro: Omninstall solo ha podido revisar el principio.", "It carries a program inside: Omninstall could only check the beginning."))
    text = plain[:SHOWN] if wide else data[:SHOWN].decode("utf-8", "replace")
    r["extra"]["source"] = text + (tr(T("\n\n… (sigue: ábrelo con un editor de texto para verlo entero)", "\n\n… (it goes on: open it with a text editor to see it whole)")) if len(plain) > SHOWN else "")
    return plain


def _winscript(p, r):
    script_text(p, DANGER_WIN, r)


def _winpatch(p, r):
    low = p.lower()
    if low.endswith(".reg"):
        _winscript(p, r)
    r["extra"]["patch"] = "reg" if low.endswith(".reg") else "msu" if low.endswith(".msu") else "mst" if low.endswith(".mst") else "msp"


def _winzip(p, r):
    try:
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
    except (zipfile.BadZipFile, OSError, ValueError, EOFError, struct.error, NotImplementedError):   # .7z, .rar, .cab
        names = listing(p)
    r["extra"] = {"setup": disc_setup(names), "programs": ready_programs(names, r["name"])}


def _osimage(p, r):
    label = F.iso_label(p)
    if r["kind"] == "iso":
        names = listing(p)
        if label:
            r["name"] = re.sub(r"[_]+", " ", label).strip() or r["name"]
        r["extra"] = {"os": "other", "label": label, "disk": False}
        if names:   # nothing when 7-Zip is not there yet: iso_steps looks when it opens it
            r["extra"].update(setup=disc_setup(names), programs=ready_programs(names, r["name"]))
        office = next((m[1] for m in (re.match(r"(?i)office[/\\]data[/\\](\d+\.\d+\.\d+\.\d+)", n) for n in names) if m), None)
        if office:      # Microsoft's own Click-to-Run disc (ProPlus2024Retail.img…)
            r.update(name="Microsoft Office", version=office, publisher="Microsoft",
                     description=tr(T("Disco oficial de instalación de Microsoft Office (Hacer clic y ejecutar). Pide tu clave de producto.",
                                      "Microsoft Office's official install disc (Click-to-Run). It asks for your product key.")))
            r["extra"]["office"] = True
        if names and not r["extra"]["setup"]:
            exes = ", ".join(n.rsplit("/", 1)[-1] for n in r["extra"]["programs"][:3])
            r["warnings"].append(T(f"Este disco no trae instalador: es la carpeta de un programa ya preparada (dentro hay {exes}…) y se ejecuta sin instalarlo. Si no es de la web oficial de su autor, "
                                   "desconfía: así se reparten muchas copias modificadas.",
                                   f"This disc has no installer: it is the folder of a ready-made program (it holds {exes}…) and it runs without installing it. If it is not from its author's official "
                                   "website, be careful: many modified copies are shared this way.") if exes else
                                 T("Este disco no trae ningún programa de Windows: ni un instalador ni un .exe que abrir.", "This disc has no Windows program: neither an installer nor an .exe to open."))
        return
    names = [n.lower() for n in F.list_7z(p, 4000)] if label else []
    os_ = ("windows" if any(re.match(r"sources[/\\](install|boot)\.(wim|esd|swm)$", n) for n in names) or re.match(r"(?i)(win|ccc?oma|cpba|sss_|ir\d_)", label)
           else "macos" if re.search(r"(?i)macos|os x|install macos", label) else "other")
    r["extra"] = {"os": os_, "label": label, "disk": not label}
    if label:
        r["name"] = re.sub(r"[_]+", " ", label).strip() or r["name"]


def _deb(p, r):
    c = F.deb_control(p)
    r.update(name=c.get("Package", r["name"]), version=c.get("Version", ""), arch=ARCHES.get(c.get("Architecture"), c.get("Architecture", "")),
             publisher=re.sub(r"\s*<.*", "", c.get("Maintainer", "")), description=c.get("Description", "").replace("\n.", "\n")[:600])
    r["extra"] = {"package": c.get("Package"), "depends": c.get("Depends", "")}


def _rpm(p, r):
    m, f = F.rpm_open(p)
    f.close()
    r.update(name=m.get("name", r["name"]), version=m.get("version", ""), arch=ARCHES.get(m.get("arch"), m.get("arch", "")), publisher=m.get("vendor", ""),
             description=(m.get("summary", "") + "\n" + m.get("description", ""))[:600])
    r["extra"] = {"package": m.get("name")}


def _arch(p, r):
    with open(p, "rb") as f, tarfile.open(fileobj=F.Brief(F.open_stream(f)), mode="r|") as t:
        for m in t:
            if m.name == ".PKGINFO" and m.isfile():
                c = dict(x.split(" = ", 1) for x in t.extractfile(m).read(1 << 20).decode("utf-8", "replace").splitlines() if " = " in x)
                r.update(name=c.get("pkgname", r["name"]), version=c.get("pkgver", ""), arch=c.get("arch", ""), description=c.get("pkgdesc", ""))
                r["extra"] = {"package": c.get("pkgname")}
                return


def _exe(p, r):
    if p.lower().endswith((".bat", ".cmd")):
        return
    pe = F.pe_info(p) or {}
    s = pe.get("strings", {})
    r.update(name=s.get("ProductName") or s.get("FileDescription") or r["name"], version=s.get("ProductVersion") or s.get("FileVersion") or "",
             publisher=s.get("CompanyName", ""), arch=pe.get("arch") or "", description=s.get("FileDescription", ""))
    r["name"] = re.sub(r"(?i)\s*(setup|installer|installation)\s*$", "", r["name"]).strip() or _nice(r["file"])
    r["extra"] = {"installer": pe.get("installer"), "dotnet": pe.get("dotnet"), "gui": pe.get("gui", True)}
    if pe.get("damaged"):
        r["warnings"].append(T("El programa parece dañado o la descarga se cortó: bájalo otra vez.", "The program looks damaged or its download was cut: download it again."))
    if pe.get("installer") == "icarus":
        r["warnings"].append(T(f"Es un instalador en línea de Gen Digital: no funciona en Wine. Busca «{r['name']}» en Omninstall para instalar su versión clásica.",
                               f"It is an online installer by Gen Digital: it does not work on Wine. Search for «{r['name']}» in Omninstall to install its classic build."))
    icon = F.pe_icon(p)
    if icon:
        r["icon"] = f"data:image/{'png' if icon[0] == 'png' else 'x-icon'};base64," + base64.b64encode(icon[1]).decode()


def _elf(p, r):
    e = F.elf_info(p)
    r["arch"] = e["arch"] if e else ""


def _script(p, r):
    with open(p, "rb") as f:
        head = f.read(8192)
    if head[:4] == b"\x7fELF":
        return _elf(p, r)
    text = script_text(p, DANGER, r)
    if re.search(r"^\s*(sudo|pkexec|doas)\s", text, re.M):
        r["warnings"].append(T("Pedirá permiso de administrador.", "It will ask for administrator permission."))
    r["description"] = next((x.lstrip("# ").strip() for x in head.decode("utf-8", "replace").splitlines()[1:20] if re.match(r"#\s*\w.{8,}", x)), "")[:200]


def _apk(p, r):
    try:
        a = F.apk_package(p)
    except zipfile.BadZipFile:
        return
    if a["package"]:
        r["extra"] = a
        r["description"] = a["package"]
        r["version"] = a["version"] or ""


def _desktop(p, r):
    import linux
    d, argv = F.keyfile(p, "Desktop Entry"), linux.desktop_argv(p)
    r.update(name=d.get("Name") or r["name"], description=d.get("Comment", "") or d.get("Exec", ""))
    r["extra"] = {"argv": argv, **{k.lower(): d[k] for k in ("Icon", "Categories") if d.get(k)}, "terminal": d.get("Terminal", "").strip().lower() == "true"}
    dangers("\n".join(argv or []), DANGER, r, T("Este acceso directo", "This launcher"))   # sh -c "…"


def _flatpakref(p, r):
    d = F.keyfile(p, "Flatpak Ref" if r["kind"] == "flatpakref" else "Flatpak Repo")
    r.update(name=d.get("Title") or d.get("Name") or r["name"], description=d.get("Comment", "") or d.get("Url", ""))
    r["extra"] = {k: d[k] for k in ("Name", "Url", "Branch") if k in d}
    host = urlparse(d.get("Url", "")).hostname or "?"
    if not host.endswith(".flathub.org"):
        r["warnings"].append(T(f"No viene de Flathub, sino de {host}: se añadirá ese repositorio, y sus apps se actualizarán desde ahí. Sigue solo si es la web oficial del programa.",
                               f"It does not come from Flathub but from {host}: that repository will be added, and its apps will update from there. Go on only if it is the program's official website."))


def _flatpak(p, r):
    """A bundle says inside which app it is (app/org.name.App/x86_64/stable): the file name can be anything."""
    with open(p, "rb") as f:
        m = re.search(rb"(?:app|runtime)/([A-Za-z_][\w-]*(?:\.[\w-]+)+)/(\w+)/([\w.-]+)", f.read(1 << 20))
    if m:
        ref, arch, branch = (x.decode() for x in m.groups())
        r["extra"] = {"Name": ref, "Branch": branch}
        r["arch"] = ARCHES.get(arch, arch)


def _dmg(p, r):
    names = zipfile.ZipFile(p).namelist() if zipfile.is_zipfile(p) else F.list_7z(p)
    app = next((m[1] for m in (re.search(r"(?:^|/)([^/]+)\.app(/|$)", n) for n in names) if m), None)
    if app:
        r["name"] = app


def questions(r):
    k, fam = r["kind"], r["family"]
    native = k in ("deb", "rpm", "archpkg", "alpinepkg", "xbps")
    where = (T("Carpetas del sistema (/usr, /opt), como cualquier programa de tu distro.", "System folders (/usr, /opt), like any program of your distro.") if native
             else T("Una carpeta propia dentro de ~/.local/share/omninstall y un acceso en el menú. Nada más.", "Its own folder inside ~/.local/share/omninstall and a menu entry. Nothing else.")
             if k != "script" else T("Lo decide el script: míralo antes de seguir.", "The script decides: look at it first."))
    if k.startswith("flatpak"):
        where = T("Una zona aislada de Flatpak.", "An isolated Flatpak area.")
    if fam == "windows":
        where = T("Un Windows propio para esta app, dentro de ~/.local/share/omninstall/windows.", "A Windows of its own for this app, inside ~/.local/share/omninstall/windows.")
    if k == "osimage":
        where = T("En una máquina virtual: tu sistema no se toca.", "In a virtual machine: your system is not touched.")
    upd = (T("Solo si el paquete añade su repositorio; si no, instala la versión nueva encima.", "Only if the package adds its repository; otherwise install the new version on top.") if native
           else T("Flatpak, desde «Mi PC al día».", "Flatpak, from «Keep my PC up to date».") if k.startswith("flatpak")
           else T("Tú: abre aquí la versión nueva y se cambia sola.", "You: open the new version here and it is replaced."))
    root = (T("Sí, una vez: escribe en carpetas del sistema.", "Yes, once: it writes to system folders.") if native
            else T("Depende del script.", "It depends on the script.") if k in ("script", "winscript") else T("No, salvo que falte algún componente del sistema.", "No, unless a system component is missing."))
    left = (T("Lo que haya puesto el script: Omninstall no puede saberlo.", "Whatever the script left: Omninstall cannot know.") if k in ("script", "winscript")
            else T("Nada del programa. Tus documentos se conservan.", "Nothing of the program. Your documents are kept."))
    two = T("No, la nueva sustituye a la vieja.", "No, the new one replaces the old one.") if native else T("Sí, cada una va por separado.", "Yes, each one is separate.")
    return [[T("¿Dónde se instala?", "Where is it installed?"), where], [T("¿Quién lo actualiza?", "Who updates it?"), upd],
            [T("¿Pide contraseña?", "Does it ask for a password?"), root], [T("¿Qué queda al quitarlo?", "What is left after removing it?"), left],
            [T("¿Puedo tener dos versiones?", "Can I have two versions?"), two], [T("¿Es de fiar?", "Can I trust it?"), r["trust"]["text"]]]
