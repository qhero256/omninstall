# 🔌 The drivers of your PC: Windows, Mac and Linux

### 🇬🇧 English &nbsp;·&nbsp; [🇪🇸 Español](README.es.md)

A driver is the small program that lets your system use a part of the PC: the graphics card, the Wi-Fi, the sound…
Here you can see **every part, the driver it uses, its version, whose it is and whether it is up to date**, and update
them from the official source of each system. Looking never changes anything. It speaks the language of your system (12 of them).

| Your system | What to use |
|---|---|
| 🪟 **Windows** 10 or 11 | [`Omninstall-Drivers-Windows.cmd`](Omninstall-Drivers-Windows.cmd): one file, nothing to install |
| 🍎 **Mac** with macOS 11 or later | [`Omninstall-Drivers-Mac.js`](Omninstall-Drivers-Mac.js): one line in the Terminal, nothing to install |
| 🐧 **Linux** | The **Drivers** tab of [Omninstall](../README.md), or `omninstall drivers` |

> The full Omninstall app (installing and removing programs) is for Linux only. On Windows and Mac there is just this:
> the drivers.

## 🪟 Windows

1. Open [this page](Omninstall-Drivers-Windows.cmd) and click the **download** button (the arrow, top right).
2. Double-click the file you downloaded. If Windows warns you because it comes from the internet, choose
   **More info → Run anyway** (or **Run**).
3. A window opens with your devices. The ones with a problem or a newer driver come first.
4. To update: leave ticked the ones you want and click **Update the ticked ones**. Windows asks for permission.

Prefer one line? Open **PowerShell** and paste:

```powershell
irm https://raw.githubusercontent.com/qhero256/omninstall/main/drivers/Omninstall-Drivers-Windows.cmd -OutFile "$env:TEMP\Omninstall-Drivers.cmd"; & "$env:TEMP\Omninstall-Drivers.cmd"
```

**What it does before changing a driver:** it asks Windows for a restore point and tells you if Windows did not make one,
and it keeps a copy of the driver you have in `C:\ProgramData\Omninstall\drivers`. If it cannot make that copy, it does
not touch that driver. A firmware is not updated while a laptop runs on battery.

**To go back:** *Device Manager → the device → Properties → Driver → Roll Back Driver*.

**Good to know:**

- New drivers come **only from Windows Update**: signed, and offered by Microsoft for exactly your device. No "driver
  packs" and no other websites.
- Makers sometimes publish a newer one on their own website (above all NVIDIA, AMD and Intel graphics). The button
  **Official site** takes you there; the file never downloads it for you.
- The drivers that belong to Windows are updated with Windows. If it has an update waiting, you are told.

<details>
<summary><b>From the terminal</b></summary>

```text
Omninstall-Drivers-Windows.cmd --list [--all]     the list (--all: the internal pieces too)
Omninstall-Drivers-Windows.cmd --json             the same, for other programs
Omninstall-Drivers-Windows.cmd --update [ID…]     install what Windows Update offers: everything, or only those
                                    [--yes]       do not ask · [--pause] wait for a key at the end
```
</details>

## 🍎 Mac

1. Open the **Terminal** (press <kbd>⌘</kbd> + <kbd>Space</kbd>, type `Terminal`, press <kbd>Enter</kbd>).
2. Paste this line and press <kbd>Enter</kbd>:

```bash
curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/drivers/Omninstall-Drivers-Mac.js | osascript -l JavaScript -
```

3. In half a minute a page opens with your devices, and a message says what to do.

**Good to know:**

- On a Mac, Apple's drivers come **inside macOS** and are updated with it: *System Settings → General → Software Update*.
  They cannot be updated one by one, and no program can do it honestly.
- What can be added are the drivers of **other brands** (sound cards, printers, virtual disks…). You see which ones there
  are, who signed them and whether macOS is using them. Each one is updated by the application of its maker.
- A new macOS (a change of version, such as 15 → 26) is shown apart: you do not need it to have your drivers up to date.

<details>
<summary><b>From the terminal</b></summary>

```text
osascript -l JavaScript Omninstall-Drivers-Mac.js --list [--all]     the list (--all: the internal pieces too)
osascript -l JavaScript Omninstall-Drivers-Mac.js --json             the same, for other programs
osascript -l JavaScript Omninstall-Drivers-Mac.js --update [--yes]   install the drivers Apple offers for your devices
```
</details>

## 🐧 Linux

Open the **Drivers** tab of Omninstall, or use the terminal:

```text
omninstall drivers                the list: each device, its driver, its version and its state
omninstall drivers --check        ask your repositories for new versions first
omninstall drivers --update       update the drivers from the official repositories of your distro
omninstall drivers --firmware     update the firmware of your devices (BIOS, disks, docks…) with fwupd [--yes]
omninstall drivers --notify=on    tell me once a week if there is something new (--notify=off to stop)
```

- Where the distro allows it (Debian, Ubuntu, Mint, Fedora, openSUSE, Alpine, Void…), **only the drivers** are updated. On
  Arch, and on systems that are one whole image (Silverblue…), a single part cannot be updated without the rest: the whole
  system is updated, and you are told before.
- The kernel you are using stays installed: if something goes wrong, choose it when the PC starts (*Advanced options*).
- On Debian, Ubuntu and Mint, an update that would remove other packages is not made, and you are told which package holds
  it back.

## 🎯 How accurate is it?

- **It asks the system, not a database.** What each device uses comes from Windows (WMI), from macOS (`ioreg`) or from
  the Linux kernel itself (`/sys`).
- **"Up to date" is only said after checking.** If the question could not be asked (no internet, old lists), it says
  *not known*.
- **It is tested on real systems with every change:** [GitHub runs it](../.github/workflows/drivers.yml) on Windows, on
  macOS and on seven Linux distros, and compares the list, device by device, with the system's own tools (`Get-PnpDevice`,
  `ioreg`, `lspci`). One difference and the test fails.
- **It sends nothing to anybody.** It only asks Microsoft, Apple or your distro whether there is something new, the same
  way your system does.

Something wrong or missing? [Tell us](https://qhero.net/contactanos/).

## 📜 License

GPL-3.0, no warranty, like the rest of [Omninstall](../README.md), by [Qhero](https://qhero.net). Legal notice:
[LEGAL.md](../LEGAL.md). Windows, macOS and the other names belong to their owners; this project is not affiliated with
them.
