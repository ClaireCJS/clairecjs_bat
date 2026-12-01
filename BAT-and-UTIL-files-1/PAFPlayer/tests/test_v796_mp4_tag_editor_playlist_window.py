from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
import uuid


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("pafplayer_v796_test", ROOT / "PAFPlayer.py")
APP = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = APP
SPEC.loader.exec_module(APP)


class Mp4TagEditorPlaylistWindowTests(unittest.TestCase):
    def test_mp4_is_accepted_by_the_shared_direct_file_gate(self):
        from PAFPlayer_instance import resolve_request
        run = ROOT / "tests" / "runs" / ("v796-mp4-" + uuid.uuid4().hex)
        run.mkdir(parents=True)
        media = run / "Dolby Digital AC-3 5.1.mp4"
        media.write_bytes(b"fixture")
        runtime = SimpleNamespace(app=SimpleNamespace(
            AUDIO_EXTENSIONS=APP.AUDIO_EXTENSIONS,
            PLAYLIST_EXTENSIONS=APP.PLAYLIST_EXTENSIONS,
        ))
        request = resolve_request(runtime, [str(media)])
        self.assertEqual([str(media.resolve())], request["paths"])
        self.assertIn(".mp4", APP.AUDIO_EXTENSIONS)

    def test_wide_raw_srt_panel_uses_four_columns_when_four_fit(self):
        sample = "\n\n".join(
            f"{number}\n00:00:{number:02d},000 --> 00:00:{number + 1:02d},000\nLine {number}"
            for number in range(1, 17)
        )
        panel = APP.RawSrtHighlighter(sample, 379, 12)
        self.assertEqual(4, len({line.column for line in panel.pages[0]}))

    def test_alt3_routes_to_canonical_playlist_tag_editor(self):
        self.assertEqual(
            APP.ALL_AUDIO_TAGS_OVERLAY,
            APP.interpret_console_key("3", alt=True),
        )
        source = Path(ROOT / "PAFPlayer.py").read_text(encoding="utf-8")
        self.assertIn("playlist_window.edit_track_tags(audio_path)", source)
        self.assertIn('"ShowPlaylistWindow": 1', source)
        for option in (
            "--show-playlist-window",
            "--dont-show-playlist-window",
            "--set-default-show-playlist-window",
        ):
            self.assertIn(option, source)

    def test_playlist_window_bundle_matches_source_and_exposes_tag_entry(self):
        source = (ROOT / "src" / "PAFPlayer_playlist_window.py").read_text(encoding="utf-8")
        self.assertIn("def edit_track_tags(self, path):", source)
        self.assertIn("def edit_tags_path(path):", source)
        self.assertEqual(source, APP._PAF_BUNDLED_SOURCES["PAFPlayer_playlist_window"])


if __name__ == "__main__":
    unittest.main()
