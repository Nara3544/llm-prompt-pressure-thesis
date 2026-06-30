@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "DESKTOP_ROOT=%LOCALAPPDATA%\GitHubDesktop"

if not exist "%DESKTOP_ROOT%" (
    echo GitHub Desktop folder not found: %DESKTOP_ROOT% 1>&2
    exit /b 1
)

for /f "delims=" %%D in ('dir /b /ad /o-n "%DESKTOP_ROOT%\app-*" 2^>nul') do (
    set "GIT_EXE=%DESKTOP_ROOT%\%%D\resources\app\git\cmd\git.exe"
    if exist "!GIT_EXE!" (
        "!GIT_EXE!" %*
        exit /b !ERRORLEVEL!
    )
)

echo GitHub Desktop bundled git.exe was not found under %DESKTOP_ROOT% 1>&2
exit /b 1
