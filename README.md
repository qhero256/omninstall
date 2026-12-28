<div align="center">

### 🇬🇧 English &nbsp;·&nbsp; [🇪🇸 Español](README.es.md)


<img src="desktop/omninstall-icon.svg" width="110" alt="Omninstall logo">

# Omninstall

### Install anything on Linux. One window, one click.

Linux apps from any distro · Windows programs and Microsoft Office · Android apps · Apple apps · GitHub · websites

Made by **Qhero** · [qhero.net](https://qhero.net) · [Legal notice](LEGAL.md)

[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-2ed573.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-22c7d6.svg)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-2ed573.svg)
![Linux](https://img.shields.io/badge/Linux-any%20distro-f5a524.svg)


<img src="docs/img/home-en.png" width="860" alt="Omninstall home screen: drop any installer, or search every store at once">

</div>

---

## 🤔 What is Omninstall?

On Linux, every program comes in a different box: `.deb`, `.rpm`, AppImage, Flatpak, `.tar.gz`, scripts… and Windows
or Android apps do not open at all. **Omninstall opens every box for you.**

1. You give it a file, a name or a link.
2. It tells you, in plain words, what it is and whether it is safe.
3. You click **Install**. That's it. No commands, no guessing.

And when you no longer want an app, Omninstall removes it **as if it had never been installed**.

## 📥 Install Omninstall (1 minute)

You need a Linux PC (Linux Mint, Ubuntu, Debian, Fedora, Arch… [see the list](#-which-linux-does-it-work-on)).
Nothing else: Omninstall uses the Python that already comes with Linux.

### ⚡ Option 1: one command (nothing to download by hand)

Open a terminal (<kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>T</kbd>), paste this line with <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>V</kbd>
and press <kbd>Enter</kbd>:

```bash
curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh
```

Then look for **Omninstall** in your applications menu. 🎉 Run the same line again whenever you want the newest version.
No `curl` on your PC? Use `wget -qO- https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh`.

> [!TIP]
> Like to read a script before running it? Download it with `curl -fsSLO https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh`, open `install.sh` to read it,
> then run `sh install.sh`. It only downloads Omninstall from this page (HTTPS) into `~/.local/share/omninstall-app`.

### 📦 Option 2: download the ZIP

1. **Download it:** [**⬇ Download Omninstall (ZIP)**](../../archive/refs/heads/main.zip)
2. **Unzip it:** open your *Downloads* folder, right-click the ZIP and choose **Extract here**. Move the new folder to
   your **Home** folder. Keep it: Omninstall lives in that folder.
3. **Install it:** open that folder, right-click an empty space and choose **Open in Terminal**. Copy this line, paste
   it with <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>V</kbd> and press <kbd>Enter</kbd>:

   ```bash
   sh install.sh
   ```

4. **Open it:** look for **Omninstall** in your applications menu. 🎉

> [!NOTE]
> `install.sh` only adds Omninstall to **your** menu and to *Open with…*. It does not ask for your password and does not
> touch the system. If you use `git`: `git clone` this repository instead of steps 1 and 2.

> [!TIP]
> **First time?** Open the 📖 **Manual** tab inside the app. It explains every screen and every button from scratch, step by
> step and in your language, with a search box to go straight to your question.

## 🖱️ Install an app with Omninstall

<img src="docs/img/detail-en.png" width="860" alt="An app card: what it is, if it is safe, and every way to install it, best first">

Pick the way you like:

| | How | Example |
|---|---|---|
| 📂 | **Open an installer:** right-click it → *Open with* → **Omninstall**. Or drag it into the Omninstall window. | `setup.exe`, `app.deb`, `game.apk` |
| 🔎 | **Search for it by name:** Omninstall searches the Linux, Windows, Android and Mac stores at once. | `vlc`, `gimp`, `notepad++` |
| 🛍️ | **Look around the Store:** choose 🐧 Linux, 🪟 Windows, 🤖 Android or 🍎 Mac and see its whole catalogue, by kind. | *Store* → *Windows* → *Games* |
| 🔗 | **Paste a link:** a GitHub project, a website, a Google Play or F-Droid page. | `user/repo`, `https://…` |

Then:

1. Omninstall shows a card that answers **six simple questions**: what it is, who made it, whether it is safe, where it will
   go, how it updates and how to remove it.
2. Click **Install**. The best way for your PC comes first; the others are underneath.
3. If the system needs your password, Linux asks for it in its own window (Omninstall never sees it).
4. Done: the app is in your menu and in **My apps**.

**It stays like any other program of your system**, also when it comes from Windows or Mac: it has its icon in the menu, it
shows up in *Open with* for the files it can open (without taking the place of the program you use today), and you remove it
by right-clicking its icon → *Uninstall with Omninstall…*.

## 🗑️ Uninstall an app (and leave nothing behind)

1. In Omninstall, open the **Uninstall** tab. You see two lists: apps **installed with Omninstall** and apps that were
   **already on your PC**. Type in the search box to find one fast.
2. Click the app. Before anything happens, Omninstall shows you **exactly what will go**: the app, the parts only it used,
   and its leftovers (settings, cache, menu entries).
3. Click **Uninstall**.

Omninstall takes back everything that came with the app: its Windows engine, its Flatpak runtimes, its Android or macOS
layer, its menu entries. Things you already had stay, unless you pick them yourself from the list, and anything your system
needs is refused.

**Did you already have Microsoft Office on Linux?** Look for “Office” in that same tab. Omninstall tells you everything that
will go, asks you, and sends its folder to the Trash.

> [!TIP]
> Leftovers from your personal folder go to the **Trash**, so you can undo a mistake. When you are sure, empty the
> Trash and it is **as if the app had never been installed**.

## 🔌 See and update your drivers

A driver is what makes the graphics card, the Wi-Fi or the sound work. Open the **Drivers** tab:

<img src="docs/img/drivers-en.png" width="860" alt="The Drivers tab: every device of the PC, its driver, and a button to install or update what it needs">

1. You see **every device** of your PC, the driver it uses, its version, whose it is and whether it is up to date. A device
   with no driver, or without its firmware, comes first.
2. **Look for new drivers** asks the official repositories of your distro. **Update the drivers** installs them, and only
   them where your distro allows it. Omninstall tells you before anything that needs a restart.
3. The firmware of your devices (BIOS, disks, docks…) is updated apart, with `fwupd`.
4. If you want, it tells you once a week when there is something new. It never installs anything by itself.

**Do you have Windows or a Mac too?** There is a file for each one, with nothing to install:
**[drivers of your PC with Windows or Mac](drivers/README.md)**.

## ❌ Remove Omninstall completely

Want Omninstall gone, as if it had never been installed? Open a terminal and run the line that matches how you installed it.

**You installed it with one command** (option 1):

```bash
curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh -s -- --remove
```

**You installed it from the ZIP** (option 2): open the Omninstall folder, right-click an empty space, choose
**Open in Terminal**, and run:

```bash
sh install.sh --remove
```

1. Omninstall lists the apps it installed and asks whether to remove them too. Type <kbd>y</kbd> and press <kbd>Enter</kbd>.
2. It removes those apps (each one completely), then its menu entry, its data, its cache, its settings and itself from
   *Open with…*. If an app cannot be removed, it stops and changes nothing else, so nothing is left half-done.
3. With option 1, Omninstall also deletes its own folder; with option 2, delete the Omninstall folder yourself. Empty the Trash.
   **Done: no trace left.**

Want to keep the apps and remove only Omninstall? Use `sh install.sh --remove --keep-apps` (their files stay, because the
apps live there).

## ✨ What it can install

| You give Omninstall | Routes it offers (best first) |
|---|---|
| A name (`vlc`, `notepad++`, `telegram`) | Flatpak · your distro's package · Windows version (winget) · Android version (F-Droid) |
| `.deb` / `.rpm` / `.pkg.tar.zst` / `.apk` from **your** distro | Package manager (dependencies resolved) · portable app |
| The same files from **another** distro | Portable app, no password · container of its own distro (distrobox) |
| `.AppImage` | Portable app with menu entry and icon (works without FUSE) |
| `.flatpak`, `.flatpakref`, `.flatpakrepo`, `.snap` | Flatpak / Snap |
| `.tar.gz`, `.zip`, `.7z`, a bare program | Its own folder in `~/.local/share/omninstall/apps`, menu entry, command in `~/.local/bin` |
| Source code (`cargo`, `go`, `meson`, `cmake`, `configure`, `make`, `pyproject`, `npm`) | Build it into its own folder, never into the system |
| `.sh` / `.run` scripts | In a terminal window, or right here; **never as root**, dangerous lines are flagged first |
| `.exe` / `.msi` / `.iso` with a program | With an installer: Wine installs it (silently, then with windows if needed). Ready-made program: *Run*, it opens without installing anything · Bottles · real Windows in a window, which opens the file by itself |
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

<details>
<summary><b>🪟 Windows programs and Microsoft Office</b></summary>

- **Programs:** each app gets its own Wine prefix in `~/.local/share/omninstall/windows/<app>`. Omninstall downloads a portable
  Wine ([Kron4ek/Wine-Builds](https://github.com/Kron4ek/Wine-Builds), wow64, no 32-bit system libraries needed) in the version
  that passed its tests, verifies its SHA-256, runs the installer silently when it knows how (NSIS, Inno, MSI, WiX/Burn, Gen Digital/Icarus) and finds the program
  from the shortcuts the installer creates. *My apps → Components* adds .NET, Visual C++, fonts or DirectX.
- **Games, old and new:** the old ones run as they are. For modern ones, *My apps → Components → DirectX 8 to 11* looks at your
  graphics card and puts the version that suits it: [DXVK](https://github.com/doitsujin/dxvk) 3.2.1, 2.6.2 or 1.10.3 (the last one
  is for cards from around 2012 to 2016). *DirectX 12* ([vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton)) shows up only
  if your card and its driver can run it (Vulkan 1.3 and recent extensions). For games from Steam, install Steam for Linux from the
  store: it brings its own (Proton). Online games with kernel anti-cheat do not run on Linux; it is their makers who block it.
- **Microsoft 365:** the *desktop Office* route builds a 32-bit Windows 7 prefix with CrossOver's Wine
  ([winecx-bottles](https://github.com/arfshl/winecx-bottles)) and runs **Microsoft's own installer** (Office
  Deployment Tool) for the build that is known to work in Wine. You sign in with your Microsoft 365 subscription. It is marked
  *Experimental* because Microsoft does not support it. The *Office on the web* route is instant and always works.
  If Office is already installed, Omninstall finds it and only adds it to *My apps*.
- **Photoshop and the other Adobe programs:** search for “photoshop” or open the installer Adobe gives you. Omninstall sets
  up [LinDobe](https://github.com/le-birnes/LinDobe), a Wine made for them, takes away the permissions it does not need and
  opens **Adobe's official installer**: you sign in with your account (paid, or the 7-day trial) and each program you
  install appears in your menu by itself. It is marked *Experimental*: Adobe does not support Linux. Your PC cannot, or you
  just want to touch up a photo? *Photopea* opens and edits `.psd` on any PC, for free.
- **What needs no installation just runs:** a portable `.exe`, or an `.iso` or `.zip` with a ready-made program, gets a *Run*
  button: it opens right away in its own Windows (Wine) and stays in *My apps* and in your menu. The same goes for an AppImage,
  a single Linux program or a `.jar`.
- **When Wine is not enough:** a real Windows 11 in a window ([dockur/windows](https://github.com/dockur/windows),
  KVM). If a program fails in Wine, a button opens that same file there, with nothing to look for or copy. It needs about 40 GB,
  8 GB of memory, virtualization turned on and your own licence. Its ports listen on `127.0.0.1` only.

</details>

<details>
<summary><b>🤖 Android and 🍎 Apple</b></summary>

| | Route | Notes |
|---|---|---|
| 🤖 | [APK Starter](https://github.com/Jimbambuli/apk-starter) | Android apps as normal Linux apps, no emulator. Works on X11 and Wayland. |
| 🤖 | [Waydroid](https://waydro.id) | A full Android. On X11 Omninstall opens it inside `cage`, or `weston` when the graphics driver cannot (NVIDIA). |
| 🤖🍎 | [Lunaria](https://github.com/yui0/lunaria) | ARM games and apps from `.apk` and `.ipa`. |
| 🍎 | [Impactor](https://github.com/khcrysalis/Impactor) | Installs an `.ipa` **on your iPhone** from Linux. |
| 🍎 | [Darling](https://github.com/darlinghq/darling) | Runs macOS command-line programs (very limited GUI). The apps of a `.dmg` or a `.pkg` show up in your menu. |
| 🍎 | [dockur/macos](https://github.com/dockur/macos) | A full macOS in a window (needs KVM and a CPU with AVX2). |

</details>

<details>
<summary><b>🧰 And also: My apps, updates, cleaning, diagnosis</b></summary>

- **My apps:** open what you installed with Omninstall, with its version and description, and add Windows components
  (.NET, Visual C++, fonts) to Windows apps.
- **Uninstall:** every app on the PC in two lists, *installed with Omninstall* and *already on your PC* (system packages,
  Flatpak, Snap, Windows programs inside Wine, Steam games, AppImages and programs copied by hand), with a search box,
  version, description and size. Before anything is removed you see exactly what goes: the package manager simulates
  it, and anything the system needs (the desktop, the kernel, sudo…) is refused. Then it finds the leftovers (settings,
  caches, data, autostart and menu entries) that belong to that app and to no other one still installed, and moves the
  ones you tick **to the Trash**, so a mistake can be undone. Search results and cards say when an app is already
  installed.
- **Store:** the whole official catalogue of each system: Flathub (more than 3,000 apps), winget (more than 16,000 Windows
  programs), F-Droid (more than 5,000 Android apps) and Homebrew (more than 3,000 Mac apps), the most used first. If a Windows or Mac app
  is also made for Linux, that version comes first: it is the one that works with no tricks. When nothing for Linux has
  that name, it also looks in Snap, AppImage and Arch Linux.
- **Up to date:** the system, Flatpak, Snap and what Omninstall brought from Windows, Android, Adobe or GitHub, in one
  click or app by app. Your settings and files stay where they are.
- **Cleaning:** leftover configuration of removed packages, downloaded package caches, orphaned Flatpak data,
  thumbnails. Only what you tick is removed.
- **Diagnosis:** *"where did this program come from?"* For any command or app it tells you who installed it (apt, dnf,
  pacman, Flatpak, Snap, pipx, uv, cargo, npm, Homebrew, Nix, an AppImage…), who updates it, where its data lives and
  how to remove it.
- **Pro mode:** shows the exact commands of every route before you run them, and the live log while they run.
- **12 languages:** English, Spanish, Portuguese, French, Italian, German, Russian, Arabic, Hindi, Japanese, Korean and
  Chinese, in the window and in the terminal. It starts in the language of your system; change it with 🌐, at the top.
- Light and dark themes.

</details>

## ✅ What it can do and ❌ what it can't

An honest list, so you know what to expect.

**✅ It can (tested for real on Linux Mint 22.3):**

- Install and remove Linux apps: packages of your distro, Flatpak, AppImage, compressed apps, scripts and source code.
- Use packages made for another distro (as a portable app or in a container).
- Install Windows programs, each one in its own isolated Wine (tested with CCleaner, Inno Setup installers and the
  official Microsoft 365 installer), and old MS-DOS programs with DOSBox.
- Run Android apps without an emulator (APK Starter) or in a full Android (Waydroid); turn `.aab` files into apps.
- Run macOS command-line tools with Darling (tested with pandoc).
- Try operating systems (`.iso`, `.img`…) in a window with QEMU or GNOME Boxes, without touching your disk.
- Remove **any** app of your PC, also the ones Omninstall did not install, and send its leftovers to the Trash.
- Bring up to date the Windows, Android and GitHub apps it installed, keeping your files (tested with Notepad++, an F-Droid
  app and a `.deb` of GitHub).
- Install and remove apps on Fedora, Arch, openSUSE, Alpine, Void and Debian (tested in their official images).
- Show every driver of the PC and update them, on Linux and, with [a file of their own](drivers/README.md), on Windows 10/11
  and macOS (checked device by device against each system's own tools).

**⚠️ It can, with limits:**

- **Windows programs:** many work in Wine, not all. If one fails, a button opens the same file in a real Windows, in a
  window (about 40 GB, 8 GB of memory and your licence).
- **Microsoft 365** is *Experimental* (Microsoft does not support Wine); *Office on the web* always works.
- **Photoshop 2025, 2026 and 2027** ask for a processor with AVX2 (almost all since 2013–2015) and a graphics card with
  Vulkan 1.3. Without AVX2, Adobe does not let you install them, not even on a real Windows; Omninstall looks at your PC and
  says so before downloading anything. It is checked with the official installer up to the sign-in window: from there on it
  takes your account.
- **Office discs with a product key** (2021, 2024: `ProPlus2024Retail.img`…) do not install in Wine: they need Windows'
  licence service, which Wine does not have. Omninstall says so and offers a real Windows in a window.
- **Darling (macOS):** good for terminal tools; apps with windows rarely open. Each time it starts it covers Linux's
  `/dev/shm` until you restart (a bug of Darling; Omninstall tells you).
- **Android:** apps that need Google Play services may not work.
- **ARM PCs** (like a Raspberry Pi): Linux and Android apps yes; the Windows and macOS routes need an Intel/AMD PC.

**❌ It can't:**

- Install in Wine what goes inside Windows' core: Windows drivers, antivirus or games with kernel anti-cheat.
- Run iPhone apps like normal apps: it can install them **on your iPhone** (Impactor) or run some ARM games (Lunaria).
- Run a full macOS without an Intel/AMD processor with AVX2 (and Apple's licence only allows it on Apple computers).
- Install an operating system on your real disk: systems only run in a window.
- Install «repacks» or cracked programs without their real installer, or skip a licence.
- Run on Windows or macOS: Omninstall is for Linux. There, only the [drivers](drivers/README.md) part works.

**🧪 Built in, but not tested for real yet:** macOS in a window, Impactor (needs an iPhone), Lunaria, Bottles and Steam.
Windows in a window, Snap and the containers of another distro (distrobox) are tested on GitHub's machines, not on a PC
at home. If you try them, tell us in an *Issue*.

## ❓ Questions

<details>
<summary><b>Do I need to know Linux or use the terminal?</b></summary>

No. You only paste one line to install Omninstall. After that, everything is clicks. The terminal is optional, for those
who like it (see *Command line* below).
</details>

<details>
<summary><b>Is it safe?</b></summary>

Omninstall is built so that a bad file cannot harm your PC: Windows programs run in a **sandbox** that cannot see your
passwords, browsers or other disks; dangerous scripts are flagged in red and need your confirmation; downloads are
checked against the official fingerprint (SHA-256); it does not collect or send your personal data. And the code is open: anyone
can check it. On Ubuntu 24.04 and later, and on some Linux Mint 22, the first Windows program (or disc) asks for your password
once: it turns that sandbox on, and nothing runs without it. Details in [SECURITY.md](SECURITY.md).
</details>

<details>
<summary><b>Will it ask for my password?</b></summary>

Only when the system itself has to change (a system package, Android with Waydroid…). Linux asks for it in its own
window; Omninstall never sees it. Apps that only live in your personal folder (AppImages, Flatpaks, Windows apps) need no
password.
</details>

<details>
<summary><b>Can it break my system?</b></summary>

It is designed not to. Before removing anything it simulates the removal and refuses anything your system needs (the
desktop, the kernel, sudo…). Leftovers go to the Trash, never straight to deletion.
</details>

<details>
<summary><b>Is it free?</b></summary>

Yes, completely, with no ads. It is free software under the GPL-3.0 license. If it helps you, you can support it with a
donation (the ❤️ button).
</details>

<details>
<summary><b>Something does not work. What do I do?</b></summary>

Run `omninstall doctor` in a terminal: it shows what Omninstall sees on your PC. Then open an *Issue* on this page with that text
and what you tried. Bug reports make Omninstall better for everyone.
</details>

### 🐧 Which Linux does it work on?

| Family | Distros (examples) | Package manager |
|---|---|---|
| Debian | Debian, Ubuntu, Linux Mint, Pop!_OS, Zorin, elementary, MX | apt |
| Fedora / RHEL | Fedora, Nobara, RHEL, Rocky, Alma | dnf / yum |
| Atomic | Fedora Silverblue/Kinoite, Bazzite, Bluefin, openSUSE MicroOS/Aeon | rpm-ostree / transactional-update (Omninstall prefers Flatpak and your home folder) |
| SUSE | openSUSE Tumbleweed and Leap | zypper |
| Arch | Arch, Manjaro, EndeavourOS, CachyOS, Garuda | pacman |
| Others | Alpine, Void, Solus, Gentoo, NixOS | apk, xbps, eopkg, emerge, nix |

Omninstall is developed and tested on **Linux Mint 22.3** (x86_64). The other distros are covered by tests that simulate
their package managers; real-world reports are very welcome. Works on x86_64 and ARM64 (Windows and macOS routes need
x86_64).

## 🔒 Security

Omninstall runs commands on your computer, so it is built to be hard to abuse:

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
- **No sandbox, no run.** Some Linux (Ubuntu 24.04 and some Mint 22) block bubblewrap. Omninstall then offers to turn it on with
  your password, once; until it works, no Windows program, build script or 7-Zip is executed.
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

Details and how to report a problem: [SECURITY.md](SECURITY.md) and [docs/SECURITY-DETAILS.md](docs/SECURITY-DETAILS.md).

## 🧑‍💻 For the curious

<details>
<summary><b>Command line</b></summary>

```text
omninstall [FILE | LINK]        open the window (with that file or link)
omninstall install TARGET       install from the terminal: a file, a link, a GitHub repo or a name
                           [--route=ID] choose the way · [--yes] go on with a file marked dangerous
omninstall search TEXT          search every store
omninstall catalog SYSTEM [KIND] [PAGE]   everything there is for linux, windows, android or mac
omninstall list [--all]         apps installed with Omninstall (--all: also the ones already on the PC)
omninstall remove NAME|ID       uninstall it; its leftovers go to the Trash [--keep] leave them [--yes] confirm
omninstall update | clean       bring the PC up to date | see what can be cleaned [--yes] clean it
omninstall drivers              every device, its driver, its version and whether it is up to date
                           [--check] look for new ones · [--update] install them · [--firmware] BIOS, disks…
                           [--all] internal pieces too · [--json] · [--notify=on|off] weekly reminder
omninstall doctor               what Omninstall sees on this PC
omninstall setup --remove       remove Omninstall and the apps it installed, as if it had never been there
                           [--keep-apps] keep the apps · [--yes] do not ask
```
</details>

<details>
<summary><b>How it works</b></summary>

```mermaid
flowchart LR
  A[Window<br>ui/ + WebKitGTK] -- "subject id + route id<br>(token)" --> B[Local server<br>127.0.0.1]
  B --> C[inspector.py<br>reads the file as data]
  C --> D[routes for this PC<br>linux · windows · android · apple · links · store]
  D --> E[Job queue<br>one task at a time]
  E -- pkexec only when needed --> F[(Your system)]
  E --> G[(installed.json<br>what Omninstall created)]
```

Python standard library only. The code map is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```bash
python3 tests/test_omninstall.py              # 300+ tests, nearly all offline, a couple of minutes, touch nothing of yours
OMNINSTALL_NET=1 python3 tests/test_omninstall.py  # plus the tests that use the internet
TMPDIR=/dev/shm python3 tests/distros.py # Fedora, Arch, openSUSE, Alpine, Void, Debian: real images in bubblewrap
```
</details>

<details>
<summary><b>Where things go</b></summary>

| What | Where |
|---|---|
| Portable apps, AppImages | `~/.local/share/omninstall/apps/` |
| Windows apps (one prefix each) | `~/.local/share/omninstall/windows/` |
| Engines (Wine, Lunaria…) | `~/.local/share/omninstall/engines/` |
| Registry of what Omninstall installed | `~/.local/share/omninstall/installed.json` |
| Menu entries / commands | `~/.local/share/applications/omninstall-*.desktop` · `~/.local/bin/` |
| Temporary downloads (emptied after every task) | `~/.cache/omninstall/` |
</details>

## ❤️ Support Omninstall

Omninstall is free, open and ad-free. If it saves you time, the ❤️ **Donate** button in the window (or
[this page](https://www.paypal.com/donate/?hosted_button_id=JKCLBWLEKAQ88)) lets you support its development: PayPal or card, Binance Pay or crypto. A small
window reminds you when Omninstall starts; tick *Do not show again* and it stays quiet for a month. The button is always there.

## 🙏 Credits

Omninstall stands on the shoulders of great projects: [Flatpak](https://flatpak.org) and [Flathub](https://flathub.org),
[Wine](https://www.winehq.org), [Kron4ek/Wine-Builds](https://github.com/Kron4ek/Wine-Builds),
[winecx-bottles](https://github.com/arfshl/winecx-bottles), [Winetricks](https://github.com/Winetricks/winetricks),
[Bottles](https://usebottles.com), [dockur](https://github.com/dockur), [distrobox](https://distrobox.it),
[APK Starter](https://github.com/Jimbambuli/apk-starter), [Waydroid](https://waydro.id),
[LinDobe](https://github.com/le-birnes/LinDobe),
[Lunaria](https://github.com/yui0/lunaria), [Darling](https://www.darlinghq.org),
[Impactor](https://github.com/khcrysalis/Impactor), [F-Droid](https://f-droid.org) and
[winget-pkgs](https://github.com/microsoft/winget-pkgs), [DOSBox Staging](https://www.dosbox-staging.org),
[GNOME Boxes](https://apps.gnome.org/Boxes/), [QEMU](https://www.qemu.org),
[bundletool](https://github.com/google/bundletool), [7-Zip](https://www.7-zip.org) and
[bubblewrap](https://github.com/containers/bubblewrap). Omninstall does not include or redistribute any of them: it
downloads each one from its official source when you need it.

Microsoft, Windows and Microsoft 365 are trademarks of Microsoft; Android is a trademark of Google; Apple, iPhone and
macOS are trademarks of Apple. Omninstall is not affiliated with any of them.

## 📜 License

Copyright © 2026 Qhero · [qhero.net](https://qhero.net)

Omninstall is free software under the [GNU General Public License v3.0](LICENSE) (GPL-3.0-or-later). In plain words: you
can use it, study it, share it and change it, for free. If you share a copy or a changed version, it must stay under
the same license, with its source code, and keep the credit to Qhero (qhero.net).
It comes **without any warranty**, and each program you install has its own license and terms: the
[legal notice](LEGAL.md) explains it, with trademarks, privacy and donations.
