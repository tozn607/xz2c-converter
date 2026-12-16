@echo off
chcp 65001 >nul
set PYTHONUTF8=1
setlocal

cd /d "%~dp0"

where py >nul 2>&1
if %errorlevel%==0 (
    py -3 main.py %*
    goto :done
)

where python >nul 2>&1
if %errorlevel%==0 (
    python main.py %*
    goto :done
)

where python3 >nul 2>&1
if %errorlevel%==0 (
    python3 main.py %*
    goto :done
)

echo [ERROR] Python 3.8+ not found. Please install Python 3 and add it to PATH.
pause
exit /b 1

:done
if %errorlevel% neq 0 pause
