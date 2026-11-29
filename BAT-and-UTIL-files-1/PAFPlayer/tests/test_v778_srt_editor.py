"""Focused regression coverage for the SRT editor's timing and file safety."""
import importlib
import threading
import time
import unittest
import uuid
from pathlib import Path
from unittest import mock

import PAFPlayer as player
import PAFPlayer_srt_editor as editor

RUNS = Path(__file__).resolve().parent / 'runs'


class SrtEditorTests(unittest.TestCase):
    def stage(self):
        path = RUNS / ('v778-srt-' + uuid.uuid4().hex)
        path.mkdir(parents=True)
        return path

    def test_all_aliases_and_console_spaces(self):
        for name in ('edit srt', 'editsrt', 'srtedit', 'srt edit', 'esrt', 'srte', 'edsrt', 'srted', 'e srt'):
            self.assertTrue(editor.is_editor_command(name.upper()), name)
            entry = player.PAFHashCommandEntry(timeout=3)
            for char in '#' + name:
                entry.feed(char, 0)
            self.assertEqual(name, entry.feed('\r', 1)[1])
        self.assertFalse(editor.is_editor_command('srt editor'))

    def test_parse_roundtrip_multiline_and_malformed(self):
        source = '1\r\n00:00:01,125 --> 00:00:02,750\r\nFirst\r\nsecond\r\n\r\n2\r\n00:00:03,001 --> 00:00:04,000\r\nThird\r\n'
        cues = editor.parse_srt(source)
        self.assertEqual((1.125, 2.75, 'First\nsecond'), (cues[0].start, cues[0].end, cues[0].text))
        self.assertEqual(source, editor.serialize_srt(cues))
        with self.assertRaisesRegex(ValueError, 'malformed'):
            editor.parse_srt('1\nnot a timestamp\nhello')
        with self.assertRaises(ValueError): editor.parse_srt('1\n00:00:02,000 --> 00:00:01,000\nhello')
        with self.assertRaises(ValueError): editor.serialize_srt([editor.Cue(1, 1.0001, 'hello')])
        self.assertEqual('01:01:01,235', editor.format_stamp(3661.2346))

    def test_f6_f7_inferred_and_final_end(self):
        cues = [editor.Cue(None, None, 'One'), editor.Cue(None, None, 'Two'), editor.Cue(None, None, 'Three')]
        session = editor.TimingSession(cues, 30.0)
        self.assertEqual(1, session.start(0, 1.234))
        self.assertEqual((30.0, 'provisional'), (cues[0].end, cues[0].end_kind))
        self.assertEqual(2, session.start(1, 4.567))
        self.assertEqual((4.567, 'inferred'), (cues[0].end, cues[0].end_kind))
        session.end(6.789)
        self.assertEqual((6.789, 'explicit'), (cues[1].end, cues[1].end_kind))
        session.start(2, 10.0)
        self.assertEqual((30.0, 'provisional'), (cues[2].end, cues[2].end_kind))
        with self.assertRaises(ValueError): session.end(9.0)

    def test_safe_save_backup_collision_and_external_change(self):
        folder = self.stage(); path = folder / 'song.srt'
        path.write_bytes(b'old original')
        old = editor.digest(path)
        with mock.patch.object(editor, 'datetime') as clock:
            from datetime import datetime
            clock.now.return_value = datetime(2026, 11, 28, 12, 0)
            editor.save_srt(path, b'first replacement', old, overwrite=True)
            editor.save_srt(path, b'second replacement', editor.digest(path), overwrite=True)
        backups = sorted(folder.glob('song.srt.bak.*.bak'))
        self.assertEqual(2, len(backups))
        self.assertEqual({b'old original', b'first replacement'}, {p.read_bytes() for p in backups})
        with self.assertRaisesRegex(RuntimeError, 'changed on disk'):
            editor.save_srt(path, b'unsafe', old, overwrite=True)
        self.assertEqual(b'second replacement', path.read_bytes())
        with self.assertRaises(FileExistsError): editor.save_srt(path, b'unsafe')

    def test_matching_sidecars_are_exact_stem_and_casefolded(self):
        folder = self.stage(); audio = folder / 'Song.mp3'
        for name in ('song.SRT', 'Song.lrc', 'Other.srt'):
            (folder / name).write_text('x', encoding='utf-8')
        self.assertTrue(all(p.suffix.casefold() == '.srt' and p.stem.casefold() == 'song' for p in editor.candidates(audio)))

    def test_editor_launch_returns_without_waiting_for_window(self):
        entered, release = threading.Event(), threading.Event()
        def window(*args):
            entered.set(); release.wait(2)
        with mock.patch.object(editor, '_window', window):
            started = time.monotonic()
            thread = editor.open_editor('track.mp3', lambda: 1.0, lambda path: [])
            self.assertTrue(entered.wait(1))
            self.assertLess(time.monotonic() - started, 1)
            self.assertTrue(thread.is_alive())
            release.set(); thread.join(2)

    def test_window_shortcuts_from_both_tabs(self):
        import tkinter as tk
        folder = self.stage(); audio = folder / 'demo.mp3'; srt = audio.with_suffix('.srt')
        srt.write_text('1\n00:00:00,000 --> 00:00:02,000\nFirst\n\n2\n00:00:03,000 --> 00:00:05,000\nSecond\n', encoding='utf-8')
        original_tk = tk.Tk; errors = []; positions = [1.234]
        def factory():
            root = original_tk(); show = root.deiconify
            def scenario():
                try:
                    def descendants(widget):
                        result = []
                        for child in widget.winfo_children():
                            result.append(child); result.extend(descendants(child))
                        return result
                    widgets = descendants(root)
                    tabs = next(w for w in widgets if w.winfo_class() == 'TNotebook')
                    table = next(w for w in widgets if w.winfo_class() == 'Treeview')
                    edit, reference = [w for w in widgets if w.winfo_class() == 'Text']
                    edit.focus_force(); root.update(); initial = tabs.index(tabs.select())
                    edit.event_generate('<Control-Tab>'); root.update()
                    assert tabs.index(tabs.select()) != initial, 'Ctrl+Tab did not change tabs'
                    reference.focus_force(); root.update()
                    reference.event_generate('<F6>'); root.update()
                    assert table.selection() == ('1',), 'F6 did not advance the selected cue'
                    positions[0] = 1.876
                    reference.event_generate('<F7>'); root.update()
                    assert '00:00:01,876' in table.item('0', 'values')[1], 'F7 did not update the active cue'
                    reference.event_generate('<Control-Shift-Tab>'); root.update()
                    assert tabs.index(tabs.select()) == initial, 'Ctrl+Shift+Tab did not return to editor'
                    positions[0] = 3.125
                    edit.focus_force(); root.update(); edit.event_generate('<F6>'); root.update()
                    assert table.item('1', 'values')[0] == '00:00:03,125', 'F6 failed in editor tab'
                    positions[0] = None
                    edit.event_generate('<F6>'); root.update()
                    assert table.item('1', 'values')[0] == '00:00:03,125', 'Ended track changed timing'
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
            editor._window(audio, lambda: positions[0], lambda path: [(0, None, 'Reference')], 10)
        self.assertEqual([], errors)


if __name__ == '__main__':
    unittest.main()
