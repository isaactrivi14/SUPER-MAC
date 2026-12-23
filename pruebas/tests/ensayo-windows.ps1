# SPDX-License-Identifier: GPL-3.0-or-later
#
# Rehearses the Windows side of the performance tests in a real Windows, as administrator. It is for a
# computer that is thrown away afterwards (the ones of GitHub Actions): it makes a virtual disk as if it
# were the USB, a second user without privileges, and goes through the whole journey without restarting.
# What LUCIUS would do is played by a few lines of Python. Only ASCII here: see condiciones.ps1.
#
# Usage: ensayo-windows.ps1 -Parts FOLDER [-Work FOLDER]     what usb/partir.py leaves
[CmdletBinding()]
param([Parameter(Mandatory)] [string] $Parts, [string] $Work = 'D:\ensayo')

$ErrorActionPreference = 'Stop'
$Parts = (Resolve-Path $Parts).Path
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$protected = Join-Path $env:ProgramFiles 'LUCIUS Pruebas'
$tasks = '\LUCIUS Pruebas\'
$script:wrong = 0

function Test-That([string] $What, [bool] $Right) {
    if ($Right) { Write-Host "bien   $What" } else { Write-Host "MAL    $What"; $script:wrong++ }
}

function Write-Title([string] $Text) { Write-Host "`n== $Text" }

# ------------------------------------------------------------------ this computer
Write-Title 'El equipo'
Get-CimInstance Win32_OperatingSystem | ForEach-Object { "$($_.Caption) $($_.Version), $([int]($_.TotalVisibleMemorySize / 1024)) MB" }
Get-CimInstance Win32_Processor | ForEach-Object { "$($_.Name), $($_.NumberOfLogicalProcessors) hilos" }
Get-CimInstance Win32_VideoController | ForEach-Object { "Pantalla: $($_.Name) $($_.CurrentHorizontalResolution)x$($_.CurrentVerticalResolution) $($_.CurrentRefreshRate) Hz" }
powercfg /list
cmd /c 'bcdedit /enum firmware 2>&1' | Select-Object -First 40

# ------------------------------------------------------------------ the false USB
Write-Title 'El disco virtual que hace de USB, grabado con PREPARAR-USB'
[void] (New-Item -ItemType Directory -Force -Path $Work)
$vdisk = Join-Path $Work 'usb.vhdx'
[IO.File]::WriteAllText("$Work\diskpart.txt", "create vdisk file=`"$vdisk`" maximum=30720 type=expandable`nattach vdisk`n")
diskpart /s "$Work\diskpart.txt" | Select-Object -Last 2
$disk = Get-Disk | Where-Object BusType -eq 'File Backed Virtual' | Select-Object -First 1
$powershell = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"

# As a person has it: the parts where the browser leaves them, and the zip taken out in a folder next to
# them, in a path with a space and a letter that is not ASCII.
$download = "$Work\Descargas de Espa$([char] 0xF1)a"
$unzipped = "$download\LUCIUS-USB"
[void] (New-Item -ItemType Directory -Force -Path $unzipped)
Copy-Item "$Parts\PREPARAR-USB.cmd" $unzipped
'"abierto" | Set-Content "$PSScriptRoot\abierto.txt"' | Set-Content "$unzipped\preparar-usb.ps1"
$null | & "$unzipped\PREPARAR-USB.cmd" | ForEach-Object { Write-Host "  $_" }
foreach ($second in 1..30) { if (Test-Path "$unzipped\abierto.txt") { break }; Start-Sleep 1 }
Test-That 'PREPARAR-USB.cmd abre lo que tiene al lado' (Test-Path "$unzipped\abierto.txt")
Copy-Item "$Parts\preparar-usb.ps1", "$Parts\lucius-usb.json" $unzipped -Force
Move-Item "$Parts\lucius-usb.[0-9]*" $download

# What that opens, but without its two questions. Twice: the second time, what was in it has to come back.
function Write-Usb {
    & $powershell -NoProfile -ExecutionPolicy Bypass -File "$unzipped\preparar-usb.ps1" -Rehearse $disk.UniqueId | ForEach-Object { Write-Host "  $_" }
    Test-That 'preparar-usb.ps1 termina bien' ($LASTEXITCODE -eq 0)
    $script:usb = "$((Get-Disk | Where-Object UniqueId -eq $disk.UniqueId | Get-Partition | Get-Volume | Where-Object FileSystemLabel -eq 'PRUEBAS').DriveLetter):"
}
Write-Usb
if ($script:wrong) { Write-Host 'Sin el USB no hay nada mas que ensayar.'; exit 1 }
foreach ($name in 'resultados\antes\informe.md', 'minecraft\juego\uno.jar') {
    [void] (New-Item -ItemType Directory -Force (Split-Path "$usb\$name"))
    "lo de antes: $name" | Set-Content "$usb\$name"
}
Write-Usb
foreach ($name in 'resultados\antes\informe.md', 'minecraft\juego\uno.jar') {
    Test-That "vuelve al USB: $name" ((Get-Content "$usb\$name" -ErrorAction SilentlyContinue) -eq "lo de antes: $name")
}
Remove-Item -Recurse "$usb\resultados\antes", "$usb\minecraft\juego"
$ids = Get-Content "$usb\usb.json" -Raw | ConvertFrom-Json
$ids | ConvertTo-Json
$seen = Get-Disk | Where-Object UniqueId -eq $disk.UniqueId
Test-That 'es el disco que se hizo, por su identificador' ($seen.Guid.Trim('{}') -eq $ids.disco)
$seen | Get-Partition | ForEach-Object { "particion $($_.PartitionNumber): $($_.DriveLetter) $($_.Type) $([int] ($_.Size / 1MB)) MB $((Get-Volume -Partition $_ -ErrorAction SilentlyContinue).FileSystem)" }
Test-That 'la particion LUCIUS-NTFS se puede usar' ([bool] ($seen | Get-Partition | Get-Volume | Where-Object { $_.FileSystemLabel -eq 'LUCIUS-NTFS' -and $_.DriveLetter }))
$python = "$usb\python\python.exe"
$env:PYTHONUTF8 = '1'
& $python --version

# -------------------------------------------------------- Vulkan, that here is a program
Write-Title 'Vulkan por programa, el de Edge o el de Chrome'
$driver = Get-ChildItem 'C:\Program Files (x86)\Microsoft\Edge\Application', 'C:\Program Files\Google\Chrome\Application' -Recurse `
    -Filter vk_swiftshader_icd.json -ErrorAction SilentlyContinue | Select-Object -First 1
if ($driver) {
    $driver.FullName
    $key = 'HKLM:\SOFTWARE\Khronos\Vulkan\Drivers'
    [void] (New-Item -Force -Path $key)
    [void] (New-ItemProperty -Force -Path $key -Name $driver.FullName -Value 0 -PropertyType DWord)
    if (-not (Test-Path "$env:SystemRoot\System32\vulkan-1.dll")) {
        Copy-Item (Join-Path $driver.DirectoryName 'vulkan-1.dll') "$usb\programas\listo\windows\"
    }
} else { 'no hay' }
& "$usb\programas\listo\windows\ver.exe" info

# --------------------------------------------------- the part with privileges, by itself
Write-Title 'La parte con privilegios, con un usuario que no los tiene'
$secret = [guid]::NewGuid().ToString() + 'aA1!'
$password = ConvertTo-SecureString $secret -AsPlainText -Force
foreach ($name in 'probador', 'otro') {
    [void] (New-LocalUser -Name $name -Password $password -PasswordNeverExpires)
    Add-LocalGroupMember -SID 'S-1-5-32-545' -Member $name
}
$sid = (Get-LocalUser probador).SID.Value

# Runs some Python as another user, and returns what it prints.
function Invoke-As([string] $User, [string] $Code) {
    $file = "$Work\como-$User.py"
    $said = "$Work\como-$User.txt"
    "import sys; sys.path.insert(0, '$usb/'); sys.dont_write_bytecode = True`n$Code" | Set-Content -Encoding utf8 $file
    if (Test-Path $said) { Remove-Item $said }
    $credential = New-Object System.Management.Automation.PSCredential $User, $password
    $process = Start-Process -FilePath $python -ArgumentList "`"$file`"" -Credential $credential -WorkingDirectory 'C:\' `
        -RedirectStandardOutput $said -RedirectStandardError "$said.err" -PassThru -Wait -WindowStyle Hidden
    Get-Content "$said.err" -ErrorAction SilentlyContinue | Select-Object -Last 3 | ForEach-Object { Write-Host "  $_" }
    (Get-Content $said -ErrorAction SilentlyContinue) -join "`n"
}
icacls $Work /grant '*S-1-5-32-545:(OI)(CI)M' | Out-Null

& $powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$usb\windows\instalar.ps1" -UserSid $sid
Test-That 'instalar.ps1 termina bien' ($LASTEXITCODE -eq 0)
if (Test-Path "$usb\resultados\instalar.json") { Get-Content "$usb\resultados\instalar.json" }
Get-Content "$protected\instalado.json"
Get-ScheduledTask -TaskPath $tasks | ForEach-Object { "$($_.TaskName): $($_.Principal.UserId) $($_.Principal.RunLevel)" }
Test-That 'hay seis tareas' (@(Get-ScheduledTask -TaskPath $tasks).Count -eq 6)

$ask = "from comun import windows; print(windows.ask_protected('{0}', limit=60))"
$look = Invoke-As probador ($ask -f 'mirar')
$look
Test-That 'el usuario de las pruebas puede pedir mirar' ($look -match "'ok': True")
$times = Invoke-As probador ($ask -f 'tiempos')
$times
Test-That 'y tiempos' ($times -match "'ok': True")
$other = Invoke-As otro ($ask -f 'mirar')
Test-That 'otro usuario no puede' ($other -eq 'None')
$write = @"
import pathlib
folder = pathlib.Path(r'$protected')
for name in ('privilegios.ps1', 'instalado.json', 'nuevo.txt', r'salida\nuevo.txt'):
    try:
        with open(folder / name, 'a') as file:
            file.write('x')
        print('ESCRITO', name)
    except PermissionError:
        print('no puede escribir', name)
"@
$written = Invoke-As probador $write
$written
Test-That 'el usuario no puede cambiar lo que corre con privilegios' ($written -and $written -notmatch 'ESCRITO')
$change = "import subprocess; print(subprocess.run(['schtasks', '/change', '/tn', r'\LUCIUS Pruebas\usb', '/tr', 'cmd.exe'], capture_output=True).returncode)"
Test-That 'ni cambiar las tareas' ((Invoke-As probador $change) -ne '0')

# The false USB is not among the starts of this firmware. For a moment, the disk of the computer plays
# its part, that is there: this way the next start is chosen for real, and then taken back.
$kept = Get-Content "$protected\instalado.json" -Raw
$played = $kept | ConvertFrom-Json
$played.disco = (Get-Partition -DriveLetter $env:SystemDrive[0] | Get-Disk).Guid.Trim('{}')
[IO.File]::WriteAllText("$protected\instalado.json", ($played | ConvertTo-Json))
$look = Invoke-As probador ($ask -f 'mirar')
$look
if ($look -match "'entrada': '[^']+'") {
    $next = Invoke-As probador ($ask -f 'usb')
    $next
    Test-That 'elige el proximo arranque sin tocar el orden' ($next -match "'ok': True" -and $next -match "'aceptado': True")
    cmd /c 'bcdedit /enum {fwbootmgr} 2>&1'
    cmd /c 'bcdedit /deletevalue {fwbootmgr} bootsequence 2>&1'
} else {
    'Este firmware no tiene ninguna entrada de ese disco: elegirlo de verdad no se puede probar aqui'
    $next = Invoke-As probador ($ask -f 'usb')
    $next
    Test-That 'si el firmware no deja elegirlo, lo dice, y lo elige la persona' ($next -match "'ok': True" -and $next -match "'aceptado': False")
}
[IO.File]::WriteAllText("$protected\instalado.json", $kept)

$end = Invoke-As probador ($ask -f 'fin')
$end
Test-That 'puede pedir el fin' ($end -match "'ok': True")
foreach ($second in 1..40) { if (-not (Test-Path $protected)) { break }; Start-Sleep 1 }
Start-Sleep 5
Test-That 'la carpeta con privilegios ya no esta' (-not (Test-Path $protected))
Test-That 'las tareas tampoco' (@(Get-ScheduledTask -TaskPath $tasks -ErrorAction SilentlyContinue).Count -eq 0)

# --------------------------------------------------------------------- the journey
Write-Title 'El recorrido, sin reiniciar'
# The computers of GitHub may be waiting for a restart, and nobody is going to give it to them.
$current = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion'
foreach ($key in "$current\WindowsUpdate\Auto Update\RebootRequired", "$current\Component Based Servicing\RebootPending") {
    if (Test-Path $key) { "Pide un reinicio: $key"; Rename-Item $key 'EnsayoDeLucius' -ErrorAction Continue }
}
$plan = (powercfg /getactivescheme) -join ''
$options = '--si', '--sin-reiniciar', '--perfil', 'ensayo'
cmd /c "$usb\EMPEZAR.cmd" @options
Test-That 'EMPEZAR.cmd llega al primer reinicio' ($LASTEXITCODE -eq 0)
Test-That 'hay seis tareas' (@(Get-ScheduledTask -TaskPath $tasks -ErrorAction SilentlyContinue).Count -eq 6)
Get-Content "$usb\resultados\recorrido.json"
Test-That 'EMPEZAR.cmd ha descargado el juego' (Test-Path "$usb\minecraft\listo.json")

$rehearsal = "from pathlib import Path; from comun.journey import Journey; Journey(Path('$usb/')).write_start(ok=True, version='ensayo')"
$tests = @"
from pathlib import Path
from comun.catalogue import BY_NUMBER, ORDER
from comun.journey import Journey
from comun.store import Run
journey = Journey(Path('$usb/'))
journey.write_start(ok=True, version='ensayo')
run = Run(journey.folder, 'so')
for number in ORDER:
    for metric in BY_NUMBER[number].metrics:
        run.add(BY_NUMBER[number], metric, 100.0)
    run.finish_test(BY_NUMBER[number])
run.update_state(terminado_so=True, temperatura=True)
"@
foreach ($part in @(@('ensayo', $rehearsal), @('pruebas', $tests))) {
    Write-Title "LUCIUS, de mentira: $($part[0])"
    "import sys; sys.path.insert(0, '$usb/')`n$($part[1])" | Set-Content -Encoding utf8 "$Work\lucius.py"
    & $python "$Work\lucius.py"
    Test-That "la parte de LUCIUS ($($part[0]))" ($LASTEXITCODE -eq 0)
    $start = Get-Date
    & $python "$usb\windows\empezar.py" --seguir @options
    Test-That "Windows sigue despues ($($part[0])), en $([int]((Get-Date) - $start).TotalSeconds) s" ($LASTEXITCODE -eq 0)
}
foreach ($second in 1..40) { if (-not (Test-Path $protected)) { break }; Start-Sleep 1 }
Start-Sleep 5

Write-Title 'Lo que queda'
$run = Get-ChildItem "$usb\resultados" -Directory | Select-Object -First 1
Get-Content "$usb\resultados\recorrido.json"
Test-That 'el recorrido ha terminado' ((Get-Content "$usb\resultados\recorrido.json" -Raw) -match '"fase": "terminado"')
Test-That 'la carpeta con privilegios ya no esta' (-not (Test-Path $protected))
Test-That 'las tareas tampoco' (@(Get-ScheduledTask -TaskPath $tasks -ErrorAction SilentlyContinue).Count -eq 0)
Test-That 'el plan de energia es el de antes' (((powercfg /getactivescheme) -join '') -eq $plan)
Test-That 'hay informe y archivo para el chat' ((Test-Path "$($run.FullName)\informe.html") -and (Test-Path "$($run.FullName).zip"))
foreach ($name in 'windows-avance.log', 'condiciones-windows.json', 'estado.json', 'informe.md') {
    Write-Title $name
    Get-Content -Encoding UTF8 (Join-Path $run.FullName $name)
}

# Here there is neither a graphics card nor OpenGL. What can be seen is that the game starts with its order
# of Windows, with the mod inside, and gets as far as its graphics. The whole flight is rehearsed in Linux.
Write-Title 'El juego'
$said = @(Get-Content -Encoding UTF8 "$($run.FullName)\minecraft\*.log" -ErrorAction SilentlyContinue | Where-Object { $_ -notmatch '^\s+(- fabric|\|--|\\--|at )' })
$said | Select-Object -First 160 | ForEach-Object { $_.Substring(0, [Math]::Min(300, $_.Length)) }
Test-That 'el juego empieza con su orden de Windows, y el mod dentro' (($said -match 'Setting user: Pruebas') -and ($said -match '- lucius-pruebas'))
$game = Get-Content -Encoding UTF8 "$($run.FullName)\windows.jsonl" | ConvertFrom-Json | Where-Object metrica -eq 'fps_promedio' | Select-Object -First 1
Test-That "el juego arranca y llega a su grafica: $($game.valor) $($game.motivo)" (($null -ne $game.valor) -or ($game.motivo -match 'no puede dibujar'))
Write-Title 'Medidas de Windows'
Get-Content -Encoding UTF8 (Join-Path $run.FullName 'windows.jsonl')

# ---------------------------------------------------------------------- pictures
Write-Title 'Lo que se ve'
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
$jpeg = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$quality = New-Object Drawing.Imaging.EncoderParameters 1
$quality.Param[0] = New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality), 80L
foreach ($order in 'scene', 'window', 'text') {
    $process = Start-Process -FilePath "$usb\programas\listo\windows\ver.exe" -ArgumentList $order, 8 -PassThru -RedirectStandardOutput "$Work\$order.txt"
    Start-Sleep 5
    $size = [Windows.Forms.SystemInformation]::VirtualScreen
    $picture = New-Object Drawing.Bitmap $size.Width, $size.Height
    [Drawing.Graphics]::FromImage($picture).CopyFromScreen($size.Location, [Drawing.Point]::Empty, $size.Size)
    $picture.Save("$Work\$order.jpg", $jpeg, $quality)
    [void] $process.WaitForExit(60000)
    Get-Content "$Work\$order.txt"
    "-----BEGIN $order.jpg-----"
    [Convert]::ToBase64String([IO.File]::ReadAllBytes("$Work\$order.jpg"), 'InsertLineBreaks')
    "-----END $order.jpg-----"
}

Write-Title "Resultado: $script:wrong mal"
exit [int] ($script:wrong -gt 0)
