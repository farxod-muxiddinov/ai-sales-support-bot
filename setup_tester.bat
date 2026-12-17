@echo off
chcp 65001 >nul
title Telegram test account setup
cd /d "%~dp0"

echo ============================================================
echo  Telegram TEST account setup (one time)
echo ============================================================
echo  You will need:
echo   1. API ID and API hash from https://my.telegram.org
echo      (Log in - API development tools - create an app)
echo   2. The phone number of the TEST account
echo   3. The login code Telegram sends to that account
echo.
echo  Everything stays on this computer, in tools\tester\
echo  (tester.env and tester.session). Never share these files.
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python environment...
    python -m venv .venv || goto :error
)

echo Installing the Telegram client library...
".venv\Scripts\python.exe" -m pip install -q -r requirements-dev.txt telethon || goto :error

".venv\Scripts\python.exe" tools\tester\login.py || goto :error

echo.
echo Done. Close this window and tell Claude: tayyor
pause
exit /b 0

:error
echo.
echo Something went wrong. Read the message above and run this file again.
pause
exit /b 1
