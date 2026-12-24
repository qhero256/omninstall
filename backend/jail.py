#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""The box (bubblewrap) for what Omninstall does not trust: Windows programs, the build scripts of a project and 7-Zip.
Inside, the system is read-only and your folder, other disks, the system's services and your other programs do not exist.

    jail.py run  WINDOWS [FILE | rw:FOLDER]… -- WINE ARGUMENTS…      a step of an install
    jail.py open WINDOWS WINE ARGUMENTS… -- [DOCUMENT]…              an entry of the menu

It needs nothing else from Omninstall on purpose: the menu uses a copy in the data folder, so the apps you keep still open
without Omninstall. The box is made each time it opens, never frozen: sockets, graphics cards and folders change."""
import fcntl
import gettext
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
OWN = "/usr/local/lib/omninstall/bwrap"   # root's copy, the only program its AppArmor profile lets make boxes (system.box_on)
SYSTEM = ("/usr", "/etc", "/var", "/opt", "/nix", "/gnu", "/snap", "/boot", "/proc", "/sys", "/dev", "/bin", "/sbin", "/lib", "/lib64")
SERVICES = ("/var/lib/lxd", "/var/snap/lxd/common/lxd", "/var/lib/incus")   # sockets outside /run that are as good as root
# The only variables that go in: a terminal may carry passwords and keys in the others
ENV = re.compile(r"(?i)(?!.*(token|secret|passw|_key|_auth|credential))"
                 r"(path|home|user|logname|shell|term|tz|lang|language|display|wayland_display|xauthority|java_home|cc|cxx|[ac]\w*flags|ld\w*flags|make\w*|"
                 r"(lc|xdg|wine\w*|w|dxvk|vkd3d|proton|mesa|libgl|libva|vdpau|dri|radv|amd|intel|gallium|vk|sdl|pulse|alsa|mangohud|gtk|qt|gdk|pkg_config|cargo|rust|go|npm)_\w*|"
                 r"wine\w*|mangohud|__(gl|glx|nv|egl|vk)\w*|\w+_proxy)")
_BWRAP = []


class Closed(RuntimeError):
    """The box cannot open: why, in Spanish and in English."""

    def __str__(self):
        lang = re.match("[a-z]*", (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").lower())[0]
        here = os.path.dirname(os.path.realpath(__file__))
        for f, key in (here + "/jail.json", lang), (f"{here}/../ui/lang/{lang}.json", "msg"):   # the copy that opens the menu has its own (windows.opener)
            try:
                with open(f, encoding="utf-8") as h:
                    return json.load(h)[key][self.args[1]]
            except (OSError, ValueError, LookupError):
                pass
        return self.args[0 if lang == "es" else 1]


def bwrap():
    """The bubblewrap that works here, or None. Ubuntu 24.04 and Mint 22 have it but forbid it (AppArmor)."""
    if not _BWRAP or not _BWRAP[0]:
        test = ["--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--unshare-pid", "--unshare-net", "true"]
        _BWRAP[:] = [next((b for b in (shutil.which("bwrap"), OWN) if b and os.path.exists(b) and
                           subprocess.run([b, *test], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0), None)]
    return _BWRAP[0]


def at(path):
    """The same path with your real folder: some systems have /home, or your folder, behind a link."""
    path = os.path.abspath(str(path))
    return os.path.realpath(HOME) + path[len(HOME):] if path == HOME or path.startswith(HOME + "/") else path


def under(path, folders):
    return any(path == d or path.startswith(d + "/") for d in folders)


def hidden():
    """What a box never sees: your folder, temporary files, other disks wherever they are mounted, and the sockets of /run
    (session and system bus, Docker, libvirt, printers…)."""
    mounts = []
    try:
        with open("/proc/self/mountinfo", encoding="utf-8", errors="surrogateescape") as f:
            mounts = [re.sub(r"\\(\d{3})", lambda m: chr(int(m[1], 8)), line.split()[4]) for line in f]
    except OSError:
        pass
    found = []
    for d in sorted({"/tmp", "/var/tmp", "/run", "/media", "/mnt", os.path.realpath(HOME), *SERVICES, *(m for m in mounts if m != "/" and not under(m, SYSTEM))}):
        if os.path.isdir(d) and not os.path.islink(d) and not under(d, found):
            found.append(d)
    return found


def base(net=True):
    bw = bwrap()
    if not bw:
        raise Closed("Este Linux no deja aislar programas (bubblewrap). Abre Omninstall y activa el aislamiento.",
                     "This Linux does not let programs be isolated (bubblewrap). Open Omninstall and turn isolation on.")
    # The variables go before bubblewrap starts, not with its --unsetenv: it is the first process of the box, and inside
    # anybody can read what it started with (/proc/1/environ)
    # No session bus: told so, or a program starts one of its own (dbus-launch), which never ends and keeps the box open
    a = ["env", *(x for k in sorted(os.environ) if not ENV.fullmatch(k) for x in ("-u", k)), "DBUS_SESSION_BUS_ADDRESS=disabled:", bw]
    a += ["--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc"]
    a += [x for d in hidden() for x in ("--tmpfs", d)]
    # /run is empty, but these systems keep there the way to the internet and (NixOS) to their programs
    a += [x for f in ("/run/current-system", "/run/opengl-driver", "/run/opengl-driver-32", os.path.realpath("/etc/resolv.conf")) if f.startswith("/run/")
          for x in ("--ro-bind-try", f, f)]
    return a + ["--new-session", *([] if net else ["--unshare-net"])]


def box(cmd, read=(), write=(), net=True, chdir=None):
    """cmd in a box of its own: it sees only the paths of `read`, changes only those of `write`, and ends with whoever runs it."""
    a = base(net) + ["--unshare-pid", "--unshare-ipc", "--die-with-parent"]
    a += [x for p in read for x in ("--ro-bind-try", at(p), at(p))] + [x for p in write for x in ("--bind", at(p), at(p))]
    return [*a, *(["--chdir", at(chdir)] if chdir else []), "--", *map(str, cmd)]


# --------------------------------------------------------------------------- the box of a Windows
USER_DIRS = {"DESKTOP": "Desktop", "DOWNLOAD": "Downloads", "DOCUMENTS": "Documents", "MUSIC": "Music", "PICTURES": "Pictures", "VIDEOS": "Videos"}


def user_dirs():
    """Desktop, Downloads, Documents, Music, Pictures and Videos in the user's language (~/.config/user-dirs.dirs). Without that
    file, those there are with the name the system gave them: if not, «Descargas» would be any folder, and not a private one."""
    found, names = {}, lambda v: [v]
    try:
        with open(HOME + "/.config/user-dirs.dirs", encoding="utf-8") as f:
            for m in re.finditer(r'(?m)^XDG_([A-Z]+)_DIR="([^"]+)"', f.read()):
                found[m[1]] = m[2].replace("$HOME", HOME)
    except (OSError, ValueError):
        try:
            with open(HOME + "/.config/user-dirs.locale", encoding="utf-8") as f:
                lang = re.match(r"[\w@.-]*", f.read())[0]
        except (OSError, ValueError):
            lang = os.environ.get("LANG", "")
        said = [gettext.translation("xdg-user-dirs", d, [lang], fallback=True) for d in ("/usr/share/locale", "/usr/share/locale-langpack")]
        names = lambda v: [x for x in dict.fromkeys(t.gettext(v) for t in said) if x != v and os.path.isdir(os.path.join(HOME, x))] + [v]
    home = os.path.realpath(HOME)   # «XDG_DOWNLOAD_DIR="$HOME/"» means «I have none»: a box must never get the whole home
    dirs = [os.path.normpath(os.path.join(HOME, d)) for k, v in USER_DIRS.items() for d in ([found[k]] if found.get(k) else names(v))]
    return [d for d in dirs if not under(home, [os.path.realpath(d).rstrip("/")])]


def room(prefix):
    """This Windows' folder for its server's socket and for who opened the box. Private, outside the box, gone on restart."""
    uid, st = os.getuid(), os.stat(prefix)
    run = f"/run/user/{uid}"
    root = run + "/omninstall-wine" if os.path.isdir(run) and os.access(run, os.W_OK) else f"/tmp/.omninstall-wine-{uid}"
    d = f"{root}/{st.st_dev:x}-{st.st_ino:x}"
    for x in (root, d, d + "/wine"):
        try:
            os.mkdir(x, 0o700)
        except FileExistsError:
            pass
        s = os.lstat(x)
        if s.st_uid != uid or s.st_mode & 0o170077 != 0o040000:   # /tmp is everybody's: only a real folder, ours and closed
            raise Closed(f"{x} no es tuya.", f"{x} is not yours.")
    return d


def alive(prefix):
    """The first process of the box open for this Windows (when it ends, all in the box end), or 0."""
    try:
        with open(room(prefix) + "/first") as f:
            pid, start = f.read().split()
        with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as f:
            stat = f.read().rsplit(")", 1)[1].split()
        return int(pid) if stat[19] == start and stat[0] not in "ZX" else 0
    except (OSError, ValueError, IndexError):
        return 0


def written(prefix):
    """{process: bytes it wrote to disk} of what is open in this Windows. An installer that keeps writing has not finished."""
    try:
        box = os.stat(f"/proc/{alive(prefix)}/ns/pid").st_ino
    except OSError:
        return {}
    done = {}
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{p}/ns/pid").st_ino == box:
                with open(f"/proc/{p}/io", encoding="ascii") as f:
                    done[p] = int(re.search(r"(?m)^write_bytes: (\d+)", f.read())[1])
        except (OSError, TypeError):   # it ended, or it is not ours
            pass
    return done


def wait(prefix, seconds=float("inf")):
    end = time.time() + seconds
    while alive(prefix) and time.time() < end:
        time.sleep(0.1)
    return not alive(prefix)


def stop(prefix, wine):
    """Close everything open in this Windows. Its server goes first: it is the one who saves the registry."""
    if not alive(prefix):
        return
    server = os.path.join(os.path.dirname(wine), "wineserver")
    try:
        subprocess.run([sys.executable, "-I", "-B", os.path.abspath(__file__), "run", str(prefix), "--", server if os.path.exists(server) else "wineserver", "-k"],
                       env={**os.environ, "WINEPREFIX": str(prefix)}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20, check=False)
    except subprocess.TimeoutExpired:
        pass
    if not wait(prefix, 5):
        try:
            os.kill(alive(prefix) or 0x7FFFFFFF, signal.SIGKILL)
        except OSError:
            pass
        wait(prefix, 5)


def in_use(prefix):
    """Is this Windows open outside a box (another Wine manager)? Two servers at once would break its registry."""
    try:
        st = os.stat(prefix)   # no such Windows yet: nobody has it open
        with open(f"/tmp/.wine-{os.getuid()}/server-{st.st_dev:x}-{st.st_ino:x}/lock", "r+") as f:
            fcntl.lockf(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    except OSError:
        pass
    return False


def check(prefix, files=()):
    """Can a program be opened in this Windows, seeing these files? It is Wine's server who opens them, and it only sees what
    there was when the box was made: with something new to see, the open one has to end first (it takes 4 seconds)."""
    if alive(prefix):
        seen = [at(d) for d in (*user_dirs(), prefix)]
        if any(not under(at(f), seen) for f in files) and not wait(prefix, 10):
            raise Closed("Cierra antes ese programa de Windows, que está abierto. Los archivos de Escritorio, Documentos o Descargas sí se abren sin cerrarlo.",
                         "Close that Windows program first: it is open. Files in Desktop, Documents or Downloads do open without closing it.")
    elif in_use(prefix):
        raise Closed("Cierra antes los programas de Windows que tienes abiertos.", "Close the Windows programs you have open first.")


def windows(prefix, cmd, read=(), write=()):
    """bubblewrap for a Windows program: of your folder, its Windows and Desktop, Downloads, Documents, Music, Pictures and Videos."""
    run = f"/run/user/{os.getuid()}"
    a = base()
    for d in ("/dev/dri", "/dev/kfd", "/dev/snd", "/dev/input", *sorted(glob.glob("/dev/nvidia*"))):   # graphics (NVIDIA's driver has its own), sound, game pads
        a += ["--dev-bind-try", d, d]
    a += ["--tmpfs", run, "--ro-bind-try", "/tmp/.X11-unix", "/tmp/.X11-unix"]
    for s in ("pulse", os.environ.get("WAYLAND_DISPLAY") or "wayland-0"):
        s = os.path.join(run, s)
        a += ["--bind-try", s, s]
    x = os.environ.get("XAUTHORITY") or HOME + "/.Xauthority"
    a += ["--ro-bind-try", at(x), at(x)]
    a += [y for d in user_dirs() if os.path.isdir(d) for y in ("--bind", at(d), at(d))]
    for w in dict.fromkeys(os.path.realpath(shutil.which(w) or w) for w in (cmd[0], os.environ.get("WINE") or cmd[0])):
        if under(w, [*hidden(), "/dev"]):   # the engine Omninstall downloaded: bin/wine and what is next to it
            d = os.path.dirname(os.path.dirname(w)) if os.path.basename(os.path.dirname(w)) == "bin" else w
            a += ["--ro-bind", d, d]
    a += [y for p in read for y in ("--ro-bind", at(p), at(p))] + [y for p in write for y in ("--bind", at(p), at(p))]
    return [*a, "--bind", room(prefix) + "/wine", f"/tmp/.wine-{os.getuid()}", "--bind", at(prefix), at(prefix)]   # its Windows last: nothing may cover it


def enter(prefix, cmd, read=(), write=()):
    """Start cmd in the box of this Windows: a new one, or the one already open (two programs of one Windows must see each other)."""
    d = room(prefix)
    with open(d + "/lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        check(prefix, [*read, *write])
        for _ in range(3):
            first, fds = alive(prefix), []
            if first:
                try:
                    pids = os.open(f"/proc/{first}/ns/pid", os.O_RDONLY)
                    fds = [fcntl.ioctl(pids, 0xB701), os.open(f"/proc/{first}/ns/user", os.O_RDONLY), pids]   # NS_GET_USERNS: the one that made the box
                except OSError:   # it has just ended
                    first = 0
            r, w = os.pipe()
            opts = [x for name, fd in zip(("--userns", "--userns2", "--pidns"), fds) for x in (name, str(fd))] if fds else ["--unshare-pid"]
            p = subprocess.Popen([*windows(prefix, cmd, read, write), *opts, "--info-fd", str(w), "--", *cmd], pass_fds=[w, *fds])
            for fd in (w, *fds):
                os.close(fd)
            with open(r, encoding="utf-8") as f:
                info = f.read()
            pid = int((re.search(r'"child-pid"\s*:\s*(\d+)', info) or [0, 0])[1])
            if pid or not first:
                break
            p.wait()   # the open box ended just now, while we were going in: a new one
            wait(prefix, 5)
        if pid and not first:
            try:
                with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as f:
                    start = f.read().rsplit(")", 1)[1].split()[19]
                with open(d + "/first", "w") as f:
                    f.write(f"{pid} {start}")
            except (OSError, IndexError):   # it ended already
                pass
    return p, pid


def as_windows(prefix, path):
    """/home/me/a.psd -> Z:\\home\\me\\a.psd: to a Windows program, what starts with «/» is an option, not a file."""
    try:
        there = os.path.realpath(prefix + "/dosdevices/z:") == "/" and not set(path) & set('\\:*?"<>|')
    except OSError:
        there = False
    return "Z:" + path.replace("/", "\\") if there else path


def main(argv):
    mode, prefix, rest = argv[0], argv[1], argv[2:]
    if mode == "open":
        cut = len(rest) - 1 - rest[::-1].index("--")
        docs = [os.path.realpath(a) if os.path.exists(a) else a for a in rest[cut + 1:]]
        names = [as_windows(prefix, a) if os.path.exists(a) else a for a in docs]
        for a in rest[1:cut]:   # as Windows does: a program starts in its own folder, and many look for their files from there
            if a.startswith("/") and os.path.isfile(a):
                os.chdir(os.path.dirname(a))
                break
        p, _ = enter(prefix, rest[:cut] + names, write=[a for a in docs if os.path.exists(a)])   # only the file you open, nothing next to it
        return p.wait()
    cut = rest.index("--")
    p, pid = enter(prefix, rest[cut + 1:], [x for x in rest[:cut] if not x.startswith("rw:")], [x[3:] for x in rest[:cut] if x.startswith("rw:")])

    def cancel(*_):   # the job was cancelled: what it started ends with it
        try:
            os.kill(pid or p.pid, signal.SIGKILL)
        except OSError:
            pass
    signal.signal(signal.SIGTERM, cancel)
    return p.wait()


def show(text):
    """From the menu there is no terminal to read: a window says why it did not open."""
    for argv in (["zenity", "--error", "--no-markup", "--text", text], ["kdialog", "--error", text], ["notify-send", "Omninstall", text], ["xmessage", text]):
        if shutil.which(argv[0]):
            return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
    except (RuntimeError, OSError) as e:
        print(e, file=sys.stderr)
        if sys.argv[1] == "open" and not sys.stderr.isatty() and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            show(str(e))
        code = 75
    sys.exit(code if code >= 0 else 128 - code)
