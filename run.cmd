@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if /i "%~1"=="build" goto build
"%PY%" -B -m examples.arithmetic %*
set "CODE=%errorlevel%"
if "%~1"=="" pause
goto done
:build
"%PY%" -B -m examples.sum.build
set "CODE=%errorlevel%"
:done
popd
exit /b %CODE%
