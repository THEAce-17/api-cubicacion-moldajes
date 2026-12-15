@echo off
title Tests - API Cubicacion y Moldajes
cd /d "%~dp0"
if not exist venv\Scripts\activate.bat goto sin_instalar
call venv\Scripts\activate.bat
python manage.py test -v 2
pause
exit /b 0

:sin_instalar
echo Primero ejecuta instalar.bat
pause
exit /b 1
