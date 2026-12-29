@echo off
cd /d "%~dp0"
rem Informes en formato GORE (borrador Word en reportes\).
rem   generar_reporte.bat                      el ultimo periodo completo (segun la fecha de hoy)
rem   generar_reporte.bat --mensual 2026-11    mes completo (1 al 30/31)
rem   generar_reporte.bat --quincena 2026-11   primera quincena (1 al 15)
echo Actualizando datos desde GitHub...
git pull --ff-only origin main
if errorlevel 1 echo AVISO: no se pudo actualizar; se usaran los datos que hay en esta PC.
python scripts\reporte_oficio.py %*
if errorlevel 1 (echo. & echo No se genero el informe. & pause & exit /b 1)
start "" reportes
pause
