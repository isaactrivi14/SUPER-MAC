# SPDX-License-Identifier: GPL-3.0-or-later
#
# How this Windows is: what has to be known to read the results of the performance tests. It only
# looks, as an ordinary user, and answers in JSON. Only ASCII here: Windows PowerShell reads files
# without a byte order mark in the old code page.
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false

function Get-RegistryValue([string] $Path, [string] $Name) {
    (Get-ItemProperty -LiteralPath $Path -Name $Name).$Name
}

$windows = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$system = Get-CimInstance Win32_OperatingSystem
$computer = Get-CimInstance Win32_ComputerSystem
$processor = Get-CimInstance Win32_Processor | Select-Object -First 1
$disk = Get-CimInstance Win32_DiskPartition -Filter 'BootPartition = TRUE' | Select-Object -First 1 |
    Get-CimAssociatedInstance -ResultClassName Win32_DiskDrive
$guard = Get-CimInstance -Namespace root\Microsoft\Windows\DeviceGuard -ClassName Win32_DeviceGuard
$defender = Get-MpComputerStatus
$usb = Get-CimInstance Win32_PnPEntity -Filter "Service = 'UASPStor' OR Service = 'USBSTOR'" | Select-Object -First 1
$memory = 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management'

[ordered] @{
    sistema             = $system.Caption
    version             = '{0} ({1}.{2})' -f (Get-RegistryValue $windows 'DisplayVersion'), $system.BuildNumber, (Get-RegistryValue $windows 'UBR')
    nucleo              = $system.Version
    procesador          = $processor.Name.Trim()
    memoria_mb          = [int] ($system.TotalVisibleMemorySize / 1024)
    maquina_virtual     = $(if ($computer.Model -match 'Virtual|KVM|QEMU|VMware') { $computer.Model } else { 'none' })
    disco_de_arranque   = '{0}, {1} GB, {2}' -f $disk.Model, [int] ($disk.Size / 1e9), $disk.InterfaceType
    sistema_de_archivos = 'ntfs'
    controlador_usb     = $usb.Service
    arranque_seguro     = [bool] (Get-RegistryValue 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State' 'UEFISecureBootEnabled')
    protecciones        = [ordered] @{
        # 1 is Credential Guard and 2 is memory integrity.
        integridad_de_memoria   = [bool] ($guard.SecurityServicesRunning -contains 2)
        seguridad_virtualizada  = $guard.VirtualizationBasedSecurityStatus -eq 2
        defender_en_tiempo_real = [bool] $defender.RealTimeProtectionEnabled
        cortafuegos             = [bool] (Get-NetFirewallProfile | Where-Object Enabled)
        control_de_apps         = Get-RegistryValue 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy' 'VerifiedAndReputablePolicyState'
        mitigaciones_cambiadas  = Get-RegistryValue $memory 'FeatureSettingsOverride'
    }
} | ConvertTo-Json -Depth 4
