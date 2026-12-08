@echo off
set "VIRTUAL_ENV=%~dp0..\SmartParking\.venv313"
for %%I in ("%VIRTUAL_ENV%") do set "VIRTUAL_ENV=%%~fI"
if not exist "%VIRTUAL_ENV%\Scripts\python.exe" (
    echo Python environment not found: "%VIRTUAL_ENV%"
    exit /b 1
)
set "PATH=%VIRTUAL_ENV%\Scripts;%PATH%"
set "VIRTUAL_ENV_PROMPT=.venv313"
if not defined PROMPT set "PROMPT=$P$G"
set "PROMPT=(.venv313) %PROMPT%"
