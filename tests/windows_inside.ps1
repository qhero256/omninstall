# Copyright © 2026 Qhero (https://qhero.net) - No warranty - Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
# In a real Windows of GitHub Actions: the shared folder answers at \\host.lan\Data, as in dockur's container, and the script
# that Omninstall leaves there has to open, by itself, every file it is sent (tests/windows_real.py orders).
param([string]$Dir)
$ErrorActionPreference = 'Stop'
$share = Join-Path $Dir 'share'
Add-Content "$env:SystemRoot\System32\drivers\etc\hosts" "`r`n127.0.0.1 host.lan"
Set-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\Lsa DisableLoopbackCheck 1 -Type DWord
New-SmbShare -Name Data -Path $share -FullAccess Everyone | Out-Null
icacls $share /grant 'Everyone:(OI)(CI)F' /T /Q | Out-Null
if (-not (Test-Path '\\host.lan\Data')) { throw 'the shared folder does not answer' }
Copy-Item (Join-Path $Dir 'oem') C:\OEM -Recurse
$sent = @(Get-ChildItem "$share\.omninstall" -Filter *.json -Force).Count
cmd /c C:\OEM\install.bat
$left = Get-Content (Join-Path $Dir 'expected.json') -Raw | ConvertFrom-Json   # its own line: PowerShell 5 gives the whole list as one thing
$bad = 0
foreach ($mark in $left) {
  $end = (Get-Date).AddSeconds(90)
  while (-not (Test-Path (Join-Path $share $mark)) -and (Get-Date) -lt $end) { Start-Sleep 1 }
  if (Test-Path (Join-Path $share $mark)) { "OK  $mark  $(Get-Content (Join-Path $share $mark))" } else { "BAD $mark"; $bad++ }
}
if (@(Get-ChildItem "$share\.omninstall" -Filter *.json -Force).Count) { 'BAD the orders are still there'; $bad++ }
if (@(Get-Content "$env:LOCALAPPDATA\omninstall-done.txt").Count -ne $sent) { 'BAD done.txt'; $bad++ }
$run = (Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Run).Omninstall
if ($run -notlike '*C:\OEM\omninstall.ps1*') { "BAD it will not start with that Windows: $run"; $bad++ }
Get-ChildItem "$env:USERPROFILE\Downloads" | Select-Object Name, Length | Format-Table | Out-String
if ($bad) { exit 1 }
