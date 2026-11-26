# Folder Sync Tool

A Windows-friendly Python GUI that continuously mirrors a source folder to a target folder. It detects created, updated, and deleted files by polling and copies changes atomically with retries for locked files.

## Run

```powershell
python main.py
```

Enter local paths directly, or enter a server/host plus a folder. UNC paths can be entered directly in the folder field. Port is recorded in the configuration for your deployment context; standard Windows SMB uses UNC paths rather than the TCP port field.

## Behavior

- Recursively copies new and changed files.
- Removes target files/directories that no longer exist at the source when Mirror deletions is enabled.
- Never deletes source files.
- Retries locked files before reporting an error.
- Runs again every configured interval while Start Sync is active.

## Test

```powershell
python -m unittest discover -s tests -v
```

## Optional Windows service

```powershell
pip install pywin32
setx FOLDER_SYNC_SOURCE "C:\Source"
setx FOLDER_SYNC_TARGET "D:\Target"
setx FOLDER_SYNC_INTERVAL "5"
python windows_service.py install
python windows_service.py start
```

Open a new terminal after `setx` so the service process receives updated environment variables.

## Exclusions and secure transfer

Use one or more comma-separated glob patterns, for example:

```text
cache, *.tmp, backup/*, node_modules
```

Matched folders and files are omitted from the source manifest and are not deleted from the target.

For encrypted staging, enable **Encrypt transfer staging**, enter a passphrase, and install:

```powershell
pip install cryptography
```

Files are staged as AES-GCM chunks when encryption is enabled, with optional compression before encryption. Bandwidth limit is Mbps; set it to `0` for unlimited transfer. Chunk size and parallel file count can be tuned for the network. The passphrase should be protected and shared only with authorized target operators.
