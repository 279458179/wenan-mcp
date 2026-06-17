$ErrorActionPreference = "Stop"
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --console --name "MediaCopyAssistantMCP" mcp_server.py
Write-Host "MCP EXE created at dist\MediaCopyAssistantMCP\MediaCopyAssistantMCP.exe"
