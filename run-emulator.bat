@echo off
cd /d "%~dp0"

python -c "import unicorn" >nul 2>&1
if errorlevel 1 (
    echo Unicorn is not installed for this Python interpreter.
    echo Installing Unicorn from emu\requirements.txt...
    python -m pip install -r "emu\requirements.txt"
    if errorlevel 1 (
        echo.
        echo Failed to install Unicorn. Run:
        echo python -m pip install unicorn^>=2.1,^<3
        pause
        exit /b 1
    )
)

python -m emu
if errorlevel 1 pause
