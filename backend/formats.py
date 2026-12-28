# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Open every package format without external tools when possible: deb, rpm, tar, zip, PE (exe), lnk, apk, AppImage."""
import bz2
import configparser
import contextlib
import gzip
import io
import lzma
import os
import re
import shutil
import stat
import struct
import subprocess
import tarfile
import threading
import zipfile
from pathlib import Path

import jail
from core import OmninstallError, human, out, which
from system import box_on

MAX_FILES, MAX_BYTES = 400_000, 60_000_000_000


# --------------------------------------------------------------------------- streams
def open_stream(raw, head=None):
    """Decompress gzip/xz/bz2/zstd from a file object (seekable)."""
    head = head or raw.read(6)
    raw.seek(-len(head), 1)
    if head[:2] == b"\x1f\x8b":
        return gzip.GzipFile(fileobj=raw)
    if head[:6] == b"\xfd7zXZ\x00" or head[:3] == b"\x5d\x00\x00":
        return lzma.LZMAFile(raw)
    if head[:3] == b"BZh":
        return bz2.BZ2File(raw)
    if head[:4] == b"\x28\xb5\x2f\xfd":
        try:
            from compression import zstd   # Python 3.14+
            return zstd.ZstdFile(raw)
        except ImportError:
            pass
        if not which("zstd"):
            raise OmninstallError("Falta el programa «zstd» para abrir este paquete.", "The «zstd» program is needed to open this package.")
        p = subprocess.Popen([which("zstd"), "-dcq"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        import threading

        def feed():
            try:
                shutil.copyfileobj(raw, p.stdin, 1 << 18)
                p.stdin.close()
            except OSError:   # the reader stopped early: enough data
                pass
        threading.Thread(target=feed, daemon=True).start()
        return p.stdout
    return raw


class Window(io.RawIOBase):
    """A read-only slice of a file, so a member of an ar/rpm can be read without copying it to disk."""

    def __init__(self, f, start, size):
        self.f, self.start, self.size, self.pos = f, start, size, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, off, whence=0):
        self.pos = max(0, {0: 0, 1: self.pos, 2: self.size}[whence] + off)
        return self.pos

    def tell(self):
        return self.pos

    def readinto(self, b):
        self.f.seek(self.start + self.pos)
        d = self.f.read(min(len(b), max(0, self.size - self.pos)))
        b[:len(d)] = d
        self.pos += len(d)
        return len(d)


def ar_members(f):
    """{name: (offset, size)} of an ar archive (.deb)."""
    f.seek(0)
    if f.read(8) != b"!<arch>\n":
        raise OmninstallError("El .deb está dañado.", "The .deb file is damaged.")
    res = {}
    while True:
        h = f.read(60)
        if len(h) < 60:
            return res
        size = h[48:58].strip()
        if not size.isdigit():   # a negative size would read the same entry for ever
            raise OmninstallError("El .deb está dañado.", "The .deb file is damaged.")
        size = int(size)
        res[h[:16].decode("latin-1").strip().rstrip("/")] = (f.tell(), size)
        f.seek(size + size % 2, 1)


# --------------------------------------------------------------------------- safe extraction
def _inside(dest, name):
    p = os.path.normpath(os.path.join(dest, name.lstrip("/")))
    if p != dest and not p.startswith(dest + os.sep):
        raise OmninstallError(f"Paquete peligroso: quiere escribir fuera de su carpeta ({name}).", f"Dangerous package: it tries to write outside its folder ({name}).")
    return p


def _within(dest, path):
    """The real path (following the links already extracted), which must still be inside dest."""
    real = os.path.realpath(path)
    if real != dest and not real.startswith(dest + os.sep):
        raise OmninstallError("Paquete peligroso: usa enlaces para salir de su carpeta.", "Dangerous package: it uses links to leave its folder.")
    return real


def _folder(dest, path):
    """Create a folder, checked first: makedirs follows links."""
    real = _within(dest, path)
    os.makedirs(real, exist_ok=True)
    return real


def _budget(dest):
    """How much may be unpacked: what fits, leaving some room for the system."""
    return min(MAX_BYTES, max(0, shutil.disk_usage(dest).free - 300_000_000))


def _measure(count, total, room):
    if count > MAX_FILES or total > MAX_BYTES:
        raise OmninstallError("El comprimido es desmesurado.", "The archive is abnormally large.")
    if total > room:
        raise OmninstallError(f"No cabe en el disco: abierto ocupa más de {human(room)}.", f"It does not fit on the disk: unpacked it takes more than {human(room)}.")


@contextlib.contextmanager
def _links(dest):
    """The links created so far. One can end outside once those it goes through exist: they are taken away at the end, also if it fails halfway."""
    links = []
    try:
        yield links
    finally:
        bad = True
        while bad:
            bad = [p for p in links if os.path.islink(p) and not (os.path.realpath(p) + os.sep).startswith(dest + os.sep)]
            for p in bad:
                os.unlink(p)


def _link(dest, path, target, root_links):
    """Create a symbolic link only if it stays inside dest. Absolute links of system packages are re-rooted."""
    path = os.path.join(_folder(dest, os.path.dirname(path)), os.path.basename(path))
    if target.startswith("/"):
        if not root_links:
            raise OmninstallError(f"Paquete peligroso: enlace a {target}.", f"Dangerous package: link to {target}.")
        target = os.path.relpath(os.path.join(dest, target.lstrip("/")), os.path.dirname(path))
    end = os.path.realpath(os.path.join(os.path.dirname(path), target))
    if end != dest and not end.startswith(dest + os.sep):
        if root_links:
            return
        raise OmninstallError(f"Paquete peligroso: enlace fuera de su carpeta ({target}).", f"Dangerous package: link outside its folder ({target}).")
    if os.path.lexists(path):
        os.unlink(path)
    os.symlink(target, path)


def _twin(dest, src, path):
    """A hard link (or a copy) of a file already extracted: never through a link that leaves dest."""
    src = _within(dest, src)
    if not os.path.isfile(src) or src == os.path.realpath(path):
        return
    if os.path.lexists(path):
        os.unlink(path)
    try:
        os.link(src, path)
    except OSError:
        shutil.copy2(src, path)


def extract_tar(fileobj, dest, ctx=None, root_links=False):
    dest = os.path.realpath(dest)
    os.makedirs(dest, exist_ok=True)
    count, total, room = 0, 0, _budget(dest)
    with _links(dest) as links, tarfile.open(fileobj=fileobj, mode="r|") as t:
        for m in t:
            count, total = count + 1, total + (m.size if m.isreg() else 0)
            _measure(count, total, room)
            if ctx:
                ctx.check()
            path = _inside(dest, m.name)
            if m.isdir():
                _folder(dest, path)
                continue
            _folder(dest, os.path.dirname(path))
            if m.issym():
                _link(dest, path, m.linkname, root_links)
                links.append(path)
            elif m.islnk():
                _twin(dest, _inside(dest, m.linkname), path)
            elif m.isreg():   # devices, sockets and pipes are ignored
                _write(path, t.extractfile(m), m.mode)


def _write(path, src, mode, size=None):
    """Copy src to a new file, in pieces. With `size`, exactly that many bytes."""
    if os.path.lexists(path):
        os.unlink(path)
    with open(path, "wb") as f:
        if size is None:
            shutil.copyfileobj(src, f, 1 << 18)
        while size:
            chunk = src.read(min(size, 1 << 18))
            if not chunk:
                raise OmninstallError("El paquete está dañado.", "The package is damaged.")
            f.write(chunk)
            size -= len(chunk)
    os.chmod(path, 0o644 | (0o111 if mode & 0o111 else 0))   # never setuid


def extract_cpio(f, dest, ctx=None):
    """newc cpio: the payload of an .rpm."""
    dest = os.path.realpath(dest)
    os.makedirs(dest, exist_ok=True)

    def exact(n):
        b = b""
        while len(b) < n:
            c = f.read(n - len(b)) if n < 1 << 20 else b""   # headers, names and links: never big
            if not c:
                raise OmninstallError("El .rpm está dañado.", "The .rpm file is damaged.")
            b += c
        return b
    twins = {}
    count, total, room = 0, 0, _budget(dest)
    with _links(dest) as links:
        while True:
            h = exact(110)
            if h[:6] not in (b"070701", b"070702"):
                raise OmninstallError("Formato interno del .rpm desconocido.", "Unknown internal .rpm format.")
            ino, mode, _u, _g, nlink, _t, size, _a, _b, _c, _d, namesize, _k = (int(h[6 + i * 8:14 + i * 8], 16) for i in range(13))
            name = exact(namesize)[:-1].decode("utf-8", "replace")
            exact((4 - (110 + namesize) % 4) % 4)
            if name == "TRAILER!!!":
                return
            if ctx:
                ctx.check()
            count, total = count + 1, total + size
            _measure(count, total, room)
            path = _inside(dest, name)
            kind = stat.S_IFMT(mode)
            if kind == stat.S_IFREG:
                _folder(dest, os.path.dirname(path))
                _write(path, f, mode, size)
                if nlink > 1:   # hard links: only the last one carries the data
                    for other in twins.pop(ino, []) if size else []:
                        _folder(dest, os.path.dirname(other))
                        _twin(dest, path, other)
                    if not size:
                        twins.setdefault(ino, []).append(path)
            else:
                body = exact(size)
                if kind == stat.S_IFDIR:
                    _folder(dest, path)
                elif kind == stat.S_IFLNK:
                    _link(dest, path, body.decode("utf-8", "replace"), True)
                    links.append(path)
            exact((4 - size % 4) % 4)


def keyfile(path, group):
    """A group of a .desktop, .flatpakref… The last one of two equal keys counts, as in GLib; other groups never mix in."""
    c = configparser.RawConfigParser(strict=False, delimiters=("=",), interpolation=None)
    c.optionxform = str
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            c.read_string(f.read(1 << 20))
        return dict(c[group]) if group in c else {}
    except (OSError, configparser.Error):
        return {}


def extract_zip(path, dest, ctx=None):
    dest = os.path.realpath(dest)
    os.makedirs(dest, exist_ok=True)
    with _links(dest) as links, zipfile.ZipFile(path) as z:
        infos = z.infolist()
        _measure(len(infos), sum(i.file_size for i in infos), _budget(dest))
        for i in infos:
            if ctx:
                ctx.check()
            name = i.filename.replace("\\", "/")
            p = _inside(dest, name)
            if name.endswith("/"):   # also «App\\», from zips made on Windows
                _folder(dest, p)
                continue
            _folder(dest, os.path.dirname(p))
            mode = i.external_attr >> 16
            if stat.S_ISLNK(mode):
                _link(dest, p, zip_read(z, i, 65536).decode("utf-8", "replace"), False)
                links.append(p)
            else:
                with z.open(i) as src:
                    _write(p, src, mode)


def zip_read(z, name, limit):
    """A small member of a zip, read whole only if it really is small."""
    with z.open(name) as f:
        d = f.read(limit + 1)
    if len(d) > limit:
        raise OmninstallError("El paquete está dañado o es una trampa.", "The package is damaged or is a trap.")
    return d


def seven_zip():
    return which("7z", "7zz", "7za", "7zr")


def volumes(path):
    """The file and, when it is one piece of a split archive (.001, .part1.rar, .r00, .z01), the other pieces next to it."""
    folder, name = os.path.split(os.path.abspath(path))
    m = re.fullmatch(r"(?i)(.+?)(\.\d{3}|\.part\d+\.rar|\.rar|\.zip)", name)
    like = re.compile(re.escape(m[1]) + r"(?i:\.\d{3}|\.part\d+\.rar|\.[rz]\d\d)") if m else None
    try:
        return [str(path)] + [os.path.join(folder, n) for n in sorted(os.listdir(folder)) if n != name and like.fullmatch(n)][:999] if m else [str(path)]
    except OSError:
        return [str(path)]


def boxed(args, path, dest=None):
    """7-Zip in its box (jail.py): of your files it sees only this one, it has no network and it can only write in dest. It
    reads discs and archives from anywhere: a bug in it, or a link trick, cannot reach your files."""
    tool = seven_zip()
    return jail.box([tool, *args], read=[tool, os.path.realpath(tool), *volumes(path)], write=[dest] if dest else [], net=False)


def extract_7z(ctx, path, dest, patterns=()):
    """ISO, DMG, 7z, cab… through 7-Zip, refusing anything that ends outside dest."""
    if not seven_zip():
        raise OmninstallError("Hace falta 7-Zip para abrir este archivo.", "7-Zip is needed to open this file.")
    box_on(ctx)
    os.makedirs(dest, exist_ok=True)
    size = re.findall(r"^(?:\S+ \S+)?\s+(\d+)\s+(?:\d+\s+)?\d+ files", out(boxed(["l", str(path), *patterns], path), 60, check=False), re.M)
    _measure(0, int(size[-1]) if size else 0, _budget(dest))
    root = os.path.realpath(dest)
    try:
        code = ctx.run(boxed(["x", "-y", f"-o{dest}", str(path), *patterns], path, dest), ok=(0, 1, 2))   # 2: dmg/iso trailing data warnings
    finally:
        with _links(root) as links:
            links += [os.path.join(d, n) for d, dirs, files in os.walk(root) for n in dirs + files if os.path.islink(os.path.join(d, n))]
    bad = next((x for x in list(getattr(ctx, "lines", []))[-60:] if re.search(r"CRC Failed|Data Error|Unexpected end", x)), None) if code == 2 else None
    if bad:
        raise OmninstallError(f"El archivo está dañado o incompleto ({bad.strip()[:120]}). Bájalo otra vez.", f"The file is damaged or incomplete ({bad.strip()[:120]}). Download it again.")


# --------------------------------------------------------------------------- package metadata
class Brief:
    """The beginning of a compressed stream: a trap that unpacks to terabytes keeps nobody waiting."""
    def __init__(self, f, left=64 << 20):
        self.f, self.left = f, left

    def read(self, n):
        self.left -= n
        if self.left < 0:
            raise OmninstallError("El paquete está dañado o es una trampa.", "The package is damaged or is a trap.")
        return self.f.read(n)


def deb_control(path):
    with open(path, "rb") as f:
        name, (off, size) = next(((n, v) for n, v in ar_members(f).items() if n.startswith("control.tar")), (None, (0, 0)))
        if not name:
            raise OmninstallError("El .deb no tiene ficha de control.", "The .deb has no control data.")
        with tarfile.open(fileobj=Brief(open_stream(Window(f, off, size))), mode="r|") as t:
            for m in t:
                if m.name.lstrip("./") == "control":
                    return fields(t.extractfile(m).read(4_000_000).decode("utf-8", "replace"))
    return {}


def fields(text):
    d, last = {}, None
    for line in text.splitlines():
        if line[:1] in " \t" and last:
            d[last] += "\n" + line.strip()
        elif ":" in line:
            last, _, v = line.partition(":")
            d[last] = v.strip()
    return d


def deb_data(f):
    off, size = next((v for n, v in ar_members(f).items() if n.startswith("data.tar")), (0, 0))
    if not size:
        raise OmninstallError("El .deb está dañado.", "The .deb file is damaged.")
    return open_stream(Window(f, off, size))


def deb_list(path, limit=4000):
    names = []
    with open(path, "rb") as f, tarfile.open(fileobj=deb_data(f), mode="r|") as t:
        for m in t:
            names.append(m.name.lstrip("."))
            if len(names) >= limit:
                break
    return names


RPM_TAGS = {1000: "name", 1001: "version", 1002: "release", 1004: "summary", 1005: "description", 1022: "arch", 1011: "vendor", 1020: "url"}


def rpm_open(path):
    """(metadata, file object placed at the start of the compressed payload)."""
    f = open(path, "rb")
    if f.read(4) != b"\xed\xab\xee\xdb":
        raise OmninstallError("El .rpm está dañado.", "The .rpm file is damaged.")
    f.seek(96)
    meta = {}
    for part in range(2):   # signature, then header
        h = f.read(16)
        if h[:3] != b"\x8e\xad\xe8":
            raise OmninstallError("El .rpm está dañado.", "The .rpm file is damaged.")
        n, size = struct.unpack(">II", h[8:16])
        if n > 1 << 20 or size > 1 << 28:   # rpm's own limit is 256 MB
            raise OmninstallError("El .rpm está dañado.", "The .rpm file is damaged.")
        index, store = f.read(16 * n), f.read(size)
        if part == 0:
            f.seek((8 - f.tell() % 8) % 8, 1)
            continue
        for i in range(n):
            tag, typ, off, _cnt = struct.unpack(">IIII", index[i * 16:i * 16 + 16])
            if tag in RPM_TAGS and typ in (6, 8, 9):
                meta[RPM_TAGS[tag]] = store[off:store.index(b"\0", off)].decode("utf-8", "replace")
    return meta, f


def elf_info(path):
    """{'arch', 'type'} of an ELF file, or None."""
    try:
        with open(path, "rb") as f:
            h = f.read(64)
    except OSError:
        return None
    if h[:4] != b"\x7fELF" or len(h) < 52:
        return None
    end = "<" if h[5] == 1 else ">"
    kind, machine = struct.unpack(end + "HH", h[16:20])
    info = {"arch": {3: "i386", 62: "x86_64", 183: "aarch64", 40: "armv7l", 243: "riscv64"}.get(machine, str(machine)), "type": kind}
    if h[4] == 2:
        shoff, = struct.unpack(end + "Q", h[40:48])
        size, num = struct.unpack(end + "HH", h[58:62])
    else:
        shoff, = struct.unpack(end + "I", h[32:36])
        size, num = struct.unpack(end + "HH", h[46:50])
    info["end"] = shoff + size * num   # where an AppImage stores its squashfs
    return info


def elf_needed(path):
    """Libraries an ELF program asks for (DT_NEEDED), read from the file: nothing is executed
    (`ldd` may run the program, so Omninstall never uses it on downloads)."""
    try:
        with open(path, "rb") as f:
            h = f.read(64)
            if h[:4] != b"\x7fELF":
                return None
            b64, end = h[4] == 2, "<" if h[5] == 1 else ">"
            if b64:
                phoff, = struct.unpack(end + "Q", h[32:40])
                phsize, phnum = struct.unpack(end + "HH", h[54:58])
            else:
                phoff, = struct.unpack(end + "I", h[28:32])
                phsize, phnum = struct.unpack(end + "HH", h[42:46])
            f.seek(phoff)
            loads, dyn = [], None
            for _ in range(min(phnum, 256)):
                ph = f.read(phsize)
                if b64:
                    ptype, _, off, vaddr, _, filesz = struct.unpack(end + "IIQQQQ", ph[:40])
                else:
                    ptype, off, vaddr, _, filesz = struct.unpack(end + "IIIII", ph[:20])
                if ptype == 1:
                    loads.append((vaddr, off, filesz))
                elif ptype == 2:
                    dyn = (off, filesz)
            if not dyn:
                return {"64": b64, "needed": []}
            f.seek(dyn[0])
            raw = f.read(min(dyn[1], 1 << 20))
            fmt, step = (end + "qQ", 16) if b64 else (end + "iI", 8)
            needed, strtab = [], None
            for i in range(0, len(raw) - step + 1, step):
                tag, val = struct.unpack(fmt, raw[i:i + step])
                if tag == 0:
                    break
                if tag == 1:
                    needed.append(val)
                elif tag == 5:
                    strtab = val
            base = next((off + strtab - va for va, off, size in loads if va <= (strtab or -1) < va + size), None)
            if base is None:
                return {"64": b64, "needed": []}
            names = []
            for n in needed[:200]:
                f.seek(base + n)
                names.append(f.read(256).split(b"\0", 1)[0].decode("utf-8", "replace"))
            return {"64": b64, "needed": names}
    except (OSError, struct.error):
        return None


# --------------------------------------------------------------------------- Windows files
def pe_info(path):
    """Name, version, architecture, installer type and icon offsets of a Windows program."""
    res = {"arch": None, "dotnet": False, "strings": {}, "installer": None, "damaged": False}
    try:
        with open(path, "rb") as f:
            if f.read(2) != b"MZ":
                return None
            f.seek(0x3C)
            pe = struct.unpack("<I", f.read(4))[0]
            f.seek(pe)
            if f.read(4) != b"PE\0\0":
                return None
            machine, nsec, _, _, _, optsize, _ = struct.unpack("<HHIIIHH", f.read(20))
            opt = f.read(optsize)
            res["arch"] = {0x14C: "i386", 0x8664: "x86_64", 0xAA64: "aarch64"}.get(machine, hex(machine))
            dirs = 96 if opt[:2] == b"\x0b\x01" else 112
            rsrc_rva, rsrc_size = struct.unpack("<II", opt[dirs + 16:dirs + 24])
            if len(opt) >= dirs + 15 * 8:
                res["dotnet"] = struct.unpack("<I", opt[dirs + 112:dirs + 116])[0] != 0
            res["gui"] = struct.unpack("<H", opt[68:70])[0] != 3
            size = os.path.getsize(path)
            for _ in range(nsec):
                s = f.read(40)
                va, rsize, rptr = struct.unpack("<III", s[12:24])
                vsize, = struct.unpack("<I", s[8:12])
                res["damaged"] |= rptr + rsize > size + 4096   # a download cut halfway
                if rsrc_rva and va <= rsrc_rva < va + max(vsize, rsize):
                    res["rsrc"] = (rptr + rsrc_rva - va, min(rsize, 40_000_000), rsrc_rva)
            f.seek(0)
            head = f.read(3_000_000)
            f.seek(max(0, size - 400_000))
            head += f.read()
            for key, marks in (("inno", (b"Inno Setup",)), ("nsis", (b"Nullsoft", b"NullsoftInst")), ("burn", (b".wixburn",)),
                               ("installshield", (b"InstallShield",)), ("7zsfx", (b";!@Install@!UTF-8!",)), ("squirrel", (b"SquirrelTemp",)),
                               ("icarus", (b"sfx-info/params", "ICARUS_".encode("utf-16-le")))):   # Gen Digital: CCleaner, Avast, AVG
                if any(m in head for m in marks):
                    res["installer"] = key
                    break
            else:
                if b"WinRAR SFX" in head and rar_installs(head):
                    res["installer"] = "winrar" if b"Setup=uninstall.exe /setup" in head else "rarsfx"   # its own is the only one known to go by itself
            if "rsrc" in res:
                off, n, _ = res["rsrc"]
                f.seek(off)
                res["strings"] = version_strings(f.read(n))
            what = " ".join(res["strings"].get(k, "") for k in ("FileDescription", "OriginalFilename"))
            if not res["installer"] and re.search(r"(?i)(?<!un)(setup|install(er)?)(\.exe)?\b", what):   # none of the known ones, but it says so
                res["installer"] = "7zip" if "7-Zip" in what else "other"
    except (OSError, struct.error, ValueError, IndexError):
        res["damaged"] = True
        return res if res["arch"] else None
    return res


def rar_installs(head):
    """A program packed with WinRAR installs itself (WinRAR's own does) when it unpacks where it stays and then runs something, or when what
    it runs is called an installer. A portable one unpacks to a temporary folder (TempMode) and runs the program."""
    runs = re.search(rb"(?<![^\r\n\0])Setup=([^\r\n\0]*)", head)
    return bool(runs and (not re.search(rb"(?<![^\r\n\0])TempMode", head) or re.search(rb"(?i)setup|instal|\.msi\b", runs[1])))


def version_strings(data):
    d = {}
    for key in ("ProductName", "FileDescription", "CompanyName", "ProductVersion", "FileVersion", "OriginalFilename"):
        k = key.encode("utf-16-le")
        i = data.find(k + b"\0\0")
        if i < 0:
            continue
        i += len(k)
        while data[i:i + 2] == b"\0\0":
            i += 2
        j = i
        while j < len(data) - 1 and data[j:j + 2] != b"\0\0" and j - i < 512:
            j += 2
        v = data[i:j].decode("utf-16-le", "replace").strip()
        if v and v.isprintable():
            d[key] = v
    return d


def pe_icon(path):
    """The largest icon of an .exe as (extension, bytes), or None."""
    pe = pe_info(path)
    if not pe or "rsrc" not in pe:
        return None
    off, size, rva = pe["rsrc"]
    with open(path, "rb") as f:
        f.seek(off)
        d = f.read(size)

    def entries(at):
        named, ids = struct.unpack("<HH", d[at + 12:at + 16])
        return [struct.unpack("<II", d[at + 16 + i * 8:at + 24 + i * 8]) for i in range(named + ids)]

    def leaves(kind):
        res = {}
        for tid, toff in entries(0):
            if tid == kind and toff >> 31:
                for rid, roff in entries(toff & 0x7FFFFFFF):
                    lang = entries(roff & 0x7FFFFFFF)[0][1] if roff >> 31 else roff
                    r, n = struct.unpack("<II", d[lang:lang + 8])
                    res.setdefault(rid, d[r - rva:r - rva + n])
        return res
    try:
        icons, groups = leaves(3), leaves(14)
        if not groups:
            return None
        g = next(iter(groups.values()))
        best = None
        for i in range(struct.unpack("<H", g[4:6])[0]):
            w, h, colors, res_, planes, bits, _n, rid = struct.unpack("<BBBBHHIH", g[6 + i * 14:20 + i * 14])
            if rid in icons and (best is None or (w or 256, bits) > best[0]):
                best = ((w or 256, bits), (w, h, colors, res_, planes, bits), icons[rid])
        if not best:
            return None
        if best[2][:8] == b"\x89PNG\r\n\x1a\n":
            return "png", best[2]
        return "ico", struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", *best[1], len(best[2]), 22) + best[2]
    except (struct.error, IndexError, KeyError):
        return None


def lnk_target(path):
    """(target, arguments) of a Windows shortcut."""
    d = Path(path).read_bytes()
    if d[:4] != b"L\0\0\0":
        return None
    flags, = struct.unpack("<I", d[20:24])
    p, target, args = 76, None, ""
    if flags & 1:
        p += 2 + struct.unpack("<H", d[p:p + 2])[0]
    if flags & 2:
        size, hsize, lflags, _vol, local = struct.unpack("<IIIII", d[p:p + 20])
        if lflags & 1:
            if hsize >= 0x24:
                u, = struct.unpack("<I", d[p + 28:p + 32])
                e = u
                while d[p + e:p + e + 2] not in (b"\0\0", b""):
                    e += 2
                target = d[p + u:p + e].decode("utf-16-le", "replace")
            if not target:
                target = d[p + local:d.index(b"\0", p + local)].decode("cp1252", "replace")
        p += size
    for bit in (4, 8, 16, 32, 64):   # description, relative path, folder, arguments, icon
        if flags & bit:
            n, = struct.unpack("<H", d[p:p + 2])
            w = 2 if flags & 128 else 1
            text = d[p + 2:p + 2 + n * w].decode("utf-16-le" if w == 2 else "cp1252", "replace").split("\0", 1)[0]   # some count the final NUL
            p += 2 + n * w
            if bit == 32:
                args = text
    return (target, args) if target else None


# --------------------------------------------------------------------------- Android
def apk_package(path):
    """Package name, version and native code of an .apk, reading its binary manifest."""
    res = {"package": None, "version": None, "abis": []}
    with zipfile.ZipFile(path) as z:
        res["abis"] = sorted({n.split("/")[1] for n in z.namelist() if n.startswith("lib/") and n.count("/") >= 2})
        try:
            d = zip_read(z, "AndroidManifest.xml", 32_000_000)
            n, _styles, flags, start = struct.unpack("<IIII", d[16:32])
            offs = struct.unpack(f"<{n}I", d[36:36 + 4 * n])

            def text(i):   # only the ones that are looked at: thousands of entries may share one long string
                p = 8 + start + offs[i]
                if flags & 256:
                    p += 2 if d[p] & 128 else 1
                    ln = d[p]
                    p += 1
                    if ln & 128:
                        ln = (ln & 127) << 8 | d[p]
                        p += 1
                    return d[p:p + ln].decode("utf-8", "replace")
                ln, = struct.unpack("<H", d[p:p + 2])
                return d[p + 2:p + 2 + ln * 2].decode("utf-16-le", "replace")
            p = 8 + struct.unpack("<I", d[12:16])[0]
            while p < len(d) - 8:
                kind, _, size = struct.unpack("<HHI", d[p:p + 8])
                if kind == 0x0102:
                    if text(struct.unpack("<I", d[p + 20:p + 24])[0]) == "manifest":
                        count, = struct.unpack("<H", d[p + 28:p + 30])
                        for i in range(count):
                            a = d[p + 36 + i * 20:p + 56 + i * 20]
                            _ns, name, raw, _t, val = struct.unpack("<IIIII", a)
                            key = text(name)
                            if key in ("package", "versionName"):
                                res["package" if key == "package" else "version"] = text(raw) if raw < n else str(val)
                    break
                p += max(size, 8)
        except (KeyError, struct.error, IndexError):
            pass
    if res["package"] and not re.fullmatch(r"[A-Za-z][\w]*(\.[A-Za-z][\w]*)+", res["package"]):
        res["package"] = None
    return res


ASKED = threading.local()   # .box: 7-Zip is here but could not be isolated, so nobody looked inside (inspector.py asks to turn isolation on)


def list_7z(path, limit=20000):
    """Names inside. Nothing when 7-Zip is missing or cannot be isolated."""
    ASKED.box = bool(seven_zip()) and not jail.bwrap()
    if ASKED.box or not seven_zip():
        return []
    return re.findall(r"^Path = (.+)$", out(boxed(["l", "-slt", "-ba", str(path)], path), 40, check=False), re.M)[:limit]


# --------------------------------------------------------------------------- disc images and Windows Store packages
def iso_label(path):
    """Volume name of an ISO 9660 disc ("Win11_24H2_Spanish_x64", "Ubuntu 24.04 LTS amd64")."""
    try:
        with open(path, "rb") as f:
            f.seek(0x8001)
            if f.read(5) != b"CD001":
                return ""
            f.seek(0x8028)
            return f.read(32).decode("ascii", "replace").strip()
    except OSError:
        return ""


def _attr(tag, name):
    m = re.search(rf'\b{name}\s*=\s*"([^"]*)"', tag or "")
    return m[1] if m else ""


def appx_manifest(text):
    """The few fields Omninstall needs from an AppxManifest.xml, read with patterns (no XML parser, no entity tricks)."""
    ident = re.search(r"<Identity\b[^>]*>", text)
    apps = re.findall(r"<Application\b[^>]*>", text)
    shown = re.search(r"<DisplayName>([^<]{1,200})</DisplayName>", text)
    pub = re.search(r"<PublisherDisplayName>([^<]{1,200})</PublisherDisplayName>", text)
    return {"name": _attr(ident.group(0) if ident else "", "Name"), "version": _attr(ident.group(0) if ident else "", "Version"),
            "arch": _attr(ident.group(0) if ident else "", "ProcessorArchitecture"), "display": shown[1].strip() if shown else "",
            "publisher": pub[1].strip() if pub else "", "apps": [{"exe": _attr(a, "Executable"), "entry": _attr(a, "EntryPoint")} for a in apps]}


def msix_info(path):
    """Manifest of an .msix/.appx, or of the package a bundle would install on this PC (inner name in "inner")."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if "AppxManifest.xml" in names:
            return {**appx_manifest(zip_read(z, "AppxManifest.xml", 4_000_000).decode("utf-8", "replace")), "inner": None}
        inner = msix_pick([n for n in names if n.lower().endswith((".msix", ".appx")) and "/" not in n])
        if not inner:
            raise OmninstallError("Este paquete no trae ninguna app para este PC.", "This bundle has no app for this PC.")
        with z.open(inner) as raw, zipfile.ZipFile(raw) as zi:   # bundles store their packages uncompressed: seeking is cheap
            return {**appx_manifest(zip_read(zi, "AppxManifest.xml", 4_000_000).decode("utf-8", "replace")), "inner": inner}


def msix_pick(names):
    """The package of a bundle for this processor: x64, then neutral, then x86 (resource-only packages never)."""
    machine = os.uname().machine
    order = ["arm64", "x64", "neutral", "x86"] if machine == "aarch64" else ["x64", "neutral", "x86"]
    best = None
    for n in names:
        low = n.lower()
        if re.search(r"(^|[_.-])(language|scale|resources?)[-_.]", low) or "_scale-" in low:
            continue
        arch = next((a for a in order if re.search(rf"(^|[_.-]){a}([_.-]|$)", low)), "neutral")
        if best is None or order.index(arch) < order.index(best[0]):
            best = (arch, n)
    return best and best[1]
