# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""The official catalogues made small: 82 MB of F-Droid or 20 MB of Homebrew become the names, summaries and kinds that the store shows.

It runs as a process of its own (python3 -I digest.py android < file), with a limit of memory: what comes from outside is read
away from the server, and the memory it takes goes with it. Standard library only, and nothing of Omninstall.
"""
import io
import json
import re
import resource
import sqlite3
import sys
import zipfile
import zlib

LIMIT = 250_000_000   # bytes a catalogue may take once unpacked

# Words of a catalogue (winget's tags, F-Droid's categories, Homebrew's descriptions) -> the categories of the store
WORDS = {
    "internet": "browser web-browser webbrowser email mail e-mail chat messaging messenger messages vpn torrent bittorrent ftp sftp download downloader downloads remote-desktop rss social internet voip "
                "connectivity network p2p conferencing meeting meetings video-conferencing podcast-client forum news",
    "media": "audio music video videos player podcast podcasts streaming media multimedia recorder recording dj subtitle subtitles sound mp3 karaoke radio tv movies screencast mixer synthesizer daw midi",
    "graphics": "graphics graphic image images photo photos photography design drawing draw paint painting 3d cad icon icons animation illustration screenshot screenshots font fonts color colour gallery camera wallpaper vector",
    "dev": "developer-tools developer development develop programming coding ide code git database sql compiler sdk api docker kubernetes java jdk python rust golang javascript nodejs debugger terminal shell cli hex json",
    "office": "office document documents pdf notes note note-taking spreadsheet calendar task tasks todo to-do markdown writing word-processor presentation accounting finance productivity ebook ebooks e-book reading invoice "
              "scanner mind-map planner bookkeeping latex",
    "games": "game games gaming emulator emulators minecraft steam puzzle chess retro-gaming mods",
    "tools": "utility utilities system backup file-manager archive archiver compression zip clipboard cleaner uninstaller disk partition usb monitoring monitor security password passwords password-manager encryption keyboard "
             "antivirus hardware launcher automation recovery menu clock timer window-manager sync weather calculator navigation",
    "edu": "education educational science math mathematics astronomy learning language-learning chemistry physics biology statistics gis map maps dictionary translation genealogy geometry flashcards electronics simulation",
}
WORDS = {k: set(v.split()) for k, v in WORDS.items()}

# What most people look for first (winget and F-Droid do not say what is most used). A name that is no longer in the catalogue is skipped.
WINDOWS = """Google.Chrome Notepad++.Notepad++ RARLab.WinRAR 7zip.7zip VideoLAN.VLC Adobe.Acrobat.Reader.64-bit Spotify.Spotify Discord.Discord Zoom.Zoom Microsoft.Teams Valve.Steam EpicGames.EpicGamesLauncher
Mozilla.Firefox Microsoft.Edge Brave.Brave Opera.Opera Piriform.CCleaner.Slim Rufus.Rufus IrfanSkiljan.IrfanView dotPDN.PaintDotNet ByteDance.CapCut Wondershare.Filmora AnyDesk.AnyDesk TeamViewer.TeamViewer
Telegram.TelegramDesktop Rakuten.Viber Microsoft.VisualStudioCode Foxit.FoxitReader Tonec.InternetDownloadManager qBittorrent.qBittorrent OBSProject.OBSStudio Audacity.Audacity HandBrake.HandBrake GOG.Galaxy
ElectronicArts.EADesktop Ubisoft.Connect Blizzard.BattleNet RockstarGames.Launcher Nvidia.GeForceNow Daum.PotPlayer GOMLab.GOMPlayer AIMP.AIMP PeterPawlowski.foobar2000 Winamp.Winamp AtomixProductions.VirtualDJ
FlorianHeidenreich.Mp3tag NCHSoftware.WavePad Cockos.REAPER Apple.iTunes FastStone.Viewer XnSoft.XnViewMP Skillbrains.Lightshot ShareX.ShareX Greenshot.Greenshot GIMP.GIMP Inkscape.Inkscape KDE.Krita BlenderFoundation.Blender
Trimble.SketchUp.2026 Autodesk.Fusion Figma.Figma Canva.Canva TheDocumentFoundation.LibreOffice SumatraPDF.SumatraPDF calibre.calibre Amazon.Kindle Notion.Notion Obsidian.Obsidian SlackTechnologies.Slack PuTTY.PuTTY WinSCP.WinSCP
Git.Git voidtools.Everything WinDirStat.WinDirStat JAMSoftware.TreeSize.Free CPUID.CPU-Z CPUID.HWMonitor TechPowerUp.GPU-Z CrystalDewWorld.CrystalDiskInfo REALiX.HWiNFO Piriform.Speccy Piriform.Recuva EZBSystems.UltraISO
Rainmeter.Rainmeter Anki.Anki GeoGebra.Classic Plex.Plex TeraTermProject.teraterm5""".split()
ANDROID = """org.schabi.newpipe com.aurora.store org.videolan.vlc org.mozilla.fennec_fdroid net.thunderbird.android app.organicmaps net.osmand.plus org.kde.kdeconnect_tp org.localsend.localsend_app de.danoeh.antennapod
com.github.libretube org.jellyfin.mobile org.xbmc.kodi is.xyz.mpv com.nextcloud.client com.kunzisoft.keepass.libre com.beemdevelopment.aegis com.ichi2.anki org.wikipedia com.duckduckgo.mobile.android com.nononsenseapps.feeder
io.element.android.x im.vector.app com.keylesspalace.tusky org.joinmastodon.android org.fossify.gallery org.fossify.filemanager me.zhanghai.android.files org.breezyweather org.tasks com.termux org.briarproject.briar.android
eu.siacs.conversations ch.protonvpn.android net.mullvad.mullvadvpn com.shatteredpixel.shatteredpixeldungeon com.unciv.app io.anuke.mindustry net.minetest.minetest org.supertuxkart.stk com.retroarch org.krita""".split()


def kinds(*texts, extra=()):
    """The categories of the store that these words belong to."""
    said = {w for t in texts for w in re.findall(r"[a-z0-9][a-z0-9-]*", str(t).lower())}
    said |= {w for t in extra for w in (str(t).lower(), str(t).lower().replace(" ", "-"))}
    return [k for k, v in WORDS.items() if v & said]


def text(x, size):
    return re.sub(r"[\x00-\x20]+", " ", x).strip()[:size] if isinstance(x, str) else ""


def first(order, rows, key):
    """The rows with the well known ones in front, in their order."""
    place = {x: i for i, x in enumerate(order)}
    return sorted(rows, key=lambda r: (place.get(r[0], len(place)), key(r)))


def windows(path):
    """[id, name, moniker, version, categories]: the well known, the ones with a short name of their own and the rest, from A to Z."""
    from pathlib import Path
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    tags = {}
    for pkg, tag in db.execute("SELECT m.package, t.tag FROM tags2_map m JOIN tags2 t ON t.rowid = m.tag"):
        tags.setdefault(pkg, []).append(tag)
    by = {}   # the same program in 100 languages (Firefox) or in two channels is one card: the shortest id is the main one
    for rowid, wid, name, moniker, version in db.execute("SELECT rowid, id, name, moniker, latest_version FROM packages"):
        plain = re.sub(r"\s*\((?:[a-z]{2,3}(?:-[A-Za-z]{2,4})?|x64|x86|(?:32|64)-bit)\)", "", name).strip() or name
        row = [wid, text(plain, 90), moniker or "", version, kinds(extra=tags.get(rowid, []))]
        old = by.get(plain.lower())
        if not old or (wid not in WINDOWS, len(wid), wid) < (old[0] not in WINDOWS, len(old[0]), old[0]):
            by[plain.lower()] = row
    return first(WINDOWS, by.values(), lambda r: (not r[2], not r[1][:1].isalnum(), r[1].lower()))


def android(raw):
    """[package, name, summary in Spanish, in English, icon, categories]: the well known and then what was updated last."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open("index-v1.json") as f:
        body = f.read(LIMIT + 1)
    if len(body) > LIMIT:
        raise ValueError("too large")
    rows = []
    for a in json.loads(body)["apps"]:
        pkg, said = a.get("packageName") or "", a.get("localized") or {}
        if not re.fullmatch(r"[A-Za-z]\w*(\.\w+)+", pkg, re.A):
            continue
        en = said.get("en-US") or said.get("en-GB") or said.get("en") or next(iter(said.values()), {})
        es = next((v for k, v in sorted(said.items()) if k.split("-")[0].split("_")[0] == "es" and v.get("summary")), en)
        own, plain = en.get("icon"), a.get("icon")
        where = next((k for k, v in said.items() if v is en), "en-US")
        icon = f"{pkg}/{where}/{own}" if own and re.fullmatch(r"[\w.=-]+", own) else f"icons-640/{plain}" if plain and re.fullmatch(r"[\w.=-]+", plain) else ""
        summary = text(a.get("summary") or en.get("summary"), 160)
        rows.append([pkg, text(a.get("name") or en.get("name"), 90) or pkg, text(es.get("summary"), 160) or summary, summary, icon, kinds(*(a.get("categories") or [])), a.get("lastUpdated") or 0])
    return [r[:-1] for r in first(ANDROID, rows, lambda r: -r[-1])]


NEWEST = 15   # the macOS that Omninstall sets up: apps that ask for a later one do not open there
INTEL = ("sequoia", "sonoma", "ventura", "monterey", "big_sur")   # Homebrew's names of macOS on Intel, from the one that Omninstall sets up down


def apple(raw):
    """[token, name, description, categories, website]: apps with a window (or an installer), the most installed first. The first line is how much each one is installed."""
    count, _, casks = raw.partition(b"\n")
    used = {x["cask"]: int(str(x["count"]).replace(",", "")) for x in json.loads(count)["items"]}
    rows = []
    for c in json.loads(casks):
        token, parts = c.get("token") or "", {k for a in c.get("artifacts") or [] for k in a}
        if (not re.fullmatch(r"[a-z0-9][a-z0-9.+@-]*", token) or "@" in token or token.startswith("font-") or c.get("disabled") or c.get("deprecated")
                or not str(c.get("url")).startswith("https://") or not parts & {"app", "pkg", "suite", "installer"}):
            continue
        chips = {x.get("type") for x in (c.get("depends_on") or {}).get("arch") or [] if isinstance(x, dict)}
        if chips == {"arm"} and not any(k in (c.get("variations") or {}) for k in INTEL):
            continue   # only for Macs with Apple's own processor
        needs = ((c.get("depends_on") or {}).get("macos") or {}).get(">=") or ["0"]
        if str(needs[0]).split(".")[0].isdigit() and int(str(needs[0]).split(".")[0]) > NEWEST:
            continue
        name, desc = text((c.get("name") or [token])[0], 90), text(c.get("desc"), 160)
        rows.append([token, name, desc, kinds(desc, token), text(c.get("homepage"), 200)])
    return sorted(rows, key=lambda r: (-used.get(r[0], 0), r[1].lower()))


# Flathub's own categories -> the ones of the store
FLATHUB = {"network": "internet", "audiovideo": "media", "graphics": "graphics", "development": "dev", "office": "office", "game": "games", "utility": "tools", "system": "tools", "education": "edu", "science": "edu"}


def linux(raw):
    """[app id, name, summary, icon, categories, verified, processors]: Flathub's pages as they come, the most installed first."""
    rows, seen = [], set()
    for page in json.loads(raw):
        for a in page["hits"]:
            app = a.get("app_id") or ""
            if app in seen or not re.fullmatch(r"[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+){2,}", app):
                continue
            seen.add(app)
            icon = a.get("icon") or ""
            cats = {FLATHUB.get(str(c).lower()) for c in ([a.get("main_categories")] if isinstance(a.get("main_categories"), str) else a.get("main_categories") or [])} - {None}
            rows.append([app, text(a.get("name"), 90) or app, text(a.get("summary"), 160), icon if icon.startswith("https://") else "", sorted(cats),
                         str(a.get("verification_verified")).lower() == "true", [x for x in a.get("arches") or [] if isinstance(x, str)]])
    return rows


def appimage(raw):
    """[owner/repo, name, description, icon, categories] of the apps whose files are on GitHub: those have a fingerprint."""
    rows = []
    for a in json.loads(raw)["items"]:
        repo = next((x.get("url") for x in a.get("links") or [] if x.get("type") == "GitHub"), None) or ""
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}", repo):
            continue
        icon = next((x for x in a.get("icons") or [] if isinstance(x, str) and re.fullmatch(r"[\w./ -]+", x) and ".." not in x), "")
        said = re.sub(r"<[^>]*>", " ", a.get("description") or "")
        rows.append([repo, text(a.get("name"), 90).replace("_", " ").strip(" -") or repo.split("/")[1], text(said, 160), icon.replace(" ", "%20"), kinds(said, *(a.get("categories") or []))])
    return rows


def unpacked(raw):
    """Homebrew's comes in gzip: 2 MB instead of 20."""
    if raw[:2] != b"\x1f\x8b":
        return raw
    d = zlib.decompressobj(31)
    body = d.decompress(raw, LIMIT)
    if d.unconsumed_tail:
        raise ValueError("too large")
    return body


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
    what = sys.argv[1]
    if what == "windows":
        found = windows(sys.argv[2])
    elif what == "apple":
        head, _, body = sys.stdin.buffer.read().partition(b"\n")
        found = apple(head + b"\n" + unpacked(body))
    else:
        found = {"android": android, "appimage": appimage, "linux": linux}[what](sys.stdin.buffer.read())
    print(json.dumps(found, separators=(",", ":")))
