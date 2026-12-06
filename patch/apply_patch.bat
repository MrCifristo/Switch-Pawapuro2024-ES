@echo off
setlocal EnableDelayedExpansion
title Pawapuro 2024-2025 English patch
cd /d "%~dp0"

echo ============================================================
echo  Pawapuro 2024-2025 (Switch) - English fan translation
echo ============================================================
echo.
echo  Put in THIS folder:
echo    - your 4 original files (game update v1.15.0):
echo        main  RES00.RDB  RES00.RDI  RES10.RDB
echo    - the 4 pawapuro2024-en_*.xdelta files from the release
echo    - xdelta3.exe (included in pawapuro2024-en_tools.zip)
echo.

set "P=pawapuro2024-en"
set "OUT=Pawapuro2024-EN"

if not exist "xdelta3.exe" ( set "MSG=xdelta3.exe not found. Extract pawapuro2024-en_tools.zip into this folder." & goto :err )
for %%F in (main RES00.RDB RES00.RDI RES10.RDB) do (
  if not exist "%%F" ( set "MSG=%%F not found. Put your 4 original game files in this folder." & goto :err )
  if not exist "%P%_%%F.xdelta" ( set "MSG=%P%_%%F.xdelta not found. Download all 4 .xdelta files from the release." & goto :err )
)

echo [check] Verifying your original files (RES00.RDB takes a while)...
call :md5 main      9164c7dc613bc2a447582ccee64c2256 || goto :err
call :md5 RES00.RDI 3642336a108111be55a6851d3f2328db || goto :err
call :md5 RES10.RDB f31f0418f0d6096d848fde10511c0878 || goto :err
call :md5 RES00.RDB 46ccf287fd62e9e2d51b193e788555a0 || goto :err

if not exist "%OUT%\exefs" mkdir "%OUT%\exefs"
if not exist "%OUT%\romfs\cdvdroot" mkdir "%OUT%\romfs\cdvdroot"

echo [1/4] Patching main...
xdelta3.exe -d -f -s "main" "%P%_main.xdelta" "%OUT%\exefs\main"
if errorlevel 1 ( set "MSG=Patching main failed." & goto :err )

echo [2/4] Patching RES00.RDI...
xdelta3.exe -d -f -s "RES00.RDI" "%P%_RES00.RDI.xdelta" "%OUT%\romfs\cdvdroot\RES00.RDI"
if errorlevel 1 ( set "MSG=Patching RES00.RDI failed." & goto :err )

echo [3/4] Patching RES10.RDB...
xdelta3.exe -d -f -s "RES10.RDB" "%P%_RES10.RDB.xdelta" "%OUT%\romfs\cdvdroot\RES10.RDB"
if errorlevel 1 ( set "MSG=Patching RES10.RDB failed." & goto :err )

echo [4/4] Patching RES00.RDB... (6.6 GB, takes a few minutes)
xdelta3.exe -B 268435456 -d -f -s "RES00.RDB" "%P%_RES00.RDB.xdelta" "%OUT%\romfs\cdvdroot\RES00.RDB"
if errorlevel 1 ( set "MSG=Patching RES00.RDB failed (corrupt download or not enough disk space)." & goto :err )

echo.
echo ============================================================
echo  Done. Created folder: %OUT%\
echo.
echo  Eden / yuzu-based:  right-click the game ^> Open Mod Data Location,
echo                      copy the whole %OUT% folder there.
echo  Ryujinx-based:      right-click the game ^> Open Mods Directory,
echo                      copy the whole %OUT% folder there.
echo  Switch (Atmosphere, exFAT SD card): copy the CONTENTS of %OUT%
echo                      (exefs and romfs) to
echo                      \atmosphere\contents\0100d1c01c194000\
echo ============================================================
pause
exit /b 0

:md5
set "H="
for /f "skip=1 delims=" %%H in ('certutil -hashfile "%~1" MD5') do if not defined H set "H=%%H"
set "H=!H: =!"
if /i "!H!"=="%~2" (
  echo   OK  %~1
  exit /b 0
)
set "MSG=MD5 mismatch for %~1 (expected %~2, got !H!). This patch needs a dump of game update v1.15.0; 'main' must come from the update's ExeFS."
exit /b 1

:err
echo.
echo ERROR: %MSG%
echo.
pause
exit /b 1
