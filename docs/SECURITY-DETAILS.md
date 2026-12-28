# Omninstall security

🇬🇧 **English** · 🇪🇸 [Español](SEGURIDAD.md)

> The owner's rule: **THIS PROJECT MUST MEET THE LATEST AND HIGHEST SECURITY AND CYBERSECURITY STANDARDS AVAILABLE
> TODAY.** No serious party can promise anything "invulnerable"; what it can deliver is defense in depth, current
> standards, auditing backed by tests and no secrets in the code. Omninstall 2.0 review: 2026-12-21. When something listed as
> still missing gets fixed, move it to "What is already in place" with its file and its test. Short English summary for
> GitHub: `SECURITY.md`.

Omninstall installs software: its local server prepares commands that run on the PC, some of them through `pkexec` (root).
Any flaw here amounts to running code on the user's machine.

## Attack surface

| Entry point | Who can reach it | File |
|---|---|---|
| Server on `127.0.0.1:52520` (UI + API) | processes on this PC; websites open in the browser (CSRF, DNS rebinding) | `backend/server.py` |
| Files that are dropped in or downloaded (`.deb`, `.sh`, `.tar.*`, `.exe`, `.apk`…) | whoever made that file | `backend/formats.py`, `inspector.py`, `linux.py`, `windows.py` |
| Data from stores and repos (names, descriptions, icons from APT, Flathub, winget, F-Droid, GitHub) | whoever controls that store or repo | `backend/store.py`, `links.py`, `ui/app.js` |
| Downloaded engines (Wine, winecx, LinDobe, Lunaria, Darling, APK Starter, dockur) | their authors and their release process | `windows.py`, `adobe.py`, `android.py`, `apple.py` |
| CLI `bin/omninstall` | the user | `bin/omninstall` |

## Reference standards

- **OWASP ASVS 5.0**: V1 (injection and output encoding), V3 (frontend: CSP, frames), V4 (API), V5 (uploads and
  archives), V8 (authorization), V15 (secure code).
- **OWASP Top 10:2025**: A01 broken access control, A05 injection, A06 insecure design, A08 software integrity failures.
- **CWE-78** (OS commands), **CWE-352** (CSRF against `localhost`), **CWE-22** (tar slip), **CWE-59** (link following),
  **CWE-494** (unverified downloads).

## What is already in place (Omninstall 2.0, each with its test in `tests/test_omninstall.py`)

- **There is no `/api/exec`**: the page only sends the app card id and the install route id; the server rebuilds the
  commands → `server.py` (`SUBJECTS`, `api_install`). Test `TestSeguridad.test_no_hay_api_exec`.
- **Only from its own window**: `127.0.0.1`; `Host`, `Origin` and `Sec-Fetch-Site` are checked; random session token in
  `X-Omninstall-Token`; the window receives it through a single-use ticket that expires after 60 s → `server.Handler.allowed`,
  `authed`, `hello`. Tests `test_sin_token_401`, `test_host_ajeno_403`, `test_origin_ajeno_403`,
  `test_cross_site_403`, `test_ticket_un_solo_uso`, `test_ticket_pide_token`.
- **Only you, not other users of the PC**: the system is asked who owns each connection (`/proc/net/tcp`); if it is not yours, it
  is closed without an answer → `server.whose`. And the window gets its ticket through its input, not in the process list.
  Tests `test_otro_usuario_del_pc_no_entra`, `test_la_ventana_no_ensena_su_tique`.
- **Root only installs what you looked at**: a `.deb`, `.rpm`, Snap… is first copied to a folder of root, and that copy is
  installed only if its SHA-256 is the one on the card, even if another program changes the file while you type the password →
  `core.checked`. Test `test_root_instala_solo_lo_que_se_miro`.
- **Private token**: `$XDG_RUNTIME_DIR/omninstall/server.json` with mode 600 inside a 700 folder → `server.write_run`. Test
  `test_ficheros_de_arranque_privados`.
- **Headers**: strict CSP (`script-src 'self'`, no `unsafe-eval`), `X-Frame-Options: DENY`, `nosniff`,
  `no-referrer`, no CORS. Test `test_cabeceras`. Files under `ui/` cannot escape their folder
  (`test_no_sale_de_ui`).
- **Quoted commands**: every package name goes through `system.VALID`; commands are argument lists without a shell and,
  when they run as root, they are joined with `shlex.join` into a single `pkexec` → `core.as_root`. Tests
  `test_as_root_cita`, `test_quitar_solo_nombres_validos`, `TestDistros.test_ordenes_de_instalar`.
- **HTML without injection**: the page builds everything with `textContent` (`h()` in `ui/app.js`); icons are accepted
  only with `https:` or `data:image`.
- **Archives that cannot escape**: in-house readers for tar, cpio, zip and 7z; they reject `..`, links pointing outside
  and writes through links; absolute paths stay inside; no setuid; limits on size and on number of files →
  `formats.extract_*`. Chained links that end up outside are always deleted, even when extraction fails halfway
  (`formats._links`), and free space is measured before writing. Tests `TestExtraccion.*`,
  `test_enlaces_encadenados_que_se_salen`, `test_no_llena_el_disco`.
- **Nothing downloaded is executed to inspect it**: ELF (including its libraries, without `ldd`), PE, deb, rpm, Arch,
  apk and AppImage (with `unsquashfs` and an offset) are read as data → `formats.py`, `linux.missing_libs`. Test
  `test_elf_needed_sin_ejecutar`.
- **Download integrity**: HTTPS only; SHA-256 from GitHub (`digest`), from winget (`InstallerSha256`) and for the
  engines; on a mismatch the file is deleted → `core.download`, `core.fetch`. Test `test_descarga_solo_https`. The
  Windows engine and the DirectX of the games (DXVK, vkd3d-proton) have their version and their SHA-256 written in the
  code (`windows.WINE`, `directx.py`): the version that was tried is used, not the last one to appear. The Office engine
  refuses to download without a published SHA-256. Tests `test_motor_probado_y_no_el_ultimo`, `TestDirectX`. The DLLs of
  DirectX are copied from inside the box: a link left there cannot lead them out.
- **Whole catalogues are data from outside too**: they come over HTTPS from their official address and are read in a process
  of its own (`python3 -I`, 2 GB of memory at most, no more than 250 MB unpacked), away from the server; only names, texts
  and ids with a valid form stay. What is installed is checked again at its source: winget and Homebrew give the
  SHA-256 (when a Mac app has none, its card says so) and F-Droid signs → `catalog.py`, `digest.py`, `store.cask_steps`.
  Tests `TestCatalogo`.
- **An update is an installation like any other**: the registry keeps only where the app came from; the version, the file and
  its SHA-256 are asked for again, dangerous things stop it, and an older `.deb` never replaces a newer one →
  `upkeep.renew_job`, `linux.routes`. Test `test_un_deb_mas_viejo_que_el_que_hay`.
- **Scripts never run as root**, and their dangerous lines (`curl | sudo sh`, `rm -rf /`…) are shown beforehand →
  `linux.script_routes`, `inspector.DANGER`. Test `test_script_peligroso`. The same applies to `.bat`, `.cmd`, `.ps1`,
  `.vbs` and `.reg` (formatting, wiping drives, `iex`/`DownloadString`, disabling the antivirus, touching `Z:`, `Run`
  keys) → `inspector.DANGER_WIN`. Test `test_scripts_de_windows`.
- **Anything dangerous requires explicit confirmation**: in the window (`confirm`, with no green button and no
  "Recommended" label), on the server (`api_install` requires `confirmed: true`) and in the CLI (`--yes`); a file
  downloaded from a link that turns out to be dangerous is never installed automatically → `core.inspect_steps`. Test
  `test_lo_peligroso_pide_confirmacion`.
- **7-Zip confined**: version 23.01 shipped by Ubuntu/Mint has known flaws (links that write outside the target during
  extraction, CVE-2025-55188; Zstandard, CVE-2024-11477). Listing and extracting run in `bwrap` with the system
  read-only, no network and write access only to their destination; on top of that, links pointing outside are deleted
  → `jail.box`, `extract_7z`, `list_7z`. Test `TestCaja.test_7zip_encerrado`.
- **No box, no run**: Ubuntu 24.04 (and some Mint 22) forbids bubblewrap to whatever you open from the menu
  (`kernel.apparmor_restrict_unprivileged_userns`). Windows programs, builds and 7-Zip refuse to run there
  (`jail.Closed`) until you turn isolation on, once, with your password: root installs its own copy of `bwrap`
  (renewed when the system updates its own) and Ubuntu's profile for it, under a name only Omninstall uses, so other
  programs gain nothing; what runs inside has no capability. `omninstall setup --remove` deletes both →
  `system.box_on`, `box_off`. Tests `TestSinCaja`.
- **What goes into the box**: only the variables on a list (`jail.ENV`: no tokens, no keys, no session bus), set before
  `bwrap` starts so that they cannot be read in `/proc/1/environ` either. Tests `TestCajaPiezas`.
- **Nothing huge without asking**: the CLI and downloads from links never choose on their own a route that brings up an
  entire system (`links.MACHINES`: virtual machine, Boxes, QEMU, Waydroid, Darling, container) or a manual one →
  `links.automatic`. Test `test_nunca_una_maquina_virtual_sin_pedirla` (previously, `omninstall install` on an ISO installed
  GNOME Boxes on its own).
- **Flatpak runtimes**: those that arrive with an app are recorded (`flatpak-runtimes.json`) and removed once nothing
  uses them anymore; the ones the user already had, never → `linux.drop_unused_runtimes`. Test
  `test_runtimes_de_flatpak_se_van_con_la_app`.
- **Installing split APKs as root**: the script only reads regular files (not links) owned by the user themselves →
  `android.SPLIT_INSTALL`.
- **System images left untouched**: QEMU boots disks with `snapshot=on` and ISOs as read-only CDs; Boxes and DOSBox run
  as Flatpak (DOSBox only sees the program's folder) → `windows.qemu_steps`, `boxes_steps`, `dos_steps`.
- **Settings**: `POST /api/settings` only accepts a boolean `donate_hidden` (the date is set by the server); the donation URL
  (`core.DONATE_URL`, only shown if it is `https://`), the wallets and the QR code live in the code, and the tests keep
  their fingerprint: a changed address does not pass. Tests `test_ajustes_de_donaciones`, `test_carteras_de_donaciones`.
- **Bodies with a forged length** (negative or non-numeric `Content-Length`) are rejected with 400. Test
  `test_longitud_falsa`.
- **The server does not run as root** (unless `OMNINSTALL_ALLOW_ROOT` is set) and root is obtained only through `pkexec`,
  per task → `server.main`, `core.as_root`.
- **Removal only deletes what belongs to Omninstall**: paths inside the Omninstall folders and recorded in its registry →
  `core.ours`, `core.remove_paths`. Tests `test_registro_y_borrado_seguro`, `test_ours`.
- **Menu entries correctly quoted** (Desktop Entry specification, no line breaks in `Name`) → `core.exec_quote`,
  `core.desktop_entry`. Tests `test_exec_quote`, `test_acceso_del_menu`.
- **Uploads** in chunks, with a sanitized name, a unique folder and a 64 GB cap with free space checked; uploads older
  than one day are deleted at startup → `server.api_upload`. Test `test_subida_con_nombre_peligroso`.
- **Virtual machines** (Windows and macOS): ports bound only to `127.0.0.1` → `windows.vm_steps`, `apple.mac_vm_route`.
- **Opening a file in the real Windows:** that Windows only sees its shared folder (`~/Omninstall-Windows`), never the rest of
  your PC. Omninstall copies the file there and leaves a `.json` order with its name; a script that Windows only reads while it
  is being installed (`windows.OEM`, mounted read-only) picks it up, copies the file to its Downloads and opens it. The order
  holds file names only, no paths or commands. Since that Windows writes to the folder too, Omninstall never follows a link
  found in it → `windows.order`, `win_name`. Test `test_el_windows_de_verdad_abre_solo_tu_archivo`.
  With SELinux (Fedora), its folders are labelled for that container and no other, and the script that sets up its Samba
  (`windows.VM_HOOK`) is mounted read-only. Test `test_lo_que_envias_a_un_windows_encendido_se_ve_al_momento`.
- **“Run” skips no check:** what needs no installation goes through the same card, warnings and confirmation, and opens as
  isolated as what is installed. A whole Windows (40 GB) is never created without a yes → `server.other_way`. Tests
  `test_instalar_o_ejecutar`, `test_ejecutar_y_windows_de_verdad_en_la_ventana`.
- **Uninstaller** (`backend/uninstaller.py`): the page only sends an id and a single-use voucher (15 min) holding the keys
  of the leftovers found by the preview, never paths or commands; the package manager simulates first and refuses
  anything essential (`PROTECTED`, required/important priority, Essential; removing `nemo` used to take Cinnamon with
  it); leftovers only come from the home folder, never links, mount points or the standard desktop folders (`NEVER`),
  and they go to the Trash (freedesktop specification); large ones (> 500 MB, or only partially measured) and those
  shared with another app are listed unchecked; system folders only as `/opt/<x>` or `/usr/local/bin/<x>` with no owning
  package, and unchecked. `/api/remove` and `/api/apps/remove` no longer exist. Tests `TestDesinstalador` (8) and
  `test_quitar_solo_nombres_validos`.
- **Damaged disk images** never reach a virtual machine: no disk signature → "damaged or encrypted", no routes; a disk
  with no installer says so before decompressing gigabytes. Tests `TestImagenesDeDisco`.
- **`.desktop` launchers without injection:** `exec_quote` strips control characters (a line break in the arguments of
  a Windows shortcut would add keys to the launcher) and `.lnk` files are cut at the first `\0`. Tests
  `test_exec_quote`, `test_acceso_directo_con_nulo`.
- **Nothing is left behind on uninstall:** a Wine engine that no app uses anymore is deleted (if `installed.json` cannot
  be read, nothing is deleted); downloads are also emptied from the command line. Test `test_motor_sin_uso_se_borra`.
- **What is ordered inside a container is not evaluated outside:** `distrobox` 1.7 (Ubuntu 24.04, Mint 22) puts the order
  between double quotes and evaluates it on your PC: a file named `$(something).rpm` would run that “something” out here.
  Only letters and numbers (base64) go through there, and they are read once inside → `linux.run_in_box`. Test `test_la_orden_llega_entera_al_contenedor`.
- **Podman leaves with the last container:** the packages Omninstall installed for “the real Windows” or for an app from another
  distro are removed with the last one, only if nobody (root included) has containers, images or volumes and no other package
  needs them. Tests `test_podman_se_va_con_el_ultimo_contenedor`, `test_root_unused`.
- **Your personal folders are private even without `user-dirs.dirs`:** an installer opened in “Downloads” only sees its own files.
  Test `test_carpetas_personales_sin_su_archivo`.
- **What you already had is never touched:** a Windows environment or Office installed by another program (its folder and
  its Wine engine) is never offered for patching nor removed as leftovers of another app → `uninstaller.kept_paths`,
  `is_kept`. The Office that was already there only goes from its own card: with Office closed, after showing everything that
  goes, and with a “yes” that the server checks too; its folder goes to the Trash and the engine stays if another program
  uses it → `office_steps`. Tests `test_el_windows_de_otro_no_se_toca`, `test_parche_nunca_recomienda_el_office_ajeno`,
  `test_carpetas_personales_nunca_toda_la_casa`, `test_el_office_que_ya_estaba_sale_y_se_puede_quitar`,
  `test_el_office_que_ya_estaba_no_se_va_con_otra_cosa`.
- **Cancelling, cutting off or answering «no» leaves things as they were:** if you close a Windows program's uninstaller, or say
  «no» in Steam, its data is not touched; while things are being taken back, a second «Cancel» does not cut it; half a copy does
  not stay on the disk; a PPA that is of no use is removed, and your changes in `/etc` are kept when installing or updating
  (`DPKG_FORCE`). Tests `test_desinstalador_de_windows_cancelado`, `test_juego_de_steam_que_no_se_quita`,
  `test_cancelar_dos_veces`, `test_subida_cortada_no_deja_nada`, `test_ppa_que_no_sirve_se_va`,
  `test_archivo_de_configuracion_editado`.
- **The command line does not guess:** a mistyped option does nothing (`remove vlc --dry-run` used to remove it) and only what
  has exactly that name is installed. Tests `test_orden_mal_escrita_no_hace_nada`,
  `test_terminal_solo_instala_lo_que_se_llama_asi`.
- **The list of installed apps is never lost:** a `.bak` copy, a lock between two Omninstall running at once and, if it gets
  damaged, it is set aside and the copy is restored → `core.Registry`. Tests `test_lista_danada_se_recupera`,
  `test_dos_omninstall_a_la_vez`.
- **Never old code after an update:** the server stores the SHA-256 fingerprint of its code; if it changed and nothing is
  running, it is renewed on opening. Test `test_tras_actualizar_no_queda_el_servidor_viejo`.
- **Windows programs in a sandbox** (`windows.sandbox`, `bwrap`): the installer and the program see the system
  read-only, their own Windows and, from your home folder, only Desktop, Downloads, Documents, Music, Pictures and
  Videos; never `~/.ssh`, browsers, keyrings, other disks (`/media`, `/mnt`) or the session bus. Each program is opened
  with a launcher inside its Windows that additionally exposes only the file you open with it. A
  second program of the same Windows joins the box that is already open. Tests `TestCaja`.
- **Building downloaded code in isolation** (`linux.build_jail`, `jail.box`): the project's scripts cannot see your home folder,
  they only write to the source tree and their own folder, and `make`/`configure` run without network. Test
  `TestCaja.test_compilar_aislado`.
- **F-Droid APKs with their signature**: each APK is verified against its `.asc` and F-Droid's key
  (`37D2 C987 … 1DBA 2E89`, published at f-droid.org/docs) in a throwaway keyring; without a valid signature it is not
  installed. Test `test_firma_de_fdroid`.
- **Uninstalling third-party Windows programs**: their uninstaller (the silent one, if it registers one) runs in the
  sandbox; registry text never passes through a command interpreter (`win_command`). Test `test_wine_registro`.

- **Files handed to a Flatpak app** (the ISO to Boxes, the `.apk` to APK Starter): the document portal keeps them
  granted even after the app is gone; when the app is removed, Omninstall revokes them (`linux.drop_documents`: if another
  app shares the file, it is only revoked for this one). Test `test_flatpak_se_va_con_sus_documentos`.

- **Adobe's programs** (`backend/adobe.py`): the installer is downloaded only from Adobe, over HTTPS, and the account is typed
  in its own window (Omninstall does not see it). LinDobe is verified against its SHA-256. It asks for your whole home folder
  and for running commands on the PC: before it opens for the first time, everything each version asks for is taken away and
  it only keeps Downloads, Pictures, Videos, Music and the graphics card; then what it holds is read again and, if anything
  is still open, it does not start (`adobe.close_box`). What Omninstall writes in that box (and in Office's Windows) never follows
  a link that a program left there towards a file of yours (`adobe.put`, `windows.own_dir`). Tests `TestAdobe`,
  `test_office_otra_vez_sin_salir_de_su_windows`.
- **Like any other program of the system** (`core.desktop_entry`, `core.new_types`): the name, the extensions and the arguments
  an outside program states go escaped into its menu entry; “Open with” never changes the program that already opened that type
  of file, and “Uninstall with Omninstall…” opens the window, which asks first. Tests `TestComoDelSistema`.

- **Drivers** (`backend/drivers.py`): looking only reads. Updates come from the distro's signed repositories and from the LVFS
  (`fwupd`), never from a website; the page sends the id of a piece and the server picks the packages from its own list
  (`install_steps` only accepts what the distro offers for that device); with apt, never if it would remove something else
  (`--no-remove`). What a device says of itself (a USB stick chooses its own name) loses its control characters. Tests
  `TestDrivers`.
- **Drivers on Windows and macOS** (`drivers/`): one readable file, without a server, that downloads no programs. Windows
  drivers come only from Windows Update (signed), after a copy of the one there was; the window opens nothing but `https://`
  pages. On a Mac, only `softwareupdate`. Texts that come from outside go into the page escaped.

- No secrets in the code; no external dependencies (standard library only).

## Remaining risks (outside Omninstall's control; this is how they are disclosed)

1. **Direct links `https://…/archivo` and portable apps**: HTTPS is required, but the website publishes no fingerprint
   to compare against; the app card says so ("Only install it if you trust that website"). The same goes for the
   package an `.appinstaller` points to.
2. **Community engines** (`winecx-bottles`, Kron4ek): verified against a SHA-256 (Kron4ek's, written in the code);
   before changing the pinned version, read its release notes and run `games.yml` and `windows.yml`.
3. **A Windows program can still use the network** and whatever you save for it in your personal folders: that is what
   it needs to work (Office signs in, an editor opens Documents). It cannot see the rest of your home folder.
   It also shares the X11 screen, like any X11 program: there, one window can read another's keys (Wayland does not allow
   it). For something you do not trust at all, use the virtual machine route.
   LinDobe keeps two permissions it needs to work: that same X11 screen, and running 32-bit programs (`--allow=multiarch`),
   which leaves more kernel calls within its reach.

4. **Darling shadows Linux's `/dev/shm`** every time it starts (it mounts a `noexec` tmpfs before isolating itself):
   programs opened before and after it no longer share that folder. Its app card says so; when Darling is removed,
   Omninstall removes its layers if they hold no files from other programs (`apple.SHM_LAYERS`) and, if they do, asks for a
   reboot. Test `test_capas_de_dev_shm_de_darling`.

## How to review again

- `python3 tests/test_omninstall.py` (no network, a few seconds) and `OMNINSTALL_NET=1 python3 tests/test_omninstall.py`.
- `grep -n "shell=True\|os.system\|innerHTML\|eval(" backend/*.py bin/omninstall ui/app.js` → nothing new without
  justification.
- Every piece of outside data that ends up in a command: validated (`VALID`, `slug`) and passed in an argument list.
