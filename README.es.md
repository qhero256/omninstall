<div align="center">

<img src="desktop/omnis-icon.svg" width="110" alt="Logo de Omnis">

# Omnis

**Instala lo que sea en cualquier Linux, desde una sola app visual.**
Paquetes de cualquier distro · programas de Windows y Microsoft Office · apps de Android · apps de Apple · repos de GitHub · webs

[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-2ed573.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-22c7d6.svg)
![Dependencias: ninguna](https://img.shields.io/badge/dependencias-ninguna-2ed573.svg)
![Linux](https://img.shields.io/badge/Linux-cualquier%20distro-f5a524.svg)

[English](README.md) · [Seguridad](SECURITY.md) · [Arquitectura](docs/ARCHITECTURE.md)

<img src="docs/img/home-es.png" width="860" alt="Pantalla de inicio de Omnis: suelta cualquier instalador o busca en todas las tiendas a la vez">

</div>

---

## Por qué Omnis

En Linux, instalar un programa puede ser un `.deb`, un `.rpm`, un AppImage, un Flatpak, un `.tar.gz` que hay que
descomprimir a mano, un script `curl | sh` o un PPA. Un programa de Windows necesita Wine; una app de Android, un
emulador. Cada uno tiene sus órdenes, su forma de actualizarse y su forma de dejar restos.

**Omnis lo junta todo en una ventana.** Sueltas el archivo (o buscas el nombre, o pegas un enlace). Omnis averigua
qué es, responde seis preguntas claras sobre él y te ofrece las mejores formas de instalarlo **en tu distro**, la
mejor primero. Pulsas **Instalar**. No escribes ninguna orden.

- 🖱️ **Un clic, cualquier formato.** `.deb` `.rpm` `.pkg.tar.zst` `.apk` `.AppImage` `.flatpak(ref)` `.snap` `.tar.*`
  `.zip` `.7z` `.rar` `.run` `.sh` `.jar` tipos de letra · `.exe` `.msi` `.msix` `.appx` `.appinstaller` `.bat` `.cmd`
  `.ps1` `.vbs` `.reg` `.msp` `.msu` `.cab` programas de MS-DOS · `.apk` `.xapk` `.apks` `.apkm` `.aab` · `.dmg` `.pkg`
  `.ipa` · sistemas operativos: `.iso` `.img` `.vhd(x)` `.qcow2` `.vmdk`.
- 🐧 **Cualquier distro.** apt, dnf, zypper, pacman, apk, xbps, eopkg, emerge, rpm-ostree, transactional-update y Nix.
  Un paquete hecho para otra distro también se instala: como app portátil o en un contenedor de su propia distro.
- 🪟 **Apps de Windows,** cada una en su propio «Windows» de Wine, que se borra entero al quitar la app.
  **Microsoft 365** incluido, y un Windows de verdad en una ventana para lo que Wine no pueda abrir.
- 🤖 **Apps de Android** como apps normales de Linux, sin emulador, o un Android completo con Waydroid.
- 🍎 **Apps de Apple:** apps y juegos de iPhone/iPad, instalar un `.ipa` en tu propio iPhone, programas de macOS o un
  macOS completo.
- 🐙 **Repos de GitHub:** pega `usuario/repo` y Omnis elige el archivo correcto de la última versión para tu PC,
  comprueba su SHA-256 y lo instala. Si no hay nada listo para instalar, puede compilar el código.
- 🔎 **Una búsqueda en todas las tiendas:** los repositorios de tu distro, Flathub, el catálogo de Windows (winget,
  unas 17 000 apps) y F-Droid, unidos en un resultado por app.

## Capturas

| Busca en todas las tiendas a la vez | Todas las formas de instalarlo, la mejor primero (el Modo Pro enseña las órdenes) |
|---|---|
| <img src="docs/img/search-es.png" alt="Resultados de APT, Flathub, winget y F-Droid unidos"> | <img src="docs/img/detail-es.png" alt="Ficha de instalación con las vías y las órdenes exactas"> |

## Instalar

Necesitas **Python 3.8 o más nuevo** (lo traen todas las distros actuales) y nada más.

```bash
git clone https://github.com/<tu-usuario>/omnis.git ~/.local/share/omnis-app
cd ~/.local/share/omnis-app
./install.sh
```

`install.sh` solo añade Omnis a **tu** menú y a «Abrir con…» para los instaladores (sin root, nada en el sistema).
Abre **Omnis** desde el menú o escribe `omnis`. Para quitarlo: `./install.sh --remove`.

> [!TIP]
> **Ayudas opcionales.** Omnis ofrece instalar lo que necesite cada vía cuando la eliges. Conviene tener:
> `flatpak` (la mayoría de apps), `zenity` (elegir archivos), `unsquashfs` (iconos de AppImage), `7z` (discos de Windows).
> La ventana usa WebKitGTK si está instalado (`gir1.2-webkit2-4.1`); si no, se abre en tu navegador en modo app.

## Qué instala y cómo

Cada archivo recibe varias **vías**, marcadas como *Recomendada*, *Buena*, *Experimental* o *Manual*. Una vía que no
puede funcionar en tu PC sale en gris, con el motivo.

| Le das a Omnis | Vías que ofrece (la mejor primero) |
|---|---|
| Un nombre (`vlc`, `notepad++`, `telegram`) | Flatpak · paquete de tu distro · versión de Windows (winget) · versión de Android (F-Droid) |
| `.deb` / `.rpm` / `.pkg.tar.zst` / `.apk` de **tu** distro | Gestor de paquetes (resuelve dependencias) · app portátil |
| Esos mismos archivos de **otra** distro | App portátil, sin contraseña · contenedor de su distro (distrobox) |
| `.AppImage` | App portátil con acceso en el menú e icono (funciona sin FUSE) |
| `.flatpak`, `.flatpakref`, `.flatpakrepo`, `.snap` | Flatpak / Snap |
| `.tar.gz`, `.zip`, `.7z`, un programa suelto | Su carpeta en `~/.local/share/omnis/apps`, acceso en el menú y orden en `~/.local/bin` |
| Código fuente (`cargo`, `go`, `meson`, `cmake`, `configure`, `make`, `pyproject`, `npm`) | Compilarlo en su propia carpeta, nunca en el sistema |
| Scripts `.sh` / `.run` | En una ventana de terminal, o aquí mismo; **nunca como root**, y antes se señalan las líneas peligrosas |
| `.exe` / `.msi` / `.iso` con un programa | Wine (instalación silenciosa y, si hace falta, con ventanas) · Bottles · Windows real en una ventana |
| `.msix` / `.appx` / paquetes múltiples / `.appinstaller` | Desempaquetado en su propio «Windows» de Wine (apps de escritorio) · Windows real (apps UWP) |
| `.bat` / `.cmd` / `.ps1` / `.vbs` | Se ejecuta en su propio «Windows» de Wine (para `.ps1` se añade PowerShell para Wine) · Windows real |
| Parches `.reg` / `.msp` | Se aplican a la app de Windows a la que pertenecen · actualizaciones `.msu`: solo Windows real |
| Programas de MS-DOS (`.exe` sin cabecera PE, `.com`) | DOSBox Staging (Flatpak) con acceso en el menú |
| Sistemas operativos: `.iso` / `.img` / `.vhd(x)` / `.qcow2` / `.vmdk` | Tu ISO de Windows instalado en una ventana (dockur) · GNOME Boxes · arrancarlo ya con QEMU, sin escribir en la imagen |
| `.apk` / `.xapk` / enlaces de Google Play o F-Droid | APK Starter (sin emulador) · Waydroid (APK divididos en una sola sesión) · Lunaria (juegos ARM) |
| `.aab` (Android App Bundle) | Se convierte en APK con bundletool de Google y se instala como arriba |
| `.ipa` / `.dmg` / `.pkg` | Lunaria (apps de iPhone) · Impactor (a tu iPhone) · Darling · macOS en una ventana |
| `usuario/repo` o cualquier URL de GitHub | El mejor archivo de la última versión, comprobado con su SHA-256 |
| `ppa:usuario/nombre` | Añade el PPA (familia Ubuntu) |
| Cualquier web `https://` | La convierte en app con su ventana y su icono |

### Programas de Windows y Microsoft Office

- **Programas:** cada app tiene su propio prefijo de Wine en `~/.local/share/omnis/windows/<app>`. Omnis descarga un
  Wine portátil ([Kron4ek/Wine-Builds](https://github.com/Kron4ek/Wine-Builds), wow64, sin librerías de 32 bits en el
  sistema), comprueba su SHA-256, lanza el instalador en silencio cuando sabe cómo (NSIS, Inno, MSI, WiX/Burn, Gen Digital/Icarus) y
  encuentra el programa por los accesos que crea el instalador. *Mis apps → Componentes* añade .NET, Visual C++,
  tipos de letra o DirectX.
- **Microsoft 365:** la vía *Office de escritorio* crea un prefijo de Windows 7 de 32 bits con el Wine de CrossOver
  ([winecx-bottles](https://github.com/arfshl/winecx-bottles)) y lanza **el instalador oficial de Microsoft** (Office
  Deployment Tool) con la versión que se sabe que funciona en Wine. Inicias sesión con tu propia licencia. Va marcada
  como *Experimental* porque Microsoft no la admite. La vía *Office en la web* es instantánea y funciona siempre. Si
  ya tienes Office instalado, Omnis lo encuentra y solo lo añade a *Mis apps*.
- **Cuando Wine no basta:** un Windows 11 de verdad en una ventana ([dockur/windows](https://github.com/dockur/windows),
  KVM). Sus puertos solo escuchan en `127.0.0.1`.

### Android y Apple

| | Vía | Notas |
|---|---|---|
| 🤖 | [APK Starter](https://github.com/Jimbambuli/apk-starter) | Apps de Android como apps normales de Linux, sin emulador. En X11 y Wayland. |
| 🤖 | [Waydroid](https://waydro.id) | Un Android completo. En X11 Omnis lo abre dentro de `cage`. |
| 🤖🍎 | [Lunaria](https://github.com/yui0/lunaria) | Juegos y apps ARM desde `.apk` e `.ipa`. |
| 🍎 | [Impactor](https://github.com/khcrysalis/Impactor) | Instala un `.ipa` **en tu iPhone** desde Linux. |
| 🍎 | [Darling](https://github.com/darlinghq/darling) | Programas de terminal de macOS (interfaz gráfica muy limitada). |
| 🍎 | [dockur/macos](https://github.com/dockur/macos) | Un macOS completo en una ventana (pide KVM y un procesador con AVX2). |

## Y además

- **Mis apps:** abre lo que instalaste con Omnis, con su versión y su descripción, y añade componentes de Windows
  (.NET, Visual C++, tipos de letra) a las apps de Windows.
- **Desinstalar:** todas las apps del PC en dos listas, *instaladas con Omnis* y *ya estaban en tu PC* (paquetes del
  sistema, Flatpak, Snap, programas de Windows dentro de Wine, juegos de Steam, AppImages y programas copiados a mano),
  con buscador, versión, descripción y tamaño. Antes de quitar nada ves exactamente qué se va: el gestor de paquetes lo
  simula y se niega lo que el sistema necesita (el escritorio, el núcleo, sudo…). Después busca los restos (ajustes,
  cachés, datos, arranque automático y accesos del menú) que son de esa app y de ninguna otra que siga instalada, y manda
  los que marques **a la Papelera**, así que un error se deshace. La tienda y las fichas dicen cuándo una app ya está
  instalada.
- **Al día:** las actualizaciones del sistema, de Flatpak y de Snap, con un clic.
- **Limpieza:** configuración que dejaron paquetes ya borrados, paquetes descargados, datos de Flatpak huérfanos,
  miniaturas. Solo se borra lo que marques.
- **Diagnóstico:** *«¿de dónde salió este programa?»* De cualquier orden o app te dice quién la instaló (apt, dnf,
  pacman, Flatpak, Snap, pipx, uv, cargo, npm, Homebrew, Nix, un AppImage…), quién la actualiza, dónde guarda sus datos
  y cómo quitarla.
- **Modo Pro:** enseña las órdenes exactas de cada vía antes de ejecutarlas, y el registro en vivo mientras corren.
- **Español e inglés**, tema claro y oscuro.

## Línea de órdenes

```text
omnis [ARCHIVO | ENLACE]   abre la ventana (con ese archivo o enlace)
omnis install OBJETIVO     instala desde la terminal: un archivo, un enlace, un repo de GitHub o un nombre
                           [--route=ID] elige la vía · [--yes] sigue con un archivo marcado como peligroso
omnis search TEXTO         busca en todas las tiendas
omnis list [--all]         apps instaladas con Omnis (--all: también las que ya estaban en el PC)
omnis remove NOMBRE|ID     la desinstala; sus restos van a la Papelera [--keep] los deja [--yes] confirma
omnis update | clean       pone el PC al día | lo limpia
omnis doctor               lo que Omnis ve en este PC
omnis setup [--remove]     añade (o quita) Omnis del menú y de «Abrir con»
```

## Seguridad

Omnis ejecuta órdenes en tu ordenador, así que está hecho para que sea difícil abusar de él:

- **No hay ningún punto de la API que ejecute «cualquier orden».** La página solo envía el id de lo que estás mirando y
  el id de la vía; el servidor reconstruye las órdenes. Todo dato de fuera (nombres de archivo, de paquete, de repo) se
  valida y se cita con `shlex`; la página crea su HTML solo con `textContent`.
- **Solo en local y solo desde su ventana.** El servidor escucha en `127.0.0.1`, comprueba `Host`, `Origin` y
  `Sec-Fetch-Site` (sin DNS rebinding ni peticiones de otras webs) y cada llamada necesita un token aleatorio de sesión.
  La ventana lo recibe con un ticket de un solo uso que caduca en 60 segundos.
- **Content-Security-Policy estricta**, `X-Frame-Options: DENY`, sin CORS.
- **Root solo cuando hace falta,** con `pkexec` (una contraseña gráfica por tarea); el servidor se niega a correr como
  root. Los scripts **nunca** se ejecutan como root.
- **Descargas solo por HTTPS,** comprobadas con el SHA-256 que publica cada proyecto; el archivo que no coincide se borra.
- **Los comprimidos no pueden salir de su carpeta:** se rechazan rutas con `..`, rutas absolutas y enlaces que salen;
  se quitan los bits setuid, y hay límites de tamaño y de número de archivos contra las «bombas».
- **Nada descargado se ejecuta para inspeccionarlo:** los instaladores se leen como datos (ELF, PE, deb, rpm, apk,
  AppImage, MSIX). Los discos y comprimidos que necesitan 7-Zip se abren dentro de una **jaula de bubblewrap**: sistema
  en solo lectura, sin red, y solo puede escribir en su carpeta de destino.
- **Programas de Windows en una caja de arena.** Cada uno (y su instalador) corre en bubblewrap: ve su propio Windows y
  tu Escritorio, Descargas, Documentos, Música, Imágenes y Vídeos; nunca `~/.ssh`, navegadores, llaveros ni otros discos.
  El código fuente se compila igual (y `make` sin red); las apps de F-Droid se comprueban con la firma de F-Droid.
- **Nada queda a medias:** un trabajo que falla o se cancela quita lo que añadió, y al desinstalar la última app de
  Windows también se va su motor de Wine; los runtimes de Flatpak que llegaron con una app se van con ella (nunca los tuyos).
- **Lo peligroso pregunta antes.** Los scripts que formatean discos, borran carpetas enteras, bajan código escondido o
  se dejan arrancando solos se marcan en rojo; instalarlos pide una confirmación expresa (en la ventana, en el servidor y
  `--yes` en la línea de órdenes), y un enlace nunca instala uno por su cuenta.
- **Nada enorme sin preguntar:** un sistema entero (máquina virtual, GNOME Boxes, QEMU, Waydroid, Darling, el contenedor
  de otra distro) nunca se elige solo.
- **Desinstalar no puede romper el PC:** la página solo elige entre lo que encontró la vista previa (un id y un vale de un
  solo uso, nunca una ruta); se niegan los paquetes que el sistema necesita; los restos van a la Papelera y solo desde tu
  carpeta personal; las carpetas grandes, o las que usa otra app, salen sin marcar.

Detalles y cómo avisar de un problema: [SECURITY.md](SECURITY.md) y [docs/SEGURIDAD.md](docs/SEGURIDAD.md).

## Sistemas

| Familia | Distros (ejemplos) | Gestor de paquetes |
|---|---|---|
| Debian | Debian, Ubuntu, Linux Mint, Pop!_OS, Zorin, elementary, MX | apt |
| Fedora / RHEL | Fedora, Nobara, RHEL, Rocky, Alma | dnf / yum |
| Atómicas | Fedora Silverblue/Kinoite, Bazzite, Bluefin, openSUSE MicroOS/Aeon | rpm-ostree / transactional-update (Omnis prefiere Flatpak y tu carpeta personal) |
| SUSE | openSUSE Tumbleweed y Leap | zypper |
| Arch | Arch, Manjaro, EndeavourOS, CachyOS, Garuda | pacman |
| Otras | Alpine, Void, Solus, Gentoo, NixOS | apk, xbps, eopkg, emerge, nix |

Omnis se desarrolla y se prueba en **Linux Mint 22.3** (x86_64). Las demás distros están cubiertas por pruebas que
simulan sus gestores de paquetes; los informes de uso real son muy bienvenidos. Funciona en x86_64 y ARM64 (las vías de
Windows y macOS piden x86_64).

## Cómo funciona

```mermaid
flowchart LR
  A[Ventana<br>ui/ + WebKitGTK] -- "id de la ficha + id de la vía<br>(token)" --> B[Servidor local<br>127.0.0.1]
  B --> C[inspector.py<br>lee el archivo como datos]
  C --> D[vías para este PC<br>linux · windows · android · apple · links · store]
  D --> E[Cola de trabajos<br>una tarea a la vez]
  E -- pkexec solo si hace falta --> F[(Tu sistema)]
  E --> G[(installed.json<br>lo que creó Omnis)]
```

Solo la biblioteca estándar de Python. El mapa del código está en [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```bash
python3 tests/test_omnis.py              # más de 90 pruebas sin red, unos segundos, no tocan nada tuyo
OMNIS_NET=1 python3 tests/test_omnis.py  # y además las que usan internet
TMPDIR=/dev/shm python3 tests/distros.py # Fedora, Arch, openSUSE, Alpine, Void, Debian: imágenes reales en bubblewrap
```

## Dónde queda cada cosa

| Qué | Dónde |
|---|---|
| Apps portátiles, AppImages | `~/.local/share/omnis/apps/` |
| Apps de Windows (un prefijo cada una) | `~/.local/share/omnis/windows/` |
| Motores (Wine, Lunaria…) | `~/.local/share/omnis/engines/` |
| Registro de lo que instaló Omnis | `~/.local/share/omnis/installed.json` |
| Accesos del menú / órdenes | `~/.local/share/applications/omnis-*.desktop` · `~/.local/bin/` |
| Descargas temporales (se vacían tras cada tarea) | `~/.cache/omnis/` |

## Créditos

Omnis se apoya en grandes proyectos: [Flatpak](https://flatpak.org) y [Flathub](https://flathub.org),
[Wine](https://www.winehq.org), [Kron4ek/Wine-Builds](https://github.com/Kron4ek/Wine-Builds),
[winecx-bottles](https://github.com/arfshl/winecx-bottles), [Winetricks](https://github.com/Winetricks/winetricks),
[Bottles](https://usebottles.com), [dockur](https://github.com/dockur), [distrobox](https://distrobox.it),
[APK Starter](https://github.com/Jimbambuli/apk-starter), [Waydroid](https://waydro.id),
[Lunaria](https://github.com/yui0/lunaria), [Darling](https://www.darlinghq.org),
[Impactor](https://github.com/khcrysalis/Impactor), [F-Droid](https://f-droid.org) y
[winget-pkgs](https://github.com/microsoft/winget-pkgs), [DOSBox Staging](https://www.dosbox-staging.org),
[GNOME Boxes](https://apps.gnome.org/Boxes/), [QEMU](https://www.qemu.org),
[bundletool](https://github.com/google/bundletool), [7-Zip](https://www.7-zip.org) y
[bubblewrap](https://github.com/containers/bubblewrap). Omnis no incluye ni redistribuye ninguno: descarga cada uno
de su fuente oficial cuando lo necesitas.

Microsoft, Windows y Microsoft 365 son marcas de Microsoft; Android es una marca de Google; Apple, iPhone y macOS son
marcas de Apple. Omnis no está asociado con ninguna de ellas.

## Apoya a Omnis

Omnis es gratis, libre y sin anuncios. Si te ahorra tiempo, el botón ❤️ **Donar** de la ventana abre la página de
donaciones. La ventana que lo pide aparece al abrir Omnis hasta que marcas «No volver a mostrar».

## Licencia

[MIT](LICENSE)
