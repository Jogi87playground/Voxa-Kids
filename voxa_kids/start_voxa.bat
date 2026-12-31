@echo off
title AC Uklara Kids
cd /d "%~dp0"
if exist .venv\Lib\site-packages\PySide6 if exist .venv\Lib\site-packages\sounddevice.py goto :run

echo Tworze srodowisko .venv i instaluje pakiety...
if not exist .venv\Scripts\pythonw.exe py -3.12 -m venv .venv || python -m venv .venv || goto :error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || goto :error
python scripts\download_voice.py

:run
rem pythonw.exe + start: program dziala bez konsoli, a to okno od razu sie zamyka.
rem Bledy programu sa zapisywane w voxa.log w folderze danych.
start "" ".venv\Scripts\pythonw.exe" main.py %*
exit /b 0

:error
echo.
echo BLAD instalacji. Szczegoly sa powyzej.
pause
exit /b 1
