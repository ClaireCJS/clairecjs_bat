import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import PAFPlayer as app
from PAFPlayer_playback_focus import PlaybackFocus


class InterruptResumeTests(unittest.TestCase):
    def test_interrupt_forces_initially_paused_main_and_waits_for_owner(self):
        state = [True]
        main = PlaybackFocus(Path('tests/runs'), state, lambda _: None, guarded=True)
        main.handle({'owner': 'preview', 'action': 'pause'})
        result = []
        worker = threading.Thread(target=lambda: result.append(
            main.handle({'owner': 'preview', 'action': 'release-play'})))
        worker.start()
        deadline = time.monotonic() + 2
        action = None
        while action is None and time.monotonic() < deadline:
            action = main.pop_action()
            time.sleep(.01)
        self.assertEqual(main.resume, action)
        self.assertTrue(worker.is_alive())
        main.begin_resume()
        worker.join(2)
        self.assertEqual([{'ok': True, 'playing': True}], result)

    def test_interrupt_close_uses_ack_only_for_main(self):
        preview = PlaybackFocus(Path('tests/runs'), [False], lambda _: None, preview=True)
        preview.peers = [{'identity': 'main', 'preview': False},
                         {'identity': 'other', 'preview': True}]
        with patch.object(preview, 'request', return_value={'ok': True, 'playing': True}) as request:
            preview.close(ensure_main_playing=True)
        self.assertEqual(['release-play', 'release'],
                         [call.args[1]['action'] for call in request.call_args_list])

    def test_normal_release_preserves_original_pause(self):
        main = PlaybackFocus(Path('tests/runs'), [True], lambda _: None, guarded=True)
        main.handle({'owner': 'preview', 'action': 'pause'})
        main.handle({'owner': 'preview', 'action': 'release'})
        self.assertIsNone(main.pop_action())

    def test_bundle_parity(self):
        self.assertEqual(Path('src/PAFPlayer_playback_focus.py').read_text(encoding='utf-8'),
                         app._PAF_BUNDLED_SOURCES['PAFPlayer_playback_focus'])


if __name__ == '__main__':
    unittest.main()
