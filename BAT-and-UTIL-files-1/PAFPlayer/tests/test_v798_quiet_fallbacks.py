import contextlib
import io
from pathlib import Path
import unittest
from unittest.mock import patch

import PAFPlayer as app
from PAFPlayer_playback_focus import PlaybackFocus


class QuietFallbackTests(unittest.TestCase):
    def test_missing_srt_is_quiet_fallback(self):
        source = Path('PAFPlayer.py').read_text(encoding='utf-8')
        self.assertNotIn('no exact-stem SRT was found', source)

    def test_refused_primary_connection_is_logged_but_not_printed(self):
        events = []
        preview = PlaybackFocus(Path('tests/runs'), [False], lambda _: None,
                                preview=True, trace=lambda event, **data: events.append((event, data)))
        preview.peers = [{'identity': 'main', 'preview': False}]
        output = io.StringIO()
        with patch.object(preview, 'request', side_effect=OSError('connection refused')):
            with contextlib.redirect_stdout(output):
                preview.release(ensure_main_playing=True)
        self.assertEqual('', output.getvalue())
        self.assertEqual('preview.focus.release-failed', events[0][0])

    def test_bundle_matches_playback_focus_source(self):
        self.assertEqual(Path('src/PAFPlayer_playback_focus.py').read_text(encoding='utf-8'),
                         app._PAF_BUNDLED_SOURCES['PAFPlayer_playback_focus'])


if __name__ == '__main__':
    unittest.main()
