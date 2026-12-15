@echo off
title Crear usuario administrador
cd /d "%~dp0"
if not exist venv\Scripts\activate.bat goto sin_instalar
call venv\Scripts\activate.bat
echo Crea tu usuario para entrar a http://127.0.0.1:8000/admin/
python manage.py createsuperuser
pause
exit /b 0

:sin_instalar
echo Primero ejecuta instalar.bat
pause
exit /b 1
