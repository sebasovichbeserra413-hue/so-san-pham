@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Cai dat he thong Affiliate
echo ============================================================
echo   CAI DAT HE THONG AFFILIATE  (chi can chay 1 lan)
echo ============================================================
echo.

rem ---- 1. Python
python --version >nul 2>&1
if errorlevel 1 (
  echo [1/5] Chua co Python - dang cai Python 3.12 ...
  winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements
  echo.
  echo ===> Da cai Python. HAY TAT CUA SO NAY va BAM DUP LAI CAI_DAT.bat de cai tiep.
  pause
  exit /b
)
echo [1/5] Python: OK

rem ---- 2. ffmpeg
where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo [2/5] Dang cai ffmpeg ^(dung video^) ...
  winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
) else (
  echo [2/5] ffmpeg: OK
)

rem ---- 3. Thu vien Python
echo [3/5] Dang cai thu vien Python ...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo LOI: khong cai duoc thu vien. Kiem tra mang roi chay lai.
  pause
  exit /b 1
)

rem ---- 4. Trinh duyet du phong
echo [4/5] Dang tai trinh duyet du phong ^(Chromium^) ...
python -m playwright install chromium

rem ---- 5. Thu muc + loi tat ngoai Desktop
echo [5/5] Tao thu muc va loi tat ngoai man hinh ...
if not exist du_lieu mkdir du_lieu
if not exist nhap\san_pham mkdir nhap\san_pham
if not exist nhap\bao_cao_shopee mkdir nhap\bao_cao_shopee
if not exist nhac_nen mkdir nhac_nen
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Bang dieu khien Affiliate.lnk');" ^
  "$s.TargetPath='%~dp0MO_BANG_DIEU_KHIEN.bat'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save()"

echo.
echo ============================================================
echo   XONG! Ngoai Desktop da co loi tat "Bang dieu khien Affiliate".
echo   Neu vua cai ffmpeg lan dau: KHOI DONG LAI MAY truoc khi chay.
echo ============================================================
pause
