$ErrorActionPreference = "Stop"
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --windowed --name "MediaCopyAssistant" main.py
Write-Host "EXE created at dist\MediaCopyAssistant\MediaCopyAssistant.exe"
