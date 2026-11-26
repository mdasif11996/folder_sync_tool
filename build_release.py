"""Build Folder Sync Tool application, installer, and license-generator EXE files."""

import shutil
import subprocess
import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parent
DIST = PROJECT / "dist"


def build(name: str, script: str, extra_args: list[str] | None = None) -> None:
    args = [
        sys.executable, "-m", "PyInstaller",
        "--clean", "--noconsole", "--name", name,
        "--distpath", str(DIST), "--workpath", str(PROJECT / "build"),
        "--specpath", str(PROJECT / "build"),
        script,
    ]
    if extra_args:
        args[args.index(script):args.index(script)] = extra_args
    subprocess.run(args, cwd=PROJECT, check=True)


def main() -> None:
    subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip",
                   "pyinstaller", "pywin32", "cryptography", "Send2Trash"], check=True)
    build("FolderSyncTool", "main.py")
    build("FolderSyncLicenseGenerator", "license_generator.py")
    build("FolderSyncToolSetup", "install.py", ["--uac-admin"])

    readme = PROJECT / "README.md"
    if readme.exists():
        shutil.copy2(readme, DIST / "README.txt")

    print(f"Release files created in: {DIST}")


if __name__ == "__main__":
    main()
