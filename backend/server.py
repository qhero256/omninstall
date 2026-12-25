#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Omninstall local server: the interface (ui/) and a small API that only Omninstall's own window can use.

Security (docs/SEGURIDAD.md): listens on 127.0.0.1 only; checks Host (DNS rebinding), Origin and Sec-Fetch-Site (CSRF) and a
random session token that only the window receives; the page never sends commands, only ids of routes the server builds.
"""
import contextlib
import glob
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "backend"))

import adobe  # noqa: E402
import core  # noqa: E402
import diagnoser  # noqa: E402
import drivers  # noqa: E402
import i18n  # noqa: E402
import inspector  # noqa: E402
import links  # noqa: E402
import store  # noqa: E402
import system  # noqa: E402
import uninstaller  # noqa: E402
import upkeep  # noqa: E402
import windows  # noqa: E402
from core import CACHE, DATA, HOME, QUEUE, VERSION, Job, OmninstallError, Registry, T  # noqa: E402

UI = BASE / "ui"
PORT = int(os.environ.get("OMNINSTALL_PORT", "52520"))
RUN = Path(os.environ.get("XDG_RUNTIME_DIR") or DATA) / "omninstall"
TOKEN = secrets.token_urlsafe(32)
TICKETS = {}        # one-time codes for opening a window: code -> expiry
SUBJECTS = {}       # what the user is looking at: id -> {"kind": "file"|"refs"|"link", ...}
LAST = [time.monotonic()]   # it does not count the time the PC was asleep: waking up never closes a window's server
IDLE = int(os.environ.get("OMNINSTALL_IDLE", "1800"))
MAX_UPLOAD = 64 * 1024 ** 3
CODE = hashlib.sha256(repr([(f.name, f.stat().st_size, f.stat().st_mtime_ns) for f in sorted([*(BASE / "backend").glob("*.py"), *i18n.FOLDER.glob("*.json")])]).encode()).hexdigest()[:16]   # what is running
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: https:; connect-src 'self'; font-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def subject(kind, **data):
    sid = secrets.token_hex(8)
    SUBJECTS[sid] = {"kind": kind, **data}
    while len(SUBJECTS) > 300:
        SUBJECTS.pop(next(iter(SUBJECTS)))
    return sid


def file_subject(path, trusted=None):
    card = inspector.inspect(path, trusted)
    return subject("file", path=card["path"], card=card), card


def routes_of(s):
    if s["kind"] == "file":
        card = inspector.inspect(s["path"], s["card"].get("trust") if s["card"]["trust"]["level"] != "unknown" else None)
        s["card"] = card
        return links.file_routes(card)
    if s["kind"] == "refs":
        return store.routes_for(s["refs"], s["name"])
    return links.resolve(s["text"])[1]


def view_subject(sid, wait=False):
    s = SUBJECTS.get(sid)
    if not s:
        raise OmninstallError("Esa ficha ha caducado: vuelve a buscarla.", "That card has expired: search for it again.")
    rs = routes_of(s)
    res = {"id": sid, "kind": s["kind"], "routes": [r.view() for r in rs]}
    if s["kind"] == "file":
        card = dict(s["card"])
        card["extra"] = {k: v for k, v in card["extra"].items() if k != "source"}
        card["script"] = s["card"]["extra"].get("source")
        res["card"] = card
    else:
        res["name"] = s.get("name") or s.get("text")
    res["ready"] = wait or uninstaller.ready()
    res["have"] = have(s, wait)
    return res


def have(s, wait):
    """Id (for the uninstaller) of the app this card is about, when it is already on this PC."""
    try:
        if s["kind"] == "file":
            c = s["card"]
            refs = ["native:" + c["name"]] if c["kind"] in ("deb", "rpm") and system.VALID.match(c["name"]) else []
            return uninstaller.mark([{"refs": refs, "name": c["name"]}], wait)[0]["have"]
        return uninstaller.mark([{"refs": s.get("refs", []), "name": s.get("name", "")}], wait)[0]["have"]
    except Exception:   # knowing it is installed is a help, never a reason to fail
        return None


def find_local(name, size):
    """A file dropped on the window: look for it where people keep downloads before copying it."""
    name = os.path.basename(name)
    if not name or name.startswith("."):
        return None
    dirs = [HOME / "Downloads", HOME / "Descargas", HOME / "Desktop", HOME / "Escritorio", HOME]
    try:
        x = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True, timeout=3).stdout.strip()
        if x:
            dirs.insert(0, Path(x))
    except (OSError, subprocess.SubprocessError):
        pass
    for d in dirs:
        for p in (d / name, *(d.glob(f"*/{glob.escape(name)}") if d != HOME else [])):   # «app[1].deb» is a name, not a pattern
            try:
                if p.is_file() and p.stat().st_size == size:
                    return p
            except OSError:
                continue
    return None


def pick_file():
    """The system's own file chooser."""
    for argv in (["zenity", "--file-selection", "--title=Omninstall"], ["kdialog", "--getopenfilename", str(HOME)], ["yad", "--file", "--title=Omninstall"],
                 ["qarma", "--file-selection"]):
        if shutil.which(argv[0]):
            r = subprocess.run(argv, capture_output=True, encoding="utf-8", errors="surrogateescape")   # the name may not be UTF-8
            p = r.stdout.strip().splitlines()
            return p[0] if r.returncode == 0 and p else ""
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "Omninstall"
    timeout = 120   # a connection that says nothing does not stay for ever
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    # ----------------------------------------------------------- security
    def hosts(self):
        p = self.server.server_port
        return (f"127.0.0.1:{p}", f"localhost:{p}")

    def allowed(self, api):
        if self.headers.get("Host", "") not in self.hosts():
            return False
        if not api:
            return True
        origin = self.headers.get("Origin")
        if origin is not None and origin not in tuple("http://" + h for h in self.hosts()):
            return False
        if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            return False
        return True

    def authed(self):
        return hmac.compare_digest(self.headers.get("X-Omninstall-Token", "").encode("utf-8", "replace"), TOKEN.encode())   # as bytes: with an «ñ» in a text it fails

    def send(self, code, body=b"", ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        if code >= 400 and self.command in ("POST", "PUT"):   # what it was sending may be half read: it must not pass for the next request
            self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def json(self, data, code=200):
        self.send(code, json.dumps(i18n.localize(data, core.CURRENT.lang or core.LANG)).encode())   # in ASCII: a file name may not be UTF-8, and it has to come back as it was

    def fail(self, code, es, en):
        self.json({"error": T(es, en)}, code)

    def body(self, limit=1_000_000):
        n = self.headers.get("Content-Length") or "0"
        n = int(n) if n.isdigit() else -1
        if n < 0:
            raise OmninstallError("Petición no válida.", "Invalid request.")
        if n > limit:
            raise OmninstallError("Petición demasiado grande.", "Request too large.")
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            raise OmninstallError("Petición no válida.", "Invalid request.") from None
        if not isinstance(d, dict):
            raise OmninstallError("Petición no válida.", "Invalid request.")
        return d

    # ----------------------------------------------------------- dispatch
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_PUT(self):
        self.route("PUT")

    def route(self, method):
        said = self.headers.get("X-Omninstall-Lang")
        core.CURRENT.lang = said if said in i18n.NAMES else None   # the language of the window, for all this request says
        u = urlparse(self.path)
        path, q = unquote(u.path), {k: v[0] for k, v in parse_qs(u.query).items()}
        api = path.startswith("/api/")
        if not self.allowed(api):
            return self.fail(403, "Solo desde la propia ventana de Omninstall.", "Only from Omninstall's own window.")
        if not api:
            return self.static(path) if method in ("GET", "HEAD") else self.fail(405, "Método no permitido.", "Method not allowed.")
        if path == "/api/hello" and method == "POST":
            return self.hello()
        if not self.authed():
            return self.fail(401, "Abre Omninstall desde su icono del menú.", "Open Omninstall from its menu icon.")
        LAST[0] = time.monotonic()
        name = f"{method} {re.sub(r'/[0-9a-f]{16}(?=/|$)', '/:id', path)}"
        fn = API.get(name)
        if not fn:
            return self.fail(404, "No existe.", "Not found.")
        ids = re.findall(r"/([0-9a-f]{16})(?=/|$)", path)
        try:
            res = fn(self, q, *ids)
            if res is not None:
                self.json(res)
        except OmninstallError as e:
            self.json({"error": e.text}, 400)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:   # a bug becomes a readable message, never a hung window
            self.json({"error": T(f"Error interno: {type(e).__name__}: {e}", f"Internal error: {type(e).__name__}: {e}")}, 500)

    def static(self, path):
        if path in ("/", ""):
            path = "/index.html"
        try:
            f = (UI / path.lstrip("/")).resolve()
            found = UI.resolve() in f.parents and f.is_file()
        except (ValueError, OSError):   # «/%00», names that are too long…
            found = False
        if not found:
            return self.send(404, b"Not found", "text/plain")
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "image/svg+xml"):
            ctype += "; charset=utf-8"
        self.send(200, f.read_bytes(), ctype)

    def hello(self):
        """The window trades its one-time code for the session token."""
        code = self.headers.get("X-Omninstall-Ticket", "")
        exp = TICKETS.pop(code, 0)
        if not code or exp < time.time():
            return self.fail(401, "Este enlace ya se usó o caducó: abre Omninstall desde su icono.", "This link was already used or expired: open Omninstall from its icon.")
        self.json({"token": TOKEN})


# --------------------------------------------------------------------------- API
def texts(v, limit=500):
    """A list of texts from a request, whatever came."""
    return [x for x in v if isinstance(x, str)][:limit] if isinstance(v, list) else []


def api_info(h, q):
    i = system.info()
    hidden, due = core.donate_state()
    i.update(version=VERSION, lang=core.LANG, busy=QUEUE.busy(), office_found=windows.old_office(), wine=bool(windows.wine_bin()), engine=str(windows.engine_dir() or ""),
             donate=core.DONATE_URL if core.DONATE_URL.startswith("https://") else "", donate_hidden=hidden, donate_due=due)
    return i


def api_settings(h, q):
    """Only known settings, with the right type."""
    d = h.body()
    if not isinstance(d.get("donate_hidden"), bool):
        raise OmninstallError("Ajuste no válido.", "Invalid setting.")
    core.settings(donate_hidden=time.time() if d["donate_hidden"] else False)
    return {"ok": True}


def api_ticket(h, q):
    code = secrets.token_urlsafe(18)
    TICKETS[code] = time.time() + 60
    return {"ticket": code}


def api_search(h, q):
    text = q.get("q", "")
    if len(text) > 300:
        raise OmninstallError("Búsqueda demasiado larga.", "Search too long.")
    r = links.resolve(text)
    if r:
        name, _routes = r
        return {"link": view_subject(subject("link", text=text, name=name))}
    src = [s for s in q.get("src", "").split(",") if s] or None
    return marked(store.search(text, src, q.get("os") or None), q)


def marked(d, q):
    """What is already installed gets its tick. The list of installed apps can take long: without «wait=1» the answer comes at once, and `ready` says if it is final."""
    wait = q.get("wait") == "1"
    d["ready"] = wait or uninstaller.ready()
    try:
        uninstaller.mark(d["results"], wait)
    except Exception:
        pass
    return d


def api_catalog(h, q):
    page = q.get("page", "1")
    return marked(store.browse(q.get("os", ""), q.get("cat", ""), int(page) if re.fullmatch(r"[0-9]{1,5}", page) else 1), q)


def api_picks(h, q):
    return marked({"results": store.picks(q.get("cat") or None), "categories": store.C}, q)


def api_open_refs(h, q):
    d = h.body()
    refs = texts(d.get("refs"), 6)
    if not refs:
        raise OmninstallError("Nada que abrir.", "Nothing to open.")
    summary = d.get("summary")
    summary = {k: str(summary.get(k, ""))[:300] for k in ("es", "en")} if isinstance(summary, dict) else None
    return view_subject(subject("refs", refs=refs, name=str(d.get("name", ""))[:120], summary=summary))


def api_subject(h, q, sid):
    return view_subject(sid, q.get("wait") == "1")


def swallow(h, left):
    """Read and forget the rest of a file: a browser only listens to the answer once it has sent it all."""
    while left > 0:
        chunk = h.rfile.read(min(left, 1 << 20))
        if not chunk:
            break
        left -= len(chunk)


def api_upload(h, q):
    """The bytes of a dropped file, written in pieces (never whole in memory)."""
    n = h.headers.get("Content-Length") or ""
    n = int(n) if n.isdigit() else -1
    name = core.file_slug(os.path.basename(q.get("name", "file")))
    if n <= 0 or n > MAX_UPLOAD:
        raise OmninstallError("Tamaño de archivo no válido.", "Invalid file size.")
    folder = CACHE / "uploads" / secrets.token_hex(6)
    folder.mkdir(parents=True)
    dest, left = folder / name, n
    try:
        if shutil.disk_usage(folder).free < n + 1_000_000_000:
            raise OmninstallError("No hay espacio para copiar el archivo.", "There is no space to copy the file.")
        with open(dest, "wb") as f:
            while left:
                chunk = h.rfile.read(min(left, 1 << 20))
                if not chunk:
                    raise OmninstallError("La copia se cortó.", "The copy was cut off.")
                left -= len(chunk)
                f.write(chunk)
    except BaseException as e:   # also when the window is closed half way: no piece of it stays
        shutil.rmtree(folder, ignore_errors=True)
        if not isinstance(e, (ConnectionError, socket.timeout)):
            swallow(h, left)
        raise
    sid, _ = file_subject(dest)
    return view_subject(sid)


def api_local(h, q):
    d = h.body()
    size = d.get("size")
    p = find_local(str(d.get("name", "")), size) if isinstance(size, int) else None
    return view_subject(file_subject(p)[0]) if p else {"found": False}


def api_pick(h, q):
    p = pick_file()
    if p is None:   # this desktop has none: the window uses its own
        return {"browser": True}
    return view_subject(file_subject(p)[0]) if p else {"cancelled": True}


def api_open_path(h, q):
    """Used by `omninstall open FILE` (it knows the token) and by double clicks on files."""
    p = Path(str(h.body().get("path", "")))
    if not p.exists():
        raise OmninstallError(f"No existe: {p}", f"Not found: {p}")
    return view_subject(file_subject(p.resolve())[0])


ENQUEUE = threading.Lock()


def enqueue(key, make):
    """One job per thing: asking twice for the same (a double click, two windows) follows the one already waiting or running."""
    with ENQUEUE:
        for j in list(QUEUE.jobs.values()):
            if j.state in ("queued", "running") and getattr(j, "key", None) == key:
                return j.view()
        job = make()
        job.key = key
        return QUEUE.add(job).view()


def api_install(h, q):
    d = h.body()
    sid, rid = str(d.get("subject", "")), str(d.get("route", ""))
    s = SUBJECTS.get(sid)
    if not s:
        raise OmninstallError("Esa ficha ha caducado: vuelve a buscarla.", "That card has expired: search for it again.")
    what = s.get("path") or tuple(s.get("refs") or ()) or s.get("text")
    return enqueue(("install", what, rid), lambda: install_job(s, rid, d))


def api_box(h, q):
    return enqueue("box", system.box_job)


def other_way(sid, card, rid, routes):
    """No Windows file ends in a dead end: if Wine fails with it, a real Windows opens it (or the window says what this PC lacks)."""
    vm = next((r for r in routes if r.id == "vm"), None)
    if card["family"] != "windows" or rid == "vm" or not vm:
        return None
    return {"subject": sid, "route": "vm", "why": vm.why, "danger": card["trust"]["level"] == "danger", "new": windows.vm_new()}


def install_job(s, rid, d):
    rs = routes_of(s)
    route = next((r for r in rs if r.id == rid), None)
    if not route:
        raise OmninstallError("Esa forma de instalar ya no está disponible.", "That way of installing is no longer available.")
    if route.why:
        raise OmninstallError.of(route.why)
    if s["kind"] == "file" and s["card"]["trust"]["level"] == "danger" and d.get("confirmed") is not True:
        raise OmninstallError("Este archivo hace cosas peligrosas: confírmalo antes de instalarlo.", "This file does dangerous things: confirm it before installing.")
    name = s["card"]["name"] if s["kind"] == "file" else s.get("name") or "app"
    job = Job(T(f"Instalar {name}", f"Install {name}"), route.build(d.get("options") or {}))
    if route.run:
        job.after.append(lambda: core.open_now(job))
    if s["kind"] == "file":
        c = s["card"]
        job.alt = other_way(d["subject"], c, rid, rs)
        text = (c.get("description") or "").strip()
        job.meta = {"version": c.get("version"), "publisher": c.get("publisher"),
                    "description": T(text[:300], text[:300]) if text else None}
    elif s.get("summary"):
        job.meta = {"description": s["summary"]}
    return job


def api_job(h, q, jid):
    j = QUEUE.jobs.get(jid)
    if not j:
        raise OmninstallError("Esa tarea ya no existe.", "That task no longer exists.")
    return j.view(int(q.get("from") or 0))


def api_jobs(h, q):
    return {"jobs": [{"id": j.id, "title": j.title, "state": j.state} for j in QUEUE.jobs.values()]}


def api_cancel(h, q, jid):
    j = QUEUE.jobs.get(jid)
    if j:
        j.cancel()
    return {"ok": True}


def api_apps(h, q):
    windows.adopt()
    with contextlib.suppress(OmninstallError, OSError):   # its box was tampered with: the list comes out all the same, and it can be removed from it
        adobe.menu()
    apps = sorted(Registry.all().values(), key=lambda e: e["name"].lower())
    ready = not apps or q.get("wait") == "1" or uninstaller.ready()
    known = {x["id"].split(":", 1)[1]: x for x in ((uninstaller.inventory() if q.get("wait") == "1" else uninstaller._cache["data"]) or {}).get("omninstall", [])} if apps else {}
    for e in apps:
        k = known.get(e["id"], {})
        e["version"], e["description"] = k.get("version") or e.get("version") or uninstaller.NO_VERSION, k.get("description")
        e.pop("env", None)
        e["can_open"] = bool(e.get("launch") or e.get("programs"))
        e["components"] = e["kind"] in ("windows", "office")
        e["icon_data"] = icon_data(e.get("icon"))
    return {"apps": apps, "ready": ready, "office_found": windows.old_office() and "win.office-adopted" not in Registry.all(), "components": windows.components() if any(e["components"] for e in apps) else {}}


def icon_data(path):
    """App icons travel inside the list (the page cannot read local files)."""
    import base64
    try:
        p = Path(path)
        if core.ICONS in p.parents and p.stat().st_size < 300_000:
            kind = {".png": "png", ".svg": "svg+xml", ".ico": "x-icon"}.get(p.suffix.lower())
            if kind:
                return f"data:image/{kind};base64," + base64.b64encode(p.read_bytes()).decode()
    except (OSError, TypeError):
        pass
    return None


def entry(d):
    e = Registry.all().get(str(d.get("id", "")))
    if not e:
        raise OmninstallError("Esa app ya no está en la lista.", "That app is no longer on the list.")
    return e


def api_app_open(h, q):
    d = h.body()
    e = entry(d)
    progs = e.get("programs") or [{"launch": e.get("launch")}]
    i = d.get("program")
    i = i if isinstance(i, int) else 0
    argv = progs[i if 0 <= i < len(progs) else 0]["launch"]
    if not argv:
        raise OmninstallError("Esta app se abre desde su propio programa.", "This app is opened from its own program.")
    if e.get("terminal"):
        argv = __import__("linux").terminal_argv(argv)
    core.launch(argv, e.get("env"))
    return {"ok": True}


def api_app_component(h, q):
    d = h.body()
    e = entry(d)
    key = str(d.get("key", ""))
    if key not in windows.components() or e["kind"] not in ("windows", "office"):
        raise OmninstallError("Componente no válido.", "Invalid component.")
    return enqueue(("component", e["id"], key), lambda: Job(T(f"Mejorar {e['name']}", f"Improve {e['name']}"), windows.component_steps(e, key)))


def api_inventory(h, q):
    return uninstaller.inventory(fresh=q.get("fresh") == "1")


def api_uninstall_preview(h, q):
    return uninstaller.preview(str(h.body().get("id", ""))[:300])


def api_uninstall_run(h, q):
    d = h.body()
    chosen = texts(d.get("leftovers"))
    name, steps = uninstaller.run(str(d.get("token", "")), chosen, d.get("orphans") is True, d.get("confirmed") is True)
    return QUEUE.add(Job(T(f"Desinstalar {name}", f"Uninstall {name}"), steps)).view()


def api_updates(h, q):
    return upkeep.updates()


def api_update_all(h, q):
    """The system, Flatpak and Snap; or, with «app», one of those that Omninstall brought."""
    app = str(h.body().get("app") or "")
    if app:
        return enqueue(("renew", app), lambda: upkeep.renew_job(app))
    return enqueue("update", lambda: Job(T("Poner el PC al día", "Bring the PC up to date"), upkeep.update_steps()))


def api_clean(h, q):
    return upkeep.scan()


def api_clean_run(h, q):
    d = h.body()
    ids, paths = texts(d.get("ids")), texts(d.get("paths"), 5000)
    return enqueue(("clean", tuple(ids), tuple(paths)), lambda: Job(T("Limpiar el PC", "Clean the PC"), upkeep.clean_steps(ids, paths)))


def api_drivers(h, q):
    return drivers.look(wait=q.get("wait") == "1", fresh=q.get("fresh") == "1")


def api_drivers_run(h, q):
    """check: ask the repositories again; update, install and firmware change the system: only what the list offers, and only after a yes."""
    d = h.body()
    what, ids = str(d.get("action", "")), texts(d.get("ids"))
    if what == "notify":
        drivers.notify(d.get("on") is True)
        return {"ok": True, "on": d.get("on") is True}
    make = {"check": (T("Buscar drivers nuevos", "Look for new drivers"), lambda: [*drivers.refresh(), drivers.again(drivers.told)]),
            "update": (T("Actualizar los drivers", "Update the drivers"), lambda: drivers.update_steps(ids)),
            "install": (T("Instalar un driver", "Install a driver"), lambda: drivers.install_steps(str(d.get("device", "")), str(d.get("package", "")))),
            "firmware": (T("Actualizar el firmware", "Update the firmware"), lambda: drivers.firmware_steps(ids))}.get(what)
    if not make:
        raise OmninstallError("Acción no válida.", "Invalid action.")
    if what != "check":
        if d.get("confirmed") is not True:
            raise OmninstallError("Confírmalo antes: esto cambia los drivers de tu PC.", "Confirm it first: this changes the drivers of your PC.")
        drivers.fetch()   # it may take a minute: not while the rest of the jobs wait
    return enqueue(("drivers", what, tuple(ids), str(d.get("device", "")), str(d.get("package", ""))), lambda: Job(make[0], make[1]()))


def api_diagnose(h, q):
    return diagnoser.diagnose(str(h.body().get("name", "")))


def api_ping(h, q):
    return {"ok": True, "busy": QUEUE.busy()}


API = {"GET /api/info": api_info, "POST /api/settings": api_settings, "POST /api/ticket": api_ticket, "GET /api/search": api_search, "GET /api/catalog": api_catalog, "GET /api/picks": api_picks, "POST /api/refs": api_open_refs,
       "GET /api/subject/:id": api_subject, "PUT /api/upload": api_upload, "POST /api/local": api_local, "POST /api/pick": api_pick, "POST /api/open": api_open_path,
       "POST /api/install": api_install, "POST /api/box": api_box, "GET /api/jobs": api_jobs, "GET /api/jobs/:id": api_job, "POST /api/jobs/:id/cancel": api_cancel, "GET /api/apps": api_apps,
       "POST /api/apps/open": api_app_open, "POST /api/apps/component": api_app_component, "GET /api/inventory": api_inventory,
       "POST /api/uninstall/preview": api_uninstall_preview, "POST /api/uninstall/run": api_uninstall_run,
       "GET /api/updates": api_updates, "POST /api/updates": api_update_all, "GET /api/clean": api_clean, "POST /api/clean": api_clean_run, "GET /api/drivers": api_drivers, "POST /api/drivers": api_drivers_run, "POST /api/diagnose": api_diagnose,
       "GET /api/ping": api_ping}


# --------------------------------------------------------------------------- start
def screen():
    return os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY")


def write_run(port):
    RUN.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(RUN, 0o700)
    f = RUN / "server.json"
    tmp = RUN / "server.json.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as w:
        json.dump({"port": port, "token": TOKEN, "pid": os.getpid(), "version": VERSION, "code": CODE, "screen": screen(), "xauthority": os.environ.get("XAUTHORITY")}, w)
    os.replace(tmp, f)
    return f


def idle_watch(srv):
    while True:
        time.sleep(30)
        if IDLE and time.monotonic() - LAST[0] > IDLE and not QUEUE.busy():
            srv.shutdown()
            return


def whose(client, server):
    """User id of the program at the other end, according to the kernel (None: it does not say)."""
    a, b = (f"{struct.unpack('=I', socket.inet_aton(ip))[0]:08X}:{port:04X}" for ip, port in (client[:2], server[:2]))
    for name in ("tcp", "tcp6"):   # tcp6: programs that reach 127.0.0.1 through an IPv6 socket
        try:
            with open("/proc/net/" + name, encoding="ascii") as f:
                for line in f:
                    c = line.split()
                    if c[1].endswith(a) and c[2].endswith(b):
                        return int(c[7])
        except OSError:
            continue
    return None


class Server(ThreadingHTTPServer):
    def verify_request(self, request, client_address):
        """Only you (or root): another user of this PC may see the window's ticket in the list of processes, and it is of no use."""
        who = whose(client_address, request.getsockname())
        return who in (os.getuid(), 0) or who is None and not os.path.exists("/proc/net/tcp")

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):   # the page closed or reloaded: nothing to report
            super().handle_error(request, client_address)


def make_server(port):
    for p in [port] + list(range(port + 1, port + 20)):
        try:
            return Server(("127.0.0.1", p), Handler)
        except OSError:
            continue
    raise SystemExit("Omninstall: no free port")


def main():
    if os.geteuid() == 0 and not os.environ.get("OMNINSTALL_ALLOW_ROOT"):
        raise SystemExit("Omninstall no se ejecuta como administrador: ábrelo con tu usuario (pedirá permiso solo cuando haga falta).\n"
                         "Omninstall does not run as root: open it as your user (it asks for permission only when needed).")
    for old in (CACHE / "uploads").glob("*"):   # our own copies of dropped files, after a day (anything else: «Cleaning»)
        if old.is_dir() and re.fullmatch(r"[0-9a-f]{12}", old.name) and time.time() - old.stat().st_mtime > 86400:
            shutil.rmtree(old, ignore_errors=True)
    if (DATA / "jail.py").exists():   # the menu opens Windows apps with it: up to date, like the rest
        windows.opener()
    srv = make_server(PORT)
    srv.daemon_threads = True
    run = write_run(srv.server_port)
    threading.Thread(target=idle_watch, args=(srv,), daemon=True).start()
    threading.Thread(target=uninstaller.inventory, daemon=True).start()   # the first search already knows what is installed
    print(f"Omninstall {VERSION} · http://127.0.0.1:{srv.server_port}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        try:
            if json.loads(run.read_text()).get("pid") == os.getpid():
                run.unlink()
        except (OSError, ValueError):
            pass


if __name__ == "__main__":
    main()
