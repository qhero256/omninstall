# Seguridad de Omninstall

🇬🇧 [English](SECURITY-DETAILS.md) · 🇪🇸 **Español**

> Regla del dueño: **ESTE PROYECTO DEBE CONTAR CON LOS ÚLTIMOS Y MÁS ALTOS ESTÁNDARES DE SEGURIDAD Y CIBERSEGURIDAD
> QUE EXISTEN A HOY.** Nadie serio puede prometer algo «invulnerable»; sí capas de defensa, normas actuales, auditoría
> con pruebas y nada de secretos en el código. Revisión de Omninstall 2.0: 2026-12-21. Al arreglar algo de «Lo que falta»,
> muévelo a «Ya cumple» con su archivo y su prueba. Resumen en inglés para GitHub: `SECURITY.md`.

Omninstall instala software: su servidor local prepara órdenes que se ejecutan en el PC, algunas con `pkexec` (root).
Cualquier fallo aquí equivale a ejecutar código en el equipo del usuario.

## Superficie de ataque

| Puerta | Quién llega | Archivo |
|---|---|---|
| Servidor en `127.0.0.1:52520` (UI + API) | procesos de este PC; webs abiertas en el navegador (CSRF, DNS rebinding) | `backend/server.py` |
| Archivos que se sueltan o se descargan (`.deb`, `.sh`, `.tar.*`, `.exe`, `.apk`…) | quien hizo ese archivo | `backend/formats.py`, `inspector.py`, `linux.py`, `windows.py` |
| Datos de tiendas y repos (nombres, descripciones, iconos de APT, Flathub, winget, F-Droid, GitHub) | quien controle esa tienda o ese repo | `backend/store.py`, `links.py`, `ui/app.js` |
| Motores descargados (Wine, winecx, LinDobe, Lunaria, Darling, APK Starter, dockur) | sus autores y su forma de publicar | `windows.py`, `adobe.py`, `android.py`, `apple.py` |
| CLI `bin/omninstall` | el usuario | `bin/omninstall` |

## Normas de referencia

- **OWASP ASVS 5.0**: V1 (inyección y codificación de salida), V3 (frontend: CSP, marcos), V4 (API), V5 (subidas y
  comprimidos), V8 (autorización), V15 (código seguro).
- **OWASP Top 10:2025**: A01 control de acceso, A05 inyección, A06 diseño inseguro, A08 integridad del software.
- **CWE-78** (órdenes), **CWE-352** (CSRF contra `localhost`), **CWE-22** (tar slip), **CWE-59** (enlaces),
  **CWE-494** (descargas sin comprobar).

## Lo que ya cumple (Omninstall 2.0, con su prueba en `tests/test_omninstall.py`)

- **No existe `/api/exec`**: la página solo manda el id de la ficha y el id de la vía; el servidor reconstruye las
  órdenes → `server.py` (`SUBJECTS`, `api_install`). Prueba `TestSeguridad.test_no_hay_api_exec`.
- **Solo desde su ventana**: `127.0.0.1`; `Host`, `Origin` y `Sec-Fetch-Site` comprobados; token aleatorio de sesión en
  `X-Omninstall-Token`; la ventana lo recibe con un ticket de un solo uso que caduca a los 60 s → `server.Handler.allowed`,
  `authed`, `hello`. Pruebas `test_sin_token_401`, `test_host_ajeno_403`, `test_origin_ajeno_403`,
  `test_cross_site_403`, `test_ticket_un_solo_uso`, `test_ticket_pide_token`.
- **Solo tú, no otros usuarios del PC**: a cada conexión se le pregunta al sistema de quién es (`/proc/net/tcp`); si no es
  tuya, se cierra sin contestar → `server.whose`. Y la ventana recibe su ticket por la entrada, no en la lista de procesos.
  Pruebas `test_otro_usuario_del_pc_no_entra`, `test_la_ventana_no_ensena_su_tique`.
- **Root solo instala lo que miraste**: un `.deb`, `.rpm`, Snap… se copia primero a una carpeta de root y se instala esa copia
  solo si su SHA-256 es el de la ficha: aunque otro programa cambie el archivo mientras escribes la contraseña →
  `core.checked`. Prueba `test_root_instala_solo_lo_que_se_miro`.
- **Token privado**: `$XDG_RUNTIME_DIR/omninstall/server.json` con modo 600 y carpeta 700 → `server.write_run`. Prueba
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
  archivos → `formats.extract_*`. Los enlaces encadenados que acaban saliéndose se borran siempre, también si la
  extracción falla a medias (`formats._links`), y antes de escribir se mide el espacio libre. Pruebas `TestExtraccion.*`,
  `test_enlaces_encadenados_que_se_salen`, `test_no_llena_el_disco`.
- **Nada descargado se ejecuta para inspeccionarlo**: ELF (incluidas sus librerías, sin `ldd`), PE, deb, rpm, Arch,
  apk y AppImage (con `unsquashfs` y desplazamiento) se leen como datos → `formats.py`, `linux.missing_libs`. Prueba
  `test_elf_needed_sin_ejecutar`.
- **Descargas íntegras**: solo HTTPS; SHA-256 de GitHub (`digest`), de winget (`InstallerSha256`) y de los motores; si no
  coincide, se borra → `core.download`, `core.fetch`. Prueba `test_descarga_solo_https`. El motor de Windows y el
  DirectX de los juegos (DXVK, vkd3d-proton) llevan su versión y su SHA-256 escritos en el código (`windows.WINE`,
  `directx.py`): se usa la versión probada, no la última que aparezca. El motor de Office se niega a bajar sin SHA-256
  publicado. Pruebas `test_motor_probado_y_no_el_ultimo`, `TestDirectX`. Las DLL de DirectX se
  copian desde dentro de la caja: un enlace dejado allí no las saca de ella.
- **Los catálogos enteros también son datos de fuera**: llegan por HTTPS de su dirección oficial y se leen en un proceso
  aparte (`python3 -I`, 2 GB de memoria como mucho y no más de 250 MB descomprimidos), lejos del servidor; solo quedan
  nombres, textos e identificadores con forma válida. Lo que se instala se comprueba otra vez en su origen: winget y
  Homebrew dan el SHA-256 (si una app de Mac no lo tiene, su ficha lo dice) y F-Droid firma → `catalog.py`, `digest.py`,
  `store.cask_steps`. Pruebas `TestCatalogo`.
- **Actualizar es instalar como cualquier otra vez**: el registro solo guarda de dónde vino la app; la versión, el archivo y
  su SHA-256 se vuelven a pedir, lo peligroso la para, y un `.deb` más viejo nunca sustituye a uno más nuevo →
  `upkeep.renew_job`, `linux.routes`. Prueba `test_un_deb_mas_viejo_que_el_que_hay`.
- **Scripts nunca como root**, y sus líneas peligrosas (`curl | sudo sh`, `rm -rf /`…) se enseñan antes →
  `linux.script_routes`, `inspector.DANGER`. Prueba `test_script_peligroso`. Lo mismo en `.bat`, `.cmd`, `.ps1`,
  `.vbs` y `.reg` (formatear, borrar unidades, `iex`/`DownloadString`, apagar el antivirus, tocar `Z:`, claves `Run`)
  → `inspector.DANGER_WIN`. Prueba `test_scripts_de_windows`.
- **Lo peligroso pide confirmación expresa**: en la ventana (`confirm`, sin botón verde ni «Recomendada»), en el
  servidor (`api_install` exige `confirmed: true`) y en la CLI (`--yes`); un archivo bajado de un enlace que resulte
  peligroso nunca se instala solo → `core.inspect_steps`. Prueba `test_lo_peligroso_pide_confirmacion`.
- **7-Zip encerrado**: la 23.01 de Ubuntu/Mint tiene fallos conocidos (enlaces que escriben fuera al extraer,
  CVE-2025-55188; Zstandard, CVE-2024-11477). Listar y extraer corre en `bwrap` con el sistema en solo lectura, sin red
  y escribiendo solo en su destino; además se borran los enlaces que salen → `jail.box`, `extract_7z`, `list_7z`.
  Prueba `TestCaja.test_7zip_encerrado`.
- **Sin caja no se ejecuta**: Ubuntu 24.04 (y algunos Mint 22) prohíbe bubblewrap a lo que abres desde el menú
  (`kernel.apparmor_restrict_unprivileged_userns`). Ahí, los programas de Windows, compilar y 7-Zip se niegan a correr
  (`jail.Closed`) hasta que activas el aislamiento, una vez, con tu contraseña: root instala una copia propia de `bwrap`
  (se renueva cuando el sistema actualiza la suya) y el perfil que Ubuntu tiene para él, con un nombre que solo usa
  Omninstall, así que los demás programas no ganan nada; lo que corre dentro no tiene ninguna capacidad.
  `omninstall setup --remove` borra las dos cosas → `system.box_on`, `box_off`. Pruebas `TestSinCaja`.
- **Lo que entra en la caja**: solo las variables de una lista (`jail.ENV`: ni tokens, ni claves, ni bus de sesión),
  puestas antes de que arranque `bwrap` para que tampoco se lean en `/proc/1/environ`. Pruebas `TestCajaPiezas`.
- **Nada enorme sin pedirlo**: la CLI y las descargas desde enlaces nunca eligen solas una vía que monta un sistema
  entero (`links.MACHINES`: máquina virtual, Boxes, QEMU, Waydroid, Darling, contenedor) ni una manual → `links.automatic`.
  Prueba `test_nunca_una_maquina_virtual_sin_pedirla` (antes, `omninstall install` de una ISO instalaba GNOME Boxes solo).
- **Runtimes de Flatpak**: los que llegan con una app se apuntan (`flatpak-runtimes.json`) y se quitan cuando ya no los
  usa nadie; los del dueño, nunca → `linux.drop_unused_runtimes`. Prueba `test_runtimes_de_flatpak_se_van_con_la_app`.
- **Instalar APK divididos como root**: el guion solo lee archivos normales (no enlaces) del propio usuario →
  `android.SPLIT_INSTALL`.
- **Imágenes de sistema sin tocarlas**: QEMU arranca discos con `snapshot=on` y los ISO como CD de solo lectura; Boxes y
  DOSBox van en Flatpak (DOSBox solo ve la carpeta del programa) → `windows.qemu_steps`, `boxes_steps`, `dos_steps`.
- **Ajustes**: `POST /api/settings` solo acepta `donate_hidden` booleano (la fecha la pone el servidor); la URL de donaciones
  (`core.DONATE_URL`, solo se muestra si es `https://`), las carteras y el código QR viven en el código, y las pruebas
  guardan su huella: una dirección cambiada no pasa. Pruebas `test_ajustes_de_donaciones`, `test_carteras_de_donaciones`.
- **Cuerpos con longitud falsa** (`Content-Length` negativo o no numérico) se rechazan con 400. Prueba
  `test_longitud_falsa`.
- **El servidor no corre como root** (salvo `OMNINSTALL_ALLOW_ROOT`) y root solo con `pkexec` por tarea → `server.main`,
  `core.as_root`.
- **Quitar solo borra lo suyo**: rutas dentro de las carpetas de Omninstall y apuntadas en su registro → `core.ours`,
  `core.remove_paths`. Pruebas `test_registro_y_borrado_seguro`, `test_ours`.
- **Accesos del menú bien citados** (especificación Desktop Entry, sin saltos de línea en `Name`) → `core.exec_quote`,
  `core.desktop_entry`. Pruebas `test_exec_quote`, `test_acceso_del_menu`.
- **Subidas** por trozos, con nombre saneado, carpeta única y tope de 64 GB con espacio comprobado; las de más de un día
  se borran al arrancar → `server.api_upload`. Prueba `test_subida_con_nombre_peligroso`.
- **Máquinas virtuales** (Windows y macOS): puertos solo en `127.0.0.1` → `windows.vm_steps`, `apple.mac_vm_route`.
- **Abrir un archivo en el Windows de verdad:** ese Windows solo ve su carpeta compartida (`~/Omninstall-Windows`), nunca el
  resto de tu PC. Omninstall copia allí el archivo y deja una orden `.json` con su nombre; un guion que solo lee Windows al
  instalarse (`windows.OEM`, montado en modo lectura) la recoge, copia el archivo a sus Descargas y lo abre. La orden lleva
  solo nombres de archivo, sin rutas ni órdenes. Como ese Windows también escribe en la carpeta, Omninstall nunca sigue un
  enlace que haya en ella → `windows.order`, `win_name`. Prueba `test_el_windows_de_verdad_abre_solo_tu_archivo`.
  Con SELinux (Fedora), sus carpetas llevan la etiqueta de ese contenedor y de ningún otro, y el guion que ajusta su Samba
  (`windows.VM_HOOK`) entra en modo lectura. Prueba `test_lo_que_envias_a_un_windows_encendido_se_ve_al_momento`.
- **«Ejecutar» no salta ningún control:** lo que no necesita instalarse pasa por la misma ficha, avisos y confirmación, y se
  abre aislado igual que lo instalado. Un Windows entero (40 GB) nunca se crea sin un «sí» → `server.other_way`. Pruebas
  `test_instalar_o_ejecutar`, `test_ejecutar_y_windows_de_verdad_en_la_ventana`.
- **Desinstalador** (`backend/uninstaller.py`): la página solo manda un id y un vale de un solo uso (15 min) con las
  claves de los restos que encontró la vista previa, nunca rutas ni órdenes; el gestor de paquetes simula antes y se niega
  lo esencial (`PROTECTED`, prioridad required/important, Essential; quitar `nemo` se llevaba Cinnamon); los restos solo
  salen de la carpeta personal, nunca enlaces ni puntos de montaje ni carpetas del escritorio (`NEVER`), y van a la
  Papelera (especificación freedesktop); los grandes (> 500 MB, o medidos a medias) y los que comparte otra app salen sin
  marcar; carpetas del sistema solo `/opt/<x>` o `/usr/local/bin/<x>` sin paquete dueño y sin marcar. Ya no existen
  `/api/remove` ni `/api/apps/remove`. Pruebas `TestDesinstalador` (8) y `test_quitar_solo_nombres_validos`.
- **Imágenes de disco dañadas** no van a una máquina virtual: sin firma de disco → «dañada o cifrada», sin vías; un disco
  sin instalador lo dice antes de descomprimir gigas. Pruebas `TestImagenesDeDisco`.
- **Lanzadores `.desktop` sin inyección:** `exec_quote` quita los caracteres de control (un salto de línea en los
  argumentos de un acceso directo de Windows añadiría claves al lanzador) y los `.lnk` se cortan en el primer `\0`.
  Pruebas `test_exec_quote`, `test_acceso_directo_con_nulo`.
- **Nada se queda al desinstalar:** el motor Wine que ya no usa ninguna app se borra (si `installed.json` no se puede
  leer, no se borra nada); las descargas se vacían también desde la línea de órdenes. Prueba `test_motor_sin_uso_se_borra`.
- **Lo que se ordena dentro de un contenedor no se evalúa fuera:** `distrobox` 1.7 (Ubuntu 24.04, Mint 22) pone la orden
  entre comillas dobles y la evalúa en tu PC: un archivo llamado `$(algo).rpm` ejecutaría ese «algo» fuera. Por ahí solo
  pasan letras y números (base64), que se leen ya dentro → `linux.run_in_box`. Prueba `test_la_orden_llega_entera_al_contenedor`.
- **Podman se va con el último contenedor:** los paquetes que Omninstall instaló para «Windows de verdad» o para una app de otra
  distro se quitan con la última, solo si no hay contenedores, imágenes ni volúmenes de nadie (tampoco de root) y ningún otro
  paquete los necesita. Pruebas `test_podman_se_va_con_el_ultimo_contenedor`, `test_root_unused`.
- **Tus carpetas personales son privadas también sin `user-dirs.dirs`:** un instalador abierto en «Descargas» solo ve lo suyo.
  Prueba `test_carpetas_personales_sin_su_archivo`.
- **Lo que ya tenías no se toca:** el Windows o el Office instalados por otro programa (su carpeta y su motor Wine) nunca
  se ofrecen para parchear ni se van como restos de otra app → `uninstaller.kept_paths`, `is_kept`. El Office que ya estaba
  solo se quita desde su propia ficha: con Office cerrado, viendo antes todo lo que se va y con un «sí» que comprueba también
  el servidor; su carpeta va a la Papelera y el motor se queda si otro programa lo usa → `office_steps`. Pruebas
  `test_el_windows_de_otro_no_se_toca`, `test_parche_nunca_recomienda_el_office_ajeno`,
  `test_carpetas_personales_nunca_toda_la_casa`, `test_el_office_que_ya_estaba_sale_y_se_puede_quitar`,
  `test_el_office_que_ya_estaba_no_se_va_con_otra_cosa`.
- **Cancelar, cortar o decir «no» lo deja como estaba:** si cierras el desinstalador de un programa de Windows, o dices «no» en
  Steam, sus datos no se tocan; mientras se deshace, un segundo «Cancelar» no lo corta; una copia a medias no se queda en el
  disco; un PPA que no sirve se quita, y tus cambios en `/etc` se conservan al instalar o actualizar (`DPKG_FORCE`). Pruebas
  `test_desinstalador_de_windows_cancelado`, `test_juego_de_steam_que_no_se_quita`, `test_cancelar_dos_veces`,
  `test_subida_cortada_no_deja_nada`, `test_ppa_que_no_sirve_se_va`, `test_archivo_de_configuracion_editado`.
- **La línea de órdenes no adivina:** una opción mal escrita no hace nada (antes `remove vlc --dry-run` lo quitaba) y solo se
  instala lo que se llama exactamente así. Pruebas `test_orden_mal_escrita_no_hace_nada`,
  `test_terminal_solo_instala_lo_que_se_llama_asi`.
- **La lista de lo instalado no se pierde:** copia `.bak`, bloqueo entre dos Omninstall a la vez y, si se daña, se aparta y se
  recupera la copia → `core.Registry`. Pruebas `test_lista_danada_se_recupera`, `test_dos_omninstall_a_la_vez`.
- **Nunca código viejo tras actualizar:** el servidor guarda la huella SHA-256 de su código; si cambió y no hay nada en
  marcha, se renueva al abrir. Prueba `test_tras_actualizar_no_queda_el_servidor_viejo`.
- **Programas de Windows en una caja de arena** (`windows.sandbox`, `bwrap`): instalador y programa ven el sistema en
  solo lectura, su propio Windows y, de tu carpeta, solo Escritorio, Descargas, Documentos, Música, Imágenes y Vídeos;
  nunca `~/.ssh`, navegadores, llaveros, otros discos (`/media`, `/mnt`) ni el bus de sesión. Cada programa se abre con
  un lanzador dentro de su Windows que solo deja ver, además, el archivo que abres con él. Un segundo
  programa del mismo Windows entra en la caja que ya está abierta. Pruebas `TestCaja`.
- **Compilar código descargado aislado** (`linux.build_jail`, `jail.box`): los scripts del proyecto no ven tu carpeta personal, solo
  escriben en el código y en su carpeta, y `make`/`configure` van sin red. Prueba `TestCaja.test_compilar_aislado`.
- **APK de F-Droid con su firma**: cada APK se comprueba con su `.asc` y la llave de F-Droid (`37D2 C987 … 1DBA 2E89`,
  publicada en f-droid.org/docs) en un llavero de usar y tirar; sin firma válida no se instala. Prueba `test_firma_de_fdroid`.
- **Desinstalar programas de Windows ajenos**: su desinstalador (el silencioso si lo registra) corre en la caja de arena;
  el texto del registro nunca pasa por un intérprete de órdenes (`win_command`). Prueba `test_wine_registro`.

- **Archivos que se pasan a una app Flatpak** (la ISO a Boxes, el `.apk` a APK Starter): el portal de documentos se los
  deja concedidos aunque la app se vaya; al quitarla, Omninstall los retira (`linux.drop_documents`: si el archivo lo comparte
  otra app, solo se le quita a esta). Prueba `test_flatpak_se_va_con_sus_documentos`.

- **Programas de Adobe** (`backend/adobe.py`): el instalador se baja solo de Adobe, por HTTPS, y la cuenta se escribe en su
  ventana (Omninstall no la ve). LinDobe se comprueba con su SHA-256. Pide toda tu carpeta personal y poder ejecutar órdenes en
  el PC: antes de abrirlo por primera vez se le quita todo lo que pida cada versión y solo le quedan Descargas, Imágenes,
  Vídeos, Música y la gráfica; después se vuelve a leer lo que tiene y, si algo sigue abierto, no se abre
  (`adobe.close_box`). Lo que Omninstall escribe en esa caja (y en el Windows de Office) nunca sigue un enlace que un programa
  haya dejado allí hacia un archivo tuyo (`adobe.put`, `windows.own_dir`). Pruebas `TestAdobe`,
  `test_office_otra_vez_sin_salir_de_su_windows`.
- **Como un programa más del sistema** (`core.desktop_entry`, `core.new_types`): el nombre, las extensiones y los argumentos que
  dice un programa de fuera van escapados en su acceso del menú; «Abrir con» nunca cambia el programa que ya abría ese tipo de
  archivo, y «Desinstalar con Omninstall…» abre la ventana, que pregunta antes. Pruebas `TestComoDelSistema`.

- **Drivers** (`backend/drivers.py`): mirar solo lee. Las actualizaciones vienen de los repositorios firmados de la distro y de
  la LVFS (`fwupd`), nunca de una web; la página envía el id de una pieza y el servidor elige los paquetes de su propia lista
  (`install_steps` solo acepta lo que la distro ofrece para ese dispositivo); con apt, nunca si quitaría otra cosa
  (`--no-remove`). A lo que un dispositivo dice de sí mismo (un USB elige su nombre) se le quitan los caracteres de control.
  Pruebas `TestDrivers`.
- **Drivers en Windows y macOS** (`drivers/`): un archivo legible, sin servidor, que no descarga programas. Los drivers de
  Windows vienen solo de Windows Update (firmados), tras copiar el que había; la ventana no abre más que páginas
  `https://`. En un Mac, solo `softwareupdate`. Los textos de fuera entran escapados en la página.

- Sin secretos en el código; sin dependencias externas (solo biblioteca estándar).

## Riesgos que quedan (no dependen de Omninstall; así se avisan)

1. **Enlaces directos `https://…/archivo` y apps portátiles**: se exige HTTPS, pero la web no publica una huella con la
   que comparar; la ficha lo dice («Instálalo solo si confías en esa web»). Lo mismo con el paquete al que apunta un
   `.appinstaller`.
2. **Motores de la comunidad** (`winecx-bottles`, Kron4ek): se comprueban con un SHA-256 (el de Kron4ek, escrito en el
   código); antes de cambiar la versión fijada, leer sus notas y pasar `games.yml` y `windows.yml`.
3. **Un programa de Windows aún puede usar la red** y lo que tú le guardes en tus carpetas personales: es lo que necesita
   para funcionar (Office inicia sesión, un editor abre Documentos). Lo demás de tu carpeta no lo ve.
   También comparte la pantalla X11, como cualquier programa de X11: ahí una ventana puede leer las teclas de otra (Wayland
   no lo permite). Para algo de lo que no te fíes nada, usa la vía de la máquina virtual.
   A LinDobe le quedan dos permisos que necesita para funcionar: esa misma pantalla X11 y ejecutar programas de 32 bits
   (`--allow=multiarch`), que deja a su alcance más llamadas del núcleo.

4. **Darling tapa la `/dev/shm` de Linux** cada vez que arranca (monta una tmpfs `noexec` antes de aislarse): los
   programas abiertos antes y después ya no comparten esa carpeta. Lo dice su ficha; al quitar Darling, Omninstall retira sus
   capas si no hay archivos de otros (`apple.SHM_LAYERS`) y, si los hay, pide reiniciar. Prueba `test_capas_de_dev_shm_de_darling`.

## Cómo revisar otra vez

- `python3 tests/test_omninstall.py` (sin red, segundos) y `OMNINSTALL_NET=1 python3 tests/test_omninstall.py`.
- `grep -n "shell=True\|os.system\|innerHTML\|eval(" backend/*.py bin/omninstall ui/app.js` → nada nuevo sin justificar.
- Cada dato de fuera que acabe en una orden: validado (`VALID`, `slug`) y en una lista de argumentos.
