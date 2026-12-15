@echo off
title Verificar requisitos
echo ==========================================
echo   Revisando programas instalados
echo ==========================================
echo.

where python >nul 2>nul
if errorlevel 1 goto sin_python
for /f "delims=" %%v in ('python --version') do echo [OK] %%v
goto revisar_git
:sin_python
echo [FALTA] Python - descargalo de https://www.python.org/downloads/
echo         IMPORTANTE: marca la casilla "Add python.exe to PATH" al instalar.

:revisar_git
where git >nul 2>nul
if errorlevel 1 goto sin_git
for /f "delims=" %%v in ('git --version') do echo [OK] %%v
goto revisar_code
:sin_git
echo [FALTA] Git - descargalo de https://git-scm.com/download/win

:revisar_code
where code >nul 2>nul
if errorlevel 1 goto sin_code
echo [OK] VS Code instalado
goto fin
:sin_code
echo [FALTA o sin PATH] VS Code - https://code.visualstudio.com/

:fin
echo.
echo Para este proyecto se recomienda Python 3.10 o superior.
echo.
pause
