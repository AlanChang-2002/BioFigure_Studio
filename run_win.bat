@echo off
REM ============================================================================
REM BioFigure Studio v2.1.0 - Windows One-Click Launcher
REM Extract the downloaded ZIP archive first, then double-click this file.
REM Installs PyQt6 automatically on first run and starts the GUI without a console.
REM ============================================================================
setlocal

REM Force UTF-8 encoding for Python I/O and switch to the script directory
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"

REM Ensure the ZIP archive was extracted (not launched inside a ZIP preview)
if not exist "main.py" goto :NOT_EXTRACTED
if not exist "biofigure_studio\__init__.py" goto :NOT_EXTRACTED

REM Detect Python 3 console (PYCMD) and windowless GUI (PYWCMD) launchers
set "PYCMD="
set "PYWCMD="

where py >nul 2>&1
if errorlevel 1 goto :TRY_PYTHON
py -3 --version >nul 2>&1
if errorlevel 1 goto :TRY_PYTHON
set "PYCMD=py -3"
set "PYWCMD=py -3"
where pyw >nul 2>&1
if not errorlevel 1 set "PYWCMD=pyw -3"
goto :CHECK_PYTHON_VER

:TRY_PYTHON
where python >nul 2>&1
if errorlevel 1 goto :NO_PYTHON
python --version >nul 2>&1
if errorlevel 1 goto :NO_PYTHON
set "PYCMD=python"
set "PYWCMD=python"
where pythonw >nul 2>&1
if not errorlevel 1 set "PYWCMD=pythonw"

:CHECK_PYTHON_VER
REM Require Python 3.10 or newer
%PYCMD% -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 goto :OLD_PYTHON

REM Check whether PyQt6 is already installed before launching
%PYCMD% -c "import PyQt6.QtWidgets" >nul 2>&1
if errorlevel 1 goto :INSTALL_PYQT
goto :LAUNCH_APP

:INSTALL_PYQT
REM Install runtime dependencies automatically on first launch
echo [INFO] Installing PyQt6 for first launch...
if exist "requirements.txt" (
    %PYCMD% -m pip install -r requirements.txt
) else (
    %PYCMD% -m pip install "PyQt6>=6.5.0"
)
if errorlevel 1 goto :PIP_FAIL

:LAUNCH_APP
REM Launch BioFigure Studio detached via pythonw/pyw (no persistent console window)
start "" %PYWCMD% "main.py"
exit /b 0

REM ----------------------------------------------------------------------------
REM Error Handlers
REM ----------------------------------------------------------------------------
:NOT_EXTRACTED
echo [ERROR] Could not find main.py or biofigure_studio\.
echo Please extract the downloaded ZIP file completely before running run_win.bat.
pause
exit /b 1

:NO_PYTHON
echo [ERROR] Python 3.10+ was not found on this PC.
echo Install Python from https://www.python.org/downloads/ and check "Add python.exe to PATH".
echo Or download the standalone Windows .exe from GitHub Releases (no Python required).
pause
exit /b 1

:OLD_PYTHON
echo [ERROR] Python 3.10 or newer is required to run BioFigure Studio.
%PYCMD% --version
echo Please upgrade Python from https://www.python.org/downloads/
echo Or download the standalone Windows .exe from GitHub Releases (no Python required).
pause
exit /b 1

:PIP_FAIL
echo [ERROR] Failed to install PyQt6. Please check your internet connection and try again.
pause
exit /b 1
