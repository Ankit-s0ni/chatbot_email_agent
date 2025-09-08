@echo off
echo Installing Smart Portfolio Assistant...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo Python found!

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install requirements
echo Installing dependencies...
pip install -r requirements.txt

REM Copy environment file
if not exist .env (
    echo Copying environment template...
    copy .env.example .env
    echo.
    echo ⚠️  IMPORTANT: Please edit .env file with your API keys and settings!
    echo    - Add your OpenAI API key
    echo    - Configure email settings
    echo.
)

echo.
echo ✅ Installation complete!
echo.
echo Next steps:
echo 1. Edit .env file with your settings
echo 2. Add your portfolio data to data/ folder
echo 3. Run: python run.py
echo.
pause
