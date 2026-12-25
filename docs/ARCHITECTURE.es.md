# Arquitectura (Omninstall 2.0)

🇬🇧 [English](ARCHITECTURE.md) · 🇪🇸 **Español**

Omninstall es una app web local: un servidor en Python (solo biblioteca estándar, Python 3.8+) y una página en `ui/` que se
muestra en una ventana WebKitGTK (`backend/window.py`) o, sin WebKit, en un navegador en modo app. La página nunca
construye órdenes: pide al servidor **sujetos** (lo que estás mirando) y sus **rutas** (formas de instalarlo), y pone en
marcha una ruta por su identificador.

```
bin/omninstall ──► server.py (127.0.0.1:52520…52539) ──► rutas ──► cola de Jobs ──► tu sistema
   │              │  token + vale de un solo uso        │          │
   └─ window.py ◄─┘  ui/index.html · app.js · style.css │          └─► installed.json (registro)
                                                        └─ inspector.py lee los archivos como datos
```

## Mapa del código

| Archivo | Qué hace |
|---|---|
| `bin/omninstall` | Punto de entrada: abre la ventana (arrancando el servidor si hace falta) y la línea de órdenes (`install`, `search`, `list`, `remove`, `update`, `clean`, `drivers`, `doctor`, `setup`, `serve`). |
| `backend/server.py` | Servidor HTTP: comprobaciones de seguridad, sujetos, subidas y la API de más abajo. |
| `backend/i18n.py` | Los 12 idiomas: cuál habla el sistema, y los textos del servidor y de la terminal en él. |
| `backend/core.py` | Carpetas y rutas de archivo, textos (`T("es", "en")`), descargas HTTPS con SHA-256, `Step`/`Job`/`Queue`, root con `as_root` (un solo `pkexec`), el registro, borrado seguro (`ours`), entradas del menú, `Route`. |
| `backend/system.py` | La distro: `os-release`, el gestor de paquetes (`PM`: apt, dnf, yum, zypper, pacman, apk, xbps, eopkg, emerge, rpm-ostree, transactional-update, nix), RAM, KVM, sesión, espacio libre y la gráfica que usaría un juego, con su Vulkan (`graphics`). |
| `backend/jail.py` | La caja (bubblewrap) para lo que no es de fiar: programas de Windows, guiones de compilación y 7-Zip. Todo lanzador de un programa de Windows pasa por ella (`run`, `open`); sin caja que funcione, se niega (`Closed`). |
| `backend/formats.py` | Lectores que nunca ejecutan nada: ar/deb, rpm, Arch, cpio, tar (gz/xz/bz2/zst), zip, 7z, ELF (`elf_info`, `elf_needed`), PE (arquitectura, .NET, tipo de instalador, versión, icono), `.lnk`, XML binario de Android, etiquetas ISO 9660, manifiestos y paquetes conjuntos (bundles) MSIX/APPX (`msix_info`, `msix_pick`). Extracción segura; 7-Zip siempre dentro de una jaula de bubblewrap (`jail`: sistema de solo lectura, sin red, solo escribe en su destino). |
| `backend/inspector.py` | `inspect(path)`: tipo, familia (`linux`, `windows`, `android`, `apple`, `system` para sistemas operativos enteros), nombre, versión, arquitectura, editor, icono, SHA-256, avisos (líneas peligrosas de `.sh`, `.bat`, `.ps1`, `.reg`) y las *seis preguntas*. |
| `backend/linux.py` | Rutas de Linux: paquete nativo, Flatpak, apps portables (desempaquetar, script lanzador, menú, icono), AppImage, contenedores distrobox, scripts, fuentes tipográficas, Java, compilar desde el código fuente, desinstalación. |
| `backend/windows.py` | Wine portable (Kron4ek), un prefijo por app, instaladores silenciosos, componentes (winetricks), Microsoft Office (winecx + ODT), Bottles, Windows en una máquina virtual (dockur, también desde tu propia ISO), MSIX/APPX, scripts de Windows, parches `.reg`/`.msp`, MS-DOS (DOSBox Staging), imágenes de sistemas operativos (GNOME Boxes, QEMU), apps web. |
| `backend/adobe.py` | Photoshop y los demás programas de Adobe: qué le falta a este PC (AVX2, Vulkan 1.3), LinDobe con los permisos recortados, el instalador oficial y un acceso en el menú por cada programa que instala Creative Cloud. Su abridor (`OPEN`) nunca cierra un programa que ya está abierto para enseñar otro documento. |
| `backend/directx.py` | DirectX para los juegos: qué DXVK (8 a 11) pueden usar la gráfica y el Wine, y si cabe vkd3d-proton (12). Versiones fijas con su SHA-256; las DLL se copian desde dentro de la caja. |
| `backend/android.py` | APK Starter, Lunaria, Waydroid (APK divididos en una sola sesión de `pm`), `.aab` mediante bundletool. |
| `backend/apple.py` | Lunaria (`.ipa`), Impactor, Darling, macOS en una máquina virtual. |
| `backend/store.py` | Búsqueda en la distro, Flathub, winget, F-Droid y Homebrew (después Snap, AppImage y Arch), con los resultados unidos y ordenados; apps recomendadas; el catálogo por páginas; instalaciones desde winget, F-Droid y Mac. |
| `backend/catalog.py` | El catálogo entero de cada sistema, descargado una vez por semana, y la misma app hecha para Linux (`twin`). |
| `backend/digest.py` | Reduce esos catálogos en un proceso aparte (`python3 -I`, con la memoria limitada). |
| `backend/links.py` | Texto pegado → sujeto: repositorios y versiones publicadas (releases) de GitHub (con puntuación de los archivos adjuntos), PPA, Flathub, F-Droid, Google Play, Snapcraft, archivos directos, sitios web. |
| `backend/upkeep.py` | Actualizaciones (sistema, Flatpak, Snap y lo que trajo Omninstall: `source`, en el registro, dice de dónde) y limpieza (configuraciones sobrantes, paquetes huérfanos, cachés, datos de Flatpak, miniaturas). |
| `backend/drivers.py` | Los drivers: `devices()` lee cada dispositivo y su driver de `/sys`, `modinfo` y udev; `news()` pregunta en segundo plano al gestor de paquetes, a `ubuntu-drivers` y a `fwupd`; `look()` une las dos cosas y `judge()` da a cada dispositivo su estado. Nada está «al día» sin listas recientes. `update_steps`, `install_steps` y `firmware_steps` hacen los trabajos. |
| `drivers/` | Los drivers de Windows (un `.cmd` que también es PowerShell 5.1) y de macOS (JavaScript for Automation): un archivo cada uno, solos, sin el servidor ni el resto de la app. |
| `backend/diagnoser.py` | «¿De dónde salió este programa?» para cualquier distro e instalador. |
| `backend/uninstaller.py` | El desinstalador: `inventory()` (lo que instaló Omninstall + lo que ya estaba en el PC: paquetes con entrada en el menú, Flatpak, Snap, programas de Wine de `system.reg`, juegos de Steam, entradas de menú y AppImages sueltas, cada uno con nombre, versión, descripción y tamaño), `preview(id)` (simulación del gestor de paquetes, rechazo de los paquetes esenciales, restos que no comparte ninguna otra app instalada), `run(token, keys)` (desinstala y luego manda los restos marcados a la Papelera de freedesktop) y `mark()` (qué resultados de búsqueda ya están instalados). |
| `ui/` | `index.html`, `app.js` (DOM construido solo con `textContent`), `style.css` (claro/oscuro), `lang/` (un archivo por idioma, menos español e inglés). |
| `tests/test_omninstall.py` | Seguridad, extracción, formatos, núcleo, tienda, distros simuladas, compatibilidad con Python 3.8. |
| `tests/ui_real.py` | La interfaz de verdad en el motor de verdad (WebKitGTK), dibujada fuera de pantalla: `UI(url, size)` ejecuta JavaScript, hace capturas y recoge errores; `own_window(url)` ejecuta el `backend/window.py` real. Lo usa `TestInterfaz`. |
| `tests/drivers_linux.py` · `drivers_windows.ps1` · `drivers_mac.sh` | La lista de drivers contra las herramientas del propio sistema (`lspci`, `Get-PnpDevice`, `ioreg`), dispositivo a dispositivo. GitHub las ejecuta en sistemas reales (`.github/workflows/drivers.yml`). |
| `tests/windows_real.py` · `windows_inside.ps1` | Programas, instaladores y discos de Windows abiertos de verdad: en Wine, en un Windows real y, a petición, en un Windows entero montado allí (`.github/workflows/windows.yml`). Solo en GitHub: instalan y quitan de verdad. |
| `tests/adobe_real.py` | El instalador oficial de Adobe por el camino de Omninstall hasta «Iniciar sesión», y quitarlo después sin restos (`.github/workflows/adobe.yml`, cuando cambia o a petición). Solo en GitHub. |
| `tests/games_real.py` · `directx.cpp` | Cada DirectX que Omninstall puede elegir dibuja un triángulo en 64 y 32 bits, y un juego antiguo y dos nuevos se instalan, se abren, se miran y se quitan (`.github/workflows/games.yml`). Solo en GitHub. |
| `tests/distros.py` | Distros reales sin máquinas virtuales: imágenes oficiales (capas comprobadas con SHA-256) en bubblewrap como root falso; detecta la distro, instala `jq` y lo desinstala. |

## Un sujeto y sus rutas

1. La página envía un archivo (`PUT /api/upload`, o `POST /api/local` cuando el archivo ya está en el disco), un enlace o
   un texto (`GET /api/search?q=`), o un resultado de la tienda (`POST /api/refs`).
2. El servidor guarda un **sujeto** en memoria (`SUBJECTS`: `file`, `refs` o `link`) y devuelve su identificador, su
   tarjeta y sus rutas. Cada ruta tiene un identificador, un nivel (`best`, `good`, `experimental`, `manual`), una nota y
   `why` cuando no puede funcionar en este PC. En el Modo Pro también muestra las órdenes exactas.
3. `POST /api/install {subject, route}` vuelve a construir las rutas en el servidor, elige la que tiene ese identificador
   y pone en cola un **Job** (trabajo) con sus pasos. Un paso es una orden (`argv`), varias órdenes de root (`root=[…]`,
   un solo `pkexec`) o una función de Python. Se ejecuta un trabajo cada vez; las descargas temporales se borran al acabar
   cada trabajo. Una tarjeta marcada como *danger* (peligrosa) necesita `confirmed: true`; un archivo descargado desde un
   enlace nunca se instala solo si es peligroso (`core.inspect_steps`), y las elecciones automáticas (`links.automatic`) nunca toman una ruta que monte un sistema entero (`links.MACHINES`).
4. La página consulta `GET /api/jobs/:id` cada poco para ver el progreso, la lista de pasos y la salida de las órdenes.
   Cuando acaba el trabajo, la app queda en el registro (`installed.json`) con exactamente las rutas que creó Omninstall y cómo
   quitarla.
   Una ruta con `run` (lo que no necesita instalarse) abre el programa al acabar (`core.open_now`). Un archivo de Windows que
   usó otra ruta lleva en `alt` la salida que queda: el mismo archivo en un Windows de verdad, o por qué no se puede
   (`server.other_way`).
   Los runtimes de Flatpak que vinieron con ella se apuntan en `flatpak-runtimes.json` y se van con la última app que los usa.

## API

Todas las llamadas necesitan `Host: 127.0.0.1:<port>`, ningún `Origin` ajeno y la cabecera `X-Omninstall-Token` (salvo
`/api/hello`, que cambia un vale de un solo uso por el token).

| Método y ruta | Uso |
|---|---|
| `POST /api/ticket` → `POST /api/hello` | Vale de un solo uso (60 s) para una ventana nueva → token de sesión |
| `GET /api/info` · `GET /api/ping` | Lo que Omninstall ve en este PC · señal de vida y si está ocupado |
| `GET /api/search?q=[&os=]` · `GET /api/picks?cat=` | Buscar en todas las tiendas, o en las de un sistema, o resolver un enlace · apps recomendadas |
| `GET /api/catalog?os=&cat=&page=` | El catálogo entero de `linux`, `windows`, `android` o `apple` |
| `POST /api/refs` · `GET /api/subject/:id` | Sujeto a partir de referencias de la tienda · volver a pedir un sujeto |
| `PUT /api/upload?name=` · `POST /api/local` · `POST /api/pick` | Archivo soltado (enviado por partes) · buscarlo en el disco · selector de archivos del sistema |
| `POST /api/install` · `GET /api/jobs` · `GET /api/jobs/:id` · `POST /api/jobs/:id/cancel` | Ejecutar una ruta · seguir los trabajos |
| `GET /api/apps` · `POST /api/apps/open` · `POST /api/apps/component` | Mis apps (con versión y descripción) |
| `GET /api/inventory` · `POST /api/uninstall/preview` · `POST /api/uninstall/run` | Desinstalador: las dos listas; qué hace quitar una app (devuelve un token de un solo uso); quitarla con los restos que marcó el usuario (claves de esa vista previa, nunca rutas) |
| `GET/POST /api/updates` · `GET/POST /api/clean` | Al día (`POST` con `app`: solo esa) · Limpieza |
| `GET /api/drivers[?wait=1][&fresh=1]` · `POST /api/drivers` | La lista (sin `wait`, al momento: lo nuevo llega después) · `check`, `update`, `install`, `firmware` o `notify`; lo que cambia el PC necesita `confirmed: true` |
| `POST /api/diagnose` | Diagnóstico (su botón «quitar» abre la vista previa del desinstalador) |
| `POST /api/open` | Un archivo del disco como sujeto (lo usan `omninstall FILE` y *Abrir con*) |
| `POST /api/settings` | Ajustes del usuario (`settings.json`); hoy solo `{"donate_hidden": true/false}`, cualquier otra cosa se rechaza. `true` guarda la fecha: `info` vuelve a dar `donate_due` pasado un mes |
| `POST /api/box` | Activa el aislamiento (una contraseña) donde el sistema bloquea bubblewrap |

## Añadir un formato o una ruta

1. Enseña a `inspector.detect()` a reconocer los bytes y a `inspector.inspect()` a leer los metadatos (solo leyendo; pon
   el lector en `formats.py`).
2. Devuelve un `Route` para él desde el módulo de su familia (`linux.routes`, `windows.routes`…), con un `why` cuando no
   pueda funcionar.
3. Registra lo que crees con `Registry.put(..., paths=[…])` para que la desinstalación sea exacta. La versión, la
   descripción y el editor del archivo que se instala los añade el propio trabajo (`Job.meta`), salvo en las herramientas
   auxiliares que trae consigo (motores de Flatpak, paquetes del sistema, Waydroid), que los toman de su gestor de paquetes.
4. Añade una prueba a `tests/test_omninstall.py`.

## Añadir un texto o un idioma

1. Escribe cada texto en español e inglés donde se usa: `T("es", "en")` en Python, la tabla `S` en `ui/app.js`. La frase
   inglesa es la clave de los demás idiomas; `{0}`, `{1}`… son lo que pone el programa.
2. Añádelo a cada `ui/lang/<código>.json`: `ui` para la ventana, `msg` para el servidor y la terminal.
   `python3 tests/idiomas.py` dice qué le falta o le sobra a cada idioma, y `TestIdiomas` falla hasta que no falte nada.
3. Un idioma nuevo es un archivo nuevo ahí, más su nombre en `i18n.NAMES` y en `LANGS` (`ui/app.js`).
4. El manual es `gd`, dentro de `S`: un capítulo por entrada (su título y sus líneas) y cada pantalla tiene el suyo. Cómo
   empieza una línea dice qué es (`# `, `1. `, `- `, `💡 `, `? término → explicación`, `$ orden → explicación`); `{clave}` pone un
   texto de la ventana y `{@pantalla}` su botón. Si cambias una pantalla, cambia su capítulo:
   `test_el_manual_habla_de_lo_que_hay` y `test_manual` lo vigilan.
5. Los dos archivos de `drivers/` van sueltos, así que llevan sus idiomas dentro; el mismo control los vigila.

## Variables de entorno

La página de donaciones es una sola constante, `core.DONATE_URL` (solo se muestra si empieza por `https://`; vacía
esconde PayPal). El Pay ID de Binance y las carteras están en `ui/index.html`; `test_carteras_de_donaciones` las vigila
letra por letra.

`OMNINSTALL_PORT`, `OMNINSTALL_IDLE` (segundos sin uso antes de que el servidor se pare, `0` = nunca), `OMNINSTALL_HOME`, `OMNINSTALL_CACHE`,
`OMNINSTALL_MENU`, `OMNINSTALL_BIN` (mueven cada carpeta a otro sitio; lo usan las pruebas), `OMNINSTALL_ALLOW_ROOT` (no recomendado).
