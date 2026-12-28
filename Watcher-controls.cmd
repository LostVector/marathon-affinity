@echo off
setlocal
cd /d "%~dp0"
if exist watch.status type watch.status
echo.
echo Pause or stop prevents future changes. Use python Watch.py undo to undo a current change.
choice /c PRSX /m "Pause, Resume, Stop, or eXit menu"
if errorlevel 4 exit /b
if errorlevel 3 (
 echo stop>watch.stop
 echo Stop requested. Allow up to 15 seconds.
) else if errorlevel 2 (
 if exist watch.paused del /q watch.paused
 echo Resume requested. If stopped, start Wait-for-Marathon.cmd.
) else if errorlevel 1 (
 echo pause>watch.paused
 echo Pause requested.
)
pause
