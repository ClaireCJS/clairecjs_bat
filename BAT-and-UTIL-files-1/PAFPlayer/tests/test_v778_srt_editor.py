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


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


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

    def test_repair_load_preserves_equal_and_reversed_timestamps(self):
        source = ('1\n00:00:01,125 --> 00:00:02,750\nFirst\n\n'
                  '2\n00:00:03,001 --> 00:00:03,001\nSecond\ncontinued\n\n'
                  '3\n00:00:06,500 --> 00:00:05,000\nThird\n')
        cues = editor.parse_srt(source, allow_invalid_timing=True)
        self.assertEqual([False, True, True], [cue.invalid_interval for cue in cues])
        self.assertEqual((3.001, 3.001, 'Second\ncontinued'), (cues[1].start, cues[1].end, cues[1].text))
        self.assertEqual((6.5, 5.0), (cues[2].start, cues[2].end))
        with self.assertRaisesRegex(ValueError, 'Cue 2'):
            editor.parse_srt(source)
        with self.assertRaisesRegex(editor.CueValidationError, 'Cue 2') as error:
            editor.serialize_srt(cues)
        self.assertEqual(1, error.exception.index)
        with self.assertRaisesRegex(ValueError, 'malformed'):
            editor.parse_srt('1\nnot a timestamp\nhello', allow_invalid_timing=True)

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

    def test_window_opens_invalid_cues_and_preserves_original_until_valid_save(self):
        import tkinter as tk
        from tkinter import filedialog, messagebox

        srt = self.stage() / 'repair.srt'
        original = (b'1\n00:00:01,000 --> 00:00:02,000\nFirst\n\n'
                    b'2\n00:00:03,000 --> 00:00:03,000\nSecond\n\n'
                    b'3\n00:00:04,000 --> 00:00:03,500\nThird\n')
        srt.write_bytes(original)
        on_saved = mock.Mock()
        original_tk = tk.Tk
        errors = []

        def factory():
            root = original_tk()

            def scenario():
                try:
                    widgets = list(descendants(root))
                    table = next(w for w in widgets if w.winfo_class() == 'Treeview')
                    start, end = [w for w in widgets if w.winfo_class() == 'TEntry']
                    buttons = [w for w in widgets if w.winfo_class() == 'TButton']
                    save = next(w for w in buttons if w.cget('text') == 'Save')
                    save_as = next(w for w in buttons if w.cget('text').startswith('Save As'))
                    self.assertEqual(('1',), table.selection())
                    self.assertEqual('00:00:03,000', end.get())
                    self.assertEqual('2', str(table.item('1', 'values')[3]))
                    for cue in ('1', '2'):
                        self.assertIn('invalid-timing', table.item(cue, 'tags'))
                    cannot_save.assert_not_called()

                    table.selection_set('0'); root.update()
                    self.assertEqual('00:00:01,000', start.get())
                    save_as.invoke()
                    choose_path.assert_not_called()
                    self.assertIn('Cue 2', cannot_save.call_args.args[1])
                    self.assertEqual(('1',), table.selection())
                    self.assertEqual(original, srt.read_bytes())
                    self.assertEqual([], list(srt.parent.glob('*.bak')))

                    end.delete(0, 'end'); end.insert(0, '00:00:03,400')
                    save.invoke()
                    self.assertEqual(('2',), table.selection())
                    self.assertIn('Cue 3', cannot_save.call_args.args[1])
                    self.assertEqual(original, srt.read_bytes())

                    end.delete(0, 'end'); end.insert(0, '00:00:04,050')
                    save.invoke()
                    repaired = editor.parse_srt(srt.read_text(encoding='utf-8'))
                    self.assertEqual([2.0, 3.4, 4.05], [cue.end for cue in repaired])
                    backup, = srt.parent.glob('*.bak')
                    self.assertEqual(original, backup.read_bytes())
                    on_saved.assert_called_once_with(srt, srt.read_text(encoding='utf-8'))
                except Exception as exc:
                    errors.append(repr(exc))
                finally:
                    root.destroy()

            root.deiconify = lambda: root.after(0, scenario)
            root.after(5000, lambda: (errors.append('Window repair test timed out'), root.destroy()))
            return root

        with mock.patch.object(tk, 'Tk', factory), \
                mock.patch.object(messagebox, 'showerror') as cannot_save, \
                mock.patch.object(filedialog, 'asksaveasfilename') as choose_path:
            editor._window(srt.with_suffix('.mp3'), lambda: 3.125, lambda path: [], 10, on_saved)
        self.assertEqual([], errors)
        on_saved.assert_called_once()

    def test_window_shortcuts_from_both_tabs(self):
        import tkinter as tk
        folder = self.stage(); audio = folder / 'demo.mp3'; srt = audio.with_suffix('.srt')
        srt.write_text('1\n00:00:00,000 --> 00:00:02,000\nFirst\n\n2\n00:00:03,000 --> 00:00:05,000\nSecond\n', encoding='utf-8')
        original_tk = tk.Tk; errors = []; positions = [1.234]
        def factory():
            root = original_tk(); show = root.deiconify
            def scenario():
                try:
                    widgets = list(descendants(root))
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
