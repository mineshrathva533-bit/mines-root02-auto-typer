@echo off
setlocal EnableDelayedExpansion
title Mines.Root02 - Build Portable Windows Executable

echo ======================================================================
echo           Mines.Root02 - Windows Portable Build Script
echo ======================================================================
echo.

:: 1. Check Python installation
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python is not found in system PATH.
    echo Please install Python 3.10+ from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo [1/5] Checking Python version...
python --version

:: 2. Create or verify virtual environment
if not exist "venv" (
    echo [2/5] Creating dedicated build virtual environment (venv)...
    python -m venv venv
    if %ERRORLEVEL% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [2/5] Existing virtual environment found.
)

call venv\Scripts\activate.bat

:: 3. Install build and runtime dependencies
echo [3/5] Installing dependencies from requirements.txt...
pip install --upgrade pip
pip install -r requirements.txt
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Failed to install required packages.
    pause
    exit /b 1
)

:: 4. Run automated test suite
echo [4/5] Running automated verification test suite...
python run_tests.py
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Test suite failed! Build aborted to prevent shipping defective binary.
    pause
    exit /b 1
)

:: 5. Package with PyInstaller
echo [5/5] Compiling standalone portable Mines.Root02.exe...
if exist "dist\Mines.Root02.exe" del /f /q "dist\Mines.Root02.exe"

python -m PyInstaller Mines.Root02.spec --noconfirm --clean
if %ERRORLEVEL% neq 0 (
    echo [ERROR] PyInstaller compilation failed.
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo [SUCCESS] Build completed successfully!
echo Standalone Portable Executable created at:
echo    %CD%\dist\Mines.Root02.exe
echo.
echo Note:
echo - This executable is completely portable and requires NO Python on the user's PC.
echo - Runs with standard Windows user permissions (No administrator rights required).
echo ======================================================================
echo.
pause
