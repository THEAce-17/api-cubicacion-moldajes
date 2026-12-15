@echo off
title API Cubicacion y Moldajes - servidor
cd /d "%~dp0"
if not exist venv\Scripts\activate.bat goto sin_instalar
call venv\Scripts\activate.bat

echo ==========================================
echo   Servidor en http://127.0.0.1:8000
echo   Documentacion: http://127.0.0.1:8000/api/docs/
echo   Para detenerlo: cierra esta ventana o Ctrl+C
echo ==========================================
start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:8000/api/docs/"
python manage.py runserver
pause
exit /b 0

:sin_instalar
echo Primero ejecuta instalar.bat
pause
exit /b 1
