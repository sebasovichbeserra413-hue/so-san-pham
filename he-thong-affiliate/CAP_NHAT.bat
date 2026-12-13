@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Dang tai ban moi nhat tu GitHub (giu nguyen cau hinh va du lieu)...
python run.py cap-nhat
pause
