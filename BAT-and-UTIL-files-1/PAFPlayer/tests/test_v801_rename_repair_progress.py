"""Progress reporting for background F2 playlist repair."""

import importlib.util
from pathlib import Path
import sys
import threading
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("pafplayer_v801", ROOT / "PAFPlayer.py")
PAF = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PAF
SPEC.loader.exec_module(PAF)


class RenameRepairProgressTests(unittest.TestCase):
    def test_worker_exposes_progress_and_clears_it_when_done(self):
        worker = PAF.PlaylistRepairWorker(max_pending=2)
        started = threading.Event()
        continue_job = threading.Event()

        def fake_repair(_old, _new, _playlist, *, repair_others, excluded, progress):
            progress(0, 5, None)
            progress(2, 5, Path("two.m3u"))
            started.set()
            continue_job.wait(2)
            progress(5, 5, Path("five.m3u"))
            return []

        try:
            with mock.patch.object(PAF, "repair_track_playlists", side_effect=fake_repair):
                worker.submit(Path("old.mp3"), Path("new.mp3"))
                self.assertTrue(started.wait(1))
                snapshot = worker.progress_snapshot()
                self.assertEqual((2, 5), (snapshot["done"], snapshot["total"]))
                self.assertEqual("two.m3u", snapshot["playlist"])
                continue_job.set()
                worker.jobs.join()
            self.assertIsNone(worker.progress_snapshot())
        finally:
            continue_job.set()
            worker.close()


if __name__ == "__main__":
    unittest.main()
