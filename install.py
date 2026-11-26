"""Install Folder Sync Tool and register its Windows service."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from config_store import APP_ROOT, DATA_ROOT, ensure_directories, default_config, save_config

PROJECT_FILES = (
    "main.py", "app.py", "sync_engine.py", "windows_service.py",
    "config_store.py", "sync_audit.jsonl", "requirements.txt",
)


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def install() -> None:
    ensure_directories()
    APP_ROOT.mkdir(parents=True, exist_ok=True)

    project = Path(__file__).resolve().parent
    for name in PROJECT_FILES:
        source = project / name
        if source.exists():
            shutil.copy2(source, APP_ROOT / name)

    assets = project / "assets"
    if assets.exists():
        shutil.copytree(assets, APP_ROOT / "assets", dirs_exist_ok=True)

    venv = APP_ROOT / "venv"
    run([sys.executable, "-m", "venv", str(venv)])
    python = venv / "Scripts" / "python.exe"
    pip = [str(python), "-m", "pip"]
    run(pip + ["install", "--upgrade", "pip"])
    run(pip + ["install", "-r", str(APP_ROOT / "requirements.txt")])
    run(pip + ["install", "pywin32", "pyinstaller"])

    save_config(default_config())

    run([str(python), str(APP_ROOT / "windows_service.py"), "install"])
    run([str(python), str(APP_ROOT / "windows_service.py"), "start"])
    print(f"Installed FolderSyncTool at {APP_ROOT}")
    print(f"Data and logs: {DATA_ROOT}")


def uninstall() -> None:
    venv_python = APP_ROOT / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        subprocess.run([str(venv_python), str(
            APP_ROOT / "windows_service.py"), "stop"], check=False)
        subprocess.run([str(venv_python), str(
            APP_ROOT / "windows_service.py"), "remove"], check=False)
    print("FolderSyncTool service removed. Application files may be deleted manually.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=(
        "install", "uninstall"), nargs="?", default="install")
    args = parser.parse_args()
    if args.action == "install":
        install()
    else:
        uninstall()
