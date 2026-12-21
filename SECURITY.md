# Security policy

Omnis installs software and runs commands on your computer, some of them as root. Security is the first rule of
the project: when in doubt, the safer option wins.

## Reporting a problem

Please **do not open a public issue** for a vulnerability. Use GitHub's *Report a vulnerability* button (Security →
Advisories) on this repository. Include what you did, what happened and, if you can, a proof of concept. You will get an
answer within a week; fixes for confirmed problems come first, before any new feature.

## Threat model

| Who | Wants to | What stops them |
|---|---|---|
| Any website you visit | Call the local API to install or run something (CSRF, DNS rebinding) | `127.0.0.1` only; `Host`, `Origin` and `Sec-Fetch-Site` checked; random session token on every call; one-time 60 s ticket to open the window; no CORS |
| Another program of your user | Read the session token | Token file in `$XDG_RUNTIME_DIR/omnis/` with mode `0600` (folder `0700`) |
| A malicious installer or archive | Write outside its folder, plant setuid files, exhaust the disk | Path traversal, absolute paths and escaping links refused; setuid/setgid dropped; size and file-count limits; extracted only by Omnis' own readers |
| A malicious file name, package name, repo or description | Inject shell commands or HTML | Names validated with strict patterns and quoted with `shlex`; the page uses `textContent` only; strict CSP (`script-src 'self'`) |
| A tampered download | Replace a program or engine | HTTPS only; SHA-256 verified when the project publishes it (GitHub, winget, engines); mismatches are deleted |
| A script that asks for root | Take over the system | Scripts are never run as root; dangerous lines (`curl \| sudo sh`, `rm -rf /`…) are shown before anything runs |

## Design rules

- There is **no endpoint that runs an arbitrary command**. The page sends only ids; the server rebuilds every command.
- Root is requested with `pkexec` (one graphical prompt per task) only for steps that need it. The server refuses to
  start as root.
- Installers are **inspected as data**: Omnis never executes a downloaded file to learn what it is (no `ldd`, no
  `--appimage-extract`).
- Removal deletes only paths inside the folders Omnis manages, and only what its registry says it created.
- Windows apps run in their own prefix; Windows and macOS virtual machines publish their ports on `127.0.0.1` only.
- 7-Zip, which parses untrusted discs and archives, runs inside a **bubblewrap jail** (read-only system, no network,
  writes only to its destination).
- Files flagged as **dangerous** (scripts that format disks, delete drives, download hidden code, add themselves to
  start-up…) need an explicit confirmation in the window, in the server and on the command line (`--yes`); a file
  downloaded from a link is never installed by itself when it is dangerous.
- Nothing huge is chosen automatically: a whole virtual machine is only created when you pick it.
- Wine is **not a sandbox**: a Windows program can read your home folder. Use Bottles (Flatpak) or the real Windows
  route for software you do not trust.

The detailed audit, in Spanish, with what is done and what is still pending in order of risk:
[docs/SEGURIDAD.md](docs/SEGURIDAD.md).
