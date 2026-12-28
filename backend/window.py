#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Omninstall's own window (WebKitGTK). If it is not available, bin/omninstall opens a browser in app mode instead."""
import json
import os
import subprocess
import sys
from pathlib import Path

# WebKitGTK 2.4x draws through DMA-BUF, which fails with some drivers (NVIDIA 470, virtual machines): the window stays
# empty. The classic way works everywhere; set the variable to 0 to try the new one.
os.environ.setdefault("WEBKIT_DISABLE_DMABUF_RENDERER", "1")

from gi import require_version  # noqa: E402

try:
    require_version("Gtk", "3.0")
    require_version("WebKit2", "4.1")
except ValueError:
    require_version("Gtk", "3.0")
    require_version("WebKit2", "4.0")
from gi.repository import Gdk, Gtk, WebKit2  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import CACHE, DATA  # noqa: E402

URL, ICON = sys.stdin.readline().strip(), (sys.argv[1] if len(sys.argv) > 1 else None)   # not in argv: every process can read it there
LOCAL = URL.split("#")[0].rstrip("/")


def external(uri):
    subprocess.Popen(["xdg-open", uri], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def policy(view, decision, kind):
    if kind in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION, WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
        uri = decision.get_navigation_action().get_request().get_uri()
        if not uri.startswith(LOCAL + "/") and uri != LOCAL or kind == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
            decision.ignore()
            external(uri)
            return True
    return False


win = Gtk.Window(title="Omninstall")
win.set_wmclass("omninstall", "Omninstall")
try:   # never bigger than the screen without its panels
    area = Gdk.Display.get_default().get_monitor(0).get_workarea()
    room = (area.width - 20, area.height - 50) if area.width > 0 and area.height > 0 else (1240, 820)
except AttributeError:
    room = (1240, 820)
win.set_default_size(min(1240, room[0]), min(820, room[1]))
if ICON:
    try:
        win.set_icon_from_file(ICON)
    except Exception:   # an icon is not worth failing for
        pass
settings = WebKit2.Settings(enable_developer_extras=False, enable_write_console_messages_to_stdout=False, javascript_can_open_windows_automatically=False)
# What the engine keeps (language, theme, cached icons) goes in Omninstall's own folders, so it leaves with Omninstall; by default it
# would go to ~/.local/share/window.py, which nobody would ever remove.
store = WebKit2.WebsiteDataManager(base_data_directory=str(DATA / "window"), base_cache_directory=str(CACHE / "window"))
mgr = WebKit2.UserContentManager()
view = WebKit2.WebView(user_content_manager=mgr, web_context=WebKit2.WebContext.new_with_website_data_manager(store), settings=settings)
dark = Gdk.RGBA()
dark.parse("#0b100e")
view.set_background_color(dark)   # no white flash while it loads
crashes = []


def crashed(view, _why):
    """The engine's page process died (a driver, low memory): draw the page again instead of leaving an empty window."""
    crashes.append(1)
    if len(crashes) <= 3:
        view.reload()


def pick(_mgr, _message):
    """The system's file chooser, as a child of this window: one opened by the server came out behind it."""
    ask = Gtk.FileChooserNative(title="Omninstall", transient_for=win, modal=True, action=Gtk.FileChooserAction.OPEN)
    path = ask.get_filename() if ask.run() == Gtk.ResponseType.ACCEPT else None
    ask.destroy()
    view.run_javascript(f"picked({json.dumps(path or '')})", None, None)   # evaluate_javascript is not in the oldest WebKitGTK


mgr.connect("script-message-received::pick", pick)
mgr.register_script_message_handler("pick")
view.connect("web-process-terminated", crashed)
view.connect("decide-policy", policy)
win.add(view)
win.connect("destroy", Gtk.main_quit)
view.load_uri(URL)
win.show_all()
if os.environ.get("OMNINSTALL_READY", "").isdigit():   # tells bin/omninstall that there is a window, so it does not open a browser instead
    with os.fdopen(int(os.environ.pop("OMNINSTALL_READY")), "wb") as ready:
        ready.write(b"1")
Gtk.main()
