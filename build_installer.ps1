$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Building FolderSyncTool installer..."
python -m pip install --upgrade pip pyinstaller pywin32 cryptography Send2Trash
python -m PyInstaller --noconsole --name FolderSyncTool --icon assets/folder_sync_logo.ico main.py

Write-Host "Build complete: dist\FolderSyncTool"
