@echo off
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Writes the disk of the performance tests on a USB. See preparar-usb.ps1.
title Preparar el USB de las pruebas de LUCIUS
set "LUCIUS_USB=%~f0"
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath $env:LUCIUS_USB"
    exit /b
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0preparar-usb.ps1"
pause
