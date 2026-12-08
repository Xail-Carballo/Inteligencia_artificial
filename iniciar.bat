@echo off

start cmd /k "python -m uvicorn app.main:app --reload"

timeout /t 3 > nul

start cmd /k "streamlit run ui/app.py"