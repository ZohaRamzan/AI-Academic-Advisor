@echo off
cd /d "%~dp0"
if not exist env\Scripts\python.exe (
  echo Virtual environment "env" not found.
  pause
  exit /b
)
env\Scripts\python.exe -m streamlit run app.py
pause
