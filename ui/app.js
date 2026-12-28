/* Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md */
/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Omninstall interface. Rule: data from outside (names, descriptions, logs) only ever goes into textContent. */
"use strict";

const S = {
  es: {
    locked: "Abre Omninstall desde su icono en el menú de aplicaciones (o con la orden «omninstall»).",
    drivers: "Drivers", drvText: "Qué driver usa cada pieza de tu PC, de quién es y si está al día. Mirar no cambia nada.", drvLook: "🔄 Buscar drivers nuevos", drvAll: "⚡ Actualizar los drivers",
    drvDevices: "Tus dispositivos", drvPieces: "Lo que los mantiene al día", drvN: "Dispositivos", drvMissing: "Sin driver", drvNew: "Por actualizar", drvUpdate: "Actualizar", drvUses: "dispositivos que lo usan:",
    drvKernel: "viene con Linux", drvHand: "sin paquete conocido", drvFw: "Firmware del aparato", drvHelp: "Buscar qué driver le va a otra gente con este aparato", drvRestart: "Reinicia el PC para usar lo que ya está instalado.",
    drvStale: "La lista de versiones nuevas falta o tiene más de una semana: pulsa «Buscar drivers nuevos».", drvSure: "Se actualiza desde los repositorios oficiales de tu Linux y hará falta reiniciar. Si algo va mal, el kernel anterior suele seguir en el menú de arranque. ¿Seguir?",
    drvWhole: "En tu Linux los drivers no se actualizan sueltos: se actualizará el sistema entero y hará falta reiniciar. ¿Seguir?", drvFwSure: "Ten el portátil enchufado y no lo apagues hasta que acabe: un firmware a medias puede estropear el aparato. ¿Seguir?",
    drvNotify: "Avisarme si hay drivers nuevos", drvNotifyText: "Lo mira al encender el PC, como mucho una vez por semana. No instala nada solo.", drvOther: "¿Otro PC con Windows o un Mac?", drvOtherGo: "Hay un archivo para cada uno, sin instalar nada.",
    home: "Inicio", store: "Tienda", apps: "Mis apps", updates: "Al día", clean: "Limpieza", diagnose: "Diagnóstico", guide: "Manual",
    searchPh: "Busca una app o pega un enlace (GitHub, web, Flathub, F-Droid…)", pro: "Modo Pro", proTip: "Muestra las órdenes exactas y el registro",
    dropTitle: "Suelta aquí cualquier instalador", dropText: "o haz clic para elegirlo. Omninstall averigua qué es y lo instala de la mejor forma para tu Linux.",
    famSys: "Sistemas", donate: "Donar", donateTip: "Apoya a Omninstall", donTitle: "Apoya a Qhero", donText: "Omninstall es gratis, libre y sin anuncios, y lo hace Qhero (qhero.net). Tu donación paga servidores, mejoras y horas de trabajo. Cada aporte, por pequeño que sea, cuenta.", donNever: "No volver a mostrar (te lo recordaré en un mes)",
    donPay: "PayPal o tarjeta", donPayText: "Con tu cuenta de PayPal o con tarjeta. Eliges el importe en la página de PayPal.", donGo: "Donar con PayPal", donPaySafe: "🔒 El pago lo procesa PayPal: Qhero no ve los datos de tu tarjeta.", donMore: "Otras formas: Binance Pay y cripto",
    donBin: "Sin comisiones entre cuentas de Binance. Escanea el código con la app o copia el Pay ID.", donQr: "Código QR de Binance Pay de Qhero (nickname qhero256)", donCrypto: "Cripto", donCryptoText: "Envía solo la moneda y la red que dice cada línea: si no, se pierde.", copy: "Copiar", copied: "Copiado", copyHand: "Está seleccionado: cópialo con Ctrl+C.", noWays: "No hay ninguna forma de instalarlo.", famLink: "pega el enlace de un repo arriba", wWin: "Apps de Windows", wWinT: "Office, .exe y .msi", wAnd: "Apps de Android", wAndT: "APK sin emulador",
    wApple: "Apps de Apple", wAppleT: "Mac e iPhone", wGit: "Repos de GitHub", wGitT: "La última versión, sola", picks: "Para empezar",
    officeFound: "Omninstall ha encontrado un Microsoft Office ya instalado en este PC.", officeAdd: "Añadirlo a mis apps", report: "Reportar un error", reportTip: "Cuéntale a Qhero qué ha fallado (se abre en tu navegador)",
    updText: "El sistema, las apps Flatpak, los Snaps y lo que Omninstall trajo de Windows, Android, Mac o GitHub, de una vez.", updApps: "Con Omninstall", updOne: "Actualizar", updAll: "⚡ Actualizar todo", updLook: "🔄 Buscar actualizaciones", cleanText: "Solo se borra lo que marques.", cleanRun: "🧹 Limpiar lo marcado",
    leftovers: "Datos de apps que ya no están instaladas (van a la Papelera)", diagTitle: "¿De dónde salió este programa?", diagText: "Escribe el nombre de un programa: Omninstall te dice quién lo puso ahí, quién lo actualiza y cómo quitarlo.",
    analyse: "Analizar", details: "Detalles", cancel: "Cancelar", close: "Cerrar", install: "Instalar", runIt: "Ejecutar", open: "Abrir",
    realWin: "Windows de verdad", realOpen: "Abrirlo en Windows de verdad", realBetter: "¿No va bien? Ábrelo en Windows de verdad",
    realAsk: "Se instalará un Windows completo en una ventana y abrirá allí este archivo solo. La primera vez descarga unos 8 GB, ocupa unos 40 GB y tarda entre 20 minutos y hora y media. Necesitas tu propia licencia de Windows. ¿Seguimos?", improve: "Mejorar…",
    searching: "Buscando en todas las tiendas…", nothing: "No hay resultados. Prueba con otro nombre o pega un enlace.", allCats: "Todo",
    best: "Recomendada", good: "Buena", experimental: "Experimental", manual: "Avanzada", unavailable: "No disponible aquí", commands: "Órdenes que se ejecutarán",
    ways: "Formas de instalarlo", questions: "Las 6 preguntas antes de instalar", seeScript: "Ver el script", size: "Tamaño", version: "Versión", type: "Tipo",
    fingerprint: "Huella SHA-256", publisher: "Autor", uploading: "Copiando el archivo…", working: "Trabajando…", done: "¡Listo!", failed: "No se pudo",
    cancelled: "Cancelado", noApps: "Aún no has instalado nada con Omninstall.", noUpd: "Todo está al día. 🎉", unkUpd: "No se ha podido saber qué le falta al sistema: pulsa «Actualizar todo» y se mirará.", noClean: "No hay nada que limpiar. 🎉", system: "Sistema",
    flatpak: "Flatpak", sure: "¿Seguro que quieres quitar", osPicks: "Selección", more: "Ver más", catWait: "Preparando el catálogo. La primera vez tarda un poco…",
    osNote: { linux: "{0} apps: el catálogo entero de Flathub, que sirve para cualquier distro. Lo de tu distro, Snap, AppImage y Arch sale al buscar.", windows: "{0} programas: el catálogo oficial de Microsoft (winget). Si también está hecho para Linux, esa versión va primero. Tu .exe, .msi o .iso, en Inicio.", android: "{0} apps: el catálogo entero de F-Droid. Si está en Google Play, pega su enlace en el buscador; tu .apk, en Inicio.", apple: "{0} apps de Mac: el catálogo de Homebrew. Las que también son de Linux llevan esa versión delante; el resto necesita un macOS completo. Las de iPhone (.ipa), en Inicio." },
    sureData: "También se borrarán sus datos y ajustes:", busy: "Hay otra tarea en marcha: esta empezará cuando acabe.", notFound: "No encuentro ese programa.",
    origin: "Origen", updatedBy: "Lo actualiza", path: "Ruta", data: "Sus datos", removeIt: "Quitarlo", trust: { verified: "Verificado", store: "De una tienda", unknown: "Origen sin comprobar", danger: "Peligroso" },
    sources: { omninstall: "Omninstall", apt: "APT", dnf: "DNF", yum: "YUM", zypper: "Zypper", pacman: "Pacman", apk: "apk", xbps: "XBPS", eopkg: "eopkg", flathub: "Flathub", winget: "Windows", fdroid: "Android", cask: "Mac", snap: "Snap", appimage: "AppImage", arch: "Arch" },
    githubAsk: "Pega en el buscador el enlace de un repositorio de GitHub (o escribe usuario/repo) y pulsa Intro.", copyFail: "No se pudo copiar el archivo.",
    apiDown: "Omninstall no responde. Vuelve a abrirlo desde el menú.", kind: { native: "Sistema", flatpak: "Flatpak", portable: "Portátil", appimage: "AppImage", windows: "Windows",
      snap: "Snap", office: "Office", adopted: "Office", bottles: "Bottles", vm: "Máquina", android: "Android", lunaria: "Móvil", waydroid: "Android", mac: "Mac", box: "Contenedor", font: "Letra", jar: "Java", pipx: "Python", web: "Web", desktop: "Acceso", machine: "Sistema virtual", dos: "MS-DOS", darling: "Mac", "waydroid-app": "Android" },
    sureDanger: "Este archivo hace cosas peligrosas (lee los avisos en rojo). ¿Seguro que confías en su autor y quieres seguir?",
    remove: "Desinstalar", rmText: "Todo lo que hay en tu PC. Antes de quitar algo verás qué se va y qué restos deja; los restos van a la Papelera, así que puedes recuperarlos.",
    rmFilter: "Buscar en tu PC…", rmOmninstall: "Instaladas con Omninstall", rmPc: "Ya estaban en tu PC", rmNone: "Nada por aquí.", sortBy: "Ordenar", sortName: "Por nombre", sortSize: "Por tamaño",
    keptTag: "🔒 Ya era tuyo: pregunta antes", unKept: "Esto ya estaba en tu PC antes de Omninstall. ¿Seguro que lo quieres quitar?", sysLocked: "🔒 Parte del sistema", unGoes: "Se quitará", unAlso: "Ojo: también se van estos paquetes, que dependen de él.", unOrphans: "Quitar también las piezas que ya nadie usará",
    unLeft: "Restos encontrados", unLeftNote: "Van a la Papelera: puedes recuperarlos desde allí. Los muy grandes o los que usa otra app salen sin marcar.",
    unNoLeft: "No hay restos suyos en tu carpeta personal.", unShared: "también la usa otra app", unRoot: "del sistema: se borra con tu contraseña, no va a la Papelera",
    boxOn: "Activar", boxText: "Omninstall todavía no ha mirado dentro de este archivo: solo lo hace aislado de tus cosas, y este Linux pide tu contraseña una vez para permitirlo.",
    unSure: "Se quitarán varios paquetes. ¿Seguro?", checking: "Comprobando qué se quitaría y qué restos deja (unos segundos)…", installed: "✓ Instalada", haveIt: "Ya la tienes en tu PC.", uninstallDots: "Desinstalar…", refresh: "Actualizar lista", theme: "Tema claro u oscuro", outside: "Se abre en tu navegador", langTip: "Idioma",
    lk: { config: "ajustes", data: "datos", cache: "caché", autostart: "arranque automático", menu: "acceso del menú", program: "programa" },
    legal: "Aviso legal", lgBy: "Omninstall, de Qhero (qhero.net). Copyright © 2026 Qhero.", lgFull: "Aviso legal completo", lgContact: "Contacto",
    lg: [
      ["Licencia", "Software libre con licencia GPL-3.0 o posterior: puedes usarlo, compartirlo y cambiarlo, siempre con la misma licencia y diciendo que es de Qhero (qhero.net)."],
      ["Sin garantía", "Se ofrece «tal cual», sin garantía de ningún tipo y sin responsabilidad por los daños que cause su uso, hasta donde lo permita la ley."],
      ["Los programas que instalas", "Son de sus autores y se descargan de su fuente. Tú respondes de tener derecho a usarlos y de cumplir sus condiciones: Windows y Microsoft 365 piden tu propia licencia, y Apple solo permite macOS en ordenadores Apple. No uses Omninstall para saltarte licencias ni protecciones."],
      ["Marcas", "Los nombres y logotipos de otros son de sus dueños. Omninstall es independiente: ninguno lo patrocina ni está asociado con él."],
      ["Privacidad", "Qhero no recibe ningún dato tuyo: no hay cuentas, anuncios ni estadísticas. Tu PC se conecta directamente a las tiendas y páginas que usas, y ellas ven tu dirección IP, como cualquier web."],
      ["Donaciones", "Son voluntarias y no compran nada: la app funciona igual con ellas o sin ellas."],
    ],
    gdText: "Aprende a usar Omninstall desde cero, paso a paso.", gdFind: "Buscar en el manual…", gdNext: "Siguiente", firstTime: "¿Primera vez aquí? Lee el manual",
    gdAbout: "Código abierto y ayuda en GitHub", oneFile: "De uno en uno: abro el primero.",
    gd: {
      g1: ["👋 Empieza aquí"],
      what: ["¿Qué es Omninstall y qué necesitas?",
        "Omninstall pone programas en tu Linux y los quita cuando ya no los quieres. Sirve para programas de Linux, de Windows y de Android, y para algunos de Apple. No hace falta saber de ordenadores: eliges, miras y pulsas un botón.",
        "# Qué necesitas",
        "- Un PC con Linux y conexión a internet.",
        "- Tu contraseña, la misma con la que entras en el PC. Solo se usa para algunas cosas.",
        "- Sitio libre en el disco. Una app normal ocupa poco. Office, Photoshop o un Windows entero ocupan mucho, y su capítulo dice cuánto.",
        "# Cómo leer este manual",
        "Los nombres en un recuadro, como {install}, son botones o textos de la app, escritos igual que los verás. Si además llevan un dibujo, como {@store}, son pantallas: púlsalos y vas a ellas. Para volver aquí, pulsa {@guide}.",
        "Pulsa el título de un capítulo para abrirlo o cerrarlo. Al final de cada uno hay un botón que abre el siguiente.",
        "💡 ¿Tienes prisa? Lee solo esta primera parte. Con ella ya sabes instalar y quitar programas."],
      window: ["Las partes de la ventana",
        "Cada número del dibujo es una parte de la ventana:",
        "1. El logo. Púlsalo y vuelves a {@home} desde cualquier sitio.",
        "2. El buscador. Escribe el nombre de una app, o pega un enlace, y pulsa la tecla Intro. Funciona desde todas las pantallas.",
        "3. Los botones de arriba: {donate}, {report}, {pro}, el idioma (🌐) y los colores claros u oscuros (◐).",
        "4. Las pestañas. Cada una lleva a una pantalla y la que estás viendo sale subrayada en verde. Si {@updates} o {@drivers} tienen un número naranja, es cuántas cosas hay por actualizar.",
        "5. El centro. Ahí sale la pantalla que has elegido.",
        "6. El panel de abajo. Solo aparece cuando Omninstall está haciendo algo, y enseña por dónde va.",
        "💡 Deja el ratón quieto encima de un botón de arriba y saldrá una frase que explica para qué es."],
      first: ["Tu primera app, paso a paso",
        "Vamos a instalar VLC, un reproductor de vídeo gratis. Con cualquier otra app se hace igual.",
        "1. Haz clic en el buscador de arriba, escribe vlc y pulsa la tecla Intro.",
        "2. Espera unos segundos: Omninstall busca en todas las tiendas a la vez. Después salen varias tarjetas.",
        "3. Pulsa la tarjeta que dice VLC. Se abre su ficha, con lo que hay que saber de la app.",
        "4. Baja hasta {ways}. La que tiene el borde verde y dice {best} es la mejor para tu PC.",
        "5. Pulsa su botón {install}.",
        "6. Si una ventana te pide la contraseña, escríbela y acepta. Es normal: la pide tu Linux, no Omninstall.",
        "7. Mira el panel de abajo: enseña los pasos según se hacen. Espera a que diga {done}",
        "8. Pulsa {open}. Ya tienes VLC.",
        "# ¿Dónde queda la app?",
        "- En el menú de aplicaciones de tu Linux, como todas las demás. Escribe allí su nombre y saldrá.",
        "- En la pantalla {@apps}, con su botón {open}.",
        "# ¿Y si ya no la quiero?",
        "1. Entra en {@apps} y pulsa {remove} en su tarjeta.",
        "2. Mira la lista de lo que se va a quitar y confirma con {remove}."],
      file: ["Instalar un archivo que has descargado",
        "Los archivos que bajas de internet suelen quedar en la carpeta Descargas. Hay tres maneras de dárselos a Omninstall. Usa la que te resulte más cómoda.",
        "# 1. Arrastrarlo",
        "1. Abre {@home} y pon al lado la carpeta donde está el archivo.",
        "2. Pulsa el archivo con el ratón y, sin soltar el botón, llévalo hasta el recuadro {dropTitle}.",
        "3. Suelta el botón del ratón.",
        "# 2. Buscarlo",
        "1. En {@home}, haz clic dentro del recuadro {dropTitle}.",
        "2. Se abre una ventana con tus carpetas. Entra en la carpeta, elige el archivo y acepta.",
        "# 3. Desde tu carpeta",
        "1. Haz clic derecho en el archivo.",
        "2. Elige «Abrir con» y después Omninstall.",
        "Con las tres se abre la ficha del archivo. Todavía no se ha instalado nada: léela y, si todo está bien, pulsa {install}.",
        "# Qué archivos entiende",
        "? Linux → .deb, .rpm, .AppImage, .flatpak, .snap, .tar.gz, .zip, .sh, .run y más. Valen los de cualquier Linux, no solo los del tuyo.",
        "? Windows → .exe, .msi, .msix, .iso, .bat y más.",
        "? Android → .apk, .xapk, .apks, .apkm y .aab.",
        "? Apple → .dmg, .pkg y .app (Mac), .ipa (iPhone).",
        "? {famSys} → .iso, .img, .vhd, .qcow2 y más.",
        "💡 Dale los archivos de uno en uno. Los .zip y los .tar.gz, tal cual: no hace falta descomprimirlos.",
        "💡 Antes de bajar nada de una web, busca el nombre de la app arriba. Casi siempre está en una tienda, y así es más seguro y fácil de actualizar."],
      card: ["La ficha: qué mirar antes de instalar",
        "La ficha se abre al pulsar una app, dar un archivo o pegar un enlace. No se instala nada hasta que pulsas su botón.",
        "# ¿Es de fiar? Mira la etiqueta",
        "? {trust.verified} → Viene de su autor o de su tienda, y se ha comprobado que nadie lo ha cambiado. Adelante.",
        "? {trust.store} → Lo publica una tienda conocida. Adelante.",
        "? {trust.unknown} → Nadie puede asegurar quién lo hizo. Instálalo solo si lo bajaste de la web oficial del programa.",
        "? {trust.danger} → Hace cosas arriesgadas. Lee los avisos en rojo y, si no conoces a su autor, cierra la ficha.",
        "# Las formas de instalarlo",
        "Muchas apps se pueden instalar de varias maneras. Salen de mejor a peor:",
        "? {best} → La mejor para tu PC. Si dudas, elige esta.",
        "? {good} → También va bien. Úsala si la primera falla.",
        "? {experimental} → Puede funcionar o no. Si falla, Omninstall deshace lo que hizo.",
        "? {manual} → Para quien ya sabe lo que busca.",
        "? {unavailable} → En tu PC no se puede. Debajo dice por qué.",
        "# Los botones de la ficha",
        "- {install}: pone la app en tu PC y en tu menú.",
        "- {runIt}: sale cuando el programa no necesita instalarse. Se abre directamente.",
        "- {questions}: ábrelo para saber dónde se guarda, quién lo actualiza, si pide contraseña, qué queda al quitarlo, si puedes tener dos versiones y si es de fiar.",
        "- {seeScript}: enseña lo que hace por dentro un archivo de órdenes, antes de usarlo.",
        "- {boxOn}: sale en algunos Linux la primera vez. Pide tu contraseña y deja que Omninstall abra los archivos en un sitio aislado, lejos de tus cosas. Púlsalo: es más seguro.",
        "- ✕, arriba: cierra la ficha sin hacer nada. La tecla Esc hace lo mismo.",
        "Si la ficha dice {haveIt}, esa app ya está instalada. Al lado tienes el botón para quitarla."],
      job: ["Mientras trabaja: el panel de abajo y tu contraseña",
        "Cada vez que instalas, quitas o actualizas algo, abajo sale un panel con los pasos. El dibujo de cada paso dice cómo va:",
        "? ○ → Todavía no ha empezado.",
        "? ● → Se está haciendo ahora.",
        "? ✓ → Hecho.",
        "? ✗ → Ha fallado.",
        "# Sus botones",
        "- {details}: enseña todo lo que está pasando, línea a línea. No hace falta leerlo, pero si algo falla, ahí pone por qué.",
        "- {cancel}: para el trabajo y deshace lo que llevaba hecho.",
        "- {close}: esconde el panel cuando ha terminado.",
        "# La contraseña",
        "Algunos cambios afectan a todo el PC y tu Linux pide permiso en una ventana suya. Escribe la contraseña con la que entras en el PC. Omninstall no la ve ni la guarda. Si no era lo que querías, cierra esa ventana y no se hará nada.",
        "# Cuando acaba",
        "- {done} Todo ha ido bien. Pulsa {open} para usar la app.",
        "- {failed}: debajo dice el motivo. Lo que estaba a medias ya se ha deshecho. Mira el capítulo «Algo ha fallado», más abajo.",
        "💡 Puedes pedir varias cosas seguidas: esperan en cola (⏳) y se hacen de una en una. También puedes cerrar la ventana y el trabajo sigue. Lo que no debes hacer es apagar el PC."],
      g2: ["🧭 Cada pantalla, una a una"],
      home: ["{home}: el punto de partida",
        "Es lo primero que ves al abrir Omninstall. De arriba abajo:",
        "- El recuadro grande, {dropTitle}. Suelta ahí un archivo o haz clic para elegirlo. También puedes soltar un enlace arrastrado desde el navegador.",
        "- {wWin}, {wAnd} y {wApple}. Abren la tienda con las apps de ese sistema.",
        "- {wGit}. Lleva el cursor al buscador: pega ahí el enlace del proyecto y pulsa Intro.",
        "- {picks}. Doce apps conocidas para un PC recién estrenado. Pulsa una y verás su ficha."],
      store: ["{store}: buscar y descubrir apps",
        "Aquí hay miles de apps de Linux, Windows, Android y Mac en un solo sitio.",
        "# Si sabes el nombre",
        "1. Escríbelo en el buscador de arriba y pulsa Intro.",
        "2. ¿Salen demasiadas? Pulsa 🐧 Linux, 🪟 Windows, 🤖 Android o 🍎 Mac y quedarán solo esas.",
        "3. Pulsa la tarjeta de la que quieras.",
        "# Si solo quieres mirar",
        "1. Abre {@store} y elige un sistema. Si dudas, 🐧 Linux. El botón ⭐ enseña una selección de las más conocidas.",
        "2. Elige una clase, como «Juegos», «Oficina» o «Internet».",
        "3. Al llegar al final, pulsa {more}.",
        "La primera vez que abres un sistema tarda un poco, porque descarga su lista entera.",
        "# Qué dice cada tarjeta",
        "- El nombre y una frase que explica para qué sirve.",
        "- De qué tienda sale: Flathub, APT, Snap, Windows, Android, Mac… Puede salir de varias.",
        "- {installed}: ya está en tu PC.",
        "# Si tienes un enlace",
        "El buscador también entiende enlaces de GitHub, Flathub, F-Droid, Google Play o cualquier web.",
        "1. Copia el enlace en el navegador (Ctrl+C).",
        "2. Haz clic en el buscador de Omninstall, pégalo (Ctrl+V) y pulsa Intro.",
        "💡 Muchas apps de Windows y de Mac también existen para Linux. En ese caso Omninstall pone primero la de Linux: elígela, porque va mejor y ocupa menos."],
      apps: ["{apps}: lo que has instalado con Omninstall",
        "Cada app tiene su tarjeta, con su versión y el día en que la pusiste. Sus botones:",
        "- {open}: abre la app. Si trae varios programas, como Office, hay un botón para cada uno.",
        "- {improve}: solo sale en los programas de Windows. Añade piezas que a veces les faltan. Lo explica el capítulo de Windows.",
        "- {remove}: quita la app. Antes enseña lo que se va a borrar.",
        "Las apps que ya estaban en tu PC no salen aquí. Las tienes en {@remove}.",
        "Si la pantalla dice {officeFound}, puedes pulsar {officeAdd} para tenerlo en esta lista. Tu Office no cambia."],
      remove: ["{remove}: quitar una app sin dejar restos",
        "Aquí está todo lo que hay en tu PC, lo pusiera Omninstall o no.",
        "1. Escribe el nombre en {rmFilter} o búscalo en la lista. {sortSize} pone primero lo que más ocupa.",
        "2. Pulsa {remove} al lado de la app. Todavía no se quita nada: se abre una ventana con todo lo que se iría.",
        "3. Lee la lista {unGoes}. Es el programa con sus piezas.",
        "4. Si sale la casilla {unOrphans}, déjala marcada. Son piezas que solo usaba esa app.",
        "5. Mira {unLeft}: son los ajustes y datos que la app guardó en tu carpeta personal. Quita la marca de los que quieras conservar, como partidas guardadas.",
        "6. Pulsa {remove} para seguir o {cancel} para dejarlo todo como estaba.",
        "⚠️ Si avisa de que se van también otros programas, léelo con calma. Si reconoces alguno que usas, pulsa {cancel}.",
        "También puedes hacerlo desde el menú de tu Linux: clic derecho en el icono de la app → «Desinstalar con Omninstall…». Ojo: el «Desinstalar» a secas de algunos menús solo quita el icono, y la app sigue en tu PC.",
        "# Los candados",
        "? {sysLocked} → Linux lo necesita para funcionar y no se puede quitar.",
        "? {keptTag} → Estaba antes que Omninstall. Se puede quitar, pero te lo pregunta otra vez.",
        "# ¿Te has equivocado?",
        "Los ajustes y datos van a la Papelera de tu PC. Instala otra vez la app y restáuralos desde allí. Si no los quieres, vacía la Papelera y recuperarás ese sitio. Los pocos que se borran del todo salen avisados.",
        "Lo que la app guardó dentro de su propia carpeta, como las partidas de algunos juegos, también va a la Papelera, en una carpeta con su nombre."],
      updates: ["{updates}: tener todo actualizado",
        "Actualizar arregla fallos y problemas de seguridad. Con hacerlo una vez por semana basta.",
        "1. Abre {@updates}. Los cuadros dicen cuántas cosas nuevas hay: del sistema, de Flatpak, de Snap y de lo que instalaste con Omninstall.",
        "2. Pulsa {updAll} y escribe tu contraseña si te la pide.",
        "3. Espera a que el panel de abajo diga {done}",
        "4. Si tu Linux pide reiniciar, guarda lo que tengas abierto y reinicia el PC.",
        "- {updOne}, al lado de una app, actualiza solo esa. Ciérrala antes si la estás usando.",
        "- {updLook} vuelve a mirar si hay algo nuevo.",
        "- {noUpd} significa que no tienes que hacer nada."],
      drivers: ["{drivers}: que funcione cada pieza de tu PC",
        "Un driver es el programa que hace funcionar una pieza del PC: la gráfica, el wifi, el sonido, la impresora… En Linux casi todos vienen ya puestos. Aquí ves si falta alguno o si hay uno mejor.",
        "1. Abre {@drivers}. Arriba hay tres números: {drvN}, {drvMissing} y {drvNew}.",
        "2. Pulsa {drvLook} para preguntar si hay versiones nuevas. Eso no cambia nada.",
        "3. Si hay algo nuevo, pulsa {drvAll}, o el botón de la línea que quieras. Antes de empezar te avisa.",
        "4. Si al acabar pide reiniciar, reinicia. Hasta entonces el PC sigue con el driver viejo.",
        "# Qué significa cada etiqueta",
        "? «Al día» → Está bien. No hagas nada.",
        "? «Hay versión nueva» → Funciona, y se puede actualizar.",
        "? «Hay un driver mejor» → Funciona, pero hay otro que aprovecha más esa pieza.",
        "? «Sin driver» → Esa pieza no funciona, o no del todo. Su línea dice qué hacer.",
        "? «Listo al reiniciar» → Ya está instalado. Solo falta reiniciar.",
        "? «Versión nueva retenida» → Alguien pidió que ese driver no se actualizara. Su línea dice cómo permitirlo.",
        "? «No necesita driver» → Es una pieza que funciona sola.",
        "# Más opciones",
        "- {drvNotify}: si marcas esta casilla, Omninstall mira una vez por semana y te avisa. No instala nada por su cuenta.",
        "- {drvOther} Descarga un archivo para mirar los drivers de ese otro PC.",
        "⚠️ El firmware es el programa que vive dentro de la propia pieza y se actualiza aparte. Mientras se actualiza, ten el portátil enchufado y no lo apagues."],
      clean: ["{clean}: recuperar sitio en el disco",
        "Quita cosas que ya no sirven. Solo se borra lo que está marcado.",
        "1. Abre {@clean} y espera unos segundos mientras mira tu PC.",
        "2. Repasa la lista. Lo que sale ya marcado se puede quitar sin miedo: descargas viejas, piezas que nadie usa, miniaturas…",
        "3. Pulsa {cleanRun}. Una llave (🔑) indica que esa línea pedirá tu contraseña.",
        "# {leftovers}",
        "Son carpetas de programas que ya no tienes. Salen sin marcar porque pueden guardar algo tuyo, como partidas o contraseñas del navegador. Marca solo las que conozcas y no quieras. Van a la Papelera, así que puedes recuperarlas."],
      diagnose: ["{diagnose}: ¿de dónde salió este programa?",
        "Sirve cuando encuentras un programa en tu PC y no sabes quién lo puso.",
        "1. Abre {@diagnose}, escribe el nombre (por ejemplo, firefox) y pulsa {analyse}.",
        "2. Lee la respuesta: {origin} dice de dónde vino, {updatedBy} quién lo mantiene al día, {path} dónde está y {data} dónde guarda lo suyo.",
        "3. Si no lo quieres, pulsa {removeIt}. Antes de borrar nada te enseña qué se va."],
      g3: ["📥 Cómo se instala cada cosa"],
      win: ["🪟 Programas de Windows (.exe y .msi)",
        "Para abrir programas de Windows, Omninstall usa Wine, que hace de Windows dentro de tu Linux. Cada programa va separado de los demás y de casi todas tus carpetas: solo ve Escritorio, Descargas, Documentos, Música, Imágenes y Vídeos.",
        "1. Busca el programa arriba por su nombre, o suelta su .exe o su .msi en {@home}.",
        "2. Si existe para Linux, esa versión sale primero. Elígela: irá mejor.",
        "3. Si no, pulsa {install} en «Instalar con un clic». La primera vez tarda más, porque también descarga Wine.",
        "4. Al acabar, pulsa {open}. El programa queda en tu menú como los demás.",
        "Lo que guardes en Escritorio, Descargas, Documentos, Música, Imágenes o Vídeos va a tus carpetas de siempre, y se queda ahí aunque quites el programa.",
        "# Otras formas que puedes ver",
        "? «Instalar eligiendo las opciones» → Enseña las ventanas del instalador, como en Windows, para que elijas tú.",
        "? «Ejecutarlo sin instalar» → Para programas que se abren tal cual, sin instalador.",
        "? «Con Bottles» → Otra manera de usar Wine. Va bien con juegos.",
        "? «Windows de verdad, dentro de Linux» → Un Windows completo en una ventana. Déjalo para el final: pide mucho sitio. Tiene su capítulo más abajo.",
        "# Si se abre, pero va mal",
        "Quizá le falta una pieza. En {@apps}, abre el desplegable {improve} de ese programa y elige una. Se instala sola.",
        "? «.NET Framework 4.8» → Si el programa se queja de que falta .NET.",
        "? «Visual C++ 2015-2022» → Si nombra un archivo que falta, como VCRUNTIME140.dll o MSVCP140.dll.",
        "? «Tipos de letra de Microsoft» → Si las letras salen raras o en forma de cuadraditos.",
        "? «Texto nítido y formularios» → Si el texto o las casillas de sus ventanas se ven mal.",
        "? «DirectX 8 a 11 (juegos)» → Si es un juego o un programa en 3D.",
        "⚠️ No todos los programas de Windows funcionan así. Los antivirus y los drivers de Windows no van nunca. Las claves y licencias las pones tú, igual que en Windows."],
      office: ["📄 Microsoft Office: Word, Excel y PowerPoint",
        "Escribe office en el buscador, o pulsa Microsoft 365 en {@home}. En su ficha puedes elegir:",
        "? «Office en la web, como app» → Gratis con una cuenta de Microsoft. Está listo en un momento y necesita internet.",
        "? «Office de escritorio en Linux» → El Office completo en tu PC. Pide una suscripción de Microsoft 365 y unos 9 GB libres. Es experimental.",
        "# Instalar el de escritorio",
        "1. Pulsa su botón {install}. Descarga unos 2 GB, así que ten paciencia.",
        "2. Cuando diga {done}, abre Word.",
        "3. Inicia sesión con tu cuenta de Microsoft, la que tiene la suscripción.",
        "4. Listo: Word, Excel y PowerPoint están en tu menú y abren tus documentos.",
        "💡 ¿No quieres pagar? LibreOffice es gratis, funciona en Linux y abre los documentos de Office. Está en {@home}, en {picks}."],
      adobe: ["🎨 Photoshop y otros programas de Adobe",
        "Escribe photoshop en el buscador y abre su ficha. Puedes elegir:",
        "? «Programas de Adobe en Linux» → El instalador oficial de Adobe. Pide tu cuenta con su suscripción, unos 30 GB libres y un PC bastante moderno. Si el tuyo no puede con él, la ficha lo dice. Es experimental.",
        "? «Photopea, en la web, como app» → Se parece mucho a Photoshop y abre sus archivos .psd. Es gratis, con anuncios, y va en cualquier PC.",
        "Con el de Adobe, pulsa {install} y espera a que se abra su ventana. Entra con tu cuenta y sigue los pasos que te diga.",
        "💡 GIMP es gratis, está hecho para Linux y lo tienes en {@home}."],
      games: ["🎮 Juegos, nuevos y antiguos",
        "? Juegos de Linux → Están en {@store}, 🐧 Linux, clase «Juegos». Son los que mejor van.",
        "? Juegos de Steam → Instala Steam desde {@home}, entra con tu cuenta y descárgalos allí. Steam sabe abrir muchos juegos de Windows en Linux.",
        "? Juegos de Windows (.exe, .msi, .iso) → Suéltalos en {@home}, como cualquier programa de Windows.",
        "? Juegos muy antiguos, de MS-DOS → Suéltalos también. Se abren con «Abrirlo con DOSBox».",
        "? Juegos de móvil → Mira el capítulo de Android.",
        "# Si un juego de Windows no arranca o se ve en negro",
        "1. En {@apps}, abre el desplegable {improve} del juego.",
        "2. Elige «DirectX 8 a 11 (juegos)». Omninstall pone la versión que va bien con tu tarjeta gráfica.",
        "3. Si el juego es muy nuevo, elige «DirectX 12 (juegos nuevos)». Si no sale en la lista, tu gráfica no puede con él.",
        "4. Mira en {@drivers} que el driver de tu gráfica esté al día.",
        "⚠️ Algunos juegos en línea llevan un sistema antitrampas que no funciona en Linux. Lo deciden sus creadores y Omninstall no puede cambiarlo."],
      droid: ["🤖 Apps de Android",
        "1. Busca la app arriba, elige 🤖 Android en {@store}, o suelta su .apk en {@home}.",
        "2. En la ficha, usa «Como una app más de Linux» y pulsa {install}. La primera vez también instala el programa que abre estas apps.",
        "3. Ábrela con {open} o desde tu menú. Sale en su propia ventana.",
        "# Si no va bien",
        "? «Un Android completo (Waydroid)» → El que abre más apps: un Android entero en una ventana. Pide tu contraseña y descarga 1 GB.",
        "? «Capa para juegos móviles (Lunaria)» → Pensada para juegos de móvil. Es experimental.",
        "# ¿Y si está en Google Play?",
        "Google no deja descargar sus apps fuera de Android. Pega el enlace de Google Play en el buscador y Omninstall te ofrecerá Aurora Store, una tienda gratis que las descarga sin cuenta.",
        "⚠️ Las apps de bancos y algunas de películas suelen negarse a funcionar fuera de un móvil."],
      mac: ["🍎 Apps de Mac y de iPhone",
        "Apple pone muchas trabas. Esto es lo que se puede hacer:",
        "? Apps de Mac que también son de Linux → Búscalas por su nombre: la versión de Linux sale primero. Es lo mejor.",
        "? Programas de Mac para el terminal → Muchos funcionan con «Capa de macOS (Darling)».",
        "? Apps de Mac con ventanas → Casi nunca van con Darling. Lo que sí las abre es «macOS completo, dentro de Linux»: pide unos 40 GB y un PC moderno. La licencia de Apple solo lo permite en equipos Apple.",
        "? Apps de iPhone (.ipa) → No se abren en Linux, pero Omninstall las pone en tu iPhone.",
        "# Poner una app en tu iPhone",
        "1. Conecta el iPhone al PC con su cable, desbloquéalo y acepta confiar en este ordenador.",
        "2. Suelta el .ipa en {@home}.",
        "3. Pulsa {install} en «Instalarla en tu iPhone desde Linux». Se abre Impactor, el programa que la copia.",
        "4. Elige el archivo allí y entra con tu cuenta de Apple. Con una cuenta gratis la app dura 7 días y luego hay que repetirlo."],
      web: ["🐙 Programas de GitHub y páginas web",
        "# Un programa de GitHub",
        "GitHub es una web donde muchos autores publican sus programas gratis.",
        "1. Copia el enlace del proyecto en el navegador.",
        "2. Pégalo en el buscador de Omninstall y pulsa Intro. También vale escribir usuario/proyecto.",
        "3. Omninstall encuentra la última versión para tu PC. Mira la ficha y pulsa {install}.",
        "Si el autor solo publica el código, Omninstall puede fabricar el programa con él. Tarda más y a veces no sale.",
        "# Una página web como si fuera una app",
        "1. Copia la dirección de la página. Empieza por https://.",
        "2. Pégala en el buscador y pulsa Intro.",
        "3. Pulsa {install} en «Convertir esta web en una app».",
        "Tendrá su icono en el menú y su propia ventana. Va muy bien para el correo, los mensajes o los vídeos."],
      osys: ["💿 Probar otro sistema, o un Windows completo",
        "# Probar un sistema sin tocar tu PC",
        "1. Descarga su archivo .iso o .img de su web oficial.",
        "2. Suéltalo en {@home}.",
        "3. Elige «Arrancarlo ahora en una ventana». Es como otro PC dentro del tuyo.",
        "Al cerrarlo no se guarda nada. Si quieres instalarlo y conservarlo, elige «Probarlo o instalarlo con GNOME Boxes».",
        "# Un Windows completo dentro de Linux",
        "Es para los programas que no van de otra manera. Sale en la ficha como «Windows de verdad, dentro de Linux» y, si un programa falla, con el botón {realOpen}.",
        "- Pide unos 40 GB libres, 8 GB de memoria y tu propia licencia de Windows.",
        "- La primera vez descarga unos 8 GB y se instala solo. Tarda entre 20 minutos y hora y media: no toques nada.",
        "- Tu archivo aparece dentro, en la carpeta «Shared».",
        "- Cerrar la ventana no lo apaga. Apágalo desde su menú Inicio, como cualquier Windows.",
        "💡 Omninstall nunca instala un sistema encima del tuyo: siempre va dentro de una ventana."],
      g4: ["🆘 Ayuda"],
      trouble: ["Algo ha fallado: qué hacer",
        "1. Lee el motivo en el panel de abajo. Muchas veces ya dice la solución.",
        "2. Pruébalo otra vez. A veces solo fue un corte de internet.",
        "3. Abre de nuevo la ficha y prueba otra de las {ways}.",
        "# Problemas frecuentes",
        "? No encuentro mi app → Escribe solo una palabra de su nombre, o su nombre en inglés. Si tienes su enlace, pégalo.",
        "? Mi contraseña no vale → Es la de entrar en el PC. Mira que no tengas puestas las mayúsculas.",
        "? Pone {unavailable} → Debajo dice qué falta. Elige otra de las formas.",
        "? No queda sitio en el disco → Usa {@clean}. Después, en {@remove}, elige {sortSize} y quita lo grande que no uses.",
        "? La app no sale en el menú → Cierra la sesión de tu PC y vuelve a entrar. Mientras tanto, ábrela desde {@apps}.",
        "? Un programa de Windows no va → Prueba {improve} en {@apps}. Si sigue igual, pulsa {realOpen}.",
        "? Una app no se abre después de actualizar → Reinicia el PC y prueba otra vez.",
        "? La ventana dice que la abras desde el menú → Ciérrala y busca Omninstall en el menú de aplicaciones.",
        "# Contárselo a Qhero",
        "1. En el panel de abajo, pulsa {details}.",
        "2. Selecciona con el ratón las últimas líneas y cópialas (Ctrl+C).",
        "3. Pulsa {report}, arriba. Se abre una página en tu navegador.",
        "4. Cuenta qué querías hacer, pega las líneas (Ctrl+V) y envía el mensaje. Antes borra lo que sea privado, como tu nombre."],
      faq: ["Preguntas frecuentes",
        "? ¿Cuesta dinero? → No. Omninstall es gratis y no tiene anuncios. Algunos programas que instales sí pueden ser de pago.",
        "? ¿Es seguro? → Comprueba lo que descarga y avisa de lo peligroso, pero nadie puede saberlo todo. Mira siempre la etiqueta de la ficha.",
        "? ¿Envía mis datos? → No. No hay cuentas ni estadísticas. Tu PC habla directamente con las tiendas y las webs que uses.",
        "? ¿Puede estropear mi Linux? → No deja quitar lo que Linux necesita y siempre enseña qué va a borrar.",
        "? ¿Perderé mis documentos si quito una app? → No. Solo van a la Papelera los ajustes y datos de esa app, y antes puedes quitarles la marca.",
        "? ¿Puedo apagar el PC mientras instala? → No. Espera a que acabe o pulsa {cancel}.",
        "? ¿Hace falta internet? → Para buscar, instalar y actualizar, sí. Para usar lo ya instalado, casi nunca.",
        "? Una app sale en varias tiendas. ¿Cuál elijo? → La forma que dice {best}.",
        "? ¿Sirve para programas pirateados? → No. Las claves, las cuentas y las licencias las pones tú."],
      words: ["Palabras raras, explicadas",
        "? Distro → Cada versión de Linux: Mint, Ubuntu, Fedora, Debian…",
        "? Paquete → Un programa, o una pieza suya, listo para instalar.",
        "? .deb y .rpm → Los instaladores de Linux más comunes. Los .deb son de Mint, Ubuntu y Debian. Los .rpm, de Fedora y parecidos.",
        "? APT, DNF, Pacman → La tienda que ya trae cada Linux.",
        "? Flatpak y Flathub → Flatpak es una clase de app que vale para cualquier Linux y va aislada. Flathub es su tienda.",
        "? Snap → Algo parecido a Flatpak, de los creadores de Ubuntu.",
        "? AppImage → Un programa entero en un solo archivo. No se instala: se abre.",
        "? Wine → Un traductor que deja abrir programas de Windows en Linux.",
        "? Driver → El programa que hace funcionar una pieza del PC.",
        "? Firmware → El programa que vive dentro de la propia pieza.",
        "? Script → Una lista de órdenes escrita en un archivo.",
        "? Terminal → La ventana donde se escriben órdenes. Con Omninstall no la necesitas.",
        "? Huella SHA-256 → Un número que identifica un archivo. Si alguien lo cambia, el número también cambia.",
        "? Caché → Copias guardadas para ir más rápido. Se pueden borrar."],
      limits: ["Lo que Omninstall no puede hacer",
        "- Hacer que funcionen todos los programas de Windows. Muchos van; otros no.",
        "- Usar en Linux los antivirus, los drivers de Windows o los juegos con antitrampas muy estrictos.",
        "- Abrir apps de iPhone en Linux.",
        "- Darte licencias, claves o cuentas de otros programas, ni saltárselas.",
        "- Instalar un sistema operativo en el disco de tu PC."],
      extra: ["Idioma, colores, Modo Pro y donar",
        "- 🌐: cambia el idioma. Hay 12 y el cambio es al momento.",
        "- ◐: cambia entre colores claros y oscuros.",
        "- {pro}: es para curiosos. Enseña las órdenes exactas y el registro de todo lo que se hace. La app funciona igual con él o sin él. Se apaga con el mismo botón.",
        "- {donate}: por si quieres apoyar a Qhero, que hace la app. Es voluntario. La ventana sale sola al abrir la app hasta que marcas {donNever}.",
        "- {report}: abre una página para contar qué ha fallado.",
        "- {legal}, abajo del todo: la licencia y las condiciones."],
      bye: ["Actualizar o quitar Omninstall",
        "Para las dos cosas hay que escribir una orden en el terminal:",
        "1. Pulsa a la vez las teclas Ctrl, Alt y T. Se abre una ventana para escribir.",
        "2. Copia la orden de aquí abajo y pégala en esa ventana con Ctrl, Mayús y V.",
        "3. Pulsa Intro y espera a que acabe.",
        "# Ponerlo al día",
        "Es la misma orden con la que se instala. Tus apps se quedan como están:",
        "$ curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh → pone la última versión",
        "# Quitarlo",
        "$ omninstall setup --remove → quita Omninstall y te pregunta si quieres quitar también las apps que instaló",
        "$ omninstall setup --remove --keep-apps → quita Omninstall y deja las apps"],
      term: ["Para expertos: usarlo desde el terminal",
        "Todo lo de esta ventana también se puede hacer con órdenes:",
        "$ omninstall install COSA → instala un archivo, un enlace, un repositorio de GitHub o un nombre",
        "$ omninstall search TEXTO → busca en todas las tiendas",
        "$ omninstall catalog windows → la lista de apps de un sistema: linux, windows, android o mac",
        "$ omninstall list --all → lo que hay instalado",
        "$ omninstall remove NOMBRE → desinstala una app; sus restos van a la Papelera",
        "$ omninstall update → pone el PC al día",
        "$ omninstall drivers → los drivers del PC; con --update, los actualiza",
        "$ omninstall clean → dice qué se puede limpiar; con --yes, lo limpia",
        "$ omninstall doctor → lo que Omninstall ve en este PC"],
    },
  },
  en: {
    locked: "Open Omninstall from its icon in the applications menu (or with the «omninstall» command).",
    drivers: "Drivers", drvText: "Which driver each part of your PC uses, whose it is and whether it is up to date. Looking changes nothing.", drvLook: "🔄 Look for new drivers", drvAll: "⚡ Update the drivers",
    drvDevices: "Your devices", drvPieces: "What keeps them up to date", drvN: "Devices", drvMissing: "Without a driver", drvNew: "To update", drvUpdate: "Update", drvUses: "devices that use it:",
    drvKernel: "comes with Linux", drvHand: "no known package", drvFw: "Firmware of the device", drvHelp: "See which driver works for others with this device", drvRestart: "Restart the PC to use what is already installed.",
    drvStale: "The list of new versions is missing or more than a week old: click «Look for new drivers».", drvSure: "It is updated from the official repositories of your Linux, and a restart will be needed. If anything goes wrong, the previous kernel usually stays in the start-up menu. Go on?",
    drvWhole: "On your Linux drivers are not updated on their own: the whole system will be updated, and a restart will be needed. Go on?", drvFwSure: "Keep the laptop plugged in and do not turn it off until it ends: a half-written firmware can break the device. Go on?",
    drvNotify: "Tell me if there are new drivers", drvNotifyText: "It looks when you turn the PC on, once a week at most. It installs nothing by itself.", drvOther: "Another PC with Windows, or a Mac?", drvOtherGo: "There is a file for each, with nothing to install.",
    home: "Home", store: "Store", apps: "My apps", updates: "Up to date", clean: "Cleaning", diagnose: "Diagnosis", guide: "Manual",
    searchPh: "Search an app or paste a link (GitHub, website, Flathub, F-Droid…)", pro: "Pro mode", proTip: "Shows the exact commands and the log",
    dropTitle: "Drop any installer here", dropText: "or click to choose it. Omninstall finds out what it is and installs it the best way for your Linux.",
    famSys: "Systems", donate: "Donate", donateTip: "Support Omninstall", donTitle: "Support Qhero", donText: "Omninstall is free, open source and ad-free, and made by Qhero (qhero.net). Your donation pays for servers, improvements and hours of work. Every bit helps.", donNever: "Do not show again (I will remind you in a month)",
    donPay: "PayPal or card", donPayText: "With your PayPal account or a card. You choose the amount on PayPal's page.", donGo: "Donate with PayPal", donPaySafe: "🔒 Payment is processed by PayPal: Qhero never sees your card details.", donMore: "Other ways: Binance Pay and crypto",
    donBin: "No fees between Binance accounts. Scan the code with the app or copy the Pay ID.", donQr: "Qhero's Binance Pay QR code (nickname qhero256)", donCrypto: "Crypto", donCryptoText: "Send only the coin and network each line says, or it will be lost.", copy: "Copy", copied: "Copied", copyHand: "It is selected: copy it with Ctrl+C.", noWays: "There is no way to install it.", famLink: "paste a repo link above", wWin: "Windows apps", wWinT: "Office, .exe and .msi", wAnd: "Android apps", wAndT: "APKs without an emulator",
    wApple: "Apple apps", wAppleT: "Mac and iPhone", wGit: "GitHub repos", wGitT: "The latest version, automatically", picks: "To get started",
    officeFound: "Omninstall found a Microsoft Office already installed on this PC.", officeAdd: "Add it to my apps", report: "Report a bug", reportTip: "Tell Qhero what went wrong (opens in your browser)",
    updText: "The system, Flatpak apps, Snaps and what Omninstall brought from Windows, Android, Mac or GitHub, at once.", updApps: "With Omninstall", updOne: "Update", updAll: "⚡ Update everything", updLook: "🔄 Look for updates", cleanText: "Only what you tick is deleted.", cleanRun: "🧹 Clean the ticked items",
    leftovers: "Data of apps that are no longer installed (they go to the Trash)", diagTitle: "Where did this program come from?", diagText: "Type a program's name: Omninstall tells you who put it there, who updates it and how to remove it.",
    analyse: "Analyse", details: "Details", cancel: "Cancel", close: "Close", install: "Install", runIt: "Run", open: "Open",
    realWin: "Real Windows", realOpen: "Open it in a real Windows", realBetter: "Not working well? Open it in a real Windows",
    realAsk: "A complete Windows will be installed in a window and will open this file there by itself. The first time it downloads about 8 GB, takes about 40 GB of disk and needs from 20 minutes to an hour and a half. You need your own Windows licence. Shall we go on?", improve: "Improve…",
    searching: "Searching every store…", nothing: "No results. Try another name or paste a link.", allCats: "All",
    best: "Recommended", good: "Good", experimental: "Experimental", manual: "Advanced", unavailable: "Not available here", commands: "Commands that will run",
    ways: "Ways to install it", questions: "The 6 questions before installing", seeScript: "See the script", size: "Size", version: "Version", type: "Type",
    fingerprint: "SHA-256 fingerprint", publisher: "Author", uploading: "Copying the file…", working: "Working…", done: "Done!", failed: "It failed",
    cancelled: "Cancelled", noApps: "You have not installed anything with Omninstall yet.", noUpd: "Everything is up to date. 🎉", unkUpd: "It was not possible to know what the system lacks: press «Update everything» and it will be checked.", noClean: "There is nothing to clean. 🎉", system: "System",
    flatpak: "Flatpak", sure: "Do you really want to remove", osPicks: "Selection", more: "Show more", catWait: "Preparing the catalogue. The first time takes a little while…",
    osNote: { linux: "{0} apps: the whole Flathub catalogue, which works on any distro. What your distro, Snap, AppImage and Arch have comes out when you search.", windows: "{0} programs: Microsoft's official catalogue (winget). If it is also made for Linux, that version comes first. Your .exe, .msi or .iso, on Home.", android: "{0} apps: the whole F-Droid catalogue. If it is on Google Play, paste its link in the search box; your .apk, on Home.", apple: "{0} Mac apps: the Homebrew catalogue. The ones that are also for Linux have that version first; the rest need a complete macOS. iPhone ones (.ipa), on Home." },
    sureData: "Its data and settings will also be deleted:", busy: "Another task is running: this one will start when it ends.", notFound: "That program was not found.",
    origin: "Origin", updatedBy: "Updated by", path: "Path", data: "Its data", removeIt: "Remove it", trust: { verified: "Verified", store: "From a store", unknown: "Unverified origin", danger: "Dangerous" },
    sources: { omninstall: "Omninstall", apt: "APT", dnf: "DNF", yum: "YUM", zypper: "Zypper", pacman: "Pacman", apk: "apk", xbps: "XBPS", eopkg: "eopkg", flathub: "Flathub", winget: "Windows", fdroid: "Android", cask: "Mac", snap: "Snap", appimage: "AppImage", arch: "Arch" },
    githubAsk: "Paste a GitHub repository link in the search box (or type user/repo) and press Enter.", copyFail: "The file could not be copied.",
    apiDown: "Omninstall is not responding. Open it again from the menu.", kind: { native: "System", flatpak: "Flatpak", portable: "Portable", appimage: "AppImage", windows: "Windows",
      snap: "Snap", office: "Office", adopted: "Office", bottles: "Bottles", vm: "Machine", android: "Android", lunaria: "Mobile", waydroid: "Android", mac: "Mac", box: "Container", font: "Font", jar: "Java", pipx: "Python", web: "Web", desktop: "Launcher", machine: "Virtual system", dos: "MS-DOS", darling: "Mac", "waydroid-app": "Android" },
    sureDanger: "This file does dangerous things (read the red warnings). Are you sure you trust its author and want to go on?",
    remove: "Uninstall", rmText: "Everything on your PC. Before removing anything you see what goes and what it leaves behind; leftovers go to the Trash, so you can get them back.",
    rmFilter: "Search your PC…", rmOmninstall: "Installed with Omninstall", rmPc: "Already on your PC", rmNone: "Nothing here.", sortBy: "Sort", sortName: "By name", sortSize: "By size",
    keptTag: "🔒 Yours from before: asks first", unKept: "This was on your PC before Omninstall. Are you sure you want to remove it?", sysLocked: "🔒 Part of the system", unGoes: "Will be removed", unAlso: "Careful: these packages, which depend on it, go too.", unOrphans: "Also remove the pieces nobody will use any more",
    unLeft: "Leftovers found", unLeftNote: "They go to the Trash: you can restore them from there. Very big ones, or ones another app uses, come unticked.",
    unNoLeft: "It left nothing in your home folder.", unShared: "another app uses it too", unRoot: "system folder: deleted with your password, not to the Trash",
    boxOn: "Turn on", boxText: "Omninstall has not looked inside this file yet: it only does so isolated from your things, and this Linux asks for your password once to allow it.",
    unSure: "Several packages will be removed. Are you sure?", checking: "Checking what would go and what it leaves behind (a few seconds)…", installed: "✓ Installed", haveIt: "You already have it on your PC.", uninstallDots: "Uninstall…", refresh: "Refresh list", theme: "Light or dark theme", outside: "Opens in your browser", langTip: "Language",
    lk: { config: "settings", data: "data", cache: "cache", autostart: "autostart", menu: "menu entry", program: "program" },
    legal: "Legal notice", lgBy: "Omninstall, by Qhero (qhero.net). Copyright © 2026 Qhero.", lgFull: "Full legal notice", lgContact: "Contact",
    lg: [
      ["License", "Free software under the GPL-3.0 or later: you can use it, share it and change it, always under the same license and saying it is by Qhero (qhero.net)."],
      ["No warranty", "Provided «as is», without warranty of any kind and without liability for damages that come from using it, as far as the law allows."],
      ["The software you install", "It belongs to its authors and is downloaded from its source. You are responsible for having the right to use it and for following its terms: Windows and Microsoft 365 need your own license, and Apple only allows macOS on Apple computers. Do not use Omninstall to get around licenses or copy protection."],
      ["Trademarks", "Other people's names and logos belong to their owners. Omninstall is independent: none of them sponsors it or is affiliated with it."],
      ["Privacy", "Qhero receives no data about you: no accounts, no ads, no statistics. Your PC connects directly to the stores and pages you use, and they see your IP address, like any website."],
      ["Donations", "They are voluntary and buy nothing: the app works the same with or without them."],
    ],
    gdText: "Learn to use Omninstall from scratch, step by step.", gdFind: "Search the manual…", gdNext: "Next", firstTime: "First time here? Read the manual",
    gdAbout: "Open source, and help, on GitHub", oneFile: "One at a time: opening the first.",
    gd: {
      g1: ["👋 Start here"],
      what: ["What is Omninstall, and what do you need?",
        "Omninstall puts programs on your Linux and takes them away when you no longer want them. It works with programs for Linux, Windows and Android, and with some for Apple. You do not need to know about computers: you choose, you look and you press a button.",
        "# What you need",
        "- A PC with Linux and an internet connection.",
        "- Your password, the same one you use to log in to the PC. Only some things need it.",
        "- Free space on the disk. A normal app takes little. Office, Photoshop or a whole Windows take a lot, and their chapter says how much.",
        "# How to read this manual",
        "Names in a box, like {install}, are buttons or texts of the app, written just as you will see them. If they also have a small picture, like {@store}, they are screens: press them and you go there. To come back here, press {@guide}.",
        "Press the title of a chapter to open or close it. At the end of each one there is a button that opens the next.",
        "💡 In a hurry? Read only this first part. With it you already know how to install and remove programs."],
      window: ["The parts of the window",
        "Each number in the drawing is a part of the window:",
        "1. The logo. Press it and you go back to {@home} from anywhere.",
        "2. The search box. Type the name of an app, or paste a link, and press the Enter key. It works from every screen.",
        "3. The buttons at the top: {donate}, {report}, {pro}, the language (🌐) and light or dark colours (◐).",
        "4. The tabs. Each one takes you to a screen, and the one you are seeing is underlined in green. If {@updates} or {@drivers} have an orange number, that is how many things can be updated.",
        "5. The middle. The screen you have chosen is shown there.",
        "6. The panel at the bottom. It only appears when Omninstall is doing something, and shows how far it has got.",
        "💡 Keep the mouse still over a button at the top and a sentence will tell you what it is for."],
      first: ["Your first app, step by step",
        "We are going to install VLC, a free video player. It is the same with any other app.",
        "1. Click the search box at the top, type vlc and press the Enter key.",
        "2. Wait a few seconds: Omninstall searches all the stores at once. Then several cards appear.",
        "3. Press the card that says VLC. Its page opens, with what you need to know about the app.",
        "4. Go down to {ways}. The one with the green border that says {best} is the best for your PC.",
        "5. Press its {install} button.",
        "6. If a window asks for your password, type it and accept. It is normal: your Linux asks for it, not Omninstall.",
        "7. Look at the panel at the bottom: it shows the steps as they are done. Wait until it says {done}",
        "8. Press {open}. You now have VLC.",
        "# Where is the app now?",
        "- In the applications menu of your Linux, like all the others. Type its name there and it will show up.",
        "- In the {@apps} screen, with its {open} button.",
        "# And if I no longer want it?",
        "1. Go to {@apps} and press {remove} on its card.",
        "2. Look at the list of what will be removed and confirm with {remove}."],
      file: ["Install a file you have downloaded",
        "Files you get from the internet are usually in the Downloads folder. There are three ways to give them to Omninstall. Use the one you find easiest.",
        "# 1. Drag it",
        "1. Open {@home} and put the folder with the file next to it.",
        "2. Press the file with the mouse and, without letting go of the button, take it to the box {dropTitle}.",
        "3. Let go of the mouse button.",
        "# 2. Look for it",
        "1. In {@home}, click inside the box {dropTitle}.",
        "2. A window opens with your folders. Go into the folder, choose the file and accept.",
        "# 3. From your folder",
        "1. Right-click the file.",
        "2. Choose «Open with» and then Omninstall.",
        "All three open the page of the file. Nothing has been installed yet: read it and, if everything is fine, press {install}.",
        "# Which files it understands",
        "? Linux → .deb, .rpm, .AppImage, .flatpak, .snap, .tar.gz, .zip, .sh, .run and more. Those of any Linux will do, not only those of yours.",
        "? Windows → .exe, .msi, .msix, .iso, .bat and more.",
        "? Android → .apk, .xapk, .apks, .apkm and .aab.",
        "? Apple → .dmg, .pkg and .app (Mac), .ipa (iPhone).",
        "? {famSys} → .iso, .img, .vhd, .qcow2 and more.",
        "💡 Give it the files one at a time. The .zip and .tar.gz ones, just as they are: there is no need to unpack them.",
        "💡 Before you download anything from a website, look for the name of the app at the top. It is nearly always in a store, and that way it is safer and easier to update."],
      card: ["The page of an app: what to look at before installing",
        "This page opens when you press an app, give a file or paste a link. Nothing is installed until you press its button.",
        "# Can I trust it? Look at the label",
        "? {trust.verified} → It comes from its author or its store, and it has been checked that nobody changed it. Go ahead.",
        "? {trust.store} → A well-known store publishes it. Go ahead.",
        "? {trust.unknown} → Nobody can be sure who made it. Install it only if you got it from the official website of the program.",
        "? {trust.danger} → It does risky things. Read the warnings in red and, if you do not know its author, close the page.",
        "# The ways to install it",
        "Many apps can be installed in several ways. They go from best to worst:",
        "? {best} → The best for your PC. If in doubt, choose this one.",
        "? {good} → It also works well. Use it if the first one fails.",
        "? {experimental} → It may work or not. If it fails, Omninstall undoes what it did.",
        "? {manual} → For those who already know what they are looking for.",
        "? {unavailable} → It cannot be done on your PC. The reason is written below.",
        "# The buttons of the page",
        "- {install}: puts the app on your PC and in your menu.",
        "- {runIt}: appears when the program does not need to be installed. It opens directly.",
        "- {questions}: open it to know where it is kept, who updates it, whether it asks for a password, what is left after removing it, whether you can have two versions and whether you can trust it.",
        "- {seeScript}: shows what a file of commands does inside, before you use it.",
        "- {boxOn}: appears on some Linux systems the first time. It asks for your password and lets Omninstall open files in an isolated place, away from your things. Press it: it is safer.",
        "- ✕, at the top: closes the page without doing anything. The Esc key does the same.",
        "If the page says {haveIt}, that app is already installed. The button to remove it is next to it."],
      job: ["While it works: the panel at the bottom and your password",
        "Every time you install, remove or update something, a panel with the steps appears at the bottom. The sign of each step tells how it is going:",
        "? ○ → It has not started yet.",
        "? ● → It is being done now.",
        "? ✓ → Done.",
        "? ✗ → It has failed.",
        "# Its buttons",
        "- {details}: shows everything that is happening, line by line. You do not need to read it, but if something fails, the reason is there.",
        "- {cancel}: stops the job and undoes what it had done.",
        "- {close}: hides the panel when it has finished.",
        "# The password",
        "Some changes affect the whole PC, and your Linux asks for permission in a window of its own. Type the password you use to log in to the PC. Omninstall does not see it or keep it. If that is not what you wanted, close that window and nothing will be done.",
        "# When it ends",
        "- {done} Everything went well. Press {open} to use the app.",
        "- {failed}: the reason is below. What was half done has already been undone. See the chapter «Something has failed», further down.",
        "💡 You can ask for several things in a row: they wait in a queue (⏳) and are done one at a time. You can also close the window and the job goes on. What you must not do is turn off the PC."],
      g2: ["🧭 Every screen, one by one"],
      home: ["{home}: where everything starts",
        "It is the first thing you see when you open Omninstall. From top to bottom:",
        "- The big box, {dropTitle}. Drop a file there, or click to choose one. You can also drop a link dragged from the browser.",
        "- {wWin}, {wAnd} and {wApple}. They open the store with the apps of that system.",
        "- {wGit}. It takes the cursor to the search box: paste the link of the project there and press Enter.",
        "- {picks}. Twelve well-known apps for a brand-new PC. Press one to see its page."],
      store: ["{store}: search and discover apps",
        "Here are thousands of apps for Linux, Windows, Android and Mac in one place.",
        "# If you know the name",
        "1. Type it in the search box at the top and press Enter.",
        "2. Too many? Press 🐧 Linux, 🪟 Windows, 🤖 Android or 🍎 Mac and only those stay.",
        "3. Press the card of the one you want.",
        "# If you just want to look",
        "1. Open {@store} and choose a system. If in doubt, 🐧 Linux. The ⭐ button shows a selection of the best known.",
        "2. Choose a kind, such as «Games», «Office» or «Internet».",
        "3. When you get to the end, press {more}.",
        "The first time you open a system it takes a little while, because it downloads its whole list.",
        "# What each card says",
        "- The name and a sentence that explains what it is for.",
        "- Which store it comes from: Flathub, APT, Snap, Windows, Android, Mac… It can be in several.",
        "- {installed}: it is already on your PC.",
        "# If you have a link",
        "The search box also understands links from GitHub, Flathub, F-Droid, Google Play or any website.",
        "1. Copy the link in the browser (Ctrl+C).",
        "2. Click the search box of Omninstall, paste it (Ctrl+V) and press Enter.",
        "💡 Many Windows and Mac apps also exist for Linux. Then Omninstall puts the Linux one first: choose it, because it works better and takes less space."],
      apps: ["{apps}: what you have installed with Omninstall",
        "Each app has its card, with its version and the day you installed it. Its buttons:",
        "- {open}: opens the app. If it brings several programs, like Office, there is a button for each one.",
        "- {improve}: only on Windows programs. It adds pieces that they sometimes lack. The Windows chapter explains it.",
        "- {remove}: removes the app. First it shows what will be deleted.",
        "The apps that were already on your PC are not here. You have them in {@remove}.",
        "If the screen says {officeFound}, you can press {officeAdd} to have it in this list. Your Office does not change."],
      remove: ["{remove}: take an app away without leftovers",
        "Here is everything on your PC, whether Omninstall put it there or not.",
        "1. Type the name in {rmFilter} or look for it in the list. {sortSize} puts the biggest first.",
        "2. Press {remove} next to the app. Nothing is removed yet: a window opens with everything that would go.",
        "3. Read the list {unGoes}. It is the program and its pieces.",
        "4. If you see the box {unOrphans}, leave it ticked. They are pieces that only that app used.",
        "5. Look at {unLeft}: the settings and data that the app kept in your personal folder. Untick the ones you want to keep, such as saved games.",
        "6. Press {remove} to go on, or {cancel} to leave everything as it was.",
        "⚠️ If it warns you that other programs go too, read it calmly. If you recognise one that you use, press {cancel}.",
        "You can also do it from the menu of your Linux: right click on the icon of the app → «Uninstall with Omninstall…». Careful: the plain «Uninstall» of some menus only takes the icon away, and the app stays on your PC.",
        "# The padlocks",
        "? {sysLocked} → Linux needs it to work and it cannot be removed.",
        "? {keptTag} → It was there before Omninstall. It can be removed, but you are asked once more.",
        "# Did you make a mistake?",
        "The settings and data go to the Trash of your PC. Install the app again and restore them from there. If you do not want them, empty the Trash and you get that space back. The few that are deleted for good are marked as such.",
        "What the app kept inside its own folder, such as the saved games of some, goes to the Trash too, in a folder with its name."],
      updates: ["{updates}: keep everything current",
        "Updating fixes faults and security problems. Once a week is enough.",
        "1. Open {@updates}. The boxes say how many new things there are: from the system, from Flatpak, from Snap and from what you installed with Omninstall.",
        "2. Press {updAll} and type your password if it asks for it.",
        "3. Wait until the panel at the bottom says {done}",
        "4. If your Linux asks you to restart, save what you have open and restart the PC.",
        "- {updOne}, next to an app, updates only that one. Close it first if you are using it.",
        "- {updLook} looks again for anything new.",
        "- {noUpd} means that you have nothing to do."],
      drivers: ["{drivers}: make every part of your PC work",
        "A driver is the program that makes a part of the PC work: the graphics card, the Wi-Fi, the sound, the printer… On Linux nearly all of them are already there. Here you see if one is missing or if there is a better one.",
        "1. Open {@drivers}. There are three numbers at the top: {drvN}, {drvMissing} and {drvNew}.",
        "2. Press {drvLook} to ask whether there are new versions. That changes nothing.",
        "3. If there is something new, press {drvAll}, or the button of the line you want. It warns you before it starts.",
        "4. If it asks you to restart at the end, restart. Until then the PC goes on with the old driver.",
        "# What each label means",
        "? «Up to date» → It is fine. Do nothing.",
        "? «New version» → It works, and it can be updated.",
        "? «Better driver» → It works, but there is another one that makes more of that part.",
        "? «No driver» → That part does not work, or not fully. Its line says what to do.",
        "? «Ready after a restart» → It is already installed. It only needs a restart.",
        "? «New version held back» → Somebody asked for that driver not to be updated. Its line says how to allow it.",
        "? «Needs no driver» → It is a part that works by itself.",
        "# More options",
        "- {drvNotify}: if you tick this box, Omninstall looks once a week and tells you. It installs nothing by itself.",
        "- {drvOther} Download a file to look at the drivers of that other PC.",
        "⚠️ Firmware is the program that lives inside the part itself, and it is updated separately. While it updates, keep the laptop plugged in and do not turn it off."],
      clean: ["{clean}: get disk space back",
        "It removes things that are no longer useful. Only what is ticked is deleted.",
        "1. Open {@clean} and wait a few seconds while it looks at your PC.",
        "2. Go through the list. What is already ticked can go without fear: old downloads, pieces nobody uses, thumbnails…",
        "3. Press {cleanRun}. A key (🔑) means that this line will ask for your password.",
        "# {leftovers}",
        "They are folders of programs you no longer have. They are not ticked because they may keep something of yours, such as saved games or browser passwords. Tick only the ones you know and do not want. They go to the Trash, so you can get them back."],
      diagnose: ["{diagnose}: where did this program come from?",
        "It is useful when you find a program on your PC and do not know who put it there.",
        "1. Open {@diagnose}, type the name (for example, firefox) and press {analyse}.",
        "2. Read the answer: {origin} says where it came from, {updatedBy} who keeps it current, {path} where it is and {data} where it keeps its things.",
        "3. If you do not want it, press {removeIt}. Before deleting anything it shows you what goes."],
      g3: ["📥 How each thing is installed"],
      win: ["🪟 Windows programs (.exe and .msi)",
        "To open Windows programs, Omninstall uses Wine, which plays the part of Windows inside your Linux. Each program is kept apart from the others and from nearly all your folders: it only sees Desktop, Downloads, Documents, Music, Pictures and Videos.",
        "1. Look for the program by name at the top, or drop its .exe or .msi in {@home}.",
        "2. If it exists for Linux, that version comes first. Choose it: it will work better.",
        "3. If not, press {install} in «One-click install». The first time takes longer, because it also downloads Wine.",
        "4. At the end, press {open}. The program stays in your menu like the others.",
        "What you save in Desktop, Downloads, Documents, Music, Pictures or Videos goes to your usual folders, and stays there even if you remove the program.",
        "# Other ways you may see",
        "? «Install choosing the options» → Shows the windows of the installer, as on Windows, so that you choose.",
        "? «Run it without installing» → For programs that open just as they are, without an installer.",
        "? «With Bottles» → Another way to use Wine. Good for games.",
        "? «Real Windows, inside Linux» → A complete Windows in a window. Leave it for last: it needs a lot of space. It has its own chapter further down.",
        "# If it opens but does not work well",
        "It may lack a piece. In {@apps}, open the {improve} list of that program and choose one. It installs itself.",
        "? «.NET Framework 4.8» → If the program complains that .NET is missing.",
        "? «Visual C++ 2015-2022» → If it names a missing file, such as VCRUNTIME140.dll or MSVCP140.dll.",
        "? «Microsoft fonts» → If the letters look odd or are little squares.",
        "? «Sharp text and forms» → If the text or the boxes of its windows look wrong.",
        "? «DirectX 8 to 11 (games)» → If it is a game or a 3D program.",
        "⚠️ Not every Windows program works this way. Antivirus programs and Windows drivers never do. You bring the keys and licences, just as on Windows."],
      office: ["📄 Microsoft Office: Word, Excel and PowerPoint",
        "Type office in the search box, or press Microsoft 365 in {@home}. On its page you can choose:",
        "? «Office on the web, as an app» → Free with a Microsoft account. It is ready in a moment and needs internet.",
        "? «Desktop Office on Linux» → The complete Office on your PC. It needs a Microsoft 365 subscription and about 9 GB free. It is experimental.",
        "# Install the desktop one",
        "1. Press its {install} button. It downloads about 2 GB, so be patient.",
        "2. When it says {done}, open Word.",
        "3. Sign in with your Microsoft account, the one with the subscription.",
        "4. That is it: Word, Excel and PowerPoint are in your menu and open your documents.",
        "💡 Do not want to pay? LibreOffice is free, works on Linux and opens Office documents. It is in {@home}, under {picks}."],
      adobe: ["🎨 Photoshop and other Adobe programs",
        "Type photoshop in the search box and open its page. You can choose:",
        "? «Adobe's programs on Linux» → The official Adobe installer. It needs your account with its subscription, about 30 GB free and a fairly modern PC. If yours cannot run it, the page says so. It is experimental.",
        "? «Photopea, on the web, as an app» → It is very similar to Photoshop and opens its .psd files. It is free, with ads, and works on any PC.",
        "With the Adobe one, press {install} and wait for its window to open. Sign in with your account and follow the steps it gives you.",
        "💡 GIMP is free, made for Linux, and you have it in {@home}."],
      games: ["🎮 Games, new and old",
        "? Linux games → They are in {@store}, 🐧 Linux, under «Games». They are the ones that work best.",
        "? Steam games → Install Steam from {@home}, sign in with your account and download them there. Steam can open many Windows games on Linux.",
        "? Windows games (.exe, .msi, .iso) → Drop them in {@home}, like any Windows program.",
        "? Very old MS-DOS games → Drop them too. They open with «Open it with DOSBox».",
        "? Phone games → See the Android chapter.",
        "# If a Windows game does not start or is black",
        "1. In {@apps}, open the {improve} list of the game.",
        "2. Choose «DirectX 8 to 11 (games)». Omninstall puts in the version that suits your graphics card.",
        "3. If the game is very new, choose «DirectX 12 (new games)». If it is not in the list, your graphics card cannot run it.",
        "4. Check in {@drivers} that the driver of your graphics card is current.",
        "⚠️ Some online games have an anti-cheat system that does not work on Linux. Their makers decide it and Omninstall cannot change it."],
      droid: ["🤖 Android apps",
        "1. Look for the app at the top, choose 🤖 Android in {@store}, or drop its .apk in {@home}.",
        "2. On its page, use «Like any other Linux app» and press {install}. The first time it also installs the program that opens these apps.",
        "3. Open it with {open} or from your menu. It has a window of its own.",
        "# If it does not work well",
        "? «A complete Android (Waydroid)» → The one that opens the most apps: a whole Android in a window. It asks for your password and downloads 1 GB.",
        "? «Mobile game layer (Lunaria)» → Made for phone games. It is experimental.",
        "# And if it is on Google Play?",
        "Google does not allow downloading its apps outside Android. Paste the Google Play link in the search box and Omninstall will offer you Aurora Store, a free store that downloads them without an account.",
        "⚠️ Bank apps and some film apps usually refuse to work outside a phone."],
      mac: ["🍎 Mac and iPhone apps",
        "Apple puts up many obstacles. This is what can be done:",
        "? Mac apps that are also for Linux → Search them by name: the Linux version comes first. It is the best option.",
        "? Mac programs for the terminal → Many work with «macOS layer (Darling)».",
        "? Mac apps with windows → They hardly ever work with Darling. What does open them is «Complete macOS, inside Linux»: it needs about 40 GB and a modern PC. Apple's licence only allows it on Apple computers.",
        "? iPhone apps (.ipa) → They do not open on Linux, but Omninstall puts them on your iPhone.",
        "# Put an app on your iPhone",
        "1. Connect the iPhone to the PC with its cable, unlock it and accept to trust this computer.",
        "2. Drop the .ipa in {@home}.",
        "3. Press {install} in «Install it on your iPhone from Linux». Impactor opens, the program that copies it.",
        "4. Choose the file there and sign in with your Apple account. With a free account the app lasts 7 days and then you have to do it again."],
      web: ["🐙 GitHub programs and websites",
        "# A program from GitHub",
        "GitHub is a website where many authors publish their programs for free.",
        "1. Copy the link of the project in the browser.",
        "2. Paste it in the search box of Omninstall and press Enter. You can also type user/project.",
        "3. Omninstall finds the latest version for your PC. Look at its page and press {install}.",
        "If the author only publishes the code, Omninstall can build the program from it. It takes longer and sometimes it does not work out.",
        "# A website as if it were an app",
        "1. Copy the address of the page. It starts with https://.",
        "2. Paste it in the search box and press Enter.",
        "3. Press {install} in «Turn this website into an app».",
        "It will have its icon in the menu and a window of its own. Very handy for email, messages or videos."],
      osys: ["💿 Try another system, or a complete Windows",
        "# Try a system without touching your PC",
        "1. Download its .iso or .img file from its official website.",
        "2. Drop it in {@home}.",
        "3. Choose «Boot it now in a window». It is like another PC inside yours.",
        "When you close it, nothing is saved. If you want to install it and keep it, choose «Try or install it with GNOME Boxes».",
        "# A complete Windows inside Linux",
        "It is for programs that do not work any other way. It appears on the page as «Real Windows, inside Linux» and, if a program fails, with the {realOpen} button.",
        "- It needs about 40 GB free, 8 GB of memory and your own Windows licence.",
        "- The first time it downloads about 8 GB and installs itself. It takes between 20 minutes and an hour and a half: do not touch anything.",
        "- Your file appears inside, in the «Shared» folder.",
        "- Closing the window does not turn it off. Turn it off from its Start menu, like any Windows.",
        "💡 Omninstall never installs a system over yours: it always goes inside a window."],
      g4: ["🆘 Help"],
      trouble: ["Something has failed: what to do",
        "1. Read the reason in the panel at the bottom. Very often it already gives the solution.",
        "2. Try again. Sometimes it was only the internet.",
        "3. Open the page again and try another of the {ways}.",
        "# Common problems",
        "? I cannot find my app → Type only one word of its name, or its name in English. If you have its link, paste it.",
        "? My password does not work → It is the one you use to log in to the PC. Check that Caps Lock is off.",
        "? It says {unavailable} → What is missing is written below. Choose another of the ways.",
        "? There is no space left on the disk → Use {@clean}. Then, in {@remove}, choose {sortSize} and remove the big things you do not use.",
        "? The app is not in the menu → Log out of your PC and log in again. Meanwhile, open it from {@apps}.",
        "? A Windows program does not work → Try {improve} in {@apps}. If it is still the same, press {realOpen}.",
        "? An app does not open after updating → Restart the PC and try again.",
        "? The window says to open it from the menu → Close it and look for Omninstall in the applications menu.",
        "# Tell Qhero about it",
        "1. In the panel at the bottom, press {details}.",
        "2. Select the last lines with the mouse and copy them (Ctrl+C).",
        "3. Press {report}, at the top. A page opens in your browser.",
        "4. Say what you wanted to do, paste the lines (Ctrl+V) and send the message. First delete anything private, such as your name."],
      faq: ["Frequently asked questions",
        "? Does it cost money? → No. Omninstall is free and has no ads. Some of the programs you install may have a price.",
        "? Is it safe? → It checks what it downloads and warns about what is dangerous, but nobody can know everything. Always look at the label on the page.",
        "? Does it send my data? → No. There are no accounts or statistics. Your PC talks directly to the stores and websites you use.",
        "? Can it break my Linux? → It does not let you remove what Linux needs, and it always shows what it will delete.",
        "? Will I lose my documents if I remove an app? → No. Only the settings and data of that app go to the Trash, and you can untick them first.",
        "? Can I turn off the PC while it installs? → No. Wait until it ends or press {cancel}.",
        "? Do I need internet? → To search, install and update, yes. To use what is already installed, hardly ever.",
        "? An app is in several stores. Which one do I choose? → The way that says {best}.",
        "? Is it for pirated programs? → No. You bring the keys, the accounts and the licences."],
      words: ["Odd words, explained",
        "? Distro → Each version of Linux: Mint, Ubuntu, Fedora, Debian…",
        "? Package → A program, or a piece of it, ready to install.",
        "? .deb and .rpm → The most common Linux installers. The .deb ones are for Mint, Ubuntu and Debian. The .rpm ones, for Fedora and similar.",
        "? APT, DNF, Pacman → The store that each Linux already has.",
        "? Flatpak and Flathub → Flatpak is a kind of app that works on any Linux and is kept isolated. Flathub is its store.",
        "? Snap → Something similar to Flatpak, from the makers of Ubuntu.",
        "? AppImage → A whole program in a single file. You do not install it: you open it.",
        "? Wine → A translator that lets you open Windows programs on Linux.",
        "? Driver → The program that makes a part of the PC work.",
        "? Firmware → The program that lives inside the part itself.",
        "? Script → A list of commands written in a file.",
        "? Terminal → The window where commands are typed. With Omninstall you do not need it.",
        "? SHA-256 fingerprint → A number that identifies a file. If somebody changes the file, the number changes too.",
        "? Cache → Copies kept to go faster. They can be deleted."],
      limits: ["What Omninstall cannot do",
        "- Make every Windows program work. Many do; others do not.",
        "- Use antivirus programs, Windows drivers or games with very strict anti-cheat on Linux.",
        "- Open iPhone apps on Linux.",
        "- Give you licences, keys or accounts for other programs, or get around them.",
        "- Install an operating system on the disk of your PC."],
      extra: ["Language, colours, Pro mode and donating",
        "- 🌐: changes the language. There are 12 and the change is immediate.",
        "- ◐: changes between light and dark colours.",
        "- {pro}: for the curious. It shows the exact commands and the log of everything that is done. The app works the same with it or without it. The same button turns it off.",
        "- {donate}: in case you want to support Qhero, who makes the app. It is voluntary. The window opens by itself with the app until you tick {donNever}.",
        "- {report}: opens a page to tell what has failed.",
        "- {legal}, at the very bottom: the licence and the conditions."],
      bye: ["Update or remove Omninstall",
        "For both things you have to type a command in the terminal:",
        "1. Press the keys Ctrl, Alt and T at the same time. A window to type in opens.",
        "2. Copy the command from below and paste it in that window with Ctrl, Shift and V.",
        "3. Press Enter and wait until it ends.",
        "# Update it",
        "It is the same command that installs it. Your apps stay as they are:",
        "$ curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh → puts in the latest version",
        "# Remove it",
        "$ omninstall setup --remove → removes Omninstall and asks you whether to remove the apps it installed too",
        "$ omninstall setup --remove --keep-apps → removes Omninstall and leaves the apps"],
      term: ["For experts: use it from the terminal",
        "Everything in this window can also be done with commands:",
        "$ omninstall install THING → installs a file, a link, a GitHub repository or a name",
        "$ omninstall search TEXT → searches all the stores",
        "$ omninstall catalog windows → the list of apps of a system: linux, windows, android or mac",
        "$ omninstall list --all → what is installed",
        "$ omninstall remove NAME → removes an app; its leftovers go to the Trash",
        "$ omninstall update → updates the PC",
        "$ omninstall drivers → the drivers of the PC; with --update, it updates them",
        "$ omninstall clean → says what can be cleaned; with --yes, it cleans it",
        "$ omninstall doctor → what Omninstall sees on this PC"],
    },
  }
};

/* What the window remembers. A browser may forbid it: then it lasts as long as the page, and Omninstall opens all the same. */
const memory = (where) => {
  const now = {};
  return {
    get: (k) => { try { return window[where].getItem("omninstall." + k); } catch { return now[k] ?? null; } },
    set: (k, v) => { now[k] = v; try { window[where].setItem("omninstall." + k, v); } catch { /* until it is closed */ } },
  };
};
const KEPT = memory("localStorage"), SESSION = memory("sessionStorage");
/* The same as in backend/i18n.py. Spanish and English come with the window; the others are read when they are chosen (ui/lang). */
const LANGS = { es: "Español", en: "English", pt: "Português", fr: "Français", it: "Italiano", de: "Deutsch", ru: "Русский", ar: "العربية", hi: "हिन्दी", ja: "日本語", ko: "한국어", zh: "中文" };
const FIRST = [KEPT.get("lang"), ...(navigator.languages || [])].map((l) => String(l).split("-")[0]).find((l) => LANGS[l]) || "en";
let LANG = S[FIRST] ? FIRST : "en";
let PRO = KEPT.get("pro") === "1";
let TOKEN = SESSION.get("token") || "";
let CATS = {};
let OS = "", CAT = "";   // what the store shows: of which system («»: the selection) and of which kind
let lastQuery = "";
document.documentElement.dataset.theme = KEPT.get("theme") || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
const $ = (id) => document.getElementById(id);
const t = (k) => S[LANG][k] ?? S.en[k] ?? k;
const L = (x) => (x && typeof x === "object" ? (x[LANG] ?? x.en ?? "") : x ?? "");

function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "text") e.textContent = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  return e;
}

function icon(src, emoji, cls = "ico", name = "") {
  const plain = () => {
    if (emoji || !/[\p{L}\p{N}]/u.test(name)) return h("span", { class: cls + " emoji", text: emoji || "📦" });
    const el = h("span", { class: cls + " emoji letter", "aria-hidden": "true", text: name.match(/[\p{L}\p{N}]/u)[0].toUpperCase() });   // the Windows and Mac catalogues have no pictures
    el.style.setProperty("--hue", [...name].reduce((n, c) => (n * 31 + c.codePointAt(0)) % 360, 7));
    return el;
  };
  if (src && (/^https:\/\//.test(src) || /^data:image\/(png|x-icon|svg\+xml);base64,/.test(src))) {
    const img = h("img", { class: cls, src, alt: "", loading: "lazy", referrerpolicy: "no-referrer" });
    img.addEventListener("error", () => img.replaceWith(plain()));
    return img;
  }
  return plain();
}

function toast(msg, bad) {
  const el = $("toast");
  ([...document.querySelectorAll("dialog[open]")].pop() || document.body).append(el);   // an open dialog covers everything outside it
  el.textContent = msg;
  el.className = "toast" + (bad ? " bad" : "");
  el.hidden = false;
  clearTimeout(toast.t);
  toast.t = setTimeout(() => (el.hidden = true), 5200);
}

/* The browser opens six connections at most and some readings take half a minute on a slow disk: if they took them all, the buttons and
   the language would wait in line behind them. So these use four at most, the last one asked for goes first and none is asked twice at once. */
const SLOW = /[?&]wait=1|^\/api\/(search|catalog|inventory|updates|clean|drivers)\b/;
const LINE = [], READING = new Set();
function read(path, signal) {
  let w = LINE.find((x) => x.path === path && !x.signal?.aborted);
  if (!w) {
    w = { path, signal };
    w.answer = new Promise((ok, no) => Object.assign(w, { ok, no }));
    LINE.push(w);
    pump();
  }
  return w.answer;
}

function pump() {
  for (let i = LINE.length - 1; i >= 0 && READING.size < 4; i--) {
    if (READING.has(LINE[i].path)) continue;   // it goes when that one ends: what it was reading may have changed since
    const [w] = LINE.splice(i, 1);
    READING.add(w.path);
    ask("GET", w.path, undefined, w.signal).then(w.ok, w.no).finally(() => { READING.delete(w.path); pump(); });
  }
}

function api(method, path, body, signal) { return method === "GET" && SLOW.test(path) ? read(path, signal) : ask(method, path, body, signal); }

async function ask(method, path, body, signal) {
  let r, d;
  try {
    r = await fetch(path, { method, signal, headers: { "X-Omninstall-Token": TOKEN, "X-Omninstall-Lang": LANG, ...(body ? { "Content-Type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined, cache: "no-store" });
    d = await r.json();
  } catch { throw new Error(t("apiDown")); }
  if (r.status === 401) { SESSION.set("token", ""); lock(); }
  if (d && d.error) throw new Error(L(d.error));
  return d;
}

function lock() { document.querySelectorAll("dialog[open]").forEach((d) => d.close()); $("app").hidden = true; $("locked").hidden = false; }

const oops = (e) => toast(e.message, true);

/* A button that starts something stays busy until Omninstall answers: a double click never starts it twice.
   Busy, not «disabled»: that would take the keyboard focus away, and closing the sheet it opened could not give it back. */
async function once(btn, fn) {
  if (btn.disabled || btn.getAttribute("aria-busy") === "true") return;
  btn.setAttribute("aria-busy", "true");
  try { await fn(); } catch (e) { oops(e); } finally { btn.removeAttribute("aria-busy"); }
}

/* Answers come back in any order: only the last thing asked for in a place is drawn there (and is what its button does).
   `signal` lets go of a reading as soon as something else is asked for in its place. */
const TURNS = {}, STOPS = {};
function turn(place) {
  const n = TURNS[place] = (TURNS[place] || 0) + 1;
  STOPS[place]?.abort();
  const { signal } = STOPS[place] = new AbortController();
  return Object.assign(() => TURNS[place] === n, { signal });
}

/* ------------------------------------------------------------------ language and chrome */
async function speak(code) {
  const mine = turn("lang");
  if (!S[code]) {
    try { S[code] = (await (await fetch(`/lang/${code}.json`, { cache: "no-cache" })).json()).ui; } catch { code = LANG; toast(t("apiDown"), true); }
  }
  if (mine()) { LANG = code; paint(); }
  return mine();
}

function paint() {
  document.documentElement.lang = LANG;
  document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-t]").forEach((e) => (e.textContent = t(e.dataset.t)));
  document.querySelectorAll("[data-tp]").forEach((e) => (e.placeholder = t(e.dataset.tp)));
  document.querySelectorAll("[data-tt]").forEach((e) => (e.title = t(e.dataset.tt)));
  document.querySelectorAll("[data-ta]").forEach((e) => e.setAttribute("aria-label", t(e.dataset.ta)));
  $("lang").value = LANG;
  $("pro").classList.toggle("on", PRO);
  $("pro").setAttribute("aria-pressed", PRO);
  document.body.classList.toggle("pro", PRO);
}

function showLegal() {
  $("legal-by").textContent = t("lgBy");
  $("legal-full").href = "https://github.com/qhero256/omninstall/blob/main/" + (LANG === "es" ? "LEGAL.es.md" : "LEGAL.md");
  $("legal-body").replaceChildren(...t("lg").flatMap(([title, text]) => [h("h3", { text: title }), h("p", { text })]));
  if (!$("legal").open) $("legal").showModal();
  $("legal").scrollTop = 0;
}

let VIEW = "home";
function go(view, load = true) {
  VIEW = view;
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("on", v.id === "v-" + view));
  document.querySelectorAll("#tabs [data-go]").forEach((b) => b.classList.toggle("on", b.dataset.go === view));
  document.querySelectorAll("#tabs [data-go]").forEach((b) => b.setAttribute("aria-current", b.dataset.go === view ? "page" : "false"));
  ({ guide: drawGuide, apps: loadApps, remove: () => loadRemove(false), updates: loadUpdates, drivers: () => loadDrivers(), clean: loadClean, store: () => !$("store-grid").childElementCount && showStore(OS, CAT) })[load ? view : ""]?.();
  window.scrollTo({ top: 0 });
}

/* ------------------------------------------------------------------ cards and search */
function appCard(r) {
  const srcs = (r.sources || []).filter((s) => s !== "omninstall");
  return h("button", { class: "card", onclick: (e) => once(e.currentTarget, () => openRefs(r)) },
    icon(r.icon, r.emoji, "ico", r.name),
    h("div", { class: "card-body" },
      h("b", { text: r.name }),
      h("p", { text: L(r.summary) }),
      h("div", { class: "tags" }, r.have ? h("span", { class: "tag have", text: t("installed") }) : null,
        srcs.map((s) => h("span", { class: "tag src-" + s, text: t("sources")[s] || s })), r.verified ? h("span", { class: "tag ok", text: "✓" }) : null)));
}

function fillGrid(el, list) {
  el.replaceChildren(...(list.length ? list.map(appCard) : [h("p", { class: "empty", text: t("nothing") })]));
}

const ghosts = (el) => el.replaceChildren(...Array.from({ length: 6 }, () => h("div", { class: "card ghost" })));

/* Knowing what is installed can take long: the answer is drawn at once, and again only if the final one differs. */
async function twice(path, draw, signal) {
  const d = await api("GET", path, undefined, signal);
  draw(d);
  if (d.ready !== false) return;
  const end = await api("GET", path + (path.includes("?") ? "&" : "?") + "wait=1", undefined, signal).catch(() => d);
  if (JSON.stringify(end.results || end.apps || end) !== JSON.stringify(d.results || d.apps || d)) draw(end);
}

const loadPicks = () => twice("/api/picks", drawPicks);
function drawPicks(d) {
  CATS = d.categories;
  const pick = ["Firefox", "VLC", "LibreOffice", "GIMP", "Steam", "Telegram", "Microsoft 365 (Office)", "APK Starter", "Visual Studio Code", "Spotify", "OBS Studio", "Blender"];
  fillGrid($("home-picks"), pick.map((n) => d.results.find((r) => r.name === n)).filter(Boolean));
  drawBars();
}

/* ------------------------------------------------------------------ the store: a selection, and the whole catalogue of each system */
const OSES = { "": "⭐", linux: "🐧 Linux", windows: "🪟 Windows", android: "🤖 Android", apple: "🍎 Mac" };
const chip = (text, on, data, onclick) => h("button", { class: "chip" + (on ? " on" : ""), "aria-pressed": on ? "true" : "false", ...data, onclick, text });

function drawBars() {
  $("oses").replaceChildren(...Object.entries(OSES).map(([k, name]) => chip(k ? name : lastQuery ? "🔎 " + t("allCats") : `${name} ${t("osPicks")}`, OS === k, { "data-os": k }, () => (lastQuery ? search(lastQuery, k) : showStore(k)))));
  $("cats").replaceChildren(chip(t("allCats"), !CAT && !lastQuery, { "data-c": "" }, () => showStore(OS)),
    ...Object.entries(CATS).filter(([k]) => !(k in OSES)).map(([k, v]) => chip(L(v), CAT === k && !lastQuery, { "data-c": k }, () => showStore(OS, k))));
}

const params = (o) => Object.entries(o).filter(([, v]) => v).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&");
const storePath = (n) => (lastQuery ? "/api/search?" + params({ q: lastQuery, os: OS }) : OS ? "/api/catalog?" + params({ os: OS, cat: CAT, page: n }) : "/api/picks" + (CAT ? "?" + params({ cat: CAT }) : ""));

/* Each page keeps its place: the final answer, with the ticks, redraws only its own cards. */
function drawPage(n, d) {
  const grid = $("store-grid");
  let box = grid.querySelector(`.page[data-n="${n}"]`);
  if (!box) {
    box = h("div", { class: "page", "data-n": n });
    if (n === 1) grid.replaceChildren(box); else grid.append(box);
  }
  fillGrid(box, d.results);
  $("store-more").hidden = !(d.pages > grid.childElementCount);
}

async function showStore(os = "", cat = "") {
  const mine = turn("store");
  const fresh = OS !== os || CAT !== cat || lastQuery;
  [OS, CAT, lastQuery] = [os, cat, ""];
  drawBars();
  $("store-note").textContent = os ? t("catWait") : "";
  if (fresh) { $("store-more").hidden = true; ghosts($("store-grid")); }
  try {
    await twice(storePath(1), (d) => {
      if (!mine()) return;
      if (os) $("store-note").textContent = t("osNote")[os].replace("{0}", d.total.toLocaleString(LANG));
      drawPage(1, d);
    }, os || cat ? mine.signal : undefined);   // without one, the home page reads the same
  } catch (e) { if (mine()) { $("store-note").textContent = e.message; if (os) $("store-grid").replaceChildren(); } }
}

async function moreStore() {
  const now = TURNS.store, n = $("store-grid").childElementCount + 1;
  await twice(storePath(n), (d) => { if (TURNS.store === now) drawPage(n, d); }, STOPS.store?.signal);
}

/* What a job has just installed or removed gets, or loses, its tick in the cards on screen. */
function recheck() {
  loadPicks().catch(() => {});
  const now = TURNS.store;
  $("store-grid").querySelectorAll(".page").forEach((box, i) => {
    const path = storePath(i + 1);
    api("GET", path + (path.includes("?") ? "&" : "?") + "wait=1").then((d) => { if (TURNS.store === now && !d.link) fillGrid(box, d.results); }).catch(() => {});
  });
}

async function search(q, os = "") {
  q = q.trim();
  if (!q) return;
  const before = [OS, CAT];
  [OS, lastQuery] = [os, q];
  const mine = turn("store");
  const sheet = turn("detail");
  go("store", false);
  drawBars();
  $("store-note").textContent = t("searching");
  $("store-more").hidden = true;
  ghosts($("store-grid"));
  try {
    await twice(storePath(1), (d) => {
      if (!mine()) return;
      if (d.link) { showStore(...before); return sheet() && showSubject(d.link); }   // behind its card, the store as it was
      $("store-note").textContent = (d.errors || []).map((e) => `⚠ ${t("sources")[e.source] || e.source}: ${L(e.error)}`).join("  ");
      drawPage(1, d);
    }, mine.signal);
  } catch (e) { if (mine()) { $("store-note").textContent = e.message; $("store-grid").replaceChildren(); } }
}

async function openRefs(r) {
  const mine = turn("detail");
  try {
    const s = await api("POST", "/api/refs", { refs: r.refs, name: r.name, summary: r.summary });
    if (mine()) showSubject(s, r);
  } catch (e) { if (mine()) oops(e); }
}

/* ------------------------------------------------------------------ detail sheet */
let DANGER = false;   // the card on screen does dangerous things: installing asks first

/* A file takes its time: if another sheet is being read by then, its own waits until that one is closed. */
function showFile(s) {
  if ($("detail").open) $("detail").addEventListener("close", () => showFile(s), { once: true });
  else showSubject(s);
}

function showSubject(s, item) {
  const { signal } = turn("detail");   // nothing asked for before may change it from now on
  const body = $("detail-body");
  $("detail").setAttribute("aria-label", s.card?.name || s.name || item?.name || "");
  const c = s.card;
  DANGER = c?.trust?.level === "danger";
  const head = c
    ? h("div", { class: "d-head" }, icon(c.icon, { windows: "🪟", android: "🤖", apple: "🍎", system: "💿" }[c.family] || (c.kind === "unknown" ? "❓" : "🐧"), "ico big"),
        h("div", {}, h("h2", { text: c.name }), h("p", { class: "muted", text: [L(c.type), c.version && "v" + c.version, c.arch, c.size].filter(Boolean).join(" · ") }),
          h("span", { class: "trust t-" + c.trust.level, text: t("trust")[c.trust.level] || c.trust.level })))
    : h("div", { class: "d-head" }, icon(item?.icon, item?.emoji, "ico big", s.name || item?.name || ""), h("div", {}, h("h2", { text: s.name || item?.name || "" }), item ? h("p", { class: "muted", text: L(item.summary) }) : null));
  const parts = [head];
  const banner = (id) => h("div", { class: "banner have" }, h("span", { text: "✓" }), h("p", { text: t("haveIt") }),
    h("button", { class: "btn ghostbtn", onclick: () => { $("detail").close(); openUninstall(id); }, text: t("uninstallDots") }));
  if (s.have) parts.push(banner(s.have));
  else if (s.ready === false) api("GET", `/api/subject/${s.id}?wait=1`, undefined, signal).then((n) => { if (n.have && head.isConnected) head.after(banner(n.have)); }).catch(() => {});
  if (c) {
    if (c.description) parts.push(h("p", { class: "desc", text: c.description }));
    if (c.extra?.needs_box) parts.push(h("div", { class: "banner" }, h("span", { text: "🔒" }), h("p", { text: t("boxText") }),
      h("button", { class: "btn primary", onclick: (e) => once(e.currentTarget, () => turnBoxOn(s.id, item)), text: t("boxOn") })));
    for (const w of c.warnings) parts.push(h("p", { class: "warn" + (w.danger ? " danger" : ""), text: "⚠ " + L(w) }));
    parts.push(h("details", { class: "qs" }, h("summary", { text: t("questions") }),
      h("dl", {}, c.questions.flatMap(([q, a]) => [h("dt", { text: L(q) }), h("dd", { text: L(a) })]),
        c.publisher ? [h("dt", { text: t("publisher") }), h("dd", { text: c.publisher })] : [],
        c.sha256 ? [h("dt", { text: t("fingerprint") }), h("dd", { class: "mono", text: c.sha256 })] : [])));
    if (c.script) parts.push(h("details", { class: "qs" }, h("summary", { text: t("seeScript") }), h("pre", { class: "log", text: c.script })));
  }
  parts.push(h("h3", { class: "ways", text: t("ways") }));
  parts.push(s.routes.length ? h("div", { class: "routes" }, s.routes.map((r) => routeCard(s.id, r))) : h("p", { class: "muted", text: t("noWays") }));
  body.replaceChildren(...parts);
  if (!$("detail").open) $("detail").showModal();
}

function routeCard(sid, r) {
  const off = !!r.why;
  const level = DANGER && r.level === "best" ? "good" : r.level;   // nothing is «recommended» in a dangerous file
  return h("div", { class: "route lvl-" + level + (off ? " off" : "") },
    h("div", { class: "route-main" },
      h("div", {}, h("b", { text: L(r.title) }), h("span", { class: "lvl", text: off ? t("unavailable") : t(level) }),
        h("p", { text: L(r.note) }), off ? h("p", { class: "why", text: L(r.why) }) : null),
      off ? null : h("button", { class: "btn " + (level === "best" ? "primary" : ""), onclick: (e) => once(e.currentTarget, () => install(sid, r.id, DANGER)), text: t(r.run ? "runIt" : "install") })),
    r.commands?.length ? h("details", { class: "cmds" }, h("summary", { text: t("commands") }),
      h("ol", {}, r.commands.map((x) => h("li", {}, h("span", { text: L(x.title) }), x.command ? h("code", { text: x.command }) : null)))) : null);
}

/* 7-Zip only opens a file in its box: once it is allowed, the card is read again. */
async function turnBoxOn(sid, item) {
  const j = await api("POST", "/api/box");
  $("detail").close();
  const mine = turn("detail");
  j.after = () => api("GET", "/api/subject/" + sid).then((s) => mine() && showSubject(s, item)).catch(oops);
  follow(j);
}

async function install(sid, rid, danger = false) {
  if (danger && !confirm(t("sureDanger"))) return;
  const j = await api("POST", "/api/install", { subject: sid, route: rid, confirmed: danger });
  $("detail").close();
  follow(j);
}

/* ------------------------------------------------------------------ files */
/* Omninstall's own window opens the file chooser itself, on top of it; in a browser the system is asked for one. */
const OWN_PICK = window.webkit?.messageHandlers?.pick;
async function askFile() {
  if (!OWN_PICK) return api("POST", "/api/pick");
  const path = await new Promise((ok) => { window.picked = ok; OWN_PICK.postMessage(""); });
  return path ? api("POST", "/api/open", { path }) : { cancelled: true };
}

let PICKING = false;
async function pickFile() {
  if (PICKING) return;   // its window is already open
  PICKING = true;
  try {
    const s = await askFile();
    if (s.browser) $("file").click();   // no system file chooser: the window's own one
    else if (!s.cancelled) showFile(s);
  } catch (e) { oops(e); } finally { PICKING = false; }
}

async function useFile(f) {
  try {
    const local = await api("POST", "/api/local", { name: f.name, size: f.size });
    if (local.id) return showFile(local);
  } catch (e) { /* fall back to copying it */ }
  const own = !current;   // a running job keeps its panel
  if (own) showJobLike(t("uploading")); else toast(t("uploading"));
  const end = () => { if (!current && $("job-close").hidden) $("job").hidden = true; };   // not the result of a job that ended meanwhile
  const x = new XMLHttpRequest();
  x.open("PUT", "/api/upload?name=" + encodeURIComponent(f.name));
  x.setRequestHeader("X-Omninstall-Token", TOKEN);
  x.setRequestHeader("X-Omninstall-Lang", LANG);
  x.upload.onprogress = (e) => own && !current && e.lengthComputable && ($("job-bar").style.width = (100 * e.loaded / e.total).toFixed(1) + "%");
  x.onload = () => {
    end();
    let d = {};
    try { d = JSON.parse(x.responseText); } catch { /* shown below */ }
    if (d.id) showFile(d); else toast(L(d.error) || t("copyFail"), true);
  };
  x.onerror = () => { end(); toast(t("copyFail"), true); };
  x.send(f);
}

function showJobLike(title) {
  $("job").hidden = false;
  $("job").className = "job";
  $("job-log").hidden = true;
  $("job-name").textContent = title;
  $("job-steps").replaceChildren();
  $("job-detail").textContent = "";
  $("job-bar").style.width = "0";
  $("job-cancel").hidden = true;
  $("job-close").hidden = true;
  $("job-result").hidden = true;
}

/* ------------------------------------------------------------------ jobs */
let current = null;
const WAITING = [];   // asked for while another one runs: each gets the panel when its turn comes
function drawQueue() {
  $("job-queue").replaceChildren(...WAITING.map((w) => h("li", {}, h("span", { text: "⏳ " + L(w.title) }),
    h("button", { class: "pill danger", "aria-label": `${t("cancel")}: ${L(w.title)}`, text: t("cancel"), onclick: (e) => once(e.currentTarget, async () => {
      await api("POST", `/api/jobs/${w.id}/cancel`);
      const i = WAITING.indexOf(w);
      if (i >= 0) WAITING.splice(i, 1);
      drawQueue();
    }) }))));
}

function follow(j) {
  if (current) {
    if (current.id !== j.id && !WAITING.some((w) => w.id === j.id)) { WAITING.push(j); drawQueue(); toast(t("busy")); }
    return;
  }
  current = { id: j.id, from: 0, fails: 0, after: j.after };
  $("job").hidden = false;
  $("job").className = "job";
  $("job-log").textContent = "";
  $("job-log").hidden = !PRO;
  $("job-result").hidden = true;
  $("job-cancel").hidden = false;
  $("job-close").hidden = true;
  $("job-name").textContent = L(j.title);
  if (j.ahead) toast(t("busy"));
  poll();
}

async function poll() {
  if (!current) return;
  const id = current.id;
  let j;
  try { j = await api("GET", `/api/jobs/${id}?from=${current.from}`); } catch (e) {
    if (current && ++current.fails < 20) return setTimeout(poll, 1500);   // half a minute without an answer: say so
    WAITING.length = 0;
    drawQueue();
    return current && finish({ state: "failed", error: e.message });
  }
  if (!current || current.id !== id) return;
  current.fails = 0;
  current.from = j.next;
  const log = $("job-log");
  if (j.lines.length) {
    const stick = log.scrollTop + log.clientHeight >= log.scrollHeight - 30;
    log.append(j.lines.join("\n") + "\n");
    if (log.textContent.length > 400000) log.textContent = log.textContent.slice(-300000);
    if (stick) log.scrollTop = log.scrollHeight;
  }
  $("job-steps").replaceChildren(...j.steps.map((s, i) => h("li", { class: i < j.index || j.state === "done" ? "ok" : i === j.index && j.state === "running" ? "now" : i === j.index && j.state === "failed" ? "bad" : "", text: L(s) })));
  $("job-detail").textContent = j.detail || (j.ahead ? t("busy") : "");
  $("job-bar").style.width = j.fraction == null ? "" : (100 * j.fraction).toFixed(1) + "%";
  $("job-bar").classList.toggle("indeterminate", j.fraction == null && j.state === "running");
  if (j.state === "queued" || j.state === "running") { setTimeout(poll, 700); return; }
  finish(j);
}

/* A Windows file that Wine could not open, or not well: the same file in a real Windows, or what this PC lacks for that. */
function realWindows(alt, failed) {
  if (alt.why) return failed ? h("p", { class: "why", text: t("realWin") + ": " + L(alt.why) }) : null;
  return h("button", { class: failed ? "btn primary" : "btn", text: t(failed ? "realOpen" : "realBetter"),
    onclick: (e) => (!alt.new || confirm(t("realAsk"))) && once(e.currentTarget, () => install(alt.subject, alt.route, alt.danger)) });
}

/* What there is, in place of what was. replaceChildren() alone writes a null as the word «null». */
const fill = (el, ...parts) => el.replaceChildren(...parts.filter(Boolean));

function finish(j) {
  const after = current?.after;
  current = null;
  $("job").classList.add(j.state);
  $("job-cancel").hidden = true;
  $("job-close").hidden = false;
  $("job-bar").classList.remove("indeterminate");
  const res = $("job-result");
  res.hidden = false;
  if (j.state === "done") {
    fill(res, h("b", { text: "✅ " + t("done") + " " }), h("span", { text: L(j.result?.message) || "" }),
      j.result?.app ? h("button", { class: "btn primary", onclick: (e) => openApp(e.currentTarget, j.result.app), text: t("open") }) : null, j.alt ? realWindows(j.alt, false) : null);
  } else {
    fill(res, h("b", { text: (j.state === "cancelled" ? "⏹ " + t("cancelled") : "✗ " + t("failed")) + " " }), h("span", { text: L(j.error) || "" }), j.alt ? realWindows(j.alt, true) : null,
      j.state === "failed" ? h("a", { class: "report", href: $("report-btn").href, target: "_blank", rel: "noopener noreferrer", title: t("reportTip"), text: "🐞 " + t("report") }) : null);
    $("job-log").hidden = false;
  }
  if (after && j.state === "done") after();
  if ($("v-apps").classList.contains("on")) loadApps();
  if ($("v-remove").classList.contains("on")) loadRemove(true);
  if ($("v-updates").classList.contains("on")) loadUpdates();
  if ($("v-drivers").classList.contains("on")) loadDrivers();
  if ($("v-clean").classList.contains("on")) loadClean();
  if (j.state === "done") recheck();
  if (WAITING.length) {
    toast((j.state === "done" ? "✅ " : "✗ ") + $("job-name").textContent + (j.state === "done" ? "" : ": " + (L(j.error) || t(j.state))), j.state !== "done");
    follow(WAITING.shift());
    drawQueue();
  }
}

/* ------------------------------------------------------------------ the manual */
/* How each line of `gd` starts says what it is: «# » a heading, «1. » a step, «- » a point, «💡 » or «⚠️ » a box, «? term → meaning» and «$ command → meaning».
   {key} is a text of this window and {@view} the button of a screen: the manual always calls things what the window calls them. */
const word = (k) => k.split(".").reduce((o, x) => o[x], { ...S.en, ...S[LANG] });
const plain = (s) => s.replace(/\{@?([\w.]+)\}/g, (_, k) => word(k));
const fold = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const tabTo = (view, cls) => h("button", { class: cls, onclick: () => go(view) }, document.querySelector(`#tabs [data-go=${view}] span`).textContent + " " + t(view));
const inline = (s) => s.split(/(\{@?[\w.]+\})/).map((x) => (/^\{@/.test(x) ? tabTo(x.slice(2, -1), "key to") : /^\{\w/.test(x) ? h("b", { class: "key", text: word(x.slice(1, -1)) }) : x));

function lesson(lines) {
  const out = [];
  let list = null, was = "";
  for (const line of lines) {
    const [, mark = "", text] = line.match(/^(?:(#|\?|\$|-|\d+\.) )?(.*)$/);
    const kind = /\d/.test(mark) ? "ol" : { "-": "ul", "?": "dl", $: "dl" }[mark];
    if (!kind) out.push(mark ? h("h4", {}, inline(text)) : h("p", { class: /^💡/.test(text) ? "tip" : /^⚠/.test(text) ? "tip care" : null }, inline(text)));
    else {
      if (kind !== was) out.push(list = h(kind, { class: mark === "$" ? "cmdlist" : null, start: kind === "ol" ? parseInt(mark) : null }));
      if (kind !== "dl") list.append(h("li", {}, inline(text)));
      else {
        const at = text.indexOf(" → "), term = text.slice(0, at);
        list.append(h("dt", {}, mark === "$" ? h("code", { text: term }) : inline(term)), h("dd", {}, inline(text.slice(at + 3))));
      }
    }
    was = kind;
  }
  return out;
}

/* The window in small, with the numbers that its chapter explains. */
const windowMap = () => h("div", { class: "map", "aria-hidden": "true" },
  ["⬇ Omninstall", "🔍", "❤️ 🐞 🌐 ◐", [...document.querySelectorAll("#tabs [data-go] > span:first-child")].map((e) => e.textContent).join(" "), "", "○ ● ✓"].map((x, i) => h("div", {}, h("b", { text: i + 1 }), x)));

function openLesson(id) {
  const d = $("gd-" + id);
  d.open = true;
  d.scrollIntoView({ block: "start" });
  d.firstChild.focus({ preventScroll: true });
}

function drawGuide() {
  const was = new Map([...document.querySelectorAll("#guide details")].map((d) => [d.id, d.open]));   // changing the language closes nothing
  const all = Object.entries(t("gd")), ids = all.filter(([, x]) => x[1]).map(([id]) => id);
  $("guide").replaceChildren(...all.map(([id, [title, ...lines]]) => {
    if (!lines.length) return h("h3", { class: "section-title", text: title });
    const next = ids[ids.indexOf(id) + 1], d = h("details", { class: "qs", id: "gd-" + id, open: was.get("gd-" + id) ?? id === ids[0] }, h("summary", { text: plain(title) }),
      id === "window" ? windowMap() : null, lesson(lines),
      h("div", { class: "turn" }, $("v-" + id) ? tabTo(id, "btn small") : null, next ? h("button", { class: "btn small primary", onclick: () => openLesson(next) }, `${t("gdNext")}: ${plain(S[LANG].gd?.[next][0] ?? S.en.gd[next][0])} ↓`) : null));
    d.words = fold(plain([title, ...lines].join(" ")));
    return d;
  }), h("p", { class: "empty", id: "gd-none", hidden: true, text: t("rmNone") }));
  if ($("gd-find").value.trim()) findLesson();
}

function findLesson() {
  const q = fold($("gd-find").value).split(/\s+/).filter(Boolean), all = [...document.querySelectorAll("#guide details")];
  all.forEach((d, i) => { const hit = q.every((w) => d.words.includes(w)); d.hidden = !hit; d.open = q.length ? hit : !i; });
  document.querySelectorAll("#guide > h3").forEach((x) => (x.hidden = q.length > 0));
  $("gd-none").hidden = all.some((d) => !d.hidden);
}

/* ------------------------------------------------------------------ my apps */
async function loadApps() {
  if (!$("apps-grid").childElementCount) ghosts($("apps-grid"));
  const mine = turn("apps");
  try { await twice("/api/apps", (d) => mine() && drawApps(d)); } catch (e) { if (mine()) $("apps-grid").replaceChildren(h("p", { class: "warn empty", text: e.message })); }
}

function drawApps(d) {
  $("office-banner").hidden = !d.office_found;
  const grid = $("apps-grid");
  if (!d.apps.length) return grid.replaceChildren(h("p", { class: "empty", text: t("noApps") }));
  grid.replaceChildren(...d.apps.map((a) => {
    const comp = a.components ? h("select", { class: "pill", onchange: (e) => { const k = e.target.value; e.target.value = ""; if (k) api("POST", "/api/apps/component", { id: a.id, key: k }).then(follow).catch((er) => toast(er.message, true)); } },
      h("option", { value: "", text: t("improve") }), Object.entries(d.components).map(([k, v]) => h("option", { value: k, text: L(v[0]) }))) : null;
    const progs = (a.programs || []).length > 1 ? h("div", { class: "progs" }, a.programs.map((p, i) => h("button", { class: "pill", onclick: (e) => openApp(e.currentTarget, a.id, i), text: p.name }))) : null;
    return h("div", { class: "card app" },
      icon(a.icon_data, EMOJI[a.kind] || "📦"),
      h("div", { class: "card-body" }, h("b", { text: a.name }), h("p", { text: [t("kind")[a.kind] || a.kind, L(a.version), a.date].filter(Boolean).join(" · ") }),
        a.description ? h("p", { class: "muted desc2", text: L(a.description) }) : null, progs,
        h("div", { class: "row" }, a.can_open && !progs ? h("button", { class: "btn primary small", onclick: (e) => openApp(e.currentTarget, a.id), text: t("open") }) : null, comp,
          h("button", { class: "btn small ghostbtn", onclick: () => removeApp(a), text: t("remove") }))));
  }));
}

const openApp = (btn, id, program) => once(btn, () => api("POST", "/api/apps/open", { id, program: program || 0 }));

function removeApp(a) { openUninstall("omninstall:" + a.id); }

/* ------------------------------------------------------------------ uninstaller: two lists, a preview, leftovers to the Trash */
const EMOJI = { windows: "🪟", office: "📎", adopted: "📎", android: "🤖", waydroid: "📱", vm: "🖥️", mac: "🍎", lunaria: "🎮", flatpak: "📦", native: "🐧", pkg: "🐧",
  font: "🔤", pipx: "🐍", web: "🌐", machine: "💿", dos: "👾", snap: "📦", wine: "🍷", steam: "🎮", menu: "🧩", appimage: "📦", portable: "📦" };
let INV = null;

async function loadRemove(fresh) {
  if (!fresh && INV) drawRemove();
  else {
    $("rm-omninstall").replaceChildren(h("p", { class: "empty", text: t("working") }));
    $("rm-pc").replaceChildren();
    $("rm-omninstall-n").textContent = $("rm-pc-n").textContent = "…";
  }
  const mine = turn("remove");
  try {
    const inv = await api("GET", "/api/inventory" + (fresh ? "?fresh=1" : ""));
    if (!mine()) return;   // an older answer would bring back what was just removed
    INV = inv;
    drawRemove();
  } catch (e) {
    if (!mine()) return;
    $("rm-omninstall-n").textContent = $("rm-pc-n").textContent = "?";
    $("rm-omninstall").replaceChildren(h("p", { class: "warn empty", text: e.message }));
  }
}

function drawRemove() {
  if (!INV) return;
  const q = $("rm-filter").value.trim().toLowerCase();
  const by = $("rm-sort").value;
  for (const g of ["omninstall", "pc"]) {
    const list = INV[g].filter((x) => !q || [x.name, L(x.description), L(x.source), (x.programs || []).join(" "), x.id].join(" ").toLowerCase().includes(q))
      .sort((a, b) => (by === "size" ? b.bytes - a.bytes : String(a.name).localeCompare(String(b.name))));
    $("rm-" + g + "-n").textContent = list.length;
    $("rm-" + g).replaceChildren(...(list.length ? list.map(rmRow) : [h("p", { class: "empty", text: g === "omninstall" && !q ? t("noApps") : t("rmNone") })]));
  }
}

function rmRow(x) {
  return h("div", { class: "rm-row" },
    icon(x.icon, EMOJI[x.kind] || "📦"),
    h("div", { class: "rm-body" },
      h("b", { text: x.name }),
      h("small", { text: [L(x.version), L(x.source), x.size].filter(Boolean).join(" · ") }),
      h("p", { text: L(x.description) }),
      (x.programs || []).length > 1 && !L(x.description).includes(x.programs[0]) ? h("small", { text: x.programs.join(" · ") }) : null,
      h("code", { class: "pro-only", text: x.id })),
    h("div", { class: "rm-act" }, x.kept || x.system ? h("span", { class: "tag", text: t(x.kept ? "keptTag" : "sysLocked") }) : null,
      h("button", { class: "btn small ghostbtn", onclick: () => openUninstall(x.id), text: t("remove") })));
}

async function openUninstall(id) {
  const body = $("un-body");
  const mine = turn("unsheet");
  $("unsheet").setAttribute("aria-label", t("remove"));
  body.replaceChildren(h("p", { class: "muted", text: t("checking") }));
  if (!$("unsheet").open) $("unsheet").showModal();
  let v;
  try { v = await api("POST", "/api/uninstall/preview", { id }); } catch (e) { return mine() && body.replaceChildren(h("p", { class: "warn", text: e.message })); }
  if (!mine()) return;
  const x = v.item;
  $("unsheet").setAttribute("aria-label", `${t("remove")} ${x.name}`);
  const parts = [h("div", { class: "d-head" }, icon(x.icon, EMOJI[x.kind] || "📦", "ico big"),
    h("div", {}, h("h2", { text: `${t("remove")} ${x.name}` }), h("p", { class: "muted", text: [L(x.version), L(x.source), x.size].filter(Boolean).join(" · ") }),
      h("p", { class: "desc", text: L(x.description) })))];
  if (v.blocked) { body.replaceChildren(...parts, h("p", { class: "warn danger", text: "⛔ " + L(v.blocked) })); return; }
  parts.push(h("h3", { class: "section-title", text: t("unGoes") }));
  if (L(v.warn)) parts.push(h("p", { class: "warn", text: "⚠ " + L(v.warn) }));
  parts.push(h("ul", { class: "plain-list" }, v.goes.map((n) => h("li", { text: n }))));
  if (v.removes.length > 1) parts.push(h("p", { class: "warn", text: "⚠ " + t("unAlso") }));
  if (v.extra.length) parts.push(h("div", { class: "checks" }, h("label", { class: "check" }, h("input", { type: "checkbox", id: "un-orphans" }),
    h("span", {}, h("b", { text: t("unOrphans") }), h("small", { text: v.extra.join(", ") })))));
  parts.push(h("h3", { class: "section-title", text: `${t("unLeft")} (${v.leftovers.length}${v.leftovers.length ? " · " + v.total : ""})` }));
  parts.push(v.leftovers.length ? h("div", { class: "checks", id: "un-left" }, v.leftovers.map((l) => h("label", { class: "check" },
    h("input", { type: "checkbox", value: l.key, checked: l.checked }),
    h("span", {}, h("b", { text: l.path }), h("small", { text: [t("lk")[l.kind] || l.kind, l.size, l.shared && t("unShared"), l.root && t("unRoot"), ...(l.links || [])].filter(Boolean).join(" · ") })))))
    : h("p", { class: "muted", text: t("unNoLeft") }));
  if (v.leftovers.length) parts.push(h("p", { class: "muted", text: t("unLeftNote") }));
  if (v.commands.length) parts.push(h("details", { class: "cmds pro-only" }, h("summary", { text: t("commands") }), h("ol", {}, v.commands.map((c) => h("li", {}, h("code", { text: c }))))));
  parts.push(h("div", { class: "don-actions" }, h("button", { class: "btn primary", onclick: (e) => once(e.currentTarget, () => runUninstall(v)), text: t("remove") }),
    h("button", { class: "btn", onclick: () => $("unsheet").close(), text: t("cancel") })));
  body.replaceChildren(...parts);
}

async function runUninstall(v) {   // v: the preview its own sheet was drawn from
  if (v.confirm && !confirm(v.item.kept || v.item.office ? `${t("unKept")}\n\n${v.item.name}` : v.lost ? `${v.item.name}\n\n${L(v.lost)}` : t("unSure") + "\n\n" + v.removes.join(", "))) return;
  const leftovers = [...document.querySelectorAll("#un-left input:checked")].map((i) => i.value);
  const j = await api("POST", "/api/uninstall/run", { token: v.token, leftovers, orphans: !!$("un-orphans")?.checked, confirmed: v.confirm });
  $("unsheet").close();
  follow(j);
}

/* ------------------------------------------------------------------ updates and cleaning */
let UPD = null;
async function loadUpdates() {
  const mine = turn("updates");
  $("upd-stats").replaceChildren(h("p", { class: "empty", text: t("working") }));
  $("upd-list").replaceChildren();
  try {
    const d = await api("GET", "/api/updates");
    if (!mine()) return;
    UPD = d;
    $("upd-badge").hidden = !d.total;
    $("upd-badge").textContent = d.total;
    $("upd-run").textContent = t($("upd-run").dataset.t = d.total || d.unknown ? "updAll" : "updLook");
    $("upd-stats").replaceChildren(stat(d.unknown ? "?" : d.system.length, `${t("system")} (${d.manager})`), stat(d.flatpak.length, t("flatpak")), ...(d.snap.length ? [stat(d.snap.length, "Snap")] : []), ...(d.apps.length ? [stat(d.apps.length, t("updApps"))] : []), stat(d.total, "Total"));
    $("upd-list").replaceChildren(...(d.unknown ? [h("li", { class: "empty", text: t("unkUpd") })] : d.total ? [] : [h("li", { class: "empty", text: t("noUpd") })]),
      ...d.apps.map((a) => h("li", { class: "upd-app" }, h("b", { text: a.name }), h("span", { text: [a.old, a.new].filter(Boolean).join(" → ") }),
        h("button", { class: "btn small", onclick: (e) => once(e.currentTarget, () => renew(a.id)), text: t("updOne") }))),
      ...[...d.system, ...d.flatpak, ...d.snap].map((n) => h("li", { text: n })));
  } catch (e) { if (mine()) $("upd-stats").replaceChildren(h("p", { class: "warn empty", text: e.message })); }
}

/* One job for each app: if one fails, the others go on. The system asks for the password only when it has something to do. */
async function updateAll() {
  const d = UPD || await api("GET", "/api/updates");
  if (!d.apps.length || d.unknown || d.total > d.apps.length) follow(await api("POST", "/api/updates"));
  for (const a of d.apps) await renew(a.id);
}

async function renew(app) {
  try { follow(await api("POST", "/api/updates", { app })); } catch (e) { oops(e); }
}

const stat = (n, label) => h("div", { class: "stat" }, h("b", { text: n }), h("span", { text: label }));

/* ------------------------------------------------------------------ drivers */
const KIND_ICON = { gpu: "🖥️", wifi: "📶", net: "🔗", bluetooth: "🔷", audio: "🔊", camera: "📷", disk: "💽", input: "⌨️", reader: "💳", printer: "🖨️", npu: "🧠", usb: "🔌", other: "❔", board: "🧩" };
const PIECE_ICON = { kernel: "🐧", nvidia: "🖥️", modules: "🧱", mesa: "🎨", firmware: "💾", microcode: "🧠" };
const TONE = { ok: "ok", missing: "bad", firmware: "bad", update: "new", better: "new", restart: "new", blocked: "new" };
let DRV = null;

async function loadDrivers() {
  const mine = turn("drivers");
  if (!DRV) $("drv-list").replaceChildren(h("p", { class: "empty", text: t("working") }));
  try { await twice("/api/drivers", (d) => { if (mine()) { DRV = d; drawDrivers(); } }); } catch (e) { if (mine()) $("drv-list").replaceChildren(h("p", { class: "warn empty", text: e.message })); }
}

const drvRun = (e, data, ask) => {   // what changes the PC is asked first, with its name
  if (ask && !confirm(ask)) return;
  once(e.currentTarget, async () => follow(await api("POST", "/api/drivers", { ...data, confirmed: !!ask })));
};

function drvBadge(d) {
  const n = d.summary.updates + d.summary.missing + d.summary.better;
  $("drv-badge").hidden = !n;
  $("drv-badge").textContent = n;
}

function drvRow(ico, name, sub, x, ...buttons) {
  return h("div", { class: `rm-row drv ${TONE[x.status] === "bad" ? "bad" : ""}` }, icon(null, ico),
    h("div", { class: "rm-body" }, h("b", { text: name }), h("small", { text: sub.filter(Boolean).join(" · ") }), (x.notes || []).map((n) => h("p", { text: L(n) })),
      x.help ? h("p", {}, h("a", { href: x.help, target: "_blank", rel: "noopener noreferrer", text: t("drvHelp") })) : null),
    h("div", { class: "rm-act" }, h("span", { class: "tag " + (TONE[x.status] || ""), text: L(x.state) }), buttons));
}

function drawDrivers() {
  const d = DRV, s = d.summary;
  drvBadge(d);
  $("drv-stats").replaceChildren(stat(s.devices, t("drvN")), stat(s.missing, t("drvMissing")), stat(d.ready ? (d.system.fresh ? s.updates : "?") : "…", t("drvNew")));
  $("drv-notes").replaceChildren(...[s.restart ? "↻ " + t("drvRestart") : "", d.ready && !d.system.fresh ? t("drvStale") : "", ...d.notes.map(L)].filter(Boolean).map((text) => h("p", { class: "warn", text })));
  const up = d.pieces.filter((p) => p.status === "update");
  $("drv-run").disabled = !up.length;
  $("drv-list").replaceChildren(...d.devices.map((x) => {
    const from = { kernel: t("drvKernel"), hand: t("drvHand") };
    const row = drvRow(KIND_ICON[x.kind], x.name, [L(x.type), x.name.includes(x.vendor) ? "" : x.vendor, ...x.drivers.map((y) => `${y.name} ${y.from === "kernel" ? "" : y.version} (${y.package || from[y.from]})`.replace("  ", " "))], x,
      x.options.filter((o) => o.best || (x.status === "missing" && !o.builtin)).map((o) =>
        h("button", { class: "btn small primary", onclick: (e) => drvRun(e, { action: "install", device: x.id, package: o.package }, `${t("install")}: ${o.package}\n\n${t("drvSure")}`), text: t("install") })));
    if (x.kind === "board") row.classList.add("pro-only");
    return row;
  }));
  $("drv-pieces").replaceChildren(...d.pieces.map((p) => drvRow(PIECE_ICON[p.id], L(p.name), [p.new ? `${p.version} → ${p.new}` : p.version, p.devices.length ? `${t("drvUses")} ${p.devices.length}` : ""], p,
    p.status === "update" && !d.whole ? h("button", { class: "btn small primary", onclick: (e) => drvRun(e, { action: "update", ids: [p.id] }, drvAsk([p])), text: t("drvUpdate") }) : null)),
    ...(d.firmware || []).map((f) => drvRow("💾", f.name, [t("drvFw"), f.vendor, f.new ? `${f.version} → ${f.new}` : f.version, f.about], f,
      f.status === "update" ? h("button", { class: "btn small primary", onclick: (e) => drvRun(e, { action: "firmware", ids: [f.id] }, `${f.name}: ${f.version} → ${f.new}\n\n${t("drvFwSure")}`), text: t("drvUpdate") }) : null)));
  $("drv-notify").checked = d.notify;
}
const drvAsk = (list) => list.map((p) => `${L(p.name)}: ${p.version} → ${p.new}`).join("\n") + "\n\n" + t(DRV.whole ? "drvWhole" : "drvSure");

const UNTICKED = new Set();   // what the user took the tick off stays off when the list is read again
async function loadClean() {
  const mine = turn("clean");
  $("clean-list").replaceChildren(h("p", { class: "empty", text: t("working") }));
  $("left-list").replaceChildren();
  $("left-title").hidden = true;
  $("clean-run").disabled = true;
  let d;
  try { d = await api("GET", "/api/clean"); } catch (e) { return mine() && $("clean-list").replaceChildren(h("p", { class: "warn empty", text: e.message })); }
  if (!mine()) return;
  $("clean-list").replaceChildren(...(d.items.length ? d.items.map((i) => h("label", { class: "check" }, h("input", { type: "checkbox", value: i.id, checked: !UNTICKED.has(i.id), "data-kind": "id" }),
    h("span", {}, h("b", { text: L(i.title) }), h("small", { text: L(i.detail) })), i.root ? h("em", { text: "🔑" }) : null)) : [h("p", { class: "muted", text: t("noClean") })]));
  $("left-title").hidden = !d.leftovers.length;
  $("left-list").replaceChildren(...d.leftovers.map((x) => h("label", { class: "check" }, h("input", { type: "checkbox", value: x.path, "data-kind": "path" }),
    h("span", {}, h("b", { text: x.name }), h("small", { text: x.size })))));
  ticked();
}
const ticked = () => ($("clean-run").disabled = !document.querySelector("#v-clean .check input:checked"));   // nothing ticked: nothing to press

/* ------------------------------------------------------------------ diagnosis */
let DIAG = "";   // the last one looked up
async function diagnose(name) {
  const out = $("diag-out");
  if (!name.trim()) return $("diag").focus();
  const mine = turn("diagnose");
  DIAG = name;
  out.replaceChildren(h("p", { class: "empty", text: t("working") }));
  try {
    const d = await api("POST", "/api/diagnose", { name });
    if (!mine()) return;
    if (!d.found) return out.replaceChildren(h("p", { class: "warn empty", text: d.error ? L(d.error) : t("notFound") }));
    const rows = [[t("origin"), L(d.origin)], [t("updatedBy"), L(d.updates)], [t("version"), d.version], [t("path"), d.real || d.path], [t("data"), d.data.join("\n")]].filter((r) => r[1]);
    out.replaceChildren(h("div", { class: "diag" }, h("h3", { text: d.query }), h("dl", {}, rows.flatMap(([a, b]) => [h("dt", { text: a }), h("dd", { text: b })])),
      d.remove_cmd ? h("p", { class: "pro-only mono", text: d.remove_cmd }) : null,
      d.remove ? h("button", { class: "btn ghostbtn", onclick: () => {
        openUninstall(d.remove.kind === "omninstall" ? "omninstall:" + d.remove.id : d.remove.kind === "native" ? "pkg:" + d.remove.pkg : d.remove.kind + ":" + d.remove.ref);
      }, text: t("removeIt") }) : null));
  } catch (e) { if (mine()) out.replaceChildren(h("p", { class: "warn empty", text: e.message })); }
}

/* ------------------------------------------------------------------ start */
// --------------------------------------------------------------------------- donations
let DONATE = { url: "", hidden: false, due: false };   // hidden: «do not show again» is ticked; due: …but a month ago
let BUSY = false, DEAF = 0;   // BUSY: something was already touched; DEAF: until when a click was meant for what was under it
["pointerdown", "keydown", "drop"].forEach((k) => addEventListener(k, () => { BUSY = true; }, { capture: true, once: true }));

function donateByItself() {
  if (BUSY || current || document.querySelector("dialog[open]")) return;   // never on top of what is being read or done
  DEAF = performance.now() + 1000;
  showDonate(false);
}

function showDonate(all) {   // all: asked for with the button, so every way to give is in sight
  $("donate-never").checked = DONATE.hidden;
  $("donate-paypal").hidden = !DONATE.url;
  if (DONATE.url) $("donate-go").href = DONATE.url;
  $("donate-more").open = all || !DONATE.url;
  if (!$("donate").open) $("donate").showModal();
  $("donate").scrollTop = 0;
}

function donateClosed() {
  const never = $("donate-never").checked;
  if (never === DONATE.hidden && !(never && DONATE.due)) return;   // closed with the tick on after a month: another month
  DONATE.hidden = never;
  DONATE.due = !never;
  api("POST", "/api/settings", { donate_hidden: never }).catch((e) => toast(e.message, true));
}

function copyWallet(ev) {
  const code = ev.target.closest("[data-copy]")?.parentNode.querySelector("code");
  if (!code) return;
  getSelection().selectAllChildren(code);   // whatever happens next, Ctrl+C copies it
  (navigator.clipboard ? navigator.clipboard.writeText(code.textContent) : Promise.reject()).then(() => toast(t("copied")), () => toast(t("copyHand")));
}

async function start() {
  const p = new URLSearchParams(location.hash.slice(1));
  if (p.get("k")) {
    try {
      const r = await fetch("/api/hello", { method: "POST", headers: { "X-Omninstall-Ticket": p.get("k") } });
      const d = await r.json();
      if (d.token) { TOKEN = d.token; SESSION.set("token", TOKEN); }
    } catch { /* locked below */ }
  }
  history.replaceState(null, "", "/");
  $("lang").replaceChildren(...Object.entries(LANGS).map(([value, text]) => h("option", { value, text, lang: value })));
  await speak(FIRST);
  if (!TOKEN) return lock();
  $("app").hidden = false;
  wire();
  ghosts($("home-picks"));
  try {
    const i = await api("GET", "/api/info");
    $("sys").textContent = `${i.distro} · ${i.arch}`;
    $("ver").textContent = i.version;
    $("sys").title = `${i.manager} · ${i.session} · ${i.ram} GB · ${i.free}`;
    if (!KEPT.get("lang")) await speak(i.lang);
    DONATE = { url: i.donate || "", hidden: !!i.donate_hidden, due: !!i.donate_due };
    if (DONATE.due && !["s", "q", "e", "r"].some((k) => p.get(k))) setTimeout(donateByItself, 1200);
  } catch (e) { toast(e.message, true); }
  loadPicks().catch((e) => { $("home-picks").replaceChildren(h("p", { class: "warn empty", text: e.message })); });
  api("GET", "/api/updates").then((d) => { $("upd-badge").hidden = !d.total; $("upd-badge").textContent = d.total; }).catch(() => {});
  if (p.get("s")) api("GET", "/api/subject/" + p.get("s")).then(showSubject).catch((e) => toast(e.message, true));
  if (p.get("r")) openUninstall(p.get("r"));   // «Uninstall with Omninstall…» on an app of the menu
  if (p.get("e")) toast(p.get("e"), true);   // the file it was opened with could not be read
  if (p.get("q")) { $("search").value = p.get("q"); search(p.get("q")); }
  setInterval(() => api("GET", "/api/ping").catch(() => {}), 60000);
  api("GET", "/api/jobs").then((d) => { d.jobs.filter((j) => j.state === "running" || j.state === "queued").forEach(follow); }).catch(() => {});
}

/* After changing the language: what is on screen again, in the new one. */
function repaint() {
  loadPicks().catch(oops);
  api("GET", "/api/jobs").then((d) => { WAITING.forEach((w) => { w.title = d.jobs.find((j) => j.id === w.id)?.title ?? w.title; }); drawQueue(); }).catch(() => {});
  INV = DRV = null;   // read again: what the server says comes in one language at a time
  if (DIAG) diagnose(DIAG);
  if (VIEW === "store") return lastQuery ? search(lastQuery, OS) : showStore(OS, CAT);
  $("store-grid").replaceChildren();   // drawn again when its tab is opened
  if (VIEW !== "diagnose") go(VIEW);
}

/* Only the dark area around a sheet closes it, not its own margin. */
function outside(d, e) {
  const r = d.getBoundingClientRect();
  return e.target === d && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom);
}

function wire() {
  $("donate-btn").addEventListener("click", () => showDonate(true));
  $("donate-close").addEventListener("click", () => $("donate").close());
  $("donate-later").addEventListener("click", () => $("donate").close());
  $("donate-go").addEventListener("click", () => setTimeout(() => $("donate").close(), 300));
  $("donate-more").addEventListener("click", copyWallet);
  $("donate").addEventListener("close", donateClosed);
  $("donate").addEventListener("click", (e) => { if (performance.now() < DEAF) { e.preventDefault(); e.stopPropagation(); } }, true);
  document.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => go(b.dataset.go)));
  $("search-form").addEventListener("submit", (e) => { e.preventDefault(); search($("search").value); });
  $("lang").addEventListener("change", async (e) => { if (await speak(e.target.value)) { KEPT.set("lang", LANG); repaint(); } });
  $("pro").addEventListener("click", () => { PRO = !PRO; KEPT.set("pro", PRO ? "1" : "0"); paint(); $("job-log").hidden = !PRO && !$("job").classList.contains("failed"); });
  $("theme").addEventListener("click", () => { const n = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = n; KEPT.set("theme", n); });
  const drop = $("drop");
  drop.addEventListener("click", pickFile);
  drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pickFile(); } });
  $("file").addEventListener("change", (e) => { const f = e.target.files[0]; if (f) useFile(f); e.target.value = ""; });
  ["dragenter", "dragover"].forEach((ev) => document.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => document.addEventListener(ev, (e) => { e.preventDefault(); if (ev === "drop" || !e.relatedTarget) drop.classList.remove("over"); }));
  document.addEventListener("drop", (e) => {
    const f = e.dataTransfer.files[0];
    if (e.dataTransfer.files.length > 1) toast(t("oneFile"));
    if (f) return useFile(f);
    const text = e.dataTransfer.getData("text/uri-list") || e.dataTransfer.getData("text/plain");
    if (text) { $("search").value = text.trim(); search(text); }
  });
  $("store-more").addEventListener("click", (e) => once(e.currentTarget, moreStore));
  document.querySelectorAll(".world[data-os]").forEach((b) => b.addEventListener("click", () => { go("store", false); showStore(b.dataset.os); }));
  $("w-github").addEventListener("click", () => { $("search").focus(); toast(t("githubAsk")); });
  $("legal-btn").addEventListener("click", showLegal);
  ["detail", "unsheet", "legal"].forEach((id) => $(id).addEventListener("click", (e) => { if (e.target.hasAttribute("data-close") || outside($(id), e)) $(id).close(); }));
  $("job-cancel").addEventListener("click", () => current && api("POST", `/api/jobs/${current.id}/cancel`).catch(oops));
  $("job-close").addEventListener("click", () => ($("job").hidden = true));
  $("job-log-btn").addEventListener("click", () => ($("job-log").hidden = !$("job-log").hidden));
  $("upd-run").addEventListener("click", (e) => once(e.currentTarget, updateAll));
  $("drv-look").addEventListener("click", (e) => drvRun(e, { action: "check" }));
  $("drv-run").addEventListener("click", (e) => drvRun(e, { action: "update" }, drvAsk(DRV.pieces.filter((p) => p.status === "update"))));
  $("drv-notify").addEventListener("change", (e) => { const on = e.target.checked; api("POST", "/api/drivers", { action: "notify", on }).then(() => { if (DRV) DRV.notify = on; }, (err) => { e.target.checked = !on; toast(err.message, true); }); });
  $("v-clean").addEventListener("change", (e) => {
    if (e.target.dataset.kind === "id") UNTICKED[e.target.checked ? "delete" : "add"](e.target.value);
    ticked();
  });
  $("clean-run").addEventListener("click", (e) => {
    const ids = [...document.querySelectorAll('#clean-list input[data-kind="id"]:checked')].map((x) => x.value);
    const paths = [...document.querySelectorAll('#left-list input[data-kind="path"]:checked')].map((x) => x.value);
    once(e.currentTarget, async () => follow(await api("POST", "/api/clean", { ids, paths })));
  });
  $("adopt").addEventListener("click", (e) => once(e.currentTarget, async () => {
    const s = await api("POST", "/api/refs", { refs: ["special:office"], name: "Microsoft 365" });
    await install(s.id, "adopt");
  }));
  $("diag-form").addEventListener("submit", (e) => { e.preventDefault(); diagnose($("diag").value); });
  $("rm-filter").addEventListener("input", drawRemove);
  $("gd-find").addEventListener("input", findLesson);
  $("rm-sort").addEventListener("change", drawRemove);
  $("rm-refresh").addEventListener("click", () => loadRemove(true));
}

start();
