@echo off
setlocal
cd /d "%~dp0"
if exist "Engines\Python\python.exe" (
  "Engines\Python\python.exe" app.py %*
  goto done
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 app.py %*
  goto done
)
where python >nul 2>nul
if not errorlevel 1 (
  python app.py %*
  goto done
)
echo Python introuvable. Lancez Preparer-Python.bat une fois avec Internet.
:done
pause
