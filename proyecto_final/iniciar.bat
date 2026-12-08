@echo off

cd /d "%~dp0"

if not exist "venv\Scripts\activate.bat" (
    echo No se encontro el entorno virtual en venv.
    echo Crea el entorno e instala las dependencias siguiendo el README.md.
    pause
    exit /b 1
)

start "API FastAPI" cmd /k "call venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --port 8000"

powershell -NoProfile -Command "$deadline = (Get-Date).AddSeconds(30); while ((Get-Date) -lt $deadline) { try { $null = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 2; exit 0 } catch { Start-Sleep -Seconds 1 } }; exit 1"
if errorlevel 1 (
    echo FastAPI no respondio en 30 segundos. Revisa la ventana "API FastAPI".
    pause
    exit /b 1
)

start "ChatBot Streamlit" cmd /k "call venv\Scripts\activate.bat && python -m streamlit run ui\streamlit_app.py"