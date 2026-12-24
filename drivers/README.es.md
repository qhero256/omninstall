# 🔌 Los drivers de tu PC: Windows, Mac y Linux

### [🇬🇧 English](README.md) &nbsp;·&nbsp; 🇪🇸 Español

Un driver (o controlador) es el pequeño programa que deja a tu sistema usar una pieza del PC: la gráfica, el Wi-Fi, el
sonido… Aquí ves **cada pieza, el driver que usa, su versión, de quién es y si está al día**, y puedes actualizarlos desde
la fuente oficial de cada sistema. Mirar no cambia nada. Habla el idioma de tu sistema (12 en total).

| Tu sistema | Qué usar |
|---|---|
| 🪟 **Windows** 10 u 11 | [`Omninstall-Drivers-Windows.cmd`](Omninstall-Drivers-Windows.cmd): un solo archivo, sin instalar nada |
| 🍎 **Mac** con macOS 11 o posterior | [`Omninstall-Drivers-Mac.js`](Omninstall-Drivers-Mac.js): una línea en el Terminal, sin instalar nada |
| 🐧 **Linux** | La pestaña **Drivers** de [Omninstall](../README.es.md), o `omninstall drivers` |

> La app Omninstall completa (instalar y quitar programas) es solo para Linux. En Windows y Mac hay solo esto: los
> drivers.

## 🪟 Windows

1. Abre [esta página](Omninstall-Drivers-Windows.cmd) y pulsa el botón de **descargar** (la flecha, arriba a la derecha).
2. Haz doble clic en el archivo descargado. Si Windows te avisa porque viene de internet, elige
   **Más información → Ejecutar de todas formas** (o **Ejecutar**).
3. Se abre una ventana con tus dispositivos. Primero salen los que tienen un problema o un driver más nuevo.
4. Para actualizar: deja marcados los que quieras y pulsa **Actualizar los marcados**. Windows te pedirá permiso.

¿Prefieres una sola línea? Abre **PowerShell** y pega:

```powershell
irm https://raw.githubusercontent.com/qhero256/omninstall/main/drivers/Omninstall-Drivers-Windows.cmd -OutFile "$env:TEMP\Omninstall-Drivers.cmd"; & "$env:TEMP\Omninstall-Drivers.cmd"
```

**Qué hace antes de cambiar un driver:** le pide a Windows un punto de restauración y te dice si Windows no lo hizo, y
guarda una copia del driver que tienes en `C:\ProgramData\Omninstall\drivers`. Si no puede hacer esa copia, no toca ese
driver. Un firmware no se actualiza con el portátil a batería.

**Para volver atrás:** *Administrador de dispositivos → el dispositivo → Propiedades → Controlador → Revertir al
controlador anterior*.

**Conviene saber:**

- Los drivers nuevos vienen **solo de Windows Update**: firmados, y ofrecidos por Microsoft para tu dispositivo exacto.
  Nada de «packs de drivers» ni de otras webs.
- A veces el fabricante publica uno más nuevo en su web (sobre todo las gráficas NVIDIA, AMD e Intel). El botón **Web
  oficial** te lleva; el archivo nunca lo descarga por ti.
- Los drivers que son de Windows se actualizan con Windows. Si tiene una actualización esperando, te lo dice.

<details>
<summary><b>Desde la terminal</b></summary>

```text
Omninstall-Drivers-Windows.cmd --list [--all]     la lista (--all: también las piezas internas)
Omninstall-Drivers-Windows.cmd --json             lo mismo, para otros programas
Omninstall-Drivers-Windows.cmd --update [ID…]     instala lo que ofrece Windows Update: todo, o solo esos
                                    [--yes]       no pregunta · [--pause] espera una tecla al acabar
```
</details>

## 🍎 Mac

1. Abre el **Terminal** (pulsa <kbd>⌘</kbd> + <kbd>Espacio</kbd>, escribe `Terminal` y pulsa <kbd>Intro</kbd>).
2. Pega esta línea y pulsa <kbd>Intro</kbd>:

```bash
curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/drivers/Omninstall-Drivers-Mac.js | osascript -l JavaScript -
```

3. En medio minuto se abre una página con tus dispositivos y un mensaje te dice qué hacer.

**Conviene saber:**

- En un Mac, los drivers de Apple vienen **dentro de macOS** y se actualizan con él: *Ajustes del Sistema → General →
  Actualización de software*. No se pueden actualizar sueltos, y ningún programa puede hacerlo de verdad.
- Lo que se puede añadir son drivers de **otras marcas** (tarjetas de sonido, impresoras, discos virtuales…). Ves cuáles
  hay, quién los firmó y si macOS los está usando. Cada uno lo actualiza la aplicación de su fabricante.
- Un macOS nuevo (un cambio de versión, como 15 → 26) sale aparte: no hace falta para tener los drivers al día.

<details>
<summary><b>Desde la terminal</b></summary>

```text
osascript -l JavaScript Omninstall-Drivers-Mac.js --list [--all]     la lista (--all: también las piezas internas)
osascript -l JavaScript Omninstall-Drivers-Mac.js --json             lo mismo, para otros programas
osascript -l JavaScript Omninstall-Drivers-Mac.js --update [--yes]   instala los drivers que ofrece Apple para tus dispositivos
```
</details>

## 🐧 Linux

Abre la pestaña **Drivers** de Omninstall, o usa la terminal:

```text
omninstall drivers                la lista: cada dispositivo, su driver, su versión y su estado
omninstall drivers --check        pregunta antes a tus repositorios si hay versiones nuevas
omninstall drivers --update       actualiza los drivers desde los repositorios oficiales de tu distro
omninstall drivers --firmware     actualiza el firmware de tus dispositivos (BIOS, discos, bases…) con fwupd [--yes]
omninstall drivers --notify=on    avísame una vez por semana si hay algo nuevo (--notify=off lo quita)
```

- Donde la distro lo permite (Debian, Ubuntu, Mint, Fedora, openSUSE, Alpine, Void…) se actualizan **solo los drivers**. En
  Arch, y en los sistemas que son una imagen entera (Silverblue…), una pieza no se puede actualizar sin el resto: se
  actualiza el sistema entero y se avisa antes.
- El kernel que estás usando sigue instalado: si algo va mal, elígelo al encender el PC (*Opciones avanzadas*).
- En Debian, Ubuntu y Mint no se hace una actualización que quitaría otros paquetes, y se te dice qué paquete la retiene.

## 🎯 ¿Es preciso?

- **Pregunta al sistema, no a una base de datos.** Lo que usa cada dispositivo lo dice Windows (WMI), macOS (`ioreg`) o el
  propio kernel de Linux (`/sys`).
- **«Al día» solo se dice después de comprobarlo.** Si no se pudo preguntar (sin internet, listas viejas), dice *no se
  sabe*.
- **Se prueba en sistemas reales con cada cambio:** [GitHub lo ejecuta](../.github/workflows/drivers.yml) en Windows, en
  macOS y en siete distros de Linux, y compara la lista, dispositivo a dispositivo, con las herramientas del propio sistema
  (`Get-PnpDevice`, `ioreg`, `lspci`). Con una sola diferencia, la prueba falla.
- **No envía nada a nadie.** Solo pregunta a Microsoft, a Apple o a tu distro si hay algo nuevo, igual que lo hace tu
  sistema.

¿Algo mal o que falte? [Cuéntanoslo](https://qhero.net/contactanos/).

## 📜 Licencia

GPL-3.0, sin garantía, como el resto de [Omninstall](../README.es.md), de [Qhero](https://qhero.net). Aviso legal:
[LEGAL.es.md](../LEGAL.es.md). Windows, macOS y los demás nombres son de sus dueños; este proyecto no tiene relación con
ellos.
