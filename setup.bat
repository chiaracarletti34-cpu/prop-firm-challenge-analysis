@echo off
cd /d "%~dp0"
echo.
echo === 1/3 Controllo Python ===
python --version
if errorlevel 1 (
  echo.
  echo ERRORE: Python non trovato. Installalo da python.org spuntando "Add Python to PATH".
  pause
  exit /b 1
)
echo.
echo === 2/3 Creo l'ambiente virtuale .venv ===
if not exist .venv python -m venv .venv
echo.
echo === 3/3 Installo le librerie (1-2 minuti) ===
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
echo.
echo === FATTO. Puoi chiudere questa finestra. ===
pause
