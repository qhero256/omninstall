<div align="center">

### [🇬🇧 English](README.md) &nbsp;·&nbsp; 🇪🇸 Español


<img src="desktop/omninstall-icon.svg" width="110" alt="Logo de Omninstall">

# Omninstall

### Instala lo que sea en Linux. Una ventana, un clic.

Apps de Linux de cualquier distro · programas de Windows y Microsoft Office · apps de Android · apps de Apple · GitHub · webs

Hecho por **Qhero** · [qhero.net](https://qhero.net) · [Aviso legal](LEGAL.es.md)

[![Licencia: GPL-3.0](https://img.shields.io/badge/licencia-GPL--3.0-2ed573.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-22c7d6.svg)
![Dependencias: ninguna](https://img.shields.io/badge/dependencias-ninguna-2ed573.svg)
![Linux](https://img.shields.io/badge/Linux-cualquier%20distro-f5a524.svg)


<img src="docs/img/home-es.png" width="860" alt="Pantalla de inicio de Omninstall: suelta cualquier instalador o busca en todas las tiendas a la vez">

</div>

---

## 🤔 ¿Qué es Omninstall?

En Linux cada programa viene en una caja distinta: `.deb`, `.rpm`, AppImage, Flatpak, `.tar.gz`, scripts… y las apps
de Windows o de Android ni siquiera abren. **Omninstall abre todas las cajas por ti.**

1. Le das un archivo, un nombre o un enlace.
2. Te dice, con palabras sencillas, qué es y si es seguro.
3. Pulsas **Instalar**. Y listo. Sin órdenes raras, sin adivinar.

Y cuando ya no quieres una app, Omninstall la quita **como si nunca se hubiera instalado**.

## 📥 Instalar Omninstall (1 minuto)

Necesitas un PC con Linux (Linux Mint, Ubuntu, Debian, Fedora, Arch… [mira la lista](#-en-qué-linux-funciona)).
Nada más: Omninstall usa el Python que ya trae Linux.

### ⚡ Opción 1: con una sola orden (sin descargar nada a mano)

Abre un terminal (<kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>T</kbd>), pega esta línea con <kbd>Ctrl</kbd>+<kbd>Mayús</kbd>+<kbd>V</kbd>
y pulsa <kbd>Intro</kbd>:

```bash
curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh
```

Después busca **Omninstall** en tu menú de aplicaciones. 🎉 Vuelve a ejecutar la misma línea cuando quieras la versión más
nueva. ¿No tienes `curl`? Usa `wget -qO- https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh`.

> [!TIP]
> ¿Prefieres leer un script antes de ejecutarlo? Descárgalo con `curl -fsSLO https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh`, abre `install.sh` para leerlo y
> después escribe `sh install.sh`. Solo descarga Omninstall de esta página (HTTPS) en `~/.local/share/omninstall-app`.

### 📦 Opción 2: descargar el ZIP

1. **Descárgalo:** [**⬇ Descargar Omninstall (ZIP)**](../../archive/refs/heads/main.zip)
2. **Descomprímelo:** abre tu carpeta *Descargas*, haz clic derecho en el ZIP y elige **Extraer aquí**. Mueve la
   carpeta nueva a tu **Carpeta personal**. No la borres: Omninstall vive en esa carpeta.
3. **Instálalo:** abre esa carpeta, haz clic derecho en un espacio vacío y elige **Abrir en un terminal**. Copia esta
   línea, pégala con <kbd>Ctrl</kbd>+<kbd>Mayús</kbd>+<kbd>V</kbd> y pulsa <kbd>Intro</kbd>:

   ```bash
   sh install.sh
   ```

4. **Ábrelo:** busca **Omninstall** en tu menú de aplicaciones. 🎉

> [!NOTE]
> `install.sh` solo añade Omninstall a **tu** menú y a *Abrir con…*. No pide tu contraseña ni toca el sistema. Si usas
> `git`: haz `git clone` de este repositorio en lugar de los pasos 1 y 2.

> [!TIP]
> **¿Primera vez?** Abre la pestaña 📖 **Manual** dentro de la app. Explica cada pantalla y cada botón desde cero, paso a paso
> y en tu idioma, con un buscador para ir directo a tu duda.

## 🖱️ Instalar una app con Omninstall

<img src="docs/img/detail-es.png" width="860" alt="La ficha de una app: qué es, si es segura y todas las formas de instalarla, la mejor primero">

Elige la forma que más te guste:

| | Cómo | Ejemplo |
|---|---|---|
| 📂 | **Abre un instalador:** clic derecho → *Abrir con* → **Omninstall**. O arrástralo a la ventana de Omninstall. | `setup.exe`, `app.deb`, `juego.apk` |
| 🔎 | **Búscala por su nombre:** Omninstall busca a la vez en las tiendas de Linux, Windows, Android y Mac. | `vlc`, `gimp`, `notepad++` |
| 🛍️ | **Pasea por la Tienda:** elige 🐧 Linux, 🪟 Windows, 🤖 Android o 🍎 Mac y mira su catálogo entero, por clases. | *Tienda* → *Windows* → *Juegos* |
| 🔗 | **Pega un enlace:** un proyecto de GitHub, una web, una página de Google Play o de F-Droid. | `usuario/repo`, `https://…` |

Después:

1. Omninstall te enseña una ficha que responde **seis preguntas sencillas**: qué es, quién lo hizo, si es seguro, dónde se
   va a instalar, cómo se actualiza y cómo se quita.
2. Pulsa **Instalar**. Primero sale la mejor forma para tu PC; las demás, debajo.
3. Si el sistema necesita tu contraseña, Linux te la pide en su propia ventana (Omninstall nunca la ve).
4. Listo: la app está en tu menú y en **Mis apps**.

**Queda como un programa más de tu sistema**, también si es de Windows o de Mac: tiene su icono en el menú, sale en *Abrir
con* para los archivos que sabe abrir (sin quitarle el puesto al programa que usas hoy) y se quita con el botón derecho
sobre su icono → *Desinstalar con Omninstall…*.

## 🗑️ Desinstalar una app (sin dejar nada)

1. En Omninstall, abre la pestaña **Desinstalar**. Verás dos listas: las apps **instaladas con Omninstall** y las que **ya
   estaban en tu PC**. Escribe en el buscador para encontrar una enseguida.
2. Pulsa la app. Antes de hacer nada, Omninstall te enseña **exactamente lo que se va**: la app, las piezas que solo usaba
   ella y sus restos (ajustes, caché, accesos del menú).
3. Pulsa **Desinstalar**.

Omninstall se lleva todo lo que llegó con la app: su motor de Windows, sus runtimes de Flatpak, su capa de Android o de
macOS, sus accesos del menú. Lo que ya tenías se queda, salvo que lo elijas tú en la lista, y lo que tu sistema necesita se
niega a quitarlo.

**¿Ya tenías Microsoft Office en Linux?** Búscalo como «Office» en esa misma pestaña. Omninstall te avisa de todo lo que se
va, te pregunta y manda su carpeta a la Papelera.

> [!TIP]
> Los restos de tu carpeta personal van a la **Papelera**, para que puedas deshacer un error. Cuando estés seguro,
> vacía la Papelera y será **como si la app nunca se hubiera instalado**.

## 🔌 Ver y actualizar tus drivers

Un driver es lo que hace funcionar la gráfica, el Wi-Fi o el sonido. Abre la pestaña **Drivers**:

<img src="docs/img/drivers-es.png" width="860" alt="La pestaña Drivers: cada dispositivo del PC, su driver y un botón para instalar o actualizar lo que le hace falta">

1. Ves **cada dispositivo** de tu PC, el driver que usa, su versión, de quién es y si está al día. Primero sale el que no
   tiene driver o al que le falta su firmware.
2. **Buscar drivers nuevos** pregunta a los repositorios oficiales de tu distro. **Actualizar los drivers** los instala, y
   solo ellos donde tu distro lo permite. Omninstall te avisa antes de lo que pida reiniciar.
3. El firmware de tus dispositivos (BIOS, discos, bases…) se actualiza aparte, con `fwupd`.
4. Si quieres, te avisa una vez por semana cuando hay algo nuevo. Nunca instala nada solo.

**¿También tienes Windows o un Mac?** Hay un archivo para cada uno, sin instalar nada:
**[los drivers de tu PC con Windows o Mac](drivers/README.es.md)**.

## ❌ Quitar Omninstall del todo

¿Quieres que Omninstall desaparezca, como si nunca se hubiera instalado? Abre un terminal y escribe la línea que corresponde
a cómo lo instalaste.

**Lo instalaste con una sola orden** (opción 1):

```bash
curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh -s -- --remove
```

**Lo instalaste desde el ZIP** (opción 2): abre la carpeta de Omninstall, haz clic derecho en un espacio vacío, elige
**Abrir en un terminal** y escribe:

```bash
sh install.sh --remove
```

1. Omninstall te enseña las apps que instaló y te pregunta si las quita también. Escribe <kbd>s</kbd> y pulsa <kbd>Intro</kbd>.
2. Quita esas apps (cada una del todo) y después su acceso del menú, sus datos, su caché, sus ajustes y su lugar en
   *Abrir con…*. Si alguna app no se puede quitar, se para y no cambia nada más, para que nada quede a medias.
3. Con la opción 1, Omninstall borra también su propia carpeta; con la opción 2, borra tú la carpeta de Omninstall. Vacía la
   Papelera. **Listo: ni rastro.**

¿Prefieres quedarte con las apps y quitar solo Omninstall? Usa `sh install.sh --remove --keep-apps` (sus archivos se
quedan, porque las apps viven ahí).

## ✨ Qué puede instalar

| Le das a Omninstall | Vías que ofrece (la mejor primero) |
|---|---|
| Un nombre (`vlc`, `notepad++`, `telegram`) | Flatpak · paquete de tu distro · versión de Windows (winget) · versión de Android (F-Droid) |
| `.deb` / `.rpm` / `.pkg.tar.zst` / `.apk` de **tu** distro | Gestor de paquetes (resuelve dependencias) · app portátil |
| Esos mismos archivos de **otra** distro | App portátil, sin contraseña · contenedor de su distro (distrobox) |
| `.AppImage` | App portátil con acceso en el menú e icono (funciona sin FUSE) |
| `.flatpak`, `.flatpakref`, `.flatpakrepo`, `.snap` | Flatpak / Snap |
| `.tar.gz`, `.zip`, `.7z`, un programa suelto | Su carpeta en `~/.local/share/omninstall/apps`, acceso en el menú y orden en `~/.local/bin` |
| Código fuente (`cargo`, `go`, `meson`, `cmake`, `configure`, `make`, `pyproject`, `npm`) | Compilarlo en su propia carpeta, nunca en el sistema |
| Scripts `.sh` / `.run` | En una ventana de terminal, o aquí mismo; **nunca como root**, y antes se señalan las líneas peligrosas |
| `.exe` / `.msi` / `.iso` con un programa | Con instalador: Wine lo instala (en silencio y, si hace falta, con ventanas). Programa ya listo: *Ejecutar*, se abre sin instalar nada · Bottles · Windows real en una ventana, que abre el archivo solo |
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

<details>
<summary><b>🪟 Programas de Windows y Microsoft Office</b></summary>

- **Programas:** cada app tiene su propio prefijo de Wine en `~/.local/share/omninstall/windows/<app>`. Omninstall descarga un
  Wine portátil ([Kron4ek/Wine-Builds](https://github.com/Kron4ek/Wine-Builds), wow64, sin librerías de 32 bits en el
  sistema) en la versión que ha pasado sus pruebas, comprueba su SHA-256, lanza el instalador en silencio cuando sabe cómo (NSIS, Inno, MSI, WiX/Burn, Gen Digital/Icarus) y
  encuentra el programa por los accesos que crea el instalador. *Mis apps → Componentes* añade .NET, Visual C++,
  tipos de letra o DirectX.
- **Juegos, antiguos y nuevos:** los antiguos van tal cual. Para los modernos, *Mis apps → Componentes → DirectX 8 a 11* mira tu
  gráfica y pone la versión que le sirve: [DXVK](https://github.com/doitsujin/dxvk) 3.2.1, 2.6.2 o 1.10.3 (esta última, para
  gráficas de 2012 a 2016, más o menos). *DirectX 12* ([vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton)) solo
  aparece si tu gráfica y su driver pueden (Vulkan 1.3 y extensiones recientes). Para los juegos de Steam, instala Steam para Linux
  desde la tienda: trae lo suyo (Proton). Los juegos en línea con antitrampas del núcleo no van en Linux: lo impiden sus autores.
- **Microsoft 365:** la vía *Office de escritorio* crea un prefijo de Windows 7 de 32 bits con el Wine de CrossOver
  ([winecx-bottles](https://github.com/arfshl/winecx-bottles)) y lanza **el instalador oficial de Microsoft** (Office
  Deployment Tool) con la versión que se sabe que funciona en Wine. Inicias sesión con tu suscripción a Microsoft 365. Va marcada
  como *Experimental* porque Microsoft no la admite. La vía *Office en la web* es instantánea y funciona siempre. Si
  ya tienes Office instalado, Omninstall lo encuentra y solo lo añade a *Mis apps*.
- **Photoshop y los demás programas de Adobe:** busca «photoshop» o abre el instalador que te da Adobe. Omninstall prepara
  [LinDobe](https://github.com/le-birnes/LinDobe), un Wine hecho para ellos, le quita los permisos que le sobran y abre
  **el instalador oficial de Adobe**: inicias sesión con tu cuenta (de pago, o la prueba de 7 días) y cada programa que
  instales aparece solo en tu menú. Va marcada como *Experimental*: Adobe no admite Linux. ¿Tu PC no puede, o solo quieres
  retocar una foto? *Photopea* abre y edita `.psd` en cualquier PC, gratis.
- **Lo que no necesita instalarse, se ejecuta:** un `.exe` portable, o un `.iso` o `.zip` con el programa ya listo, lleva el
  botón *Ejecutar*: se abre al momento en su propio Windows (Wine) y se queda en *Mis apps* y en tu menú. Lo mismo con un
  AppImage, un programa suelto de Linux o un `.jar`.
- **Cuando Wine no basta:** un Windows 11 de verdad en una ventana ([dockur/windows](https://github.com/dockur/windows),
  KVM). Si un programa falla en Wine, un botón abre allí ese mismo archivo, sin buscarlo ni copiarlo. Pide unos 40 GB, 8 GB de
  memoria, la virtualización activada y tu propia licencia. Sus puertos solo escuchan en `127.0.0.1`.

</details>

<details>
<summary><b>🤖 Android y 🍎 Apple</b></summary>

| | Vía | Notas |
|---|---|---|
| 🤖 | [APK Starter](https://github.com/Jimbambuli/apk-starter) | Apps de Android como apps normales de Linux, sin emulador. En X11 y Wayland. |
| 🤖 | [Waydroid](https://waydro.id) | Un Android completo. En X11 Omninstall lo abre dentro de `cage`, o de `weston` si el controlador gráfico no puede (NVIDIA). |
| 🤖🍎 | [Lunaria](https://github.com/yui0/lunaria) | Juegos y apps ARM desde `.apk` e `.ipa`. |
| 🍎 | [Impactor](https://github.com/khcrysalis/Impactor) | Instala un `.ipa` **en tu iPhone** desde Linux. |
| 🍎 | [Darling](https://github.com/darlinghq/darling) | Programas de terminal de macOS (interfaz gráfica muy limitada). Las apps de un `.dmg` o un `.pkg` salen en tu menú. |
| 🍎 | [dockur/macos](https://github.com/dockur/macos) | Un macOS completo en una ventana (pide KVM y un procesador con AVX2). |

</details>

<details>
<summary><b>🧰 Y además: Mis apps, actualizar, limpiar, diagnóstico</b></summary>

- **Mis apps:** abre lo que instalaste con Omninstall, con su versión y su descripción, y añade componentes de Windows
  (.NET, Visual C++, tipos de letra) a las apps de Windows.
- **Desinstalar:** todas las apps del PC en dos listas, *instaladas con Omninstall* y *ya estaban en tu PC* (paquetes del
  sistema, Flatpak, Snap, programas de Windows dentro de Wine, juegos de Steam, AppImages y programas copiados a mano),
  con buscador, versión, descripción y tamaño. Antes de quitar nada ves exactamente qué se va: el gestor de paquetes lo
  simula y se niega lo que el sistema necesita (el escritorio, el núcleo, sudo…). Después busca los restos (ajustes,
  cachés, datos, arranque automático y accesos del menú) que son de esa app y de ninguna otra que siga instalada, y manda
  los que marques **a la Papelera**, así que un error se deshace. La tienda y las fichas dicen cuándo una app ya está
  instalada.
- **Tienda:** el catálogo oficial entero de cada sistema: Flathub (más de 3000 apps), winget (más de 16 000 programas de
  Windows), F-Droid (más de 5000 apps de Android) y Homebrew (más de 3000 apps de Mac), primero lo más usado. Si una app de Windows o
  de Mac también está hecha para Linux, esa versión va delante: es la que funciona sin trucos. Cuando nada hecho para
  Linux se llama así, mira también en Snap, AppImage y Arch Linux.
- **Al día:** el sistema, Flatpak, Snap y lo que Omninstall trajo de Windows, Android, Adobe o GitHub, con un clic o app
  por app. Tus ajustes y tus archivos se quedan donde están.
- **Limpieza:** configuración que dejaron paquetes ya borrados, paquetes descargados, datos de Flatpak huérfanos,
  miniaturas. Solo se borra lo que marques.
- **Diagnóstico:** *«¿de dónde salió este programa?»* De cualquier orden o app te dice quién la instaló (apt, dnf,
  pacman, Flatpak, Snap, pipx, uv, cargo, npm, Homebrew, Nix, un AppImage…), quién la actualiza, dónde guarda sus datos
  y cómo quitarla.
- **Modo Pro:** enseña las órdenes exactas de cada vía antes de ejecutarlas, y el registro en vivo mientras corren.
- **12 idiomas:** español, inglés, portugués, francés, italiano, alemán, ruso, árabe, hindi, japonés, coreano y chino, en
  la ventana y en la terminal. Empieza en el idioma de tu sistema; se cambia con 🌐, arriba.
- Tema claro y oscuro.

</details>

## ✅ Qué puede hacer y ❌ qué no

Una lista sincera, para que sepas qué esperar.

**✅ Puede (probado de verdad en Linux Mint 22.3):**

- Instalar y quitar apps de Linux: paquetes de tu distro, Flatpak, AppImage, apps comprimidas, scripts y código fuente.
- Usar paquetes hechos para otra distro (como app portátil o en un contenedor).
- Instalar programas de Windows, cada uno en su propio Wine aislado (probado con CCleaner, instaladores Inno Setup y el
  instalador oficial de Microsoft 365), y programas antiguos de MS-DOS con DOSBox.
- Usar apps de Android sin emulador (APK Starter) o en un Android completo (Waydroid); convertir archivos `.aab` en apps.
- Usar herramientas de terminal de macOS con Darling (probado con pandoc).
- Probar sistemas operativos (`.iso`, `.img`…) en una ventana con QEMU o GNOME Boxes, sin tocar tu disco.
- Quitar **cualquier** app de tu PC, también las que no instaló Omninstall, y mandar sus restos a la Papelera.
- Poner al día las apps de Windows, Android y GitHub que instaló, sin perder tus archivos (probado con Notepad++, una app
  de F-Droid y un `.deb` de GitHub).
- Instalar y quitar apps en Fedora, Arch, openSUSE, Alpine, Void y Debian (probado en sus imágenes oficiales).
- Enseñar todos los drivers del PC y actualizarlos, en Linux y, con [un archivo propio](drivers/README.es.md), en Windows
  10/11 y macOS (comprobado dispositivo a dispositivo con las herramientas de cada sistema).

**⚠️ Puede, con límites:**

- **Programas de Windows:** muchos funcionan en Wine, no todos. Si uno falla, un botón abre el mismo archivo en un Windows
  de verdad, en una ventana (unos 40 GB, 8 GB de memoria y tu licencia).
- **Microsoft 365** es *Experimental* (Microsoft no admite Wine); *Office en la web* funciona siempre.
- **Photoshop 2025, 2026 y 2027** piden un procesador con AVX2 (casi todos desde 2013–2015) y una gráfica con Vulkan 1.3.
  Sin AVX2, Adobe no deja instalarlos ni en un Windows de verdad; Omninstall mira tu PC y te lo dice antes de descargar
  nada. Está comprobado con el instalador oficial hasta la ventana de inicio de sesión: a partir de ahí hace falta tu cuenta.
- **Los discos de Office con clave de producto** (2021, 2024: `ProPlus2024Retail.img`…) no se instalan en Wine:
  necesitan el servicio de licencias de Windows, que Wine no tiene. Omninstall lo dice y ofrece un Windows de verdad en
  una ventana.
- **Darling (macOS):** bueno para herramientas de terminal; las apps con ventana casi nunca abren. Cada vez que
  arranca tapa la `/dev/shm` de Linux hasta que reinicias (un fallo de Darling; Omninstall te avisa).
- **Android:** las apps que necesitan los servicios de Google Play pueden no funcionar.
- **PC con ARM** (como una Raspberry Pi): apps de Linux y Android sí; las vías de Windows y macOS piden un PC Intel/AMD.

**❌ No puede:**

- Instalar en Wine lo que entra en el núcleo de Windows: drivers de Windows, antivirus o juegos con antitrampas del núcleo.
- Usar apps de iPhone como apps normales: puede instalarlas **en tu iPhone** (Impactor) o abrir algunos juegos ARM (Lunaria).
- Usar un macOS completo sin un procesador Intel/AMD con AVX2 (y la licencia de Apple solo lo permite en equipos Apple).
- Instalar un sistema operativo en tu disco real: los sistemas solo se abren en una ventana.
- Instalar «repacks» o programas pirateados sin su instalador real, ni saltarse una licencia.
- Funcionar en Windows o macOS: Omninstall es para Linux. Ahí solo funciona la parte de los [drivers](drivers/README.es.md).

**🧪 Incluido, pero aún sin probar de verdad:** macOS en una ventana, Impactor (necesita un iPhone), Lunaria, Bottles y
Steam. Windows en una ventana, Snap y los contenedores de otra distro (distrobox) se prueban en los equipos de GitHub,
no en un PC de casa. Si los pruebas, cuéntanoslo en una *Issue*.

## ❓ Preguntas

<details>
<summary><b>¿Tengo que saber de Linux o usar la terminal?</b></summary>

No. Solo pegas una línea para instalar Omninstall. A partir de ahí, todo son clics. La terminal es opcional, para quien le
guste (mira *Línea de órdenes* más abajo).
</details>

<details>
<summary><b>¿Es seguro?</b></summary>

Omninstall está hecho para que un archivo malo no pueda dañar tu PC: los programas de Windows corren en una **caja de
arena** que no ve tus contraseñas, tus navegadores ni tus otros discos; los scripts peligrosos se marcan en rojo y
piden tu confirmación; las descargas se comprueban con su huella oficial (SHA-256); no recoge ni envía tus datos
personales. Y el código es abierto: cualquiera puede revisarlo. En Ubuntu 24.04 y posteriores, y en algunos Linux Mint 22, el primer programa de
Windows (o disco) pide tu contraseña una vez: activa esa caja, y sin ella no se ejecuta nada. Detalles en [SECURITY.es.md](SECURITY.es.md).
</details>

<details>
<summary><b>¿Me pedirá la contraseña?</b></summary>

Solo cuando el propio sistema tiene que cambiar (un paquete del sistema, Android con Waydroid…). Linux te la pide en su
propia ventana; Omninstall nunca la ve. Las apps que viven solo en tu carpeta personal (AppImage, Flatpak, apps de Windows)
no necesitan contraseña.
</details>

<details>
<summary><b>¿Puede romper mi sistema?</b></summary>

Está pensado para que no. Antes de quitar nada simula la desinstalación y se niega a quitar lo que tu sistema necesita
(el escritorio, el núcleo, sudo…). Los restos van a la Papelera, nunca se borran directamente.
</details>

<details>
<summary><b>¿Es gratis?</b></summary>

Sí, del todo y sin anuncios. Es software libre con licencia GPL-3.0. Si te ayuda, puedes apoyarlo con una donación (el
botón ❤️).
</details>

<details>
<summary><b>Algo no funciona. ¿Qué hago?</b></summary>

Escribe `omninstall doctor` en una terminal: te enseña lo que Omninstall ve en tu PC. Después abre una *Issue* en esta página
con ese texto y lo que intentaste. Los avisos de fallos mejoran Omninstall para todos.
</details>

### 🐧 ¿En qué Linux funciona?

| Familia | Distros (ejemplos) | Gestor de paquetes |
|---|---|---|
| Debian | Debian, Ubuntu, Linux Mint, Pop!_OS, Zorin, elementary, MX | apt |
| Fedora / RHEL | Fedora, Nobara, RHEL, Rocky, Alma | dnf / yum |
| Atómicas | Fedora Silverblue/Kinoite, Bazzite, Bluefin, openSUSE MicroOS/Aeon | rpm-ostree / transactional-update (Omninstall prefiere Flatpak y tu carpeta personal) |
| SUSE | openSUSE Tumbleweed y Leap | zypper |
| Arch | Arch, Manjaro, EndeavourOS, CachyOS, Garuda | pacman |
| Otras | Alpine, Void, Solus, Gentoo, NixOS | apk, xbps, eopkg, emerge, nix |

Omninstall se desarrolla y se prueba en **Linux Mint 22.3** (x86_64). Las demás distros están cubiertas por pruebas que
simulan sus gestores de paquetes; los informes de uso real son muy bienvenidos. Funciona en x86_64 y ARM64 (las vías de
Windows y macOS piden x86_64).

## 🔒 Seguridad

Omninstall ejecuta órdenes en tu ordenador, así que está hecho para que sea difícil abusar de él:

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
- **Sin caja no se ejecuta.** Algunos Linux (Ubuntu 24.04 y algunos Mint 22) bloquean bubblewrap. Omninstall ofrece entonces
  activarlo con tu contraseña, una vez; hasta que funcione, no se ejecuta ningún programa de Windows, ni se compila, ni 7-Zip.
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

Detalles y cómo avisar de un problema: [SECURITY.es.md](SECURITY.es.md) y [docs/SEGURIDAD.md](docs/SEGURIDAD.md).

## 🧑‍💻 Para curiosos

<details>
<summary><b>Línea de órdenes</b></summary>

```text
omninstall [ARCHIVO | ENLACE]   abre la ventana (con ese archivo o enlace)
omninstall install OBJETIVO     instala desde la terminal: un archivo, un enlace, un repo de GitHub o un nombre
                           [--route=ID] elige la vía · [--yes] sigue con un archivo marcado como peligroso
omninstall search TEXTO         busca en todas las tiendas
omninstall catalog SISTEMA [CLASE] [PÁGINA]   todo lo que hay para linux, windows, android o mac
omninstall list [--all]         apps instaladas con Omninstall (--all: también las que ya estaban en el PC)
omninstall remove NOMBRE|ID     la desinstala; sus restos van a la Papelera [--keep] los deja [--yes] confirma
omninstall update | clean       pone el PC al día | dice qué se puede limpiar [--yes] lo limpia
omninstall drivers              cada dispositivo, su driver, su versión y si está al día
                           [--check] busca nuevos · [--update] los instala · [--firmware] BIOS, discos…
                           [--all] también las piezas internas · [--json] · [--notify=on|off] aviso semanal
omninstall doctor               lo que Omninstall ve en este PC
omninstall setup --remove       quita Omninstall y las apps que instaló, como si nunca hubiera estado
                           [--keep-apps] deja las apps · [--yes] no pregunta
```
</details>

<details>
<summary><b>Cómo funciona</b></summary>

```mermaid
flowchart LR
  A[Ventana<br>ui/ + WebKitGTK] -- "id de la ficha + id de la vía<br>(token)" --> B[Servidor local<br>127.0.0.1]
  B --> C[inspector.py<br>lee el archivo como datos]
  C --> D[vías para este PC<br>linux · windows · android · apple · links · store]
  D --> E[Cola de trabajos<br>una tarea a la vez]
  E -- pkexec solo si hace falta --> F[(Tu sistema)]
  E --> G[(installed.json<br>lo que creó Omninstall)]
```

Solo la biblioteca estándar de Python. El mapa del código está en [docs/ARCHITECTURE.es.md](docs/ARCHITECTURE.es.md).

```bash
python3 tests/test_omninstall.py              # más de 300 pruebas, casi todas sin red, un par de minutos, no tocan nada tuyo
OMNINSTALL_NET=1 python3 tests/test_omninstall.py  # y además las que usan internet
TMPDIR=/dev/shm python3 tests/distros.py # Fedora, Arch, openSUSE, Alpine, Void, Debian: imágenes reales en bubblewrap
```
</details>

<details>
<summary><b>Dónde queda cada cosa</b></summary>

| Qué | Dónde |
|---|---|
| Apps portátiles, AppImages | `~/.local/share/omninstall/apps/` |
| Apps de Windows (un prefijo cada una) | `~/.local/share/omninstall/windows/` |
| Motores (Wine, Lunaria…) | `~/.local/share/omninstall/engines/` |
| Registro de lo que instaló Omninstall | `~/.local/share/omninstall/installed.json` |
| Accesos del menú / órdenes | `~/.local/share/applications/omninstall-*.desktop` · `~/.local/bin/` |
| Descargas temporales (se vacían tras cada tarea) | `~/.cache/omninstall/` |
</details>

## ❤️ Apoya a Omninstall

Omninstall es gratis, abierto y sin anuncios. Si te ahorra tiempo, el botón ❤️ **Donar** de la ventana (o
[esta página](https://www.paypal.com/donate/?hosted_button_id=JKCLBWLEKAQ88)) te deja apoyar su desarrollo: PayPal o tarjeta, Binance Pay o cripto. Una ventanita
lo recuerda al abrir Omninstall; marca *No volver a mostrar* y se calla un mes. El botón está siempre.

## 🙏 Créditos

Omninstall se apoya en grandes proyectos: [Flatpak](https://flatpak.org) y [Flathub](https://flathub.org),
[Wine](https://www.winehq.org), [Kron4ek/Wine-Builds](https://github.com/Kron4ek/Wine-Builds),
[winecx-bottles](https://github.com/arfshl/winecx-bottles), [Winetricks](https://github.com/Winetricks/winetricks),
[Bottles](https://usebottles.com), [dockur](https://github.com/dockur), [distrobox](https://distrobox.it),
[APK Starter](https://github.com/Jimbambuli/apk-starter), [Waydroid](https://waydro.id),
[LinDobe](https://github.com/le-birnes/LinDobe),
[Lunaria](https://github.com/yui0/lunaria), [Darling](https://www.darlinghq.org),
[Impactor](https://github.com/khcrysalis/Impactor), [F-Droid](https://f-droid.org) y
[winget-pkgs](https://github.com/microsoft/winget-pkgs), [DOSBox Staging](https://www.dosbox-staging.org),
[GNOME Boxes](https://apps.gnome.org/Boxes/), [QEMU](https://www.qemu.org),
[bundletool](https://github.com/google/bundletool), [7-Zip](https://www.7-zip.org) y
[bubblewrap](https://github.com/containers/bubblewrap). Omninstall no incluye ni redistribuye ninguno: descarga cada uno
de su fuente oficial cuando lo necesitas.

Microsoft, Windows y Microsoft 365 son marcas de Microsoft; Android es una marca de Google; Apple, iPhone y macOS son
marcas de Apple. Omninstall no está asociado con ninguna de ellas.

## 📜 Licencia

Copyright © 2026 Qhero · [qhero.net](https://qhero.net)

Omninstall es software libre con la [Licencia Pública General de GNU v3.0](LICENSE) (GPL-3.0 o posterior). En palabras
sencillas: puedes usarlo, estudiarlo, compartirlo y cambiarlo, gratis. Si compartes una copia o una versión cambiada,
tiene que seguir con la misma licencia, con su código fuente y decir que es de Qhero (qhero.net).
Viene **sin ninguna garantía**, y cada programa que instalas tiene su licencia y sus condiciones: lo explica el
[aviso legal](LEGAL.es.md), junto con las marcas, la privacidad y las donaciones.
