# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Which Linux is this and how does it install software: one table for every package manager."""
import filecmp
import json
import os
import platform
import re
import shutil
import subprocess
import sys

import jail
from core import CACHE, HOME, Job, OmninstallError, Step, T, as_root, checked, human, lenient, out, which

# Machine names used by each world
ARCH = {"amd64": "x86_64", "arm64": "aarch64", "armv8l": "aarch64", "i686": "i386", "i586": "i386"}.get(platform.machine(), platform.machine())
DEB_ARCH = {"x86_64": "amd64", "aarch64": "arm64", "i386": "i386", "armv7l": "armhf"}.get(ARCH, ARCH)
VALID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9@._+:/~-]{0,127}$")   # a package name or Flatpak id, never an option


def os_release():
    for f in ("/etc/os-release", "/usr/lib/os-release"):
        try:
            with open(f, encoding="utf-8") as h:
                return {k: v.strip().strip("\"'") for k, _, v in (x.strip().partition("=") for x in h) if v}
        except OSError:
            continue
    return {}


APT = ["apt-get", "-o", "DPkg::Lock::Timeout=300"]   # the update manager may be working: wait for it instead of failing


APT_STATE = ("/var/lib/apt/lists", "/var/lib/apt/lists/partial", "/var/lib/dpkg/status", "/etc/apt/sources.list", "/etc/apt/sources.list.d", "/etc/apt/preferences.d")
_asked = {}


class PM:
    """A package manager. Each entry: argv lists; {p} is replaced by the package names or the file."""
    TABLE = {
        "apt": dict(bin="apt-get", refresh=[*APT, "update"], install=[*APT, "install", "-y"], file=[*APT, "install", "-y"],
                    remove=[*APT, "purge", "-y"], upgrade=[*APT, "upgrade", "--with-new-pkgs", "-y"], orphans=[*APT, "autoremove", "--purge", "-y"],
                    clean=["apt-get", "clean"], native=".deb"),
        "dnf": dict(bin="dnf", install=["dnf", "install", "-y"], file=["dnf", "install", "-y"], remove=["dnf", "remove", "-y"],
                    upgrade=["dnf", "upgrade", "-y", "--refresh"], orphans=["dnf", "autoremove", "-y"], clean=["dnf", "clean", "all"], native=".rpm"),
        "yum": dict(bin="yum", install=["yum", "install", "-y"], file=["yum", "install", "-y"], remove=["yum", "remove", "-y"],
                    upgrade=["yum", "update", "-y"], orphans=["yum", "autoremove", "-y"], clean=["yum", "clean", "all"], native=".rpm"),
        "zypper": dict(bin="zypper", refresh=["zypper", "-n", "refresh"], install=["zypper", "-n", "install", "-l"],
                       file=["zypper", "-n", "install", "-l", "--allow-unsigned-rpm"], remove=["zypper", "-n", "remove", "--clean-deps"],
                       upgrade=["zypper", "-n", "update", "-l"], clean=["zypper", "clean", "--all"], native=".rpm"),
        "pacman": dict(bin="pacman", install=["pacman", "-S", "--needed", "--noconfirm"], file=["pacman", "-U", "--noconfirm"],
                       remove=["pacman", "-Rns", "--noconfirm"], upgrade=["pacman", "-Syu", "--noconfirm"],
                       orphans=["sh", "-c", "p=$(pacman -Qdtq); [ -z \"$p\" ] || pacman -Rns --noconfirm $p"],
                       clean=["pacman", "-Sc", "--noconfirm"], native=".pkg.tar"),
        "apk": dict(bin="apk", refresh=["apk", "update"], install=["apk", "add"], file=["apk", "add", "--allow-untrusted"], remove=["apk", "del"],
                    upgrade=["apk", "upgrade", "-U"], clean=["apk", "cache", "clean"], native=".apk"),
        "xbps": dict(bin="xbps-install", refresh=["xbps-install", "-S"], install=["xbps-install", "-Sy"], remove=["xbps-remove", "-Ry"],
                     upgrade=["sh", "-c", "xbps-install -Syu xbps && xbps-install -Syu"], orphans=["xbps-remove", "-oy"],
                     clean=["xbps-remove", "-Oy"], native=".xbps"),
        "eopkg": dict(bin="eopkg", refresh=["eopkg", "update-repo", "-y"], install=["eopkg", "install", "-y"], file=["eopkg", "install", "-y"],
                      remove=["eopkg", "remove", "-y"], upgrade=["eopkg", "upgrade", "-y"], orphans=["eopkg", "remove-orphans", "-y"],
                      clean=["eopkg", "delete-cache"], native=".eopkg"),
        "emerge": dict(bin="emerge", install=["emerge", "--ask=n", "--noreplace"], remove=["emerge", "--ask=n", "--depclean"],
                       upgrade=["emerge", "--ask=n", "-uDN", "@world"], orphans=["emerge", "--ask=n", "--depclean"], native=None),
        # Image-based systems: packages are layered and need a restart, so Omninstall prefers Flatpak or your user folder there.
        "rpm-ostree": dict(bin="rpm-ostree", install=["rpm-ostree", "install", "--idempotent", "-y"], file=["rpm-ostree", "install", "-y"],
                           remove=["rpm-ostree", "uninstall", "-y"], upgrade=["rpm-ostree", "upgrade"], clean=["rpm-ostree", "cleanup", "-m"], native=".rpm"),
        "transactional": dict(bin="transactional-update", install=["transactional-update", "-n", "pkg", "install", "-l"],
                              file=["transactional-update", "-n", "pkg", "install", "-l"], remove=["transactional-update", "-n", "pkg", "remove"],
                              upgrade=["transactional-update", "-n", "dup"], native=".rpm"),
    }

    def __init__(self, name):
        self.name, self.t = name, self.TABLE.get(name, {})
        self.native = self.t.get("native")
        # zypper: done, but restart the PC (102) or zypper (103), some repository skipped (106), a package's own script failed (107)
        self.ok = (0, 102, 103, 106, 107) if name in ("zypper", "transactional") else (0,)

    @classmethod
    def detect(cls):
        rel = os_release()
        ids = f"{rel.get('ID', '')} {rel.get('ID_LIKE', '')}".split()
        if os.path.exists("/run/ostree-booted") and which("rpm-ostree"):
            return cls("rpm-ostree")
        if which("transactional-update") and os.statvfs("/").f_flag & os.ST_RDONLY:   # MicroOS, Aeon, Kalpa
            return cls("transactional")
        if "nixos" in ids:
            return cls("nix")
        prefer = {"debian": "apt", "ubuntu": "apt", "fedora": "dnf", "rhel": "dnf", "suse": "zypper", "opensuse": "zypper", "arch": "pacman",
                  "alpine": "apk", "void": "xbps", "solus": "eopkg", "gentoo": "emerge"}
        order = [prefer[i] for i in ids if i in prefer] + list(cls.TABLE)   # apt may also exist on Fedora or Arch
        for n in order:
            if which(cls.TABLE[n]["bin"]):
                return cls(n)
        return cls("none")

    # --- questions (read only, no root)
    def has(self, pkg):
        """Is the package available in the configured repositories?"""
        if not VALID.match(pkg):
            return False
        n = self.name
        if n == "apt":   # every card asks for the same few: the answer holds while its lists do not change
            stamp = tuple(os.stat(p).st_mtime_ns if os.path.exists(p) else 0 for p in APT_STATE)
            if len(_asked) > 500:
                _asked.clear()
            got = _asked.get((pkg, stamp))
            if got is None:
                got = _asked[pkg, stamp] = self._has(pkg)
            return got
        return self._has(pkg)

    def _has(self, pkg):
        n = self.name
        if n == "apt":
            m = re.search(r"Candidate: (.+)", out(["apt-cache", "policy", pkg]))
            return bool(m and m[1] != "(none)")
        if n in ("dnf", "yum", "rpm-ostree"):
            return bool(out([which("dnf5", "dnf", "yum") or "dnf", "-q", "repoquery", pkg], 60).strip())
        if n in ("zypper", "transactional"):
            return bool(re.search(r"^Name\s*:", out(["zypper", "-n", "-q", "info", pkg], 60), re.M))
        if n == "pacman":
            return bool(out(["pacman", "-Si", pkg]))
        if n == "apk":
            return bool(out(["apk", "search", "-qe", pkg], 30).strip())
        if n == "xbps":
            return bool(out(["xbps-query", "-R", pkg], 40))
        if n == "eopkg":
            return bool(out(["eopkg", "info", pkg], 20))
        if n == "emerge":
            return bool(out(["emerge", "-pq", "--nodeps", pkg], 60))
        return False

    def installed(self, pkg):
        q = {"apt": ["dpkg-query", "-W", "-f=${Status}", pkg], "pacman": ["pacman", "-Q", pkg], "apk": ["apk", "info", "-e", pkg],
             "xbps": ["xbps-query", pkg], "eopkg": ["eopkg", "info", "-i", pkg]}.get(self.name, ["rpm", "-q", pkg])
        r = out(q)
        return " ok installed" in r if self.name == "apt" else bool(r.strip())   # «hold ok installed»: it is there, and somebody asked not to update it

    def search(self, q, limit=30):
        """[(package, summary)] of the native repositories."""
        q = re.sub(r"[^A-Za-z0-9._+-]", " ", q).strip().split()
        if not q or len(q[0]) < 2 or q[0].startswith("-"):
            return []
        n, w, rows = self.name, q[0], []
        if n == "apt":
            rows = [x.partition(" - ")[::2] for x in out(["apt-cache", "search", "--names-only", *map(re.escape, q)]).splitlines()]
        elif n in ("dnf", "yum", "rpm-ostree"):
            rows = [x.partition("\t")[::2] for x in out([which("dnf5", "dnf", "yum") or "dnf", "-q", "repoquery", "--latest-limit=1", "--qf",
                                                         "%{name}\t%{summary}\n", f"*{w}*"], 60).splitlines()]
        elif n in ("zypper", "transactional"):
            rows = [(p[1].strip(), p[2].strip()) for p in (x.split("|") for x in out(["zypper", "-n", "-q", "search", "-t", "package", w], 60).splitlines())
                    if len(p) >= 4 and p[1].strip() not in ("Name", "")]
        elif n == "pacman":
            t = out(["pacman", "-Ss", w]).splitlines()
            rows = [(a.split()[0].split("/")[-1], b.strip()) for a, b in zip(t[::2], t[1::2]) if "/" in a]
        elif n == "apk":
            rows = [(re.sub(r"-\d[^-]*-r\d+$", "", a), b) for a, _, b in (x.partition(" - ") for x in out(["apk", "search", "-v", w], 30).splitlines())]
        elif n == "xbps":
            rows = [(re.sub(r"-[^-]*_\d+$", "", p[1]), p[2]) for p in (x.split(None, 2) for x in out(["xbps-query", "-Rs", w], 40).splitlines()) if len(p) > 2]
        elif n == "eopkg":
            rows = [x.partition(" - ")[::2] for x in out(["eopkg", "search", w], 20).splitlines()]
        noise = re.compile(r"(-dbg|-dev|-devel|-doc|-docs|-help(-[a-z]{2}(-[a-z]{2,4})?)?|-debuginfo|-debugsource|-dbgsym|-lang|-locale.*|-l10n.*|-i18n|-headers|-common|-data)$")
        seen, good = set(), []
        for p, s in rows:
            p = p.strip()
            if p and p not in seen and VALID.match(p) and not noise.search(p) and w.lower() in p.lower():
                seen.add(p)
                good.append((p, s.strip()))
        good.sort(key=lambda r: (r[0].lower() != "-".join(q).lower(), not r[0].lower().startswith(w.lower()), len(r[0])))
        return good[:limit]

    def owner(self, path):
        n = self.name
        if n == "apt":
            r = out(["dpkg", "-S", path]) or out(["dpkg", "-S", re.sub(r"^/usr(?=/(bin|sbin|lib))", "", path)])
            return r.partition(": ")[0].split(",")[0].split(":")[0].strip() or None
        if n == "pacman":
            return out(["pacman", "-Qqo", path]).strip() or None
        if n == "apk":
            m = re.search(r"owned by (\S+)-\d[^-]*-r\d+", out(["apk", "info", "--who-owns", path]))
            return m[1] if m else None
        if n == "xbps":
            m = re.match(r"(.+)-[^-]*_\d+:", out(["xbps-query", "-o", path]))
            return m[1] if m else None
        if n in ("dnf", "yum", "zypper", "rpm-ostree", "transactional"):
            r = out(["rpm", "-qf", "--qf", "%{NAME}\n", path]).strip().splitlines()
            return r[0] if r else None
        return None

    def version(self, pkg):
        q = {"apt": ["dpkg-query", "-W", "-f=${Version}\n", pkg], "pacman": ["pacman", "-Q", pkg], "apk": ["apk", "list", "-I", pkg],
             "xbps": ["xbps-query", "-p", "pkgver", pkg]}.get(self.name, ["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}\n", pkg])   # one line each: the same package may be there in 64 and in 32 bits
        r = out(q).strip()
        if not r:
            return ""
        if self.name == "pacman":
            return r.split()[-1]
        if self.name == "apk":   # bash-5.2.37-r0 x86_64 {bash} … → 5.2.37-r0
            return r.split()[0][len(pkg) + 1:] if r.startswith(pkg + "-") else r.split()[0]
        if self.name == "xbps":   # bash-5.2.37_1 → 5.2.37_1
            return r.split()[0].rpartition("-")[2]
        return r.split()[0]

    def newer(self):
        """{package: its new version}, or None when it cannot be known: no answer is not «everything is up to date»."""
        n = self.name
        if n == "apt":
            mine = {out(["dpkg", "--print-architecture"]).strip(), "all"}   # the 32-bit twin of a library is another package: libx:i386
            r = out(["apt", "list", "--upgradable"], 20, fail=None)
            rows = [x.split() for x in (r or "").splitlines() if "[upgradable" in x]
            return None if r is None else {p[0].split("/")[0] + ("" if p[2] in mine else ":" + p[2]): p[1] for p in rows if len(p) > 3}
        if n in ("dnf", "yum"):
            r = out([self.t["bin"], "-q", "check-update"], 90, fail=None, ok=(0, 100))   # 100: there are updates
            rows = [x.split() for x in re.split(r"(?mi)^obsoleting packages", r or "")[0].splitlines()]   # after that come the ones that leave
            return None if r is None else {p[0].rsplit(".", 1)[0]: p[1] for p in rows if len(p) == 3 and "." in p[0]}
        if n == "zypper":
            r = out(["zypper", "-n", "-q", "list-updates"], 60, fail=None, ok=(0, 106))   # 106: some repository was skipped
            return None if r is None else {p[2].strip(): p[4].strip() for p in (x.split("|") for x in r.splitlines()) if len(p) > 4 and p[0].strip() == "v"}
        if n == "pacman":
            r = out(["checkupdates"], 60, fail=None, ok=(0, 2)) if which("checkupdates") else out(["pacman", "-Qu"], fail=None, ok=(0, 1))   # 2 and 1: none
            return None if r is None else {p[0]: p[3] if len(p) > 3 else "" for p in map(str.split, r.splitlines()) if p}
        if n == "apk":
            r = out(["apk", "version", "-l", "<"], 20, fail=None)
            rows = [x.partition("<") for x in (r or "").splitlines()]
            return None if r is None else {re.sub(r"-\d[^-]*-r\d+$", "", a.split()[0]): b.strip() for a, lt, b in rows if lt and a.strip()}
        if n == "xbps":
            r = out(["xbps-install", "-Mun"], 40, fail=None)
            return None if r is None else {re.sub(r"-[^-]*_\d+$", "", p[0]): p[0].rpartition("-")[2] for p in map(str.split, r.splitlines()) if p}
        return None

    def updates(self):
        """The packages with a new version, or None when it cannot be known."""
        new = self.newer()
        return None if new is None else list(new)

    def held(self):
        """The packages somebody asked not to update."""
        return set(out(["apt-mark", "showhold"]).split()) if self.name == "apt" else set()

    def only(self, pkgs):
        """The order that updates just these packages, or None where a part cannot be updated without the rest (Arch, image-based systems)."""
        for p in pkgs:
            if not VALID.match(p):
                raise OmninstallError(f"Nombre de paquete no válido: {p}", f"Invalid package name: {p}")
        argv = {"apt": [*APT, "install", "--only-upgrade", "--no-remove", "-y"], "dnf": ["dnf", "upgrade", "-y"], "yum": ["yum", "update", "-y"],
                "zypper": ["zypper", "-n", "update", "-l"], "apk": ["apk", "upgrade"], "xbps": ["xbps-install", "-uy"]}.get(self.name)
        return [*argv, *pkgs] if argv else None

    # --- actions (as steps)
    def install(self, pkgs, title=None):
        pkgs = [p for p in pkgs if p]
        for p in pkgs:
            if not VALID.match(p):
                raise OmninstallError(f"Nombre de paquete no válido: {p}", f"Invalid package name: {p}")
        title = title or T(f"Instalar {', '.join(pkgs)}", f"Install {', '.join(pkgs)}")
        if self.name == "nix":
            return Step(title, ["nix", "--extra-experimental-features", "nix-command flakes", "profile", "install", *[f"nixpkgs#{p}" for p in pkgs]])
        if not self.t:
            raise OmninstallError("Omninstall no conoce el gestor de paquetes de este sistema.", "Omninstall does not know this system's package manager.")
        cmds, shown = [[*self.t["install"], *pkgs]], None
        if self.name == "apt" and not os.path.exists("/var/cache/apt/pkgcache.bin") or self.name in ("apk", "eopkg"):
            cmds, shown = [lenient(self.t["refresh"]), *cmds], [self.t["refresh"], *cmds]
        if self.name == "pacman" and not any(f.endswith(".db") for f in (os.listdir("/var/lib/pacman/sync") if os.path.isdir("/var/lib/pacman/sync") else [])):
            cmds = [["pacman", "-Syu", "--needed", "--noconfirm", *pkgs]]
        return Step(title, root=cmds, shown=shown, ok=self.ok)

    def install_file(self, path, digest=None):
        t = T("Instalar el paquete con el gestor del sistema", "Install the package with the system manager")
        if "file" not in self.t:
            raise OmninstallError("El gestor de paquetes de este sistema no instala paquetes sueltos: usa otra vía.",
                             "This system's package manager does not install loose packages: use another route.")
        first = [self.t["refresh"]] if self.name == "apt" and not os.path.exists("/var/cache/apt/pkgcache.bin") else []
        return Step(t, root=[*map(lenient, first), checked(self.t["file"], [(path, digest)])], shown=[*first, [*self.t["file"], os.path.abspath(path)]], ok=self.ok)

    def remove(self, pkg):
        if not VALID.match(pkg):
            raise OmninstallError("Nombre de paquete no válido.", "Invalid package name.")
        t = T(f"Desinstalar {pkg}", f"Uninstall {pkg}")
        if self.name == "nix":
            return Step(t, ["nix", "--extra-experimental-features", "nix-command flakes", "profile", "remove", pkg])
        if not self.t:
            raise OmninstallError("Omninstall no conoce el gestor de paquetes de este sistema.", "Omninstall does not know this system's package manager.")
        return Step(t, root=[[*self.t["remove"], pkg]], ok=self.ok)


# --------------------------------------------------------------------------- facts about this PC
def codename():
    """The name the repositories know this version by: Mint's and LMDE's own names («wilma», «faye») are in none."""
    r = os_release()
    return r.get("UBUNTU_CODENAME") or r.get("DEBIAN_CODENAME") or r.get("VERSION_CODENAME") or ""


def release_name():
    r = os_release()
    return r.get("PRETTY_NAME") or r.get("NAME") or "Linux"


def is_musl():
    return os.path.exists(f"/lib/ld-musl-{platform.machine()}.so.1")


def ram_gb(what="MemTotal"):
    """Memory of this PC, or what is free of it now (MemAvailable)."""
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            return round(int(re.search(what + r":\s+(\d+)", f.read())[1]) / 1048576, 1)
    except (OSError, TypeError):
        return 0


def cpu_has(flag):
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as f:
            return re.search(rf"^(flags|Features)\s*:.*\b{flag}\b", f.read(), re.M) is not None
    except OSError:
        return False


VULKAN = """
import ctypes as c, json
class Info(c.Structure):
    _fields_ = [("type", c.c_uint32), ("next", c.c_void_p), ("flags", c.c_uint32), ("app", c.c_void_p), ("n", c.c_uint32), ("layers", c.c_void_p), ("m", c.c_uint32), ("exts", c.c_void_p)]
vk, inst, n, res = c.CDLL("libvulkan.so.1"), c.c_void_p(), c.c_uint32(), []
if vk.vkCreateInstance(c.byref(Info(type=1)), None, c.byref(inst)) == 0:
    vk.vkEnumeratePhysicalDevices(inst, c.byref(n), None)
    cards = (c.c_void_p * n.value)()
    vk.vkEnumeratePhysicalDevices(inst, c.byref(n), cards)
    for card in map(c.c_void_p, cards):
        p = (c.c_uint32 * 1024)()
        vk.vkGetPhysicalDeviceProperties(card, p)
        vk.vkEnumerateDeviceExtensionProperties(card, None, c.byref(n), None)
        exts = (c.c_char * 260 * n.value)()   # a name of 256 and its version
        vk.vkEnumerateDeviceExtensionProperties(card, None, c.byref(n), exts)
        res.append({"kind": p[4], "name": bytes(p)[20:276].split(b"\\0")[0].decode("utf-8", "replace"), "vulkan": [p[0] >> 22 & 127, p[0] >> 12 & 1023], "has": [bytes(e)[:256].split(b"\\0")[0].decode() for e in exts]})
print(json.dumps(res))
"""
_card = {}


def graphics():
    """The graphics card a game will use, with its Vulkan: {name, vulkan: (1, 3), has: {extensions}}, or None. In another process: a bad driver takes it down."""
    if not _card:
        try:
            res = json.loads(subprocess.run([sys.executable, "-I", "-c", VULKAN], capture_output=True, text=True, timeout=20, check=False).stdout)
        except (OSError, subprocess.SubprocessError, ValueError):
            return None
        real = [x for x in res if x["kind"] != 4]   # 4: a processor pretending to be a graphics card
        if real:   # the one on its own (2) before the one inside the processor, as DXVK does
            x = max(real, key=lambda x: (x["kind"] == 2, x["vulkan"]))
            _card.update(name=human_name(x["name"]), vulkan=tuple(x["vulkan"]), has=set(x["has"]))
    return _card or None


def human_name(text):
    """«Intel(R) HD Graphics 4000 (IVB GT2)» -> «Intel HD Graphics 4000»."""
    return re.sub(r"\s*\([^)]*\)", "", text).strip() or text


def kvm():
    return os.access("/dev/kvm", os.R_OK | os.W_OK)


def session():
    return "wayland" if os.environ.get("WAYLAND_DISPLAY") else "x11" if os.environ.get("DISPLAY") else "none"


def free_gb(path=HOME):
    while not os.path.exists(path):
        path = os.path.dirname(path)
    return shutil.disk_usage(path).free / 1e9


_pm = None


def pm():
    global _pm
    if _pm is None:
        _pm = PM.detect()
    return _pm


def immutable():
    return pm().name in ("rpm-ostree", "transactional", "nix") or "steamos" in os_release().get("ID", "")


def dep(*names):
    """The first of these package names that exists in this distro (names change between distros)."""
    for n in names:
        if pm().has(n):
            return n
    return names[0]


def need(program, *packages):
    """Steps to have a program: none if it is already here."""
    if which(program):
        return []
    return [pm().install([dep(*(packages or (program,)))], T(f"Preparar el sistema: {program}", f"Prepare the system: {program}"))]


BWRAP, BOX_PROFILE = "/usr/bin/bwrap", "/etc/apparmor.d/omninstall-bwrap"
# Ubuntu's own profile for bubblewrap (bwrap-userns-restrict, in apparmor-profiles), for a copy of it that only Omninstall uses:
# bubblewrap may make a box; what runs inside gets no capability, so it cannot use the box to attack the kernel. Flatpak's stays as it is.
BOX_RULES = """# omninstall: lets its own copy of bubblewrap make boxes. «omninstall setup --remove» deletes it.
abi <abi/4.0>,
include <tunables/global>
profile omninstall_bwrap %s flags=(attach_disconnected) {
%%s  allow capability,
  allow px /** -> omninstall_bwrap//&omninstall_boxed,
}
profile omninstall_boxed flags=(attach_disconnected) {
%%s  allow pix /** -> &omninstall_boxed,
  audit deny capability,
}
""" % jail.OWN
BOX_RULES %= ("".join(f"  allow {x},\n" for x in ("file rwlkm /{**,}", "network", "unix", "ptrace", "signal", "mqueue", "io_uring", "userns", "mount", "umount", "pivot_root", "dbus")),) * 2


def box_ok():
    """Does the box (jail.py) work, with an up to date bubblewrap?"""
    b = jail.bwrap()
    try:
        return bool(b) and (b != jail.OWN or filecmp.cmp(b, BWRAP, shallow=False))   # bubblewrap was updated: so must be its copy
    except OSError:
        return True   # bubblewrap itself was uninstalled: the copy is all there is


def box_on(ctx):
    """Called before anything that goes in the box: without it, it does not run. Ubuntu 24.04 (and some Mint 22) forbids bubblewrap
    to what you open from the menu (AppArmor); with your password, once, root leaves a copy of it that is allowed."""
    if box_ok():
        return
    cmds = []
    if not which("bwrap"):
        cmds += pm().install(["bubblewrap"], T("", "")).root or []
    try:
        with open("/proc/sys/kernel/apparmor_restrict_unprivileged_userns", encoding="ascii") as f:
            forbidden = f.read().strip() == "1"
    except OSError:
        forbidden = False
    if forbidden:
        cmds += [["install", "-D", "-m", "755", BWRAP, jail.OWN], ["sh", "-c", 'printf %s "$1" > "$2" && chmod 644 "$2"', "sh", BOX_RULES, BOX_PROFILE], ["apparmor_parser", "-r", BOX_PROFILE]]
    if cmds:
        text = T("🔒 Activando el aislamiento: este Linux pide tu contraseña, solo esta vez.", "🔒 Turning isolation on: this Linux asks for your password, only this time.")
        ctx.log(text)
        ctx.progress(None, text)
        ctx.run(as_root(cmds, getattr(ctx, "terminal", False)))
    if not jail.bwrap():
        raise OmninstallError("Este Linux no deja aislar programas (bubblewrap), y Omninstall no los ejecuta sin aislar. Usa otra de las formas de instalarlo.",
                              "This Linux does not let programs be isolated (bubblewrap), and Omninstall does not run them without isolation. Use another way to install it.")
    ctx.log(T("✓ Aislamiento activado", "✓ Isolation is on"))


def box_job(**k):
    title = T("Activar el aislamiento", "Turn isolation on")
    return Job(title, [Step(title, fn=box_on)], **k)


def box_off(terminal=False):
    """What box_on() left, when Omninstall goes. Returns the command, or None."""
    there = [p for p in (BOX_PROFILE, os.path.dirname(jail.OWN)) if os.path.lexists(p)]
    return as_root([["sh", "-c", 'apparmor_parser -R "$1" 2>/dev/null; rm -rf -- "$@"', "sh", *there]], terminal) if there else None


def info():
    return {"distro": release_name(), "arch": ARCH, "manager": pm().name, "kernel": platform.release(), "session": session(), "ram": ram_gb(),
            "box": box_ok(), "free": human(shutil.disk_usage(str(HOME)).free), "kvm": kvm(), "flatpak": bool(which("flatpak")), "immutable": immutable(),
            "home": str(HOME), "cache": str(CACHE)}
