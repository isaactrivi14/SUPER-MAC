# SPDX-License-Identifier: GPL-3.0-or-later
#
# The only part of the performance tests that runs with privileges in Windows. instalar.ps1 leaves a
# copy in Program Files, where only an administrator can write, and one scheduled task for each
# action. The person who runs the tests can start those tasks, but not choose what they do: they
# take no arguments, and the USB is the one written down when they were installed.
#
#   tiempos   reads how long the last start took: Windows only lets an administrator see it
#   mirar     finds the USB among the starts of the firmware. It changes nothing
#   usb       the next start, only that one, is from the USB; BitLocker is suspended for it
#   a-mano    the person picks the USB in the menu of Windows; BitLocker is suspended for it
#   fin       BitLocker is active again if it was, and the tasks and this folder go away
#
# Each one leaves its answer in salida\ACTION.json. Only ASCII here: see condiciones.ps1.
[CmdletBinding()]
param([Parameter(Mandatory)] [ValidateSet('tiempos', 'mirar', 'usb', 'a-mano', 'fin')] [string] $Action)

$ErrorActionPreference = 'Stop'
$folder = $PSScriptRoot
$installed = Get-Content -LiteralPath "$folder\instalado.json" -Raw | ConvertFrom-Json
$bcdedit = "$env:SystemRoot\System32\bcdedit.exe"

function Write-Answer([System.Collections.IDictionary] $Answer) {
    $Answer['id'] = [guid]::NewGuid().ToString()
    $path = "$folder\salida\$Action.json"
    $text = $Answer | ConvertTo-Json -Depth 4
    # In one go, so whoever is waiting for it never reads half of it.
    [IO.File]::WriteAllText("$path.nuevo", $text, (New-Object System.Text.UTF8Encoding $false))
    Move-Item -LiteralPath "$path.nuevo" -Destination $path -Force
}

# ---------------------------------------------------------------------- BitLocker
# The same as Suspend-BitLocker and Resume-BitLocker, that the Home edition does not have.
function Get-ProtectedVolume {
    Get-CimInstance -Namespace root\CIMV2\Security\MicrosoftVolumeEncryption -ClassName Win32_EncryptableVolume `
        -Filter "DriveLetter = '$env:SystemDrive'" -ErrorAction SilentlyContinue
}

function Test-Protection {
    $volume = Get-ProtectedVolume
    [bool] ($volume -and (Invoke-CimMethod -InputObject $volume -MethodName GetProtectionStatus).ProtectionStatus -eq 1)
}

function Suspend-Protection {
    if (-not (Test-Protection)) { return }
    # One start of Windows: after it, Windows protects the disk again by itself.
    $result = Invoke-CimMethod -InputObject (Get-ProtectedVolume) -MethodName DisableKeyProtectors -Arguments @{ DisableCount = [uint32] 1 }
    if ($result.ReturnValue -ne 0) { throw "BitLocker no deja pausarlo ($($result.ReturnValue))" }
}

# ------------------------------------------------------------------ the next start
# The store is read with WMI and not with what bcdedit prints, that comes in the language of Windows.
$bootManager = '{a5a30fa2-3d06-4e9f-b5f4-a01df9d1fcba}'
$firmwareApplications = [uint32] 0x101fffff
$displayOrder, $bootSequence, $deviceOf, $descriptionOf = 0x24000001, 0x24000002, 0x11000001, 0x12000004

function Open-BootStore {
    $class = [wmiclass] '\\.\root\WMI:BcdStore'
    $class.PSBase.Scope.Options.EnablePrivileges = $true
    $class.OpenStore('').Store
}

function Get-BootElement($Object, [uint32] $Type, [switch] $Qualified) {
    try {
        if ($Qualified) { return $Object.GetElementWithFlags($Type, 1).Element }
        return $Object.GetElement($Type).Element
    } catch { return $null }
}

function Get-BootList($Store, [uint32] $Type) {
    $element = Get-BootElement $Store.OpenObject($bootManager).Object $Type
    if ($element) { @($element.Ids) } else { @() }
}

# The entry of the firmware for our USB: the one that points to its partition table or, if the
# firmware does not say it, the only one with the name of the USB, or the only one of any USB.
function Find-BootEntry($Disk) {
    $store = Open-BootStore
    $entries = @(foreach ($found in $store.EnumerateObjects($firmwareApplications).Objects) {
        $object = $store.OpenObject($found.Id).Object
        [pscustomobject] @{
            Id   = $found.Id
            Name = [string] (Get-BootElement $object $descriptionOf).String
            Disk = ([string] (Get-BootElement $object $deviceOf -Qualified).Device.DiskSignature).Trim('{}')
        }
    })
    $exact = @($entries | Where-Object { $_.Disk -eq $installed.disco })
    if ($exact) { return $exact[0] }
    $words = @($Disk.FriendlyName -split '\W+' | Where-Object { $_.Length -ge 4 } | ForEach-Object { [regex]::Escape($_) })
    $named = @($entries | Where-Object { $name = $_.Name; @($words | Where-Object { $name -match $_ }).Count -gt 0 })
    if ($named.Count -eq 1) { return $named[0] }
    $usb = @($entries | Where-Object { $_.Name -match '\bUSB\b' -and $_.Name -notmatch 'CD|DVD|PXE|LAN|IPv|FDD|Floppy|Network' })
    if ($usb.Count -eq 1) { return $usb[0] }
    return $null
}

function Get-OurDisk {
    $disks = @(Get-Disk | Where-Object { $_.Guid -and $_.Guid.Trim('{}') -eq $installed.disco })
    if ($disks.Count -ne 1) { throw 'el USB de las pruebas no esta conectado, o hay dos iguales' }
    return $disks[0]
}

try {
    switch ($Action) {
        'tiempos' {
            $start = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
            $log = @{ LogName = 'Microsoft-Windows-Diagnostics-Performance/Operational'; Id = 100; StartTime = $start }
            $found = Get-WinEvent -FilterHashtable $log -MaxEvents 1 -ErrorAction SilentlyContinue
            $fields = $null
            if ($found) {
                $fields = [ordered] @{}
                foreach ($data in ([xml] $found.ToXml()).Event.EventData.Data) { $fields[$data.Name] = $data.'#text' }
                if ($fields['BootStartTime'] -and $fields['BootEndTime']) {
                    $whole = [datetime] $fields['BootEndTime'] - [datetime] $fields['BootStartTime']
                    $fields['reloj_s'] = $whole.TotalSeconds.ToString([cultureinfo]::InvariantCulture)
                }
            }
            Write-Answer @{ ok = $true; suceso = $fields }
        }
        'mirar' {
            $entry = Find-BootEntry (Get-OurDisk)
            Write-Answer @{ ok = $true; entrada = $entry.Name; bitlocker = Test-Protection }
        }
        'usb' {
            $entry = Find-BootEntry (Get-OurDisk)
            if (-not $entry) { throw 'el firmware ya no muestra el USB' }
            $order = Get-BootList (Open-BootStore) $displayOrder
            Suspend-Protection
            & $bcdedit /set '{fwbootmgr}' bootsequence $entry.Id | Out-Null
            $store = Open-BootStore
            if ((Get-BootList $store $bootSequence) -notcontains $entry.Id) { throw 'el firmware no ha aceptado el proximo arranque' }
            if ("$(Get-BootList $store $displayOrder)" -ne "$order") { throw 'ha cambiado el orden de los arranques' }
            Write-Answer @{ ok = $true; entrada = $entry.Name }
        }
        'a-mano' {
            [void] (Get-OurDisk)
            Suspend-Protection
            Write-Answer @{ ok = $true }
        }
        'fin' {
            $volume = Get-ProtectedVolume
            if ($installed.bitlocker -and -not (Test-Protection)) { [void] (Invoke-CimMethod -InputObject $volume -MethodName EnableKeyProtectors) }
            Write-Answer @{ ok = $true; bitlocker = Test-Protection }
            Start-Sleep -Seconds 5  # for whoever is waiting for the answer
            Remove-Item -LiteralPath $folder -Recurse -Force
            Get-ScheduledTask -TaskPath '\LUCIUS Pruebas\' | Unregister-ScheduledTask -Confirm:$false
            $tasks = New-Object -ComObject Schedule.Service
            $tasks.Connect()
            $tasks.GetFolder('\').DeleteFolder('LUCIUS Pruebas', 0)
        }
    }
} catch {
    if (Test-Path -LiteralPath "$folder\salida") { Write-Answer @{ ok = $false; error = "$_" } }
    exit 1
}
