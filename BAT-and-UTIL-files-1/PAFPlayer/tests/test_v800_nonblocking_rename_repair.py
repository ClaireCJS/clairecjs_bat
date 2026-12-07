"""F2 rename playlist-repair latency regressions."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from send2trash import send2trash


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("pafplayer_v800", ROOT / "PAFPlayer.py")
PAF = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PAF
SPEC.loader.exec_module(PAF)


class NonblockingRenameRepairTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="paf-v800-rename-repair-"))

    def tearDown(self):
        if self.folder.exists():
            send2trash(str(self.folder))

    def test_active_playlist_repairs_before_return_and_neighbors_are_queued(self):
        old = self.folder / "old song.mp3"
        old.write_bytes(b"audio")
        active = self.folder / "active.m3u"
        active.write_text("old song.mp3\n", encoding="utf-8")
        neighbor = self.folder / "neighbor.m3u"
        neighbor.write_text("old song.mp3\n", encoding="utf-8")
        with mock.patch.object(PAF, "schedule_playlist_repairs") as schedule:
            new, repaired, deferred = PAF.rename_current_audio_file(
                old, "renamed song", active, repair_current=True,
                repair_others=True, defer_other_repairs=True,
                live_playback=True,
            )
        self.assertTrue(old.samefile(new))
        self.assertEqual([(active, 1)], repaired)
        self.assertTrue(deferred)
        self.assertIn("renamed song.mp3", active.read_text(encoding="utf-8"))
        self.assertIn("old song.mp3", neighbor.read_text(encoding="utf-8"))
        schedule.assert_called_once_with(old.resolve(), new, active, None)

    def test_neighbor_repair_worker_runs_outside_submitter_and_updates_file(self):
        old = self.folder / "old.mp3"
        new = self.folder / "new.mp3"
        active = self.folder / "active.m3u"
        neighbor = self.folder / "neighbor.m3u"
        active.write_text("old.mp3\n", encoding="utf-8")
        neighbor.write_text("old.mp3\n", encoding="utf-8")
        started = threading.Event()
        continue_repair = threading.Event()
        original = PAF.replace_track_path_in_playlist_file

        def delayed_repair(playlist, before, after):
            if Path(playlist) == neighbor:
                started.set()
                continue_repair.wait(2)
            return original(playlist, before, after)

        worker = PAF.PlaylistRepairWorker(max_pending=2)
        try:
            with mock.patch.object(PAF, "replace_track_path_in_playlist_file", side_effect=delayed_repair):
                before = time.monotonic()
                worker.submit(old, new, active)
                submit_elapsed = time.monotonic() - before
                self.assertTrue(started.wait(1))
                self.assertLess(submit_elapsed, 0.5)
                continue_repair.set()
                worker.jobs.join()
            self.assertIn("new.mp3", neighbor.read_text(encoding="utf-8"))
            self.assertIn("old.mp3", active.read_text(encoding="utf-8"))
        finally:
            continue_repair.set()
            worker.close()


if __name__ == "__main__":
    unittest.main()
