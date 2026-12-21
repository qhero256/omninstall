# Seguridad de Omnis

> Regla del dueño: **ESTE PROYECTO DEBE CONTAR CON LOS ÚLTIMOS Y MÁS ALTOS ESTÁNDARES DE SEGURIDAD Y CIBERSEGURIDAD
> QUE EXISTEN A HOY.** Nadie serio puede prometer algo «invulnerable»; sí capas de defensa, normas actuales, auditoría
> con pruebas y nada de secretos en el código. Revisión de Omnis 2.0: 2026-12-21. Al arreglar algo de «Lo que falta»,
> muévelo a «Ya cumple» con su archivo y su prueba. Resumen en inglés para GitHub: `SECURITY.md`.

Omnis instala software: su servidor local prepara órdenes que se ejecutan en el PC, algunas con `pkexec` (root).
Cualquier fallo aquí equivale a ejecutar código en el equipo del usuario.

## Superficie de ataque

| Puerta | Quién llega | Archivo |
|---|---|---|
| Servidor en `127.0.0.1:52520` (UI + API) | procesos de este PC; webs abiertas en el navegador (CSRF, DNS rebinding) | `backend/server.py` |
| Archivos que se sueltan o se descargan (`.deb`, `.sh`, `.tar.*`, `.exe`, `.apk`…) | quien hizo ese archivo | `backend/formats.py`, `inspector.py`, `linux.py`, `windows.py` |
| Datos de tiendas y repos (nombres, descripciones, iconos de APT, Flathub, winget, F-Droid, GitHub) | quien controle esa tienda o ese repo | `backend/store.py`, `links.py`, `ui/app.js` |
| Motores descargados (Wine, winecx, Lunaria, Darling, APK Starter, dockur) | sus autores y su forma de publicar | `windows.py`, `android.py`, `apple.py` |
| CLI `bin/omnis` | el usuario | `bin/omnis` |

## Normas de referencia

- **OWASP ASVS 5.0**: V1 (inyección y codificación de salida), V3 (frontend: CSP, marcos), V4 (API), V5 (subidas y
  comprimidos), V8 (autorización), V15 (código seguro).
- **OWASP Top 10:2025**: A01 control de acceso, A05 inyección, A06 diseño inseguro, A08 integridad del software.
- **CWE-78** (órdenes), **CWE-352** (CSRF contra `localhost`), **CWE-22** (tar slip), **CWE-59** (enlaces),
  **CWE-494** (descargas sin comprobar).

## Lo que ya cumple (Omnis 2.0, con su prueba en `tests/test_omnis.py`)

- **No existe `/api/exec`**: la página solo manda el id de la ficha y el id de la vía; el servidor reconstruye las
  órdenes → `server.py` (`SUBJECTS`, `api_install`). Prueba `TestSeguridad.test_no_hay_api_exec`.
- **Solo desde su ventana**: `127.0.0.1`; `Host`, `Origin` y `Sec-Fetch-Site` comprobados; token aleatorio de sesión en
  `X-Omnis-Token`; la ventana lo recibe con un ticket de un solo uso que caduca a los 60 s → `server.Handler.allowed`,
  `authed`, `hello`. Pruebas `test_sin_token_401`, `test_host_ajeno_403`, `test_origin_ajeno_403`,
  `test_cross_site_403`, `test_ticket_un_solo_uso`, `test_ticket_pide_token`.
- **Token privado**: `$XDG_RUNTIME_DIR/omnis/server.json` con modo 600 y carpeta 700 → `server.write_run`. Prueba
  `test_ficheros_de_arranque_privados`.
- **Cabeceras**: CSP estricta (`script-src 'self'`, sin `unsafe-eval`), `X-Frame-Options: DENY`, `nosniff`,
  `no-referrer`, sin CORS. Prueba `test_cabeceras`. Los archivos de `ui/` no se salen de su carpeta
  (`test_no_sale_de_ui`).
- **Órdenes citadas**: todo nombre de paquete pasa por `system.VALID`; las órdenes son listas sin shell y, cuando van
  como root, se unen con `shlex.join` en un solo `pkexec` → `core.as_root`. Pruebas `test_as_root_cita`,
  `test_quitar_solo_nombres_validos`, `TestDistros.test_ordenes_de_instalar`.
- **HTML sin inyección**: la página crea todo con `textContent` (`h()` en `ui/app.js`); los iconos solo se aceptan con
  `https:` o `data:image`.
- **Comprimidos que no se salen**: lectores propios de tar, cpio, zip y 7z; rechazan `..`, enlaces que salen y
  escritura a través de enlaces; las rutas absolutas se quedan dentro; sin setuid; topes de tamaño y de número de
  archivos → `formats.extract_*`. Pruebas `TestExtraccion.*`.
- **Nada descargado se ejecuta para inspeccionarlo**: ELF (incluidas sus librerías, sin `ldd`), PE, deb, rpm, Arch,
  apk y AppImage (con `unsquashfs` y desplazamiento) se leen como datos → `formats.py`, `linux.missing_libs`. Prueba
  `test_elf_needed_sin_ejecutar`.
- **Descargas íntegras**: solo HTTPS; SHA-256 de GitHub (`digest`), de winget (`InstallerSha256`) y de los motores; si no
  coincide, se borra → `core.download`, `core.fetch`. Prueba `test_descarga_solo_https`. El motor de Windows se niega a
  bajar sin SHA-256 publicado.
- **Scripts nunca como root**, y sus líneas peligrosas (`curl | sudo sh`, `rm -rf /`…) se enseñan antes →
  `linux.script_routes`, `inspector.DANGER`. Prueba `test_script_peligroso`. Lo mismo en `.bat`, `.cmd`, `.ps1`,
  `.vbs` y `.reg` (formatear, borrar unidades, `iex`/`DownloadString`, apagar el antivirus, tocar `Z:`, claves `Run`)
  → `inspector.DANGER_WIN`. Prueba `test_scripts_de_windows`.
- **Lo peligroso pide confirmación expresa**: en la ventana (`confirm`, sin botón verde ni «Recomendada»), en el
  servidor (`api_install` exige `confirmed: true`) y en la CLI (`--yes`); un archivo bajado de un enlace que resulte
  peligroso nunca se instala solo → `core.inspect_steps`. Prueba `test_lo_peligroso_pide_confirmacion`.
- **7-Zip encerrado**: la 23.01 de Ubuntu/Mint tiene fallos conocidos (enlaces que escriben fuera al extraer,
  CVE-2025-55188; Zstandard, CVE-2024-11477). Listar y extraer corre en `bwrap` con el sistema en solo lectura, sin red
  y escribiendo solo en su destino; además se borran los enlaces que salen → `formats.jail`, `extract_7z`, `list_7z`.
  Prueba `test_7zip_encerrado`. Sin `bwrap` usable se ejecuta sin jaula (queda la limpieza de enlaces).
- **Nada enorme sin pedirlo**: la CLI y las descargas desde enlaces nunca eligen solas una máquina virtual ni una vía
  manual → `links.automatic`. Prueba `test_nunca_una_maquina_virtual_sin_pedirla`.
- **Instalar APK divididos como root**: el guion solo lee archivos normales (no enlaces) del propio usuario →
  `android.SPLIT_INSTALL`.
- **Imágenes de sistema sin tocarlas**: QEMU arranca discos con `snapshot=on` y los ISO como CD de solo lectura; Boxes y
  DOSBox van en Flatpak (DOSBox solo ve la carpeta del programa) → `windows.qemu_steps`, `boxes_steps`, `dos_steps`.
- **Ajustes**: `POST /api/settings` solo acepta `donate_hidden` booleano; la URL de donaciones vive en el código
  (`core.DONATE_URL`) y solo se muestra si es `https://`. Prueba `test_ajustes_de_donaciones`.
- **Cuerpos con longitud falsa** (`Content-Length` negativo o no numérico) se rechazan con 400. Prueba
  `test_longitud_falsa`.
- **El servidor no corre como root** (salvo `OMNIS_ALLOW_ROOT`) y root solo con `pkexec` por tarea → `server.main`,
  `core.as_root`.
- **Quitar solo borra lo suyo**: rutas dentro de las carpetas de Omnis y apuntadas en su registro → `core.ours`,
  `core.remove_paths`. Pruebas `test_registro_y_borrado_seguro`, `test_ours`.
- **Accesos del menú bien citados** (especificación Desktop Entry, sin saltos de línea en `Name`) → `core.exec_quote`,
  `core.desktop_entry`. Pruebas `test_exec_quote`, `test_acceso_del_menu`.
- **Subidas** por trozos, con nombre saneado, carpeta única y tope de 64 GB con espacio comprobado; las de más de un día
  se borran al arrancar → `server.api_upload`. Prueba `test_subida_con_nombre_peligroso`.
- **Máquinas virtuales** (Windows y macOS): puertos solo en `127.0.0.1` → `windows.vm_steps`, `apple.mac_vm_route`.
- Sin secretos en el código; sin dependencias externas (solo biblioteca estándar).

## Lo que falta (por orden de riesgo)

1. **MEDIO · Wine no es una caja de arena.** Un programa de Windows ve la carpeta personal (unidad `Z:` y enlaces de
   «Documentos»). **Arreglo**: opción «aislado» por app (quitar `Z:` y los enlaces, como `winetricks sandbox`) copiando
   antes el instalador a `C:`; o Bottles (Flatpak) para lo que no sea de confianza. Ojo: sin `Z:` dejan de funcionar
   «Abrir con» (las rutas `/home/…` que recibe el programa) y `msiexec /i` con rutas de Linux: hay que pasarlas a
   rutas de Windows (`winepath -w`) antes. **[sin probar]**: aquí no se puede ejecutar Wine con programas bajados.
2. **MEDIO · Compilar código descargado** ejecuta los scripts de compilación del proyecto con tu usuario (inevitable al
   compilar). Va como vía «manual» y avisa; **arreglo** posible: compilar dentro de `bwrap` sin red tras descargar
   dependencias.
3. **MEDIO · APK de F-Droid sin comprobar su SHA-256.** F-Droid lo publica en su índice firmado (`index-v2.json`).
   **Arreglo**: leer el hash del índice y pasarlo a `download()`.
4. **BAJO · Enlaces directos `https://…/archivo`** y apps portátiles: se comprueba el origen (HTTPS) pero no hay hash que
   comparar; la ficha lo dice («Instálalo solo si confías en esa web»).
5. **BAJO · Motores de la comunidad.** `winecx-bottles` compila CrossOver desde sus fuentes con GitHub Actions y publica
   SHA-256; es de terceros. Revisar sus versiones con `scripts/actualizar-herramientas.sh` antes de cambiar la fijada.
6. **BAJO · `.appinstaller` y bundletool**: el paquete al que apunta un `.appinstaller` solo se exige por HTTPS (no
   trae hash); bundletool se comprueba con el SHA-256 de GitHub cuando lo publica.
7. **Proceso.** Hecho el 2026-12-21: `git init` (sin commits aún, decisión del dueño) y borrado el código 1.x.

## Cómo revisar otra vez

- `python3 tests/test_omnis.py` (sin red, segundos) y `OMNIS_NET=1 python3 tests/test_omnis.py`.
- `grep -n "shell=True\|os.system\|innerHTML\|eval(" backend/*.py bin/omnis ui/app.js` → nada nuevo sin justificar.
- Cada dato de fuera que acabe en una orden: validado (`VALID`, `slug`) y en una lista de argumentos.
