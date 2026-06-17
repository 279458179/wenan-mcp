$ErrorActionPreference = "Stop"
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --windowed --name "MediaCopyAssistantNoApi" main.py
Write-Host "EXE created at dist\MediaCopyAssistantNoApi\MediaCopyAssistantNoApi.exe"
