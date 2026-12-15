@echo off
title Conectar la API a Claude Desktop (MCP)
cd /d "%~dp0"
if not exist venv\Scripts\python.exe goto sin_instalar
call venv\Scripts\activate.bat
echo Instalando el SDK de MCP...
pip install -r requirements-mcp.txt --quiet
if errorlevel 1 goto error
echo.
echo Presiona Enter para usar los valores entre corchetes.
echo.
python mcp_server\instalar_en_claude.py
if errorlevel 1 goto error
echo.
echo Prueba en Claude Desktop: "lista mis obras" o "cuanto moldaje lleva un muro de 6 por 2,40 de 20"
pause
exit /b 0

:sin_instalar
echo Primero ejecuta instalar.bat
pause
exit /b 1

:error
echo [ERROR] Algo fallo. Copia el mensaje de arriba y envialo a Claude.
pause
exit /b 1
