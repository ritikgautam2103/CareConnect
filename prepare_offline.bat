@echo off
echo Downloading offline Python wheel packages into offline_packages\...
if not exist offline_packages mkdir offline_packages
python -m pip download -d offline_packages -r backend\requirements.txt

if not exist .venv (
    python -m venv .venv
)
call .venv\Scripts\activate.bat
pip install --no-index --find-links=offline_packages -r backend\requirements.txt

echo Offline setup complete! You can now disconnect from Wi-Fi and run: run_local.bat
pause
