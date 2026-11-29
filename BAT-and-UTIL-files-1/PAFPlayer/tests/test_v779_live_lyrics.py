"""Live lyric reload: external editor gating and internal save notifications."""
import queue
import threading
import time
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import PAFPlayer as player
import PAFPlayer_live_lyrics as live


class LiveLyricsTests(unittest.TestCase):
    def stage(self):
        folder = Path(__file__).resolve().parent / 'runs' / ('v779-lyrics-' + uuid.uuid4().hex)
        folder.mkdir(parents=True)
        return folder

    def test_editor_names_include_common_choices(self):
        for name in ('editplus.exe', 'notepad.exe', 'notepad++.exe', 'sublime_text.exe', 'code.exe'):
            self.assertIn(name, live.TEXT_EDITOR_PROCESSES)

    def test_external_checks_only_with_editor_and_reload_changes(self):
        folder = self.stage(); first = folder / 'a.srt'; second = folder / 'b.srt'
        first.write_text('1\n00:00:01,000 --> 00:00:02,000\nFirst\n', encoding='utf-8')
        second.write_text('1\n00:00:02,000 --> 00:00:03,000\nSecond\n', encoding='utf-8')
        selected = [first]; running = [False]; seen = []
        def resolve():
            seen.append('resolved')
            return selected[0], 'srt'
        monitor = live.LiveLyricsMonitor(resolve, player._read_lyrics_sidecar_text,
                                         player.parse_timed_lyrics_text, running=lambda: running[0])
        monitor._scan()
        self.assertEqual([], seen)
        running[0] = True; monitor._scan()
        self.assertEqual('First', monitor.results.get_nowait()[1][0][2])
        monitor._scan()
        with self.assertRaises(queue.Empty): monitor.results.get_nowait()
        selected[0] = second; monitor._scan()
        self.assertEqual('Second', monitor.results.get_nowait()[1][0][2])

    def test_invalid_partial_file_keeps_last_good_and_retries(self):
        folder = self.stage(); invalid = folder / 'unfinished.lrc'; valid = folder / 'finished.lrc'
        invalid.write_text('incomplete', encoding='utf-8')
        valid.write_text('[00:01.25]Corrected line\n', encoding='utf-8')
        current = [invalid]
        monitor = live.LiveLyricsMonitor(lambda: (current[0], 'lrc'), player._read_lyrics_sidecar_text,
                                         player.parse_timed_lyrics_text, running=lambda: True)
        monitor._scan()
        with self.assertRaises(queue.Empty): monitor.results.get_nowait()
        current[0] = valid; monitor._scan()
        self.assertEqual('Corrected line', monitor.results.get_nowait()[1][0][2])

    def test_internal_save_wakes_worker_without_external_editor_or_file_polling(self):
        folder = self.stage(); path = folder / 'song.srt'
        text = '1\n00:00:01,000 --> 00:00:02,000\nNew line\n'
        path.write_text(text, encoding='utf-8')
        read_called = threading.Event()
        def read(_path):
            read_called.set(); raise AssertionError('Internal save should provide text directly')
        monitor = live.LiveLyricsMonitor(lambda: (path, 'srt'), read, player.parse_timed_lyrics_text,
                                         running=lambda: False, interval=5).start()
        try:
            monitor.notify_saved(path, text)
            _path, entries = monitor.results.get(timeout=1.5)
            self.assertEqual('New line', entries[0][2])
            self.assertFalse(read_called.is_set())
            monitor.notify_saved(folder / 'other.srt', text)
            with self.assertRaises(queue.Empty): monitor.results.get(timeout=.1)
        finally:
            monitor.close()
            monitor._thread.join(2)
        self.assertFalse(monitor._thread.is_alive())

    def test_requested_emojimax_words_stay_literal(self):
        for word in ('writes', 'polish', 'Writes', 'Polish'):
            self.assertIsNone(player.emojimax_replacement_for_key(word))
            self.assertNotIn(word.casefold(), player.semantic)

    def test_internal_window_save_notifies_with_saved_text(self):
        import tkinter as tk
        import PAFPlayer_srt_editor as editor
        folder = self.stage(); audio = folder / 'song.mp3'; path = audio.with_suffix('.srt')
        path.write_text('1\n00:00:01,000 --> 00:00:02,000\nFirst\n', encoding='utf-8')
        notices = []; errors = []; original = tk.Tk
        def factory():
            root = original(); show = root.deiconify
            def scenario():
                try:
                    def descendants(widget):
                        result = []
                        for child in widget.winfo_children():
                            result.append(child); result.extend(descendants(child))
                        return result
                    button = next(w for w in descendants(root) if w.winfo_class() == 'TButton' and w.cget('text') == 'Save')
                    button.invoke(); root.update()
                    assert len(notices) == 1, 'Save did not notify the player'
                    assert notices[0][0] == path and 'First' in notices[0][1]
                except Exception as exc:
                    errors.append(repr(exc))
                finally:
                    root.destroy()
            def display():
                show(); root.after(350, scenario)
                root.after(5000, lambda: (errors.append('Window test timed out'), root.destroy()))
            root.deiconify = display
            return root
        with mock.patch.object(tk, 'Tk', factory):
            editor._window(audio, lambda: 1.2, lambda _: [], 10, lambda *args: notices.append(args))
        self.assertEqual([], errors)

    def test_changed_timeline_pushes_remote_event_once(self):
        server = object.__new__(player.PAFWebServer)
        server._lock = threading.RLock()
        original = [[0.0, 1.0, 'first']]
        server._state = {'playing': True, 'paused': False, 'transport_stopped': False,
                         'speed': 1.0, 'lyric_timeline': original,
                         'metadata': {'Artist': 'Band', 'Song': 'Title'}}
        server._remote_lyric_timeline_ref = original
        server._remote_lyric_timeline_revision = 1
        server._remote_track_signature = ('band', 'title')
        server._remote_event_sequence = 0
        server._remote_notify_queue = queue.Queue()
        server._refresh_status_json_locked = lambda: None
        server.workflows = SimpleNamespace(instance=SimpleNamespace(identity='test'))
        server.publish(lyric_timeline=[[0.0, 1.0, 'first']])
        self.assertTrue(server._remote_notify_queue.empty())
        server.publish(lyric_timeline=[[0.0, 1.0, 'changed']])
        self.assertEqual('track-change', server._remote_notify_queue.get_nowait()[1]['kind'])
        server.publish(lyric_timeline=[[0.0, 1.0, 'changed']])
        self.assertTrue(server._remote_notify_queue.empty())


if __name__ == '__main__':
    unittest.main()
