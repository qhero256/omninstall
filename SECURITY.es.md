# Política de seguridad

🇬🇧 [English](SECURITY.md) · 🇪🇸 **Español**

Omninstall instala programas y ejecuta órdenes en tu ordenador, algunas como root. La seguridad es la primera regla del
proyecto: ante la duda, gana la opción más segura.

## Informar de un problema

Por favor, **no abras una incidencia pública** para una vulnerabilidad. Usa el botón *Report a vulnerability* de GitHub
(Security → Advisories) en este repositorio. Cuenta qué hiciste, qué pasó y, si puedes, una prueba de concepto. Tendrás
respuesta en menos de una semana; los arreglos de los problemas confirmados van primero, antes que cualquier novedad.

## Modelo de amenazas

| Quién | Qué quiere | Qué se lo impide |
|---|---|---|
| Cualquier web que visites | Llamar a la API local para instalar o ejecutar algo (CSRF, DNS rebinding) | Solo `127.0.0.1`; se comprueban `Host`, `Origin` y `Sec-Fetch-Site`; un token de sesión aleatorio en cada llamada; un vale de un solo uso de 60 s para abrir la ventana; sin CORS |
| Otro usuario del mismo PC | Usar tu Omninstall abierto | El sistema dice de quién es cada conexión: solo se contesta a las tuyas |
| Otro programa de tu usuario | Cambiar un paquete mientras escribes tu contraseña | Root lo copia primero e instala la copia solo si su SHA-256 es el que viste en la ficha |
| Otro programa de tu usuario | Leer el token de sesión | Archivo del token en `$XDG_RUNTIME_DIR/omninstall/` con permisos `0600` (carpeta `0700`) |
| Un instalador, programa o script de compilación malicioso | Leer tus archivos (`~/.ssh`, navegadores), escribir fuera de su carpeta, colar archivos setuid, llenar el disco | Se rechazan el salto de rutas, las rutas absolutas y los enlaces que se escapan; se quitan setuid/setgid; límites de tamaño y de número de archivos; solo extraen los lectores propios de Omninstall; los programas de Windows, 7-Zip y las compilaciones se ejecutan en bubblewrap |
| Un nombre de archivo, paquete, repositorio o descripción malicioso | Inyectar órdenes de shell o HTML | Nombres validados con patrones estrictos y citados con `shlex`; la página solo usa `textContent`; CSP estricta (`script-src 'self'`) |
| Una descarga manipulada | Sustituir un programa o un motor | Solo HTTPS; SHA-256 comprobado cuando el proyecto lo publica (GitHub, winget, motores) y la firma GPG de F-Droid para los APK; si no coincide, se borra |
| Un script que pide root | Hacerse con el sistema | Los scripts nunca se ejecutan como root; las líneas peligrosas (`curl \| sudo sh`, `rm -rf /`…) se muestran antes de ejecutar nada |

## Reglas de diseño

- **No hay ningún punto de la API que ejecute una orden cualquiera**. La página solo envía identificadores; el servidor
  vuelve a construir cada orden.
- Root se pide con `pkexec` (una ventana gráfica por tarea) y solo para los pasos que lo necesitan. El servidor se niega
  a arrancar como root.
- Los instaladores se **examinan como datos**: Omninstall nunca ejecuta un archivo descargado para saber qué es (nada de
  `ldd` ni de `--appimage-extract`).
- Al quitar algo solo se borran rutas dentro de las carpetas que gestiona Omninstall, y solo lo que su registro dice que creó.
- El desinstalador solo actúa sobre lo que encontró su vista previa (un identificador y un token de un solo uso, nunca
  una ruta que venga de la página), se niega a quitar paquetes que el sistema necesita y lleva los restos de tu carpeta
  personal a la Papelera en vez de borrarlos.
- Las apps de Windows se ejecutan en su propio prefijo; las máquinas virtuales de Windows y macOS publican sus puertos
  solo en `127.0.0.1`.
- 7-Zip, que analiza discos y archivos comprimidos de fuentes no fiables, se ejecuta dentro de una **jaula de
  bubblewrap** (sistema de solo lectura, sin red, solo escribe en su destino).
- Los archivos marcados como **peligrosos** (scripts que formatean discos, borran unidades, descargan código oculto, se
  añaden al arranque…) necesitan una confirmación expresa en la ventana, en el servidor y en la línea de órdenes
  (`--yes`); un archivo descargado desde un enlace nunca se instala solo si es peligroso.
- Nada enorme se elige automáticamente: un sistema entero (máquina virtual, Boxes, QEMU, Waydroid, Darling, un
  contenedor de otra distro) solo se pone en marcha cuando tú lo eliges. Los runtimes de Flatpak que trajo Omninstall se van
  con la última app que los usaba.
- Los programas de Windows y sus instaladores se ejecutan en una **caja de arena de bubblewrap**: sistema de solo
  lectura, su propio Windows y, de tu carpeta personal, solo Escritorio, Descargas, Documentos, Música, Imágenes y Vídeos
  (además del archivo que abras con ellos). Nunca ven `~/.ssh`, los navegadores, los llaveros, otros discos ni el bus de
  sesión.
- El código fuente también se **compila en una caja de arena**: los scripts de compilación no ven tu carpeta personal y
  `make`/`configure` no tienen red. Los APK de F-Droid se comprueban con la **firma GPG de F-Droid** antes de instalarlos.
- **Sin caja no se ejecuta**: donde el sistema bloquea bubblewrap (AppArmor en Ubuntu 24.04, Mint 22 y posteriores), no se
  ejecuta ninguna de las tres cosas hasta que la activas con tu contraseña, una vez. Root deja entonces una copia de
  bubblewrap que solo usa Omninstall, con el perfil que el propio Ubuntu tiene para él (lo que corre dentro no recibe
  ninguna capacidad); se va con Omninstall.
- Una tarea que falla o se cancela **no deja nada**: lo que añadió a las carpetas de Omninstall se quita.

La auditoría detallada, con lo que ya está hecho y los riesgos que quedan:
[docs/SEGURIDAD.md](docs/SEGURIDAD.md).
