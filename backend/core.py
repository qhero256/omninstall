# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Omninstall core: paths, bilingual texts, downloads, jobs, launchers and the registry of installed apps.

Only the Python standard library. The UI never sends commands: it picks a route by id and the steps live here.
"""
import fcntl
import contextlib
import hashlib
import http.client
import json
import os
import re
import secrets
import select
import shlex
import shutil
import signal
import subprocess
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from pathlib import Path
from xml.sax.saxutils import escape

import i18n

VERSION = "2.0.0"
UA = {"User-Agent": "Omninstall/" + VERSION}
HOME = Path(os.path.expanduser("~"))
SHARE = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
CACHES = Path(os.environ.get("XDG_CACHE_HOME") or HOME / ".cache")
# Until 2026-12-22 the app was called Omnis. Apps installed then (their launchers hold absolute paths) stay where they are:
# that folder is used while it has any, and what carries the old name is still ours.
OLD, PREFIXES = "omnis", ("omninstall-", "omnis-")


def has_apps(folder):
    """Does this data folder have installed apps? A list that cannot be read counts as yes: nothing is lost by a doubt."""
    f = folder / "installed.json"
    try:
        return json.loads(f.read_text("utf-8")) != {}
    except FileNotFoundError:
        return f.with_suffix(".bak").exists()
    except (OSError, ValueError):
        return True


DATA = Path(os.environ.get("OMNINSTALL_HOME") or SHARE / (OLD if has_apps(SHARE / OLD) and not has_apps(SHARE / "omninstall") else "omninstall"))
CACHE = Path(os.environ.get("OMNINSTALL_CACHE") or CACHES / "omninstall")
MENU = Path(os.environ.get("OMNINSTALL_MENU") or SHARE / "applications")
BIN = Path(os.environ.get("OMNINSTALL_BIN") or HOME / ".local/bin")
APPS, ENGINES, WINDOWS, ICONS = DATA / "apps", DATA / "engines", DATA / "windows", DATA / "icons"
DOWNLOADS, WORK = CACHE / "downloads", CACHE / "work"   # temporary: emptied after every job
# The donations page (https only), shown by the ❤️ button and by the window that greets the user until they tick
# «Do not show again». It is the author's support page, shared with his other projects. Empty: «coming soon».
DONATE_URL = "https://www.paypal.com/donate/?hosted_button_id=JKCLBWLEKAQ88"


class OmninstallError(Exception):
    """An error with a message for people, in Spanish and in English (i18n.py has the rest)."""

    def __init__(self, es, en):
        super().__init__(es)
        self.text = T(es, en)

    @classmethod
    def of(cls, text):
        """The error that says a text already made."""
        e = cls(text["es"], text["en"])
        e.text = text
        return e


def T(es, en):
    return {"es": es, "en": en}


LEGAL = "https://github.com/qhero256/omninstall/blob/main/"
ABOUT = T(f"Software libre, licencia GPL-3.0 o posterior, SIN NINGUNA GARANTÍA. Aviso legal: {LEGAL}LEGAL.es.md",
          f"Free software, GPL-3.0 or later, with ABSOLUTELY NO WARRANTY. Legal notice: {LEGAL}LEGAL.md")


def joined(sep, *texts):
    """Several texts one after the other: each one is translated on its own."""
    return {"es": sep.join(x["es"] for x in texts), "en": sep.join(x["en"] for x in texts), "parts": [sep, *texts]}


def tr(x):
    """A text in the language of who is asking: the window (each request says its own) or the system."""
    return i18n.tr(x, getattr(CURRENT, "lang", None) or LANG)


def in_every(key, text):
    """The lines of a .desktop file that say something in every language."""
    return [f"{key}={text['en']}", *(f"{key}[{x}]={i18n.tr(text, x)}" for x in i18n.NAMES if x != "en")]


def unreg(s):
    """Text of a Wine registry file as it was."""
    return re.sub(r"\\(x[0-9a-fA-F]{1,4}|.)", lambda m: chr(int(m[1][1:], 16)) if m[1][0] == "x" and len(m[1]) > 1 else m[1], s)


def human(size):
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def readable(s):
    """A file name from an old system («a\\udcf1o.deb», the bytes of Latin-1) with its letters: «año.deb». Only to be read: the path stays as it is."""
    return re.sub(r"[\ud800-\udfff]", lambda m: bytes([ord(m[0]) & 0xFF]).decode("cp1252", "replace") if "\udc80" <= m[0] <= "\udcff" else "\ufffd", s)


def slug(name, default="app"):
    """A name safe for folders, files and .desktop entries: never '.', '..', slashes or spaces."""
    s = re.sub(r"[^A-Za-z0-9._+-]+", "-", str(name)).strip("-._")[:60]
    if any(c.isalnum() and ord(c) > 0x24F for c in str(name)):   # 微信, Яндекс…: what is lost told two apps apart
        s = (s[:51] or default) + "-" + hashlib.sha256(str(name).encode("utf-8", "replace")).hexdigest()[:8]
    return s or default


def norm(s):
    """A name to compare: only its letters and digits, whatever the alphabet, without accents nor capitals."""
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFKD", str(s).casefold()))


def file_slug(name, default="file"):
    """A safe file name. A long one keeps its ending: the extension decides how it is opened (….pkg.tar.zst)."""
    s = re.sub(r"[^A-Za-z0-9._+-]+", "-", str(name)).strip("-._")
    return (s[:36] + "-" + s[-23:].lstrip("-._") if len(s) > 60 else s) or default


def which(*names):
    extra = [str(BIN), "/usr/local/bin", "/usr/sbin", "/sbin", "/snap/bin", "/var/lib/flatpak/exports/bin"]
    path = os.pathsep.join([os.environ.get("PATH", "/usr/bin:/bin")] + extra)
    for n in names:
        p = shutil.which(n, path=path)
        if p:
            return p
    return None


def out(argv, timeout=8, fail="", ok=(0,), **kw):
    """Output of a read-only query, or `fail` if the program is missing, fails (any code not in `ok`) or takes too long."""
    try:
        env = dict(os.environ, LC_ALL="C.UTF-8", LANGUAGE="C")
        r = subprocess.run([str(a) for a in argv], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           stdin=subprocess.DEVNULL, timeout=timeout, env=env, **kw)
        return r.stdout.decode("utf-8", "replace") if r.returncode in ok or kw.get("check") is False else fail
    except (OSError, subprocess.SubprocessError):
        return fail


# --------------------------------------------------------------------------- network
class OnlyHttps(urllib.request.HTTPRedirectHandler):
    """A chain https → http → https ends well, but whoever is in the middle chose where: no hop may be unencrypted."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith("https://") and not getattr(req, "checked", False):   # checked: its SHA-256 is known beforehand
            raise OmninstallError("El servidor redirige a una dirección sin cifrar.", "The server redirects to an unencrypted address.")
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new:
            new.checked = getattr(req, "checked", False)
        return new

    def http_error_308(self, req, fp, code, msg, headers):   # Python before 3.11 does not follow it
        return self.http_error_302(req, fp, 307, msg, headers)


urllib.request.install_opener(urllib.request.build_opener(OnlyHttps))


def ascii_url(url):
    """An address with ñ, spaces or a domain in another alphabet, as it travels."""
    try:
        p = urllib.parse.urlsplit(url)
        host = p.netloc.encode("idna").decode()   # also for the others: «a..b.com» is no address
        if url.isascii() and " " not in url:
            return url
        return urllib.parse.urlunsplit((p.scheme, host, *(urllib.parse.quote(x, safe="%/:=&?~+!$,;'@()*[]") for x in (p.path, p.query)), ""))
    except ValueError:
        raise OmninstallError(f"Esa dirección no es válida: {url}", f"That address is not valid: {url}") from None


def _cached(url):
    return CACHE / "http" / hashlib.sha256(url.encode()).hexdigest()[:32]


def fetch(url, data=None, headers=None, timeout=15, max_age=0, limit=60_000_000):
    """GET/POST over https. With max_age (seconds) it reuses a cached copy, also when there is no network."""
    f = _cached(url + (data or b"").decode("utf-8", "replace")) if max_age else None
    with contextlib.suppress(OSError):   # another window may be cleaning them; and a date in the future (the clock was wrong) is not recent
        if f and 0 <= time.time() - f.stat().st_mtime < max_age:
            return f.read_bytes()
    if not url.startswith("https://"):
        raise OmninstallError("Solo se descarga por HTTPS.", "Downloads must use HTTPS.")
    try:
        req = urllib.request.Request(ascii_url(url), data=data, headers={**UA, **(headers or {})})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if not r.geturl().startswith("https://"):
                raise OmninstallError("El servidor redirige a una dirección sin cifrar.", "The server redirects to an unencrypted address.")
            body = r.read(limit + 1)
        if len(body) > limit:
            raise OmninstallError("La respuesta es demasiado grande.", "The response is too large.")
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:   # ValueError: «https://a..b.com», an address that cannot be
        if f and f.exists():
            return f.read_bytes()
        raise OmninstallError(f"No se pudo conectar con {url.split('/')[2]} ({e}).",
                         f"Could not reach {url.split('/')[2]} ({e}).") from None
    if f:   # whole or not at all; and with a full disk the answer is good all the same
        tmp = f.with_name(f"{f.name}.{os.getpid()}-{threading.get_ident()}")
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_bytes(body)
            os.replace(tmp, f)
        except OSError:
            with contextlib.suppress(OSError):
                tmp.unlink()
    return body


def fetch_json(url, body=None, **kw):
    data = None if body is None else json.dumps(body).encode()
    headers = {"Accept": "application/json"}
    if data:
        headers["Content-Type"] = "application/json"
    try:
        return json.loads(fetch(url, data, headers, **kw).decode("utf-8", "replace"))
    except ValueError:   # the login page of a hotel's Wi-Fi, an error in HTML…: it must not be remembered either
        with contextlib.suppress(OSError):
            _cached(url + (data or b"").decode("utf-8", "replace")).unlink()
        raise OmninstallError(f"{url.split('/')[2]} ha contestado algo que no se entiende.", f"{url.split('/')[2]} answered something that makes no sense.") from None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _pieces(ctx, url, checked):
    """What an address sends, in pieces, with the total it announces. If the server hangs up half way, it goes on from there, as long as it is the same file."""
    done = total = tries = last = 0
    same = {}
    while True:
        req = urllib.request.Request(ascii_url(url), headers={**UA, **({"Range": f"bytes={done}-", **same} if done else {})})
        req.checked = checked
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                if not r.geturl().startswith("https://") and not checked:
                    raise OmninstallError("El servidor redirige a una dirección sin cifrar.", "The server redirects to an unencrypted address.")
                if not done:
                    total, tag = int(r.headers.get("Content-Length") or 0), r.headers.get("ETag") or ""
                    mark = tag if tag.startswith('"') else r.headers.get("Last-Modified")   # W/"…" does not promise the same bytes
                    same = {"If-Range": mark} if mark else {}
                if not done or r.headers.get("Content-Range") == f"bytes {done}-{total - 1}/{total}":
                    for chunk in iter(lambda: r.read(1 << 18), b""):
                        done += len(chunk)
                        yield chunk, total
                    if done >= total:
                        return
                else:   # it starts again, or the file is another one now: two halves of different files are no file
                    same = checked = False
        except (urllib.error.URLError, http.client.HTTPException, OSError):
            if not done:
                raise
        tries = 1 if done - last > 1 << 20 else tries + 1
        last = done
        if not (total and (same or checked)) or tries > 5:
            raise OmninstallError("La descarga se cortó. Vuelve a intentarlo.", "The download was cut off. Try again.")
        ctx.log(T(f"  El servidor cortó: sigo desde {human(done)}.", f"  The server hung up: going on from {human(done)}."))
        for _ in range(2 ** tries):
            ctx.check()
            time.sleep(1)


def download(ctx, url, dest, digest=None, insecure_ok=False):
    """Download to dest with progress. If there is a SHA-256 (or several valid ones), a file that does not match is deleted."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    digest = {d.lower().replace("sha256:", "") for d in ([digest] if isinstance(digest, str) else digest or [])} - {""}
    if dest.exists() and digest and sha256(dest) in digest:
        ctx.log(f"✓ {dest.name} (cache)")
        return dest
    if not url.startswith("https://") and not (insecure_ok and digest):
        raise OmninstallError(f"Descarga sin cifrar rechazada: {url}", f"Unencrypted download refused: {url}")
    part = dest.with_name(dest.name + ".part")
    ctx.log(f"↓ {url}")
    h, done = hashlib.sha256(), 0
    try:
        with open(part, "wb") as f:
            free = shutil.disk_usage(dest.parent).free
            for chunk, total in _pieces(ctx, url, bool(digest)):
                if total > free - 200_000_000:
                    raise OmninstallError(f"No cabe: ocupa {human(total)} y quedan {human(free)} libres.",
                                     f"Not enough space: it needs {human(total)} and {human(free)} are free.")
                ctx.check()
                f.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if done > (total or free - 200_000_000):   # a server that never ends must not fill the disk
                    raise OmninstallError("El servidor envía más de lo que cabe o de lo que dijo: descarga anulada.", "The server sends more than what fits or what it said: download aborted.")
                ctx.progress(done / total if total else None, f"{human(done)}" + (f" / {human(total)}" if total else ""))
        if digest and h.hexdigest() not in digest:
            raise OmninstallError("El archivo descargado no coincide con su SHA-256 oficial: se ha borrado por seguridad.",
                             "The downloaded file does not match its official SHA-256: it was deleted for your safety.")
        os.replace(part, dest)
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
        raise OmninstallError(f"Falló la descarga: {e}", f"Download failed: {e}") from None
    finally:
        if part.exists():
            part.unlink()
    ctx.log(f"✓ {dest.name} · {human(done)} · SHA-256 {h.hexdigest()}" + (" ✔" if digest else ""))
    return dest


# --------------------------------------------------------------------------- privileges
def as_root(cmds, terminal=False):
    """One password prompt for a list of commands. Returns an argv."""
    # DPKG_FORCE: a settings file of /etc that you edited stays as you left it. With nobody to answer, dpkg's question broke the installation.
    script = "export DEBIAN_FRONTEND=noninteractive DPKG_FORCE=security-mac,downgrade,confdef,confold; " + " && ".join(shlex.join([str(a) for a in c]) for c in cmds)
    argv = ["/bin/sh", "-c", script]
    if os.geteuid() == 0:
        return argv
    if terminal and which("sudo"):
        return ["sudo", *argv]
    if which("pkexec") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return ["pkexec", *argv]
    for tool in ("sudo", "doas"):
        if which(tool):
            ask = os.environ.get("SUDO_ASKPASS")
            return [tool, *(["-A"] if ask and tool == "sudo" else []), *argv]
    raise OmninstallError("Hace falta permiso de administrador y este sistema no tiene pkexec, sudo ni doas.",
                     "Administrator permission is needed and this system has no pkexec, sudo or doas.")


CHECKED = """set -e; umask 077; d=$(mktemp -d /var/tmp/omninstall.XXXXXX); trap 'rm -rf "$d"' EXIT; n=$1; shift
while [ "$n" -gt 0 ]; do
  cp -- "$2" "$d/$3"; [ "$(sha256sum < "$d/$3")" = "$1  -" ] || { echo "$3: ha cambiado desde que lo miraste / it changed since you looked at it" >&2; exit 1; }
  shift 3; n=$((n-1))
done
chmod -R a+rX "$d"; "$@" "$d"/*"""


def checked(argv, files):
    """The root command «argv + files» over root's own copy of them, once their SHA-256 is seen to be the expected one: while
    you type your password, any other program of yours could change a file of your folder. files: [(path, digest or None)]."""
    names = [f"{i:03}-{file_slug(os.path.basename(p))}" if len(files) > 1 else file_slug(os.path.basename(p)) for i, (p, _d) in enumerate(files)]
    rows = [x for (p, digest), name in zip(files, names) for x in (digest or sha256(p), os.path.abspath(p), name)]
    return ["/bin/sh", "-c", CHECKED, "sh", str(len(files)), *rows, *argv]


def lenient(argv):
    """Refreshing the lists of packages: one repository that does not answer must not stop the rest."""
    return ["/bin/sh", "-c", '"$@" || echo "⚠ $0"', tr(T("Un repositorio no contesta: se sigue con los demás.", "A repository does not answer: going on with the others.")), *argv]


# --------------------------------------------------------------------------- jobs
class Step:
    """One thing to do: a command (argv), several root commands (root=[...]) or a Python function fn(ctx) (with argv, the order it shows)."""

    def __init__(self, title, argv=None, fn=None, root=None, env=None, cwd=None, optional=False, ok=(0,), shown=None):
        self.title, self.argv, self.fn, self.root = title, argv, fn, root
        self.shown = shown or root   # what the preview says when the real command carries checks that nobody would read
        self.env, self.cwd, self.optional, self.ok = env, cwd, optional, ok

    def preview(self):
        if self.root:
            return "# " + " && ".join(shlex.join([str(a) for a in c]) for c in self.shown)
        return shlex.join([str(a) for a in self.argv]) if self.argv else ""


class Cancelled(Exception):
    pass


def plain(raw):
    """A line of a command, without the colours of the terminal."""
    return re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", raw.decode("utf-8", "replace")).rstrip()


class Job:
    def __init__(self, title, steps, terminal=False, echo=None):
        # terminal: the password is typed there (sudo). echo: the log is also printed (the command line, with or without one)
        self.id, self.title, self.steps, self.terminal = secrets.token_hex(8), title, steps, terminal
        self.echo = terminal if echo is None else echo
        self.state, self.index, self.fraction, self.detail = "queued", 0, None, ""
        self.lines, self.dropped = deque(maxlen=4000), 0
        self.error, self.result, self.data = None, {}, {}
        self.started, self.proc, self._stop, self._undoing = time.time(), None, False, False
        self.lang = getattr(CURRENT, "lang", None)   # of the window that asked for it: its log speaks it
        self.meta = {}      # name, version, description… of what is installed: the registry keeps them (Registry.put)
        self.undo = []      # what the steps created: a failed or cancelled job takes it back, newest first
        self.after = []     # what is left for when everything went well (delete the version that was replaced)
        self.notes = []     # warnings for the final message, whatever step writes it last
        self.alt = None     # one more way for the same file, if this one fails (server.other_way)
        self.source = None  # where the app comes from, for looking for newer versions (came_from)

    # --- used by the steps
    def log(self, text):
        for line in tr(text).splitlines() or [""]:
            if len(self.lines) == self.lines.maxlen:
                self.dropped += 1
            self.lines.append(line[:600])
            if self.echo:
                try:
                    print("  " + line[:600], flush=True)
                except OSError:   # its terminal was closed: the job still has to finish, or take back what it did
                    self.echo = False

    def progress(self, fraction, detail=""):
        self.fraction, self.detail = fraction, tr(detail)

    def check(self):
        if self._stop:
            raise Cancelled()

    def run(self, argv, env=None, cwd=None, ok=(0,), quiet=False, stdin=None):
        """Run a command and copy its output to the log. Raises if the exit code is not expected. stdin: a file to feed it."""
        self.check()
        argv = [str(a) for a in argv]
        if not quiet:
            self.log("$ " + shlex.join(argv))
        full = {**os.environ, "DEBIAN_FRONTEND": "noninteractive", **{k: str(v) for k, v in (env or {}).items()}}
        interactive = self.terminal and argv[0] == "sudo"
        src = open(stdin, "rb") if stdin else None
        try:
            self.proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=full, cwd=cwd,
                                         stdin=src or (None if interactive else subprocess.DEVNULL),
                                         start_new_session=not interactive)
        except OSError as e:
            raise OmninstallError(f"No se pudo ejecutar {argv[0]}: {e.strerror}", f"Could not run {argv[0]}: {e.strerror}") from None
        finally:
            if src:
                src.close()
        if self._stop:   # cancelled while it was starting: cancel() did not see it yet
            self._kill()
        fd, buf, heard = self.proc.stdout.fileno(), b"", deque(maxlen=6)   # heard: the last thing this command said
        while True:
            if not select.select([fd], [], [], 1)[0]:
                if self.proc.poll() is not None:   # it ended, but a service it left running (darlingserver, wineserver) still holds the pipe
                    break
                continue
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            buf += chunk
            *lines, buf = re.split(rb"[\r\n]+", buf)
            for raw in lines:
                line = plain(raw)
                if not line:
                    continue
                m = re.search(r"(\d{1,3})(?:[.,]\d+)?\s?%", line)
                if m and int(m[1]) <= 100:
                    self.progress(int(m[1]) / 100, line.strip()[:90])
                    if self.lines and "%" in self.lines[-1]:
                        self.lines.pop()   # progress bars overwrite themselves
                self.log(line)
                heard.append(line)
        if plain(buf):
            self.log(plain(buf))
            heard.append(plain(buf))
        self.proc.stdout.close()
        code = self.proc.wait()
        self.proc = None
        self.check()
        if code not in ok:
            tail, said = next((x.strip() for x in reversed(heard) if x.strip()), "")[:600], "\n".join(heard)
            if code == 127 and "pkexec" in argv[0] and "No authentication agent" in said:
                raise OmninstallError("Este escritorio no tiene la ventana que pide la contraseña (un «agente de polkit», como «lxpolkit»). Instala uno o usa Omninstall desde la terminal.",
                                 "This desktop lacks the window that asks for the password (a «polkit agent», such as «lxpolkit»). Install one or use Omninstall from the terminal.")
            if "pkexec" in argv[0] and (code == 126 or code == 127 and (not tail or "as another user" in said)):   # 127 may also be the command's own: not found
                raise OmninstallError("Se canceló el permiso de administrador.", "The administrator permission was cancelled.")
            raise OmninstallError(f"El paso terminó con el error {code}. {tail}", f"The step ended with error {code}. {tail}")
        return code

    # --- life cycle
    def execute(self):
        self.state, state = "running", "done"
        CURRENT.job, CURRENT.lang = self, self.lang
        before = owned()
        try:
            for self.index, step in enumerate(self.steps):
                self.check()
                self.progress(None)
                self.log("▸ " + tr(step.title))
                try:
                    if step.fn:
                        step.fn(self)
                    elif step.root:
                        self.log(step.preview())
                        self.run(as_root(step.root, self.terminal), step.env, step.cwd, step.ok, quiet=True)
                    else:
                        self.run(step.argv, step.env, step.cwd, step.ok)
                except (OmninstallError, OSError) as e:
                    if not step.optional:
                        raise
                    self.log(f"  ({tr(getattr(e, 'text', e))})")
            for fn in self.after:   # all is in place: nothing here may turn it into a failure (and take it back)
                try:
                    fn()
                except Exception as e:
                    self.log(f"  ({type(e).__name__}: {e})")
            self.index = len(self.steps)
            if self.notes:
                msg = (self.result or {}).get("message")
                self.result = {**(self.result or {}), "message": joined(" ", *([msg] if msg else []), *self.notes)}
        except Cancelled:
            state, self.error = "cancelled", T("Cancelado.", "Cancelled.")
        except OmninstallError as e:
            state, self.error = "failed", e.text
        except Exception as e:   # a bug must reach the user as a readable failure, never as a stuck job
            import gzip, lzma, tarfile, zipfile, zlib
            cut = isinstance(e, (EOFError, tarfile.TarError, zipfile.BadZipFile, gzip.BadGzipFile, zlib.error, lzma.LZMAError))
            state, self.error = "failed", T("El archivo está dañado o su descarga se cortó: bájalo otra vez.", "The file is damaged or its download was cut: download it again.") if cut else T(f"Error inesperado: {type(e).__name__}: {e}", f"Unexpected error: {type(e).__name__}: {e}")
        if state != "done":        # nothing half-done stays on the PC
            self._undoing = True   # it is still «running», and from here on nobody can cancel it: it is taking things back
            self._stop = False     # a cancelled job may still run commands: the ones that do that
            self.progress(None, T("Dejándolo todo como estaba…", "Leaving everything as it was…"))
            for fn in reversed(self.undo):
                try:
                    fn()
                except Exception as e:
                    self.log(f"  ({tr(T('deshacer', 'undo'))}: {type(e).__name__}: {e})")
            keep = json.dumps(Registry.all(), ensure_ascii=False)   # every path an installed app still uses
            new = [p for p in owned() - before if not mentioned(p, keep)]
            for p in new:
                self.log(f"  🗑 {p}")
                shutil.rmtree(p, ignore_errors=True) if p.is_dir() and not p.is_symlink() else p.unlink(missing_ok=True)
            if any(p.parent == MENU for p in new):
                refresh_menu()
        CURRENT.job = None
        if self.error:
            self.log("✗ " + tr(self.error))
        self.progress(1 if state == "done" else self.fraction)
        self.state = state   # the last thing: whoever sees it finished may close Omninstall
        return state == "done"

    def cancel(self):
        if self._undoing:
            return
        self._stop = True
        if self.state == "queued":
            self.state, self.error = "cancelled", T("Cancelado.", "Cancelled.")
        self._kill()

    def _kill(self):
        p = self.proc
        if p:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except OSError:
                pass

    def view(self, start=0):
        start = max(0, start - self.dropped)
        return {"id": self.id, "title": self.title, "state": self.state, "index": self.index, "fraction": self.fraction,
                "detail": self.detail, "steps": [s.title for s in self.steps], "error": self.error, "result": self.result,
                "alt": self.alt if self.state in ("done", "failed") else None, "lines": list(self.lines)[start:], "next": self.dropped + len(self.lines),
                "ahead": self.state == "queued" and any(o is not self and o.state == "running" for o in list(QUEUE.jobs.values()))}


class Queue:
    """One job at a time: package managers lock each other and old PCs suffer with two heavy tasks."""

    def __init__(self):
        self.jobs, self.pending, self.cond, self.worker = {}, deque(), threading.Condition(), None

    def add(self, job):
        with self.cond:
            for old in [j for j in self.jobs.values() if j.state in ("done", "failed", "cancelled")][:-20]:
                del self.jobs[old.id]
            self.jobs[job.id] = job
            self.pending.append(job)
            if not self.worker:
                self.worker = threading.Thread(target=self._loop, daemon=True)
                self.worker.start()
            self.cond.notify()
        return job

    def busy(self):
        return any(j.state in ("queued", "running") for j in list(self.jobs.values()))

    def _loop(self):
        while True:
            with self.cond:
                while not self.pending:
                    self.cond.wait()
                job = self.pending.popleft()
            if job.state == "queued":
                try:
                    work(job)
                except Exception as e:   # the next jobs must still run
                    job.state, job.error = "failed", T(f"Error inesperado: {type(e).__name__}: {e}", f"Unexpected error: {type(e).__name__}: {e}")


def work(job):
    """Run a job and clean up, alone on the PC: the app and the command line share the download folder and the package manager."""
    CACHE.mkdir(parents=True, exist_ok=True)
    with open(CACHE / "busy.lock", "a") as f:
        told = False
        while not job._stop:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not told:
                    job.log(T("Otro Omninstall está trabajando: espero a que acabe…", "Another Omninstall is working: waiting for it to finish…"))
                    told = True
                time.sleep(0.5)
        if job._stop:   # cancelled while it waited: nothing was done and nothing is ours to clean
            job.state, job.error = "cancelled", T("Cancelado.", "Cancelled.")
            return False
        try:
            return job.execute()
        finally:
            tidy()


def tidy():
    """After every job: what was downloaded or built is already installed (or failed)."""
    for tmp in (DOWNLOADS, WORK):
        shutil.rmtree(tmp, ignore_errors=True)


LANG = i18n.of_locale(os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG"))
QUEUE = Queue()


# --------------------------------------------------------------------------- user settings (settings.json)
def settings(**changes):
    """Read the user's settings; with arguments, save those changes first."""
    f = DATA / "settings.json"
    old = f if f.exists() or os.environ.get("OMNINSTALL_HOME") else SHARE / OLD / f.name   # what was chosen with the old name still counts
    try:
        data = json.loads(old.read_text("utf-8"))
        data = data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        data = {}
    if changes:
        data.update(changes)
        DATA.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), "utf-8")
        os.replace(tmp, f)
    return data


def donate_state():
    """(ticked, due): «do not show again» keeps the date it was ticked, and the window comes back a month later."""
    since, now = settings().get("donate_hidden"), time.time()
    if not since:
        return False, True
    if since is True or not isinstance(since, (int, float)) or since > now:   # ticked before there was a date, or a clock that went back: from today
        try:
            settings(donate_hidden=now)
        except OSError:
            pass
        return True, False
    return True, now - since > 30 * 86400


# --------------------------------------------------------------------------- registry of what Omninstall installed
CURRENT = threading.local()   # the job running in this thread


HELPERS = ("flatpak", "native", "waydroid", "vm", "darling")   # what an app may bring along with it: an engine from Flathub, a package of the system…


def came_from(ref, mark, route):
    """The app this job installs comes from there and is that version: the registry keeps it, and «Up to date» looks for newer ones (upkeep.mine)."""
    job = getattr(CURRENT, "job", None)
    if job is not None:
        job.source = {"ref": ref, "mark": str(mark), "route": route}


class Registry:
    """installed.json: what Omninstall put on this PC and exactly how to remove it, with its name, version and description."""
    lock = threading.RLock()
    changes = 0                 # goes up on every change (the uninstaller reads the list again)

    @staticmethod
    def file():
        return DATA / "installed.json"

    @staticmethod
    def _read(f):
        try:
            d = json.loads(f.read_text("utf-8"))
            return d if isinstance(d, dict) else None
        except (OSError, ValueError):
            return None

    @classmethod
    def all(cls):
        """The list. If the file is missing or damaged (a bad disk, a power cut), the version before it."""
        d = cls._read(cls.file())
        return d if d is not None else cls._read(cls.file().with_suffix(".bak")) or {}

    @classmethod
    def _change(cls, change):
        """Read, change and save, one process at a time (the app and the command line). `change(d)` False: nothing to save."""
        f = cls.file()
        f.parent.mkdir(parents=True, exist_ok=True)
        with cls.lock, open(f.with_suffix(".lock"), "a") as turn:
            fcntl.flock(turn, fcntl.LOCK_EX)
            d = cls.all()
            if change(d) is False:
                return
            cls.changes += 1
            tmp = f.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as out_:
                out_.write(json.dumps(d, indent=1))   # in ASCII: a path may not be UTF-8
                out_.flush()
                os.fsync(out_.fileno())
            if f.exists():   # the version before stays as .bak; a damaged one is set aside, never lost
                os.replace(f, f.with_suffix(".bad" if cls._read(f) is None else ".bak"))
            os.replace(tmp, f)

    @classmethod
    def put(cls, app_id, **entry):
        # What the job installs gives the version and description, except to the helpers it may bring along (an engine
        # from Flathub, a system package, Waydroid): those get theirs from Flatpak or the package manager.
        job = getattr(CURRENT, "job", None)
        meta = {k: v for k, v in {**job.meta, "source": job.source}.items() if v} if job and entry.get("kind") not in HELPERS else {}
        entry = {**meta, **{k: v for k, v in entry.items() if v is not None and v != ""}}
        entry = {"id": app_id, "date": time.strftime("%Y-%m-%d"), "at": time.time(), **entry}
        cls._change(lambda d: d.update({app_id: entry}))
        return entry

    @classmethod
    def drop(cls, app_id):
        cls._change(lambda d: d.pop(app_id, None) is not None)


def mentioned(p, text):
    """Is this path, or something inside it, in the list? «apps/foo» is not in «apps/foobar»."""
    return re.search(re.escape(json.dumps(str(p), ensure_ascii=False)[1:-1]) + r"(?![\w.+-])", text) is not None


def drop_unused_engines(ctx):
    """Engines and tools in ENGINES (Wine ~800 MB, Lunaria, winetricks…) that no installed app mentions go too: an
    uninstaller leaves nothing behind. A list that was damaged keeps everything (better than breaking the apps)."""
    f = Registry.file()
    if f.with_suffix(".bad").exists() or (f.exists() and Registry._read(f) is None):
        return
    keep = json.dumps(Registry.all(), ensure_ascii=False)
    for p in sorted(ENGINES.iterdir()) if ENGINES.is_dir() else []:
        if not mentioned(p, keep):
            ctx.log(f"🗑 {p}")
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() and not p.is_symlink() else p.unlink(missing_ok=True)
    if str(DATA / "jail.py") not in keep:   # what opens Windows apps from the menu
        (DATA / "jail.py").unlink(missing_ok=True)
        (DATA / "jail.json").unlink(missing_ok=True)


def owned():
    """What Omninstall has in its folders now (one level deep): a failed job removes what it added."""
    found = set()
    for root in (APPS, ENGINES, WINDOWS, ICONS, MENU, TYPES, BIN):
        try:
            found |= {p for p in root.iterdir() if ours(p)}
        except OSError:
            pass
    return found


def ours(path):
    """True only for paths inside the folders Omninstall manages: nothing else is ever deleted."""
    p = Path(os.path.abspath(path))
    if p.parent in (MENU, TYPES, BIN):
        return p.name.startswith(PREFIXES) if p.parent != BIN else (
            p.is_symlink() and str(DATA) in os.readlink(p)) or (p.is_file() and p.stat().st_size < 4096 and any(b"# " + x in p.read_bytes()[:80] for x in (b"omninstall", OLD.encode())))
    return any(root in p.parents for root in (APPS, ENGINES, WINDOWS, ICONS))


def installed_at(e):
    """When an app was put here. Of those written down before the time was, the end of that day."""
    try:
        return float(e.get("at") or time.mktime(time.strptime(e["date"], "%Y-%m-%d")) + 86400)
    except (KeyError, TypeError, ValueError, OverflowError):
        return 0.0


def own_files(d, e, skip=()):
    """What was saved in the folder of an app after it was installed (settings, saved games, what you left there), as paths inside it.
    By the time nobody can set: a file that is copied in keeps its old date. skip: folders of the first level that do not count."""
    at, res = installed_at(e), []
    for root, dirs, files in os.walk(d):
        dirs[:] = [n for n in dirs if n != "__pycache__" and not (root == str(d) and n.lower() in skip)]
        for n in files + [n for n in dirs if os.path.islink(os.path.join(root, n))]:
            p = os.path.join(root, n)
            try:
                if os.lstat(p).st_ctime > at:
                    res.append(os.path.relpath(p, d))
            except OSError:   # an app that is open has just deleted it
                pass
    return res


def carry(ctx, src, names, to):
    """Move those files of the folder `src` to the same place in the folder `to`, unless there is one there."""
    for n in names:
        p = Path(to) / n
        if not os.path.lexists(p):
            p.parent.mkdir(parents=True, exist_ok=True)
            os.rename(Path(src) / n, p)
            ctx.log(f"→ {n}")


def leave_own(ctx, d, e, skip=(), but=()):
    """Before the folder of an app is deleted: what was saved in it goes to the Trash. If it cannot be, nothing is deleted. Returns what to
    tell the person. but: endings of the files that nobody saves."""
    from uninstaller import trash
    mine = [n for n in own_files(d, e, skip) if not n.lower().endswith(tuple(but))]
    if not mine:
        return []
    box = Path(d).with_name(Path(d).name + ".yours") / file_slug(e["name"], "app")
    try:
        box.mkdir(parents=True, exist_ok=True)
        carry(ctx, d, mine, box)
        trash(box)
        box.parent.rmdir()
    except (OSError, subprocess.SubprocessError, OmninstallError) as err:
        carry(ctx, box, [n for n in mine if os.path.lexists(box / n)], d)   # back: what a failed job leaves around is deleted
        raise OmninstallError(f"No se ha podido guardar lo que hay en {d}: no se ha borrado nada. {err}", f"What is in {d} could not be kept: nothing was deleted. {err}") from None
    return [T(" Lo que no tenía sitio en tus carpetas (como las partidas) está en la Papelera.", " What had no place in your folders (such as saved games) is in the Trash.")]


def still_own(ctx, d, e, skip=()):
    """An app is going to be installed over itself: when it is done, what you had saved in its folder is still told apart from what came."""
    mine = [os.path.join(d, n) for n in own_files(d, e, skip)]

    def mark():
        time.sleep(.02)   # the clock of the files goes a little behind
        for p in filter(os.path.lexists, mine):
            st = os.lstat(p)
            os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns), follow_symlinks=False)
    ctx.after.append(mark)


def aside(ctx, d, app_id=None):
    """The version installed in `d` steps aside while the new one comes in. If the job fails or is cancelled it comes back,
    with its menu entry, icon, command and place in the list; if all goes well, what was saved in its folder passes to the new
    one and the rest goes, with what the new one does not use."""
    d, entry = Path(d), Registry.all().get(app_id)
    old, saved = d.with_name(d.name + ".old"), {}
    for p in map(Path, (entry or {}).get("paths", [])):
        if p.is_symlink():
            saved[p] = os.readlink(p)
        elif p.is_file() and p.stat().st_size < 8_000_000:
            saved[p] = p.read_bytes()
    if d.exists():   # if there is only an .old, a power cut left it there: it is the good one
        shutil.rmtree(old, ignore_errors=True)
        d.rename(old)

    def back():
        shutil.rmtree(d, ignore_errors=True)
        if old.exists():
            old.rename(d)
        for p, was in saved.items():
            p.unlink(missing_ok=True)
            p.symlink_to(was) if isinstance(was, str) else p.write_bytes(was)
        if app_id:
            Registry._change(lambda all_: all_.update({app_id: entry}) if entry else all_.pop(app_id, None) and None)
        refresh_menu()

    def forget():
        if entry and old.is_dir():
            time.sleep(.02)   # the clock of the files goes a little behind: they still have to be later than the app
            try:
                carry(ctx, old, own_files(old, entry), d)
            except OSError as e:   # the new one has a file where the old one had a folder
                from uninstaller import trash
                ctx.log(f"! {e}")
                trash(old)
        shutil.rmtree(old, ignore_errors=True)
        now = json.dumps(Registry.all(), ensure_ascii=False)
        remove_paths(ctx, [p for p in saved if json.dumps(str(p), ensure_ascii=False) not in now])
    ctx.undo.append(back)
    ctx.after.append(forget)


def remove_paths(ctx, paths):
    for p in map(Path, paths):
        if not (p.exists() or p.is_symlink()):
            continue
        if not ours(p):
            ctx.log(f"! {p}")
            continue
        ctx.log(f"🗑 {p}")
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p, ignore_errors=True)
        else:
            p.unlink()
        if os.path.lexists(p):
            warn(ctx, f"No se pudo borrar del todo {p}: bórrala a mano.", f"{p} could not be deleted completely: delete it by hand.")
    refresh_menu()


def warn(ctx, es, en):
    """Something did not go as planned but the job goes on: the final message says so."""
    ctx.log("⚠ " + tr(T(es, en)))
    if hasattr(ctx, "notes"):
        ctx.notes.append(T("⚠ " + es, "⚠ " + en))


# --------------------------------------------------------------------------- menu entries
def exec_quote(arg):
    """Quote one argument of Exec= as the Desktop Entry specification asks."""
    s = re.sub(r"[\x00-\x1f\x7f]", "", str(arg))       # a newline would start a new key in the .desktop file
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$").replace("%", "%%")
    return '"' + s.replace("\\", "\\\\") + '"' if re.search(r"[^A-Za-z0-9_@+=:,./-]", s) else s


def desktop_entry(app_id, name, argv, icon=None, comment="", categories="Utility;", wmclass=None, terminal=False, field="",
                  env=None, mime=None, hidden=False, owner=None):
    """Write MENU/omninstall-<id>.desktop and return its path. mime: the types of file it opens (list, or as in MimeType=). hidden: not in
    the menu, it only opens links or documents. owner: the app it leaves with, if it is not its own."""
    def clean(v):
        return re.sub(r"[\x00-\x1f]+", " ", tr(v)).strip().replace("\\", "\\\\")
    argv = [*(["env", *[f"{k}={v}" for k, v in env.items()]] if env else []), *argv]
    f = MENU / f"omninstall-{slug(app_id)}.desktop"
    lines = ["[Desktop Entry]", "Type=Application", f"Name={clean(name) or app_id}", f"Comment={clean(comment)}",
             "Exec=" + " ".join(exec_quote(a) for a in argv) + (f" {field}" if field else ""),
             f"Icon={clean(icon or 'application-x-executable')}", f"Terminal={'true' if terminal else 'false'}",
             f"Categories={clean(categories)}", "StartupNotify=true", f"X-Omninstall-Id={clean(app_id)}"]
    if wmclass:
        lines.append(f"StartupWMClass={clean(wmclass)}")
    mime = [t for t in dict.fromkeys(mime.split(";") if isinstance(mime, str) else mime or ()) if re.fullmatch(r"[\w.+-]+/[\w.+-]+", t) and t != "application/octet-stream"]
    if mime and field:
        mime = keep_openers(f.name, mime)
    if mime and field:
        lines.append(f"MimeType={';'.join(mime)};")
    if hidden:
        lines.append("NoDisplay=true")
    MENU.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(lines) + "\n" + ("" if hidden else uninstall_action(owner or app_id)), "utf-8", "surrogateescape")
    f.chmod(0o755)
    refresh_menu()
    return f


ROOT = Path(__file__).resolve().parent.parent
ACTION = "Actions=remove;\n"


def own_command():
    return str(BIN / "omninstall" if (BIN / "omninstall").exists() else ROOT / "bin/omninstall")


def uninstall_action(app_id):
    """With the right button on its icon: it opens the window that asks first. It says whose it is, because the «Uninstall» that Mint and others
    put next to it knows nothing about this app: it only takes its icon off the menu."""
    return "\n".join([ACTION, "[Desktop Action remove]", *in_every("Name", T("Desinstalar con Omninstall…", "Uninstall with Omninstall…")),
                      f"Exec={exec_quote(own_command())} remove --window {exec_quote(app_id)}", ""])


def uninstall_actions(on):
    """The apps already installed get it with a new Omninstall, and lose it if Omninstall leaves and they stay."""
    for app_id, e in Registry.all().items():
        for f in map(Path, e.get("paths", [])):
            if f.parent == MENU and f.is_file() and ours(f):
                was = f.read_text("utf-8", "surrogateescape")
                s = was.split(ACTION)[0]
                s += uninstall_action(app_id) if on and "\nNoDisplay=true" not in s else ""
                if s != was:
                    f.write_text(s, "utf-8", "surrogateescape")


def refresh_menu():
    if MENU.is_dir() and which("update-desktop-database"):
        quietly("update-desktop-database", "-q", str(MENU))
    mime = TYPES.parent   # everything in it comes out of packages/
    if TYPES.is_dir() and which("update-mime-database") and changed(TYPES) > changed(mime / "globs2"):
        quietly("update-mime-database", str(mime))
        if not any(TYPES.iterdir()) and {x.name for x in mime.iterdir()} <= MADE:   # the last app that brought its own types left
            shutil.rmtree(mime, ignore_errors=True)


def quietly(*argv, check=False):
    return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120, check=check)


def changed(p):
    try:
        return p.stat().st_mtime_ns
    except OSError:
        return 0


# --------------------------------------------------------------------------- «Open with»
TYPES = SHARE / "mime/packages"
MADE = {"packages", "application", "XMLnamespaces", "aliases", "generic-icons", "globs", "globs2", "icons", "magic", "mime.cache", "subclasses", "treemagic", "types", "version"}


def _group(path, name):
    """{key: [entries]} of one group of the files that say what opens each type (mimeapps.list, mimeinfo.cache)."""
    res, here = {}, False
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in map(str.strip, f):
                if line.startswith("["):
                    here = line == f"[{name}]"
                elif here and "=" in line and line[0] != "#":
                    k, v = line.split("=", 1)
                    res.setdefault(k.strip(), [x.strip() for x in v.split(";") if x.strip()])
    except OSError:
        pass
    return res


def data_dirs():
    return [Path(d) for d in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") if d]


def by_chance(types):
    """{type: menu entry} of what opens today the types nobody chose a program for. There the last one installed would take its place."""
    data = [MENU, *(d / "applications" for d in data_dirs())]
    conf = [os.environ.get("XDG_CONFIG_HOME") or HOME / ".config", *(os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":")]
    lists = [*(d.lower() + "-mimeapps.list" for d in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":") if d), "mimeapps.list", "defaults.list"]
    known = dict(_mime("aliases"))   # one type with two names (application/x-rar is application/vnd.rar): each program says the one it knows

    def first(found):   # these lists also name programs that are not here
        res = {}
        for k, who in found:
            x = next((x for x in who if any((d / x).exists() for d in data)), None)
            if x:
                res.setdefault(known.get(k, k), x)
        return res
    chosen = first(x for d in [*map(Path, conf), *data] for f in lists for x in _group(d / f, "Default Applications").items())
    rest = first(x for d in data for x in _group(d / "mimeinfo.cache", "MIME Cache").items())
    editor, parents = chosen.get(TEXT) or rest.get(TEXT), {}
    for t, up in _mime("subclasses"):
        parents.setdefault(t, []).append(up)

    def text(t, deep=0):   # what is text underneath (.log, .csv, .json) opens in the text editor although nobody says so
        return t.startswith("text/") or deep < 8 and any(text(x, deep + 1) for x in parents.get(t, ()))
    return {t: who for t in types for k in [known.get(t, t)] if k not in chosen for who in [rest.get(k) or (editor if text(k) else None)] if who}


def _mime(name):
    """[(type, the other one)] of a list of this Linux: "aliases" or "subclasses"."""
    res = []
    for d in data_dirs():
        with contextlib.suppress(OSError):
            res += [(a, b) for a, _, b in (line.partition(" ") for line in (d / "mime" / name).read_text("utf-8", "replace").splitlines()) if b]
    return res


TEXT = "text/plain"


def keep_openers(entry, types):
    """What opens each file today goes on opening it: a new program only adds itself to «Open with». The types it may say it opens."""
    today = {}
    for t, who in by_chance(types).items():
        if who != entry:
            today.setdefault(who, []).append(t)
    for who, ts in today.items():
        try:
            quietly("xdg-mime", "default", who, *ts, check=True)
        except (OSError, subprocess.SubprocessError):
            types = [t for t in types if t not in ts]
    return types


def type_of(ext):
    """The type this Linux gives to the files of an extension, or None."""
    if not _GLOBS:
        for d in data_dirs():
            with contextlib.suppress(OSError):
                for line in (d / "mime/globs2").read_text("utf-8", "replace").splitlines():   # weight:type:*.ext, the heaviest first
                    p = line.split(":")
                    if len(p) > 2 and p[2].startswith("*."):
                        _GLOBS.setdefault(p[2][2:].lower(), p[1])
    return _GLOBS.get(ext)


_GLOBS = {}


def new_types(app_id, name, exts):
    """Extensions this Linux does not know (.skp, .flp…): from now on it does. ([types], the file that says so, which leaves with the app)."""
    exts = sorted(e for e in exts if not type_of(e))
    if not exts or not which("update-mime-database"):
        return [], None
    f, kinds = TYPES / f"omninstall-{slug(app_id)}.xml", [f"application/x-omninstall-{e}" for e in exts]
    name = escape(re.sub(r"[\x00-\x1f\ud800-\udfff\ufffe\uffff]+", " ", tr(name)))
    TYPES.mkdir(parents=True, exist_ok=True)
    f.unlink(missing_ok=True)   # a new file, not a rewritten one: the date of its folder is what tells there is something new
    f.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">\n' + "".join(
        f'  <mime-type type="{k}"><comment>{name} (.{e})</comment><glob pattern="*.{e}"/></mime-type>\n' for k, e in zip(kinds, exts)) + "</mime-info>\n", "utf-8")
    return kinds, str(f)


def launch(argv, env=None, cwd=None):
    """Start a program detached from Omninstall. A file of it deleted by hand is said: Wine and the others would just open nothing."""
    argv = [str(a) for a in argv]
    lost = next((a for a in argv if a.startswith(f"{HOME}/") and not os.path.exists(a)), None)
    try:
        if lost:
            raise FileNotFoundError(lost)
        subprocess.Popen(argv, env={**os.environ, **{k: str(v) for k, v in (env or {}).items()}}, cwd=cwd or str(HOME),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        name = os.path.basename(lost or argv[0])
        raise OmninstallError(f"No se pudo abrir: «{name}» ya no está en su sitio o no se puede ejecutar. Vuelve a instalar la app, o quítala en «Desinstalar».",
                              f"It could not be opened: «{name}» is no longer in its place or cannot be run. Install the app again, or remove it in «Uninstall».") from None


# --------------------------------------------------------------------------- routes
class Route:
    """A way to install something. level: best | good | experimental | manual. Unavailable routes explain why.
    run: it needs no installation, so it opens by itself at the end (open_now)."""

    def __init__(self, rid, title, note, level, build, why=None, minutes=None, run=False):
        self.id, self.title, self.note, self.level, self.build, self.why, self.minutes, self.run = rid, title, note, level, build, why, minutes, run

    def view(self):
        v = {"id": self.id, "title": self.title, "note": self.note, "level": self.level, "why": self.why, "run": self.run, "commands": []}
        if not self.why:
            try:
                v["commands"] = [{"title": s.title, "command": s.preview()} for s in self.build({})]
            except OmninstallError as e:
                v["why"] = e.text
        return v


RUN = T("Ejecutar (no necesita instalación)", "Run (no installation needed)")


def open_now(job):
    """Open what this job has just left in «My apps». A terminal program is not: its message says how to use it."""
    e = Registry.all().get((job.result or {}).get("app") or "", {})
    if e.get("launch") and not e.get("terminal") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        launch(e["launch"], e.get("env"))
        job.result["message"] = T(f"{e['name']} se está abriendo. La próxima vez, ábrelo desde tu menú.", f"{e['name']} is opening. Next time, open it from your menu.")


def run_inline(ctx, steps):
    """Run steps inside another step (used after a download decides what to do)."""
    for s in steps:
        ctx.check()
        ctx.log("▸ " + tr(s.title))
        if s.fn:
            s.fn(ctx)
        elif s.root:
            ctx.log(s.preview())
            ctx.run(as_root(s.root, ctx.terminal), s.env, s.cwd, s.ok, quiet=True)
        else:
            ctx.run(s.argv, s.env, s.cwd, s.ok)


def inspect_steps(ctx, path, make, trusted=None):
    """Inspect a downloaded file and run the steps make(card) returns."""
    import inspector
    card = inspector.inspect(path, trusted)
    ctx.log(f"✓ {tr(card['type'])} · {card['name']} {card['version'] or ''}".rstrip())
    if card["trust"]["level"] == "danger":   # never run something dangerous nobody has looked at
        bad = [w for w in card["warnings"] if w.get("danger")]
        raise OmninstallError.of(joined(" ", T("Lo descargado hace cosas peligrosas, y Omninstall no lo instala solo:", "The download does dangerous things, and Omninstall will not install it by itself:"),
                                        *bad, T("Si confías en su autor, bájalo tú y ábrelo con Omninstall.", "If you trust its author, download it yourself and open it with Omninstall.")))
    run_inline(ctx, make(card))
