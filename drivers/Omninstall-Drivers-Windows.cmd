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
}
$Lang = (Get-UICulture).TwoLetterISOLanguageName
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
    if ($null -eq $answer -or $answer -notmatch '^\s*([sy].*)?$') { Say (T u_no); return 1 }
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

function Show-Window {
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  [Windows.Forms.Application]::EnableVisualStyles()
  $ui = @{ devices = @(); news = $null; pipe = $null; out = $null; at = 0; boxes = @{} }
  $form = New-Object Windows.Forms.Form -Property @{ Text = "Omninstall · $(T title)"; Size = '1060,680'; MinimumSize = '680,440'; StartPosition = 'CenterScreen'; Font = New-Object Drawing.Font('Segoe UI', 10); BackColor = 'White' }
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
    if ([Windows.Forms.MessageBox]::Show($form, $ask, $form.Text, 'YesNo', 'Question') -ne 'Yes') { return }
    $ids = @($list.id | Where-Object { $_ -match '^[0-9a-fA-F-]{36}$' }) -join ','
    if (-not $env:OMN_FILE) { $null = [Windows.Forms.MessageBox]::Show($form, (T u_admin), $form.Text); return }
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
