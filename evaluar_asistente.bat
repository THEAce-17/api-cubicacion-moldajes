@echo off
title Evaluar asistente de IA
cd /d "%~dp0"
if not exist venv\Scripts\python.exe goto sin_instalar
call venv\Scripts\activate.bat
echo 1. Interprete local por reglas (linea base):
python manage.py evaluar_asistente --proveedor reglas --salida evaluacion_reglas.md
echo.
echo 2. Proveedor configurado en .env (Claude u OpenAI; consume tokens):
python manage.py evaluar_asistente --salida evaluacion_ia.md
echo.
echo Reportes guardados en evaluacion_reglas.md y evaluacion_ia.md
pause
exit /b 0

:sin_instalar
echo Primero ejecuta instalar.bat
pause
exit /b 1
