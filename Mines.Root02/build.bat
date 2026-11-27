@echo off
setlocal EnableDelayedExpansion
title mines.root02 - Windows Build and Installer Pipeline

echo ======================================================================
echo           mines.root02 - Production Build and Setup Installer
echo                      Developer: Minesh Rathva
echo ======================================================================
echo.

:: Check Python installation
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python 3 is not found in system PATH.
    echo Please install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)

:: Activate virtual environment if present
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

:: Step 1: Validate dependencies
echo [1/7] Validating dependencies...
python -m pip install -r requirements.txt --quiet
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Failed to validate dependencies.
    pause
    exit /b 1
)
echo [OK] Dependencies verified.

:: Step 2: Run project tests
echo [2/7] Running automated verification test suite...
python run_tests.py
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Test suite failed! Build aborted to prevent shipping defective binary.
    pause
    exit /b 1
)
echo [OK] All tests passed.

:: Step 3: Build standalone application using PyInstaller
echo [3/7] Building standalone application with PyInstaller...
if exist "dist\mines.root02.exe" del /f /q "dist\mines.root02.exe"
python -m PyInstaller Mines.Root02.spec --noconfirm --clean
if %ERRORLEVEL% neq 0 (
    echo [ERROR] PyInstaller compilation failed.
    pause
    exit /b 1
)
echo [OK] Standalone executable compiled.

:: Step 4: Verify packaged executable
echo [4/7] Verifying packaged executable integrity...
if not exist "dist\mines.root02.exe" (
    echo [ERROR] Packaged executable dist\mines.root02.exe was not produced!
    pause
    exit /b 1
)
dist\mines.root02.exe --test-mode
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Packaged executable verification failed in test mode!
    pause
    exit /b 1
)
echo [OK] Packaged executable verified successfully.

:: Step 5: Compile Inno Setup installer
echo [5/7] Compiling Windows Setup Installer with Inno Setup...
set "ISCC_PATH="
if exist "%~dp0tools\inno\ISCC.exe" set "ISCC_PATH=%~dp0tools\inno\ISCC.exe"
if not defined ISCC_PATH if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC_PATH=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC_PATH if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC_PATH=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC_PATH if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC_PATH=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if defined ISCC_PATH (
    "%ISCC_PATH%" installer.iss
    if !ERRORLEVEL! neq 0 (
        echo [ERROR] Inno Setup compilation failed!
        pause
        exit /b 1
    )
    echo [OK] Inno Setup compilation succeeded.
) else (
    echo [WARNING] Inno Setup 6 compiler (ISCC.exe) not found in standard paths.
    echo Standalone executable is available at dist\mines.root02.exe.
)

:: Step 6: Validate output files
echo [6/7] Validating output files...
set "BUILD_VALID=1"
if not exist "dist\mines.root02.exe" (
    echo [FAIL] dist\mines.root02.exe is missing!
    set "BUILD_VALID=0"
)
if exist "%ISCC_PATH%" (
    if not exist "dist\installer\mines.root02-Setup-1.1.0.exe" (
        echo [FAIL] dist\installer\mines.root02-Setup-1.1.0.exe is missing!
        set "BUILD_VALID=0"
    )
)
if "!BUILD_VALID!"=="0" (
    echo [ERROR] Output file validation failed!
    pause
    exit /b 1
)
echo [OK] Output deliverables validated.

:: Step 7: Display final build status
echo [7/7] Displaying final build status...
echo.
echo ======================================================================
echo [SUCCESS] mines.root02 production build completed successfully!
echo ======================================================================
echo - Standalone Portable EXE : %CD%\dist\mines.root02.exe
if exist "dist\installer\mines.root02-Setup-1.1.0.exe" (
    echo - Windows Setup Installer : %CD%\dist\installer\mines.root02-Setup-1.1.0.exe
)
echo.
echo Key Architecture Guarantees:
echo - Target machines require NO Python, Git, or runtime dependencies.
echo - Runs with Standard Windows User privileges (No UAC / admin required).
echo - Default installation: %%LOCALAPPDATA%%\Programs\mines.root02
echo - 100%% Local Data Storage: All settings, snippets, and stats stay in [InstallDir]\data
echo - Complete offline privacy: Zero cloud sync, zero telemetry, zero analytics.
echo ======================================================================
echo.
pause
