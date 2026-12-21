# Hoja de ruta

## ✅ 1.x (2026-11): el instalador de Linux Mint

Arrastrar `.deb`, AppImage, `.tar.gz`, `.sh` y `.flatpakref`; tienda APT/Flathub; limpieza y diagnóstico.

## ✅ 2.0 (2026-12): cualquier cosa en cualquier Linux

- Backend reescrito sin `/api/exec`: fichas y vías construidas en el servidor, token de sesión con ticket de un uso.
- Cualquier distro: apt, dnf, yum, zypper, pacman, apk, xbps, eopkg, emerge, rpm-ostree, transactional-update y Nix;
  paquetes de otra distro como app portátil o en un contenedor (distrobox).
- Lectores propios (sin ejecutar nada) de deb, rpm, Arch, apk de Alpine, AppImage, ELF, PE, `.lnk`, APK de Android.
- Windows: Wine portátil con un prefijo por app, instaladores silenciosos, componentes, Microsoft 365 (winecx + ODT,
  experimental), Bottles y Windows real en una ventana.
- Android: APK Starter, Waydroid, Lunaria. Apple: Lunaria, Impactor, Darling, macOS en una ventana.
- GitHub (última versión con SHA-256 o compilar), PPA, Flathub, F-Droid, Google Play, webs como apps.
- Búsqueda unida en la distro, Flathub, winget (17 000 apps) y F-Droid.
- Interfaz nueva (es/en, claro/oscuro, Modo Pro), ventana WebKitGTK, CLI y «Abrir con».
- 50+ pruebas: seguridad HTTP, extracción, formatos, distros simuladas, compatibilidad con Python 3.8.

## 🔜 Siguiente

1. **Seguridad** (por orden de `docs/SEGURIDAD.md`): Wine aislado por app (sin `Z:`), compilar dentro de `bwrap`,
   SHA-256 de F-Droid desde su índice firmado.
2. **Probar en distros reales** (Fedora, Arch, openSUSE, Alpine, una atómica) y anotar lo que falle.
3. **Actualizar apps portátiles y de GitHub** desde *Mis apps* (comparar con la última versión publicada).
4. **Empaquetar Omnis**: Flatpak propio (con permiso a `flatpak-spawn --host`) y `.deb`/`.rpm` mínimos.
5. **Instantánea antes de tocar el sistema** (Timeshift o Snapper si existen) en Modo Pro.
