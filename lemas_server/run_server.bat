@echo off
rem Start the LEMAS-Edit server with the Python of the LEMAS environment.
rem Set these three first (see README):
rem   LEMAS_PYTHON  python.exe of the LEMAS venv
rem   LEMAS_REPO    clone of LEMAS-Edit
rem   LEMAS_MODELS  its pretrained_models folder
if "%LEMAS_PYTHON%"=="" goto missing
if "%LEMAS_REPO%"=="" goto missing
if "%LEMAS_MODELS%"=="" goto missing
set PYTHONDONTWRITEBYTECODE=1
"%LEMAS_PYTHON%" -X utf8 "%~dp0server.py" --lemas-repo "%LEMAS_REPO%" --models "%LEMAS_MODELS%" %*
goto :eof

:missing
echo Set LEMAS_PYTHON, LEMAS_REPO and LEMAS_MODELS before running this script.
exit /b 1
