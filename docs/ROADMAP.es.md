# Hoja de ruta

🇬🇧 [English](ROADMAP.md) · 🇪🇸 **Español**

## ✅ 1.x (2026-11): el instalador de Linux Mint

Arrastrar `.deb`, AppImage, `.tar.gz`, `.sh` y `.flatpakref`; tienda APT/Flathub; limpieza y diagnóstico.

## ✅ 2.0 (2026-12): cualquier cosa en cualquier Linux

- Backend reescrito sin `/api/exec`: fichas y vías construidas en el servidor, token de sesión con ticket de un uso.
- Cualquier distro: apt, dnf, yum, zypper, pacman, apk, xbps, eopkg, emerge, rpm-ostree, transactional-update y Nix;
  paquetes de otra distro como app portátil o en un contenedor (distrobox).
- Lectores propios (sin ejecutar nada) de deb, rpm, Arch, apk de Alpine, AppImage, ELF, PE, `.lnk`, APK de Android.
- Windows: Wine portátil con un prefijo por app, aislado con `bwrap`, instaladores silenciosos, componentes,
  Microsoft 365 (winecx + ODT, experimental), Bottles y Windows real en una ventana.
- Photoshop y los demás programas de Adobe con su instalador oficial (LinDobe, experimental).
- Android: APK Starter, Waydroid, Lunaria, `.aab` con bundletool. Apple: Lunaria, Impactor, Darling, macOS en una ventana.
- GitHub (última versión con SHA-256 o compilar en `bwrap`), PPA, Flathub, F-Droid (firma GPG), Google Play, webs como apps.
- Búsqueda unida en la distro, Flathub, winget, F-Droid, Homebrew (Mac), Snap, AppImage y Arch, y el catálogo entero de cada sistema.
- Lo que Omninstall trajo de Windows, Android, Adobe o GitHub se pone al día desde *Al día*.
- Desinstalador de todo el PC con vista previa y restos a la Papelera; quitar Omninstall no deja rastro.
- Instalar y quitar Omninstall con una sola orden (`curl … | sh`).
- Los drivers del PC: lista, estado, actualizaciones, firmware y aviso semanal en Linux; un archivo propio para Windows y macOS.
- Interfaz nueva (es/en, claro/oscuro, Modo Pro), ventana WebKitGTK, CLI y «Abrir con».
- Más de 300 pruebas y 6 distros reales (Fedora, Arch, openSUSE, Alpine, Void, Debian) instalando y quitando con Omninstall.

## 🔜 Siguiente

1. **Probar en un PC real lo que aún no se ha probado:** Windows y macOS en una ventana, Impactor (con un iPhone),
   Lunaria, Bottles y Steam.
2. **Empaquetar Omninstall**: Flatpak propio (con permiso a `flatpak-spawn --host`) y `.deb`/`.rpm` mínimos.
3. **Instantánea antes de tocar el sistema** (Timeshift o Snapper si existen) en Modo Pro.
