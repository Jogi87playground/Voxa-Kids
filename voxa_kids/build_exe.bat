@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
set "SRC=%CD%"
for %%I in ("%SRC%\..") do set "ROOT=%%~fI"
echo ============================================
echo   AC Uklara Kids - budowanie pliku .exe i instalatora
echo   Kod zrodlowy: %SRC%
echo   Program:      %ROOT%\VoxaKids.exe  (+ _internal\, lang\ i docks\)
echo   Instalator:   %ROOT%\installer\
echo   Portable:     %ROOT%\portable\
echo   Kopie:        %ROOT%\bak\
echo ============================================

rem Uklad folderu glownego (v1.0.1):
rem   VoxaKids.exe, VoxaKids_Demo.bat  - uruchamianie
rem   _internal\ - zasoby runtime PyInstallera (biblioteki, assets, glos lektora w voices\)
rem   lang\      - wersje jezykowe (mozna podmieniac bez przebudowy)
rem   data\      - TYLKO dane w trybie --portable (voxa.db, media, kopie, cache) - NIGDY nie kasowane
rem   bak\       - wszystkie kopie zapasowe (stare wersje programu, pliki .bak)
rem   portable\  - spakowane wersje na pendrive (.zip)
rem   voxa_kids\ - kod zrodlowy (ten folder)
rem Dane dzieci (baza, zdjecia, nagrania) sa w %%LOCALAPPDATA%%\VoxaKids, nie w folderze programu.

if not exist .venv (
  echo Tworze srodowisko .venv...
  py -3.12 -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate.bat
python -c "import PySide6, numpy, sounddevice, pytest, PyInstaller" 2>nul || (
  python -m pip install --upgrade pip >nul
  python -m pip install -r requirements.txt -r requirements-dev.txt pyinstaller || goto :error
)

echo Generuje wielojezyczne poradniki HTML (docks\)...
python scripts\build_docs.py || goto :error

echo Testy automatyczne (pytest)...
python -m pytest -q -p no:cacheprovider --basetemp="%TEMP%\voxa_pytest" tests || goto :error

for /f "delims=" %%v in ('python -c "import voxa; print(voxa.APP_VERSION)"') do set "VER=%%v"
for /f "delims=" %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set "TS=%%t"
if "%VER%"=="" goto :error
echo Wersja: %VER%

rem Puste foldery po dawnym ukladzie (wszystko jest juz w %ROOT%\bak i %ROOT%\portable)
for %%D in (bak release kopia_danych_z_dist) do if exist "%%D" rmdir "%%D" 2>nul

rem Przeniesienie danych z data\ do %%LOCALAPPDATA%%\VoxaKids (tylko jesli tam jeszcze nic nie ma).
python -c "import voxa.config as c; print('Folder danych:', c.DATA_DIR, '(skopiowano z ' + c.MIGRATED_FROM + ')' if c.MIGRATED_FROM else '')"

if not exist data\voices\pl_PL-gosia-medium.onnx (
  echo Pobieram polski glos Piper...
  python scripts\download_voice.py
)

rem --- kopia poprzedniej wersji programu do bak\dist (zanim cokolwiek nadpiszemy) ---
set "OLDBAK=%ROOT%\bak\dist\VoxaKids_przed_%VER%_%TS%"
set "OLDSRC="
if exist "%ROOT%\VoxaKids.exe" set "OLDSRC=%ROOT%"
if not defined OLDSRC if exist "dist\VoxaKids\VoxaKids.exe" set "OLDSRC=%SRC%\dist\VoxaKids"
if defined OLDSRC call :backup_old || goto :error

echo Buduje aplikacje z VoxaKids.spec (to potrwa 1-3 minuty)...
rem Jedyna sciezka budowania: spec decyduje o contents_directory='_internal', upx=False,
rem hiddenimports i excludes. Budowa z linii polecen dublowala ustawienia i rozjezdzala sie
rem z trybem --portable (DATA_DIR = BASE_DIR\data).
python -m PyInstaller --noconfirm --clean --distpath "%SRC%\dist" --workpath "%SRC%\build" VoxaKids.spec || goto :error

echo Buduje osobny program lektora Piper (GPL) - lektor\VoxaLektor.exe...
python -m PyInstaller --noconfirm --clean --distpath "%SRC%\build\lektor_dist" --workpath "%SRC%\build" lektor_piper\VoxaLektor.spec || goto :error
robocopy "%SRC%\build\lektor_dist\lektor" "%SRC%\dist\VoxaKids\lektor" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :error
rem Kod zrodlowy i licencja GPL musza lezec razem z programem lektora.
for %%F in (voxa_lektor.py VoxaLektor.spec COPYING README.txt) do copy /y "lektor_piper\%%F" "%SRC%\dist\VoxaKids\lektor\" >nul || goto :error

set "OUT=%SRC%\dist\VoxaKids"
echo Kopiuje glos lektora, licencje i wersje jezykowe...
rem Glos to zasob programu -> _internal\voices (voxa.config: APP_VOICES_DIR gdy sys.frozen).
rem Licencje i lang\ laduja OBOK .exe (nie w _internal), sa widoczne dla uzytkownika.
if not exist "%OUT%\_internal\voices" mkdir "%OUT%\_internal\voices"
copy /y data\voices\*.onnx* "%OUT%\_internal\voices\" >nul || goto :error
copy /y LICENSE "%OUT%\" >nul
copy /y LICENSE_*.txt "%OUT%\" >nul || goto :error
copy /y THIRD_PARTY_LICENSES*.txt "%OUT%\" >nul || goto :error
robocopy licenses "%OUT%\licenses" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :error
copy /y LICENCJA.txt "%OUT%\" >nul
if exist README.md copy /y README.md "%OUT%\" >nul
if not exist "%OUT%\lang" mkdir "%OUT%\lang"
copy /y lang\*.json "%OUT%\lang\" >nul || goto :error
if not exist "%OUT%\docks" mkdir "%OUT%\docks"
copy /y docks\*.html "%OUT%\docks\" >nul || goto :error
rem skrot uruchomieniowy trybu DEMO dla konsultantow (osobna baza)
> "%OUT%\VoxaKids_Demo.bat" echo @echo off
>> "%OUT%\VoxaKids_Demo.bat" echo start "" "%%~dp0VoxaKids.exe" --demo

echo Instaluje program w folderze glownym: %ROOT%
copy /y "%OUT%\VoxaKids.exe" "%ROOT%\" >nul || goto :error
copy /y "%OUT%\VoxaKids_Demo.bat" "%ROOT%\" >nul || goto :error
for %%F in (LICENSE LICENCJA.txt README.md) do if exist "%OUT%\%%F" copy /y "%OUT%\%%F" "%ROOT%\" >nul
copy /y "%OUT%\LICENSE_*.txt" "%ROOT%\" >nul
copy /y "%OUT%\THIRD_PARTY_LICENSES*.txt" "%ROOT%\" >nul
for %%D in (licenses lektor) do (
  robocopy "%OUT%\%%D" "%ROOT%\%%D" /MIR /NFL /NDL /NJH /NJS /NP >nul
  if errorlevel 8 goto :error
)
rem /MIR WYLACZNIE na zasobach programu (_internal, lang).
rem NIGDY nie robocopy na %ROOT%\data - tam moga lezec dane dziecka (kopie\, voxa.db-wal, voxa.log)
rem i /MIR by je skasowal.
if not exist "%ROOT%\_internal" mkdir "%ROOT%\_internal"
robocopy "%OUT%\_internal" "%ROOT%\_internal" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :error
if not exist "%ROOT%\lang" mkdir "%ROOT%\lang"
robocopy "%OUT%\lang" "%ROOT%\lang" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :error
if not exist "%ROOT%\docks" mkdir "%ROOT%\docks"
robocopy "%OUT%\docks" "%ROOT%\docks" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :error

echo Pakuje wersje portable...
set "PST=%SRC%\build\portable"
if exist "%PST%" rmdir /s /q "%PST%"
robocopy "%OUT%" "%PST%\VoxaKids" /E /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :error
type nul > "%PST%\VoxaKids\portable.txt"
if not exist "%ROOT%\portable" mkdir "%ROOT%\portable"
set "ZIPBASE=%ROOT%\portable\VoxaKids_%VER%_portable"
if exist "%ZIPBASE%.zip" set "ZIPBASE=%ROOT%\portable\VoxaKids_%VER%_portable_%TS%"
python -c "import shutil,sys; shutil.make_archive(sys.argv[1], 'zip', sys.argv[2], 'VoxaKids')" "%ZIPBASE%" "%PST%" || goto :error
rem Suma SHA256 liczona strumieniowo (8 MB blokami) - paczka wazy ~170 MB i nie moze wejsc w pamiec.
python scripts\sha256sum.py "%ZIPBASE%.zip" || goto :error
rmdir /s /q "%PST%"

echo Buduje wersje instalacyjna Windows (AC_Uklara_Kids_v.x.x.x_Setup.exe)...
python scripts\build_installer.py || goto :error

if /i "%~1"=="/skrot" (
  powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\AC Uklara Kids.lnk');$s.TargetPath='%ROOT%\VoxaKids.exe';$s.WorkingDirectory='%ROOT%';$s.IconLocation='%ROOT%\VoxaKids.exe,0';$s.Save()"
  echo Utworzono skrot "AC Uklara Kids" na pulpicie.
)

echo.
echo GOTOWE:
echo   Program:     %ROOT%\VoxaKids.exe
echo   Poradniki:   %ROOT%\docks\index.html  (PL, EN, RU, ZH)
echo   Instalator:  %ROOT%\installer\
echo   Portable:    %ZIPBASE%.zip  (rozpakuj na pendrive; dane dziecka zapisza sie w VoxaKids\data)
echo   Kopia poprzedniej wersji: %ROOT%\bak\dist\
echo Dane dzieci: %%LOCALAPPDATA%%\VoxaKids
exit /b 0

:backup_old
echo Kopia poprzedniej wersji: %OLDBAK%
if not exist "%ROOT%\bak\dist" mkdir "%ROOT%\bak\dist"
if not exist "%OLDBAK%" mkdir "%OLDBAK%"
copy /y "%OLDSRC%\VoxaKids.exe" "%OLDBAK%\" >nul || exit /b 1
if exist "%OLDSRC%\VoxaKids_Demo.bat" copy /y "%OLDSRC%\VoxaKids_Demo.bat" "%OLDBAK%\" >nul
for %%D in (data lang docks licenses lektor _internal) do if exist "%OLDSRC%\%%D" (
  robocopy "%OLDSRC%\%%D" "%OLDBAK%\%%D" /E /NFL /NDL /NJH /NJS /NP >nul
  if errorlevel 8 exit /b 1
)
for %%F in (LICENSE LICENCJA.txt THIRD_PARTY_LICENSES.txt SHA256SUMS.txt) do if exist "%OLDSRC%\%%F" copy /y "%OLDSRC%\%%F" "%OLDBAK%\" >nul
exit /b 0

:error
echo.
echo BLAD podczas budowania. Przewin w gore, aby zobaczyc szczegoly.
echo Folder glowny nie zostal zmieniony, jesli blad wystapil przed krokiem "Instaluje program".
exit /b 1
