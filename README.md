<div align="center">

<img src="desktop/omnis-icon.svg" width="110" alt="Omnis logo">

# Omnis

**Install anything on any Linux, from one visual app.**
Linux packages from any distro · Windows programs and Microsoft Office · Android apps · Apple apps · GitHub repos · websites

[![License: MIT](https://img.shields.io/badge/license-MIT-2ed573.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-22c7d6.svg)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-2ed573.svg)
![Linux](https://img.shields.io/badge/Linux-any%20distro-f5a524.svg)

[Español](README.es.md) · [Security](SECURITY.md) · [Architecture](docs/ARCHITECTURE.md)

<img src="docs/img/home-en.png" width="860" alt="Omnis home screen: drop any installer, or search every store at once">

</div>

---

## Why Omnis

On Linux, installing a program can mean a `.deb`, an `.rpm`, an AppImage, a Flatpak, a `.tar.gz` you unpack by
hand, a `curl | sh` script or a PPA. A Windows program needs Wine. An Android app needs an emulator. Each one has its
own commands, its own way to update and its own way to leave leftovers behind.

**Omnis puts all of that behind one window.** You drop the file (or search for the name, or paste a link). Omnis
works out what it is, answers six plain questions about it, and offers the best ways to install it **on your
distro**, best one first. You click **Install**. You never type a command.

- 🖱️ **One click, any format.** `.deb` `.rpm` `.pkg.tar.zst` `.apk` `.AppImage` `.flatpak(ref)` `.snap` `.tar.*`
  `.zip` `.7z` `.rar` `.run` `.sh` `.jar` fonts · `.exe` `.msi` `.msix` `.appx` `.appinstaller` `.bat` `.cmd` `.ps1` `.vbs`
  `.reg` `.msp` `.msu` `.cab` MS-DOS programs · `.apk` `.xapk` `.apks` `.apkm` `.aab` · `.dmg` `.pkg` `.ipa` ·
  operating systems: `.iso` `.img` `.vhd(x)` `.qcow2` `.vmdk`.
- 🐧 **Any distro.** apt, dnf, zypper, pacman, apk, xbps, eopkg, emerge, rpm-ostree, transactional-update and Nix.
  A package made for another distro still installs: as a portable app, or in a container of its own distro.
- 🪟 **Windows apps,** each in its own Wine "Windows" that is removed completely when you remove the app.
  **Microsoft 365** included, and a real Windows in a window for anything Wine cannot run.
- 🤖 **Android apps** as normal Linux apps, without an emulator, or a full Android with Waydroid.
- 🍎 **Apple apps:** iPhone/iPad apps and games, install an `.ipa` on your own iPhone, macOS programs, or a full macOS.
- 🐙 **GitHub repos:** paste `user/repo` and Omnis picks the right file of the latest release for your PC, checks its
  SHA-256 and installs it. If there is nothing ready to install, it can build the source code.
- 🔎 **One search for every store:** your distro's repositories, Flathub, the Windows catalogue (winget, ~17,000
  apps) and F-Droid, merged into one result per app.

## Screenshots

| Search every store at once | Every way to install it, best first (Pro mode shows the commands) |
|---|---|
| <img src="docs/img/search-en.png" alt="Search results merged from APT, Flathub, winget and F-Droid"> | <img src="docs/img/detail-en.png" alt="Install sheet with routes and the exact commands"> |

## Install

You need **Python 3.8 or newer** (every current distro has it) and nothing else.

```bash
git clone https://github.com/<you>/omnis.git ~/.local/share/omnis-app
cd ~/.local/share/omnis-app
./install.sh
```

`install.sh` only adds Omnis to **your** menu and to *Open with…* for installers (no root, nothing system-wide).
Open **Omnis** from the menu, or run `omnis`. To take it away: `./install.sh --remove`.

> [!TIP]
> **Optional helpers.** Omnis offers to install whatever a route needs, when that route is chosen. Nice to have:
> `flatpak` (most apps), `zenity` (file picker), `unsquashfs` (AppImage icons), `7z` (Windows discs).
> The window uses WebKitGTK when it is installed (`gir1.2-webkit2-4.1`) and otherwise opens in your browser in app mode.

## What it installs, and how

Every file gets several **routes**, marked *Recommended*, *Good*, *Experimental* or *Manual*. A route that cannot work
on your PC is shown greyed out, with the reason.

| You give Omnis | Routes it offers (best first) |
|---|---|
| A name (`vlc`, `notepad++`, `telegram`) | Flatpak · your distro's package · Windows version (winget) · Android version (F-Droid) |
| `.deb` / `.rpm` / `.pkg.tar.zst` / `.apk` from **your** distro | Package manager (dependencies resolved) · portable app |
| The same files from **another** distro | Portable app, no password · container of its own distro (distrobox) |
| `.AppImage` | Portable app with menu entry and icon (works without FUSE) |
| `.flatpak`, `.flatpakref`, `.flatpakrepo`, `.snap` | Flatpak / Snap |
| `.tar.gz`, `.zip`, `.7z`, a bare program | Its own folder in `~/.local/share/omnis/apps`, menu entry, command in `~/.local/bin` |
| Source code (`cargo`, `go`, `meson`, `cmake`, `configure`, `make`, `pyproject`, `npm`) | Build it into its own folder, never into the system |
| `.sh` / `.run` scripts | In a terminal window, or right here; **never as root**, dangerous lines are flagged first |
| `.exe` / `.msi` / `.iso` with a program | Wine (silent install, then with windows if needed) · Bottles · real Windows in a window |
| `.msix` / `.appx` / bundles / `.appinstaller` | Unpacked into its own Wine "Windows" (desktop apps) · real Windows (UWP apps) |
| `.bat` / `.cmd` / `.ps1` / `.vbs` | Run in its own Wine "Windows" (PowerShell for Wine is added for `.ps1`) · real Windows |
| `.reg` / `.msp` patches | Applied to the Windows app they belong to · `.msu` updates: real Windows only |
| MS-DOS programs (`.exe` without PE header, `.com`) | DOSBox Staging (Flatpak) with a menu entry |
| Operating systems: `.iso` / `.img` / `.vhd(x)` / `.qcow2` / `.vmdk` | Your Windows ISO installed in a window (dockur) · GNOME Boxes · boot it now with QEMU, without writing to the image |
| `.apk` / `.xapk` / Google Play / F-Droid links | APK Starter (no emulator) · Waydroid (split APKs in one session) · Lunaria (ARM games) |
| `.aab` (Android App Bundle) | Turned into an APK with Google's bundletool, then installed as above |
| `.ipa` / `.dmg` / `.pkg` | Lunaria (iPhone apps) · Impactor (to your iPhone) · Darling · macOS in a window |
| `user/repo` or any GitHub URL | The best file of the latest release, checked with its SHA-256 |
| `ppa:user/name` | Adds the PPA (Ubuntu family) |
| Any `https://` website | Turns it into an app with its own window and icon |

### Windows programs and Microsoft Office

- **Programs:** each app gets its own Wine prefix in `~/.local/share/omnis/windows/<app>`. Omnis downloads a portable
  Wine ([Kron4ek/Wine-Builds](https://github.com/Kron4ek/Wine-Builds), wow64, no 32-bit system libraries needed),
  verifies its SHA-256, runs the installer silently when it knows how (NSIS, Inno, MSI, WiX/Burn, Gen Digital/Icarus) and finds the program
  from the shortcuts the installer creates. *My apps → Components* adds .NET, Visual C++, fonts or DirectX.
- **Microsoft 365:** the *desktop Office* route builds a 32-bit Windows 7 prefix with CrossOver's Wine
  ([winecx-bottles](https://github.com/arfshl/winecx-bottles)) and runs **Microsoft's own installer** (Office
  Deployment Tool) for the build that is known to work in Wine. You sign in with your own licence. It is marked
  *Experimental* because Microsoft does not support it. The *Office on the web* route is instant and always works.
  If Office is already installed, Omnis finds it and only adds it to *My apps*.
- **When Wine is not enough:** a real Windows 11 in a window ([dockur/windows](https://github.com/dockur/windows),
  KVM). Its ports listen on `127.0.0.1` only.

### Android and Apple

| | Route | Notes |
|---|---|---|
| 🤖 | [APK Starter](https://github.com/Jimbambuli/apk-starter) | Android apps as normal Linux apps, no emulator. Works on X11 and Wayland. |
| 🤖 | [Waydroid](https://waydro.id) | A full Android. On X11 Omnis starts it inside `cage`. |
| 🤖🍎 | [Lunaria](https://github.com/yui0/lunaria) | ARM games and apps from `.apk` and `.ipa`. |
| 🍎 | [Impactor](https://github.com/khcrysalis/Impactor) | Installs an `.ipa` **on your iPhone** from Linux. |
| 🍎 | [Darling](https://github.com/darlinghq/darling) | Runs macOS command-line programs (very limited GUI). |
| 🍎 | [dockur/macos](https://github.com/dockur/macos) | A full macOS in a window (needs KVM and a CPU with AVX2). |

## Everything else

- **My apps:** open what you installed with Omnis, with its version and description, and add Windows components
  (.NET, Visual C++, fonts) to Windows apps.
- **Uninstall:** every app on the PC in two lists, *installed with Omnis* and *already on your PC* (system packages,
  Flatpak, Snap, Windows programs inside Wine, Steam games, AppImages and programs copied by hand), with a search box,
  version, description and size. Before anything is removed you see exactly what goes: the package manager simulates
  it, and anything the system needs (the desktop, the kernel, sudo…) is refused. Then it finds the leftovers (settings,
  caches, data, autostart and menu entries) that belong to that app and to no other one still installed, and moves the
  ones you tick **to the Trash**, so a mistake can be undone. Search results and cards say when an app is already
  installed.
- **Up to date:** the system, Flatpak and Snap updates, in one click.
- **Cleaning:** leftover configuration of removed packages, downloaded package caches, orphaned Flatpak data,
  thumbnails. Only what you tick is removed.
- **Diagnosis:** *"where did this program come from?"* For any command or app it tells you who installed it (apt, dnf,
  pacman, Flatpak, Snap, pipx, uv, cargo, npm, Homebrew, Nix, an AppImage…), who updates it, where its data lives and
  how to remove it.
- **Pro mode:** shows the exact commands of every route before you run them, and the live log while they run.
- **Spanish and English**, light and dark themes.

## Command line

```text
omnis [FILE | LINK]        open the window (with that file or link)
omnis install TARGET       install from the terminal: a file, a link, a GitHub repo or a name
                           [--route=ID] choose the way · [--yes] go on with a file marked dangerous
omnis search TEXT          search every store
omnis list [--all]         apps installed with Omnis (--all: also the ones already on the PC)
omnis remove NAME|ID       uninstall it; its leftovers go to the Trash [--keep] leave them [--yes] confirm
omnis update | clean       bring the PC up to date | clean it
omnis doctor               what Omnis sees on this PC
omnis setup [--remove]     add (or remove) Omnis in the menu and in «Open with»
```

## Security

Omnis runs commands on your computer, so it is built to be hard to abuse:

- **No "run any command" endpoint.** The page only sends the id of what you are looking at and the id of the route;
  the server rebuilds the commands itself. Every outside value (file names, package names, repo names) is validated and
  quoted with `shlex`; the page builds its HTML with `textContent` only.
- **Local only, and only from its own window.** The server listens on `127.0.0.1`, checks `Host`, `Origin` and
  `Sec-Fetch-Site` (no DNS rebinding, no cross-site requests), and every API call needs a random session token. The
  window gets that token through a one-time ticket that expires in 60 seconds.
- **Strict Content-Security-Policy**, `X-Frame-Options: DENY`, no CORS.
- **Root only when needed,** through `pkexec` (one graphical password prompt per task); the server refuses to run as
  root. Scripts are **never** run as root.
- **Downloads over HTTPS only,** verified with the SHA-256 the project publishes; a file that does not match is deleted.
- **Archives cannot escape their folder:** path traversal, absolute paths and links that leave the folder are refused,
  setuid bits are dropped, and size and file-count limits stop archive bombs.
- **Nothing downloaded is executed to inspect it:** installers are read as data (ELF, PE, deb, rpm, apk, AppImage,
  MSIX). Discs and archives that need 7-Zip are opened inside a **bubblewrap jail**: read-only system, no network, and
  it can only write to its own destination folder.
- **Windows programs in a sandbox.** Each one (and its installer) runs in bubblewrap: it sees its own Windows and your
  Desktop, Downloads, Documents, Music, Pictures and Videos, never `~/.ssh`, browsers, keyrings or other disks. Source
  code is built the same way (and `make` without network); F-Droid apps are checked against F-Droid's signature.
- **Nothing is left half-done:** a failed or cancelled task removes what it added, and uninstalling the last Windows
  app also removes its Wine engine; Flatpak runtimes that came with an app leave with it (never the ones you had).
- **Dangerous files ask first.** Scripts that format disks, delete whole folders, download hidden code or make
  themselves start every time are flagged in red; installing them needs an explicit confirmation (in the window, in the
  server and `--yes` on the command line), and a link never installs one by itself.
- **Nothing huge without asking:** a whole system (virtual machine, GNOME Boxes, QEMU, Waydroid, Darling, another
  distro's container) is never chosen automatically.
- **Uninstalling cannot break the PC:** the page only picks among what the preview found (an id and a one-use token,
  never a path); packages the system needs are refused; leftovers go to the Trash and only from your home folder; big
  folders, or folders another app uses, come unticked.

Details and how to report a problem: [SECURITY.md](SECURITY.md).

## Supported systems

| Family | Distros (examples) | Package manager |
|---|---|---|
| Debian | Debian, Ubuntu, Linux Mint, Pop!_OS, Zorin, elementary, MX | apt |
| Fedora / RHEL | Fedora, Nobara, RHEL, Rocky, Alma | dnf / yum |
| Atomic | Fedora Silverblue/Kinoite, Bazzite, Bluefin, openSUSE MicroOS/Aeon | rpm-ostree / transactional-update (Omnis prefers Flatpak and your home folder) |
| SUSE | openSUSE Tumbleweed and Leap | zypper |
| Arch | Arch, Manjaro, EndeavourOS, CachyOS, Garuda | pacman |
| Others | Alpine, Void, Solus, Gentoo, NixOS | apk, xbps, eopkg, emerge, nix |

Omnis is developed and tested on **Linux Mint 22.3** (x86_64). The other distros are covered by tests that simulate
their package managers; real-world reports are very welcome. Works on x86_64 and ARM64 (Windows and macOS routes need
x86_64).

## How it works

```mermaid
flowchart LR
  A[Window<br>ui/ + WebKitGTK] -- "subject id + route id<br>(token)" --> B[Local server<br>127.0.0.1]
  B --> C[inspector.py<br>reads the file as data]
  C --> D[routes for this PC<br>linux · windows · android · apple · links · store]
  D --> E[Job queue<br>one task at a time]
  E -- pkexec only when needed --> F[(Your system)]
  E --> G[(installed.json<br>what Omnis created)]
```

Python standard library only. The code map is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```bash
python3 tests/test_omnis.py              # 90+ offline tests, a few seconds, touch nothing of yours
OMNIS_NET=1 python3 tests/test_omnis.py  # plus the tests that use the internet
TMPDIR=/dev/shm python3 tests/distros.py # Fedora, Arch, openSUSE, Alpine, Void, Debian: real images in bubblewrap
```

## Where things go

| What | Where |
|---|---|
| Portable apps, AppImages | `~/.local/share/omnis/apps/` |
| Windows apps (one prefix each) | `~/.local/share/omnis/windows/` |
| Engines (Wine, Lunaria…) | `~/.local/share/omnis/engines/` |
| Registry of what Omnis installed | `~/.local/share/omnis/installed.json` |
| Menu entries / commands | `~/.local/share/applications/omnis-*.desktop` · `~/.local/bin/` |
| Temporary downloads (emptied after every task) | `~/.cache/omnis/` |

## Credits

Omnis stands on the shoulders of great projects: [Flatpak](https://flatpak.org) and [Flathub](https://flathub.org),
[Wine](https://www.winehq.org), [Kron4ek/Wine-Builds](https://github.com/Kron4ek/Wine-Builds),
[winecx-bottles](https://github.com/arfshl/winecx-bottles), [Winetricks](https://github.com/Winetricks/winetricks),
[Bottles](https://usebottles.com), [dockur](https://github.com/dockur), [distrobox](https://distrobox.it),
[APK Starter](https://github.com/Jimbambuli/apk-starter), [Waydroid](https://waydro.id),
[Lunaria](https://github.com/yui0/lunaria), [Darling](https://www.darlinghq.org),
[Impactor](https://github.com/khcrysalis/Impactor), [F-Droid](https://f-droid.org) and
[winget-pkgs](https://github.com/microsoft/winget-pkgs), [DOSBox Staging](https://www.dosbox-staging.org),
[GNOME Boxes](https://apps.gnome.org/Boxes/), [QEMU](https://www.qemu.org),
[bundletool](https://github.com/google/bundletool), [7-Zip](https://www.7-zip.org) and
[bubblewrap](https://github.com/containers/bubblewrap). Omnis does not include or redistribute any of them: it
downloads each one from its official source when you need it.

Microsoft, Windows and Microsoft 365 are trademarks of Microsoft; Android is a trademark of Google; Apple, iPhone and
macOS are trademarks of Apple. Omnis is not affiliated with any of them.

## Support Omnis

Omnis is free, open source and ad-free. If it saves you time, the ❤️ **Donate** button in the window opens the
donations page. The window that asks for it appears when Omnis starts, until you tick «Do not show again».

## License

[MIT](LICENSE)
