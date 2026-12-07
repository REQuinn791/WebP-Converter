@echo off
cd /d "%~dp0"
py -3.12 -m venv .build-venv || goto fail
call .build-venv\Scripts\activate.bat
python -m pip install -r requirements.txt "pyinstaller>=6,<7" || goto fail
python build.py || goto fail
explorer dist
pause
exit /b 0
:fail
pause
exit /b 1
