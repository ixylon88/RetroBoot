@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 tools\t14.py %*
goto done
:python
python tools\t14.py %*
:done
set "rbResult=%errorlevel%"
popd
pause
exit /b %rbResult%
