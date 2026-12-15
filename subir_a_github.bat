@echo off
title Subir proyecto a GitHub
cd /d "%~dp0"
set REPO=api-cubicacion-moldajes
set USUARIO=THEAce-17

where git >nul 2>nul
if errorlevel 1 goto sin_git

echo ==========================================
echo   Subir %REPO% a GitHub
echo   Requisito: el repo vacio %USUARIO%/%REPO% debe existir
echo   en GitHub, creado en https://github.com/new
echo ==========================================
echo.

rem Activar GitHub Actions (tests automaticos)
if not exist .github\workflows mkdir .github\workflows
if not exist .github\workflows\tests.yml copy scripts\ci\tests.yml .github\workflows\tests.yml >nul

set MSG=API REST de cubicacion y moldajes: obras, elementos, JWT, Swagger y tests
if exist .git set MSG=Actualizacion del proyecto

if exist .git goto ya_iniciado
git init -b main
:ya_iniciado

rem Si git no tiene nombre/correo configurado, usar los de GitHub solo en este repo
git config user.name >nul 2>nul
if errorlevel 1 git config user.name "Jairo Contreras"
git config user.email >nul 2>nul
if errorlevel 1 git config user.email "%USUARIO%@users.noreply.github.com"

git add .
git commit -m "%MSG%"

git remote get-url origin >nul 2>nul
if errorlevel 1 git remote add origin https://github.com/%USUARIO%/%REPO%.git

echo.
echo Subiendo... si se abre una ventana de GitHub, inicia sesion y autoriza.
git push -u origin main
if errorlevel 1 goto error

echo.
echo ==========================================
echo   LISTO: https://github.com/%USUARIO%/%REPO%
echo ==========================================
start "" https://github.com/%USUARIO%/%REPO%
pause
exit /b 0

:sin_git
echo [ERROR] Git no esta instalado. Descargalo de https://git-scm.com/download/win
pause
exit /b 1

:error
echo.
echo [ERROR] No se pudo subir. Copia el mensaje de arriba y envialo a Claude.
pause
exit /b 1
