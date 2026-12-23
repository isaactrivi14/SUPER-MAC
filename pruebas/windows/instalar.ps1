# SPDX-License-Identifier: GPL-3.0-or-later
#
# Runs once, as administrator, when the performance tests start: this is the only window that the
# person has to accept. It leaves privilegios.ps1 in Program Files with one scheduled task for each
# of its actions, and another one, without privileges, that goes on with the tests when the person
# signs in after each restart. They all go away at the end, or by themselves after a week.
#
# If it cannot do it, it undoes what it did and says why in resultados\instalar.json.
# Only ASCII here: see condiciones.ps1.
[CmdletBinding()]
param([Parameter(Mandatory)] [ValidatePattern('^S-1-[0-9-]+$')] [string] $UserSid)

$ErrorActionPreference = 'Stop'
$source = $PSScriptRoot
$root = Split-Path $source
$folder = Join-Path $env:ProgramFiles 'LUCIUS Pruebas'
$tasks = '\LUCIUS Pruebas\'
$actions = 'tiempos', 'mirar', 'usb', 'a-mano', 'fin'
$utf8 = New-Object System.Text.UTF8Encoding $false

function Remove-Everything {
    Get-ScheduledTask -TaskPath $tasks -ErrorAction SilentlyContinue | Unregister-ScheduledTask -Confirm:$false
    if (Test-Path -LiteralPath $folder) { Remove-Item -LiteralPath $folder -Recurse -Force }
}

try {
    $usb = Get-Content -LiteralPath (Join-Path $root 'usb.json') -Raw | ConvertFrom-Json
    # The USB, by the identifier of its partition table. Never by its number.
    $disks = @(Get-Disk | Where-Object { $_.Guid -and $_.Guid.Trim('{}') -eq $usb.disco })
    if ($disks.Count -ne 1) { throw 'el USB de las pruebas no esta conectado, o hay dos iguales' }
    $disk = $disks[0]
    # A virtual disk is what the rehearsals use; no real one says that it is one.
    if ($disk.BusType -notin 'USB', 'File Backed Virtual' -or $disk.IsBoot -or $disk.IsSystem) { throw 'ese disco no es un USB aparte de Windows' }
    # Its two partitions for Windows have a letter, that Windows usually gives by itself.
    $disk | Get-Partition | Where-Object { "$($_.Guid)".Trim('{}') -in $usb.datos, $usb.ntfs -and -not $_.DriveLetter } |
        Add-PartitionAccessPath -AssignDriveLetter

    Remove-Everything
    [void] (New-Item -ItemType Directory -Path "$folder\salida")
    Copy-Item -LiteralPath "$source\privilegios.ps1", "$source\seguir.ps1" -Destination $folder

    $volume = Get-CimInstance -Namespace root\CIMV2\Security\MicrosoftVolumeEncryption -ClassName Win32_EncryptableVolume `
        -Filter "DriveLetter = '$env:SystemDrive'" -ErrorAction SilentlyContinue
    $protected = [bool] ($volume -and (Invoke-CimMethod -InputObject $volume -MethodName GetProtectionStatus).ProtectionStatus -eq 1)

    $powershell = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $end = (Get-Date).AddDays(7).ToString('s')
    # Priority 4 is the ordinary one: a scheduled task has a lower one, and it would slow down the tests.
    $options = @{
        AllowStartIfOnBatteries = $true; DontStopIfGoingOnBatteries = $true; Priority = 4
        ExecutionTimeLimit = [TimeSpan]::Zero; DeleteExpiredTaskAfter = [TimeSpan]::FromMinutes(1)
    }
    foreach ($action in $actions) {
        # The start is in the past: it only runs when somebody asks for it. The end makes it go away.
        $never = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(-5)
        $never.EndBoundary = $end
        [void] (Register-ScheduledTask -TaskPath $tasks -TaskName $action -Force -Trigger $never `
            -Action (New-ScheduledTaskAction -Execute $powershell `
                -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$folder\privilegios.ps1`" -Action $action") `
            -Principal (New-ScheduledTaskPrincipal -UserId 'S-1-5-18' -RunLevel Highest) `
            -Settings (New-ScheduledTaskSettingsSet @options))
    }
    $user = (New-Object System.Security.Principal.SecurityIdentifier $UserSid).Translate([System.Security.Principal.NTAccount]).Value
    $signIn = New-ScheduledTaskTrigger -AtLogOn -User $user
    $signIn.EndBoundary = $end
    [void] (Register-ScheduledTask -TaskPath $tasks -TaskName 'seguir' -Force -Trigger $signIn `
        -Action (New-ScheduledTaskAction -Execute $powershell `
            -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$folder\seguir.ps1`"") `
        -Principal (New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited) `
        -Settings (New-ScheduledTaskSettingsSet @options))

    # That person can see and start the tasks of privilegios.ps1, and nothing else. Nobody else can.
    $service = New-Object -ComObject Schedule.Service
    $service.Connect()
    foreach ($action in $actions) {
        $service.GetFolder('\LUCIUS Pruebas').GetTask($action).SetSecurityDescriptor("D:P(A;;FA;;;BA)(A;;FA;;;SY)(A;;GRGX;;;$UserSid)", 0)
    }

    # Last: with this file, everything else is in its place.
    $text = [ordered] @{
        disco = $usb.disco; datos = $usb.datos; usuario = $UserSid; bitlocker = $protected
        nombre = $disk.FriendlyName; tamano = $disk.Size; serie = "$($disk.SerialNumber)".Trim()
    } | ConvertTo-Json
    [IO.File]::WriteAllText("$folder\instalado.json", $text, $utf8)
} catch {
    $why = @{ error = "$_" } | ConvertTo-Json
    Remove-Everything
    [void] (New-Item -ItemType Directory -Force -Path "$root\resultados")
    [IO.File]::WriteAllText("$root\resultados\instalar.json", $why, $utf8)
    exit 1
}
