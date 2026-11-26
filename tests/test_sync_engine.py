import tempfile
import time
import unittest
from pathlib import Path
import os

# pyright: ignore[reportMissingImports]
from sync_engine import SyncConfig, SyncEngine, resolve_path


class SyncEngineTests(unittest.TestCase):
    def test_copy_update_and_delete(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            source.mkdir()
            (source / "hello.txt").write_text("first", encoding="utf-8")

            engine = SyncEngine(SyncConfig(str(source), str(target)))
            first_result = engine.run_once()
            self.assertEqual(first_result.load_type, "Full Load")
            self.assertEqual(first_result.source_files, 1)
            self.assertEqual(first_result.copied, 1)
            self.assertEqual(
                (target / "hello.txt").read_text(encoding="utf-8"), "first")

            time.sleep(0.002)
            (source / "hello.txt").write_text("updated text", encoding="utf-8")
            incremental_result = engine.run_once()
            self.assertEqual(incremental_result.load_type, "Incremental Load")
            self.assertEqual(incremental_result.copied, 1)
            self.assertEqual(
                (target / "hello.txt").read_text(encoding="utf-8"), "updated text")

            (source / "hello.txt").unlink()
            engine.run_once()
            self.assertFalse((target / "hello.txt").exists())

    def test_resolve_unc_path(self):
        self.assertEqual(resolve_path(
            "server", "445", r"C:\Folder"), r"\\server\C$\Folder")
        self.assertEqual(resolve_path(
            "", "", r"\\server\share\folder"), r"\\server\share\folder")

    def test_exclusions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            (source / "cache").mkdir(parents=True)
            (source / "cache" / "skip.tmp").write_text("skip", encoding="utf-8")
            (source / "keep.txt").write_text("keep", encoding="utf-8")

            engine = SyncEngine(SyncConfig(str(source), str(
                target), exclusions=("cache", "*.tmp")))
            engine.run_once()

            self.assertFalse((target / "cache").exists())
            self.assertEqual(
                (target / "keep.txt").read_text(encoding="utf-8"), "keep")

    def test_audit_log_records_events(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            master = root / "master_logs"
            source.mkdir()
            (source / "created.txt").write_text("one", encoding="utf-8")

            engine = SyncEngine(SyncConfig(str(source), str(
                target), master_log_path=str(master), log_cutoff_mb=1))
            engine.run_once()

            audit_file = master / "sync_audit.jsonl"
            self.assertTrue(audit_file.exists())
            content = audit_file.read_text(encoding="utf-8")
            self.assertIn("FILE_CREATE", content)

            (source / "created.txt").unlink()
            engine.run_once()
            content = audit_file.read_text(encoding="utf-8")
            self.assertIn("FILE_DELETE", content)

    def test_nested_folders_and_recursive_delete(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            nested = source / "Powershell_SQL_script" / "sub folder"
            nested.mkdir(parents=True)
            (nested / "script.sql").write_text("SELECT 1", encoding="utf-8")

            engine = SyncEngine(SyncConfig(str(source), str(target)))
            engine.run_once()
            copied_file = target / "Powershell_SQL_script" / "sub folder" / "script.sql"
            self.assertTrue(copied_file.is_file())

            (nested / "script.sql").write_text("SELECT 2", encoding="utf-8")
            engine.run_once()
            self.assertEqual(copied_file.read_text(
                encoding="utf-8"), "SELECT 2")

            (nested / "script.sql").unlink()
            (nested.parent / "sub folder").rmdir()
            (nested.parent).rmdir()
            engine.run_once()
            self.assertFalse((target / "Powershell_SQL_script").exists())

    def test_localhost_preserves_local_drive_path(self):
        if os.name != "nt":
            return
        resolved = resolve_path("localhost", "445", r"C:\Data\Source")
        self.assertEqual(resolved, r"C:\Data\Source")

    def test_nested_encrypted_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            nested = source / "Powershell_SQL_script"
            nested.mkdir(parents=True)
            (nested / "script.txt").write_text("encrypted copy", encoding="utf-8")

            engine = SyncEngine(SyncConfig(
                str(source), str(target), encryption_enabled=True,
                encryption_passphrase="test-secret", compression_enabled=True,
            ))
            engine.run_once()

            copied = target / "Powershell_SQL_script" / "script.txt"
            self.assertTrue(copied.is_file())
            self.assertEqual(copied.read_text(
                encoding="utf-8"), "encrypted copy")

    def test_removed_source_folder_mirror_is_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            nested = source / "New folder"
            nested.mkdir(parents=True)
            (nested / "New Text Document.txt").write_text("test", encoding="utf-8")

            engine = SyncEngine(SyncConfig(str(source), str(target)))
            engine.run_once()
            self.assertTrue(
                (target / "New folder" / "New Text Document.txt").is_file())

            (nested / "New Text Document.txt").unlink()
            nested.rmdir()
            engine.run_once()

            self.assertFalse((target / "New folder").exists())

    def test_empty_source_folder_is_retained(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            (source / "Powershell_SQL_script" / "test").mkdir(parents=True)

            engine = SyncEngine(SyncConfig(str(source), str(target)))
            engine.run_once()
            engine.run_once()

            self.assertTrue(
                (target / "Powershell_SQL_script" / "test").is_dir())

    def test_server_count_license_issue_and_validate(self):
        from license_manager import issue_license, validate_license

        secret = "test-secret"
        license_text = issue_license("Customer", 2, "2099-12-31", secret)
        valid, message = validate_license(license_text, secret)
        self.assertTrue(valid, message)

    def test_old_machine_license_is_rejected_clearly(self):
        from license_manager import validate_license

        valid, message = validate_license("FST1.old.payload")
        self.assertFalse(valid)
        self.assertIn("server-count", message.lower())


if __name__ == "__main__":
    unittest.main()
