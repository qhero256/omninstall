# 🌐 Ecosystem of Similar Projects and Integration Guide (GITHUB_INTEGRATIONS.md)

🇬🇧 **English** · 🇪🇸 [Español](GITHUB_INTEGRATIONS.es.md)

> Reference document from version 1.x (the methods and projects are still valid as context). What Omninstall 2.0 does and
> how: `README.md` and `docs/ARCHITECTURE.md`.

Omninstall does not reinvent the wheel in isolation. Its great strength is that it can **orchestrate and integrate seamlessly** with the best existing open-source tools in the Linux ecosystem to deliver the ultimate experience:

```mermaid
graph TD
    Omninstall[("🌟 Omninstall Central Hub")]
    
    Omninstall -->|AppImages & Portables| GearLever["🚀 Gear Lever<br/>(github.com/mijorus/gearlever)"]
    Omninstall -->|Multi-Repo Engine| Bauh["📦 Bauh<br/>(github.com/vinifmor/bauh)"]
    Omninstall -->|1-Click Installers| PiApps["🥧 Pi-Apps<br/>(github.com/Botspot/pi-apps)"]
    Omninstall -->|Windows .exe Software| Bottles["🍷 Bottles<br/>(github.com/bottlesdevs/Bottles)"]
    Omninstall -->|Universal Update| Topgrade["⚡ Topgrade<br/>(github.com/topgrade-rs/topgrade)"]
    Omninstall -->|Flatpak Cleanup| Warehouse["🏭 Warehouse<br/>(github.com/flathub-infra/warehouse)"]
    Omninstall -->|Distro Containers| Distrobox["📦 Distrobox<br/>(github.com/89luca89/distrobox)"]
    Omninstall -->|Sandbox Permissions| Flatseal["🛡️ Flatseal<br/>(github.com/tchx84/Flatseal)"]
```

---

## 1. Gear Lever (`mijorus/gearlever`)
- **Repository**: [https://github.com/mijorus/gearlever](https://github.com/mijorus/gearlever)
- **What it does**: Manages AppImages, moves them to a configured directory, extracts their vector icons, updates them via zsync and creates `.desktop` entries.
- **How Omninstall integrates it**:
  - In `backend/engine.py`, Omninstall detects whether `gearlever` is installed on the system (`which gearlever` or the flatpak `it.mijorus.gearlever`).
  - If it is available, Omninstall delegates incremental AppImage updates and delta synchronization to it.
  - Omninstall emulates Gear Lever's native flow for users who do not have it installed: it moves the file to `~/.local/bin/`, grants `+x` permissions and creates the `.desktop` file in `~/.local/share/applications/`.

---

## 2. Bauh (`vinifmor/bauh`)
- **Repository**: [https://github.com/vinifmor/bauh](https://github.com/vinifmor/bauh)
- **What it does**: Graphical package manager written in Python/Qt that unifies AppImage, Arch (AUR), Flatpak, Snap and Debian (.deb).
- **How Omninstall integrates it**:
  - Bauh has a plugin architecture (`bauh.gems`). Each gem handles one package type.
  - Omninstall uses the same mental model: a decoupled backend that inspects and dispatches to specialized managers.
  - Omninstall can query Bauh's database or interact with its CLI to index multi-format packages.

---

## 3. Pi-Apps (`Botspot/pi-apps`)
- **Repository**: [https://github.com/Botspot/pi-apps](https://github.com/Botspot/pi-apps)
- **What it does**: It is the largest app store for Linux based on tested and audited shell scripts for hundreds of programs that are not in the official repositories.
- **How Omninstall integrates it**:
  - Pi-Apps has an open folder structure: each application has an `install`, `uninstall` and `check-installed` script.
  - Omninstall can dynamically clone or download Pi-Apps recipe scripts for hard-to-install applications (e.g. Discord Canary builds, specialized editors, emulators) and run them through its engine with a confirmation dialog and a Timeshift snapshot.

---

## 4. Warehouse (`flathub-infra/warehouse`)
- **Repository**: [https://github.com/flathub-infra/warehouse](https://github.com/flathub-infra/warehouse)
- **What it does**: Advanced Flatpak management tool. It lets you uninstall in bulk, manage repositories, inspect metadata and **clean up orphaned user data** in `~/.var/app/`.
- **How Omninstall integrates it**:
  - Omninstall's **Root Cleanup** tab (`backend/cleaner.py`) implements the same heuristic as Warehouse:
    ```bash
    # Scans folders in ~/.var/app/ that do not belong to any currently installed flatpak
    flatpak list --app --columns=application
    ```
  - It lets the user delete, with 1 click, the leftover data of apps uninstalled months ago.

---

## 5. Bottles (`bottlesdevs/Bottles`)
- **Repository**: [https://github.com/bottlesdevs/Bottles](https://github.com/bottlesdevs/Bottles)
- **What it does**: Modern environment for running Windows software and games (.exe / .msi) through isolated Wine prefixes ("bottles").
- **How Omninstall integrates it**:
  - When a beginner user drags an `.exe` or `.msi` file onto the Omninstall dropzone:
    1. Omninstall detects that it is a Windows binary (PE32/PE64).
    2. It checks whether Bottles is installed (`flatpak info com.usebottles.bottles`).
    3. If it is installed, it runs it in the default bottle:
       ```bash
       flatpak run com.usebottles.bottles -e "/path/to/installer.exe"
       ```
    4. If it is not installed, Omninstall offers a direct button: *"Install Bottles with 1 Click from Flathub"*.

---

## 6. Topgrade (`topgrade-rs/topgrade`)
- **Repository**: [https://github.com/topgrade-rs/topgrade](https://github.com/topgrade-rs/topgrade)
- **What it does**: CLI written in Rust that detects every tool installed on the system (APT, Flatpak, Snap, Homebrew, pipx, cargo, npm, firmware) and updates them all in a single pass.
- **How Omninstall integrates it**:
  - Omninstall's **"All Up to Date"** tab is inspired by Topgrade's principle:
    - Instead of making the user open `mintupdate`, run `flatpak update` and then `snap refresh`, Omninstall orchestrates a unified update queue with a consolidated progress bar.

---

## 7. Distrobox (`89luca89/distrobox`)
- **Repository**: [https://github.com/89luca89/distrobox](https://github.com/89luca89/distrobox)
- **What it does**: Lets you run any Linux distribution inside a container in the terminal, with full integration of X11/Wayland graphics, audio and user folders.
- **How Omninstall integrates it**:
  - It solves the problem: *"I want a program that only exists in Arch's AUR or in Fedora (.rpm), but I am on Linux Mint"*.
  - Omninstall can automatically create a lightweight container (`distrobox create -n arch-box --image archlinux:latest`), install the desired package and export its icon to the Linux Mint menu with:
    ```bash
    distrobox-export --app program_name
    ```

---

## 8. Flatseal (`tchx84/Flatseal`)
- **Repository**: [https://github.com/tchx84/Flatseal](https://github.com/tchx84/Flatseal)
- **What it does**: Graphical editor for Flatpak permissions (access to the file system, network, camera, etc.).
- **How Omninstall integrates it**:
  - In **Pro Mode**, Omninstall lets the user configure which accesses an app installed via Flatpak has, using `flatpak override`.

---

## Coverage Matrix: Omninstall vs Reference Projects

| Feature | Omninstall | MintInstall | Bauh | Gear Lever | Pi-Apps | Warehouse |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Drag and drop any installer** | ✅ Yes | ❌ No | ❌ No | AppImage only | ❌ No | ❌ No |
| **The 6 questions before installing** | ✅ Yes | ❌ No | ❌ No | ❌ No | ❌ No | ❌ No |
| **Simple Mode (beginner) and Pro Mode** | ✅ Yes | ❌ No | ❌ No | ❌ No | ❌ No | ❌ No |
| **Root Cleanup (rc + caches)** | ✅ Yes | ❌ No | Partial | ❌ No | ❌ No | Flatpak only |
| **Diagnosis ("Where did it come from?")** | ✅ Yes | ❌ No | ❌ No | ❌ No | ❌ No | ❌ No |
| **Transparent live console** | ✅ Yes | ❌ No | Partial | ❌ No | Partial | ❌ No |
| **Unified .deb/.rpm/.tar/.sh installer** | ✅ Yes | deb only | Partial | AppImage only | Scripts only | Flatpak only |
| **Timeshift restore points** | ✅ Yes | Partial | ❌ No | ❌ No | ❌ No | ❌ No |
