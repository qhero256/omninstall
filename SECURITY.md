# Security policy

🇬🇧 **English** · 🇪🇸 [Español](SECURITY.es.md)

Omninstall installs software and runs commands on your computer, some of them as root. Security is the first rule of
the project: when in doubt, the safer option wins.

## Reporting a problem

Please **do not open a public issue** for a vulnerability. Use GitHub's *Report a vulnerability* button (Security →
Advisories) on this repository. Include what you did, what happened and, if you can, a proof of concept. You will get an
answer within a week; fixes for confirmed problems come first, before any new feature.

## Threat model

| Who | Wants to | What stops them |
|---|---|---|
| Any website you visit | Call the local API to install or run something (CSRF, DNS rebinding) | `127.0.0.1` only; `Host`, `Origin` and `Sec-Fetch-Site` checked; random session token on every call; one-time 60 s ticket to open the window; no CORS |
| Another user of the same PC | Use your open Omninstall | The system says who owns each connection: only yours are answered |
| Another program of your user | Change a package while you type your password | Root copies it first and installs the copy only if its SHA-256 is the one you were shown |
| Another program of your user | Read the session token | Token file in `$XDG_RUNTIME_DIR/omninstall/` with mode `0600` (folder `0700`) |
| A malicious installer, program or build script | Read your files (`~/.ssh`, browsers), write outside its folder, plant setuid files, exhaust the disk | Path traversal, absolute paths and escaping links refused; setuid/setgid dropped; size and file-count limits; extracted only by Omninstall's own readers; Windows programs, 7-Zip and builds run in bubblewrap |
| A malicious file name, package name, repo or description | Inject shell commands or HTML | Names validated with strict patterns and quoted with `shlex`; the page uses `textContent` only; strict CSP (`script-src 'self'`) |
| A tampered download | Replace a program or engine | HTTPS only; SHA-256 verified when the project publishes it (GitHub, winget, engines) and F-Droid's GPG signature for APKs; mismatches are deleted |
| A script that asks for root | Take over the system | Scripts are never run as root; dangerous lines (`curl \| sudo sh`, `rm -rf /`…) are shown before anything runs |

## Design rules

- There is **no endpoint that runs an arbitrary command**. The page sends only ids; the server rebuilds every command.
- Root is requested with `pkexec` (one graphical prompt per task) only for steps that need it. The server refuses to
  start as root.
- Installers are **inspected as data**: Omninstall never executes a downloaded file to learn what it is (no `ldd`, no
  `--appimage-extract`).
- Removal deletes only paths inside the folders Omninstall manages, and only what its registry says it created.
- The uninstaller only acts on what its preview found (an id and a one-use token, never a path from the page), refuses
  packages the system needs, and moves leftovers from your home folder to the Trash instead of deleting them.
- Windows apps run in their own prefix; Windows and macOS virtual machines publish their ports on `127.0.0.1` only.
- 7-Zip, which parses untrusted discs and archives, runs inside a **bubblewrap jail** (read-only system, no network,
  writes only to its destination).
- Files flagged as **dangerous** (scripts that format disks, delete drives, download hidden code, add themselves to
  start-up…) need an explicit confirmation in the window, in the server and on the command line (`--yes`); a file
  downloaded from a link is never installed by itself when it is dangerous.
- Nothing huge is chosen automatically: a whole system (virtual machine, Boxes, QEMU, Waydroid, Darling, a distro
  container) only starts when you pick it. Flatpak runtimes Omninstall brought leave with the last app that used them.
- Windows programs and their installers run in a **bubblewrap sandbox**: read-only system, their own Windows and, from
  your home, only Desktop, Downloads, Documents, Music, Pictures and Videos (plus the file you open with them). They
  never see `~/.ssh`, browsers, keyrings, other disks or the session bus.
- Source code is **built in a sandbox** too: build scripts cannot see your home folder and `make`/`configure` get no
  network. F-Droid APKs are checked against **F-Droid's GPG signature** before installing.
- **No sandbox, no run**: where the system blocks bubblewrap (AppArmor in Ubuntu 24.04 and in some Mint 22), none of the
  three is executed until you turn it on with your password, once. Root then leaves a copy of bubblewrap that only
  Omninstall uses, with Ubuntu's own profile for it (what runs inside gets no capability); it leaves with Omninstall.
- A failed or cancelled task **leaves nothing behind**: what it added to Omninstall's folders is removed.

The detailed audit, with what is done and the risks that remain:
[docs/SECURITY-DETAILS.md](docs/SECURITY-DETAILS.md).
