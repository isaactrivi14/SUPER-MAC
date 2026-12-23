# SPDX-License-Identifier: GPL-3.0-or-later
#
# Goes on with the performance tests when the person signs in after a restart. It runs as that
# person, without privileges, from the copy in Program Files. Only ASCII here: see condiciones.ps1.
$ErrorActionPreference = 'Stop'
$usb = Get-Content -LiteralPath "$PSScriptRoot\instalado.json" -Raw | ConvertFrom-Json
$name = "\\?\Volume{$($usb.datos)}\"

$drive = $null
foreach ($second in 1..120) {
    $drive = (Get-CimInstance Win32_Volume | Where-Object DeviceID -eq $name).DriveLetter
    if ($drive) { break }
    Start-Sleep -Seconds 1
}
if ($drive) {
    # In the old window of the console: the new one takes memory and processor while Windows is measured.
    # And without waiting for it, so this PowerShell does not take them either.
    $env:PYTHONUTF8 = '1'
    Start-Process "$env:SystemRoot\System32\conhost.exe" -ArgumentList "`"$drive\python\python.exe`" `"$drive\windows\empezar.py`" --seguir"
    exit
}

# Without the USB there is nothing to go on with, but the power plan has to be the one that there was.
$saved = "$env:LOCALAPPDATA\LUCIUS Pruebas\plan-de-energia.json"
if (Test-Path -LiteralPath $saved) {
    $plan = (Get-Content -LiteralPath $saved -Raw | ConvertFrom-Json).plan
    if ($plan) { & "$env:SystemRoot\System32\powercfg.exe" /setactive $plan }
    Remove-Item -LiteralPath $saved
}
$text = 'Las pruebas de LUCIUS estan a medias y no encuentro su USB. Conectalo y abre EMPEZAR.cmd para seguir, o EMPEZAR.cmd -Quitar para dejarlo.'
[void] (New-Object -ComObject WScript.Shell).Popup($text, 0, 'Pruebas de LUCIUS', 48)
