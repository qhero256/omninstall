# 🌐 Ecosistema de Proyectos Similares y Guía de Integración (GITHUB_INTEGRATIONS.es.md)

🇬🇧 [English](GITHUB_INTEGRATIONS.md) · 🇪🇸 **Español**

> Documento de referencia de la versión 1.x (los métodos y proyectos siguen valiendo como contexto). Lo que hace
> Omninstall 2.0 y cómo: `README.es.md` y `docs/ARCHITECTURE.es.md`.

Omninstall no reinventa la rueda de forma aislada. Su gran fortaleza es que puede **orquestar e integrarse fluidamente** con las mejores herramientas de código abierto existentes en el ecosistema Linux para ofrecer la experiencia definitiva:

```mermaid
graph TD
    Omninstall[("🌟 Omninstall Hub Central")]
    
    Omninstall -->|AppImages & Portables| GearLever["🚀 Gear Lever<br/>(github.com/mijorus/gearlever)"]
    Omninstall -->|Multi-Repo Engine| Bauh["📦 Bauh<br/>(github.com/vinifmor/bauh)"]
    Omninstall -->|Instaladores 1-Clic| PiApps["🥧 Pi-Apps<br/>(github.com/Botspot/pi-apps)"]
    Omninstall -->|Software Windows .exe| Bottles["🍷 Bottles<br/>(github.com/bottlesdevs/Bottles)"]
    Omninstall -->|Actualización Universal| Topgrade["⚡ Topgrade<br/>(github.com/topgrade-rs/topgrade)"]
    Omninstall -->|Limpieza Flatpak| Warehouse["🏭 Warehouse<br/>(github.com/flathub-infra/warehouse)"]
    Omninstall -->|Contenedores Distro| Distrobox["📦 Distrobox<br/>(github.com/89luca89/distrobox)"]
    Omninstall -->|Permisos Sandbox| Flatseal["🛡️ Flatseal<br/>(github.com/tchx84/Flatseal)"]
```

---

## 1. Gear Lever (`mijorus/gearlever`)
- **Repositorio**: [https://github.com/mijorus/gearlever](https://github.com/mijorus/gearlever)
- **Qué hace**: Gestiona AppImages, los traslada a un directorio configurado, extrae sus iconos vectoriales, actualiza mediante zsync y crea entradas `.desktop`.
- **Cómo lo integra Omninstall**:
  - En `backend/engine.py`, Omninstall detecta si `gearlever` está instalado en el sistema (`which gearlever` o flatpak `it.mijorus.gearlever`).
  - Si está disponible, delega la actualización incremental de AppImages y la sincronización delta.
  - Omninstall emula el flujo nativo de Gear Lever para usuarios que no lo tengan instalado: mueve a `~/.local/bin/`, otorga permisos `+x` y crea el archivo `.desktop` en `~/.local/share/applications/`.

---

## 2. Bauh (`vinifmor/bauh`)
- **Repositorio**: [https://github.com/vinifmor/bauh](https://github.com/vinifmor/bauh)
- **Qué hace**: Gestor gráfico de paquetes escrito en Python/Qt que unifica AppImage, Arch (AUR), Flatpak, Snap y Debian (.deb).
- **Cómo lo integra Omninstall**:
  - Bauh cuenta con una arquitectura de plugins (`bauh.gems`). Cada gem maneja un tipo de paquete.
  - Omninstall utiliza el mismo modelo mental: backend desacoplado que inspecciona y despacha a gestores especializados.
  - Omninstall puede consultar la base de datos de Bauh o interactuar con su CLI para indexar paquetes multiformato.

---

## 3. Pi-Apps (`Botspot/pi-apps`)
- **Repositorio**: [https://github.com/Botspot/pi-apps](https://github.com/Botspot/pi-apps)
- **Qué hace**: Es la tienda de aplicaciones más grande para Linux basada en scripts de shell probados y auditados para cientos de programas que no están en los repositorios oficiales.
- **Cómo lo integra Omninstall**:
  - Pi-Apps tiene una estructura de carpetas abierta: cada aplicación tiene un script `install`, `uninstall` y `check-installed`.
  - Omninstall puede clonar o descargar dinámicamente scripts de recetas de Pi-Apps para aplicaciones difíciles (ej: compilaciones de Discord Canary, editores especializados, emuladores) y ejecutarlos a través de su motor con diálogo de confirmación y creación de snapshot en Timeshift.

---

## 4. Warehouse (`flathub-infra/warehouse`)
- **Repositorio**: [https://github.com/flathub-infra/warehouse](https://github.com/flathub-infra/warehouse)
- **Qué hace**: Herramienta de gestión avanzada de Flatpaks. Permite desinstalar en lote, gestionar repositorios, inspeccionar metadatos y **limpiar datos de usuario huérfanos** en `~/.var/app/`.
- **Cómo lo integra Omninstall**:
  - La pestaña de **Limpieza de Raíz** de Omninstall (`backend/cleaner.py`) implementa la misma heurística de Warehouse:
    ```bash
    # Escanea carpetas en ~/.var/app/ que no corresponden a ningún flatpak instalado actualmente
    flatpak list --app --columns=application
    ```
  - Permite al usuario eliminar con 1 clic los datos residuales de apps desinstaladas meses atrás.

---

## 5. Bottles (`bottlesdevs/Bottles`)
- **Repositorio**: [https://github.com/bottlesdevs/Bottles](https://github.com/bottlesdevs/Bottles)
- **Qué hace**: Entorno moderno para ejecutar software y videojuegos de Windows (.exe / .msi) mediante prefijos de Wine aislados ("botellas").
- **Cómo lo integra Omninstall**:
  - Cuando un usuario dummie arrastra un archivo `.exe` o `.msi` al dropzone de Omninstall:
    1. Omninstall detecta que es un binario de Windows (PE32/PE64).
    2. Comprueba si Bottles está instalado (`flatpak info com.usebottles.bottles`).
    3. Si está instalado, lo ejecuta en la botella por defecto:
       ```bash
       flatpak run com.usebottles.bottles -e "/ruta/al/instalador.exe"
       ```
    4. Si no está instalado, Omninstall ofrece un botón directo: *"Instalar Bottles con 1 Clic desde Flathub"*.

---

## 6. Topgrade (`topgrade-rs/topgrade`)
- **Repositorio**: [https://github.com/topgrade-rs/topgrade](https://github.com/topgrade-rs/topgrade)
- **Qué hace**: CLI escrito en Rust que detecta todas las herramientas instaladas en el sistema (APT, Flatpak, Snap, Homebrew, pipx, cargo, npm, firmware) y las actualiza todas en una sola pasada.
- **Cómo lo integra Omninstall**:
  - La pestaña **"Todo al Día"** de Omninstall se inspira en el principio de Topgrade:
    - En lugar de obligar al usuario a abrir `mintupdate`, ejecutar `flatpak update` y luego `snap refresh`, Omninstall orquesta una cola unificada de actualización con barra de progreso consolidada.

---

## 7. Distrobox (`89luca89/distrobox`)
- **Repositorio**: [https://github.com/89luca89/distrobox](https://github.com/89luca89/distrobox)
- **Qué hace**: Permite ejecutar cualquier distribución de Linux dentro de un contenedor en la terminal, con integración total de gráficos X11/Wayland, audio y carpetas de usuario.
- **Cómo lo integra Omninstall**:
  - Resuelve el problema: *"Quiero un programa que solo existe en el AUR de Arch o en Fedora (.rpm), pero estoy en Linux Mint"*.
  - Omninstall puede crear automáticamente un contenedor ligero (`distrobox create -n arch-box --image archlinux:latest`), instalar el paquete deseado y exportar su icono al menú de Linux Mint con:
    ```bash
    distrobox-export --app nombre_programa
    ```

---

## 8. Flatseal (`tchx84/Flatseal`)
- **Repositorio**: [https://github.com/tchx84/Flatseal](https://github.com/tchx84/Flatseal)
- **Qué hace**: Editor gráfico de permisos de Flatpak (acceso al sistema de archivos, red, cámara, etc.).
- **Cómo lo integra Omninstall**:
  - En el **Modo Pro**, Omninstall permite al usuario configurar qué accesos tiene una app instalada por Flatpak mediante `flatpak override`.

---

## Matriz de Cobertura de Omninstall vs Proyectos de Referencia

| Característica | Omninstall | MintInstall | Bauh | Gear Lever | Pi-Apps | Warehouse |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Arrastrar y soltar cualquier instalador** | ✅ Sí | ❌ No | ❌ No | Solo AppImage | ❌ No | ❌ No |
| **Las 6 preguntas antes de instalar** | ✅ Sí | ❌ No | ❌ No | ❌ No | ❌ No | ❌ No |
| **Modo Simple (Dummie) y Modo Pro** | ✅ Sí | ❌ No | ❌ No | ❌ No | ❌ No | ❌ No |
| **Limpieza de Raíz (rc + cachés)** | ✅ Sí | ❌ No | Parcial | ❌ No | ❌ No | Solo Flatpak |
| **Diagnóstico ("¿De dónde salió?")** | ✅ Sí | ❌ No | ❌ No | ❌ No | ❌ No | ❌ No |
| **Consola en vivo transparente** | ✅ Sí | ❌ No | Parcial | ❌ No | Parcial | ❌ No |
| **Instalador unificado .deb/.rpm/.tar/.sh** | ✅ Sí | Solo deb | Parcial | Solo AppImage | Solo scripts | Solo Flatpak |
| **Puntos de restauración Timeshift** | ✅ Sí | Parcial | ❌ No | ❌ No | ❌ No | ❌ No |
