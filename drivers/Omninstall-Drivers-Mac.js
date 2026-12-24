// Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
// SPDX-License-Identifier: GPL-3.0-or-later
// Omninstall: the drivers of a Mac, macOS 11 and later. https://github.com/qhero256/omninstall
//
//   osascript -l JavaScript Omninstall-Drivers-Mac.js            a page with every device, and what to do
//   … --list [--all]   the same, in the terminal                 … --json   the same, for other programs
//   … --update [--yes] install what Apple offers for your devices; macOS itself is updated from System Settings
//
// It reads with the tools of macOS (ioreg, system_profiler, softwareupdate). It installs nothing of its own,
// downloads nothing from anywhere else and sends nothing to anybody.
ObjC.import('Foundation');
const app = Application.currentApplication();
app.includeStandardAdditions = true;

const TEXT = {
  es: {
    title: 'Drivers de tu Mac', reading: 'Leyendo tus dispositivos y preguntando a Apple qué hay nuevo (medio minuto)…',
    device: 'Dispositivo', driver: 'Driver', version: 'Versión', from: 'De quién es', state: 'Estado', internal: 'Piezas internas', others: 'Drivers que has añadido tú (de otras marcas)', devices: 'Dispositivos',
    ok: 'Al día', update: 'Hay versión nueva: {0}', system: 'Se actualiza con {0}', none: 'No necesita driver', missing: 'Sin driver', approve: 'Espera tu permiso', restart: 'Listo al reiniciar', program: 'Lo maneja su aplicación', maker: 'Lo actualiza su fabricante', unknown: 'No se sabe si está al día', off: 'Apagado',
    s_all: '{0} dispositivos: todos tienen driver.', s_bad: '{0} dispositivos: {1} con problemas.', s_new: 'Apple tiene algo nuevo: {0}.', s_none: 'Apple no tiene nada más nuevo.', s_unknown: 'No se ha podido preguntar a Apple si hay algo nuevo.', s_third: 'Drivers de otras marcas: {0}.',
    n_apple: 'En un Mac, los drivers de Apple vienen dentro de macOS y se ponen al día con él.', n_macos: 'macOS y sus drivers se actualizan juntos, en Ajustes → General → Actualización de software.', n_newer: 'También hay un macOS nuevo ({0}): es un cambio de sistema, no hace falta para tener los drivers al día.',
    n_missing: 'macOS no tiene driver para él. Mira si su fabricante tiene uno para tu versión de macOS.', n_program: 'macOS no pone un driver para él: lo usa directamente la aplicación de su fabricante. Es normal.',
    n_approve: 'Está instalado, pero macOS no lo deja funcionar hasta que lo permitas en Ajustes → General → Ítems de inicio y extensiones (o Privacidad y seguridad).', n_restart: 'Reinicia el Mac para terminar.', n_maker: 'Apple no actualiza este: lo hace la aplicación de su fabricante ({0}).', n_off: 'Está en el Mac, pero macOS no lo usa ahora.', n_unsigned: 'No lleva firma: no se puede saber quién lo hizo.', n_auto: 'Este Mac tiene apagada la búsqueda automática de actualizaciones: enciéndela en Ajustes → General → Actualización de software.',
    b_settings: 'Abrir Ajustes', b_update: 'Actualizar', b_close: 'Cerrar', q_update: 'Se va a instalar, desde Apple: {0}. macOS te pedirá la contraseña de administrador. ¿Seguimos?', u_none: 'No hay drivers sueltos que actualizar.', u_done: 'Instalado: {0}', u_fail: 'No se ha instalado: {0}', u_no: 'No se ha cambiado nada.', page: 'Página con la lista: {0}',
    k: { gpu: 'Gráfica', wifi: 'Wi-Fi', net: 'Red', audio: 'Sonido', bluetooth: 'Bluetooth', camera: 'Cámara', disk: 'Disco', usb: 'USB', printer: 'Impresora', system: 'Sistema', board: 'Pieza interna', other: 'Otro' },
  },
  en: {
    title: 'Drivers of your Mac', reading: 'Reading your devices and asking Apple what is new (half a minute)…',
    device: 'Device', driver: 'Driver', version: 'Version', from: 'Whose it is', state: 'State', internal: 'Internal pieces', others: 'Drivers you have added (from other brands)', devices: 'Devices',
    ok: 'Up to date', update: 'New version: {0}', system: 'Updated with {0}', none: 'It needs no driver', missing: 'No driver', approve: 'Waiting for your permission', restart: 'Ready after a restart', program: 'Its application handles it', maker: 'Its maker updates it', unknown: 'Not known if up to date', off: 'Off',
    s_all: '{0} devices: all of them have a driver.', s_bad: '{0} devices: {1} with problems.', s_new: 'Apple has something new: {0}.', s_none: 'Apple has nothing newer.', s_unknown: 'It was not possible to ask Apple whether there is something new.', s_third: 'Drivers from other brands: {0}.',
    n_apple: 'On a Mac, Apple drivers come inside macOS and are updated with it.', n_macos: 'macOS and its drivers are updated together, in Settings → General → Software Update.', n_newer: 'There is also a new macOS ({0}): that is a change of system, not needed to have the drivers up to date.',
    n_missing: 'macOS has no driver for it. Check whether its maker has one for your version of macOS.', n_program: 'macOS gives it no driver: the application of its maker uses it directly. That is normal.',
    n_approve: 'It is installed, but macOS does not let it work until you allow it in Settings → General → Login Items & Extensions (or Privacy & Security).', n_restart: 'Restart the Mac to finish.', n_maker: 'Apple does not update this one: the application of its maker does ({0}).', n_off: 'It is on the Mac, but macOS is not using it now.', n_unsigned: 'It is not signed: nobody can tell who made it.', n_auto: 'This Mac does not look for updates by itself: turn that on in Settings → General → Software Update.',
    b_settings: 'Open Settings', b_update: 'Update', b_close: 'Close', q_update: 'This is going to be installed, from Apple: {0}. macOS will ask for the administrator password. Shall we go on?', u_none: 'There are no separate drivers to update.', u_done: 'Installed: {0}', u_fail: 'Not installed: {0}', u_no: 'Nothing has been changed.', page: 'Page with the list: {0}',
    k: { gpu: 'Graphics', wifi: 'Wi-Fi', net: 'Network', audio: 'Sound', bluetooth: 'Bluetooth', camera: 'Camera', disk: 'Disk', usb: 'USB', printer: 'Printer', system: 'System', board: 'Internal piece', other: 'Other' },
  },
  pt: {
    title: 'Drivers do seu Mac', reading: 'Lendo seus dispositivos e perguntando à Apple o que há de novo (meio minuto)…',
    device: 'Dispositivo', driver: 'Driver', version: 'Versão', from: 'De quem é', state: 'Estado', internal: 'Peças internas', others: 'Drivers que você adicionou (de outras marcas)', devices: 'Dispositivos',
    ok: 'Em dia', update: 'Há versão nova: {0}', system: 'Atualiza com o {0}', none: 'Não precisa de driver', missing: 'Sem driver', approve: 'Esperando sua permissão', restart: 'Pronto após reiniciar', program: 'O aplicativo dele cuida disso', maker: 'O fabricante o atualiza', unknown: 'Não se sabe se está em dia', off: 'Desligado',
    s_all: '{0} dispositivos: todos têm driver.', s_bad: '{0} dispositivos: {1} com problemas.', s_new: 'A Apple tem algo novo: {0}.', s_none: 'A Apple não tem nada mais novo.', s_unknown: 'Não foi possível perguntar à Apple se há algo novo.', s_third: 'Drivers de outras marcas: {0}.',
    n_apple: 'Em um Mac, os drivers da Apple vêm dentro do macOS e são atualizados com ele.', n_macos: 'O macOS e seus drivers são atualizados juntos, em Ajustes → Geral → Atualização de Software.', n_newer: 'Também há um macOS novo ({0}): é uma troca de sistema, não é necessária para ter os drivers em dia.',
    n_missing: 'O macOS não tem driver para ele. Veja se o fabricante tem um para a sua versão do macOS.', n_program: 'O macOS não põe um driver para ele: o aplicativo do fabricante o usa diretamente. É normal.',
    n_approve: 'Está instalado, mas o macOS não o deixa funcionar até você permitir em Ajustes → Geral → Itens de Início e Extensões (ou Privacidade e Segurança).', n_restart: 'Reinicie o Mac para terminar.', n_maker: 'A Apple não atualiza este: quem faz isso é o aplicativo do fabricante ({0}).', n_off: 'Está no Mac, mas o macOS não o está usando agora.', n_unsigned: 'Não é assinado: não dá para saber quem o fez.', n_auto: 'Este Mac não procura atualizações sozinho: ative isso em Ajustes → Geral → Atualização de Software.',
    b_settings: 'Abrir Ajustes', b_update: 'Atualizar', b_close: 'Fechar', q_update: 'Vai ser instalado, da Apple: {0}. O macOS vai pedir a senha de administrador. Vamos em frente?', u_none: 'Não há drivers avulsos para atualizar.', u_done: 'Instalado: {0}', u_fail: 'Não foi instalado: {0}', u_no: 'Nada foi alterado.', page: 'Página com a lista: {0}',
    k: { gpu: 'Vídeo', wifi: 'Wi-Fi', net: 'Rede', audio: 'Som', bluetooth: 'Bluetooth', camera: 'Câmera', disk: 'Disco', usb: 'USB', printer: 'Impressora', system: 'Sistema', board: 'Peça interna', other: 'Outro' },
  },
  fr: {
    title: 'Pilotes de votre Mac', reading: 'Lecture de vos appareils et recherche des nouveautés chez Apple (une demi-minute)…',
    device: 'Appareil', driver: 'Pilote', version: 'Version', from: 'Origine', state: 'État', internal: 'Pièces internes', others: 'Pilotes que vous avez ajoutés (d\'autres marques)', devices: 'Appareils',
    ok: 'À jour', update: 'Nouvelle version : {0}', system: 'Mis à jour avec {0}', none: 'Pas besoin de pilote', missing: 'Sans pilote', approve: 'Attend votre autorisation', restart: 'Prêt après un redémarrage', program: 'Son application s\'en charge', maker: 'Son fabricant le met à jour', unknown: 'On ne sait pas s\'il est à jour', off: 'Désactivé',
    s_all: '{0} appareils : tous ont un pilote.', s_bad: '{0} appareils : {1} avec des problèmes.', s_new: 'Apple a du nouveau : {0}.', s_none: 'Apple n\'a rien de plus récent.', s_unknown: 'Impossible de demander à Apple s\'il y a du nouveau.', s_third: 'Pilotes d\'autres marques : {0}.',
    n_apple: 'Sur un Mac, les pilotes d\'Apple sont inclus dans macOS et mis à jour avec lui.', n_macos: 'macOS et ses pilotes se mettent à jour ensemble, dans Réglages → Général → Mise à jour logicielle.', n_newer: 'Il y a aussi un nouveau macOS ({0}) : c\'est un changement de système, inutile pour avoir des pilotes à jour.',
    n_missing: 'macOS n\'a pas de pilote pour lui. Regardez si son fabricant en propose un pour votre version de macOS.', n_program: 'macOS ne lui donne pas de pilote : l\'application de son fabricant l\'utilise directement. C\'est normal.',
    n_approve: 'Il est installé, mais macOS l\'empêche de fonctionner tant que vous ne l\'autorisez pas dans Réglages → Général → Ouverture et extensions (ou Confidentialité et sécurité).', n_restart: 'Redémarrez le Mac pour terminer.', n_maker: 'Apple ne met pas celui-ci à jour : c\'est l\'application de son fabricant qui le fait ({0}).', n_off: 'Il est sur le Mac, mais macOS ne l\'utilise pas en ce moment.', n_unsigned: 'Il n\'est pas signé : impossible de savoir qui l\'a fait.', n_auto: 'Ce Mac ne cherche pas les mises à jour tout seul : activez-le dans Réglages → Général → Mise à jour logicielle.',
    b_settings: 'Ouvrir Réglages', b_update: 'Mettre à jour', b_close: 'Fermer', q_update: 'Ceci va être installé, depuis Apple : {0}. macOS demandera le mot de passe d\'administrateur. On continue ?', u_none: 'Il n\'y a aucun pilote séparé à mettre à jour.', u_done: 'Installé : {0}', u_fail: 'Non installé : {0}', u_no: 'Rien n\'a été modifié.', page: 'Page avec la liste : {0}',
    k: { gpu: 'Carte graphique', wifi: 'Wi-Fi', net: 'Réseau', audio: 'Son', bluetooth: 'Bluetooth', camera: 'Caméra', disk: 'Disque', usb: 'USB', printer: 'Imprimante', system: 'Système', board: 'Pièce interne', other: 'Autre' },
  },
  it: {
    title: 'Driver del tuo Mac', reading: 'Leggo i tuoi dispositivi e chiedo ad Apple cosa c\'è di nuovo (mezzo minuto)…',
    device: 'Dispositivo', driver: 'Driver', version: 'Versione', from: 'Di chi è', state: 'Stato', internal: 'Componenti interni', others: 'Driver che hai aggiunto tu (di altre marche)', devices: 'Dispositivi',
    ok: 'Aggiornato', update: 'Nuova versione: {0}', system: 'Si aggiorna con {0}', none: 'Non ha bisogno di driver', missing: 'Senza driver', approve: 'Aspetta il tuo permesso', restart: 'Pronto dopo un riavvio', program: 'Lo gestisce la sua app', maker: 'Lo aggiorna il suo produttore', unknown: 'Non si sa se è aggiornato', off: 'Spento',
    s_all: '{0} dispositivi: tutti hanno un driver.', s_bad: '{0} dispositivi: {1} con problemi.', s_new: 'Apple ha qualcosa di nuovo: {0}.', s_none: 'Apple non ha niente di più recente.', s_unknown: 'Non è stato possibile chiedere ad Apple se c\'è qualcosa di nuovo.', s_third: 'Driver di altre marche: {0}.',
    n_apple: 'Su un Mac i driver di Apple sono dentro macOS e si aggiornano con lui.', n_macos: 'macOS e i suoi driver si aggiornano insieme, in Impostazioni → Generali → Aggiornamento Software.', n_newer: 'C\'è anche un nuovo macOS ({0}): è un cambio di sistema, non serve per avere i driver aggiornati.',
    n_missing: 'macOS non ha un driver per lui. Guarda se il suo produttore ne ha uno per la tua versione di macOS.', n_program: 'macOS non gli dà un driver: lo usa direttamente l\'app del suo produttore. È normale.',
    n_approve: 'È installato, ma macOS non lo lascia funzionare finché non lo permetti in Impostazioni → Generali → Elementi login ed estensioni (o Privacy e sicurezza).', n_restart: 'Riavvia il Mac per finire.', n_maker: 'Apple non aggiorna questo: lo fa l\'app del suo produttore ({0}).', n_off: 'È nel Mac, ma ora macOS non lo sta usando.', n_unsigned: 'Non è firmato: non si può sapere chi l\'ha fatto.', n_auto: 'Questo Mac non cerca aggiornamenti da solo: attivalo in Impostazioni → Generali → Aggiornamento Software.',
    b_settings: 'Apri Impostazioni', b_update: 'Aggiorna', b_close: 'Chiudi', q_update: 'Verrà installato, da Apple: {0}. macOS chiederà la password di amministratore. Proseguiamo?', u_none: 'Non ci sono driver separati da aggiornare.', u_done: 'Installato: {0}', u_fail: 'Non installato: {0}', u_no: 'Non è stato cambiato niente.', page: 'Pagina con l\'elenco: {0}',
    k: { gpu: 'Grafica', wifi: 'Wi-Fi', net: 'Rete', audio: 'Audio', bluetooth: 'Bluetooth', camera: 'Fotocamera', disk: 'Disco', usb: 'USB', printer: 'Stampante', system: 'Sistema', board: 'Componente interno', other: 'Altro' },
  },
  de: {
    title: 'Treiber deines Mac', reading: 'Deine Geräte werden gelesen und Apple wird nach Neuem gefragt (eine halbe Minute)…',
    device: 'Gerät', driver: 'Treiber', version: 'Version', from: 'Von wem', state: 'Zustand', internal: 'Interne Bauteile', others: 'Treiber, die du hinzugefügt hast (von anderen Marken)', devices: 'Geräte',
    ok: 'Aktuell', update: 'Neue Version: {0}', system: 'Wird mit {0} aktualisiert', none: 'Braucht keinen Treiber', missing: 'Ohne Treiber', approve: 'Wartet auf deine Erlaubnis', restart: 'Bereit nach einem Neustart', program: 'Das übernimmt sein Programm', maker: 'Der Hersteller aktualisiert ihn', unknown: 'Unklar, ob aktuell', off: 'Ausgeschaltet',
    s_all: '{0} Geräte: Alle haben einen Treiber.', s_bad: '{0} Geräte: {1} mit Problemen.', s_new: 'Apple hat etwas Neues: {0}.', s_none: 'Apple hat nichts Neueres.', s_unknown: 'Apple konnte nicht gefragt werden, ob es etwas Neues gibt.', s_third: 'Treiber von anderen Marken: {0}.',
    n_apple: 'Auf einem Mac stecken die Treiber von Apple in macOS und werden damit aktualisiert.', n_macos: 'macOS und seine Treiber werden zusammen aktualisiert, unter Systemeinstellungen → Allgemein → Softwareupdate.', n_newer: 'Es gibt auch ein neues macOS ({0}): Das ist ein Systemwechsel und für aktuelle Treiber nicht nötig.',
    n_missing: 'macOS hat keinen Treiber dafür. Sieh nach, ob der Hersteller einen für deine macOS-Version hat.', n_program: 'macOS gibt ihm keinen Treiber: Das Programm des Herstellers benutzt es direkt. Das ist normal.',
    n_approve: 'Er ist installiert, aber macOS lässt ihn erst arbeiten, wenn du es unter Systemeinstellungen → Allgemein → Anmeldeobjekte & Erweiterungen (oder Datenschutz & Sicherheit) erlaubst.', n_restart: 'Starte den Mac neu, um fertig zu werden.', n_maker: 'Apple aktualisiert diesen nicht: Das macht das Programm des Herstellers ({0}).', n_off: 'Er ist auf dem Mac, aber macOS benutzt ihn gerade nicht.', n_unsigned: 'Er ist nicht signiert: Niemand kann sagen, wer ihn gemacht hat.', n_auto: 'Dieser Mac sucht nicht von selbst nach Updates: Schalte das unter Systemeinstellungen → Allgemein → Softwareupdate ein.',
    b_settings: 'Einstellungen öffnen', b_update: 'Aktualisieren', b_close: 'Schließen', q_update: 'Das wird von Apple installiert: {0}. macOS fragt nach dem Administratorpasswort. Weiter?', u_none: 'Es gibt keine einzelnen Treiber zu aktualisieren.', u_done: 'Installiert: {0}', u_fail: 'Nicht installiert: {0}', u_no: 'Es wurde nichts geändert.', page: 'Seite mit der Liste: {0}',
    k: { gpu: 'Grafik', wifi: 'WLAN', net: 'Netzwerk', audio: 'Ton', bluetooth: 'Bluetooth', camera: 'Kamera', disk: 'Laufwerk', usb: 'USB', printer: 'Drucker', system: 'System', board: 'Internes Bauteil', other: 'Sonstiges' },
  },
  ru: {
    title: 'Драйверы вашего Mac', reading: 'Читаю ваши устройства и спрашиваю у Apple, что нового (полминуты)…',
    device: 'Устройство', driver: 'Драйвер', version: 'Версия', from: 'Чей', state: 'Состояние', internal: 'Внутренние детали', others: 'Драйверы, которые добавили вы (других марок)', devices: 'Устройства',
    ok: 'Последняя версия', update: 'Есть новая версия: {0}', system: 'Обновляется вместе с {0}', none: 'Драйвер не нужен', missing: 'Нет драйвера', approve: 'Ждёт вашего разрешения', restart: 'Готово после перезагрузки', program: 'Им управляет его приложение', maker: 'Его обновляет производитель', unknown: 'Неизвестно, свежая ли версия', off: 'Выключен',
    s_all: 'Устройств: {0}, у всех есть драйвер.', s_bad: 'Устройств: {0}, с проблемами: {1}.', s_new: 'У Apple есть новое: {0}.', s_none: 'У Apple ничего новее нет.', s_unknown: 'Не удалось спросить у Apple, есть ли что-то новое.', s_third: 'Драйверы других марок: {0}.',
    n_apple: 'На Mac драйверы Apple входят в macOS и обновляются вместе с ней.', n_macos: 'macOS и её драйверы обновляются вместе: Настройки → Основные → Обновление ПО.', n_newer: 'Есть и новая macOS ({0}): это смена системы, для свежих драйверов она не нужна.',
    n_missing: 'В macOS нет драйвера для него. Посмотрите, есть ли у производителя драйвер для вашей версии macOS.', n_program: 'macOS не даёт ему драйвер: его напрямую использует приложение производителя. Это нормально.',
    n_approve: 'Он установлен, но macOS не даёт ему работать, пока вы не разрешите это: Настройки → Основные → Объекты входа и расширения (или Конфиденциальность и безопасность).', n_restart: 'Перезагрузите Mac, чтобы закончить.', n_maker: 'Apple его не обновляет: это делает приложение производителя ({0}).', n_off: 'Он есть на Mac, но сейчас macOS его не использует.', n_unsigned: 'Он не подписан: нельзя узнать, кто его сделал.', n_auto: 'Этот Mac не ищет обновления сам: включите это в Настройки → Основные → Обновление ПО.',
    b_settings: 'Открыть Настройки', b_update: 'Обновить', b_close: 'Закрыть', q_update: 'От Apple будет установлено: {0}. macOS запросит пароль администратора. Продолжить?', u_none: 'Нет отдельных драйверов для обновления.', u_done: 'Установлено: {0}', u_fail: 'Не установлено: {0}', u_no: 'Ничего не изменено.', page: 'Страница со списком: {0}',
    k: { gpu: 'Видеокарта', wifi: 'Wi-Fi', net: 'Сеть', audio: 'Звук', bluetooth: 'Bluetooth', camera: 'Камера', disk: 'Диск', usb: 'USB', printer: 'Принтер', system: 'Система', board: 'Внутренняя деталь', other: 'Другое' },
  },
  ar: {
    title: 'تعريفات جهاز Mac', reading: 'جارٍ قراءة أجهزتك وسؤال Apple عن الجديد (نصف دقيقة)…',
    device: 'الجهاز', driver: 'التعريف', version: 'الإصدار', from: 'لمن هو', state: 'الحالة', internal: 'القطع الداخلية', others: 'التعريفات التي أضفتها أنت (من شركات أخرى)', devices: 'الأجهزة',
    ok: 'محدَّث', update: 'يوجد إصدار جديد: {0}', system: 'يُحدَّث مع {0}', none: 'لا يحتاج إلى تعريف', missing: 'بلا تعريف', approve: 'ينتظر إذنك', restart: 'جاهز بعد إعادة التشغيل', program: 'يتولاه تطبيقه', maker: 'تحدّثه الشركة المصنِّعة', unknown: 'لا يُعرف هل هو محدَّث', off: 'متوقف',
    s_all: '{0} جهازًا: لكل منها تعريف.', s_bad: '{0} جهازًا: {1} منها فيه مشكلة.', s_new: 'لدى Apple شيء جديد: {0}.', s_none: 'ليس لدى Apple ما هو أحدث.', s_unknown: 'تعذّر سؤال Apple هل يوجد شيء جديد.', s_third: 'تعريفات من شركات أخرى: {0}.',
    n_apple: 'في أجهزة Mac، تأتي تعريفات Apple داخل macOS وتُحدَّث معه.', n_macos: 'يُحدَّث macOS وتعريفاته معًا، من الإعدادات ← عام ← تحديث البرامج.', n_newer: 'يوجد أيضًا macOS جديد ({0}): هذا تغيير للنظام، ولا يلزم لتكون التعريفات محدَّثة.',
    n_missing: 'ليس لدى macOS تعريف له. انظر هل لدى الشركة المصنِّعة تعريف لإصدارك من macOS.', n_program: 'لا يضع macOS تعريفًا له: يستخدمه تطبيق الشركة المصنِّعة مباشرة. هذا طبيعي.',
    n_approve: 'هو مثبَّت، لكن macOS لا يدعه يعمل حتى تسمح بذلك من الإعدادات ← عام ← عناصر بدء التشغيل والملحقات (أو الخصوصية والأمن).', n_restart: 'أعد تشغيل جهاز Mac لإنهاء العمل.', n_maker: 'لا تحدّث Apple هذا التعريف: يحدّثه تطبيق الشركة المصنِّعة ({0}).', n_off: 'هو موجود في جهاز Mac، لكن macOS لا يستخدمه الآن.', n_unsigned: 'غير موقَّع: لا يمكن معرفة من صنعه.', n_auto: 'لا يبحث جهاز Mac هذا عن التحديثات بنفسه: فعّل ذلك من الإعدادات ← عام ← تحديث البرامج.',
    b_settings: 'فتح الإعدادات', b_update: 'تحديث', b_close: 'إغلاق', q_update: 'سيُثبَّت من Apple: {0}. سيطلب macOS كلمة مرور المسؤول. هل نتابع؟', u_none: 'لا توجد تعريفات منفصلة لتحديثها.', u_done: 'ثُبّت: {0}', u_fail: 'لم يُثبَّت: {0}', u_no: 'لم يتغيّر شيء.', page: 'صفحة القائمة: {0}',
    k: { gpu: 'بطاقة الرسوم', wifi: 'Wi-Fi', net: 'الشبكة', audio: 'الصوت', bluetooth: 'بلوتوث', camera: 'الكاميرا', disk: 'القرص', usb: 'USB', printer: 'الطابعة', system: 'النظام', board: 'قطعة داخلية', other: 'غير ذلك' },
  },
  hi: {
    title: 'आपके Mac के ड्राइवर', reading: 'आपके डिवाइस पढ़े जा रहे हैं और Apple से पूछा जा रहा है कि नया क्या है (आधा मिनट)…',
    device: 'डिवाइस', driver: 'ड्राइवर', version: 'वर्शन', from: 'किसका है', state: 'स्थिति', internal: 'अंदरूनी पुर्ज़े', others: 'आपके जोड़े हुए ड्राइवर (दूसरे ब्रांड के)', devices: 'डिवाइस',
    ok: 'अप टू डेट', update: 'नया वर्शन है: {0}', system: '{0} के साथ अपडेट होता है', none: 'ड्राइवर की ज़रूरत नहीं', missing: 'ड्राइवर नहीं है', approve: 'आपकी अनुमति का इंतज़ार है', restart: 'रीस्टार्ट के बाद तैयार', program: 'इसे इसका ऐप सँभालता है', maker: 'इसे इसका निर्माता अपडेट करता है', unknown: 'पता नहीं कि अप टू डेट है या नहीं', off: 'बंद',
    s_all: '{0} डिवाइस: सबके पास ड्राइवर है।', s_bad: '{0} डिवाइस: {1} में समस्या है।', s_new: 'Apple के पास कुछ नया है: {0}।', s_none: 'Apple के पास इससे नया कुछ नहीं है।', s_unknown: 'Apple से नहीं पूछा जा सका कि कुछ नया है या नहीं।', s_third: 'दूसरे ब्रांड के ड्राइवर: {0}।',
    n_apple: 'Mac में Apple के ड्राइवर macOS के अंदर ही आते हैं और उसी के साथ अपडेट होते हैं।', n_macos: 'macOS और उसके ड्राइवर साथ में अपडेट होते हैं: सेटिंग्ज़ → सामान्य → सॉफ़्टवेयर अपडेट।', n_newer: 'एक नया macOS ({0}) भी है: वह सिस्टम बदलना है, ड्राइवर अप टू डेट रखने के लिए ज़रूरी नहीं।',
    n_missing: 'macOS के पास इसका ड्राइवर नहीं है। देखें कि इसके निर्माता के पास आपके macOS वर्शन के लिए ड्राइवर है या नहीं।', n_program: 'macOS इसे कोई ड्राइवर नहीं देता: इसके निर्माता का ऐप इसे सीधे इस्तेमाल करता है। यह सामान्य है।',
    n_approve: 'यह इंस्टॉल है, पर macOS इसे तब तक नहीं चलने देता जब तक आप इसकी अनुमति न दें: सेटिंग्ज़ → सामान्य → लॉगिन आइटम और एक्सटेंशन (या गोपनीयता और सुरक्षा)।', n_restart: 'काम पूरा करने के लिए Mac फिर से चालू करें।', n_maker: 'इसे Apple अपडेट नहीं करता: इसके निर्माता का ऐप करता है ({0})।', n_off: 'यह Mac में है, पर macOS अभी इसे इस्तेमाल नहीं कर रहा।', n_unsigned: 'इस पर हस्ताक्षर नहीं है: पता नहीं चल सकता कि इसे किसने बनाया।', n_auto: 'यह Mac अपने आप अपडेट नहीं खोजता: इसे यहाँ चालू करें: सेटिंग्ज़ → सामान्य → सॉफ़्टवेयर अपडेट।',
    b_settings: 'सेटिंग्ज़ खोलें', b_update: 'अपडेट करें', b_close: 'बंद करें', q_update: 'Apple से यह इंस्टॉल होगा: {0}। macOS एडमिनिस्ट्रेटर का पासवर्ड माँगेगा। आगे बढ़ें?', u_none: 'अपडेट करने के लिए कोई अलग ड्राइवर नहीं है।', u_done: 'इंस्टॉल हो गया: {0}', u_fail: 'इंस्टॉल नहीं हुआ: {0}', u_no: 'कुछ नहीं बदला गया।', page: 'सूची वाला पेज: {0}',
    k: { gpu: 'ग्राफ़िक्स', wifi: 'Wi-Fi', net: 'नेटवर्क', audio: 'साउंड', bluetooth: 'ब्लूटूथ', camera: 'कैमरा', disk: 'डिस्क', usb: 'USB', printer: 'प्रिंटर', system: 'सिस्टम', board: 'अंदरूनी पुर्ज़ा', other: 'अन्य' },
  },
  ja: {
    title: 'この Mac のドライバー', reading: 'デバイスを読み取り、Apple に新しいものを問い合わせています (30 秒ほど)…',
    device: 'デバイス', driver: 'ドライバー', version: 'バージョン', from: '提供元', state: '状態', internal: '内部の部品', others: '自分で追加したドライバー (他社製)', devices: 'デバイス',
    ok: '最新', update: '新しいバージョンあり: {0}', system: '{0} と一緒に更新されます', none: 'ドライバー不要', missing: 'ドライバーなし', approve: '許可を待っています', restart: '再起動後に使用可能', program: '専用アプリが扱います', maker: 'メーカーが更新します', unknown: '最新かどうか不明', off: 'オフ',
    s_all: '{0} 台のデバイス: すべてにドライバーがあります。', s_bad: '{0} 台のデバイス: {1} 台に問題があります。', s_new: 'Apple に新しいものがあります: {0}。', s_none: 'Apple にこれより新しいものはありません。', s_unknown: '新しいものがあるかどうか Apple に問い合わせできませんでした。', s_third: '他社製のドライバー: {0}。',
    n_apple: 'Mac では、Apple のドライバーは macOS に含まれ、macOS と一緒に更新されます。', n_macos: 'macOS とそのドライバーは、設定 → 一般 → ソフトウェアアップデートで一緒に更新されます。', n_newer: '新しい macOS ({0}) もあります。これはシステムの入れ替えで、ドライバーを最新にするためには必要ありません。',
    n_missing: 'macOS にはこのデバイス用のドライバーがありません。お使いの macOS 用のものをメーカーが出しているか確認してください。', n_program: 'macOS はドライバーを割り当てません。メーカーのアプリが直接使います。これは正常です。',
    n_approve: 'インストール済みですが、設定 → 一般 → ログイン項目と機能拡張 (またはプライバシーとセキュリティ) で許可するまで、macOS が動作させません。', n_restart: '完了するには Mac を再起動してください。', n_maker: 'これは Apple ではなく、メーカーのアプリが更新します ({0})。', n_off: 'Mac にありますが、macOS は今使っていません。', n_unsigned: '署名がないため、だれが作ったのかわかりません。', n_auto: 'この Mac はアップデートを自動で確認しません。設定 → 一般 → ソフトウェアアップデートで有効にしてください。',
    b_settings: '設定を開く', b_update: '更新', b_close: '閉じる', q_update: 'Apple から次のものをインストールします: {0}。macOS が管理者のパスワードを尋ねます。続けますか？', u_none: '個別に更新するドライバーはありません。', u_done: 'インストールしました: {0}', u_fail: 'インストールできませんでした: {0}', u_no: '何も変更していません。', page: '一覧のページ: {0}',
    k: { gpu: 'グラフィックス', wifi: 'Wi-Fi', net: 'ネットワーク', audio: 'サウンド', bluetooth: 'Bluetooth', camera: 'カメラ', disk: 'ディスク', usb: 'USB', printer: 'プリンター', system: 'システム', board: '内部の部品', other: 'その他' },
  },
  ko: {
    title: '내 Mac의 드라이버', reading: '장치를 읽고 Apple에 새로운 것이 있는지 묻는 중(30초 정도)…',
    device: '장치', driver: '드라이버', version: '버전', from: '제공자', state: '상태', internal: '내부 부품', others: '직접 추가한 드라이버(다른 회사 제품)', devices: '장치',
    ok: '최신 상태', update: '새 버전 있음: {0}', system: '{0}와 함께 업데이트됨', none: '드라이버 필요 없음', missing: '드라이버 없음', approve: '허용을 기다리는 중', restart: '다시 시작하면 준비됨', program: '전용 앱이 처리함', maker: '제조사가 업데이트함', unknown: '최신인지 알 수 없음', off: '꺼짐',
    s_all: '장치 {0}개: 모두 드라이버가 있습니다.', s_bad: '장치 {0}개: {1}개에 문제가 있습니다.', s_new: 'Apple에 새로운 것이 있습니다: {0}.', s_none: 'Apple에 더 새로운 것이 없습니다.', s_unknown: '새로운 것이 있는지 Apple에 물어볼 수 없었습니다.', s_third: '다른 회사의 드라이버: {0}.',
    n_apple: 'Mac에서는 Apple 드라이버가 macOS에 들어 있고 macOS와 함께 업데이트됩니다.', n_macos: 'macOS와 드라이버는 설정 → 일반 → 소프트웨어 업데이트에서 함께 업데이트됩니다.', n_newer: '새 macOS({0})도 있습니다. 시스템을 바꾸는 것이며, 드라이버를 최신으로 유지하는 데는 필요하지 않습니다.',
    n_missing: 'macOS에 이 장치용 드라이버가 없습니다. 제조사에 사용 중인 macOS 버전용 드라이버가 있는지 확인하세요.', n_program: 'macOS가 드라이버를 붙이지 않습니다. 제조사의 앱이 직접 사용합니다. 정상입니다.',
    n_approve: '설치되어 있지만, 설정 → 일반 → 로그인 항목 및 확장 프로그램(또는 개인정보 보호 및 보안)에서 허용할 때까지 macOS가 작동을 막습니다.', n_restart: '마치려면 Mac을 다시 시작하세요.', n_maker: '이것은 Apple이 아니라 제조사의 앱이 업데이트합니다({0}).', n_off: 'Mac에 있지만 지금 macOS가 사용하지 않습니다.', n_unsigned: '서명되지 않아 누가 만들었는지 알 수 없습니다.', n_auto: '이 Mac은 업데이트를 스스로 찾지 않습니다. 설정 → 일반 → 소프트웨어 업데이트에서 켜세요.',
    b_settings: '설정 열기', b_update: '업데이트', b_close: '닫기', q_update: 'Apple에서 다음을 설치합니다: {0}. macOS가 관리자 암호를 묻습니다. 계속할까요?', u_none: '따로 업데이트할 드라이버가 없습니다.', u_done: '설치함: {0}', u_fail: '설치하지 못함: {0}', u_no: '아무것도 바꾸지 않았습니다.', page: '목록 페이지: {0}',
    k: { gpu: '그래픽', wifi: 'Wi-Fi', net: '네트워크', audio: '소리', bluetooth: '블루투스', camera: '카메라', disk: '디스크', usb: 'USB', printer: '프린터', system: '시스템', board: '내부 부품', other: '기타' },
  },
  zh: {
    title: '您 Mac 的驱动', reading: '正在读取您的设备并向 Apple 查询更新（约半分钟）…',
    device: '设备', driver: '驱动', version: '版本', from: '来自', state: '状态', internal: '内部部件', others: '您自己添加的驱动（其他品牌）', devices: '设备',
    ok: '已是最新', update: '有新版本：{0}', system: '随 {0} 更新', none: '不需要驱动', missing: '没有驱动', approve: '等待您的许可', restart: '重启后可用', program: '由其应用程序管理', maker: '由其制造商更新', unknown: '不确定是否最新', off: '已关闭',
    s_all: '{0} 个设备：都有驱动。', s_bad: '{0} 个设备：{1} 个有问题。', s_new: 'Apple 有新内容：{0}。', s_none: 'Apple 没有更新的内容。', s_unknown: '无法向 Apple 查询是否有新内容。', s_third: '其他品牌的驱动：{0}。',
    n_apple: '在 Mac 上，Apple 的驱动包含在 macOS 中，并随它一起更新。', n_macos: 'macOS 与其驱动一起更新，位置：设置 → 通用 → 软件更新。', n_newer: '还有新的 macOS（{0}）：那是更换系统，保持驱动最新并不需要它。',
    n_missing: 'macOS 没有它的驱动。请查看其制造商是否有适用于您 macOS 版本的驱动。', n_program: 'macOS 不为它提供驱动：由制造商的应用程序直接使用。这是正常的。',
    n_approve: '它已安装，但在您允许之前 macOS 不会让它工作，位置：设置 → 通用 → 登录项与扩展（或隐私与安全性）。', n_restart: '请重启 Mac 以完成。', n_maker: 'Apple 不更新它：由制造商的应用程序更新（{0}）。', n_off: '它在 Mac 上，但 macOS 目前没有使用它。', n_unsigned: '没有签名：无法得知是谁制作的。', n_auto: '这台 Mac 不会自动查找更新：请在 设置 → 通用 → 软件更新 中开启。',
    b_settings: '打开设置', b_update: '更新', b_close: '关闭', q_update: '将从 Apple 安装：{0}。macOS 会要求输入管理员密码。要继续吗？', u_none: '没有需要单独更新的驱动。', u_done: '已安装：{0}', u_fail: '未安装：{0}', u_no: '未更改任何内容。', page: '列表页面：{0}',
    k: { gpu: '显卡', wifi: 'Wi-Fi', net: '网络', audio: '声音', bluetooth: '蓝牙', camera: '摄像头', disk: '磁盘', usb: 'USB', printer: '打印机', system: '系统', board: '内部部件', other: '其他' },
  },
};
const LANG = [ObjC.unwrap($.NSProcessInfo.processInfo.environment.objectForKey('OMN_LANG')) || '', ...(ObjC.deepUnwrap($.NSLocale.preferredLanguages) || [])].map(l => l.split('-')[0]).find(l => TEXT[l]) || 'en';
const t = (key, ...a) => (TEXT[LANG][key] || TEXT.en[key]).replace(/\{(\d)\}/g, (_, i) => a[i]);
// macOS writes its questions from left to right when it is not in Arabic itself: these marks keep each line of an Arabic one in order
const box = (text, o) => app.displayDialog(LANG === 'ar' ? text.replace(/.+/g, '\u202B$&\u202C') : text, { ...o, withTitle: 'Omninstall' });
const kindName = k => TEXT[LANG].k[k] || k;

const quote = s => "'" + String(s).replace(/'/g, "'\\''") + "'";
// A device writes its own name: it must not move the cursor of a terminal nor break a line.
const plain = s => String(s === undefined || s === null ? '' : s).replace(/[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+/g, ' ').trim();
const esc = s => plain(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
function sh(cmd, options) {
  try { return app.doShellScript(cmd, Object.assign({ alteringLineEndings: false }, options)); } catch (e) { return ''; }
}
function object(text) {   // a property list, as plain JavaScript; its binary pieces, as hexadecimal
  text = text.replace(/<data[^>]*>([^<]*)<\/data>/g, (_, b) => `<string>${hex(b)}</string>`);
  const p = $.NSPropertyListSerialization.propertyListWithDataOptionsFormatError($(text).dataUsingEncoding($.NSUTF8StringEncoding), 0, null, null);
  if (p.isNil() || !$.NSJSONSerialization.isValidJSONObject(p)) return null;
  return JSON.parse($.NSString.alloc.initWithDataEncoding($.NSJSONSerialization.dataWithJSONObjectOptionsError(p, 0, null), $.NSUTF8StringEncoding).js);
}
function hex(base64) {
  const abc = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  let bits = 0, n = 0, out = '';
  for (const c of base64) {
    const v = abc.indexOf(c);
    if (v < 0) continue;
    bits = (bits << 6 | v) & 0xffff; n += 6;
    if (n >= 8) { n -= 8; out += (bits >> n & 255).toString(16).padStart(2, '0'); }
  }
  return out;
}
const number = h => typeof h === 'string' ? parseInt((h.match(/../g) || ['0']).reverse().join(''), 16) : h || 0;   // little-endian
const registry = cls => object(sh(`/usr/sbin/ioreg -a -r -l -w0 -c ${cls}`)) || [];
function profile(...types) {
  try { return JSON.parse(sh(`/usr/sbin/system_profiler -json -detailLevel full ${types.join(' ')} 2>/dev/null`)); } catch (e) { return {}; }
}
const info = path => object(sh(`/usr/bin/plutil -convert xml1 -o - ${quote(path + '/Contents/Info.plist')} 2>/dev/null`)) || {};

const VENDORS = { '8086': 'Intel', '10de': 'NVIDIA', '1002': 'AMD', '14e4': 'Broadcom', '106b': 'Apple', '05ac': 'Apple', '1af4': 'Virtio', '144d': 'Samsung', '1b21': 'ASMedia', '1912': 'Renesas', '10ec': 'Realtek', '0bda': 'Realtek', '168c': 'Qualcomm Atheros', '1b73': 'Fresco Logic', '1d6a': 'Marvell', '15b7': 'SanDisk', '046d': 'Logitech' };
const apple = id => /^(com\.apple\.|$)/.test(id);

// What drives a node: the drivers macOS has attached to it, and whether a program has it open.
function drives(node) {
  const kids = node.IORegistryEntryChildren || [];
  return {
    drivers: kids.filter(c => c.CFBundleIdentifier && c.IOProviderClass && !/UserClient|LegacyClient|CompositeDevice/.test(c.IOObjectClass + c.IOClass)).map(c => c.CFBundleIdentifier),
    programs: kids.map(c => /, (.+)$/.exec(c.IOUserClientCreator || '')).filter(Boolean).map(m => m[1]),
  };
}
function every(nodes, test, seen = new Map()) {   // the same node comes out several times: once is enough
  for (const n of nodes || []) {
    if (test(n) && !seen.has(n.IORegistryEntryID)) seen.set(n.IORegistryEntryID, n);
    every(n.IORegistryEntryChildren, test, seen);
  }
  return [...seen.values()];
}

function pciDevices() {
  const NEED = { 1: 'disk', 2: 'net', 3: 'gpu', 4: 'audio' };   // without a driver these do nothing; the rest of the board needs none
  return every(registry('IOPCIDevice'), n => n['class-code'] !== undefined).map(n => {
    const code = number(n['class-code']), vendor = number(n['vendor-id']).toString(16).padStart(4, '0'), id = number(n['device-id']).toString(16).padStart(4, '0');
    const { drivers, programs } = drives(n), kind = code >> 8 === 0x0280 ? 'wifi' : code >> 8 === 0x0c03 ? 'usb' : NEED[code >> 16] || 'board';
    const model = typeof n.model === 'string' && /^([2-7][0-9a-f])+(00)*$/.test(n.model) ? n.model.replace(/../g, h => h === '00' ? '' : String.fromCharCode(parseInt(h, 16))) : '';
    const idle = !drivers.length && !programs.length, bad = idle && (kind !== 'board' || [0, 0xff].includes(code >> 16) && vendor !== '106b');   // 0 and 0xff: it does not say what it is
    return row({ name: model || `${VENDORS[vendor] || 'PCI'} ${kindName(kind)} (${vendor}:${id})`, kind, ids: [`pci:${vendor}:${id}`], drivers, state: bad ? 'missing' : idle ? 'none' : 'ok', internal: !bad && drivers.every(apple) });
  });
}

function usbDevices() {
  return every(registry('IOUSBHostDevice'), n => n.idVendor !== undefined && n.idProduct !== undefined && n.bInterfaceNumber === undefined).map(n => {
    const faces = every(n.IORegistryEntryChildren, c => c.bInterfaceNumber !== undefined && c.idVendor === n.idVendor && c.idProduct === n.idProduct);
    const all = [n, ...faces].map(drives), drivers = [...new Set([].concat(...all.map(a => a.drivers)))], programs = [].concat(...all.map(a => a.programs));
    const vendor = n.idVendor.toString(16).padStart(4, '0'), id = n.idProduct.toString(16).padStart(4, '0');
    const classes = faces.map(f => f.bInterfaceClass), kind = { 1: 'audio', 14: 'camera', 7: 'printer', 8: 'disk', 224: 'bluetooth', 2: 'net' }[classes.find(c => [1, 14, 7, 8, 224, 2].includes(c))] || 'usb';
    const state = drivers.length ? 'ok' : programs.length || !classes.length || classes.every(c => c >= 254) ? 'program' : 'missing';
    const name = [n['USB Vendor Name'] || n.kUSBVendorString, n['USB Product Name'] || n.kUSBProductString || n.IORegistryEntryName].map(plain).filter((s, i, a) => s && s !== 'IOUSBHostDevice' && !(i === 0 && plain(a[1]).startsWith(s))).join(' ') || `USB (${vendor}:${id})`;
    return row({ name, kind, ids: [`usb:${vendor}:${id}`], drivers, state, internal: n.bDeviceClass === 9 && state === 'ok' });   // a hub
  });
}

// The pieces of the Mac by the name people know. Their drivers are Apple's, and come with macOS.
function pieces() {
  const p = profile('SPDisplaysDataType', 'SPAirPortDataType', 'SPBluetoothDataType', 'SPAudioDataType', 'SPCameraDataType', 'SPNVMeDataType', 'SPSerialATADataType', 'SPPrintersDataType', 'SPEthernetDataType'), out = [];
  const add = (kind, name, more = {}) => { if (plain(name)) out.push(row(Object.assign({ name: plain(name), kind, drivers: [''], state: 'ok' }, more))); };
  const firm = v => v ? { firmware: plain(v) } : {};
  for (const g of p.SPDisplaysDataType || []) add('gpu', g.sppci_model || g._name);
  for (const a of p.SPAirPortDataType || []) for (const i of a.spairport_airport_interfaces || []) if (i.spairport_wireless_card_type || i._name === 'en0') add('wifi', /airport_wireless_card_type_airport_extreme/.test(i.spairport_wireless_card_type) ? `AirPort Extreme ${plain((/\(([^)]+)\)/.exec(i.spairport_wireless_card_type) || [])[1])}` : i.spairport_wireless_card_type || 'Wi-Fi', firm(i.spairport_wireless_firmware_version));
  for (const b of p.SPBluetoothDataType || []) { const c = b.controller_properties || {}; if (c.controller_chipset || c.controller_firmwareVersion) add('bluetooth', `Bluetooth ${plain(c.controller_chipset)}`, firm(c.controller_firmwareVersion)); }
  for (const a of p.SPAudioDataType || []) for (const d of a._items || []) if (!/virtual|aggregate/.test(d.coreaudio_device_transport)) add('audio', d._name, { maker: plain(d.coreaudio_device_manufacturer), bus: plain(d.coreaudio_device_transport) });
  for (const c of p.SPCameraDataType || []) add('camera', c._name);
  for (const type of ['SPNVMeDataType', 'SPSerialATADataType']) for (const c of p[type] || []) for (const d of c._items || []) add('disk', d.device_model || d._name, firm(d.device_revision));
  for (const e of p.SPEthernetDataType || []) add('net', e._name);
  for (const i of p.SPPrintersDataType || []) if (i.ppd || i.uri) add('printer', i._name, { drivers: [plain(i.ppd)], version: plain(i.ppdfileversion), from: /airprint|generic/i.test(i.ppd) ? 'Apple' : plain(i.ppd).split(' ')[0] });
  return out;
}

const signer = path => plain((/^Authority=(?:Developer ID Application: )?(.+?)(?: \([A-Z0-9]{10}\))?$/m.exec(sh(`/usr/bin/codesign -dv --verbose=2 ${quote(path)} 2>&1`)) || [])[1]);
const SHIPPED = /^(HighPoint(IOP|RR)|SoftRAID|ArcMSR|ATTO\w+|CalDigitHDProDrv|hp_io_enabler_compound)$/;   // other brands' kexts that macOS itself brings
const isApple = who => /^(Software Signing|Apple |macOS )/.test(who);

// What other brands have added to macOS: system extensions, kernel extensions and sound drivers.
function added(loaded) {
  const out = [], teams = {};
  for (const line of sh('/usr/bin/systemextensionsctl list 2>/dev/null').split('\n')) {
    const m = /^([* \t]*)([A-Z0-9]{10})\s+([\w.-]+) \(([^)]*)\)\s+(.*?)\s+\[(.*)\]\s*$/.exec(line);
    if (!m) continue;
    const [, , team, id, version, name, status] = m;
    if (/terminated|uninstall/.test(status)) continue;   // it is going away
    teams[team] = teams[team] || plain(id.split('.')[1]);
    out.push(row({ name: name || id, kind: 'system', ids: [id], drivers: [id], version: version.split('/')[0], from: teams[team], state: /waiting for user/.test(status) ? 'approve' : /reboot/.test(status) ? 'restart' : /enabled/.test(status) ? 'maker' : 'off', third: true }));
  }
  for (const path of sh('/bin/ls -d /Library/Extensions/*.kext /Library/Audio/Plug-Ins/HAL/*.driver 2>/dev/null; true').split('\n').filter(Boolean)) {
    const i = info(path), id = plain(i.CFBundleIdentifier), who = signer(path), kext = /\.kext$/.test(path);
    if (apple(id) || isApple(who)) continue;
    const running = kext ? loaded[id] : true, name = plain(path.split('/').pop().replace(/\.\w+$/, ''));
    out.push(row({ name, kind: kext ? 'system' : 'audio', ids: [id], drivers: [id], version: plain(running && running !== true ? running : i.CFBundleShortVersionString || i.CFBundleVersion), from: who || plain(id.split('.')[1]), state: running ? 'maker' : 'off', unsigned: !who, third: running || !SHIPPED.test(name), internal: !running && SHIPPED.test(name) }));
  }
  return out;
}

const row = r => Object.assign({ ids: [], drivers: [], version: '', from: '', notes: [], updates: [], internal: false, third: false }, r);

// What Apple offers. «There is nothing» is only believed when Apple says so.
function offers() {
  const text = sh('/usr/sbin/softwareupdate --list 2>&1');
  const list = [];
  for (const m of text.matchAll(/^\s*\* (?:Label: )?(.+)\n\s*(.+)$/gm)) {
    const field = name => plain((new RegExp(`${name}: (.*?)(?:, (?=[A-Z][a-z]+: )|,?\\s*$)`).exec(m[2]) || [])[1]);
    list.push({ label: m[1].trim(), title: field('Title') || plain(m[1]), version: field('Version'), restart: /restart/i.test(m[2]) });
  }
  return { known: list.length > 0 || /No new software available/i.test(text), list: list.filter(u => !/^(Safari|Command Line Tools)/i.test(u.title)) };
}

function report() {
  const loaded = {};
  for (const m of sh('/usr/bin/kmutil showloaded --list-only 2>/dev/null').matchAll(/\s([\w.-]+\.[\w.-]+) \(([\w.]+)\)/g)) loaded[m[1]] = m[2];
  const news = offers(), macos = plain(sh('/usr/bin/sw_vers -productVersion')), hw = ((profile('SPHardwareDataType').SPHardwareDataType) || [{}])[0];
  const bigger = news.list.filter(u => /^macOS/i.test(u.title) && u.version && u.version.split('.')[0] !== macos.split('.')[0]);
  news.list = news.list.filter(u => !bigger.includes(u));
  const system = news.list.filter(u => u.restart), loose = news.list.filter(u => !u.restart), notes = [t('n_apple')];
  const usb = usbDevices(), named = pieces();
  // a USB headset or camera comes by both roads: the one that knows its driver stays
  const twice = named.filter(p => ['audio', 'camera'].includes(p.kind) && usb.some(u => u.name.includes(p.name)));
  const devices = [...named.filter(p => !twice.includes(p)), ...usb, ...pciDevices()], third = added(loaded);
  if (/^0\s*$/.test(sh('/usr/bin/defaults read /Library/Preferences/com.apple.SoftwareUpdate AutomaticCheckEnabled 2>/dev/null; true'))) notes.push(t('n_auto'));
  for (const d of [...devices, ...third]) {
    const own = d.drivers.filter(x => x && !apple(x));
    d.from = d.from || (own.length ? own.map(x => x.split('.')[1]).join(', ') : d.drivers.length ? 'Apple' : '');
    d.version = d.version || own.map(x => loaded[x]).filter(Boolean).join(', ') || (d.from === 'Apple' ? `macOS ${macos}` : '');
    if (d.state === 'ok' && own.length) d.state = 'maker';
    if (d.state === 'ok') d.state = !news.known ? 'unknown' : system.length ? 'system' : 'ok';
    if (d.state === 'system') d.updates = system.map(u => u.label);
    const say = { missing: 'n_missing', program: 'n_program', approve: 'n_approve', restart: 'n_restart', maker: 'n_maker', off: 'n_off' }[d.state];
    if (say) d.notes.push(t(say, d.from));
    if (d.unsigned) d.notes.push(t('n_unsigned'));
  }
  const all = [...third, ...devices, ...loose.map(u => row({ name: u.title, kind: 'other', ids: [`update:${u.label}`], drivers: [''], from: 'Apple', state: 'update', updates: [u.label], fresh: u.version }))];
  const order = ['missing', 'approve', 'restart', 'update', 'system', 'maker', 'unknown', 'program', 'ok', 'off', 'none'], kinds = Object.keys(TEXT.en.k);
  all.sort((a, b) => order.indexOf(a.state) - order.indexOf(b.state) || kinds.indexOf(a.kind) - kinds.indexOf(b.kind) || a.name.localeCompare(b.name));
  if (system.length) notes.push(t('n_macos'));
  if (bigger.length) notes.push(t('n_newer', bigger.map(u => u.title).join(', ')));
  const seen = devices.filter(d => !d.internal), extra = third.filter(d => d.third).length, bad = all.filter(d => ['missing', 'approve'].includes(d.state)).length;
  const text = [bad ? t('s_bad', seen.length, bad) : t('s_all', seen.length), extra && t('s_third', extra), !news.known ? t('s_unknown') : news.list.length ? t('s_new', news.list.map(u => u.title).join(', ')) : t('s_none')].filter(Boolean).join(' ');
  return { system: { macos, build: plain(sh('/usr/bin/sw_vers -buildVersion')), chip: plain(hw.chip_type || sh('/usr/sbin/sysctl -n machdep.cpu.brand_string')), model: plain(hw.machine_name), id: plain(hw.machine_model) }, known: news.known, updates: news.list, notes, summary: { devices: seen.length, problems: bad, updates: news.list.length, text }, devices: all };
}

const stateText = (d, r) => ['update', 'system'].includes(d.state) ? t(d.state, d.fresh || r.updates.filter(u => d.updates.includes(u.label)).map(u => u.title).join(', ')) : t(d.state);

function list(r, all) {
  const out = [`${r.system.model} (${r.system.id}) · ${r.system.chip} · macOS ${r.system.macos} (${r.system.build})`, r.summary.text, ...r.notes.map(n => '! ' + n)];
  for (const d of r.devices) {
    if (d.internal && !all) continue;
    out.push('', `${kindName(d.kind)}: ${plain(d.name)}`, '  ' + [d.drivers.filter(Boolean).join(', '), d.version, d.firmware && `firmware ${d.firmware}`, d.from, stateText(d, r)].map(plain).filter(Boolean).join(' · '), ...d.notes.map(n => '  ' + plain(n)));
  }
  return out.join('\n');
}

function page(r) {
  const color = { missing: 'bad', approve: 'bad', restart: 'warn', update: 'new', system: 'new', none: 'mute', maker: 'mute', off: 'mute', unknown: 'mute', program: 'mute', ok: 'good' };
  const table = rows => `<table><tr>${['device', 'driver', 'version', 'from', 'state'].map(h => `<th>${esc(t(h))}</th>`).join('')}</tr>${rows.map(d => `<tr><td><b>${esc(d.name)}</b><small>${esc(kindName(d.kind))}</small></td><td>${d.drivers.filter(Boolean).map(esc).join('<br>')}</td><td>${esc(d.version)}${d.firmware ? `<small>firmware ${esc(d.firmware)}</small>` : ''}</td><td>${esc(d.from)}</td><td><i class="${color[d.state]}">${esc(stateText(d, r))}</i>${d.notes.map(n => `<small>${esc(n)}</small>`).join('')}</td></tr>`).join('')}</table>`;
  const part = (title, rows) => rows.length ? `<h2>${esc(title)}</h2>${table(rows)}` : '';
  const shown = r.devices.filter(d => !d.third && !d.internal), hidden = r.devices.filter(d => d.internal);
  return `<!DOCTYPE html><html lang="${LANG}" dir="${LANG === 'ar' ? 'rtl' : 'ltr'}"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><meta name="viewport" content="width=device-width"><title>${esc(t('title'))}</title>
<style>:root{color-scheme:light dark}body{font:15px/1.5 -apple-system,sans-serif;max-width:1080px;margin:40px auto;padding:0 20px}h1{margin:0}h2{margin:32px 0 8px;font-size:18px}p{margin:6px 0}table{width:100%;border-collapse:collapse;table-layout:fixed}th:nth-child(3),th:nth-child(4){width:15%}th,td{text-align:start;vertical-align:top;padding:9px 12px 9px 0;border-bottom:1px solid #8884;overflow-wrap:anywhere}th{font-size:12px;opacity:.7}small{display:block;opacity:.7}i{font-style:normal;font-weight:600}.bad{color:#d43c3c}.warn{color:#c77700}.new{color:#2f7cf6}.good{color:#249b57}.mute{opacity:.75}summary{margin-top:32px;cursor:pointer;font-weight:600}</style>
<h1>${esc(t('title'))}</h1><p>${esc(`${r.system.model} · ${r.system.chip} · macOS ${r.system.macos}`)}</p><p><b>${esc(r.summary.text)}</b></p>${r.notes.map(n => `<p>${esc(n)}</p>`).join('')}
${part(t('others'), r.devices.filter(d => d.third))}${part(t('devices'), shown)}${hidden.length ? `<details><summary>${esc(t('internal'))} (${hidden.length})</summary>${table(hidden)}</details>` : ''}<p><small>Omninstall · Qhero · qhero.net</small></p></html>`;
}

const settings = () => sh("/usr/bin/open 'x-apple.systempreferences:com.apple.Software-Update-Settings.extension' || /usr/bin/open 'x-apple.systempreferences:com.apple.preferences.softwareupdate'");

// Installs those labels, through Apple's own updater. Returns what it said.
function install(labels) {
  const root = sh('/usr/bin/id -u').trim() === '0';
  const text = sh(`/usr/sbin/softwareupdate --install ${labels.map(quote).join(' ')} 2>&1; true`, root ? {} : { administratorPrivileges: true });
  const left = text ? offers.raw() : labels;
  return labels.map(l => ({ label: l, ok: !left.includes(l) }));
}
offers.raw = () => [...sh('/usr/sbin/softwareupdate --list 2>&1').matchAll(/^\s*\* (?:Label: )?(.+)$/gm)].map(m => m[1].trim());

function update(r, yes) {
  const loose = r.updates.filter(u => !u.restart), system = r.updates.filter(u => u.restart), out = [];
  if (loose.length) {
    if (!yes) { try { box(t('q_update', loose.map(u => u.title).join(', ')), { buttons: [t('b_close'), t('b_update')], defaultButton: t('b_update'), cancelButton: t('b_close') }); } catch (e) { return t('u_no'); } }
    for (const x of install(loose.map(u => u.label))) out.push(t(x.ok ? 'u_done' : 'u_fail', x.label));
  } else out.push(t('u_none'));
  if (system.length) { out.push(t('s_new', system.map(u => u.title).join(', ')), t('n_macos')); if (!yes) settings(); }
  return out.join('\n');
}

function run(argv) {
  const has = a => (argv || []).includes(a);
  if (!has('--json')) console.log(t('reading'));
  const r = report();
  if (has('--json')) return JSON.stringify(r, null, 1);
  if (has('--list')) return list(r, has('--all'));
  if (has('--update')) return update(r, has('--yes'));
  const path = ObjC.unwrap($.NSTemporaryDirectory()) + 'omninstall-drivers.html';
  $(page(r)).writeToFileAtomicallyEncodingError(path, true, $.NSUTF8StringEncoding, null);
  sh(`/usr/bin/open ${quote(path)}`);
  if (r.updates.length) {
    app.activate();
    const loose = r.updates.some(u => !u.restart), go = loose ? t('b_update') : t('b_settings');
    try { box(r.summary.text + (loose ? '' : '\n\n' + t('n_macos')), { buttons: [t('b_close'), go], defaultButton: go, cancelButton: t('b_close') }); } catch (e) { return t('page', path); }
    return loose ? update(r, false) : (settings(), t('page', path));
  }
  return `${r.summary.text}\n${t('page', path)}`;
}
