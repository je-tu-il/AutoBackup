import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backup_core import copy_directory


class DirectoryBackupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.source = root / "source"
        self.destination = root / "backup"
        self.source.mkdir()
        self.destination.mkdir()
        (self.source / "new.txt").write_text("new backup", encoding="utf-8")
        (self.destination / "old.txt").write_text("last working backup", encoding="utf-8")

    def test_successful_copy_replaces_old_snapshot(self):
        count, _ = copy_directory(self.source, self.destination)
        self.assertEqual(count, 1)
        self.assertEqual((self.destination / "new.txt").read_text(encoding="utf-8"), "new backup")
        self.assertFalse((self.destination / "old.txt").exists())

    def test_failed_copy_preserves_old_snapshot(self):
        with patch("backup_core.shutil.copytree", side_effect=OSError("copy failed")):
            with self.assertRaisesRegex(OSError, "copy failed"):
                copy_directory(self.source, self.destination)
        self.assertTrue((self.destination / "old.txt").is_file())
        self.assertEqual(list(self.destination.parent.glob(".autobackup-*")), [])

    def test_overlapping_paths_are_rejected_before_copying(self):
        for source, destination in (
            (self.source, self.source / "backup"),
            (self.source, self.source.parent),
            (self.source, self.source),
        ):
            with self.subTest(source=source, destination=destination):
                with self.assertRaises(ValueError):
                    copy_directory(source, destination)
        self.assertTrue((self.source / "new.txt").is_file())
