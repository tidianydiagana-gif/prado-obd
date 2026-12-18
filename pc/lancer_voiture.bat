@echo off
cd /d "%~dp0"
set /p PORT="Port de l adaptateur (ex. COM5, vide = auto) : "
if "%PORT%"=="" (python prado_obd.py) else (python prado_obd.py --port %PORT%)
pause
