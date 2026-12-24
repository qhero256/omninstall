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
    home: "Inicio", store: "Tienda", apps: "Mis apps", updates: "Al día", clean: "Limpieza", diagnose: "Diagnóstico", guide: "Guía",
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
    gdText: "Todo lo que necesitas saber, en dos minutos.", gdAbout: "Código abierto y ayuda en GitHub", oneFile: "De uno en uno: abro el primero.",
    gd: [
      ["🚀 Instalar algo en 3 pasos", ["Suelta un instalador en Inicio, escribe arriba el nombre de una app o pega un enlace (GitHub, una web, F-Droid, Google Play).", "Mira su ficha: qué es, quién lo hizo, dónde se instala, cómo se actualiza y cómo se quita.", "Pulsa «Instalar» en la forma recomendada; si no necesita instalarse, el botón dice «Ejecutar» y se abre al momento. Si hace falta tu contraseña, te la pide una ventana de tu sistema: Omninstall nunca la ve."], []],
      ["🛡️ ¿Es de fiar? Lo que dice la etiqueta de la ficha", ["Verificado: viene de su autor o de su tienda y su huella o su firma coincide.", "De una tienda: lo publica una tienda conocida, como Flathub o tu distro.", "Origen sin comprobar: nadie puede asegurar quién lo hizo. Instálalo solo si lo bajaste de su web oficial.", "Peligroso: hace cosas arriesgadas. Lee los avisos en rojo; si no conoces a su autor, no lo instales."], []],
      ["🪟 Programas de Windows y Office", ["Suelta el .exe o el .msi, o escribe su nombre arriba. Cada programa va en su propio Windows (Wine), aislado de tus documentos.", "Si a un programa le falta algo (.NET, Visual C++, letras), ve a Mis apps y usa «Mejorar…».", "Vale cualquier .exe, .msi o .iso: si trae instalador, se instala; si el programa ya viene listo, se ejecuta sin más.", "Muchos programas funcionan en Wine, pero no todos. Si uno falla, un botón abre el mismo archivo en un Windows de verdad, en una ventana: pide unos 40 GB, 8 GB de memoria y tu propia licencia."], []],
      ["🤖 Apps de Android y 🍎 de Apple", ["Android: suelta el .apk o busca su nombre. Se abre como una app más de tu Linux.", "iPhone: un .ipa se instala en tu iPhone, conectado por cable. Mac: los programas de terminal funcionan; los de ventana, casi nunca."], []],
      ["💿 Probar un sistema operativo", ["Suelta su .iso o su .img: se abre en una ventana, sin tocar tu disco."], []],
      ["🗑️ Desinstalar sin dejar nada", ["En Desinstalar está todo lo que hay en tu PC, lo pusiera Omninstall o no. Antes de quitar algo ves qué se va y qué restos deja.", "Los restos van a la Papelera: si te equivocas, los recuperas; si no, vacíala."], []],
      ["🔌 Los drivers de tu PC", ["Drivers dice qué driver usa cada pieza, qué versión tiene y si falta alguno. «Buscar drivers nuevos» pregunta a tus repositorios; «Actualizar los drivers» los pone, siempre avisando antes.", "Si una versión nueva sale «retenida», alguien pidió que ese paquete no se tocara: la ficha dice cómo soltarlo."], []],
      ["🧰 Al día, Limpieza y Diagnóstico", ["Al día actualiza el sistema, Flatpak y Snap de una vez. Limpieza borra solo lo que marques. Diagnóstico te dice de dónde salió cualquier programa y cómo quitarlo."], []],
      ["🆘 Algo ha fallado", ["Pulsa «Detalles» en el panel de abajo: las últimas líneas dicen por qué. Lo que quedó a medias ya se ha deshecho.", "Prueba otra de las formas de su ficha.", "¿Sigue igual? Pulsa «🐞 Reportar un error», arriba, y copia en el mensaje esas últimas líneas."], []],
      ["❌ Quitar Omninstall del todo", ["Escribe esta orden en un terminal. Te pregunta si quieres quitar también las apps que instaló:"], [["omninstall setup --remove", ""]]],
      ["⌨️ También desde el terminal", ["Todo lo de esta ventana se puede hacer con órdenes:"], [["omninstall install COSA", "instala un archivo, un enlace, un repositorio de GitHub o un nombre"], ["omninstall search TEXTO", "busca en todas las tiendas"], ["omninstall list --all", "lo que hay instalado"], ["omninstall remove NOMBRE", "desinstala una app; sus restos, a la Papelera"], ["omninstall update", "pone el PC al día"], ["omninstall drivers", "los drivers del PC; con --update, los actualiza"], ["omninstall clean", "dice qué se puede limpiar (con --yes, lo limpia)"], ["omninstall doctor", "lo que Omninstall ve en este PC"]]]]
  },
  en: {
    locked: "Open Omninstall from its icon in the applications menu (or with the «omninstall» command).",
    drivers: "Drivers", drvText: "Which driver each part of your PC uses, whose it is and whether it is up to date. Looking changes nothing.", drvLook: "🔄 Look for new drivers", drvAll: "⚡ Update the drivers",
    drvDevices: "Your devices", drvPieces: "What keeps them up to date", drvN: "Devices", drvMissing: "Without a driver", drvNew: "To update", drvUpdate: "Update", drvUses: "devices that use it:",
    drvKernel: "comes with Linux", drvHand: "no known package", drvFw: "Firmware of the device", drvHelp: "See which driver works for others with this device", drvRestart: "Restart the PC to use what is already installed.",
    drvStale: "The list of new versions is missing or more than a week old: click «Look for new drivers».", drvSure: "It is updated from the official repositories of your Linux, and a restart will be needed. If anything goes wrong, the previous kernel usually stays in the start-up menu. Go on?",
    drvWhole: "On your Linux drivers are not updated on their own: the whole system will be updated, and a restart will be needed. Go on?", drvFwSure: "Keep the laptop plugged in and do not turn it off until it ends: a half-written firmware can break the device. Go on?",
    drvNotify: "Tell me if there are new drivers", drvNotifyText: "It looks when you turn the PC on, once a week at most. It installs nothing by itself.", drvOther: "Another PC with Windows, or a Mac?", drvOtherGo: "There is a file for each, with nothing to install.",
    home: "Home", store: "Store", apps: "My apps", updates: "Up to date", clean: "Cleaning", diagnose: "Diagnosis", guide: "Guide",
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
    gdText: "All you need to know, in two minutes.", gdAbout: "Open source, and help, on GitHub", oneFile: "One at a time: opening the first.",
    gd: [
      ["🚀 Install something in 3 steps", ["Drop an installer on Home, type an app's name above, or paste a link (GitHub, a website, F-Droid, Google Play).", "Look at its card: what it is, who made it, where it goes, how it updates and how to remove it.", "Click «Install» on the recommended way; if it needs no installation, the button says «Run» and it opens right away. If your password is needed, a window of your system asks for it: Omninstall never sees it."], []],
      ["🛡️ Is it safe? What the label on the card means", ["Verified: it comes from its author or its store, and its fingerprint or signature matches.", "From a store: published by a known store, such as Flathub or your distro.", "Unverified origin: nobody can tell who made it. Install it only if you got it from its official website.", "Dangerous: it does risky things. Read the red warnings; if you do not know its author, do not install it."], []],
      ["🪟 Windows programs and Office", ["Drop the .exe or .msi, or type its name above. Each program goes in a Windows of its own (Wine), kept away from your documents.", "If a program needs something else (.NET, Visual C++, fonts), go to My apps and use «Improve…».", "Any .exe, .msi or .iso: if it has an installer, it is installed; if the program is ready to use, it just runs.", "Many programs work in Wine, but not all. If one fails, a button opens the same file in a real Windows, in a window: it needs about 40 GB, 8 GB of memory and your own licence."], []],
      ["🤖 Android apps and 🍎 Apple apps", ["Android: drop the .apk or search its name. It opens like any other app of your Linux.", "iPhone: an .ipa is installed on your iPhone, plugged in with its cable. Mac: terminal programs work; those with windows, hardly ever."], []],
      ["💿 Try an operating system", ["Drop its .iso or .img: it opens in a window, without touching your disk."], []],
      ["🗑️ Uninstall and leave nothing", ["Uninstall lists everything on your PC, whether Omninstall put it there or not. Before removing anything you see what goes and what it leaves behind.", "Leftovers go to the Trash: restore them if it was a mistake, or empty it."], []],
      ["🔌 The drivers of your PC", ["Drivers tells which driver each part uses, its version and whether one is missing. «Look for new drivers» asks your repositories; «Update the drivers» installs them, always asking first.", "If a new version is «held back», somebody asked not to touch that package: its card says how to release it."], []],
      ["🧰 Up to date, Cleaning and Diagnosis", ["Up to date updates the system, Flatpak and Snap at once. Cleaning deletes only what you tick. Diagnosis tells you where any program came from and how to remove it."], []],
      ["🆘 Something failed", ["Click «Details» in the panel below: the last lines say why. Whatever was half done has already been undone.", "Try another of the ways on its card.", "Still failing? Click «🐞 Report a bug», at the top, and copy those last lines into the message."], []],
      ["❌ Remove Omninstall completely", ["Type this in a terminal. It asks whether to remove the apps it installed too:"], [["omninstall setup --remove", ""]]],
      ["⌨️ From the terminal too", ["Everything in this window can be done with commands:"], [["omninstall install TARGET", "installs a file, a link, a GitHub repo or a name"], ["omninstall search TEXT", "searches every store"], ["omninstall list --all", "what is installed"], ["omninstall remove NAME", "uninstalls an app; its leftovers, to the Trash"], ["omninstall update", "brings the PC up to date"], ["omninstall drivers", "the drivers of the PC; --update updates them"], ["omninstall clean", "says what can be cleaned (with --yes, cleans it)"], ["omninstall doctor", "what Omninstall sees on this PC"]]]]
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
let PICKING = false;
async function pickFile() {
  if (PICKING) return;   // its window is already open
  PICKING = true;
  try {
    const s = await api("POST", "/api/pick");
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
    res.replaceChildren(h("b", { text: "✅ " + t("done") + " " }), h("span", { text: L(j.result?.message) || "" }),
      j.result?.app ? h("button", { class: "btn primary", onclick: (e) => openApp(e.currentTarget, j.result.app), text: t("open") }) : null, j.alt ? realWindows(j.alt, false) : null);
  } else {
    res.replaceChildren(h("b", { text: (j.state === "cancelled" ? "⏹ " + t("cancelled") : "✗ " + t("failed")) + " " }), h("span", { text: L(j.error) || "" }), j.alt ? realWindows(j.alt, true) : null,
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

/* ------------------------------------------------------------------ guide */
function drawGuide() {
  const was = [...document.querySelectorAll("#guide details")].map((d) => d.open);   // changing the language closes nothing
  $("guide").replaceChildren(...t("gd").map(([title, lines, cmds], i) => h("details", { class: "qs", open: was[i] ?? !i }, h("summary", { text: title }),
    h(lines.length > 1 ? "ul" : "div", {}, lines.map((x) => h(lines.length > 1 ? "li" : "p", { text: x }))),
    cmds.length ? h("dl", { class: "cmdlist" }, cmds.flatMap(([c, d]) => [h("dt", {}, h("code", { text: c })), h("dd", { text: d })])) : null)));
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
  if (v.confirm && !confirm(v.item.kept || v.item.office ? `${t("unKept")}\n\n${v.item.name}` : t("unSure") + "\n\n" + v.removes.join(", "))) return;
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
    if (DONATE.due && !["s", "q", "e", "r"].some((k) => p.get(k))) setTimeout(() => { if (!document.querySelector("dialog[open]")) showDonate(false); }, 1200);   // never on top of what is being read
  } catch (e) { toast(e.message, true); }
  loadPicks().catch((e) => { $("home-picks").replaceChildren(h("p", { class: "warn empty", text: e.message })); });
  api("GET", "/api/updates").then((d) => { $("upd-badge").hidden = !d.total; $("upd-badge").textContent = d.total; }).catch(() => {});
  if (p.get("s")) api("GET", "/api/subject/" + p.get("s")).then(showSubject).catch((e) => toast(e.message, true));
  if (p.get("r")) openUninstall(p.get("r"));   // «Uninstall…» on an app of the menu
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
  $("rm-sort").addEventListener("change", drawRemove);
  $("rm-refresh").addEventListener("click", () => loadRemove(true));
}

start();
