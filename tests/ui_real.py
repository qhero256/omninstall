# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Omninstall's interface in the real engine of its window (WebKitGTK), off screen: it never touches your mouse or your screen.

    ui = UI(url); ui.js("go('clean')"); ui.wait("…"); ui.shot("x.png"); ui.errors()
    ui = own_window(url)     # the same, with the real backend/window.py
Used by tests/test_omninstall.py (TestInterfaz), which is skipped where there is no WebKitGTK or no screen.
"""
import gc
import io
import json
import os
import runpy
import sys
import time
import unittest.mock
from pathlib import Path

os.environ["WEBKIT_DISABLE_DMABUF_RENDERER"] = "1"
import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
try:
    gi.require_version("WebKit2", "4.1")
except ValueError:
    gi.require_version("WebKit2", "4.0")
from gi.repository import GdkPixbuf, GLib, Gtk, WebKit2  # noqa: E402

gc.disable()   # Python frees cycles in whatever thread it is in, and WebKit aborts if a window dies outside the main one: close() does it

WATCH = """window.__errors = [];
addEventListener("error", (e) => __errors.push(String(e.message || "error") + " @" + e.lineno));
addEventListener("unhandledrejection", (e) => __errors.push("unhandled: " + (e.reason?.message || e.reason)));
addEventListener("securitypolicyviolation", (e) => __errors.push("csp: " + e.violatedDirective + " " + e.blockedURI));"""

PATIENCE = 4   # a busy PC (another heavy program at work) is slow, not wrong: only a test that fails takes longer


class UI:
    def __init__(self, url, size=(1240, 820)):
        mgr = WebKit2.UserContentManager()
        mgr.add_script(WebKit2.UserScript.new(WATCH, WebKit2.UserContentInjectedFrames.TOP_FRAME, WebKit2.UserScriptInjectionTime.START, None, None))
        self.view = WebKit2.WebView(user_content_manager=mgr, web_context=WebKit2.WebContext.new_ephemeral())   # leaves nothing on the disk
        self.win = Gtk.OffscreenWindow()
        self.win.set_default_size(*size)
        self.view.set_size_request(*size)
        self.win.add(self.view)
        self.win.show_all()
        self.died = []   # why the engine left the page empty, if it did
        self.view.connect("web-process-terminated", lambda _v, why: self.died.append(why.value_nick))
        self.view.connect("load-failed", lambda _v, _ev, uri, e: self.died.append(f"{uri.partition('#')[0]}: {e.message}"))
        self.view.load_uri(url)

    def resize(self, *size):
        self.view.set_size_request(*size)
        self.win.resize(*size)
        if not self.wait(f"innerWidth === {size[0]}", 10):
            raise TimeoutError(size)

    def spin(self, done, timeout):
        end = time.time() + timeout
        ctx = GLib.MainContext.default()
        while not done() and time.time() < end:
            if not ctx.iteration(False):
                time.sleep(0.005)
        return done()

    def sleep(self, s):
        self.spin(lambda: False, s)

    def js(self, code, timeout=20):
        """The value of an expression (through JSON)."""
        out = []

        def ready(view, res):
            try:
                out.append((view.evaluate_javascript_finish(res).to_string(), None))
            except GLib.Error as e:
                out.append((None, e.message))
        self.view.evaluate_javascript(f"JSON.stringify((() => {{ const r = ({code}); return r instanceof Promise || r === undefined ? null : r; }})())", -1, None, None, None, ready)
        if not self.spin(lambda: out, timeout * PATIENCE):
            raise TimeoutError(code)
        if out[0][1]:
            raise RuntimeError(f"{out[0][1]}: {code}")
        return json.loads(out[0][0])

    def wait(self, code, timeout=20):
        end = time.time() + timeout * PATIENCE
        while time.time() < end:
            try:
                if self.js(f"!!({code})"):
                    return True
            except RuntimeError:
                pass   # the page is still loading
            self.sleep(0.05)
        return False

    def shot(self, path):
        out = []
        self.view.get_snapshot(WebKit2.SnapshotRegion.VISIBLE, WebKit2.SnapshotOptions.NONE, None, lambda v, r: out.append(v.get_snapshot_finish(r)))
        self.spin(lambda: out, 20 * PATIENCE)
        out[0].write_to_png(str(path))

    def seen(self):
        """What there is on a page that should have something else: the reason to give when a test fails."""
        try:
            page = self.js("[document.readyState, typeof start, LANG, $('app').hidden, $('locked').hidden, window.__errors, document.body.innerText.trim().slice(0, 200)]", 3)
        except (RuntimeError, TimeoutError) as e:
            page = f"{type(e).__name__}: {e}"[:200]
        return f"engine: {self.died or 'alive'}, page: {page}"

    def errors(self):
        """What failed, and what a person would read as a failure: a «null» in the middle of the page."""
        return self.js("""[...window.__errors, ...(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), bad = [];
            while (w.nextNode()) if (/^(null|undefined|NaN)+$|\\[object /.test(w.currentNode.data)) bad.push("text: " + w.currentNode.data);
            return bad; })()]""")

    def colours(self, path):
        """How many different colours the page has drawn: an empty window has one."""
        self.shot(path)
        data = GdkPixbuf.Pixbuf.new_from_file(str(path)).get_pixels()
        return len({data[i:i + 3] for i in range(0, len(data) - 4, 4 * 997)})

    def close(self):
        self.win.destroy()
        self.__dict__.clear()
        gc.collect()


def own_window(url):
    """Run the real backend/window.py, only that its window is off screen and its main loop is ours."""
    file = Path(__file__).resolve().parent.parent / "backend/window.py"

    class Off(Gtk.OffscreenWindow):   # a class, not a function: GTK's own code asks isinstance(x, Gtk.Window)
        def __init__(self, **_):
            super().__init__()
    with unittest.mock.patch.object(Gtk, "Window", Off), unittest.mock.patch.object(Gtk, "main", lambda: None), \
            unittest.mock.patch.object(Gtk, "main_quit", lambda *_: None), unittest.mock.patch.object(sys, "argv", [str(file)]), \
            unittest.mock.patch.object(sys, "stdin", io.StringIO(url + "\n")):
        g = runpy.run_path(str(file))
    ui = UI.__new__(UI)
    ui.view, ui.win = g["view"], g["win"]
    ui.view.set_size_request(1240, 820)
    return ui
