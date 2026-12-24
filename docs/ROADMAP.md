# Roadmap

🇬🇧 **English** · 🇪🇸 [Español](ROADMAP.es.md)

## ✅ 1.x (2026-11): the Linux Mint installer

Drop `.deb`, AppImage, `.tar.gz`, `.sh` and `.flatpakref`; APT/Flathub store; cleaning and diagnosis.

## ✅ 2.0 (2026-12): anything on any Linux

- Backend rewritten without `/api/exec`: cards and routes built on the server, session token from a one-time ticket.
- Any distro: apt, dnf, yum, zypper, pacman, apk, xbps, eopkg, emerge, rpm-ostree, transactional-update and Nix;
  packages of another distro as a portable app or in a container (distrobox).
- Own readers (nothing is run) for deb, rpm, Arch, Alpine apk, AppImage, ELF, PE, `.lnk`, Android APK.
- Windows: portable Wine with one prefix per app, isolated with `bwrap`, silent installers, components,
  Microsoft 365 (winecx + ODT, experimental), Bottles and real Windows in a window.
- Photoshop and the other Adobe programs with their official installer (LinDobe, experimental).
- Android: APK Starter, Waydroid, Lunaria, `.aab` with bundletool. Apple: Lunaria, Impactor, Darling, macOS in a window.
- GitHub (latest release with SHA-256, or build it in `bwrap`), PPA, Flathub, F-Droid (GPG signature), Google Play,
  websites as apps.
- One search across the distro, Flathub, winget, F-Droid, Homebrew (Mac), Snap, AppImage and Arch, and the whole catalogue of each system.
- What Omninstall brought from Windows, Android, Adobe or GitHub is brought up to date from *Up to date*.
- Uninstaller for the whole PC with a preview and leftovers to the Trash; removing Omninstall leaves no trace.
- Install and remove Omninstall with one command (`curl … | sh`).
- The drivers of the PC: list, state, updates, firmware and a weekly reminder on Linux; a file of their own for Windows and macOS.
- New interface (es/en, light/dark, Pro mode), WebKitGTK window, CLI and «Open with».
- 300+ tests and 6 real distros (Fedora, Arch, openSUSE, Alpine, Void, Debian) installing and removing with Omninstall.

## 🔜 Next

1. **Test on a real PC what has not been tested yet:** Windows and macOS in a window, Impactor (with an iPhone),
   Lunaria, Bottles and Steam.
2. **Package Omninstall**: its own Flatpak (with `flatpak-spawn --host`) and minimal `.deb`/`.rpm`.
3. **Snapshot before touching the system** (Timeshift or Snapper if present) in Pro mode.
