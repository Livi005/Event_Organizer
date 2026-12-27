@echo off
cd /d "%~dp0"
if not exist .venv-web\Scripts\python.exe py -3 -m venv .venv-web || exit /b 1
call .venv-web\Scripts\activate.bat
python -m pip install -r requirements-web.txt || exit /b 1
set PYTHONPATH=%CD%\src
echo Abre http://127.0.0.1:8501
python -m waitress --listen=127.0.0.1:8501 eventide.web.app:app
