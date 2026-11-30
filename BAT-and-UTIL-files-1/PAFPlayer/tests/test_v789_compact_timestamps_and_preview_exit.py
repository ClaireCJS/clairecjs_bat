import inspect
import re
import threading
import unittest
from pathlib import Path
from unittest import mock

import PAFPlayer as app
from PAFPlayer_playback_focus import PlaybackFocus


def srt(stamps):
    return '\n\n'.join(
        f'{number}\n{start} --> {end}\nLine {number}'
        for number, (start, end) in enumerate(stamps, 1)
    )


class CompactTimestampTests(unittest.TestCase):
    def test_collective_prefix_zero_and_decimal_trimming(self):
        stamps = [(f'00:00:{n:02d},000', f'00:00:{n + 1:02d},000') for n in range(10)]
        panel = app.RawSrtHighlighter(srt(stamps), 379, 12)
        headings = [line.text for page in panel.pages for line in page if line.kind == 'timed_text']
        self.assertEqual(10, len(headings))
        self.assertTrue(any('🕒  9: 08 ➜ 09:' in line for line in headings))
        self.assertTrue(any('🕒 10: 09 ➜ 10:' in line for line in headings))
        self.assertFalse(any('00:' in line or ',000' in line for line in headings))

    def test_mixed_precision_keeps_digits_needed_by_any_timestamp(self):
        panel = app.RawSrtHighlighter(srt([
            ('00:00:01,200', '00:00:02,300'),
            ('00:00:02,300', '00:00:03,250'),
        ]), 200, 6)
        headings = [line.text for line in panel.pages[0]]
        self.assertIn('01.20 ➜ 02.30', headings[0])
        self.assertIn('02.30 ➜ 03.25', headings[1])

    def test_number_only_is_ansi_faint(self):
        panel = app.RawSrtHighlighter(srt([('00:00:01,000', '00:00:02,000')]), 100, 5)
        line = panel.pages[0][0]
        styled = panel._styled_text(line, 1.5)
        self.assertIn('🕒 \033[2m1\033[22m:', styled)
        self.assertEqual(line.text, re.sub(r'\x1b\[[0-9;]*m', '', styled))

    def test_simple_interrupt_has_no_forced_exit_before_focus_cleanup(self):
        source = inspect.getsource(app.main)
        handler = source[source.index('except KeyboardInterrupt:'):source.index('except Exception as exc:', source.index('except KeyboardInterrupt:'))]
        self.assertIn('if simple_instance:', handler)
        self.assertIn('restore_terminal_after_interrupt()', handler)
        self.assertIn('else:', handler)
        self.assertIn('arm_fast_console_abort_watchdog()', handler.split('else:', 1)[1])

    def test_preview_close_releases_playing_main_pause_lease(self):
        state = [False]
        actions = []
        def enqueue(action):
            actions.append(action)
            state[0] = action == app.WEB_PAUSE
        main = PlaybackFocus(Path('tests/runs'), state, enqueue, preview=False,
                             pause=app.WEB_PAUSE, resume=app.WEB_PLAY)
        preview = PlaybackFocus(Path('tests/runs'), [False], lambda _: None, preview=True)
        preview.peers = [{'identity': main.identity}]
        with mock.patch.object(preview, 'request', side_effect=lambda peer, payload, **kw: main.handle(payload)):
            self.assertEqual({'ok': True}, main.handle({'owner': preview.identity, 'action': 'pause'}))
            self.assertTrue(state[0])
            preview.close()
        self.assertFalse(state[0])
        self.assertEqual([app.WEB_PAUSE, app.WEB_PLAY], actions)


if __name__ == '__main__':
    unittest.main()
