@echo off
chcp 65001 >nul
echo === Shorts Fabrikasi v2 kurulumu ===
where ffmpeg >nul 2>nul || winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
where node >nul 2>nul || winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cd motor
call npm install
cd ..
echo.
echo Kurulum bitti. FFmpeg veya Node yeni kurulduysa bu pencereyi kapatip yeniden ac.
pause
