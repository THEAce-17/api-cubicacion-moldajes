@echo off
title Instalar API Cubicacion y Moldajes
cd /d "%~dp0"
echo ==========================================
echo   Instalando API Cubicacion y Moldajes
echo ==========================================
echo.

where python >nul 2>nul
if errorlevel 1 goto sin_python

if exist venv\Scripts\activate.bat goto activar
echo [1/5] Creando entorno virtual...
python -m venv venv
if errorlevel 1 goto error

:activar
call venv\Scripts\activate.bat

echo [2/5] Instalando dependencias...
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt -r requirements-mcp.txt --quiet
if errorlevel 1 goto error

echo [3/5] Creando archivo .env...
python scripts\generar_env.py

echo [4/5] Creando base de datos...
python manage.py migrate
if errorlevel 1 goto error

echo [5/5] Cargando datos de ejemplo...
python manage.py cargar_demo

echo.
echo ==========================================
echo   LISTO. Ahora ejecuta: ejecutar.bat
echo   Usuario demo: demo  /  Clave: demo12345
echo ==========================================
pause
exit /b 0

:sin_python
echo [ERROR] No se encontro Python.
echo Instalalo desde https://www.python.org/downloads/
echo y marca la casilla "Add python.exe to PATH".
pause
exit /b 1

:error
echo.
echo [ERROR] Algo fallo. Copia el mensaje de arriba y envialo a Claude.
pause
exit /b 1
