<# :
@echo off
rem Copyright (C) 2026 Qhero (https://qhero.net) - No warranty - Additional terms (GPL section 7): LEGAL.md
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Omninstall: the drivers of a PC with Windows 10 or 11. https://github.com/qhero256/omninstall
rem This file is at once a .cmd (these lines) and a PowerShell program (everything below): double-click it.
setlocal
set "OMN_FILE=%~f0"
set "OMN_ARGS=%*"
set "OMN_PS="%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -STA -Command "^& ([scriptblock]::Create([IO.File]::ReadAllText($env:OMN_FILE)))""
if "%~1"=="" (start "Omninstall" /min %OMN_PS%) else (%OMN_PS%)
exit /b %errorlevel%
#>

# What it does, and nothing else:
#   (nothing)          the window: every device, its driver, its version, whose it is and whether there is a newer one
#   --list             the same, in the terminal
#   --json             the same, for other programs
#   --update [ids]     install the new drivers Windows Update offers (all of them, or those), after a safety copy
#   --yes              do not ask before updating          --pause   wait for a key at the end          --all   internal pieces too
# It reads with Windows' own tools (WMI) and updates only through Windows Update: signed drivers, tested for your device.
# It installs nothing of its own, downloads nothing from anywhere else and sends nothing to anybody.

$Text = @{
  es = @{
    title = 'Drivers de tu PC'; reading = 'Leyendo tus dispositivos…'; asking = 'Preguntando a Windows Update qué hay nuevo (puede tardar un par de minutos)…'
    c_device = 'Dispositivo'; c_kind = 'Tipo'; c_version = 'Versión'; c_date = 'Fecha'; c_from = 'De quién es'; c_state = 'Estado'
    ok = 'Al día'; update = 'Hay versión nueva: {0}'; missing = 'Sin driver'; problem = 'No funciona bien (código {0})'; restart = 'Listo al reiniciar'; disabled = 'Desactivado por alguien'; unknown = 'No se sabe si está al día'; system = 'Se actualiza con Windows'; nameless = 'Dispositivo desconocido'; checking = 'Comprobando…'
    s_all = '{0} dispositivos: todos tienen driver.'; s_bad = '{0} dispositivos: {1} con problemas.'; s_new = '{0} con driver nuevo.'; s_none = 'Windows Update no tiene nada más nuevo.'; s_unknown = 'No se ha podido saber si hay drivers nuevos.'
    b_update = 'Actualizar los marcados ({0})'; b_again = 'Volver a mirar'; b_web = 'Web oficial'; b_catalog = 'Buscar su driver'; b_copy = 'Copiar la lista'; b_all = 'Ver también las piezas internas'; copied = 'Copiada'
    n_missing = 'Windows no tiene driver para este dispositivo. Búscalo en el catálogo oficial de Microsoft o en la web de soporte de tu PC.'
    n_problem = 'Windows dice que no funciona bien (código {0}). Prueba a actualizarlo o, en el Administrador de dispositivos, a desinstalarlo y reiniciar.'
    n_disabled = 'Está apagado en el Administrador de dispositivos: ahí se vuelve a encender.'; n_restart = 'Reinicia Windows para terminar.'
    p_system = 'Windows tiene una actualización pendiente que también trae sus propios drivers: {0}. Está en Configuración → Windows Update.'
    n_windows = 'Este driver es de Windows: se actualiza con el sistema.'; n_unsigned = 'Este driver no está firmado: no se puede saber quién lo hizo.'
    n_gpu = 'Con las gráficas, Windows Update suele ir por detrás: lo último está en la web oficial de {0}.'
    n_older = 'Windows Update ofrece otro ({0}), pero no es más nuevo que el tuyo: no hace falta.'
    p_policy = 'En este PC, Windows Update tiene prohibido ofrecer drivers (directiva ExcludeWUDriversInQualityUpdate).'; p_wsus = 'Las actualizaciones de este PC las decide el servidor de tu empresa.'
    p_reboot = 'Windows espera un reinicio para terminar de actualizarse.'; p_error = 'Windows Update no contesta: {0}'
    q_update = "Se van a instalar {0} drivers desde Windows Update:`n`n{1}`n`nAntes se guarda una copia del driver actual y, si Windows lo permite, un punto de restauración. La pantalla puede parpadear o la red cortarse un momento. Al instalarlos aceptas las condiciones de sus fabricantes.`n`n¿Seguimos?"
    u_none = 'No hay drivers que actualizar.'; u_admin = 'Hace falta permiso de administrador. Abre PowerShell como administrador y repite la orden.'; u_no = 'Sin permiso no se cambia nada.'
    u_copy = 'Copia del driver actual: {0}'; u_nocopy = 'No se pudo guardar una copia de {0}: no se actualiza.'; u_point = 'Punto de restauración creado.'; u_nopoint = 'Windows no ha creado un punto de restauración (suele estar apagado): queda la copia del driver.'
    u_down = 'Descargando: {0}'; u_put = 'Instalando: {0}'; u_done = 'Instalado.'; u_fail = 'No se ha instalado (código {0}). El driver que tenías sigue en su sitio.'; u_power = 'Es firmware: enchufa el PC a la corriente y repite.'
    u_broken = '{0} ha dejado de funcionar bien. En el Administrador de dispositivos: clic derecho → Propiedades → Controlador → Revertir.'
    u_end = 'Hecho: {0} instalados, {1} sin instalar.'; u_reboot = 'Reinicia Windows para empezar a usarlos.'; key = 'Pulsa Intro para cerrar.'; yes = '[S/n]'
    k = @{ gpu = 'Gráfica'; wifi = 'Wi-Fi'; net = 'Red'; audio = 'Sonido'; bluetooth = 'Bluetooth'; camera = 'Cámara'; disk = 'Disco'; usb = 'USB'; input = 'Teclado y ratón'; screen = 'Pantalla'; printer = 'Impresora'; reader = 'Huella'; firmware = 'Firmware (BIOS)'; board = 'Pieza interna'; other = 'Otro' }
  }
  en = @{
    title = 'Drivers of your PC'; reading = 'Reading your devices…'; asking = 'Asking Windows Update what is new (it can take a couple of minutes)…'
    c_device = 'Device'; c_kind = 'Type'; c_version = 'Version'; c_date = 'Date'; c_from = 'Whose it is'; c_state = 'State'
    ok = 'Up to date'; update = 'New version: {0}'; missing = 'No driver'; problem = 'Not working well (code {0})'; restart = 'Ready after a restart'; disabled = 'Turned off by somebody'; unknown = 'Not known if up to date'; system = 'Updated with Windows'; nameless = 'Unknown device'; checking = 'Checking…'
    s_all = '{0} devices: all of them have a driver.'; s_bad = '{0} devices: {1} with problems.'; s_new = '{0} with a new driver.'; s_none = 'Windows Update has nothing newer.'; s_unknown = 'It was not possible to know whether there are new drivers.'
    b_update = 'Update the ticked ones ({0})'; b_again = 'Look again'; b_web = 'Official site'; b_catalog = 'Find its driver'; b_copy = 'Copy the list'; b_all = 'Show the internal pieces too'; copied = 'Copied'
    n_missing = 'Windows has no driver for this device. Look for it in the official Microsoft catalogue or on the support site of your PC.'
    n_problem = 'Windows says it is not working well (code {0}). Try updating it or, in Device Manager, uninstalling it and restarting.'
    n_disabled = 'It is turned off in Device Manager: it can be turned on again there.'; n_restart = 'Restart Windows to finish.'
    p_system = 'Windows has an update waiting that also brings its own drivers: {0}. It is in Settings → Windows Update.'
    n_windows = 'This driver belongs to Windows: it is updated with the system.'; n_unsigned = 'This driver is not signed: nobody can tell who made it.'
    n_gpu = 'With graphics cards, Windows Update usually lags behind: the latest is on the official site of {0}.'
    n_older = 'Windows Update offers another one ({0}), but it is not newer than yours: you do not need it.'
    p_policy = 'On this PC, Windows Update is not allowed to offer drivers (policy ExcludeWUDriversInQualityUpdate).'; p_wsus = 'The updates of this PC are decided by the server of your company.'
    p_reboot = 'Windows is waiting for a restart to finish updating.'; p_error = 'Windows Update does not answer: {0}'
    q_update = "{0} drivers are going to be installed from Windows Update:`n`n{1}`n`nFirst, a copy of the current driver is kept and, if Windows allows it, a restore point. The screen may blink or the network drop for a moment. By installing them you accept the terms of their makers.`n`nShall we go on?"
    u_none = 'There are no drivers to update.'; u_admin = 'Administrator permission is needed. Open PowerShell as administrator and repeat the command.'; u_no = 'Without permission nothing is changed.'
    u_copy = 'Copy of the current driver: {0}'; u_nocopy = 'A copy of {0} could not be kept: it is not updated.'; u_point = 'Restore point created.'; u_nopoint = 'Windows did not create a restore point (it is usually turned off): the copy of the driver remains.'
    u_down = 'Downloading: {0}'; u_put = 'Installing: {0}'; u_done = 'Installed.'; u_fail = 'Not installed (code {0}). The driver you had is still in place.'; u_power = 'It is firmware: plug the PC in and try again.'
    u_broken = '{0} has stopped working well. In Device Manager: right click → Properties → Driver → Roll Back.'
    u_end = 'Done: {0} installed, {1} not installed.'; u_reboot = 'Restart Windows to start using them.'; key = 'Press Enter to close.'; yes = '[Y/n]'
    k = @{ gpu = 'Graphics'; wifi = 'Wi-Fi'; net = 'Network'; audio = 'Sound'; bluetooth = 'Bluetooth'; camera = 'Camera'; disk = 'Disk'; usb = 'USB'; input = 'Keyboard and mouse'; screen = 'Screen'; printer = 'Printer'; reader = 'Fingerprint'; firmware = 'Firmware (BIOS)'; board = 'Internal piece'; other = 'Other' }
  }
  pt = @{
    title = 'Drivers do seu PC'; reading = 'Lendo seus dispositivos…'; asking = 'Perguntando ao Windows Update o que há de novo (pode levar alguns minutos)…'
    c_device = 'Dispositivo'; c_kind = 'Tipo'; c_version = 'Versão'; c_date = 'Data'; c_from = 'De quem é'; c_state = 'Estado'
    ok = 'Em dia'; update = 'Há versão nova: {0}'; missing = 'Sem driver'; problem = 'Não funciona bem (código {0})'; restart = 'Pronto após reiniciar'; disabled = 'Desativado por alguém'; unknown = 'Não se sabe se está em dia'; system = 'Atualiza com o Windows'; nameless = 'Dispositivo desconhecido'; checking = 'Verificando…'
    s_all = '{0} dispositivos: todos têm driver.'; s_bad = '{0} dispositivos: {1} com problemas.'; s_new = '{0} com driver novo.'; s_none = 'O Windows Update não tem nada mais novo.'; s_unknown = 'Não foi possível saber se há drivers novos.'
    b_update = 'Atualizar os marcados ({0})'; b_again = 'Verificar de novo'; b_web = 'Site oficial'; b_catalog = 'Procurar o driver'; b_copy = 'Copiar a lista'; b_all = 'Mostrar também as peças internas'; copied = 'Copiada'
    n_missing = 'O Windows não tem driver para este dispositivo. Procure no catálogo oficial da Microsoft ou no site de suporte do seu PC.'
    n_problem = 'O Windows diz que ele não funciona bem (código {0}). Tente atualizá-lo ou, no Gerenciador de Dispositivos, desinstalá-lo e reiniciar.'
    n_disabled = 'Está desligado no Gerenciador de Dispositivos: é lá que se liga de novo.'; n_restart = 'Reinicie o Windows para terminar.'
    p_system = 'O Windows tem uma atualização pendente que também traz seus próprios drivers: {0}. Está em Configurações → Windows Update.'
    n_windows = 'Este driver é do Windows: atualiza junto com o sistema.'; n_unsigned = 'Este driver não é assinado: não dá para saber quem o fez.'
    n_gpu = 'Com placas de vídeo, o Windows Update costuma ficar para trás: o mais recente está no site oficial da {0}.'
    n_older = 'O Windows Update oferece outro ({0}), mas não é mais novo que o seu: não precisa.'
    p_policy = 'Neste PC, o Windows Update está proibido de oferecer drivers (política ExcludeWUDriversInQualityUpdate).'; p_wsus = 'As atualizações deste PC são decididas pelo servidor da sua empresa.'
    p_reboot = 'O Windows espera ser reiniciado para terminar de se atualizar.'; p_error = 'O Windows Update não responde: {0}'
    q_update = "{0} drivers vão ser instalados pelo Windows Update:`n`n{1}`n`nAntes, guarda-se uma cópia do driver atual e, se o Windows permitir, um ponto de restauração. A tela pode piscar ou a rede cair por um momento. Ao instalá-los, você aceita os termos dos fabricantes.`n`nVamos em frente?"
    u_none = 'Não há drivers para atualizar.'; u_admin = 'É preciso permissão de administrador. Abra o PowerShell como administrador e repita o comando.'; u_no = 'Sem permissão, nada é alterado.'
    u_copy = 'Cópia do driver atual: {0}'; u_nocopy = 'Não foi possível guardar uma cópia de {0}: não será atualizado.'; u_point = 'Ponto de restauração criado.'; u_nopoint = 'O Windows não criou um ponto de restauração (costuma estar desligado): fica a cópia do driver.'
    u_down = 'Baixando: {0}'; u_put = 'Instalando: {0}'; u_done = 'Instalado.'; u_fail = 'Não foi instalado (código {0}). O driver que você tinha continua no lugar.'; u_power = 'É firmware: ligue o PC na tomada e tente de novo.'
    u_broken = '{0} deixou de funcionar bem. No Gerenciador de Dispositivos: clique direito → Propriedades → Driver → Reverter Driver.'
    u_end = 'Pronto: {0} instalados, {1} não instalados.'; u_reboot = 'Reinicie o Windows para começar a usá-los.'; key = 'Pressione Enter para fechar.'; yes = '[S/n]'
    k = @{ gpu = 'Vídeo'; wifi = 'Wi-Fi'; net = 'Rede'; audio = 'Som'; bluetooth = 'Bluetooth'; camera = 'Câmera'; disk = 'Disco'; usb = 'USB'; input = 'Teclado e mouse'; screen = 'Tela'; printer = 'Impressora'; reader = 'Impressão digital'; firmware = 'Firmware (BIOS)'; board = 'Peça interna'; other = 'Outro' }
  }
  fr = @{
    title = 'Pilotes de votre PC'; reading = 'Lecture de vos appareils…'; asking = 'Windows Update cherche les nouveautés (cela peut prendre quelques minutes)…'
    c_device = 'Appareil'; c_kind = 'Type'; c_version = 'Version'; c_date = 'Date'; c_from = 'Origine'; c_state = 'État'
    ok = 'À jour'; update = 'Nouvelle version : {0}'; missing = 'Sans pilote'; problem = 'Ne fonctionne pas bien (code {0})'; restart = 'Prêt après un redémarrage'; disabled = 'Désactivé par quelqu''un'; unknown = 'On ne sait pas s''il est à jour'; system = 'Mis à jour avec Windows'; nameless = 'Appareil inconnu'; checking = 'Vérification…'
    s_all = '{0} appareils : tous ont un pilote.'; s_bad = '{0} appareils : {1} avec des problèmes.'; s_new = '{0} avec un nouveau pilote.'; s_none = 'Windows Update n''a rien de plus récent.'; s_unknown = 'Impossible de savoir s''il y a de nouveaux pilotes.'
    b_update = 'Mettre à jour les cochés ({0})'; b_again = 'Vérifier à nouveau'; b_web = 'Site officiel'; b_catalog = 'Chercher son pilote'; b_copy = 'Copier la liste'; b_all = 'Afficher aussi les pièces internes'; copied = 'Copiée'
    n_missing = 'Windows n''a pas de pilote pour cet appareil. Cherchez-le dans le catalogue officiel de Microsoft ou sur le site d''assistance de votre PC.'
    n_problem = 'Windows indique qu''il ne fonctionne pas bien (code {0}). Essayez de le mettre à jour ou, dans le Gestionnaire de périphériques, de le désinstaller puis de redémarrer.'
    n_disabled = 'Il est désactivé dans le Gestionnaire de périphériques : c''est là qu''on le réactive.'; n_restart = 'Redémarrez Windows pour terminer.'
    p_system = 'Windows a une mise à jour en attente qui apporte aussi ses propres pilotes : {0}. Elle est dans Paramètres → Windows Update.'
    n_windows = 'Ce pilote appartient à Windows : il est mis à jour avec le système.'; n_unsigned = 'Ce pilote n''est pas signé : impossible de savoir qui l''a fait.'
    n_gpu = 'Pour les cartes graphiques, Windows Update a souvent du retard : la dernière version est sur le site officiel de {0}.'
    n_older = 'Windows Update en propose un autre ({0}), mais il n''est pas plus récent que le vôtre : inutile de l''installer.'
    p_policy = 'Sur ce PC, Windows Update n''a pas le droit de proposer des pilotes (stratégie ExcludeWUDriversInQualityUpdate).'; p_wsus = 'Les mises à jour de ce PC sont décidées par le serveur de votre entreprise.'
    p_reboot = 'Windows attend un redémarrage pour finir sa mise à jour.'; p_error = 'Windows Update ne répond pas : {0}'
    q_update = "{0} pilotes vont être installés depuis Windows Update :`n`n{1}`n`nAvant cela, une copie du pilote actuel est conservée et, si Windows le permet, un point de restauration est créé. L'écran peut clignoter ou le réseau se couper un instant. En les installant, vous acceptez les conditions de leurs fabricants.`n`nOn continue ?"
    u_none = 'Il n''y a aucun pilote à mettre à jour.'; u_admin = 'Il faut l''autorisation de l''administrateur. Ouvrez PowerShell en tant qu''administrateur et relancez la commande.'; u_no = 'Sans autorisation, rien n''est modifié.'
    u_copy = 'Copie du pilote actuel : {0}'; u_nocopy = 'Impossible de conserver une copie de {0} : il n''est pas mis à jour.'; u_point = 'Point de restauration créé.'; u_nopoint = 'Windows n''a pas créé de point de restauration (c''est souvent désactivé) : il reste la copie du pilote.'
    u_down = 'Téléchargement : {0}'; u_put = 'Installation : {0}'; u_done = 'Installé.'; u_fail = 'Non installé (code {0}). Le pilote que vous aviez est toujours en place.'; u_power = 'C''est un micrologiciel : branchez le PC au secteur et réessayez.'
    u_broken = '{0} ne fonctionne plus bien. Dans le Gestionnaire de périphériques : clic droit → Propriétés → Pilote → Restaurer le pilote.'
    u_end = 'Terminé : {0} installés, {1} non installés.'; u_reboot = 'Redémarrez Windows pour commencer à les utiliser.'; key = 'Appuyez sur Entrée pour fermer.'; yes = '[O/n]'
    k = @{ gpu = 'Carte graphique'; wifi = 'Wi-Fi'; net = 'Réseau'; audio = 'Son'; bluetooth = 'Bluetooth'; camera = 'Caméra'; disk = 'Disque'; usb = 'USB'; input = 'Clavier et souris'; screen = 'Écran'; printer = 'Imprimante'; reader = 'Empreinte digitale'; firmware = 'Micrologiciel (BIOS)'; board = 'Pièce interne'; other = 'Autre' }
  }
  it = @{
    title = 'Driver del tuo PC'; reading = 'Lettura dei tuoi dispositivi…'; asking = 'Chiedo a Windows Update cosa c''è di nuovo (può volerci qualche minuto)…'
    c_device = 'Dispositivo'; c_kind = 'Tipo'; c_version = 'Versione'; c_date = 'Data'; c_from = 'Di chi è'; c_state = 'Stato'
    ok = 'Aggiornato'; update = 'Nuova versione: {0}'; missing = 'Senza driver'; problem = 'Non funziona bene (codice {0})'; restart = 'Pronto dopo un riavvio'; disabled = 'Disattivato da qualcuno'; unknown = 'Non si sa se è aggiornato'; system = 'Si aggiorna con Windows'; nameless = 'Dispositivo sconosciuto'; checking = 'Controllo…'
    s_all = '{0} dispositivi: tutti hanno un driver.'; s_bad = '{0} dispositivi: {1} con problemi.'; s_new = '{0} con un driver nuovo.'; s_none = 'Windows Update non ha niente di più recente.'; s_unknown = 'Non è stato possibile sapere se ci sono driver nuovi.'
    b_update = 'Aggiorna i selezionati ({0})'; b_again = 'Controlla di nuovo'; b_web = 'Sito ufficiale'; b_catalog = 'Cerca il suo driver'; b_copy = 'Copia l''elenco'; b_all = 'Mostra anche i componenti interni'; copied = 'Copiato'
    n_missing = 'Windows non ha un driver per questo dispositivo. Cercalo nel catalogo ufficiale di Microsoft o nel sito di assistenza del tuo PC.'
    n_problem = 'Windows dice che non funziona bene (codice {0}). Prova ad aggiornarlo o, in Gestione dispositivi, a disinstallarlo e riavviare.'
    n_disabled = 'È spento in Gestione dispositivi: è lì che si riaccende.'; n_restart = 'Riavvia Windows per finire.'
    p_system = 'Windows ha un aggiornamento in attesa che porta anche i propri driver: {0}. È in Impostazioni → Windows Update.'
    n_windows = 'Questo driver è di Windows: si aggiorna con il sistema.'; n_unsigned = 'Questo driver non è firmato: non si può sapere chi l''ha fatto.'
    n_gpu = 'Con le schede grafiche, Windows Update di solito resta indietro: l''ultima versione è nel sito ufficiale di {0}.'
    n_older = 'Windows Update ne offre un altro ({0}), ma non è più recente del tuo: non serve.'
    p_policy = 'Su questo PC, Windows Update non può offrire driver (criterio ExcludeWUDriversInQualityUpdate).'; p_wsus = 'Gli aggiornamenti di questo PC li decide il server della tua azienda.'
    p_reboot = 'Windows aspetta un riavvio per finire di aggiornarsi.'; p_error = 'Windows Update non risponde: {0}'
    q_update = "Verranno installati {0} driver da Windows Update:`n`n{1}`n`nPrima si conserva una copia del driver attuale e, se Windows lo permette, un punto di ripristino. Lo schermo può lampeggiare o la rete cadere per un momento. Installandoli accetti le condizioni dei loro produttori.`n`nProseguiamo?"
    u_none = 'Non ci sono driver da aggiornare.'; u_admin = 'Serve il permesso di amministratore. Apri PowerShell come amministratore e ripeti il comando.'; u_no = 'Senza permesso non si cambia niente.'
    u_copy = 'Copia del driver attuale: {0}'; u_nocopy = 'Non è stato possibile conservare una copia di {0}: non viene aggiornato.'; u_point = 'Punto di ripristino creato.'; u_nopoint = 'Windows non ha creato un punto di ripristino (di solito è disattivato): resta la copia del driver.'
    u_down = 'Scaricamento: {0}'; u_put = 'Installazione: {0}'; u_done = 'Installato.'; u_fail = 'Non installato (codice {0}). Il driver che avevi è ancora al suo posto.'; u_power = 'È firmware: collega il PC alla corrente e riprova.'
    u_broken = '{0} non funziona più bene. In Gestione dispositivi: clic destro → Proprietà → Driver → Ripristina driver.'
    u_end = 'Fatto: {0} installati, {1} non installati.'; u_reboot = 'Riavvia Windows per iniziare a usarli.'; key = 'Premi Invio per chiudere.'; yes = '[S/n]'
    k = @{ gpu = 'Grafica'; wifi = 'Wi-Fi'; net = 'Rete'; audio = 'Audio'; bluetooth = 'Bluetooth'; camera = 'Fotocamera'; disk = 'Disco'; usb = 'USB'; input = 'Tastiera e mouse'; screen = 'Schermo'; printer = 'Stampante'; reader = 'Impronta digitale'; firmware = 'Firmware (BIOS)'; board = 'Componente interno'; other = 'Altro' }
  }
  de = @{
    title = 'Treiber deines PCs'; reading = 'Deine Geräte werden gelesen…'; asking = 'Windows Update wird nach Neuem gefragt (das kann ein paar Minuten dauern)…'
    c_device = 'Gerät'; c_kind = 'Art'; c_version = 'Version'; c_date = 'Datum'; c_from = 'Von wem'; c_state = 'Zustand'
    ok = 'Aktuell'; update = 'Neue Version: {0}'; missing = 'Ohne Treiber'; problem = 'Funktioniert nicht richtig (Code {0})'; restart = 'Bereit nach einem Neustart'; disabled = 'Von jemandem deaktiviert'; unknown = 'Unklar, ob aktuell'; system = 'Wird mit Windows aktualisiert'; nameless = 'Unbekanntes Gerät'; checking = 'Wird geprüft…'
    s_all = '{0} Geräte: Alle haben einen Treiber.'; s_bad = '{0} Geräte: {1} mit Problemen.'; s_new = '{0} mit neuem Treiber.'; s_none = 'Windows Update hat nichts Neueres.'; s_unknown = 'Es ließ sich nicht feststellen, ob es neue Treiber gibt.'
    b_update = 'Markierte aktualisieren ({0})'; b_again = 'Erneut prüfen'; b_web = 'Offizielle Website'; b_catalog = 'Treiber suchen'; b_copy = 'Liste kopieren'; b_all = 'Auch interne Bauteile zeigen'; copied = 'Kopiert'
    n_missing = 'Windows hat keinen Treiber für dieses Gerät. Suche ihn im offiziellen Microsoft-Katalog oder auf der Support-Website deines PCs.'
    n_problem = 'Windows meldet, dass es nicht richtig funktioniert (Code {0}). Aktualisiere es oder deinstalliere es im Geräte-Manager und starte neu.'
    n_disabled = 'Es ist im Geräte-Manager deaktiviert: Dort lässt es sich wieder einschalten.'; n_restart = 'Starte Windows neu, um fertig zu werden.'
    p_system = 'Windows hat ein ausstehendes Update, das auch eigene Treiber mitbringt: {0}. Du findest es unter Einstellungen → Windows Update.'
    n_windows = 'Dieser Treiber gehört zu Windows: Er wird mit dem System aktualisiert.'; n_unsigned = 'Dieser Treiber ist nicht signiert: Niemand kann sagen, wer ihn gemacht hat.'
    n_gpu = 'Bei Grafikkarten hinkt Windows Update meist hinterher: Das Neueste gibt es auf der offiziellen Website von {0}.'
    n_older = 'Windows Update bietet einen anderen an ({0}), aber er ist nicht neuer als deiner: Du brauchst ihn nicht.'
    p_policy = 'Auf diesem PC darf Windows Update keine Treiber anbieten (Richtlinie ExcludeWUDriversInQualityUpdate).'; p_wsus = 'Über die Updates dieses PCs entscheidet der Server deiner Firma.'
    p_reboot = 'Windows wartet auf einen Neustart, um das Update abzuschließen.'; p_error = 'Windows Update antwortet nicht: {0}'
    q_update = "{0} Treiber werden über Windows Update installiert:`n`n{1}`n`nVorher wird eine Kopie des jetzigen Treibers aufbewahrt und, wenn Windows es erlaubt, ein Wiederherstellungspunkt erstellt. Der Bildschirm kann flackern oder das Netz kurz ausfallen. Mit der Installation akzeptierst du die Bedingungen der Hersteller.`n`nWeiter?"
    u_none = 'Es gibt keine Treiber zu aktualisieren.'; u_admin = 'Dafür sind Administratorrechte nötig. Öffne PowerShell als Administrator und wiederhole den Befehl.'; u_no = 'Ohne Erlaubnis wird nichts geändert.'
    u_copy = 'Kopie des jetzigen Treibers: {0}'; u_nocopy = 'Von {0} ließ sich keine Kopie aufbewahren: Er wird nicht aktualisiert.'; u_point = 'Wiederherstellungspunkt erstellt.'; u_nopoint = 'Windows hat keinen Wiederherstellungspunkt erstellt (meist ist das ausgeschaltet): Es bleibt die Kopie des Treibers.'
    u_down = 'Wird heruntergeladen: {0}'; u_put = 'Wird installiert: {0}'; u_done = 'Installiert.'; u_fail = 'Nicht installiert (Code {0}). Dein bisheriger Treiber ist noch an seinem Platz.'; u_power = 'Das ist Firmware: Schließe den PC an den Strom an und versuche es noch einmal.'
    u_broken = '{0} funktioniert nicht mehr richtig. Im Geräte-Manager: Rechtsklick → Eigenschaften → Treiber → Vorheriger Treiber.'
    u_end = 'Fertig: {0} installiert, {1} nicht installiert.'; u_reboot = 'Starte Windows neu, um sie zu benutzen.'; key = 'Zum Schließen die Eingabetaste drücken.'; yes = '[J/n]'
    k = @{ gpu = 'Grafik'; wifi = 'WLAN'; net = 'Netzwerk'; audio = 'Ton'; bluetooth = 'Bluetooth'; camera = 'Kamera'; disk = 'Laufwerk'; usb = 'USB'; input = 'Tastatur und Maus'; screen = 'Bildschirm'; printer = 'Drucker'; reader = 'Fingerabdruck'; firmware = 'Firmware (BIOS)'; board = 'Internes Bauteil'; other = 'Sonstiges' }
  }
  ru = @{
    title = 'Драйверы вашего компьютера'; reading = 'Читаю ваши устройства…'; asking = 'Спрашиваю у Windows Update, что нового (может занять пару минут)…'
    c_device = 'Устройство'; c_kind = 'Тип'; c_version = 'Версия'; c_date = 'Дата'; c_from = 'Чей'; c_state = 'Состояние'
    ok = 'Последняя версия'; update = 'Есть новая версия: {0}'; missing = 'Нет драйвера'; problem = 'Работает неправильно (код {0})'; restart = 'Готово после перезагрузки'; disabled = 'Кем-то отключено'; unknown = 'Неизвестно, свежая ли версия'; system = 'Обновляется вместе с Windows'; nameless = 'Неизвестное устройство'; checking = 'Проверка…'
    s_all = 'Устройств: {0}, у всех есть драйвер.'; s_bad = 'Устройств: {0}, с проблемами: {1}.'; s_new = 'С новым драйвером: {0}.'; s_none = 'В Windows Update ничего новее нет.'; s_unknown = 'Не удалось узнать, есть ли новые драйверы.'
    b_update = 'Обновить отмеченные ({0})'; b_again = 'Проверить снова'; b_web = 'Официальный сайт'; b_catalog = 'Найти драйвер'; b_copy = 'Копировать список'; b_all = 'Показать и внутренние детали'; copied = 'Скопировано'
    n_missing = 'В Windows нет драйвера для этого устройства. Поищите его в официальном каталоге Microsoft или на сайте поддержки вашего компьютера.'
    n_problem = 'Windows сообщает, что оно работает неправильно (код {0}). Попробуйте обновить его или удалить в Диспетчере устройств и перезагрузить компьютер.'
    n_disabled = 'Оно отключено в Диспетчере устройств: там же его можно включить снова.'; n_restart = 'Перезагрузите Windows, чтобы закончить.'
    p_system = 'У Windows есть ожидающее обновление, в котором есть и её собственные драйверы: {0}. Оно в разделе Параметры → Центр обновления Windows.'
    n_windows = 'Этот драйвер входит в Windows: он обновляется вместе с системой.'; n_unsigned = 'Этот драйвер не подписан: нельзя узнать, кто его сделал.'
    n_gpu = 'С видеокартами Windows Update обычно отстаёт: самое новое — на официальном сайте {0}.'
    n_older = 'Windows Update предлагает другой ({0}), но он не новее вашего: он не нужен.'
    p_policy = 'На этом компьютере Windows Update запрещено предлагать драйверы (политика ExcludeWUDriversInQualityUpdate).'; p_wsus = 'Обновлениями этого компьютера управляет сервер вашей компании.'
    p_reboot = 'Windows ждёт перезагрузки, чтобы закончить обновление.'; p_error = 'Windows Update не отвечает: {0}'
    q_update = "Из Windows Update будут установлены драйверы ({0}):`n`n{1}`n`nСначала сохраняется копия текущего драйвера и, если Windows позволит, точка восстановления. Экран может мигнуть, а сеть — ненадолго пропасть. Устанавливая их, вы принимаете условия производителей.`n`nПродолжить?"
    u_none = 'Нет драйверов для обновления.'; u_admin = 'Нужны права администратора. Откройте PowerShell от имени администратора и повторите команду.'; u_no = 'Без разрешения ничего не меняется.'
    u_copy = 'Копия текущего драйвера: {0}'; u_nocopy = 'Не удалось сохранить копию {0}: он не обновляется.'; u_point = 'Точка восстановления создана.'; u_nopoint = 'Windows не создала точку восстановления (обычно это выключено): остаётся копия драйвера.'
    u_down = 'Скачивание: {0}'; u_put = 'Установка: {0}'; u_done = 'Установлено.'; u_fail = 'Не установлено (код {0}). Прежний драйвер остался на месте.'; u_power = 'Это прошивка: подключите компьютер к розетке и попробуйте снова.'
    u_broken = '{0} перестало работать правильно. В Диспетчере устройств: правый щелчок → Свойства → Драйвер → Откатить.'
    u_end = 'Готово. Установлено: {0}, не установлено: {1}.'; u_reboot = 'Перезагрузите Windows, чтобы начать ими пользоваться.'; key = 'Нажмите Enter, чтобы закрыть.'; yes = '[Д/н]'
    k = @{ gpu = 'Видеокарта'; wifi = 'Wi-Fi'; net = 'Сеть'; audio = 'Звук'; bluetooth = 'Bluetooth'; camera = 'Камера'; disk = 'Диск'; usb = 'USB'; input = 'Клавиатура и мышь'; screen = 'Экран'; printer = 'Принтер'; reader = 'Отпечаток пальца'; firmware = 'Прошивка (BIOS)'; board = 'Внутренняя деталь'; other = 'Другое' }
  }
  ar = @{
    title = 'تعريفات حاسوبك'; reading = 'جارٍ قراءة أجهزتك…'; asking = 'جارٍ سؤال Windows Update عن الجديد (قد يستغرق ذلك دقيقتين)…'
    c_device = 'الجهاز'; c_kind = 'النوع'; c_version = 'الإصدار'; c_date = 'التاريخ'; c_from = 'لمن هو'; c_state = 'الحالة'
    ok = 'محدَّث'; update = 'يوجد إصدار جديد: {0}'; missing = 'بلا تعريف'; problem = 'لا يعمل جيدًا (الرمز {0})'; restart = 'جاهز بعد إعادة التشغيل'; disabled = 'عطّله شخص ما'; unknown = 'لا يُعرف هل هو محدَّث'; system = 'يُحدَّث مع ويندوز'; nameless = 'جهاز غير معروف'; checking = 'جارٍ الفحص…'
    s_all = '{0} جهازًا: لكل منها تعريف.'; s_bad = '{0} جهازًا: {1} منها فيه مشكلة.'; s_new = '{0} له تعريف جديد.'; s_none = 'ليس لدى Windows Update ما هو أحدث.'; s_unknown = 'تعذّرت معرفة هل توجد تعريفات جديدة.'
    b_update = 'تحديث المحدَّد ({0})'; b_again = 'فحص من جديد'; b_web = 'الموقع الرسمي'; b_catalog = 'البحث عن تعريفه'; b_copy = 'نسخ القائمة'; b_all = 'إظهار القطع الداخلية أيضًا'; copied = 'نُسخت'
    n_missing = 'ليس لدى ويندوز تعريف لهذا الجهاز. ابحث عنه في فهرس مايكروسوفت الرسمي أو في موقع دعم حاسوبك.'
    n_problem = 'يقول ويندوز إنه لا يعمل جيدًا (الرمز {0}). جرّب تحديثه، أو أزل تثبيته من «إدارة الأجهزة» ثم أعد التشغيل.'
    n_disabled = 'هو معطّل في «إدارة الأجهزة»: ومن هناك يُعاد تفعيله.'; n_restart = 'أعد تشغيل ويندوز لإنهاء العمل.'
    p_system = 'لدى ويندوز تحديث منتظر يحمل أيضًا تعريفاته الخاصة: {0}. تجده في الإعدادات ← Windows Update.'
    n_windows = 'هذا التعريف من ويندوز: يُحدَّث مع النظام.'; n_unsigned = 'هذا التعريف غير موقَّع: لا يمكن معرفة من صنعه.'
    n_gpu = 'مع بطاقات الرسوم يتأخر Windows Update عادةً: الأحدث في الموقع الرسمي لشركة {0}.'
    n_older = 'يعرض Windows Update تعريفًا آخر ({0})، لكنه ليس أحدث من تعريفك: لا حاجة إليه.'
    p_policy = 'في هذا الحاسوب، لا يُسمح لـ Windows Update بعرض التعريفات (السياسة ExcludeWUDriversInQualityUpdate).'; p_wsus = 'تحديثات هذا الحاسوب يقررها خادم شركتك.'
    p_reboot = 'ينتظر ويندوز إعادة التشغيل لإنهاء التحديث.'; p_error = 'لا يجيب Windows Update: {0}'
    q_update = "عدد التعريفات التي ستُثبَّت من Windows Update: {0}`n`n{1}`n`nقبل ذلك تُحفظ نسخة من التعريف الحالي، ونقطة استعادة إن سمح ويندوز. قد تومض الشاشة أو تنقطع الشبكة لحظة. بتثبيتها تقبل شروط الشركات المصنِّعة.`n`nهل نتابع؟"
    u_none = 'لا توجد تعريفات لتحديثها.'; u_admin = 'يلزم إذن المسؤول. افتح PowerShell كمسؤول وأعد الأمر.'; u_no = 'لا يتغيّر شيء بلا إذن.'
    u_copy = 'نسخة من التعريف الحالي: {0}'; u_nocopy = 'تعذّر حفظ نسخة من {0}: لن يُحدَّث.'; u_point = 'أُنشئت نقطة استعادة.'; u_nopoint = 'لم ينشئ ويندوز نقطة استعادة (تكون معطّلة عادةً): تبقى نسخة التعريف.'
    u_down = 'جارٍ التنزيل: {0}'; u_put = 'جارٍ التثبيت: {0}'; u_done = 'ثُبّت.'; u_fail = 'لم يُثبَّت (الرمز {0}). التعريف الذي كان لديك ما زال في مكانه.'; u_power = 'هذا برنامج ثابت: صِل الحاسوب بالكهرباء وحاول مجددًا.'
    u_broken = 'لم يعد {0} يعمل جيدًا. في «إدارة الأجهزة»: النقر بالزر الأيمن ← خصائص ← برنامج التشغيل ← استعادة برنامج التشغيل.'
    u_end = 'انتهى: ثُبّت {0}، ولم يُثبَّت {1}.'; u_reboot = 'أعد تشغيل ويندوز لبدء استخدامها.'; key = 'اضغط Enter للإغلاق.'; yes = '[Y/n]'
    k = @{ gpu = 'بطاقة الرسوم'; wifi = 'Wi-Fi'; net = 'الشبكة'; audio = 'الصوت'; bluetooth = 'بلوتوث'; camera = 'الكاميرا'; disk = 'القرص'; usb = 'USB'; input = 'لوحة المفاتيح والفأرة'; screen = 'الشاشة'; printer = 'الطابعة'; reader = 'بصمة الإصبع'; firmware = 'البرنامج الثابت (BIOS)'; board = 'قطعة داخلية'; other = 'غير ذلك' }
  }
  hi = @{
    title = 'आपके PC के ड्राइवर'; reading = 'आपके डिवाइस पढ़े जा रहे हैं…'; asking = 'Windows Update से पूछा जा रहा है कि नया क्या है (कुछ मिनट लग सकते हैं)…'
    c_device = 'डिवाइस'; c_kind = 'प्रकार'; c_version = 'वर्शन'; c_date = 'तारीख'; c_from = 'किसका है'; c_state = 'स्थिति'
    ok = 'अप टू डेट'; update = 'नया वर्शन है: {0}'; missing = 'ड्राइवर नहीं है'; problem = 'ठीक से काम नहीं कर रहा (कोड {0})'; restart = 'रीस्टार्ट के बाद तैयार'; disabled = 'किसी ने बंद किया है'; unknown = 'पता नहीं कि अप टू डेट है या नहीं'; system = 'Windows के साथ अपडेट होता है'; nameless = 'अज्ञात डिवाइस'; checking = 'जाँच हो रही है…'
    s_all = '{0} डिवाइस: सबके पास ड्राइवर है।'; s_bad = '{0} डिवाइस: {1} में समस्या है।'; s_new = '{0} के लिए नया ड्राइवर है।'; s_none = 'Windows Update के पास इससे नया कुछ नहीं है।'; s_unknown = 'पता नहीं चल सका कि नए ड्राइवर हैं या नहीं।'
    b_update = 'चुने हुए अपडेट करें ({0})'; b_again = 'फिर से जाँचें'; b_web = 'आधिकारिक साइट'; b_catalog = 'इसका ड्राइवर खोजें'; b_copy = 'सूची कॉपी करें'; b_all = 'अंदरूनी पुर्ज़े भी दिखाएँ'; copied = 'कॉपी हो गई'
    n_missing = 'Windows के पास इस डिवाइस का ड्राइवर नहीं है। इसे Microsoft के आधिकारिक कैटलॉग में या अपने PC की सपोर्ट साइट पर खोजें।'
    n_problem = 'Windows का कहना है कि यह ठीक से काम नहीं कर रहा (कोड {0})। इसे अपडेट करके देखें, या डिवाइस मैनेजर में इसे अनइंस्टॉल करके PC फिर से चालू करें।'
    n_disabled = 'यह डिवाइस मैनेजर में बंद है: वहीं से इसे फिर चालू किया जा सकता है।'; n_restart = 'काम पूरा करने के लिए Windows फिर से चालू करें।'
    p_system = 'Windows का एक अपडेट बाकी है जो अपने ड्राइवर भी लाता है: {0}। यह सेटिंग्स → Windows Update में है।'
    n_windows = 'यह ड्राइवर Windows का है: सिस्टम के साथ अपडेट होता है।'; n_unsigned = 'इस ड्राइवर पर हस्ताक्षर नहीं है: पता नहीं चल सकता कि इसे किसने बनाया।'
    n_gpu = 'ग्राफ़िक्स कार्ड के मामले में Windows Update अक्सर पीछे रहता है: सबसे नया {0} की आधिकारिक साइट पर है।'
    n_older = 'Windows Update दूसरा ड्राइवर दे रहा है ({0}), पर वह आपके वाले से नया नहीं है: उसकी ज़रूरत नहीं।'
    p_policy = 'इस PC पर Windows Update को ड्राइवर देने की अनुमति नहीं है (नीति ExcludeWUDriversInQualityUpdate)।'; p_wsus = 'इस PC के अपडेट आपकी कंपनी का सर्वर तय करता है।'
    p_reboot = 'अपडेट पूरा करने के लिए Windows को रीस्टार्ट का इंतज़ार है।'; p_error = 'Windows Update जवाब नहीं दे रहा: {0}'
    q_update = "Windows Update से {0} ड्राइवर इंस्टॉल होंगे:`n`n{1}`n`nपहले मौजूदा ड्राइवर की कॉपी रखी जाती है और, अगर Windows अनुमति दे, तो एक रीस्टोर पॉइंट बनता है। स्क्रीन झपक सकती है या नेटवर्क थोड़ी देर के लिए जा सकता है। इन्हें इंस्टॉल करके आप इनके निर्माताओं की शर्तें स्वीकार करते हैं।`n`nआगे बढ़ें?"
    u_none = 'अपडेट करने के लिए कोई ड्राइवर नहीं है।'; u_admin = 'एडमिनिस्ट्रेटर की अनुमति चाहिए। PowerShell को एडमिनिस्ट्रेटर के रूप में खोलें और कमांड दोहराएँ।'; u_no = 'अनुमति के बिना कुछ नहीं बदला जाता।'
    u_copy = 'मौजूदा ड्राइवर की कॉपी: {0}'; u_nocopy = '{0} की कॉपी नहीं रखी जा सकी: इसे अपडेट नहीं किया जाएगा।'; u_point = 'रीस्टोर पॉइंट बन गया।'; u_nopoint = 'Windows ने रीस्टोर पॉइंट नहीं बनाया (यह अक्सर बंद रहता है): ड्राइवर की कॉपी मौजूद है।'
    u_down = 'डाउनलोड हो रहा है: {0}'; u_put = 'इंस्टॉल हो रहा है: {0}'; u_done = 'इंस्टॉल हो गया।'; u_fail = 'इंस्टॉल नहीं हुआ (कोड {0})। आपका पुराना ड्राइवर अपनी जगह पर ही है।'; u_power = 'यह फ़र्मवेयर है: PC को बिजली से जोड़ें और फिर कोशिश करें।'
    u_broken = '{0} ने ठीक से काम करना बंद कर दिया है। डिवाइस मैनेजर में: राइट क्लिक → गुण → ड्राइवर → ड्राइवर रोल बैक करें।'
    u_end = 'पूरा हुआ: {0} इंस्टॉल हुए, {1} इंस्टॉल नहीं हुए।'; u_reboot = 'इन्हें इस्तेमाल करने के लिए Windows फिर से चालू करें।'; key = 'बंद करने के लिए Enter दबाएँ।'; yes = '[Y/n]'
    k = @{ gpu = 'ग्राफ़िक्स'; wifi = 'Wi-Fi'; net = 'नेटवर्क'; audio = 'साउंड'; bluetooth = 'ब्लूटूथ'; camera = 'कैमरा'; disk = 'डिस्क'; usb = 'USB'; input = 'कीबोर्ड और माउस'; screen = 'स्क्रीन'; printer = 'प्रिंटर'; reader = 'फ़िंगरप्रिंट'; firmware = 'फ़र्मवेयर (BIOS)'; board = 'अंदरूनी पुर्ज़ा'; other = 'अन्य' }
  }
  ja = @{
    title = 'この PC のドライバー'; reading = 'デバイスを読み取っています…'; asking = 'Windows Update に新しいものを問い合わせています (数分かかることがあります)…'
    c_device = 'デバイス'; c_kind = '種類'; c_version = 'バージョン'; c_date = '日付'; c_from = '提供元'; c_state = '状態'
    ok = '最新'; update = '新しいバージョンあり: {0}'; missing = 'ドライバーなし'; problem = '正しく動いていません (コード {0})'; restart = '再起動後に使用可能'; disabled = 'だれかが無効にしました'; unknown = '最新かどうか不明'; system = 'Windows と一緒に更新されます'; nameless = '不明なデバイス'; checking = '確認中…'
    s_all = '{0} 台のデバイス: すべてにドライバーがあります。'; s_bad = '{0} 台のデバイス: {1} 台に問題があります。'; s_new = '{0} 台に新しいドライバーがあります。'; s_none = 'Windows Update にこれより新しいものはありません。'; s_unknown = '新しいドライバーがあるかどうか確認できませんでした。'
    b_update = 'チェックしたものを更新 ({0})'; b_again = 'もう一度確認'; b_web = '公式サイト'; b_catalog = 'ドライバーを探す'; b_copy = '一覧をコピー'; b_all = '内部の部品も表示'; copied = 'コピーしました'
    n_missing = 'Windows にはこのデバイス用のドライバーがありません。Microsoft の公式カタログか、お使いの PC のサポートサイトで探してください。'
    n_problem = 'Windows によると正しく動いていません (コード {0})。更新するか、デバイス マネージャーでアンインストールしてから再起動してみてください。'
    n_disabled = 'デバイス マネージャーで無効になっています。そこで有効に戻せます。'; n_restart = '完了するには Windows を再起動してください。'
    p_system = 'Windows 自身のドライバーも含む更新が待機中です: {0}。設定 → Windows Update にあります。'
    n_windows = 'これは Windows のドライバーです。システムと一緒に更新されます。'; n_unsigned = 'このドライバーには署名がないため、だれが作ったのかわかりません。'
    n_gpu = 'グラフィックスの場合、Windows Update は遅れがちです。最新版は {0} の公式サイトにあります。'
    n_older = 'Windows Update は別のドライバー ({0}) を提示していますが、今のものより新しくないので不要です。'
    p_policy = 'この PC では、Windows Update によるドライバーの提供が禁止されています (ポリシー ExcludeWUDriversInQualityUpdate)。'; p_wsus = 'この PC の更新は会社のサーバーが管理しています。'
    p_reboot = 'Windows は更新を完了するための再起動を待っています。'; p_error = 'Windows Update が応答しません: {0}'
    q_update = "Windows Update から {0} 個のドライバーをインストールします:`n`n{1}`n`n先に今のドライバーのコピーを保存し、Windows が許可すれば復元ポイントも作ります。画面がちらついたり、ネットワークが一瞬切れたりすることがあります。インストールすると、各メーカーの条件に同意したことになります。`n`n続けますか？"
    u_none = '更新するドライバーはありません。'; u_admin = '管理者の許可が必要です。PowerShell を管理者として開き、もう一度コマンドを実行してください。'; u_no = '許可がなければ何も変更しません。'
    u_copy = '今のドライバーのコピー: {0}'; u_nocopy = '{0} のコピーを保存できなかったため、更新しません。'; u_point = '復元ポイントを作成しました。'; u_nopoint = 'Windows は復元ポイントを作成しませんでした (たいてい無効になっています)。ドライバーのコピーは残ります。'
    u_down = 'ダウンロード中: {0}'; u_put = 'インストール中: {0}'; u_done = 'インストールしました。'; u_fail = 'インストールできませんでした (コード {0})。これまでのドライバーはそのまま残っています。'; u_power = 'これはファームウェアです。PC を電源につないで、もう一度試してください。'
    u_broken = '{0} が正しく動かなくなりました。デバイス マネージャーで: 右クリック → プロパティ → ドライバー → ドライバーを元に戻す。'
    u_end = '完了: {0} 個をインストール、{1} 個は未インストール。'; u_reboot = '使い始めるには Windows を再起動してください。'; key = '閉じるには Enter キーを押してください。'; yes = '[Y/n]'
    k = @{ gpu = 'グラフィックス'; wifi = 'Wi-Fi'; net = 'ネットワーク'; audio = 'サウンド'; bluetooth = 'Bluetooth'; camera = 'カメラ'; disk = 'ディスク'; usb = 'USB'; input = 'キーボードとマウス'; screen = '画面'; printer = 'プリンター'; reader = '指紋'; firmware = 'ファームウェア (BIOS)'; board = '内部の部品'; other = 'その他' }
  }
  ko = @{
    title = '내 PC의 드라이버'; reading = '장치를 읽는 중…'; asking = 'Windows Update에 새로운 것이 있는지 묻는 중(몇 분 걸릴 수 있음)…'
    c_device = '장치'; c_kind = '종류'; c_version = '버전'; c_date = '날짜'; c_from = '제공자'; c_state = '상태'
    ok = '최신 상태'; update = '새 버전 있음: {0}'; missing = '드라이버 없음'; problem = '제대로 작동하지 않음(코드 {0})'; restart = '다시 시작하면 준비됨'; disabled = '누군가 사용 안 함으로 설정함'; unknown = '최신인지 알 수 없음'; system = 'Windows와 함께 업데이트됨'; nameless = '알 수 없는 장치'; checking = '확인 중…'
    s_all = '장치 {0}개: 모두 드라이버가 있습니다.'; s_bad = '장치 {0}개: {1}개에 문제가 있습니다.'; s_new = '새 드라이버가 있는 장치: {0}개.'; s_none = 'Windows Update에 더 새로운 것이 없습니다.'; s_unknown = '새 드라이버가 있는지 알 수 없었습니다.'
    b_update = '선택한 항목 업데이트({0})'; b_again = '다시 확인'; b_web = '공식 사이트'; b_catalog = '드라이버 찾기'; b_copy = '목록 복사'; b_all = '내부 부품도 표시'; copied = '복사됨'
    n_missing = 'Windows에 이 장치용 드라이버가 없습니다. Microsoft 공식 카탈로그나 PC의 지원 사이트에서 찾아보세요.'
    n_problem = 'Windows에 따르면 제대로 작동하지 않습니다(코드 {0}). 업데이트해 보거나, 장치 관리자에서 제거한 뒤 다시 시작해 보세요.'
    n_disabled = '장치 관리자에서 꺼져 있습니다. 거기서 다시 켤 수 있습니다.'; n_restart = '마치려면 Windows를 다시 시작하세요.'
    p_system = 'Windows 자체 드라이버도 포함된 업데이트가 대기 중입니다: {0}. 설정 → Windows Update에 있습니다.'
    n_windows = '이 드라이버는 Windows의 것입니다. 시스템과 함께 업데이트됩니다.'; n_unsigned = '이 드라이버는 서명되지 않아 누가 만들었는지 알 수 없습니다.'
    n_gpu = '그래픽 카드의 경우 Windows Update는 보통 늦습니다. 최신 버전은 {0} 공식 사이트에 있습니다.'
    n_older = 'Windows Update가 다른 드라이버({0})를 제안하지만, 지금 것보다 새롭지 않아 필요 없습니다.'
    p_policy = '이 PC에서는 Windows Update가 드라이버를 제공할 수 없습니다(정책 ExcludeWUDriversInQualityUpdate).'; p_wsus = '이 PC의 업데이트는 회사 서버가 결정합니다.'
    p_reboot = 'Windows가 업데이트를 마치기 위해 다시 시작을 기다리고 있습니다.'; p_error = 'Windows Update가 응답하지 않습니다: {0}'
    q_update = "Windows Update에서 드라이버 {0}개를 설치합니다:`n`n{1}`n`n먼저 현재 드라이버의 사본을 보관하고, Windows가 허용하면 복원 지점도 만듭니다. 화면이 깜박이거나 네트워크가 잠시 끊길 수 있습니다. 설치하면 제조사의 약관에 동의하는 것입니다.`n`n계속할까요?"
    u_none = '업데이트할 드라이버가 없습니다.'; u_admin = '관리자 권한이 필요합니다. PowerShell을 관리자 권한으로 열고 명령을 다시 실행하세요.'; u_no = '허락 없이는 아무것도 바꾸지 않습니다.'
    u_copy = '현재 드라이버의 사본: {0}'; u_nocopy = '{0}의 사본을 보관할 수 없어 업데이트하지 않습니다.'; u_point = '복원 지점을 만들었습니다.'; u_nopoint = 'Windows가 복원 지점을 만들지 않았습니다(보통 꺼져 있음). 드라이버 사본은 남아 있습니다.'
    u_down = '다운로드 중: {0}'; u_put = '설치 중: {0}'; u_done = '설치했습니다.'; u_fail = '설치하지 못했습니다(코드 {0}). 쓰던 드라이버는 그대로 있습니다.'; u_power = '펌웨어입니다. PC를 전원에 연결하고 다시 시도하세요.'
    u_broken = '{0}이(가) 제대로 작동하지 않게 되었습니다. 장치 관리자에서: 마우스 오른쪽 클릭 → 속성 → 드라이버 → 드라이버 롤백.'
    u_end = '완료: {0}개 설치됨, {1}개 설치 안 됨.'; u_reboot = '사용하려면 Windows를 다시 시작하세요.'; key = '닫으려면 Enter 키를 누르세요.'; yes = '[Y/n]'
    k = @{ gpu = '그래픽'; wifi = 'Wi-Fi'; net = '네트워크'; audio = '소리'; bluetooth = '블루투스'; camera = '카메라'; disk = '디스크'; usb = 'USB'; input = '키보드와 마우스'; screen = '화면'; printer = '프린터'; reader = '지문'; firmware = '펌웨어(BIOS)'; board = '내부 부품'; other = '기타' }
  }
  zh = @{
    title = '您电脑的驱动'; reading = '正在读取您的设备…'; asking = '正在向 Windows Update 查询更新（可能需要几分钟）…'
    c_device = '设备'; c_kind = '类型'; c_version = '版本'; c_date = '日期'; c_from = '来自'; c_state = '状态'
    ok = '已是最新'; update = '有新版本：{0}'; missing = '没有驱动'; problem = '工作不正常（代码 {0}）'; restart = '重启后可用'; disabled = '已被人停用'; unknown = '不确定是否最新'; system = '随 Windows 更新'; nameless = '未知设备'; checking = '正在检查…'
    s_all = '{0} 个设备：都有驱动。'; s_bad = '{0} 个设备：{1} 个有问题。'; s_new = '{0} 个有新驱动。'; s_none = 'Windows Update 没有更新的内容。'; s_unknown = '无法确定是否有新驱动。'
    b_update = '更新所选（{0}）'; b_again = '重新检查'; b_web = '官方网站'; b_catalog = '查找驱动'; b_copy = '复制列表'; b_all = '同时显示内部部件'; copied = '已复制'
    n_missing = 'Windows 没有此设备的驱动。请在微软官方目录或您电脑的支持网站上查找。'
    n_problem = 'Windows 表示它工作不正常（代码 {0}）。请尝试更新它，或在设备管理器中卸载它并重启。'
    n_disabled = '它在设备管理器中已停用：可以在那里重新启用。'; n_restart = '请重启 Windows 以完成。'
    p_system = 'Windows 有一个待安装的更新，其中也包含它自己的驱动：{0}。位置：设置 → Windows 更新。'
    n_windows = '此驱动属于 Windows：随系统一起更新。'; n_unsigned = '此驱动没有签名：无法得知是谁制作的。'
    n_gpu = '对于显卡，Windows Update 通常较慢：最新版本在 {0} 的官方网站上。'
    n_older = 'Windows Update 提供了另一个（{0}），但不比您现有的新：不需要安装。'
    p_policy = '在这台电脑上，Windows Update 不允许提供驱动（策略 ExcludeWUDriversInQualityUpdate）。'; p_wsus = '这台电脑的更新由您公司的服务器决定。'
    p_reboot = 'Windows 正在等待重启以完成更新。'; p_error = 'Windows Update 没有响应：{0}'
    q_update = "将从 Windows Update 安装 {0} 个驱动：`n`n{1}`n`n安装前会保存当前驱动的副本，如果 Windows 允许，还会创建还原点。屏幕可能会闪烁，网络可能会短暂中断。安装即表示您接受其制造商的条款。`n`n要继续吗？"
    u_none = '没有需要更新的驱动。'; u_admin = '需要管理员权限。请以管理员身份打开 PowerShell 并重新运行命令。'; u_no = '未经许可，不会更改任何内容。'
    u_copy = '当前驱动的副本：{0}'; u_nocopy = '无法保存 {0} 的副本：不进行更新。'; u_point = '已创建还原点。'; u_nopoint = 'Windows 没有创建还原点（通常是关闭的）：驱动的副本仍然保留。'
    u_down = '正在下载：{0}'; u_put = '正在安装：{0}'; u_done = '已安装。'; u_fail = '未安装（代码 {0}）。您原来的驱动仍在原处。'; u_power = '这是固件：请给电脑接上电源后重试。'
    u_broken = '{0} 不再正常工作。在设备管理器中：右键单击 → 属性 → 驱动程序 → 回退驱动程序。'
    u_end = '完成：已安装 {0} 个，未安装 {1} 个。'; u_reboot = '请重启 Windows 以开始使用。'; key = '按 Enter 键关闭。'; yes = '[Y/n]'
    k = @{ gpu = '显卡'; wifi = 'Wi-Fi'; net = '网络'; audio = '声音'; bluetooth = '蓝牙'; camera = '摄像头'; disk = '磁盘'; usb = 'USB'; input = '键盘和鼠标'; screen = '屏幕'; printer = '打印机'; reader = '指纹'; firmware = '固件（BIOS）'; board = '内部部件'; other = '其他' }
  }
}
$Lang = if ($env:OMN_LANG) { $env:OMN_LANG } else { (Get-UICulture).TwoLetterISOLanguageName }
if (-not $Text.ContainsKey($Lang)) { $Lang = 'en' }
$Makers = @(   # the official page of each maker; for the graphics card, by the owner of its driver
  @('NVIDIA', 'https://www.nvidia.com/en-us/drivers/'), @('AMD|Advanced Micro Devices', 'https://www.amd.com/en/support/download/drivers.html'), @('Intel', 'https://www.intel.com/content/www/us/en/support/detect.html'),
  @('Dell|Alienware', 'https://www.dell.com/support/home'), @('^HP|Hewlett', 'https://support.hp.com/drivers'), @('Lenovo', 'https://pcsupport.lenovo.com'), @('ASUS', 'https://www.asus.com/support/download-center/'),
  @('Acer', 'https://www.acer.com/support'), @('Micro-Star|MSI', 'https://www.msi.com/support/download'), @('Gigabyte', 'https://www.gigabyte.com/Support'))

function T([string]$key) { $s = $Text[$Lang][$key]; if (-not $s) { $s = $Text.en[$key] }; if ($args.Count) { $s -f $args } else { $s } }

# A device writes its own name: it must not move the cursor of a terminal nor break a line.
function Plain($s) { (([string]$s) -replace '[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+', ' ').Trim() }

function Site([string]$maker) { foreach ($m in $Makers) { if ($maker -match $m[0]) { return $m[1] } } }

function Kind($class, $name) {
  switch -Regex ($class) {
    '^Display$' { return 'gpu' }
    '^Net$' { if ($name -match 'wi-?fi|wireless|wlan|802\.11') { return 'wifi' } else { return 'net' } }
    '^(MEDIA|AudioEndpoint|AudioProcessingObject)$' { return 'audio' }
    '^Bluetooth' { return 'bluetooth' }
    '^(Camera|Image)$' { return 'camera' }
    '^(DiskDrive|HDC|SCSIAdapter|CDROM|MTD|SDHost|WPD)$' { return 'disk' }
    '^(USB|USBDevice)$' { return 'usb' }
    '^(Keyboard|Mouse|HIDClass)$' { return 'input' }
    '^Monitor$' { return 'screen' }
    '^(Printer|PrintQueue)$' { return 'printer' }
    '^Biometric$' { return 'reader' }
    '^Firmware$' { return 'firmware' }
    '^(System|Computer|Processor|Volume|VolumeSnapshot|SoftwareDevice|SoftwareComponent|Battery|SecurityDevices|LegacyDriver|Extension)$' { return 'board' }
  }
  'other'
}

# Every device Windows sees, with the driver it uses. It needs no special permission.
function Get-Devices {
  $signed = @{}
  foreach ($d in Get-CimInstance Win32_PnPSignedDriver) { if ($d.DeviceID) { $signed[$d.DeviceID] = $d } }
  foreach ($e in Get-CimInstance Win32_PnPEntity) {
    $code = [int]$e.ConfigManagerErrorCode
    if ($e.Present -eq $false -or $code -eq 45) { continue }   # not plugged in now
    $s = $signed[$e.DeviceID]
    $hw = @(@($e.HardwareID) + @($e.CompatibleID) | Where-Object { $_ })
    $name = Plain $e.Name; if (-not $name) { $name = Plain $e.Description }; if (-not $name) { $name = '{0} ({1})' -f (T nameless), (Plain ($hw + $e.DeviceID)[0]) }
    $from = Plain $s.DriverProviderName
    $kind = Kind $e.PNPClass $name
    $bus = ($e.DeviceID -split '\\')[0]
    $version = Plain $s.DriverVersion
    $friendly = ''   # NVIDIA calls 31.0.15.5222 «552.22»
    if ($kind -eq 'gpu' -and $from -match 'NVIDIA' -and ($version -replace '\D', '') -match '(\d{3})(\d\d)$') { $friendly = "$($matches[1]).$($matches[2])" }
    $state = switch ($code) { 0 { 'ok' } 28 { 'missing' } 14 { 'restart' } 22 { 'disabled' } default { 'problem' } }
    $notes = @(switch ($state) { 'missing' { T n_missing } 'problem' { T n_problem $code } 'disabled' { T n_disabled } 'restart' { T n_restart } })
    if ($s -and $s.IsSigned -eq $false -and $from) { $notes += T n_unsigned }
    $link = ''
    if ($state -in 'missing', 'problem') {
      $id = $hw | Where-Object { $_ -match '^(PCI\\VEN_\w+&DEV_\w+|USB\\VID_\w+&PID_\w+|HDAUDIO\\FUNC_\w+&VEN_\w+&DEV_\w+|ACPI\\\w+)' } | Select-Object -First 1
      if ($id) { $null = $id -match '^(PCI\\VEN_\w+&DEV_\w+|USB\\VID_\w+&PID_\w+|HDAUDIO\\FUNC_\w+&VEN_\w+&DEV_\w+|ACPI\\\w+)'; $link = 'https://www.catalog.update.microsoft.com/Search.aspx?q=' + [uri]::EscapeDataString($matches[0]) }
    } elseif ($kind -eq 'gpu' -and $from -and $from -ne 'Microsoft') { $link = Site $from; if ($link) { $notes += T n_gpu $from } }
    $ours = ($from -and $from -notmatch '^\(?(Microsoft|Standard)') -or $s.InfName -like 'oem*.inf'   # brought by a maker, not by Windows
    if ($state -eq 'ok' -and -not $ours) { $notes += T n_windows }
    [pscustomobject]@{
      id = $e.DeviceID; name = $name; kind = $kind; class = [string]$e.PNPClass; code = $code; status = $state; version = $version; friendly = $friendly
      date = $(if ($s.DriverDate -and $ours) { $s.DriverDate.ToString('yyyy-MM-dd') } else { '' }); from = $from; inf = [string]$s.InfName; signed = [bool]$s.IsSigned; service = [string]$e.Service
      hardware = $hw; windows = -not $ours; updates = @(); notes = $notes; link = $link
      internal = $state -eq 'ok' -and ($bus -in 'SWD', 'STORAGE', 'HTREE', 'UMB', 'ACPI_HAL' -or $kind -eq 'board' -or ((-not $ours) -and ($bus -eq 'ROOT' -or $bus -in 'ACPI', 'VMBUS' -and $kind -notin 'gpu', 'net', 'disk')))
    }
  }
}

# What Windows Update offers and is not installed. Through its own service: the same one as Settings.
function Search-Windows([string]$criteria = 'IsInstalled=0 and IsHidden=0') {
  $session = New-Object -ComObject Microsoft.Update.Session
  $session.ClientApplicationID = 'Omninstall'
  $r = $session.CreateUpdateSearcher().Search($criteria)
  if ($r.ResultCode -ne 2) { throw "ResultCode $($r.ResultCode)" }
  $all = @($r.Updates | ForEach-Object { $_ })
  # an update of Windows itself says the build it takes it to, in every language: «… (KB5072033) (26100.7462)»
  @{ session = $session; all = $all; updates = @($all | Where-Object { $_.Type -eq 2 }); system = @($all | Where-Object { $_.Type -eq 1 -and $_.Title -match '\(\d{5}\.\d+\)' } | ForEach-Object { Plain $_.Title }) }
}

function Get-Offer($u) {
  $hw = @($u.DriverHardwareID); try { $hw += @($u.WindowsDriverUpdateEntries | ForEach-Object { $_.DriverHardwareID }) } catch { }
  $v = [regex]::Matches([string]$u.Title, '\d+(\.\d+){2,3}')
  [pscustomobject]@{
    id = [string]$u.Identity.UpdateID; title = Plain $u.Title; class = [string]$u.DriverClass; version = $(if ($v.Count) { $v[$v.Count - 1].Value } else { '' })
    date = $(if ($u.DriverVerDate) { ([datetime]$u.DriverVerDate).ToString('yyyy-MM-dd') } else { '' }); hardware = @($hw | Where-Object { $_ } | Select-Object -Unique); size = [long]$u.MaxDownloadSize
  }
}

# Windows prefers the driver with the latest date and, if they tie, the highest version: the same rule here.
function Newer($offer, $device) {
  if ($device.status -ne 'ok' -or $offer.class -in 'Extension', 'SoftwareComponent', 'Firmware' -or -not $device.date -or -not $offer.date) { return $true }
  if ($offer.date -ne $device.date) { return $offer.date -gt $device.date }
  $a = $null; $b = $null
  if ([version]::TryParse($offer.version, [ref]$a) -and [version]::TryParse($device.version, [ref]$b)) { return $a -gt $b }
  $true
}

# Join both lists. An offer for a device that is not in the list is shown too: nothing Windows says is hidden.
function Join-Offers($devices, $offers, [bool]$known, $system = @()) {
  $left = @{}; foreach ($o in $offers) { $left[$o.id] = $o }
  foreach ($d in $devices) {
    $mine = @($offers | Where-Object { @($_.hardware | Where-Object { $d.hardware -contains $_ }).Count })
    foreach ($o in $mine) {
      $left.Remove($o.id)
      if (Newer $o $d) { $d.updates = @($d.updates) + $o } else { $d.notes = @($d.notes) + (T n_older $o.title) }
    }
    if (@($d.updates).Count) { $d.internal = $false; if ($d.status -eq 'ok') { $d.status = 'update' } }
    elseif ($d.status -eq 'ok' -and $d.windows -and @($system).Count) { $d.status = 'system' }
    elseif ($d.status -eq 'ok' -and -not $known) { $d.status = 'unknown' }
    $d
  }
  foreach ($o in $left.Values) {
    [pscustomobject]@{ id = "update:$($o.id)"; name = $o.title; kind = Kind $o.class $o.title; class = $o.class; code = 0; status = 'update'; version = ''; friendly = ''; date = ''; from = ''; inf = ''; signed = $true; service = ''
      hardware = $o.hardware; windows = $false; updates = @($o); notes = @(); link = ''; internal = $false }
  }
}

function Get-Updates {
  $notes = @(); $known = $true; $offers = @(); $system = @()
  $policy = Get-ItemProperty 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate' -ErrorAction SilentlyContinue
  $auto = Get-ItemProperty 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU' -ErrorAction SilentlyContinue
  if ($policy.ExcludeWUDriversInQualityUpdate -eq 1) { $known = $false; $notes += T p_policy }
  if ($auto.UseWUServer -eq 1) { $notes += T p_wsus }
  if (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') { $notes += T p_reboot }
  try { $found = Search-Windows; $offers = @($found.updates | ForEach-Object { Get-Offer $_ }); $system = @($found.system); if ($system.Count) { $notes += T p_system ($system -join ', ') } }
  catch { $known = $false; $notes += T p_error ('{0} (0x{1:X8})' -f (Plain $_.Exception.Message), $_.Exception.HResult) }
  [pscustomobject]@{ offers = $offers; known = $known; system = $system; notes = $notes }
}

function State($d) {
  switch ($d.status) {
    'update' { T update $((@($d.updates | ForEach-Object { if ($_.version) { $_.version } else { $_.date } }) | Select-Object -Unique) -join ', ') }
    'problem' { T problem $d.code }
    default { T $d.status }
  }
}

function Sort-Devices($devices) {
  $order = 'missing', 'problem', 'update', 'restart', 'disabled', 'unknown', 'checking', 'system', 'ok'
  $kinds = 'gpu', 'wifi', 'net', 'audio', 'bluetooth', 'camera', 'firmware', 'disk', 'usb', 'reader', 'printer', 'input', 'screen', 'other', 'board'
  @($devices | Sort-Object { $order.IndexOf($_.status) }, { $kinds.IndexOf($_.kind) }, name)
}

function Get-Summary($devices, $news) {
  $seen = @($devices | Where-Object { -not $_.internal }); $bad = @($seen | Where-Object { $_.status -in 'missing', 'problem' }).Count; $new = @($seen | Where-Object { @($_.updates).Count }).Count
  $say = @($(if ($bad) { T s_bad $seen.Count $bad } else { T s_all $seen.Count }))
  if ($news) { if ($new) { $say += T s_new $new }; if (-not $news.known) { $say += T s_unknown } elseif (-not $new) { $say += T s_none } }
  [pscustomobject]@{ devices = $seen.Count; problems = $bad; updates = $new; text = $say -join ' ' }
}

function Get-Report {
  $news = Get-Updates
  $devices = Sort-Devices (Join-Offers @(Get-Devices) $news.offers $news.known $news.system)
  $pc = Get-CimInstance Win32_ComputerSystem; $os = Get-CimInstance Win32_OperatingSystem
  [pscustomobject]@{ system = [pscustomobject]@{ windows = Plain $os.Caption; version = $os.Version; maker = Plain $pc.Manufacturer; model = Plain $pc.Model; support = [string](Site $pc.Manufacturer) }
    known = $news.known; notes = @($news.notes); summary = Get-Summary $devices $news; devices = $devices }
}

function Test-Admin { ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }

# Keep a copy of the driver a device uses now. Windows' own drivers are always in Windows: they need none.
function Save-Driver($device, [string]$folder) {
  if ($device.inf -notmatch '^oem\d+\.inf$') { return $true }
  $to = Join-Path $folder ($device.inf -replace '\.inf$', '')
  if (Test-Path $to) { return $true }
  $null = New-Item -ItemType Directory -Force $to
  $null = & "$env:SystemRoot\System32\pnputil.exe" /export-driver $device.inf $to
  if ($LASTEXITCODE -ne 0) { return $false }
  Say (T u_copy $to)
  $true
}

function Install-One($session, $u) {
  $one = New-Object -ComObject Microsoft.Update.UpdateColl
  if (-not $u.EulaAccepted) { $u.AcceptEula() }
  $null = $one.Add($u)
  Say (T u_down $u.Title)
  $down = $session.CreateUpdateDownloader(); $down.Updates = $one
  $r = $down.Download()
  if ($r.ResultCode -notin 2, 3) { return @{ ok = $false; code = '0x{0:X8}' -f $r.HResult; reboot = $false } }
  Say (T u_put $u.Title)
  $put = $session.CreateUpdateInstaller(); $put.Updates = $one
  $r = $put.Install()
  @{ ok = $r.ResultCode -eq 2; code = '0x{0:X8}' -f $r.GetUpdateResult(0).HResult; reboot = $r.RebootRequired }
}

function Say([string]$s) { [Console]::Out.WriteLine((Plain $s)) }

# Install what Windows Update offers: all of it, or only these. Returns 0 if everything asked went in.
function Update-Drivers([string[]]$ids, [bool]$yes) {
  Say (T asking)
  $devices = @(Get-Devices); $found = Search-Windows
  $all = @(Join-Offers $devices @($found.updates | ForEach-Object { Get-Offer $_ }) $true | Where-Object { @($_.updates).Count })
  $want = @{}; foreach ($d in $all) { foreach ($o in $d.updates) { if (-not $ids -or $ids -contains $o.id) { if (-not $want[$o.id]) { $want[$o.id] = @() }; $want[$o.id] += $d } } }
  $list = @($found.updates | Where-Object { $want.ContainsKey([string]$_.Identity.UpdateID) })
  if (-not $list.Count) { Say (T u_none); return 0 }
  if (-not $yes) {
    [Console]::Out.WriteLine((T q_update $list.Count (@($list | ForEach-Object { '  · ' + (Plain $_.Title) }) -join "`n")) + ' ' + (T yes))
    $answer = [Console]::In.ReadLine()
    if ($null -eq $answer -or $answer -notmatch "^\s*([y$((T yes)[1])].*)?$") { Say (T u_no); return 1 }
  }
  if (-not (Test-Admin)) { Say (T u_admin); return 1 }
  $warn = $null
  try { Checkpoint-Computer -Description 'Omninstall (drivers)' -RestorePointType DEVICE_DRIVER_INSTALL -ErrorAction Stop -WarningVariable warn -WarningAction SilentlyContinue; Say $(if ($warn) { T u_nopoint } else { T u_point }) } catch { Say (T u_nopoint) }
  $folder = Join-Path $env:ProgramData ('Omninstall\drivers\' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
  $good = 0; $bad = 0; $reboot = $false; $touched = @()
  foreach ($u in $list) {
    $who = $want[[string]$u.Identity.UpdateID]
    if ($u.DriverClass -eq 'Firmware' -and (Get-CimInstance Win32_Battery | Where-Object BatteryStatus -eq 1)) { Say (T u_power); $bad++; continue }
    $lost = @($who | Where-Object { -not (Save-Driver $_ $folder) })
    if ($lost.Count) { Say (T u_nocopy $lost[0].name); $bad++; continue }
    try { $r = Install-One $found.session $u } catch { $r = @{ ok = $false; code = '0x{0:X8}' -f $_.Exception.HResult; reboot = $false } }
    if ($r.ok) { $good++; $touched += $who; Say (T u_done) } else { $bad++; Say (T u_fail $r.code) }
    $reboot = $reboot -or $r.reboot
  }
  if ($touched.Count) {   # what is said at the end is what there is, not what was meant to be
    $now = @{}; foreach ($d in Get-Devices) { $now[$d.id] = $d }
    foreach ($d in $touched) { if ($d.code -eq 0 -and $now[$d.id] -and $now[$d.id].status -eq 'problem') { Say (T u_broken $d.name) } }
  }
  Say (T u_end $good $bad); if ($reboot) { Say (T u_reboot) }
  if ($bad) { 1 } else { 0 }
}

function Show-List($r, [bool]$all) {
  Say "$($r.system.windows) $($r.system.version) · $($r.system.maker) $($r.system.model)"; Say $r.summary.text; foreach ($n in $r.notes) { Say "! $n" }
  foreach ($d in $r.devices) {
    if ($d.internal -and -not $all) { continue }
    [Console]::Out.WriteLine(''); Say "$($Text[$Lang].k[$d.kind]): $($d.name)"
    [Console]::Out.WriteLine('  ' + (@($(if ($d.friendly) { "$($d.version) ($($d.friendly))" } else { $d.version }), $d.date, $d.from, (State $d)) -ne '' -join ' · '))
    foreach ($n in $d.notes) { if ($d.status -ne 'ok') { [Console]::Out.WriteLine('  ' + (Plain $n)) } }; if ($d.link -and $d.status -ne 'ok') { [Console]::Out.WriteLine('  ' + $d.link) }
  }
}

function Show-Box($form, [string]$text, $buttons = 'OK', $icon = 'None') {
  if ($Lang -eq 'ar') { [Windows.Forms.MessageBox]::Show($form, $text, $form.Text, $buttons, $icon, 'Button1', 'RightAlign, RtlReading') } else { [Windows.Forms.MessageBox]::Show($form, $text, $form.Text, $buttons, $icon) }
}

function Show-Window {
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  [Windows.Forms.Application]::EnableVisualStyles()
  $ui = @{ devices = @(); news = $null; pipe = $null; out = $null; at = 0; boxes = @{} }
  $form = New-Object Windows.Forms.Form -Property @{ Text = "Omninstall · $(T title)"; Size = '1060,680'; MinimumSize = '680,440'; StartPosition = 'CenterScreen'; Font = New-Object Drawing.Font('Segoe UI', 10); BackColor = 'White' }
  if ($Lang -eq 'ar') { $form.RightToLeft = 'Yes'; $form.RightToLeftLayout = $true }
  $head = New-Object Windows.Forms.Label -Property @{ Dock = 'Top'; Height = 44; Padding = '14,12,14,0'; Font = New-Object Drawing.Font('Segoe UI Semibold', 13); Text = T reading; AutoEllipsis = $true }
  $sub = New-Object Windows.Forms.Label -Property @{ Dock = 'Top'; Height = 30; Padding = '15,2,14,0'; ForeColor = 'DimGray'; AutoEllipsis = $true }
  $grid = New-Object Windows.Forms.DataGridView -Property @{ Dock = 'Fill'; AllowUserToAddRows = $false; AllowUserToDeleteRows = $false; AllowUserToResizeRows = $false; RowHeadersVisible = $false; SelectionMode = 'FullRowSelect'; MultiSelect = $false
    BackgroundColor = 'White'; BorderStyle = 'None'; CellBorderStyle = 'SingleHorizontal'; GridColor = 'Gainsboro'; AutoSizeColumnsMode = 'Fill'; EnableHeadersVisualStyles = $false; ColumnHeadersHeight = 34; ColumnHeadersHeightSizeMode = 'DisableResizing' }
  $grid.RowTemplate.Height = 30; $grid.ColumnHeadersDefaultCellStyle.BackColor = 'WhiteSmoke'; $grid.DefaultCellStyle.SelectionBackColor = 'LightCyan'; $grid.DefaultCellStyle.SelectionForeColor = 'Black'
  $null = $grid.Columns.Add((New-Object Windows.Forms.DataGridViewCheckBoxColumn -Property @{ Width = 34; AutoSizeMode = 'None'; Resizable = 'False' }))
  foreach ($c in @('c_device', 33), @('c_kind', 13), @('c_version', 16), @('c_date', 12), @('c_from', 17), @('c_state', 23)) { $null = $grid.Columns.Add((New-Object Windows.Forms.DataGridViewTextBoxColumn -Property @{ HeaderText = T $c[0]; FillWeight = $c[1]; ReadOnly = $true; SortMode = 'NotSortable' })) }
  $note = New-Object Windows.Forms.Label -Property @{ Dock = 'Bottom'; Height = 62; Padding = '14,8,14,4'; BackColor = 'WhiteSmoke'; AutoEllipsis = $true }
  $bar = New-Object Windows.Forms.FlowLayoutPanel -Property @{ Dock = 'Bottom'; Height = 54; Padding = '10,8,10,6'; WrapContents = $false; AutoScroll = $true }
  $button = { param($text) New-Object Windows.Forms.Button -Property @{ Text = $text; AutoSize = $true; Height = 34; FlatStyle = 'System'; Margin = '4,2,4,2' } }
  $go = & $button (T b_update 0); $go.Enabled = $false; $again = & $button (T b_again); $web = & $button (T b_web); $web.Enabled = $false; $copy = & $button (T b_copy)
  $every = New-Object Windows.Forms.CheckBox -Property @{ Text = T b_all; AutoSize = $true; Margin = '12,9,4,2' }
  $bar.Controls.AddRange(@($go, $again, $web, $copy, $every)); $form.Controls.AddRange(@($grid, $note, $bar, $sub, $head)); $grid.BringToFront()
  $color = @{ missing = 'Firebrick'; problem = 'Firebrick'; update = 'RoyalBlue'; restart = 'DarkOrange'; disabled = 'DimGray'; unknown = 'DimGray'; checking = 'DimGray'; system = 'RoyalBlue'; ok = 'SeaGreen' }

  $ticked = { @($grid.Rows | Where-Object { $_.Cells[0].Value -eq $true } | ForEach-Object { $_.Tag.updates } | ForEach-Object { $_ }) }
  $count = { $n = @(& $ticked | Select-Object -ExpandProperty id -Unique).Count; $go.Text = T b_update $n; $go.Enabled = $n -gt 0 }
  $draw = {
    $grid.Rows.Clear()
    foreach ($d in Sort-Devices $ui.devices) {
      if ($d.internal -and -not $every.Checked) { continue }
      $new = @($d.updates).Count -gt 0
      $i = $grid.Rows.Add($new, $d.name, $Text[$Lang].k[$d.kind], $(if ($d.friendly) { "$($d.version) ($($d.friendly))" } else { $d.version }), $d.date, $d.from, (State $d))
      $row = $grid.Rows[$i]; $row.Tag = $d; $row.Cells[6].Style.ForeColor = $color[$d.status]; $row.Cells[6].Style.SelectionForeColor = $color[$d.status]
      if (-not $new) { $row.Cells[0] = New-Object Windows.Forms.DataGridViewTextBoxCell; $row.Cells[0].Value = ''; $row.Cells[0].ReadOnly = $true }   # nothing to tick
    }
    $s = Get-Summary $ui.devices $ui.news; $head.Text = $s.text; $sub.Text = $(if ($ui.news) { $ui.news.notes -join ' ' } else { T asking })
    & $count
  }
  $look = {
    if ($ui.pipe) { return }
    $again.Enabled = $false; $go.Enabled = $false; $ui.news = $null; $ui.at = 0; $head.Text = T reading
    $space = [runspacefactory]::CreateRunspace(); $space.Open()
    foreach ($v in 'Text', 'Lang', 'Makers') { $space.SessionStateProxy.SetVariable($v, (Get-Variable $v -ValueOnly)) }
    $code = foreach ($f in 'T', 'Plain', 'Site', 'Kind', 'Get-Devices', 'Search-Windows', 'Get-Offer', 'Get-Updates') { "function $f {`n$((Get-Item "function:$f").Definition)`n}" }
    $ui.pipe = [powershell]::Create(); $ui.pipe.Runspace = $space; $ui.out = New-Object 'Management.Automation.PSDataCollection[psobject]'
    $null = $ui.pipe.AddScript(($code -join "`n") + "`n,@(Get-Devices)`nGet-Updates")
    $in = New-Object 'Management.Automation.PSDataCollection[psobject]'; $in.Complete()
    $ui.wait = $ui.pipe.BeginInvoke($in, $ui.out); $clock.Start()
  }
  $clock = New-Object Windows.Forms.Timer -Property @{ Interval = 250 }
  $clock.Add_Tick({
    if ($ui.at -eq 0 -and $ui.out.Count -ge 1) { $ui.at = 1; $ui.devices = @($ui.out[0] | ForEach-Object { $_ }); foreach ($d in $ui.devices) { if ($d.status -eq 'ok') { $d.status = 'checking' } }; & $draw }
    if (-not $ui.wait.IsCompleted) { return }
    $clock.Stop()
    if ($ui.out.Count -ge 2) { $ui.news = $ui.out[1]; foreach ($d in $ui.devices) { if ($d.status -eq 'checking') { $d.status = 'ok' } }; $ui.devices = @(Join-Offers $ui.devices $ui.news.offers $ui.news.known $ui.news.system); & $draw }
    else { $head.Text = T s_unknown; $sub.Text = Plain ($ui.pipe.Streams.Error | Select-Object -First 1) }
    $ui.pipe.Runspace.Dispose(); $ui.pipe.Dispose(); $ui.pipe = $null; $again.Enabled = $true
  })
  $grid.Add_CurrentCellDirtyStateChanged({ if ($grid.IsCurrentCellDirty) { $null = $grid.CommitEdit('CurrentCellChange') } })
  $grid.Add_CellValueChanged({ if ($_.ColumnIndex -eq 0 -and $_.RowIndex -ge 0) { & $count } })
  $grid.Add_SelectionChanged({
    $d = $(if ($grid.SelectedRows.Count) { $grid.SelectedRows[0].Tag })
    $web.Enabled = [bool]$d.link; $web.Text = $(if ($d.status -in 'missing', 'problem') { T b_catalog } else { T b_web }); $web.Tag = $d.link
    $note.Text = @(@($d.updates | ForEach-Object { $_.title }) + @($d.notes) | Where-Object { $_ }) -join "`n"
  })
  $web.Add_Click({ if ("$($web.Tag)" -like 'https://*') { Start-Process $web.Tag } })
  $copy.Add_Click({ $rows = foreach ($r in $grid.Rows) { @(1..6 | ForEach-Object { $r.Cells[$_].Value }) -join "`t" }; if ($rows) { [Windows.Forms.Clipboard]::SetText($rows -join "`r`n"); $copy.Text = T copied } })
  $every.Add_CheckedChanged({ & $draw })
  $again.Add_Click({ & $look })
  $go.Add_Click({
    $list = @(& $ticked | Sort-Object id -Unique)
    $ask = T q_update $list.Count (@($list | Select-Object -First 12 | ForEach-Object { '· ' + $_.title }) -join "`n")
    if ((Show-Box $form $ask 'YesNo' 'Question') -ne 'Yes') { return }
    $ids = @($list.id | Where-Object { $_ -match '^[0-9a-fA-F-]{36}$' }) -join ','
    if (-not $env:OMN_FILE) { $null = Show-Box $form (T u_admin); return }
    try { Start-Process -FilePath $env:OMN_FILE -ArgumentList "--update $ids --yes --pause" -Verb RunAs -Wait; & $look } catch { $sub.Text = T u_no }   # «No» in Windows' own question
  })
  $form.Add_Shown({
    $form.WindowState = 'Normal'; $a = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea   # the console starts minimized; this must not, and it has to fit
    $w = [Math]::Min(1060, $a.Width); $h = [Math]::Min(680, $a.Height); $form.SetBounds($a.X + ($a.Width - $w) / 2, $a.Y + ($a.Height - $h) / 2, $w, $h)
    $form.Activate(); & $look
  })
  $form.Add_FormClosed({ $clock.Stop(); if ($ui.pipe) { $null = $ui.pipe.BeginStop($null, $null) } })
  $null = $form.ShowDialog()
}

# --- start
$argv = @("$env:OMN_ARGS" -split '\s+' | Where-Object { $_ })
$env:OMN_ARGS = ''
$rc = 0; $old = [Console]::OutputEncoding
try {
  if ($argv.Count) { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false }
  if ($argv -contains '--json') { [Console]::Out.WriteLine((Get-Report | ConvertTo-Json -Depth 6)) }
  elseif ($argv -contains '--list') { Show-List (Get-Report) ($argv -contains '--all') }
  elseif ($argv -contains '--update') { $rc = @(Update-Drivers @($argv -split ',' | Where-Object { $_ -match '^[0-9a-fA-F-]{36}$' }) ($argv -contains '--yes'))[-1] }
  elseif (-not $argv.Count) { Show-Window }
  else { Say 'Omninstall-Drivers-Windows.cmd [--list [--all] | --json | --update [ids] [--yes]]'; $rc = 2 }
} catch { [Console]::Error.WriteLine((Plain $_)); $rc = 1 }
if ($argv -contains '--pause') { Say (T key); $null = [Console]::In.ReadLine() }
if ($argv.Count) { [Console]::OutputEncoding = $old }
if ($env:OMN_FILE) { exit $rc }
