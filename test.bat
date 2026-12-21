@echo off
setlocal
cd /d "%~dp0"
set "QT_QPA_PLATFORM=offscreen"
chcp 65001 >nul

set "PYTHON_GIL=1"
set "QT_PY_FLAG="
if /i "%~1"=="native" (
 for %%V in (3.15 3.14 3.13 3.12 3.11 3.10) do (
  if not defined QT_PY_FLAG (
   py -%%V -c "import sys,sysconfig; from PySide6.QtWidgets import QApplication; sys.exit(1 if sysconfig.get_config_var('Py_GIL_DISABLED') else 0)" >nul 2>&1
   if not errorlevel 1 set "QT_PY_FLAG=-%%V"
  )
 )
 if not defined QT_PY_FLAG (
  echo [FEIL] Vanlig Python med PySide6 ikke funnet.
  exit /b 2
 )
)
set "APP_VERSION=?"
for /f "delims=" %%V in ('py %QT_PY_FLAG% -c "from version import VERSION; print(VERSION)"') do set "APP_VERSION=%%V"

title Noark 5 Workflow Manager v%APP_VERSION% - Tester
mode con: cols=140 lines=45

if exist "docs\test-results\.last-test-summary.txt" del /q "docs\test-results\.last-test-summary.txt" >nul 2>&1

echo.
echo ========================================
echo   Noark 5 Workflow Manager - Tester
echo   Versjon: %APP_VERSION%
echo ========================================
echo.

if defined QT_PY_FLAG (
    py %QT_PY_FLAG% tests\run_tests.py
) else (
    py tests\run_tests.py
)
set "EXITCODE=%ERRORLEVEL%"

echo.
if "%EXITCODE%"=="0" (
    echo [OK] Alle tester bestatt.
) else (
    echo [FEIL] En eller flere tester feilet.
)

set "TOTAL=?"
set "PASSED=?"
set "FAILED=?"
set "ERRORS=?"
set "SKIPPED=?"
if exist "docs\test-results\.last-test-summary.txt" (
    for /f "usebackq tokens=1,* delims==" %%A in ("docs\test-results\.last-test-summary.txt") do (
        if "%%A"=="TOTAL" set "TOTAL=%%B"
        if "%%A"=="PASSED" set "PASSED=%%B"
        if "%%A"=="FAILED" set "FAILED=%%B"
        if "%%A"=="ERRORS" set "ERRORS=%%B"
        if "%%A"=="SKIPPED" set "SKIPPED=%%B"
    )
)

echo.
echo ========================================
echo   Testoppsummering v%APP_VERSION%
echo ========================================
echo   Tester kjort:        %TOTAL%
echo   Bestatt:             %PASSED%
echo   Feilet:              %FAILED%
echo   Feil under kjoring:  %ERRORS%
echo   Hoppet over:         %SKIPPED%
echo ========================================
echo.
echo   Rapport: docs\test-results\v%APP_VERSION%.md
echo.
pause
exit /b %EXITCODE%
