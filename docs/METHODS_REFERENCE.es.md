# 📚 Referencia Técnica de los 24 Métodos de Instalación (METHODS_REFERENCE.es.md)

🇬🇧 [English](METHODS_REFERENCE.md) · 🇪🇸 **Español**

> Documento de referencia de la versión 1.x (los métodos y proyectos siguen valiendo como contexto). Lo que hace
> Omninstall 2.0 y cómo: `README.es.md` y `docs/ARCHITECTURE.es.md`.

Este documento traduce la guía de referencia del proyecto (`instalar-software-linux-guia.html`) en la especificación técnica que implementa el motor de **Omninstall**.

Cada método responde rigurosamente a las **4 operaciones universales**:
1. **Instalar**
2. **Reinstalar**
3. **Actualizar**
4. **Desinstalar de raíz (purgar)**

---

## Tabla Resumen de los 24 Métodos

| Nº | Método | Tipo | Nivel de Confianza | ¿Requiere Sudo? | Desinstalación de Raíz | Manejo en Omninstall |
|---|---|---|---|:---:|---|---|
| **01** | Gestor de aplicaciones (mintinstall) | Gráfico | Repositorio Oficial Mint / Flathub | Varía | A medias (deja /etc y datos) | Indexado en Tienda Omninstall |
| **02** | Gestor de actualizaciones (mintupdate) | Gráfico | Repositorio Oficial Mint | Sí | No aplica | Orquestado en "Todo al Día" |
| **03** | Synaptic y aptitude | Gráfico/TUI | Repositorio Debian/Ubuntu | Sí | Completa (Purga real) | Automatizado en Limpieza de Raíz |
| **04** | APT (Terminal automatizado) | Nativo | Claves GPG Oficiales | Sí | `apt purge && apt autoremove` | Backend primario en Mint |
| **05** | Archivos .deb y dpkg | Nativo | Web del autor / Oficial | Sí | `apt purge <pkg>` | Dropzone con resolución de deps |
| **06** | PPA y repositorios externos | Repositorio | Launchpad / Claves PPA | Sí | `ppa-purge` | Asistente de repositorios seguros |
| **07** | Versiones, anclajes y downgrade | Control | APT Pinning | Sí | Restauración con Timeshift | Selector de versiones en Modo Pro |
| **08** | Flatpak y Flathub | Sandbox | Flathub (Apps verificadas) | No (o sistema) | `flatpak uninstall --delete-data` | Tienda unificada y aislada |
| **09** | Snap (Snapcraft) | Sandbox | Canonical Store | Sí | `snap remove --purge` | Soporte condicional si snapd existe |
| **10** | AppImage Portable | Portable | Binario / Firma upstream | No | Borrar archivo y `.desktop` | Auto-integración en `~/.local/bin` |
| **11** | Binarios y tarballs (.tar.gz, .tar.xz) | Portable | Sitio web oficial | No / Sí en /opt | Borrar carpeta de destino | Despliegue en `~/.local/share/apps/` |
| **12** | Scripts .sh, .run y curl \| bash | Script | Auditoría requerida | Sí / No | Variable (Desinstalador local) | Auditoría heurística + snapshot |
| **13** | Código fuente (cmake / make) | Compilación | Repositorio Git | Sí / No | `make uninstall` | Compilación asistida en sandbox |
| **14** | Empaquetar lo compilado (checkinstall) | Compilación | Compilado local | Sí | Excelente (vía dpkg) | Generación de .deb desde fuentes |
| **15** | Homebrew para Linux | Ecosistema | Homebrew Core | No | En `/home/linuxbrew` | Detección en diagnóstico y update |
| **16** | Nix y Nix Flakes | Declarativo | Nixpkgs | No | Atómico (`nix-env -e`) | Detección y ejecución paralela |
| **17** | pipx, pip y venv | Python | PyPI | No | `pipx uninstall` | Aislamiento en venv de apps Python |
| **18** | npm y Node.js (nvm, pnpm) | NodeJS | npm Registry | No | `npm rm -g` con prefijo local | Gestor de CLI de JavaScript |
| **19** | cargo, go, gem y composer | Lenguajes | Crates / Go Proxy / RubyGems | No | Borrado en `~/.cargo/bin` | Rastreador en diagnóstico |
| **20** | Distrobox | Contenedor | OCI Images Oficiales | No | `distrobox rm` | Ejecución de apps de otras distros |
| **21** | Docker y Podman | Contenedor | Docker Hub / Quay | No / Sí | `podman rm / rmi` | Despliegue de servicios gráficos |
| **22** | Wine, Bottles y Proton | Emulación | Aislado en botella | No | Borrar la botella | Detección de .exe y envío a Bottles |
| **23** | Aplicaciones Web (PWA / ICE) | Web | Dominio HTTPS | No | Borrado de perfil Chromium | Integrador de webapps en el menú |
| **24** | Drivers, firmware y kernels (DKMS) | Hardware | Fabricante / Ubuntu HWE | Sí | `apt purge <driver-pkg>` | Chequeo de compatibilidad kernel |

---

## Detalle de las 6 Preguntas por Familia de Método

### 1. Familia Nativa (.deb, APT, Synaptic, PPA)
- **¿Qué toca del sistema y dónde deja los archivos?**: Escribe binarios en `/usr/bin`, librerías en `/usr/lib`, documentación en `/usr/share` y configuraciones globales en `/etc/<app>`.
- **¿Quién lo actualiza?**: APT y el Gestor de Actualizaciones (mintupdate) si el paquete proviene de un repositorio configurado. Si fue un `.deb` suelto sin repo, requiere actualización manual.
- **¿Necesita sudo y por qué?**: **Sí**, porque modifica particiones protegidas del sistema operativo.
- **¿Qué queda cuando desinstalas?**: `apt remove` deja la configuración en `/etc` (estado «rc»). `apt purge` limpia `/etc`. Tus datos en `~/.config`, `~/.local/share` y `~/.cache` **siempre quedan intactos** a menos que uses la Limpieza de Raíz de Omninstall.
- **¿Puedo tener dos versiones a la vez?**: **No**. El sistema de empaquetado solo permite una versión activa del paquete.
- **¿De dónde viene la confianza?**: Firmas criptográficas GPG de los repositorios de Linux Mint y Ubuntu.

### 2. Familia Sandbox (Flatpak, Flathub)
- **¿Qué toca del sistema y dónde deja los archivos?**: No toca `/usr` ni `/etc`. Instala en `/var/lib/flatpak` (instalación de sistema) o `~/.local/share/flatpak` (instalación de usuario). Los datos se almacenan en `~/.var/app/<app.id>/`.
- **¿Quién lo actualiza?**: `flatpak update` y el Gestor de Actualizaciones de Mint.
- **¿Necesita sudo y por qué?**: Para `--system` puede requerir autorización; para `--user` **no requiere sudo**.
- **¿Qué queda cuando desinstalas?**: `flatpak uninstall` deja los datos en `~/.var/app/`. Con `flatpak uninstall --delete-data` o la herramienta de Omninstall se elimina al 100%.
- **¿Puedo tener dos versiones a la vez?**: **Sí**, si están en ramas (*branches*) distintas.
- **¿De dónde viene la confianza?**: Flathub cuenta con verificación de desarrolladores autorizados (insignia azul).

### 3. Familia Portable (AppImage, Tarballs)
- **¿Qué toca del sistema y dónde deja los archivos?**: Todo reside en el espacio de usuario: `~/.local/bin/`, `~/.local/share/apps/` y `~/.local/share/applications/`.
- **¿Quién lo actualiza?**: A mano o mediante Gear Lever / Omninstall.
- **¿Necesita sudo y por qué?**: **No**. Se ejecuta con los privilegios de tu propio usuario.
- **¿Qué queda cuando desinstalas?**: Borrar el archivo ejecutable, la carpeta y el archivo `.desktop`. Cero residuos en el sistema.
- **¿Puedo tener dos versiones a la vez?**: **Sí**, con solo renombrar los archivos (ej: `app-v1.AppImage` y `app-v2.AppImage`).

---

## Piedra de Rosetta: Equivalencias entre Distribuciones

| Operación | Linux Mint / Ubuntu / Debian | Fedora / RHEL | Arch Linux / Manjaro | openSUSE | Alpine Linux |
|---|---|---|---|---|---|
| **Buscar** | `apt search <pkg>` | `dnf search <pkg>` | `pacman -Ss <pkg>` | `zypper se <pkg>` | `apk search <pkg>` |
| **Instalar** | `apt install <pkg>` | `dnf install <pkg>` | `pacman -S <pkg>` | `zypper in <pkg>` | `apk add <pkg>` |
| **Instalar archivo local** | `apt install ./app.deb` | `dnf install ./app.rpm` | `pacman -U ./app.pkg.tar.zst` | `zypper in ./app.rpm` | `apk add --allow-untrusted ./app.apk` |
| **Desinstalar simple** | `apt remove <pkg>` | `dnf remove <pkg>` | `pacman -R <pkg>` | `zypper rm <pkg>` | `apk del <pkg>` |
| **Desinstalar de raíz (purga)** | `apt purge <pkg>` | `dnf remove <pkg>` | `pacman -Rns <pkg>` | `zypper rm -u <pkg>` | `apk del <pkg>` |
| **Actualizar índices** | `apt update` | `dnf check-update` | `pacman -Sy` | `zypper ref` | `apk update` |
| **Actualizar todo el sistema** | `apt upgrade` | `dnf upgrade` | `pacman -Syu` | `zypper dup` | `apk upgrade` |
| **Limpiar huérfanos** | `apt autoremove --purge` | `dnf autoremove` | `pacman -Qtdq \| pacman -Rns -` | `zypper rm -u` | No aplica |
| **¿Quién es dueño de este archivo?** | `dpkg -S /ruta` | `rpm -qf /ruta` | `pacman -Qo /ruta` | `zypper se -f /ruta` | `apk info -W /ruta` |
| **Simular sin tocar nada** | `apt install -s <pkg>` | `dnf --assumeno <pkg>` | `pacman -Sp <pkg>` | `zypper --dry-run in <pkg>` | `apk add --simulate <pkg>` |
