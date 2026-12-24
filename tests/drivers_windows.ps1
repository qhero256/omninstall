# Copyright (C) 2026 Qhero (https://qhero.net) - No warranty - Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
# drivers/Omninstall-Drivers-Windows.cmd against what Windows says by other roads. GitHub Actions runs it on real Windows machines.
$ErrorActionPreference = 'Stop'
$file = (Resolve-Path "$PSScriptRoot\..\drivers\Omninstall-Drivers-Windows.cmd").Path
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
$fails = 0
function Check([string]$what, $good, $detail = '') { if ($good) { "ok    $what" } else { "WRONG $what $detail"; $script:fails++ } }

# 1. every device that is there, and only those, with the driver Windows says it has
$json = (cmd /c "`"$file`" --json") -join "`n"
Check '--json ends well' ($LASTEXITCODE -eq 0) $LASTEXITCODE
$r = $json | ConvertFrom-Json
$r.system | Format-List | Out-String; $r.summary.text; $r.notes
$r.devices | Format-Table status, code, kind, internal, name, version, friendly, date, from, inf -AutoSize | Out-String -Width 230
$real = @(Get-PnpDevice -PresentOnly)
$mine = @{}; foreach ($d in $r.devices) { $mine[$d.id] = $d }
$lost = @($real | Where-Object { -not $mine[$_.InstanceId] }); $extra = @($r.devices | Where-Object { $_.id -notin $real.InstanceId -and $_.id -notlike 'update:*' })
Check "same devices as Get-PnpDevice ($($real.Count))" (-not $lost -and -not $extra) "lost: $($lost.InstanceId) extra: $($extra.id)"
$bad = foreach ($p in $real) {
  $d = $mine[$p.InstanceId]; if (-not $d) { continue }
  $k = @{}; foreach ($x in Get-PnpDeviceProperty -InstanceId $p.InstanceId -KeyName DEVPKEY_Device_DriverVersion, DEVPKEY_Device_DriverInfPath, DEVPKEY_Device_DriverProvider, DEVPKEY_Device_ProblemCode) { $k[$x.KeyName] = $x.Data }
  if ([string]$k.DEVPKEY_Device_DriverVersion -ne $d.version -or [string]$k.DEVPKEY_Device_DriverInfPath -ne $d.inf -or [int]$k.DEVPKEY_Device_ProblemCode -ne $d.code) { "$($p.InstanceId): $($k.DEVPKEY_Device_DriverVersion) $($k.DEVPKEY_Device_DriverInfPath) $($k.DEVPKEY_Device_ProblemCode) / $($d.version) $($d.inf) $($d.code)" }
}
Check 'same version, file and problem code for each one' (-not $bad) ($bad -join "`n")

# 2. the other ways to run it
$list = (cmd /c "`"$file`" --list") -join "`n"; $list
Check '--list' ($LASTEXITCODE -eq 0 -and $list -match [regex]::Escape($r.summary.text))
$env:OMN_LANG = 'ja'; $list = (cmd /c "`"$file`" --list") -join "`n"; $env:OMN_LANG = ''; $list
Check '--list in Japanese' ($LASTEXITCODE -eq 0 -and $list -match ([char]0x30C7 + '' + [char]0x30D0 + [char]0x30A4 + [char]0x30B9))
$up = (cmd /c "`"$file`" --update --yes") -join "`n"; $up
Check '--update --yes' ($LASTEXITCODE -eq 0)
$null = cmd /c "`"$file`" --nonsense"; Check 'an unknown option is refused' ($LASTEXITCODE -eq 2) $LASTEXITCODE

# 3. its functions, with offers that are not on this machine
. ([scriptblock]::Create((([IO.File]::ReadAllText($file)) -split '# --- start')[0]))
$Lang = 'es'
Check 'Spanish, with its accents' ((T c_version) -eq ('Versi' + [char]0xF3 + 'n'))
Check 'its 12 languages' ($Text.Count -eq 12) $Text.Count
foreach ($Lang in @($Text.Keys)) {   # every text can be written, with two things put into it, in every language
  foreach ($k in $Text.en.Keys) { if ($k -eq 'k') { continue }; $said = T $k '<1>' '<2>'; if ($said -match '\{\d\}' -or ($Text.en[$k] -match '\{0\}') -ne ($said -match '<1>')) { Check "$Lang $k" $false $said } }
  foreach ($k in $Text.en.k.Keys) { if (-not $Text[$Lang].k[$k]) { Check "$Lang kind $k" $false } }
}
$Lang = 'en'
function Device($hw, $version, $date, $status = 'ok') { [pscustomobject]@{ id = "D\$hw"; name = $hw; kind = 'net'; class = 'Net'; code = 0; status = $status; version = $version; date = $date; hardware = @("PCI\$hw&REV_01", "PCI\$hw"); windows = $date -eq ''; updates = @(); notes = @(); internal = $false } }
function Offer($id, $hw, $version, $date, $class = 'Net') { [pscustomobject]@{ id = $id; title = "Maker - $class - $version"; class = $class; version = $version; date = $date; hardware = @($hw); size = 1 } }
$devices = (Device 'VEN_8086&DEV_1' '10.0.0.1' '2024-01-01'), (Device 'VEN_8086&DEV_2' '10.0.0.9' '2025-01-01'), (Device 'VEN_8086&DEV_3' '' '' 'missing'), (Device 'VEN_8086&DEV_4' '9.9.0.0' '2024-01-01'), (Device 'VEN_8086&DEV_5' '10.0.26100.1' '')
$offers = (Offer 'a' 'pci\ven_8086&dev_1' '10.0.0.2' '2024-06-01'), (Offer 'b' 'PCI\VEN_8086&DEV_2' '10.0.0.8' '2024-06-01'), (Offer 'c' 'PCI\VEN_8086&DEV_3' '1.0.0.0' '2020-01-01'), (Offer 'd' 'PCI\VEN_8086&DEV_4' '9.10.0.0' '2024-01-01'), (Offer 'e' 'PCI\VEN_8086&DEV_5' '3.0.0.0' '2023-01-01'), (Offer 'f' 'PCI\VEN_1&DEV_1' '1.0.0.0' '2023-01-01')
$j = @(Join-Offers $devices $offers $true)
Check 'new, old, missing, same date and unknown device' ((@($j | ForEach-Object { "$(@($_.updates.id) -join '+'):$($_.status)" }) -join ' ') -eq 'a:update :ok c:missing d:update e:update f:update') (@($j | ForEach-Object { "$(@($_.updates.id) -join '+'):$($_.status)" }) -join ' ')
Check 'the older one is explained' ($j[1].notes -match '10\.0\.0\.8')
Check 'without an answer nothing is up to date' (@(Join-Offers @(Device 'VEN_1&DEV_9' '1.0' '2024-01-01') @() $false)[0].status -eq 'unknown')
Check 'an update of Windows waiting: its own drivers are not up to date, the others are' (((@(Join-Offers @((Device 'VEN_1&DEV_8' '10.0.1.1' ''), (Device 'VEN_1&DEV_9' '1.0' '2024-01-01')) @() $true @('KB1 (26100.1)')) | ForEach-Object { $_.status }) -join ' ') -eq 'system ok')
Check 'a name cannot move the cursor' ((Plain "a$([char]27)[2Jb`nc$([char]0x202e)d") -eq 'a [2Jb c d')

# 4. the road an update takes, whole: a copy of the driver, and something real from Windows Update
$own = @(Get-Devices | Where-Object inf -like 'oem*')[0]
if ($own) { $to = Join-Path $env:TEMP 'omn-copy'; Check "copy of $($own.inf)" ((Save-Driver $own $to) -and (Get-ChildItem $to -Recurse -Filter *.inf)) }
$found = Search-Windows "IsInstalled=0 and Type='Software'"
$one = @($found.all | Where-Object { $_.MaxDownloadSize -lt 100MB })[0]
if ($one) { $x = Install-One $found.session $one; Check "Windows Update installs $($one.Title)" $x.ok $x.code } else { 'no update to try the road with today' }

# 5. the window, also in Arabic (from right to left)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Shot($name) {
  $screen = [Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp = New-Object Drawing.Bitmap $screen.Width, $screen.Height
  [Drawing.Graphics]::FromImage($bmp).CopyFromScreen(0, 0, 0, 0, $bmp.Size); $bmp.Save("$env:RUNNER_TEMP\window-$name.png")
}
foreach ($l in 'en', 'ar') {
  $env:OMN_LANG = $l; $p = Start-Process -FilePath $file -PassThru
  Start-Sleep 45
  Shot $l
  $w = @(Get-Process powershell | Where-Object { $_.MainWindowTitle -like "Omninstall*$($Text[$l].title)*" })
  Check "the window opens ($l)" ($w.Count -eq 1) (@(Get-Process | Where-Object MainWindowTitle | ForEach-Object MainWindowTitle) -join ', ')
  $null = $w | ForEach-Object { $_.CloseMainWindow() }; Start-Sleep 5
  Check 'and closes' (-not @($w | Where-Object { -not $_.HasExited }).Count)
}
foreach ($l in 'en', 'ar') {   # its questions: open until somebody answers
  $try = Join-Path $env:TEMP "omn-box-$l.ps1"
  [IO.File]::WriteAllText($try, ([IO.File]::ReadAllText($file) -split '# --- start')[0] + "`r`nAdd-Type -AssemblyName System.Windows.Forms`r`n`$Lang = '$l'; `$f = New-Object Windows.Forms.Form -Property @{ Text = 'Omninstall' }; `$f.Show(); Show-Box `$f (T q_update 2 'A 1.0`nB 2.0') 'YesNo' 'Question'", (New-Object Text.UTF8Encoding $true))
  $p = Start-Process powershell -PassThru -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$try`""
  Start-Sleep 12; Shot "box-$l"
  Check "it asks ($l)" (-not $p.HasExited); $p | Stop-Process -ErrorAction SilentlyContinue
}
"$fails wrong"; exit $fails
