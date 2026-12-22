# 📚 Technical Reference of the 24 Installation Methods (METHODS_REFERENCE.md)

🇬🇧 **English** · 🇪🇸 [Español](METHODS_REFERENCE.es.md)

> Reference document from version 1.x (the methods and projects are still valid as context). What Omninstall 2.0 does and
> how: `README.md` and `docs/ARCHITECTURE.md`.

This document turns the project's reference guide (`instalar-software-linux-guia.html`) into the technical specification that the **Omninstall** engine implements.

Every method strictly answers the **4 universal operations**:
1. **Install**
2. **Reinstall**
3. **Update**
4. **Uninstall completely (purge)**

---

## Summary Table of the 24 Methods

| No. | Method | Type | Trust Level | Requires Sudo? | Complete Uninstall | Handling in Omninstall |
|---|---|---|---|:---:|---|---|
| **01** | Software Manager (mintinstall) | Graphical | Official Mint Repository / Flathub | Varies | Partial (leaves /etc and data) | Indexed in the Omninstall Store |
| **02** | Update Manager (mintupdate) | Graphical | Official Mint Repository | Yes | Not applicable | Orchestrated in "All Up to Date" |
| **03** | Synaptic and aptitude | Graphical/TUI | Debian/Ubuntu Repository | Yes | Complete (real purge) | Automated in Root Cleanup |
| **04** | APT (automated terminal) | Native | Official GPG Keys | Yes | `apt purge && apt autoremove` | Primary backend on Mint |
| **05** | .deb files and dpkg | Native | Author's website / Official | Yes | `apt purge <pkg>` | Dropzone with dependency resolution |
| **06** | PPAs and external repositories | Repository | Launchpad / PPA keys | Yes | `ppa-purge` | Safe repository wizard |
| **07** | Versions, pinning and downgrade | Control | APT Pinning | Yes | Restore with Timeshift | Version picker in Pro Mode |
| **08** | Flatpak and Flathub | Sandbox | Flathub (verified apps) | No (or system) | `flatpak uninstall --delete-data` | Unified, isolated store |
| **09** | Snap (Snapcraft) | Sandbox | Canonical Store | Yes | `snap remove --purge` | Conditional support if snapd exists |
| **10** | Portable AppImage | Portable | Binary / upstream signature | No | Delete the file and `.desktop` | Auto-integration in `~/.local/bin` |
| **11** | Binaries and tarballs (.tar.gz, .tar.xz) | Portable | Official website | No / Yes in /opt | Delete the target folder | Deployment in `~/.local/share/apps/` |
| **12** | .sh and .run scripts, and curl \| bash | Script | Audit required | Yes / No | Varies (local uninstaller) | Heuristic audit + snapshot |
| **13** | Source code (cmake / make) | Build | Git repository | Yes / No | `make uninstall` | Assisted build in a sandbox |
| **14** | Packaging what you built (checkinstall) | Build | Built locally | Yes | Excellent (via dpkg) | .deb generation from sources |
| **15** | Homebrew on Linux | Ecosystem | Homebrew Core | No | In `/home/linuxbrew` | Detection in diagnosis and update |
| **16** | Nix and Nix Flakes | Declarative | Nixpkgs | No | Atomic (`nix-env -e`) | Detection and parallel execution |
| **17** | pipx, pip and venv | Python | PyPI | No | `pipx uninstall` | Isolation of Python apps in a venv |
| **18** | npm and Node.js (nvm, pnpm) | NodeJS | npm Registry | No | `npm rm -g` with a local prefix | JavaScript CLI manager |
| **19** | cargo, go, gem and composer | Languages | Crates / Go Proxy / RubyGems | No | Deletion in `~/.cargo/bin` | Tracker in diagnosis |
| **20** | Distrobox | Container | Official OCI images | No | `distrobox rm` | Running apps from other distros |
| **21** | Docker and Podman | Container | Docker Hub / Quay | No / Yes | `podman rm / rmi` | Deployment of graphical services |
| **22** | Wine, Bottles and Proton | Emulation | Isolated in a bottle | No | Delete the bottle | .exe detection and hand-off to Bottles |
| **23** | Web apps (PWA / ICE) | Web | HTTPS domain | No | Deletion of the Chromium profile | Web app integrator in the menu |
| **24** | Drivers, firmware and kernels (DKMS) | Hardware | Manufacturer / Ubuntu HWE | Yes | `apt purge <driver-pkg>` | Kernel compatibility check |

---

## The 6 Questions in Detail, by Method Family

### 1. Native Family (.deb, APT, Synaptic, PPA)
- **What does it touch on the system and where does it leave files?**: It writes binaries to `/usr/bin`, libraries to `/usr/lib`, documentation to `/usr/share` and global configuration to `/etc/<app>`.
- **Who updates it?**: APT and the Update Manager (mintupdate) if the package comes from a configured repository. If it was a standalone `.deb` without a repo, it needs to be updated by hand.
- **Does it need sudo, and why?**: **Yes**, because it modifies protected parts of the operating system.
- **What is left when you uninstall?**: `apt remove` leaves the configuration in `/etc` («rc» state). `apt purge` cleans `/etc`. Your data in `~/.config`, `~/.local/share` and `~/.cache` **always stays intact** unless you use Omninstall's Root Cleanup.
- **Can I have two versions at once?**: **No**. The packaging system only allows one active version of the package.
- **Where does the trust come from?**: GPG cryptographic signatures of the Linux Mint and Ubuntu repositories.

### 2. Sandbox Family (Flatpak, Flathub)
- **What does it touch on the system and where does it leave files?**: It does not touch `/usr` or `/etc`. It installs to `/var/lib/flatpak` (system installation) or `~/.local/share/flatpak` (user installation). Data is stored in `~/.var/app/<app.id>/`.
- **Who updates it?**: `flatpak update` and the Mint Update Manager.
- **Does it need sudo, and why?**: `--system` may require authorization; `--user` **does not require sudo**.
- **What is left when you uninstall?**: `flatpak uninstall` leaves the data in `~/.var/app/`. With `flatpak uninstall --delete-data` or the Omninstall tool, it is removed 100%.
- **Can I have two versions at once?**: **Yes**, if they are on different *branches*.
- **Where does the trust come from?**: Flathub verifies authorized developers (blue badge).

### 3. Portable Family (AppImage, Tarballs)
- **What does it touch on the system and where does it leave files?**: Everything lives in user space: `~/.local/bin/`, `~/.local/share/apps/` and `~/.local/share/applications/`.
- **Who updates it?**: By hand or through Gear Lever / Omninstall.
- **Does it need sudo, and why?**: **No**. It runs with your own user's privileges.
- **What is left when you uninstall?**: Delete the executable file, the folder and the `.desktop` file. Zero leftovers on the system.
- **Can I have two versions at once?**: **Yes**, just by renaming the files (e.g. `app-v1.AppImage` and `app-v2.AppImage`).

---

## Rosetta Stone: Equivalents Across Distributions

| Operation | Linux Mint / Ubuntu / Debian | Fedora / RHEL | Arch Linux / Manjaro | openSUSE | Alpine Linux |
|---|---|---|---|---|---|
| **Search** | `apt search <pkg>` | `dnf search <pkg>` | `pacman -Ss <pkg>` | `zypper se <pkg>` | `apk search <pkg>` |
| **Install** | `apt install <pkg>` | `dnf install <pkg>` | `pacman -S <pkg>` | `zypper in <pkg>` | `apk add <pkg>` |
| **Install a local file** | `apt install ./app.deb` | `dnf install ./app.rpm` | `pacman -U ./app.pkg.tar.zst` | `zypper in ./app.rpm` | `apk add --allow-untrusted ./app.apk` |
| **Simple uninstall** | `apt remove <pkg>` | `dnf remove <pkg>` | `pacman -R <pkg>` | `zypper rm <pkg>` | `apk del <pkg>` |
| **Complete uninstall (purge)** | `apt purge <pkg>` | `dnf remove <pkg>` | `pacman -Rns <pkg>` | `zypper rm -u <pkg>` | `apk del <pkg>` |
| **Refresh indexes** | `apt update` | `dnf check-update` | `pacman -Sy` | `zypper ref` | `apk update` |
| **Upgrade the whole system** | `apt upgrade` | `dnf upgrade` | `pacman -Syu` | `zypper dup` | `apk upgrade` |
| **Remove orphans** | `apt autoremove --purge` | `dnf autoremove` | `pacman -Qtdq \| pacman -Rns -` | `zypper rm -u` | Not applicable |
| **Who owns this file?** | `dpkg -S /path` | `rpm -qf /path` | `pacman -Qo /path` | `zypper se -f /path` | `apk info -W /path` |
| **Simulate without changing anything** | `apt install -s <pkg>` | `dnf --assumeno <pkg>` | `pacman -Sp <pkg>` | `zypper --dry-run in <pkg>` | `apk add --simulate <pkg>` |
