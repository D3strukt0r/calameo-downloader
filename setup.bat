@echo off
REM Setup script for Calameo Downloader (Windows)

echo Setting up Calameo Downloader...

REM Check for enhanced mode
set ENHANCED=false
if "%1"=="--enhanced" set ENHANCED=true
if "%1"=="enhanced" set ENHANCED=true

if "%ENHANCED%"=="true" (
    echo Enhanced mode: Will install additional dependencies for better font support
)

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is required but not installed.
    pause
    exit /b 1
)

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
echo Installing core dependencies...
pip install -r requirements.txt

REM Install enhanced dependencies if requested
if "%ENHANCED%"=="true" (
    echo.
    echo Installing enhanced dependencies...
    pip install svglib reportlab
    
    echo.
    echo Checking for system converters...
    
    REM Check for Inkscape
    where inkscape >nul 2>&1
    if %errorlevel%==0 (
        echo √ Inkscape found - excellent font support
    ) else (
        echo × Inkscape not found. Download from:
        echo   https://inkscape.org/release/
    )
    
    REM Check for wkhtmltopdf
    where wkhtmltopdf >nul 2>&1
    if %errorlevel%==0 (
        echo √ wkhtmltopdf found
    ) else (
        echo × wkhtmltopdf not found. Download from:
        echo   https://wkhtmltopdf.org/downloads.html
    )
)

echo.
echo Setup complete!
echo.
echo To use the downloader:
echo 1. Activate the virtual environment:
echo    venv\Scripts\activate.bat
echo.

if "%ENHANCED%"=="true" (
    echo 2. Run the enhanced downloader - better font support:
    echo    python calameo_downloader_enhanced.py --url "YOUR_URL" --pages NUMBER
    echo.
    echo    You can specify a converter:
    echo    python calameo_downloader_enhanced.py --url "YOUR_URL" --pages NUMBER --converter inkscape
) else (
    echo 2. Run the downloader:
    echo    python calameo_downloader.py --url "YOUR_URL" --pages NUMBER
    echo.
    echo    For better font support, run: setup.bat enhanced
)

echo.
echo 3. When done, deactivate with:
echo    deactivate
echo.
pause