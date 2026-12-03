@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_GIL=1"
echo.
echo ========================================
echo   DWM GUI-regresjon - utvidet utvalg
echo ========================================
py tests\run_targeted.py --level gui
set "RC=%ERRORLEVEL%"
echo.
if "%RC%"=="0" (echo [OK] GUI-test bestatt.) else (echo [FEIL] GUI-test feilet.)
echo.
pause
exit /b %RC%
