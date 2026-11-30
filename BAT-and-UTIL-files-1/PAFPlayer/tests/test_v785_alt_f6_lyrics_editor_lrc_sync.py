from __future__ import annotations

import importlib
import importlib.util
import os
from pathlib import Path
import sys
import time
import unittest
import uuid


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("pafplayer_v785_test", ROOT / "PAFPlayer.py")
APP = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = APP
SPEC.loader.exec_module(APP)
EDITOR = importlib.import_module("PAFPlayer_srt_editor")


SAMPLE_SRT = """1
00:00:01,000 --> 00:00:02,000
First line

2
00:00:03,000 --> 00:00:04,000
Second line
"""


class AltF6LyricsEditorLrcSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_root = ROOT / "tests" / "runs" / ("v785-" + uuid.uuid4().hex)
        cls.run_root.mkdir(parents=True)

    def test_alt_f6_opens_editor_and_displaced_processing_key_remains(self):
        self.assertEqual(
            APP.SRT_EDITOR_OPEN,
            APP.interpret_console_key("\x00", extended="@", alt=True),
        )
        self.assertEqual(
            APP.PROCESSING_PREVIOUS,
            APP.interpret_console_key("\x00", extended="@", alt=True, shift=True),
        )
        self.assertEqual(
            APP.PROCESSING_NEXT,
            APP.interpret_console_key("\x00", extended="A", alt=True),
        )
        self.assertEqual(
            APP.LAYERED_ART_VISUALIZER_TOGGLE,
            APP.interpret_console_key("\x00", extended="@", alt=True, ctrl=True),
        )

    def test_frozen_converter_materializes_and_regenerates_exact_stem_lrc(self):
        case = self.run_root / "conversion"
        case.mkdir()
        srt = case / "song.srt"
        srt.write_text(SAMPLE_SRT, encoding="utf-8")
        runtime = case / "runtime"
        tool = EDITOR.ensure_runtime_srt2lrc(runtime, start_update=False)
        self.assertEqual(runtime / "tools" / "srt2lrc.py", tool)
        self.assertTrue(EDITOR._valid_srt2lrc_source(tool.read_bytes()))
        lrc = EDITOR.regenerate_lrc_from_srt(
            srt, runtime_root=runtime, python_executable=sys.executable,
        )
        self.assertEqual(case / "song.lrc", lrc)
        text = lrc.read_text(encoding="utf-8-sig")
        self.assertIn("[00:01.00]First line", text)
        self.assertIn("[00:03.00]Second line", text)

    def test_existing_lrc_gets_verified_replacement_backup(self):
        case = self.run_root / "backup"
        case.mkdir()
        srt = case / "song.srt"
        srt.write_text(SAMPLE_SRT, encoding="utf-8")
        lrc = case / "song.lrc"
        lrc.write_text("old lrc\n", encoding="utf-8")
        EDITOR.regenerate_lrc_from_srt(
            srt, runtime_root=case / "runtime", python_executable=sys.executable,
        )
        backups = list(case.glob("song.lrc.bak.*.replaced-by-chatgpt*.bak"))
        self.assertEqual(1, len(backups))
        self.assertEqual("old lrc\n", backups[0].read_text(encoding="utf-8"))

    def test_six_month_check_accepts_only_valid_changed_converter(self):
        case = self.run_root / "update"
        tool = EDITOR.ensure_runtime_srt2lrc(case, start_update=False)
        original = tool.read_bytes()
        changed = original + b"\n# validated update\n"
        old = time.time() - EDITOR.SRT2LRC_UPDATE_SECONDS - 10
        os.utime(tool, (old, old))
        self.assertTrue(
            EDITOR._update_runtime_srt2lrc(
                tool, fetcher=lambda _url: changed, now=time.time(),
            )
        )
        self.assertEqual(changed, tool.read_bytes())
        self.assertTrue(list(tool.parent.glob("srt2lrc.py.bak.*.replaced-by-chatgpt*.bak")))

    def test_plain_lyrics_safe_save_uses_txt_and_backs_up_replacements(self):
        target = self.run_root / "plain" / "song.txt"
        first_hash = EDITOR.save_plain_lyrics(target, b"one\ntwo\n")
        self.assertEqual("one\ntwo\n", target.read_text(encoding="utf-8"))
        EDITOR.save_plain_lyrics(
            target, b"changed\n", expected_hash=first_hash, overwrite=True,
        )
        self.assertEqual("changed\n", target.read_text(encoding="utf-8"))
        self.assertTrue(list(target.parent.glob("song.txt.bak.*.replaced-by-chatgpt*.bak")))

    def test_single_file_bundle_matches_editor_source(self):
        self.assertEqual(
            (ROOT / "src" / "PAFPlayer_srt_editor.py").read_text(encoding="utf-8"),
            APP._PAF_BUNDLED_SOURCES["PAFPlayer_srt_editor"],
        )


if __name__ == "__main__":
    unittest.main()
