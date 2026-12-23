# SPDX-License-Identifier: GPL-3.0-or-later
#
# Writes the disk of the performance tests on a USB, and erases what the USB had. It needs an
# administrator: PREPARAR-USB.cmd asks for it. The parts that partir.py leaves have to be in the same
# folder, or in the one that holds it, where the browser leaves them.
#
#   - It only offers disks that hang from a USB port and are not the ones of Windows.
#   - It shows the name, the size and the identifier, and writes nothing until the person types a word.
#   - It opens the disk by the path of that device, never by its number, and looks at it again just before.
#   - It checks what was downloaded before erasing anything, and what was written before it ends.
#   - If the USB already had results of the tests, they go back to it.
#
# This file starts with the mark of UTF-8: without it, the PowerShell of Windows reads the accents wrong.
[CmdletBinding()]
param(
    [string] $Folder,  # where lucius-usb.json is; without it, the folder of this file
    [string] $Rehearse  # only for the rehearsals: the identifier of a virtual disk, that is not asked for
)

$ErrorActionPreference = 'Stop'
if (-not $Folder) { $Folder = $PSScriptRoot }  # as the value of the parameter, Windows PowerShell 5.1 leaves it empty
$word = 'BORRAR'
$slow = 60  # MB a second: below it, the tests of the disk measure the USB and little else

# The window closes when this ends, so somebody has to read it first.
function Close-Here([int] $Status) {
    if (-not $Rehearse) { [void] (Read-Host "`nPulsa Intro para cerrar") }
    exit $Status
}

function Stop-Here([string] $Text) {
    Write-Host "`n$Text"
    Close-Here 1
}

trap {
    Write-Host "`nHa fallado algo que no esperaba: $_"
    Write-Host "Mándale a Claude por el chat una captura de esta ventana.`n$($_.ScriptStackTrace)"
    Close-Here 1
}

# C# 5, the one that the PowerShell of Windows compiles.
Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using Microsoft.Win32.SafeHandles;

public static class LuciusUsb
{
    /// Only the time that the USB takes: a slow processor also needs time to open and check what goes to it.
    public static readonly Stopwatch Writing = new Stopwatch();

    // The one that Windows brings is several times faster than the one of .NET.
    static readonly HashAlgorithm Sums = HashAlgorithm.Create("System.Security.Cryptography.SHA256CryptoServiceProvider") ?? SHA256.Create();

    [DllImport("kernel32.dll")]
    static extern uint SetThreadExecutionState(uint flags);

    /// The computer does not go to sleep until this program ends.
    public static void StayAwake() { SetThreadExecutionState(0x80000001); }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern SafeFileHandle CreateFile(string name, uint access, uint share, IntPtr security, uint disposition, uint flags, IntPtr template);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool DeviceIoControl(SafeFileHandle device, uint code, IntPtr input, int inputSize, IntPtr output, int outputSize, out int returned, IntPtr overlapped);

    static bool Tell(SafeFileHandle device, uint code)
    {
        int returned;
        return DeviceIoControl(device, code, IntPtr.Zero, 0, IntPtr.Zero, 0, out returned, IntPtr.Zero);
    }

    static SafeFileHandle OpenHandle(string path)
    {
        SafeFileHandle handle = CreateFile(path, 0xC0000000, 3, IntPtr.Zero, 3, 0, IntPtr.Zero);
        if (handle.IsInvalid) { throw new Win32Exception(); }
        return handle;
    }

    /// The disk behind the path of a device, to be read and written.
    public static FileStream Open(string path) { return new FileStream(OpenHandle(path), FileAccess.ReadWrite, 4096); }

    /// Takes a volume away from Windows for as long as the handle is open: without it, its disk can't be written.
    public static SafeFileHandle Take(string volume)
    {
        SafeFileHandle handle = OpenHandle(volume);
        for (int tries = 0; tries < 20 && !Tell(handle, 0x90018); tries++) { Thread.Sleep(250); } // FSCTL_LOCK_VOLUME
        if (!Tell(handle, 0x90020)) { throw new Win32Exception(); } // FSCTL_DISMOUNT_VOLUME
        return handle;
    }

    /// Windows reads the partitions of the disk again.
    public static void Refresh(FileStream disk) { Tell(disk.SafeFileHandle, 0x70140); } // IOCTL_DISK_UPDATE_PROPERTIES

    public static void Erase(Stream disk, long place, int size)
    {
        disk.Position = place;
        disk.Write(new byte[size], 0, size);
        disk.Flush();
    }

    static void Fill(Stream stream, byte[] data)
    {
        for (int done = 0; done < data.Length; )
        {
            int count = stream.Read(data, done, data.Length - done);
            if (count == 0) { throw new EndOfStreamException(); }
            done += count;
        }
    }

    static string Sum(byte[] data) { return BitConverter.ToString(Sums.ComputeHash(data)).Replace("-", "").ToLowerInvariant(); }

    public static void Write(Stream part, long place, int length, Stream disk, long target, int size, string sum)
    {
        byte[] packed = new byte[length], block = new byte[size];
        part.Position = place;
        Fill(part, packed);
        using (DeflateStream stream = new DeflateStream(new MemoryStream(packed), CompressionMode.Decompress)) { Fill(stream, block); }
        if (Sum(block) != sum) { throw new InvalidDataException("lo descargado no es lo que se hizo"); }
        Writing.Start();
        disk.Position = target;
        disk.Write(block, 0, size);
        disk.Flush();
        Writing.Stop();
    }

    public static bool Same(Stream disk, long target, int size, string sum)
    {
        byte[] block = new byte[size];
        disk.Position = target;
        Fill(disk, block);
        return Sum(block) == sum;
    }
}
'@

function Test-Usb($Disk) {
    if ($Disk.IsBoot -or $Disk.IsSystem) { return $false }
    if ($Disk.BusType -eq 'USB') { return $true }
    # Some boxes for an SSD say that they are SCSI: what counts is the port that they hang from.
    $drive = Get-CimInstance Win32_DiskDrive -Filter "Index = $($Disk.Number)"
    $parent = (Get-PnpDeviceProperty -InstanceId $drive.PNPDeviceID -KeyName DEVPKEY_Device_Parent -ErrorAction SilentlyContinue).Data
    "$parent" -like 'USB\*'
}

function Get-Volumes($Disk) {
    $Disk | Get-Partition -ErrorAction SilentlyContinue | Where-Object DriveLetter | Get-Volume
}

function Format-Disk($Disk) {
    $name = "$($Disk.FriendlyName)".Trim()
    $id = "$($Disk.SerialNumber)".Trim()
    if (-not $id) { $id = $Disk.UniqueId }
    "«$name», $([Math]::Round($Disk.Size / 1e9)) GB, identificador $id"
}

# Shows how it goes in one line. In the rehearsals, that nobody watches, only the end.
function Show-Progress([string] $What, [double] $Done, [double] $Total, [Diagnostics.Stopwatch] $Clock) {
    if ($Done -lt $Total -and ($Rehearse -or $Clock.ElapsedMilliseconds - $script:told -lt 1000)) { return }
    $script:told = $Clock.ElapsedMilliseconds
    $speed = $Done / 1e6 / [Math]::Max($Clock.Elapsed.TotalSeconds, 0.001)
    Write-Host -NoNewline ("`r{0}: {1:N1} de {2:N1} GB, a {3:N0} MB/s     " -f $What, ($Done / 1e9), ($Total / 1e9), $speed)
    if ($Done -ge $Total) { Write-Host ''; $script:told = 0 }
}
$script:told = 0

# --------------------------------------------------------------- what was downloaded
Write-Host 'El USB de las pruebas de LUCIUS'
$list = Join-Path $Folder 'lucius-usb.json'
if (-not (Test-Path -LiteralPath $list)) { Stop-Here 'Falta el archivo lucius-usb.json. Descarga todos los archivos en la misma carpeta y vuelve a abrir este.' }
$made = Get-Content -LiteralPath $list -Raw | ConvertFrom-Json
Write-Host "`nCompruebo lo descargado antes de tocar nada."
$files = foreach ($part in $made.partes) {
    $file = $Folder, (Split-Path $Folder) | Where-Object { $_ } | ForEach-Object { Join-Path $_ $part.nombre } |
        Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1 | ForEach-Object { Get-Item -LiteralPath $_ }
    if (-not $file) { Stop-Here "Falta $($part.nombre). Descárgalo en la misma carpeta que los demás y vuelve a abrir este archivo." }
    if ($file.Length -ne $part.bytes -or (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash -ne $part.sha256) {
        Stop-Here "$($part.nombre) no se ha descargado bien. Bórralo, descárgalo otra vez y vuelve a abrir este archivo."
    }
    Write-Host "  bien  $($part.nombre)"
    $file.FullName
}

# --------------------------------------------------------------------- which USB
if ($Rehearse) {
    $disks = @(Get-Disk | Where-Object { $_.UniqueId -eq $Rehearse -and $_.BusType -eq 'File Backed Virtual' })
} else {
    $disks = @(Get-Disk | Where-Object { Test-Usb $_ })
}
$fit = @($disks | Where-Object { $_.Size -ge $made.tamano -and $_.LogicalSectorSize -eq 512 -and -not $_.IsReadOnly })
if (-not $fit) {
    $disks | ForEach-Object { Write-Host "  no sirve: $(Format-Disk $_)" }
    Stop-Here 'No veo ningún USB de 32 GB o más en el que se pueda escribir. Conéctalo y vuelve a abrir este archivo.'
}
$disk = $fit[0]
Write-Host "`nLos USB conectados:"
for ($index = 0; $index -lt $fit.Count; $index++) {
    Write-Host "  $($index + 1). $(Format-Disk $fit[$index])"
    foreach ($volume in Get-Volumes $fit[$index]) {
        Write-Host ("     tiene dentro {0}: {1}, {2:N1} GB en uso" -f $volume.DriveLetter, $volume.FileSystemLabel, (($volume.Size - $volume.SizeRemaining) / 1e9))
    }
}
if (-not $Rehearse) {
    if ($fit.Count -gt 1) {
        $answer = Read-Host "`n¿Cuál quieres usar? Escribe su número"
        if ($answer -notmatch '^\d+$' -or [int] $answer -lt 1 -or [int] $answer -gt $fit.Count) { Stop-Here 'De acuerdo: no he cambiado nada.' }
        $disk = $fit[[int] $answer - 1]
    }
    Write-Host "`nSe borra TODO lo que hay en $(Format-Disk $disk)."
    Write-Host 'Si no es ese, o guarda algo que quieras conservar, cierra esta ventana.'
    if ((Read-Host "Para borrarlo y prepararlo, escribe $word") -cne $word) { Stop-Here 'De acuerdo: no he cambiado nada.' }
}

# ------------------------------------------------------- what is kept from the time before
$kept = Join-Path $env:TEMP 'lucius-usb'
if (Test-Path -LiteralPath $kept) { Stop-Here "Quedó algo sin devolver al USB la vez anterior, en $kept. Guárdalo en otro sitio, borra esa carpeta y vuelve a abrir este archivo." }
$old = Get-Volumes $disk | Where-Object FileSystemLabel -eq 'PRUEBAS' | Select-Object -First 1
foreach ($name in 'resultados', 'minecraft\juego') {
    if ($old -and (Test-Path -LiteralPath "$($old.DriveLetter):\$name")) {
        Write-Host "Guardo «$name», que ya estaba en el USB."
        robocopy "$($old.DriveLetter):\$name" "$kept\$name" /e /r:1 /w:1 /njh /njs /ndl /nfl /np | Out-Null
        if ($LASTEXITCODE -ge 8) { Stop-Here "No he podido guardar «$name», así que no he borrado nada." }
    }
}

# ------------------------------------------------------------------------ writing
# The same device as a moment ago, and still not one of Windows.
$path = $disk.Path
$disk = Get-Disk | Where-Object { $_.Path -eq $path -and $_.UniqueId -eq $disk.UniqueId -and $_.Size -eq $disk.Size }
if (@($disk).Count -ne 1 -or $disk.IsBoot -or $disk.IsSystem) { Stop-Here 'El USB ya no está como hace un momento. Vuelve a abrir este archivo.' }

[LuciusUsb]::StayAwake()
$size = $made.bloque
$total = [double] $made.bloques.Count * $size
$parts = @($files | ForEach-Object { [IO.File]::OpenRead($_) })
# The first block goes last: if this is cut, the USB is empty, and not something half done.
$first, $rest = $made.bloques
$stream = $null
$taken = @()
try {
    $taken = @($disk | Get-Partition -ErrorAction SilentlyContinue | ForEach-Object AccessPaths | Where-Object { $_ -like '\\?\Volume*' } |
        ForEach-Object { [LuciusUsb]::Take($_.TrimEnd('\')) })
    $stream = [LuciusUsb]::Open($path)
    [LuciusUsb]::Erase($stream, 0, $size)
    [LuciusUsb]::Erase($stream, $disk.Size - 1MB, 1MB) # where the copy of the old table is
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $done = 0
    foreach ($block in $rest) {
        [LuciusUsb]::Write($parts[$block[1]], $block[2], $block[3], $stream, [long] $block[0] * $size, $size, $block[4])
        $done += $size
        Show-Progress 'Escribo' $done ($total - $size) $clock
    }
    [LuciusUsb]::Writing.Start()
    $stream.Flush($true)
    [LuciusUsb]::Writing.Stop()
    $speed = $total / 1e6 / [LuciusUsb]::Writing.Elapsed.TotalSeconds
    $clock.Restart()
    $done = 0
    foreach ($block in $rest) {
        if (-not [LuciusUsb]::Same($stream, [long] $block[0] * $size, $size, $block[4])) {
            Stop-Here "Este USB no guarda bien lo que se le escribe (en el gigabyte $([Math]::Round([long] $block[0] * $size / 1e9))). Usa otro."
        }
        $done += $size
        Show-Progress 'Compruebo' $done ($total - $size) $clock
    }
    [LuciusUsb]::Write($parts[$first[1]], $first[2], $first[3], $stream, 0, $size, $first[4])
    $stream.Flush($true)
    if (-not [LuciusUsb]::Same($stream, 0, $size, $first[4])) { Stop-Here 'Este USB no guarda bien lo que se le escribe. Usa otro.' }
    [LuciusUsb]::Refresh($stream)
} finally {
    @($stream) + $parts + $taken | Where-Object { $_ } | ForEach-Object { $_.Dispose() }
}

# --------------------------------------------------------- the partitions, in Windows
$letter = $null
foreach ($second in 1..60) {
    Get-Disk | Where-Object Path -eq $path | Update-Disk -ErrorAction SilentlyContinue
    $mine = @(Get-Disk | Where-Object Path -eq $path | Get-Partition -ErrorAction SilentlyContinue | Where-Object Type -eq 'Basic')
    if ($mine.Count -eq 2) {
        $mine | Where-Object { -not $_.DriveLetter } | Add-PartitionAccessPath -AssignDriveLetter -ErrorAction SilentlyContinue
        $letter = (Get-Volumes (Get-Disk | Where-Object Path -eq $path) | Where-Object FileSystemLabel -eq 'PRUEBAS').DriveLetter
        if ($letter -and (Test-Path -LiteralPath "${letter}:\EMPEZAR.cmd")) { break }
    }
    Start-Sleep 1
}
if (-not $letter) { Stop-Here 'El USB está escrito y comprobado, pero Windows no lo enseña. Desconéctalo, vuelve a conectarlo y busca la unidad PRUEBAS.' }
if (Test-Path -LiteralPath $kept) {
    robocopy $kept "${letter}:\" /e /r:1 /w:1 /njh /njs /ndl /nfl /np | Out-Null
    if ($LASTEXITCODE -ge 8) { Stop-Here "El USB está listo, pero no he podido devolverle lo que guardé. Sigue en $kept." }
    Remove-Item -LiteralPath $kept -Recurse -Force
}

Write-Host ("`nEl USB está listo. Él solo escribe a {0:N0} MB/s." -f $speed)
if ($speed -lt $slow) {
    Write-Host 'Es un USB lento: las pruebas 5 y 6 medirán el USB más que los sistemas, y LUCIUS irá más despacio que en un SSD.'
}
Write-Host "Abre la unidad ${letter}: (PRUEBAS) y haz doble clic en EMPEZAR.cmd."
if (-not $Rehearse) { Start-Process explorer.exe "${letter}:\" }
Close-Here 0
