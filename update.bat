@echo off
setlocal
pushd "%~dp0" || exit /b 1

set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=%CD%\.venv\Scripts\python.exe"
set "EXIT_CODE=1"

echo [1/4] Checking Python environment...
"%PYTHON%" --version
if errorlevel 1 goto failed

"%PYTHON%" -m twine --version >nul 2>&1
if errorlevel 1 (
    echo Installing Twine...
    "%PYTHON%" -m pip install twine
    if errorlevel 1 goto failed
)

set "VERSION="
for /f "delims=" %%V in ('call "%PYTHON%" setup.py --version') do set "VERSION=%%V"
if not defined VERSION goto failed

echo [2/4] Checking distribution files for everytools %VERSION%...
if not exist "dist\everytools-%VERSION%-*.whl" goto missing_files
if not exist "dist\everytools-%VERSION%.tar.gz" goto missing_files

echo [3/4] Validating package metadata...
"%PYTHON%" -m twine check "dist\everytools-%VERSION%-*.whl" "dist\everytools-%VERSION%.tar.gz"
if errorlevel 1 goto failed
if /i "%~1"=="--check" (
    echo Package check completed successfully.
    goto success
)

echo [4/4] Uploading everytools %VERSION% to PyPI...
"%PYTHON%" -m twine upload --repository pypi --skip-existing --verbose "dist\everytools-%VERSION%-*.whl" "dist\everytools-%VERSION%.tar.gz"
if errorlevel 1 goto failed
echo Upload completed. See the output above for uploaded or skipped files.
goto success

:missing_files
echo ERROR: Current version distribution files are missing. Run build.bat first.
goto failed

:failed
echo ERROR: PyPI update failed. See the output above.
goto finish

:success
set "EXIT_CODE=0"

:finish
popd
if /i not "%~1"=="--check" pause
exit /b %EXIT_CODE%
