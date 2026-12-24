# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""One search over every source: Omninstall's picks, your distro, Flathub, winget (Windows), F-Droid (Android), Homebrew (Mac) and,
when nothing for Linux was found, Snap, AppImage and Arch. And the whole catalogue of each system, page by page.

A result carries refs such as "flatpak:org.gimp.GIMP" or "winget:Notepad++.Notepad++"; the server rebuilds the routes from
the refs and never trusts anything else the page sends.
"""
import os
import re
from contextlib import closing
from pathlib import Path
from urllib.parse import quote, unquote, urlencode, urlparse
from concurrent.futures import ThreadPoolExecutor, TimeoutError as Late, wait

import adobe
import android
import apple
import catalog
import linux
import windows
import core
from catalog import winget_db
from core import (DOWNLOADS, T, OmninstallError, Route, Step, download, fetch, fetch_json, inspect_steps, file_slug, norm, slug, tr, which)
from system import ARCH, DEB_ARCH, VALID, dep, pm

C = {"internet": T("Internet", "Internet"), "media": T("Música y vídeo", "Music & video"), "graphics": T("Diseño y 3D", "Design & 3D"), "dev": T("Programación", "Development"),
     "office": T("Oficina", "Office"), "games": T("Juegos", "Games"), "tools": T("Utilidades", "Utilities"), "edu": T("Ciencia", "Science"),
     "windows": T("Windows en Linux", "Windows on Linux"), "android": T("Android en Linux", "Android on Linux"), "apple": T("Apple en Linux", "Apple on Linux")}

# name, category, flatpak id, native package, es, en
PICKS = [
    ("Firefox", "internet", "org.mozilla.firefox", "firefox", "Navegador libre y rápido que cuida tu privacidad.", "Free, fast browser that respects your privacy."),
    ("Brave", "internet", "com.brave.Browser", "", "Navegador que bloquea anuncios y rastreadores.", "Browser that blocks ads and trackers."),
    ("Google Chrome", "internet", "com.google.Chrome", "", "El navegador de Google.", "Google's browser."),
    ("Microsoft Edge", "internet", "com.microsoft.Edge", "", "El navegador de Microsoft.", "Microsoft's browser."),
    ("Tor Browser", "internet", "org.torproject.torbrowser-launcher", "torbrowser-launcher", "Navegación anónima por la red Tor.", "Anonymous browsing through the Tor network."),
    ("Telegram", "internet", "org.telegram.desktop", "telegram-desktop", "Mensajería rápida y en la nube.", "Fast cloud messaging."),
    ("Discord", "internet", "com.discordapp.Discord", "", "Voz, vídeo y chat con tus comunidades.", "Voice, video and chat with your communities."),
    ("Signal", "internet", "org.signal.Signal", "", "Mensajería cifrada de verdad.", "Truly encrypted messaging."),
    ("Zoom", "internet", "us.zoom.Zoom", "", "Videollamadas y reuniones.", "Video calls and meetings."),
    ("Thunderbird", "internet", "org.mozilla.Thunderbird", "thunderbird", "Correo, calendario y contactos.", "Email, calendar and contacts."),
    ("qBittorrent", "internet", "org.qbittorrent.qBittorrent", "qbittorrent", "Descargas torrent sin publicidad.", "Ad-free torrent downloads."),
    ("FileZilla", "internet", "org.filezillaproject.Filezilla", "filezilla", "Sube y baja archivos por FTP y SFTP.", "Upload and download files over FTP and SFTP."),
    ("LocalSend", "internet", "org.localsend.localsend_app", "", "Pasa archivos al móvil por la red de casa.", "Send files to your phone over your home network."),
    ("VLC", "media", "org.videolan.VLC", "vlc", "Reproduce cualquier vídeo o música.", "Plays any video or music."),
    ("Spotify", "media", "com.spotify.Client", "", "Música en streaming.", "Music streaming."),
    ("OBS Studio", "media", "com.obsproject.Studio", "obs-studio", "Graba la pantalla y emite en directo.", "Record your screen and stream live."),
    ("Audacity", "media", "org.audacityteam.Audacity", "audacity", "Graba y edita audio.", "Record and edit audio."),
    ("Kdenlive", "media", "org.kde.kdenlive", "kdenlive", "Editor de vídeo completo.", "Full video editor."),
    ("Shotcut", "media", "org.shotcut.Shotcut", "", "Editor de vídeo sencillo.", "Simple video editor."),
    ("HandBrake", "media", "fr.handbrake.ghb", "handbrake", "Convierte y comprime vídeos.", "Convert and compress videos."),
    ("Kodi", "media", "tv.kodi.Kodi", "kodi", "Centro multimedia para la tele.", "Media center for your TV."),
    ("GIMP", "graphics", "org.gimp.GIMP", "gimp", "Retoque fotográfico avanzado.", "Advanced photo editing."),
    ("Inkscape", "graphics", "org.inkscape.Inkscape", "inkscape", "Dibujo vectorial.", "Vector drawing."),
    ("Krita", "graphics", "org.kde.krita", "krita", "Pintura digital.", "Digital painting."),
    ("Blender", "graphics", "org.blender.Blender", "blender", "Modelado, animación y render 3D.", "3D modelling, animation and rendering."),
    ("darktable", "graphics", "org.darktable.Darktable", "darktable", "Revela fotos RAW.", "Develop RAW photos."),
    ("FreeCAD", "graphics", "org.freecad.FreeCAD", "freecad", "Diseño 3D para ingeniería.", "3D design for engineering."),
    ("Visual Studio Code", "dev", "com.visualstudio.code", "", "El editor de código de Microsoft.", "Microsoft's code editor."),
    ("VSCodium", "dev", "com.vscodium.codium", "", "VS Code sin telemetría.", "VS Code without telemetry."),
    ("PyCharm", "dev", "com.jetbrains.PyCharm-Community", "", "Entorno para Python.", "Python IDE."),
    ("Godot", "dev", "org.godotengine.Godot", "", "Motor para crear videojuegos.", "Game engine."),
    ("DBeaver", "dev", "io.dbeaver.DBeaverCommunity", "", "Gestor de bases de datos.", "Database manager."),
    ("Git", "dev", "", "git", "Control de versiones.", "Version control."),
    ("LibreOffice", "office", "org.libreoffice.LibreOffice", "libreoffice", "Suite de oficina libre, compatible con Word y Excel.", "Free office suite, compatible with Word and Excel."),
    ("ONLYOFFICE", "office", "org.onlyoffice.desktopeditors", "", "Oficina muy parecida a Microsoft Office.", "Office suite very similar to Microsoft Office."),
    ("Obsidian", "office", "md.obsidian.Obsidian", "", "Notas enlazadas en Markdown.", "Linked notes in Markdown."),
    ("Joplin", "office", "net.cozic.joplin_desktop", "", "Notas y tareas sincronizadas.", "Synced notes and to-dos."),
    ("Calibre", "office", "com.calibre_ebook.calibre", "calibre", "Biblioteca de libros electrónicos.", "E-book library."),
    ("Zotero", "office", "org.zotero.Zotero", "", "Organiza tus referencias.", "Organise your references."),
    ("RustDesk", "office", "com.rustdesk.RustDesk", "", "Escritorio remoto libre.", "Free remote desktop."),
    ("AnyDesk", "office", "com.anydesk.Anydesk", "", "Escritorio remoto.", "Remote desktop."),
    ("Steam", "games", "com.valvesoftware.Steam", "", "La tienda de juegos; con Proton juega a los de Windows.", "The game store; with Proton it plays Windows games."),
    ("Heroic", "games", "com.heroicgameslauncher.hgl", "", "Juegos de Epic, GOG y Amazon.", "Epic, GOG and Amazon games."),
    ("Lutris", "games", "net.lutris.Lutris", "lutris", "Todos tus juegos en un sitio.", "All your games in one place."),
    ("RetroArch", "games", "org.libretro.RetroArch", "", "Emulador de consolas clásicas.", "Classic console emulator."),
    ("Dolphin", "games", "org.DolphinEmu.dolphin-emu", "", "Emulador de GameCube y Wii.", "GameCube and Wii emulator."),
    ("PCSX2", "games", "net.pcsx2.PCSX2", "", "Emulador de PlayStation 2.", "PlayStation 2 emulator."),
    ("PPSSPP", "games", "org.ppsspp.PPSSPP", "", "Emulador de PSP.", "PSP emulator."),
    ("Prism Launcher", "games", "org.prismlauncher.PrismLauncher", "", "Minecraft con mods.", "Minecraft with mods."),
    ("Timeshift", "tools", "", "timeshift", "Copias del sistema para volver atrás.", "System snapshots to go back in time."),
    ("GParted", "tools", "", "gparted", "Gestiona las particiones del disco.", "Manage disk partitions."),
    ("Flatseal", "tools", "com.github.tchx84.Flatseal", "", "Permisos de las apps Flatpak.", "Permissions of Flatpak apps."),
    ("PeaZip", "tools", "io.github.peazip.PeaZip", "", "Abre ZIP, RAR, 7z y 200 formatos más.", "Opens ZIP, RAR, 7z and 200 more formats."),
    ("BleachBit", "tools", "org.bleachbit.BleachBit", "bleachbit", "Libera espacio y borra rastros.", "Free space and erase traces."),
    ("Mission Center", "tools", "io.missioncenter.MissionCenter", "", "Monitor del sistema, como el de Windows.", "System monitor, like Windows' one."),
    ("Stellarium", "edu", "org.stellarium.Stellarium", "stellarium", "Planetario en tu PC.", "Planetarium on your PC."),
    ("GeoGebra", "edu", "org.geogebra.GeoGebra", "", "Matemáticas interactivas.", "Interactive maths."),
    ("KiCad", "edu", "org.kicad.KiCad", "kicad", "Diseño de circuitos electrónicos.", "Electronic circuit design."),
    ("Arduino IDE", "edu", "cc.arduino.IDE2", "", "Programa placas Arduino.", "Program Arduino boards."),
]
# Windows, Android and Apple: special entries with their own routes
SPECIAL = [
    ("office", "Microsoft 365 (Office)", "windows", "📎", T("Word, Excel y PowerPoint de Microsoft en Linux.", "Microsoft Word, Excel and PowerPoint on Linux.")),
    ("adobe", adobe.NAME, "windows", "🎨", T("Photoshop, Illustrator, Premiere… con tu cuenta de Adobe.", "Photoshop, Illustrator, Premiere… with your Adobe account.")),
    ("windows", "Windows 11", "windows", "🪟", T("Un Windows completo en una ventana, para lo que no funcione de otra forma.", "A complete Windows in a window, for whatever does not work otherwise.")),
    ("bottles", "Bottles", "windows", "🍾", T("Gestor de programas y juegos de Windows.", "Manager for Windows programs and games.")),
    ("android", "APK Starter", "android", "🤖", T("Instala apps de Android como apps normales de Linux.", "Install Android apps as normal Linux apps.")),
    ("waydroid", "Android (Waydroid)", "android", "📱", T("Un Android entero con Google Play opcional.", "A whole Android, optionally with Google Play.")),
    ("aurora", "Aurora Store", "android", "🛍️", T("Las apps de Google Play sin cuenta de Google.", "Google Play apps without a Google account.")),
    ("macos", "macOS", "apple", "🍎", T("Un macOS completo dentro de Linux.", "A complete macOS inside Linux.")),
    ("impactor", "Impactor", "apple", "📲", T("Instala apps (.ipa) en tu iPhone desde Linux.", "Install apps (.ipa) on your iPhone from Linux.")),
]

# Websites people look for by name: their own window and their icon in the menu. Name, category, picture, address
WEBS = [
    ("WhatsApp", "internet", "💬", "https://web.whatsapp.com/"), ("Instagram", "internet", "📸", "https://www.instagram.com/"), ("Facebook", "internet", "👥", "https://www.facebook.com/"),
    ("Messenger", "internet", "💬", "https://www.facebook.com/messages/"), ("TikTok", "internet", "🎵", "https://www.tiktok.com/"), ("X", "internet", "✖️", "https://x.com/"),
    ("Gmail", "internet", "✉️", "https://mail.google.com/"), ("Outlook", "internet", "📧", "https://outlook.live.com/"), ("Google Meet", "internet", "🎥", "https://meet.google.com/"),
    ("Google Maps", "edu", "🗺️", "https://www.google.com/maps"), ("ChatGPT", "tools", "🤖", "https://chatgpt.com/"), ("Gemini", "tools", "✨", "https://gemini.google.com/"),
    ("YouTube", "media", "▶️", "https://www.youtube.com/"), ("YouTube Music", "media", "🎶", "https://music.youtube.com/"), ("Netflix", "media", "🍿", "https://www.netflix.com/"),
    ("Disney+", "media", "🏰", "https://www.disneyplus.com/"), ("Prime Video", "media", "🎬", "https://www.primevideo.com/"), ("HBO Max", "media", "🎞️", "https://www.hbomax.com/"),
    ("Twitch", "media", "🟣", "https://www.twitch.tv/"), ("Apple Music", "media", "🎵", "https://music.apple.com/"), ("Apple TV", "media", "📺", "https://tv.apple.com/"),
    ("Canva", "graphics", "🎨", "https://www.canva.com/"), ("Photopea", "graphics", "🖼️", "https://www.photopea.com/"), ("Google Docs", "office", "📝", "https://docs.google.com/"),
    ("Google Drive", "office", "🗂️", "https://drive.google.com/"), ("iCloud", "office", "☁️", "https://www.icloud.com/"), ("Notion", "office", "🗒️", "https://www.notion.so/"),
    ("Xbox Cloud Gaming", "games", "🎮", "https://www.xbox.com/play"), ("GeForce NOW", "games", "🎮", "https://play.geforcenow.com/"), ("Duolingo", "edu", "🦉", "https://www.duolingo.com/"),
]
WEBS = {slug(n).lower(): (n, c, e, u) for n, c, e, u in WEBS}


def flathub_icon(app_id):
    return f"https://dl.flathub.org/repo/appstream/x86_64/icons/128x128/{app_id}.png"


def host(url):
    return re.sub(r"^www\.", "", url.split("/")[2])


def picks(cat=None):
    res = [{"name": n, "cat": c, "summary": T(es, en), "icon": flathub_icon(f) if f else None, "emoji": "📦", "refs": [r for r in (f and "flatpak:" + f, p and "native:" + p) if r]}
           for n, c, f, p, es, en in PICKS]
    res += [{"name": n, "cat": c, "summary": s, "icon": None, "emoji": e, "refs": ["special:" + k]} for k, n, c, e, s in SPECIAL]
    res += [{"name": n, "cat": c, "summary": T(f"Su página oficial ({host(u)}), en una ventana propia.", f"Its official website ({host(u)}), in a window of its own."), "icon": None, "emoji": e, "refs": ["web:" + k]}
            for k, (n, c, e, u) in WEBS.items()]
    return [r for r in res if not cat or r["cat"] == cat]


# --------------------------------------------------------------------------- sources
def search_native(q):
    if pm().name in ("none", "nix", "emerge"):
        return []
    return [{"name": p, "summary": T(s, s), "refs": ["native:" + p], "source": pm().name} for p, s in pm().search(q, 25)]


def search_flathub(q):
    if ARCH not in ("x86_64", "aarch64"):
        return []
    d = fetch_json("https://flathub.org/api/v2/search", {"query": q, "filters": []}, max_age=3600, timeout=10)
    return [{"name": h["name"], "summary": T(h.get("summary") or "", h.get("summary") or ""), "icon": h.get("icon"), "refs": ["flatpak:" + h["app_id"]], "source": "flathub",
             "verified": h.get("verification_verified") in (True, "true", "True")}
            for h in d.get("hits", [])[:30] if VALID.match(h.get("app_id", "")) and ARCH in (h.get("arches") or [ARCH])]


def search_fdroid(q):
    d = fetch_json("https://search.f-droid.org/api/search_apps?q=" + re.sub(r"[^\w .+-]", "", q)[:60].replace(" ", "+"), max_age=3600, timeout=10)
    res = []
    for a in d.get("apps", [])[:20]:
        pkg = a.get("url", "").rstrip("/").rsplit("/", 1)[-1]
        if re.fullmatch(r"[A-Za-z][\w]*(\.[\w]+)+", pkg):
            res.append({"name": a.get("name") or pkg, "summary": T(a.get("summary") or "", a.get("summary") or ""), "icon": a.get("icon"), "refs": ["fdroid:" + pkg], "source": "fdroid"})
    return res


def search_winget(q, top=40):
    with closing(winget_db()) as db:
        like = "%" + q.replace("%", "").replace("_", "") + "%"
        rows = db.execute("SELECT id, name, moniker, latest_version FROM packages WHERE name LIKE ? OR id LIKE ? OR moniker LIKE ? LIMIT 200", (like, like, like)).fetchall()
    k = norm(q)
    rows.sort(key=lambda r: (norm(r[1]) != k and (r[2] or "") != q.lower(), not norm(r[1]).startswith(k), len(r[1])))
    return [{**card("windows", [i, n, m, v]), "moniker": m or ""} for i, n, m, v in rows[:top]]


def matches(rows, q, top):
    """The rows [id, name…] that are called that, in the order of their catalogue: the exact name, the ones that start with it and the rest."""
    k = norm(q)
    found = [r for r in rows if k and (k in norm(r[1]) or k in norm(r[0].rsplit("/", 1)[-1]))]   # «owner/project»: its owner is not its name
    return sorted(found, key=lambda r: (norm(r[1]) != k and norm(r[0]) != k, not norm(r[1]).startswith(k)))[:top]


def search_cask(q, top=40):
    return [card("apple", r) for r in matches(catalog.rows("apple"), q, top)]


def search_appimage(q):
    return [{"name": r[1], "summary": T(r[2], r[2]), "icon": r[3] and "https://appimage.github.io/database/" + r[3], "refs": ["github:" + r[0]], "source": "appimage"} for r in matches(catalog.rows("appimage"), q, 10)]


def search_snap(q):
    """Only from makers that Canonical has checked: anybody can publish there."""
    if not which("snap"):
        return []
    d = fetch_json("https://api.snapcraft.io/v2/snaps/find?" + urlencode({"q": q, "fields": "title,summary,publisher,media,confinement"}), headers={"Snap-Device-Series": "16", "Snap-Device-Architecture": DEB_ARCH}, max_age=3600, timeout=10)
    res = []
    for r in d.get("results", []):
        s = r.get("snap", {})
        if linux.SNAP.fullmatch(r.get("name", "")) and r.get("revision", {}).get("confinement", s.get("confinement")) == "strict" and s.get("publisher", {}).get("validation") in ("verified", "starred"):
            icon = next((m.get("url") for m in s.get("media") or [] if m.get("type") == "icon"), None)
            res.append({"name": s.get("title") or r["name"], "summary": T(s.get("summary") or "", s.get("summary") or ""), "icon": icon, "refs": ["snap:" + r["name"]], "source": "snap", "verified": True})
    return res[:15]


def search_arch(q):
    """What only Arch has: it works in a container of its own, on any distro."""
    if ARCH != "x86_64" or pm().name == "pacman":
        return []
    d = fetch_json("https://archlinux.org/packages/search/json/?" + urlencode({"q": q}), max_age=3600, timeout=10)
    found = {r["pkgname"]: r for r in d.get("results", []) if r.get("repo") in ("core", "extra", "multilib") and VALID.match(r.get("pkgname", ""))}
    k = norm(q)
    best = sorted((n for n in found if k in norm(n)), key=lambda n: (norm(n) != k, not norm(n).startswith(k), len(n)))
    return [{"name": n, "summary": T(found[n].get("pkgdesc") or "", found[n].get("pkgdesc") or ""), "refs": ["arch:" + n], "source": "arch"} for n in best[:10]]


SOURCES = {"native": search_native, "flathub": search_flathub, "winget": search_winget, "fdroid": search_fdroid}
MORE = {"snap": search_snap, "appimage": search_appimage, "arch": search_arch, "cask": search_cask}   # asked only when nothing for Linux is called that
OF = {"linux": ("native", "flathub", "snap", "appimage", "arch"), "windows": ("winget",), "android": ("fdroid",), "apple": ("cask",)}
FOREIGN = {"winget": 1, "appimage": 1, "fdroid": 2, "cask": 3}   # made for another system, or nobody has looked at it: behind the rest


def ask(names, q, seconds):
    """(what they find, which ones failed): all at once, and `seconds` for all of them together."""
    found, errors, all_ = [], [], {**SOURCES, **MORE}
    ex = ThreadPoolExecutor(len(names) or 1)
    futures = {s: ex.submit(all_[s], q) for s in names}
    wait(futures.values(), timeout=seconds)
    ex.shutdown(wait=False)              # a slow one ends on its own: the answer does not wait for it
    for s, f in futures.items():
        try:
            found += f.result(timeout=0)
        except Exception as e:   # one source down must not hide the others
            late = isinstance(e, (Late, TimeoutError)) or not str(e)
            errors.append({"source": s, "error": getattr(e, "text", None) or (T("Tarda demasiado en contestar.", "It takes too long to answer.") if late else T(str(e), str(e)))})
    return found, errors


def search(q, sources=None, system=None):
    """system: only what is for linux, windows, android or apple."""
    if system and system not in OF:
        raise OmninstallError("Categoría desconocida.", "Unknown category.")
    q = q.strip()[:80]
    if len(q) < 2:
        return {"results": picks(), "errors": []}
    k = norm(q)   # «++» leaves nothing, and nothing is in every name
    said = lambda p: "" if p["refs"][0].startswith("web:") else norm(" ".join((p["summary"]["es"], p["summary"]["en"], tr(p["summary"]))))   # all the websites say the same
    of = lambda p: p["cat"] if p["cat"] in OF else "linux"
    found = [dict(p, source="omninstall") for p in picks() if k and (k in norm(p["name"]) or k in said(p)) and system in (None, of(p))]
    chosen = [s for s in (sources or OF.get(system) or SOURCES) if s in SOURCES or s in MORE]
    errors, late = [], [] if sources or system not in (None, "linux") else [s for s in MORE if s in OF.get(system, MORE)]
    more, errors = ask([s for s in chosen if s not in late], q, 25)
    if system in ("windows", "apple"):
        more = [paired(system, r) for r in more]
    found += more
    if late and not any(r["source"] not in FOREIGN and norm(r["name"]).startswith(k) for r in found):
        more, bad = ask(late, q, 15)
        found, errors = found + more, errors + bad
    # One card per app: the same program from several sources gets several routes
    merged, by = [], {}
    for r in found:
        src = r["source"]
        keys = {norm(r["name"])} | ({r["moniker"]} if r.get("moniker") else set())
        keys |= {norm(x.split(":", 1)[1]) for x in r["refs"] if x.startswith("native:")}
        keys |= {norm(x.rsplit(".", 1)[-1]) for x in r["refs"] if x.startswith("flatpak:")}
        keys.discard("")
        hit = next((by[x] for x in keys if x in by and (src == "fdroid") == ("fdroid" in by[x]["sources"])   # Android apps get their own cards
                    and not (r["refs"][0].startswith("native:") and by[x]["refs"][0].startswith("web:"))), None)   # Debian's «notion» arranges windows: it is not the website
        if hit:
            hit["refs"] += [x for x in r["refs"] if x not in hit["refs"]]
            hit["icon"] = hit.get("icon") or r.get("icon")
            hit["verified"] = hit.get("verified") or r.get("verified")
            if src not in hit["sources"]:
                hit["sources"].append(src)
            continue
        hit = dict(r, sources=["flathub", src] if r.get("also") else [src])
        merged.append(hit)
        for x in keys:
            if x not in by or src != "fdroid":
                by.setdefault(x, hit)
    def rank(r):
        only = set(r["sources"])
        kind = min(FOREIGN.get(x, 0) for x in only)
        word = re.search(r"(?:^|[\W_])" + re.escape(q.lower()), r["name"].lower())   # «office» finds «Microsoft 365 (Office)»
        own = "omninstall" in only   # «photoshop» and «excel» are names in both languages of what Omninstall says of its own
        named = own and q.lower() in set.intersection(*({w.lower() for w in re.findall(r"\b[A-Z]\w+", r["summary"][x])} for x in ("es", "en")))
        near = 0 if own and word else 1 if named else 2 if word else 3 if own else 4
        return (r["name"].lower() != q.lower(), norm(r["name"]) != k, near, kind, r.get("moniker") != q.lower(), len(r["name"]))
    merged.sort(key=rank)
    return {"results": [{**r, "refs": r["refs"][:REFS]} for r in merged[:60]], "errors": errors}


# --------------------------------------------------------------------------- the whole catalogue of each system
REFS = 6    # ways of getting one app that a card may carry
PAGE = 48   # cards


def card(system, r):
    """A row of digest.py as a card of the store."""
    if system == "linux":
        return {"name": r[1], "summary": T(r[2], r[2]), "icon": r[3] or flathub_icon(r[0]), "refs": ["flatpak:" + r[0]], "source": "flathub", "verified": r[5]}
    if system == "android":
        return {"name": r[1], "summary": T(r[2], r[3]), "icon": r[4] and "https://f-droid.org/repo/" + r[4], "refs": ["fdroid:" + r[0]], "source": "fdroid"}
    if system == "windows":
        return {"name": r[1], "summary": T(f"Programa de Windows · {r[0]} · v{r[3]}", f"Windows program · {r[0]} · v{r[3]}"), "refs": ["winget:" + r[0]], "source": "winget"}
    return {"name": r[1], "summary": T(r[2], r[2]), "refs": ["cask:" + r[0]], "source": "cask", "moniker": r[0], "site": r[4]}


def paired(system, c):
    """A Windows or Mac app that also exists for Linux carries both, and that one goes first. Or its website, when that is all there is."""
    web = slug(c["name"]).lower()
    if web in WEBS:
        c.update(refs=["web:" + web, *c["refs"]], emoji=WEBS[web][2])
    for t in catalog.twins(system, c["refs"][0].partition(":")[2], c["name"], c.get("site", "")):
        c.update(refs=["flatpak:" + t[0], *c["refs"]], also=True, icon=t[3] or flathub_icon(t[0]))
    return c


def browse(system, cat="", page=1):
    """One page of everything there is for that system, the most used first."""
    if system not in OF or cat and (cat in OF or cat not in C):
        raise OmninstallError("Categoría desconocida.", "Unknown category.")
    at = {"linux": 4, "windows": 4, "android": 5, "apple": 3}[system]
    rows = [r for r in catalog.rows(system) if (not cat or cat in r[at]) and (system != "linux" or ARCH in r[6])]
    pages = max(1, -(-len(rows) // PAGE))
    page = min(max(1, page), pages)
    res = [card(system, r) for r in rows[(page - 1) * PAGE:page * PAGE]]
    if system in ("windows", "apple"):
        res = [paired(system, c) for c in res]
    for c in res:
        c["sources"] = ["flathub", c["source"]] if c.get("also") else [c["source"]]
    own = picks(system) if page == 1 and not cat and system != "linux" else []
    res = [c for c in res if c["name"] not in {o["name"] for o in own}]   # Aurora Store is also in F-Droid
    return {"results": own + res, "total": len(rows), "pages": pages, "page": page, "categories": {k: v for k, v in C.items() if k not in OF}}


# --------------------------------------------------------------------------- winget: download the official installer and verify it
def yaml_installers(text):
    """The small part of a winget manifest Omninstall needs, without a YAML library."""
    top, items, cur, nest = {}, [], None, None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        ind = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        m = re.match(r"^(- )?([A-Za-z0-9]+):\s*(.*)$", line)
        if line.startswith("- ") and ind == 0 and m and m[1]:
            cur, nest = {}, None
            items.append(cur)
        elif ind == 0:   # back at the top after a list of something else (NestedInstallerFiles…)
            cur = None
        if not m:
            continue
        key, val = m[2], m[3].strip().strip("'\"")
        if cur is None:
            if ind == 0:
                top[key], nest = val, key if not val else None
            elif nest:
                top[f"{nest}.{key}"] = val
            continue
        if ind <= 2 or m[1]:
            cur[key], nest = val, key if not val else None
        elif nest:
            cur[f"{nest}.{key}"] = val
    for i in items:
        for k, v in top.items():
            i.setdefault(k, v)
    return items


def winget_pick(items):
    order = ["x64", "neutral", "x86"] if ARCH == "x86_64" else ["arm64", "x64", "x86", "neutral"]
    good = ("nullsoft", "inno", "exe", "msi", "wix", "burn", "zip", "portable")
    best = None
    for i in items:
        t = i.get("InstallerType", "").lower()
        nested = i.get("NestedInstallerType", "").lower()
        if t not in good or i.get("Architecture") not in order or not i.get("InstallerSha256") or not i.get("InstallerUrl", "").startswith("https://"):
            continue
        score = (order.index(i["Architecture"]), {"user": 0}.get(i.get("Scope", ""), 1), good.index(t), nested == "msix")
        if best is None or score < best[0]:
            best = (score, i)
    return best and best[1]


def winget_about(url):
    """Maker and description from the catalogue, for the uninstaller's list (Registry keeps job.meta). Text only, never run."""
    job = getattr(core.CURRENT, "job", None)
    try:
        text = fetch(url, max_age=86400, limit=200_000).decode("utf-8", "replace")
    except (OmninstallError, OSError, ValueError):
        return
    def field(key):   # one line, or a «>»/«|» block of indented lines
        m = re.search(rf"(?m)^{key}:[ \t]*(.*)\n?((?:[ \t]+.*(?:\n|$))*)", text)
        if not m:
            return ""
        v = " ".join(x.strip() for x in m[2].splitlines()) if m[1].strip() in (">", "|", ">-", "|-", "") else m[1]
        return re.sub(r"[\x00-\x1f]", " ", v).strip().strip("'\"")[:300]
    about, maker = field("ShortDescription"), field("Publisher")
    if job is not None:
        job.meta.update({k: v for k, v in (("description", T(about, about) if about else None), ("publisher", maker)) if v})


def winget_steps(wid, name):
    def go(ctx):
        with closing(winget_db()) as db:
            row = db.execute("SELECT name, latest_version FROM packages WHERE id = ?", (wid,)).fetchone()
        if not row:
            raise OmninstallError("Ese programa ya no está en el catálogo de Windows.", "That program is no longer in the Windows catalogue.")
        core.came_from("winget:" + wid, row[1], "winget")
        parts = wid.split(".")
        url = f"https://raw.githubusercontent.com/microsoft/winget-pkgs/master/manifests/{parts[0][0].lower()}/{'/'.join(quote(p) for p in parts)}/{quote(row[1])}/{quote(wid)}.installer.yaml"
        inst = winget_pick(yaml_installers(fetch(url, max_age=86400).decode("utf-8", "replace")))
        if not inst:
            raise OmninstallError("Este programa solo se distribuye en un formato de la Microsoft Store: usa «Windows de verdad».", "This program is only offered in a Microsoft Store format: use «Real Windows».")
        fname = file_slug(inst["InstallerUrl"].split("?")[0].rsplit("/", 1)[-1], "setup.exe")
        if not re.search(r"\.(exe|msi|zip)$", fname, re.I):
            fname += ".zip" if inst["InstallerType"].lower() in ("zip", "portable") and inst["InstallerType"].lower() == "zip" else ".msi" if inst["InstallerType"].lower() in ("msi", "wix") else ".exe"
        winget_about(url.replace(".installer.yaml", ".locale.en-US.yaml"))
        f = download(ctx, inst["InstallerUrl"], DOWNLOADS / slug(wid) / fname, inst["InstallerSha256"])
        silent = inst.get("InstallerSwitches.Silent") or inst.get("InstallerSwitches.SilentWithProgress")
        args = windows.win_args(silent) if silent and len(silent) < 200 else None
        trusted = {"level": "verified", "text": T("Descargado de la web del fabricante y comprobado con la huella del catálogo oficial de Microsoft (winget).",
                                                  "Downloaded from the maker's website and checked against the fingerprint in Microsoft's official catalogue (winget).")}
        inspect_steps(ctx, f, lambda card: windows.exe_steps({**card, "name": name or row[0], "version": row[1]}, args=args)[1:] if card["kind"] in ("exe", "msi")
                      else windows.exe_steps({**card, "kind": "winzip", "name": name or row[0], "version": row[1]})[1:], trusted)
    return [Step(T("Preparar el motor de Windows", "Prepare the Windows engine"), fn=windows.get_engine), Step(T("Descargar el instalador oficial y comprobar su huella", "Download the official installer and check its fingerprint"), fn=go)]


# --------------------------------------------------------------------------- Homebrew: the official download of a Mac app
def cask_steps(token, name, route):
    """Homebrew says where its maker publishes it and its fingerprint; it gets into macOS (or Darling) as a file of yours would."""
    def go(ctx):
        d = fetch_json(f"https://formulae.brew.sh/api/cask/{token}.json", timeout=20)
        core.came_from("cask:" + token, d.get("version"), route)
        other = d.get("variations") or {}
        d.update(next((other[k] for k in INTEL if k in other), {}))   # the version for Intel, when there are two
        url, digest = str(d.get("url") or ""), str(d.get("sha256") or "")
        chips = {x.get("type") for x in (d.get("depends_on") or {}).get("arch") or []}
        if chips == {"arm"} or not url.startswith("https://"):
            raise OmninstallError("Esa app es solo para los Mac con procesador de Apple: aquí no puede funcionar.", "That app is only for Macs with Apple's own processor: it cannot work here.")
        sure = bool(re.fullmatch(r"[0-9a-f]{64}", digest))
        f = download(ctx, url, DOWNLOADS / f"mac.{slug(token)}" / file_slug(unquote(urlparse(url).path.rsplit("/", 1)[-1]), token), digest if sure else None)
        if not re.search(r"\.(dmg|pkg|zip|tar\.\w+|tgz|tbz|gz|xz|bz2|7z)$", f.name, re.I):   # «…/download/latest»: macOS goes by the ending
            with open(f, "rb") as h:
                head = h.read(4)
            f = f.rename(f.with_name(f.name + (".zip" if head[:2] == b"PK" else ".pkg" if head == b"xar!" else ".dmg")))
        trusted = {"level": "verified", "text": T("Descargado de la web del fabricante y comprobado con la huella del catálogo de Homebrew.", "Downloaded from the maker's website and checked against the fingerprint in Homebrew's catalogue.")} if sure else \
                  {"level": "store", "text": T("Descargado de la web del fabricante que indica Homebrew. Su huella no está publicada.", "Downloaded from the maker's website, as Homebrew gives it. Its fingerprint is not published.")}

        def make(c):
            c = {**c, "name": name or c["name"], "version": str(d.get("version") or "").split(",")[0]}
            if route == "macvm":
                return apple.mac_vm_route(c).build({})
            if c["kind"] not in ("dmg", "macpkg"):
                raise OmninstallError("Darling no puede con este formato: usa «macOS completo».", "Darling cannot handle this format: use «Complete macOS».")
            return apple.darling_steps(c)
        inspect_steps(ctx, f, make, trusted)
    return [Step(T("Descargar la app de Mac de la web de su fabricante", "Download the Mac app from its maker's website"), fn=go)]


INTEL = ("sequoia", "sonoma", "ventura", "monterey", "big_sur")   # Homebrew's names of macOS on Intel, from the one that Omninstall sets up down
FDROID_KEY = "37D2C98789D8311948394E3E41E7044E1DBA2E89"   # «F-Droid <admin@f-droid.org>»: f-droid.org/docs/Release_Channels_and_Signing_Keys


def fdroid_verify(ctx, apk, asc):
    """F-Droid signs every APK (.apk.asc) with its key: gpg checks it in a throwaway keyring. No valid signature, no install."""
    import subprocess
    import tempfile
    gpg = which("gpg")
    if not gpg:
        raise OmninstallError("Falta «gpg» (paquete gnupg) para comprobar la firma de F-Droid.", "«gpg» (package gnupg) is needed to check F-Droid's signature.")
    key = fetch(f"https://keys.openpgp.org/vks/v1/by-fingerprint/{FDROID_KEY}", max_age=30 * 86400, limit=200_000)
    with tempfile.TemporaryDirectory() as home:
        os.chmod(home, 0o700)
        (Path(home) / "key.asc").write_bytes(key)
        (Path(home) / "apk.asc").write_bytes(asc)
        run = lambda *a: subprocess.run([gpg, "--batch", "--no-tty", "--homedir", home, *a], capture_output=True, text=True, timeout=60).stdout
        run("--import", str(Path(home) / "key.asc"))
        out = run("--status-fd", "1", "--verify", str(Path(home) / "apk.asc"), str(apk))
        subprocess.run(["gpgconf", "--homedir", home, "--kill", "all"], capture_output=True, check=False)
    if not re.search(rf"^\[GNUPG:\] VALIDSIG .* {FDROID_KEY}$", out, re.M):   # the last field is the primary key
        raise OmninstallError("La firma de F-Droid no coincide con la app descargada: no se instala.", "F-Droid's signature does not match the downloaded app: it is not installed.")
    ctx.log(f"✓ {tr(T('Firma de F-Droid', 'F-Droid signature'))} · {FDROID_KEY[-16:]}")


def fdroid_code(pkg, code, abi):
    """That same version made for this processor: F-Droid builds one APK for each and suggests the last (x86_64), useless on an ARM PC."""
    try:
        page = fetch(f"https://f-droid.org/en/packages/{pkg}/", max_age=3600).decode("utf-8", "replace")
    except OmninstallError:
        return code
    rows = [(v, int(c), re.findall(r'package-nativecode">([\w-]+)<', rest))
            for v, c, rest in re.findall(r"<b>Version ([^<]+)</b> \((\d+)\)(.*?)(?=package-version-header|\Z)", page, re.S)]
    mine = next((r for r in rows if r[1] == code), None)
    if not mine or not mine[2] or abi in mine[2]:   # not there, or it works on any processor
        return code
    return next((c for v, c, abis in rows if v == mine[0] and abi in abis), code)


def fdroid_steps(pkg, name, route="starter"):
    def go(ctx):
        d = fetch_json(f"https://f-droid.org/api/v1/packages/{pkg}", timeout=15)
        core.came_from("fdroid:" + pkg, d["suggestedVersionCode"], route)
        code = fdroid_code(pkg, d["suggestedVersionCode"], "arm64-v8a" if ARCH == "aarch64" or route == "lunaria" else "x86_64")   # Lunaria runs ARM code
        url = f"https://f-droid.org/repo/{pkg}_{code}.apk"
        f = download(ctx, url, DOWNLOADS / f"{pkg}_{code}.apk")
        fdroid_verify(ctx, f, fetch(url + ".asc", limit=100_000))
        trusted = {"level": "verified", "text": T("De F-Droid, comprobada con la firma de F-Droid.", "From F-Droid, checked against F-Droid's signature.")}
        pick = {"starter": android.starter_steps, "lunaria": android.lunaria_steps, "waydroid": android.waydroid_steps}[route]
        inspect_steps(ctx, f, lambda card: pick({**card, "name": name or card["name"]}), trusted)
    return [Step(T("Descargar la app de F-Droid", "Download the app from F-Droid"), fn=go)]


# --------------------------------------------------------------------------- refs -> routes
def special_routes(key):
    if key == "office":
        return windows.office_routes()
    if key == "adobe":
        return adobe.routes()
    if key == "windows":
        return [windows.vm_route(None)]
    if key == "bottles":
        return [linux.flatpak_route(windows.BOTTLES, "Bottles")]
    if key == "android":
        return [Route("starter", T("Instalar APK Starter", "Install APK Starter"), T("Después, abre o arrastra aquí cualquier .apk.", "Then open or drop any .apk here."), "best",
                      lambda o: [*linux.flatpak_ready(), Step(T("Instalar APK Starter", "Install APK Starter"), fn=lambda ctx: android.starter_steps({"extra": {}, "name": "", "path": "", "version": ""})[1].fn(ctx))])]
    if key == "waydroid":
        return [Route("waydroid", T("Instalar Android completo", "Install complete Android"), T("Con Android entero en una ventana.", "With a whole Android in a window."), "good",
                      lambda o: android.waydroid_steps({"name": "Android", "path": ""})[:-1], android.waydroid_why())]
    if key == "aurora":
        return [Route("starter", T("Instalar Aurora Store", "Install Aurora Store"), T("Desde F-Droid, comprobada.", "From F-Droid, verified."), "best", lambda o: fdroid_steps("com.aurora.store", "Aurora Store"))]
    if key == "macos":
        return [apple.mac_vm_route(None)]
    if key == "impactor":
        return [linux.flatpak_route("dev.khcrysalis.PlumeImpactor", "Impactor")]
    raise OmninstallError("Entrada desconocida.", "Unknown entry.")


MENU = {"internet": "Network;", "media": "AudioVideo;", "graphics": "Graphics;", "office": "Office;", "games": "Game;", "tools": "Utility;", "edu": "Education;"}


def github(repo, alone=True):
    """The files that a project publishes. With other ways of getting the app, only the ones for Linux, and the project being gone is no error."""
    import links
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", repo) or repo.split("/")[1].strip(".") == "":
        raise OmninstallError("Referencia no válida.", "Invalid reference.")
    try:
        routes = links.github_routes(repo)[1]
    except OmninstallError:
        if alone:
            raise
        return []
    return routes if alone else [r for r in routes if r.family == "linux" and r.id != "build"][:1]


HERE = ("flatpak:", "native:", "snap:")   # made for this Linux


def routes_for(refs, name=""):
    res, alt = [], any(r.startswith(HERE) for r in refs)
    for ref in refs[:REFS]:
        kind, _, val = ref.partition(":")
        if not VALID.match(val):
            raise OmninstallError("Referencia no válida.", "Invalid reference.")
        if kind == "flatpak":
            res.append(linux.flatpak_route(val, name))
        elif kind == "native":
            val = dep(val, "firefox-esr") if val == "firefox" else val   # Debian only has the long-support one
            res.append(linux.native_route(val, name, "best" if not any(r.startswith("flatpak:") for r in refs) else "good"))
        elif kind == "winget":
            many = f" · {val}" if sum(r.startswith("winget:") for r in refs) > 1 else ""   # several programs of the same name: which one is this?
            res.append(Route("winget", T("Versión de Windows, con un clic" + many, "Windows version, one click" + many),
                             T("Omninstall baja el instalador oficial, comprueba su huella y lo instala en un Windows propio.", "Omninstall downloads the official installer, checks its fingerprint and installs it in a Windows of its own."),
                             "manual" if alt else "best", lambda o, v=val: winget_steps(v, name), windows.why_no_wine()))
        elif kind == "fdroid":
            for rid in ("starter", "lunaria", "waydroid"):
                base = next(r for r in android.routes({"extra": {}, "file": "", "name": name, "path": "", "kind": "apk"}) if r.id == rid)
                res.append(Route(rid, base.title, base.note, base.level, lambda o, v=val, r=rid: fdroid_steps(v, name, r), base.why))
        elif kind == "cask":
            if not re.fullmatch(r"[a-z0-9][a-z0-9.+-]*", val):
                raise OmninstallError("Referencia no válida.", "Invalid reference.")
            blank = {"extra": {}, "file": "", "name": name, "path": "", "kind": "dmg", "version": ""}
            res += [Route(r.id, r.title, r.note, "manual" if alt else r.level, lambda o, v=val, i=r.id: cask_steps(v, name, i), r.why) for r in apple.routes(blank) if r.id in ("macvm", "darling")]
        elif kind == "snap":
            res.append(linux.snap_route(val, name or val, "good" if len(refs) > 1 else "best"))
        elif kind == "arch":
            res.append(linux.arch_route(val, name, "manual" if alt else "good"))
        elif kind == "github":
            res += github(val, alone=len(refs) == 1)
        elif kind == "web" and val in WEBS:
            title, cat, _emoji, url = WEBS[val]
            res.append(Route("web", T("Abrirla como una app", "Open it as an app"), T("Su página oficial, con su ventana propia y su icono en el menú. Pesa casi nada.", "Its official website, with its own window and menu icon. It takes almost no space."), "best",
                             lambda o, v=val, n=title, u=url, c=cat: windows.web_app("web." + v, n, u, MENU[c])))
        elif kind == "special":
            res += special_routes(val)
    order = {"best": 0, "good": 1, "experimental": 2, "manual": 3}
    seen = {}
    for r in res:   # the id is what the page sends back: with two alike, choosing the second would install the first
        n = seen[r.id] = seen.get(r.id, 0) + 1
        r.id += f"-{n}" if n > 1 else ""
    res.sort(key=lambda r: (r.why is not None, order[r.level]))
    return res


# --------------------------------------------------------------------------- newer versions of what came from here (core.came_from)
def again(source, name):
    """The same way of installing it, with the version of today. None if its author no longer publishes it like that."""
    rs = routes_for([source["ref"]], name)
    return next((r for r in rs if source["route"] == (getattr(r, "source", None) or (0, 0, r.id))[2] and not r.why), None)


def latest(source, name):
    """(mark, version) of what its source gives today: the mark says if it is another one."""
    kind, _, val = source["ref"].partition(":")
    if kind == "winget":
        with closing(winget_db()) as db:
            row = db.execute("SELECT latest_version FROM packages WHERE id = ?", (val,)).fetchone()
        return row and (row[0], row[0])
    if kind == "fdroid":
        d = fetch_json(f"https://f-droid.org/api/v1/packages/{val}", max_age=3600)
        code = d["suggestedVersionCode"]
        return str(code), next((p["versionName"] for p in d["packages"] if p["versionCode"] == code), str(code))
    if kind == "cask":
        v = str(fetch_json(f"https://formulae.brew.sh/api/cask/{val}.json", max_age=3600)["version"])
        return v, v.split(",")[0]
    if source["ref"] == "special:adobe":
        tag = windows.release(adobe.REPO)[0]
    else:
        way = again(source, name)
        tag = way and way.source[1]
    return tag and (tag, tag.lstrip("vV"))
