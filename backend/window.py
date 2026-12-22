#!/usr/bin/env python3
"""Omnis' own window (WebKitGTK). If it is not available, bin/omnis opens a browser in app mode instead."""
import os
import subprocess
import sys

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
from gi.repository import Gtk, WebKit2  # noqa: E402

URL, ICON = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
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


win = Gtk.Window(title="Omnis")
win.set_wmclass("omnis", "Omnis")
win.set_default_size(1240, 820)
if ICON:
    try:
        win.set_icon_from_file(ICON)
    except Exception:   # an icon is not worth failing for
        pass
settings = WebKit2.Settings(enable_developer_extras=False, enable_write_console_messages_to_stdout=False, javascript_can_open_windows_automatically=False)
view = WebKit2.WebView(settings=settings)
view.connect("decide-policy", policy)
win.add(view)
win.connect("destroy", Gtk.main_quit)
view.load_uri(URL)
win.show_all()
Gtk.main()
