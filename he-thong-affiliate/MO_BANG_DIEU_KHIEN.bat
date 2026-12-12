@echo off
cd /d "%~dp0"
where pythonw >nul 2>&1
if errorlevel 1 (
  python bang_dieu_khien.py
) else (
  start "" pythonw bang_dieu_khien.py
)
