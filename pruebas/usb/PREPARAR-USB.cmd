@echo off
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Opens preparar-usb.ps1, that writes the disk of the performance tests on a USB, as administrator.
set "LUCIUS_USB=%~dp0preparar-usb.ps1"
if not exist "%LUCIUS_USB%" (
    echo Primero extrae el zip: clic derecho sobre el, "Extraer todo". Despues abre PREPARAR-USB.cmd en la carpeta que sale.
    pause
    exit /b 1
)
powershell -NoProfile -Command "Start-Process powershell -Verb RunAs -ErrorAction Stop -ArgumentList ('-NoProfile -ExecutionPolicy Bypass -File ' + [char]34 + $env:LUCIUS_USB + [char]34)" 2>nul
if errorlevel 1 (
    echo Sin ese permiso no puedo escribir en el USB. No he cambiado nada.
    pause
)
