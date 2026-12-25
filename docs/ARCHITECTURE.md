# Architecture (Omninstall 2.0)

🇬🇧 **English** · 🇪🇸 [Español](ARCHITECTURE.es.md)

Omninstall is a local web app: a Python server (standard library only, Python 3.8+) and a page in `ui/` shown in a
WebKitGTK window (`backend/window.py`) or, without WebKit, in a browser in app mode. The page never builds commands:
it asks the server for **subjects** (what you are looking at) and their **routes** (ways to install it), and starts a
route by id.

```
bin/omninstall ──► server.py (127.0.0.1:52520…52539) ──► routes ──► Job queue ──► your system
   │              │  token + one-time ticket             │          │
   └─ window.py ◄─┘  ui/index.html · app.js · style.css  │          └─► installed.json (registry)
                                                         └─ inspector.py reads files as data
```

## Code map

| File | What it does |
|---|---|
| `bin/omninstall` | Entry point: opens the window (starting the server if needed) and the CLI (`install`, `search`, `list`, `remove`, `update`, `clean`, `drivers`, `doctor`, `setup`, `serve`). |
| `backend/server.py` | HTTP server: security checks, subjects, uploads, the API below. |
| `backend/i18n.py` | The 12 languages: which one the system speaks, and the texts of the server and the terminal in it. |
| `backend/core.py` | Paths, texts (`T("es", "en")`), HTTPS downloads with SHA-256, `Step`/`Job`/`Queue`, root via `as_root` (one `pkexec`), the registry, safe removal (`ours`), menu entries, `Route`. |
| `backend/system.py` | The distro: `os-release`, the package manager (`PM`: apt, dnf, yum, zypper, pacman, apk, xbps, eopkg, emerge, rpm-ostree, transactional-update, nix), RAM, KVM, session, free space, and the graphics card a game would use with its Vulkan (`graphics`). |
| `backend/jail.py` | The box (bubblewrap) for what is not trusted: Windows programs, build scripts, 7-Zip. Every launcher of a Windows program goes through it (`run`, `open`); without a working box it refuses (`Closed`). |
| `backend/formats.py` | Readers that never execute anything: ar/deb, rpm, Arch, cpio, tar (gz/xz/bz2/zst), zip, 7z, ELF (`elf_info`, `elf_needed`), PE (arch, .NET, installer type, version, icon), `.lnk`, Android binary XML, ISO 9660 labels, MSIX/APPX manifests and bundles (`msix_info`, `msix_pick`). Safe extraction; 7-Zip always inside a bubblewrap jail (`jail`: read-only system, no network, writes only to its destination). |
| `backend/inspector.py` | `inspect(path)`: kind, family (`linux`, `windows`, `android`, `apple`, `system` for whole operating systems), name, version, arch, publisher, icon, SHA-256, warnings (dangerous lines of `.sh`, `.bat`, `.ps1`, `.reg`) and the *six questions*. |
| `backend/linux.py` | Linux routes: native package, Flatpak, portable apps (unpack, wrapper, menu, icon), AppImage, distrobox containers, scripts, fonts, Java, building from source, removal. |
| `backend/windows.py` | Portable Wine (Kron4ek), one prefix per app, silent installers, components (winetricks), Microsoft Office (winecx + ODT), Bottles, Windows in a VM (dockur, also from your own ISO), MSIX/APPX, Windows scripts, `.reg`/`.msp` patches, MS-DOS (DOSBox Staging), operating-system images (GNOME Boxes, QEMU), web apps. |
| `backend/adobe.py` | Photoshop and the other Adobe programs: what this PC lacks (AVX2, Vulkan 1.3), LinDobe with its permissions cut down, the official installer and a menu entry for each program Creative Cloud installs. Its opener (`OPEN`) never closes a program that is already open to show another document. |
| `backend/directx.py` | DirectX for the games: which DXVK (8 to 11) the graphics card and the Wine can run, and whether vkd3d-proton (12) fits. Fixed versions with their SHA-256; the DLLs are copied from inside the box. |
| `backend/android.py` | APK Starter, Lunaria, Waydroid (split APKs in one `pm` session), `.aab` through bundletool. |
| `backend/apple.py` | Lunaria (`.ipa`), Impactor, Darling, macOS in a VM. |
| `backend/store.py` | Search in the distro, Flathub, winget, F-Droid and Homebrew (then Snap, AppImage and Arch), merged and ranked; curated picks; the catalogue page by page; winget, F-Droid and Mac installs. |
| `backend/catalog.py` | The whole catalogue of each system, downloaded once a week, and the same app made for Linux (`twin`). |
| `backend/digest.py` | Makes those catalogues small in a process of its own (`python3 -I`, limited memory). |
| `backend/links.py` | Pasted text → subject: GitHub repos and releases (asset scoring), PPAs, Flathub, F-Droid, Google Play, Snapcraft, direct files, websites. |
| `backend/upkeep.py` | Updates (system, Flatpak, Snap, and what Omninstall brought: `source` in the registry says from where) and cleaning (leftover configs, orphans, caches, Flatpak data, thumbnails). |
| `backend/drivers.py` | The drivers: `devices()` reads each device and its driver from `/sys`, `modinfo` and udev; `news()` asks the package manager, `ubuntu-drivers` and `fwupd` in the background; `look()` joins both and `judge()` gives each device its state. Nothing is «up to date» without fresh lists. `update_steps`, `install_steps` and `firmware_steps` make the jobs. |
| `drivers/` | The drivers of Windows (a `.cmd` that is also PowerShell 5.1) and macOS (JavaScript for Automation): one file each, on their own, without the server or the rest of the app. |
| `backend/diagnoser.py` | "Where did this program come from?" for any distro and installer. |
| `backend/uninstaller.py` | The uninstaller: `inventory()` (what Omninstall installed + what was already on the PC: packages with a menu entry, Flatpak, Snap, Wine programs from `system.reg`, Steam games, loose menu entries and AppImages, each with name, version, description and size), `preview(id)` (package-manager simulation, essential packages refused, leftovers that no other installed app shares), `run(token, keys)` (uninstall, then the ticked leftovers to the freedesktop Trash) and `mark()` (which search results are already installed). |
| `ui/` | `index.html`, `app.js` (DOM built with `textContent` only), `style.css` (light/dark), `lang/` (one file per language, except Spanish and English). |
| `tests/test_omninstall.py` | Security, extraction, formats, core, store, simulated distros, Python 3.8 compatibility. |
| `tests/ui_real.py` | The real interface in the real engine (WebKitGTK), drawn off screen: `UI(url, size)` runs JavaScript, takes screenshots and collects errors; `own_window(url)` runs the actual `backend/window.py`. Used by `TestInterfaz`. |
| `tests/drivers_linux.py` · `drivers_windows.ps1` · `drivers_mac.sh` | The list of drivers against the system's own tools (`lspci`, `Get-PnpDevice`, `ioreg`), device by device. GitHub runs them on real systems (`.github/workflows/drivers.yml`). |
| `tests/windows_real.py` · `windows_inside.ps1` | Windows programs, installers and discs opened for real: in Wine, in a real Windows and, on request, in a whole Windows set up there (`.github/workflows/windows.yml`). Only on GitHub: they install and remove for real. |
| `tests/adobe_real.py` | Adobe's official installer through Omninstall up to “Sign in”, and removing it afterwards with nothing left (`.github/workflows/adobe.yml`, when it changes or on request). Only on GitHub. |
| `tests/games_real.py` · `directx.cpp` | Every DirectX that Omninstall can choose draws a triangle in 64 and 32 bits, and one old game and two new ones are installed, opened, looked at and removed (`.github/workflows/games.yml`). Only on GitHub. |
| `tests/distros.py` | Real distros without VMs: official images (layers checked by SHA-256) in bubblewrap as fake root; detect, install `jq` and uninstall it. |

## A subject and its routes

1. The page sends a file (`PUT /api/upload` or `POST /api/local` when the file is already on disk), a link or text
   (`GET /api/search?q=`), or a store result (`POST /api/refs`).
2. The server stores a **subject** in memory (`SUBJECTS`: `file`, `refs` or `link`) and returns its id, its card and its
   routes. Each route has an id, a level (`best`, `good`, `experimental`, `manual`), a note, and `why` when it cannot
   work on this PC. In Pro mode it also shows the exact commands.
3. `POST /api/install {subject, route}` rebuilds the routes on the server, picks the one with that id and queues a
   **Job** with its steps. A step is a command (`argv`), several root commands (`root=[…]`, one `pkexec`) or a Python
   function. One job runs at a time; temporary downloads are deleted after each job. A card marked *danger* needs
   `confirmed: true`; a file downloaded from a link is never installed by itself when it is dangerous
   (`core.inspect_steps`), and automatic choices (`links.automatic`) never take a route that sets up a whole system (`links.MACHINES`).
4. The page polls `GET /api/jobs/:id` for progress, the step list and the log. When the job ends, the app is in the
   registry (`installed.json`) with exactly the paths Omninstall created and how to remove it.
   A route with `run` (what needs no installation) opens the program at the end (`core.open_now`). A Windows file that took
   another route carries in `alt` the way that is left: the same file in a real Windows, or why it is not possible
   (`server.other_way`).
   Flatpak runtimes that came with it are noted in `flatpak-runtimes.json` and leave with the last app that uses them.

## API

All calls need `Host: 127.0.0.1:<port>`, no foreign `Origin`, and the header `X-Omninstall-Token` (except `/api/hello`,
which exchanges a one-time ticket for the token).

| Method and path | Use |
|---|---|
| `POST /api/ticket` → `POST /api/hello` | One-time ticket (60 s) for a new window → session token |
| `GET /api/info` · `GET /api/ping` | What Omninstall sees on this PC · keep-alive and busy state |
| `GET /api/search?q=[&os=]` · `GET /api/picks?cat=` | Search every store, or one system's, or resolve a link · curated apps |
| `GET /api/catalog?os=&cat=&page=` | The whole catalogue of `linux`, `windows`, `android` or `apple` |
| `POST /api/refs` · `GET /api/subject/:id` | Subject from store references · a subject again |
| `PUT /api/upload?name=` · `POST /api/local` · `POST /api/pick` | Dropped file (streamed) · find it on disk · native file chooser |
| `POST /api/install` · `GET /api/jobs` · `GET /api/jobs/:id` · `POST /api/jobs/:id/cancel` | Run a route · follow jobs |
| `GET /api/apps` · `POST /api/apps/open` · `POST /api/apps/component` | My apps (with version and description) |
| `GET /api/inventory` · `POST /api/uninstall/preview` · `POST /api/uninstall/run` | Uninstaller: the two lists; what removing an app does (returns a one-use token); removing it with the leftovers the user ticked (keys of that preview, never paths) |
| `GET/POST /api/updates` · `GET/POST /api/clean` | Up to date (`POST` with `app`: only that one) · Cleaning |
| `GET /api/drivers[?wait=1][&fresh=1]` · `POST /api/drivers` | The list (without `wait`, at once: what is new comes later) · `check`, `update`, `install`, `firmware` or `notify`; what changes the PC needs `confirmed: true` |
| `POST /api/diagnose` | Diagnosis (its «remove» button opens the uninstaller's preview) |
| `POST /api/open` | A file on disk as a subject (used by `omninstall FILE` and *Open with*) |
| `POST /api/settings` | User settings (`settings.json`); today only `{"donate_hidden": true/false}`, anything else is refused. `true` keeps the date: `info` gives `donate_due` again after a month |
| `POST /api/box` | Turns isolation on (one password) where the system blocks bubblewrap |

## Adding a format or a route

1. Teach `inspector.detect()` the bytes and `inspector.inspect()` the metadata (reading only; put the parser in
   `formats.py`).
2. Return a `Route` for it from the family module (`linux.routes`, `windows.routes`…), with a `why` when it cannot work.
3. Register what you create with `Registry.put(..., paths=[…])` so removal is exact. The version, description and
   publisher of the file being installed are added by the job itself (`Job.meta`), except for helpers it brings along
   (Flatpak engines, system packages, Waydroid), which get theirs from their package manager.
4. Add a test to `tests/test_omninstall.py`.

## Adding a text or a language

1. Write each text in Spanish and English where it is used: `T("es", "en")` in Python, the table `S` in `ui/app.js`. The
   English sentence is the key of the other languages; `{0}`, `{1}`… stand for what the program puts in.
2. Add it to every `ui/lang/<code>.json`: `ui` for the window, `msg` for the server and the terminal.
   `python3 tests/idiomas.py` lists what each language lacks or has left over, and `TestIdiomas` fails until nothing does.
3. A new language is a new file there plus its name in `i18n.NAMES` and in `LANGS` (`ui/app.js`).
4. The manual is `gd`, inside `S`: one chapter per entry (its title and its lines), and every screen has its own. How a line
   starts says what it is (`# `, `1. `, `- `, `💡 `, `? term → meaning`, `$ command → meaning`); `{key}` puts a text of the window
   and `{@screen}` its button. If you change a screen, change its chapter: `test_el_manual_habla_de_lo_que_hay` and
   `test_manual` watch over it.
5. The two files of `drivers/` travel alone, so they carry their languages inside; the same check covers them.

## Environment variables

The donations page is one constant, `core.DONATE_URL` (only `https://` is shown; empty hides PayPal). The Binance Pay ID and
the wallets are in `ui/index.html`; `test_carteras_de_donaciones` keeps them letter by letter.

`OMNINSTALL_PORT`, `OMNINSTALL_IDLE` (seconds before the server stops when idle, `0` = never), `OMNINSTALL_HOME`, `OMNINSTALL_CACHE`,
`OMNINSTALL_MENU`, `OMNINSTALL_BIN` (move every folder, used by the tests), `OMNINSTALL_ALLOW_ROOT` (not recommended).
