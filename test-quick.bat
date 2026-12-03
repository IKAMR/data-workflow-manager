@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_GIL=1"
echo.
echo ========================================
echo   DWM hurtigtest - berorte moduler
echo ========================================
py tests\run_targeted.py --level quick
set "RC=%ERRORLEVEL%"
echo.
if "%RC%"=="0" (echo [OK] Hurtigtest bestatt.) else (echo [FEIL] Hurtigtest feilet.)
echo.
pause
exit /b %RC%
