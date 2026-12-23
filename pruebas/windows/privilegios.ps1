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
# Its objects come inside the answer of another one, so PowerShell shows no methods in them: they are
# called with Invoke-CimMethod.
$bootManager = '{a5a30fa2-3d06-4e9f-b5f4-a01df9d1fcba}'
$firmwareApplications = [uint32] 0x101fffff
$displayOrder, $bootSequence, $deviceOf, $descriptionOf = 0x24000001, 0x24000002, 0x11000001, 0x12000004

function Open-BootStore {
    $answer = Invoke-CimMethod -Namespace root\WMI -ClassName BcdStore -MethodName OpenStore -Arguments @{ File = '' }
    if (-not $answer.Store) { throw 'no se puede leer la lista de arranques' }
    $answer.Store
}

function Open-BootObject($Store, [string] $Id) {
    (Invoke-CimMethod -InputObject $Store -MethodName OpenObject -Arguments @{ Id = $Id }).Object
}

# Nothing if the object does not have it, which WMI tells with an error.
function Get-BootElement($Object, [uint32] $Type, [switch] $Qualified) {
    $method, $arguments = 'GetElement', @{ Type = $Type }
    if ($Qualified) { $method = 'GetElementWithFlags'; $arguments['Flags'] = [uint32] 1 }
    try { return (Invoke-CimMethod -InputObject $Object -MethodName $method -Arguments $arguments).Element } catch { return $null }
}

# Nothing either in a computer without that list.
function Get-BootList($Store, [uint32] $Type) {
    try { $element = Get-BootElement (Open-BootObject $Store $bootManager) $Type } catch { return @() }
    if ($element) { @($element.Ids) } else { @() }
}

# The entry of the firmware for our USB: the one that points to its partition table or, if the
# firmware does not say it, the only one with the name of the USB, or the only one of any USB.
function Find-BootEntry($Disk) {
    $store = Open-BootStore
    $listed = Invoke-CimMethod -InputObject $store -MethodName EnumerateObjects -Arguments @{ Type = $firmwareApplications }
    $entries = @(foreach ($found in $listed.Objects) {
        try { $object = Open-BootObject $store $found.Id } catch { continue }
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
            $log = 'Microsoft-Windows-Diagnostics-Performance/Operational'
            # The newest one, if it is of this start. A server has no such log, and says it with an error.
            $found, $reason = $null, ''
            try { $found = Get-WinEvent -LogName $log -FilterXPath '*[System[EventID=100]]' -MaxEvents 1 } catch { $reason = "$_" }
            $fields = $null
            if ($found -and $found.TimeCreated -gt $start) {
                $fields = [ordered] @{}
                foreach ($data in ([xml] $found.ToXml()).Event.EventData.Data) { $fields[$data.Name] = $data.'#text' }
                if ($fields['BootStartTime'] -and $fields['BootEndTime']) {
                    $whole = [datetime] $fields['BootEndTime'] - [datetime] $fields['BootStartTime']
                    $fields['reloj_s'] = $whole.TotalSeconds.ToString([cultureinfo]::InvariantCulture)
                }
            }
            Write-Answer @{ ok = $true; suceso = $fields; motivo = $reason }
        }
        'mirar' {
            $disk = Get-OurDisk
            $entry, $reason = $null, ''
            # If the list can't be read, the person picks the USB in the menu.
            try { $entry = Find-BootEntry $disk } catch { $reason = "$_" }
            Write-Answer @{ ok = $true; entrada = $entry.Name; motivo = $reason; bitlocker = Test-Protection }
        }
        'usb' {
            $entry = Find-BootEntry (Get-OurDisk)
            $order = Get-BootList (Open-BootStore) $displayOrder
            Suspend-Protection
            if ($entry) { & $bcdedit /set '{fwbootmgr}' bootsequence $entry.Id | Out-Null }
            $store = Open-BootStore
            if ("$(Get-BootList $store $displayOrder)" -ne "$order") { throw 'ha cambiado el orden de los arranques' }
            # Some firmwares show the USB and then do not take it: the person can still pick it in the menu.
            $taken = [bool] ($entry -and (Get-BootList $store $bootSequence) -contains $entry.Id)
            Write-Answer @{ ok = $true; entrada = $entry.Name; aceptado = $taken }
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
