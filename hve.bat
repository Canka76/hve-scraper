@echo off
setlocal
set "PY=py -3"
where py >nul 2>nul || set "PY=python"
%PY% "%~dp0hve_to_md.py" %*
if "%~1"=="" pause
