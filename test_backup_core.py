import os
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import backup_core
import backup_gui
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


class GameBackupAndGuiTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_detect_and_backup_game_saves_in_temp_dirs(self):
        profile = self.root / "user"
        downloads = profile / "Downloads"
        saves_dest = self.root / "DefaultSaves"
        target_dest = self.root / "BackupTarget"
        source_save = self.root / "AppData" / "JSB"

        (downloads / "Just.Shapes.and.Beats.v1").mkdir(parents=True)
        saves_dest.mkdir(parents=True)
        (saves_dest / "ExistingGame").mkdir()
        (saves_dest / "ExistingGame" / "slot1.dat").write_text("save1", encoding="utf-8")
        source_save.mkdir(parents=True)
        (source_save / "progress.sav").write_text("jsb-data", encoding="utf-8")

        with (
            patch.object(backup_core, "USER_PROFILE", str(profile)),
            patch.object(backup_core, "DEFAULT_SAVES_DEST", str(saves_dest)),
            patch.object(backup_core, "KNOWN_GAME_SOURCES", {"JSB": [str(source_save)]}),
        ):
            detected = backup_core.detect_game_save_candidates()
            self.assertIn("JSB", detected)
            self.assertIn("ExistingGame", detected)
            self.assertTrue(detected["JSB"]["source_found"])
            self.assertEqual(detected["JSB"]["source_path"], str(source_save))

            copied = backup_core.backup_game_saves(
                target_dir=str(target_dest),
                selected_games=["JSB"],
                overwrite=True,
                log_cb=lambda _msg: None,
            )

        self.assertEqual(copied, 1)
        self.assertEqual((target_dest / "JSB" / "progress.sav").read_text(encoding="utf-8"), "jsb-data")
        self.assertFalse((target_dest / "ExistingGame").exists())

    def test_gui_empty_and_populated_games_and_canvas_width_binding(self):
        cfg_path = self.root / "backup_config.json"

        try:
            with (
                patch.object(backup_gui, "CONFIG_FILE", str(cfg_path)),
                patch.object(backup_core, "detect_game_save_candidates", return_value={}),
            ):
                app = backup_gui.AutoBackupGUI()
        except tk.TclError as exc:
            self.skipTest(f"Tkinter display unavailable: {exc}")

        try:
            app.withdraw()
            app.update_idletasks()

            # Empty placeholder rendered when no games are detected
            self.assertEqual(app.game_vars, {})
            children = app.games_scrollable_frame.winfo_children()
            self.assertEqual(len(children), 1)
            self.assertIn("Aucun jeu", children[0].cget("text"))

            # Canvas width binding updates embedded window width
            app.games_canvas.event_generate("<Configure>", width=320, height=130)
            app.update_idletasks()
            win_width = int(float(app.games_canvas.itemcget(app.games_canvas_window, "width")))
            self.assertEqual(win_width, 320)

            # Re-populate with non-empty games list and verify toggle_games()
            sample_games = {
                "Zelda": {"dest_folder": "x", "source_found": False, "source_path": None},
                "Alpha": {"dest_folder": "y", "source_found": False, "source_path": None},
            }
            with patch.object(backup_core, "detect_game_save_candidates", return_value=sample_games):
                app.populate_games()
            app.update_idletasks()

            self.assertEqual(set(app.game_vars.keys()), {"Alpha", "Zelda"})
            child_texts = [w.cget("text") for w in app.games_scrollable_frame.winfo_children()]
            self.assertEqual(child_texts, ["Alpha", "Zelda"])

            app.var_games.set(False)
            app.toggle_games()
            self.assertTrue(all(not v.get() for v in app.game_vars.values()))

            app.var_games.set(True)
            app.toggle_games()
            self.assertTrue(all(v.get() for v in app.game_vars.values()))
        finally:
            app.destroy()

    def test_copy_file_supports_relative_destination_without_dirname(self):
        src_file = self.root / "source.txt"
        src_file.write_text("hello relative", encoding="utf-8")
        dst_dir = self.root / "rel_cwd"
        dst_dir.mkdir()

        orig_cwd = os.getcwd()
        self.addCleanup(os.chdir, orig_cwd)
        os.chdir(dst_dir)

        ok, msg = backup_core.copy_file(str(src_file), "rel_only.txt")
        self.assertTrue(ok, msg)
        self.assertEqual((dst_dir / "rel_only.txt").read_text(encoding="utf-8"), "hello relative")

    def test_backup_game_saves_skips_case_only_identical_paths(self):
        saves_upper = self.root / "SavesDir"
        saves_lower = self.root / "savesdir"
        game_dir = saves_upper / "ExistingGame"
        game_dir.mkdir(parents=True)
        (game_dir / "slot1.dat").write_text("save1", encoding="utf-8")

        logs = []
        with (
            patch.object(backup_core, "USER_PROFILE", str(self.root / "missing_user")),
            patch.object(backup_core, "DEFAULT_SAVES_DEST", str(saves_upper)),
            patch.object(backup_core, "KNOWN_GAME_SOURCES", {}),
        ):
            copied = backup_core.backup_game_saves(
                target_dir=str(saves_lower),
                selected_games=["ExistingGame"],
                overwrite=True,
                log_cb=logs.append,
            )

        self.assertEqual(copied, 0)
        self.assertTrue(any("déjà dans le dossier de sauvegarde" in line for line in logs))
        self.assertEqual((game_dir / "slot1.dat").read_text(encoding="utf-8"), "save1")
