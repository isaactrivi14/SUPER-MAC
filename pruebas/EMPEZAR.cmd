@echo off
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Starts the performance tests, or goes on with them. See windows\empezar.py.
title Pruebas de LUCIUS
set PYTHONUTF8=1
"%~dp0python\python.exe" "%~dp0windows\empezar.py" %*
