"""Regression coverage for editor routing and requested Emojimaxx curation."""
import sys
import types
import unittest
from unittest import mock
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import PAFPlayer as app

class ShortcutTests(unittest.TestCase):
    def tearDown(self):
        app._ASYNC_KEY_LATCH.clear();app._ASYNC_CHAR_SUPPRESS_ONCE.clear()
    def test_ctrl_e_stays_external_and_ctrl_alt_e_opens_internal(self):
        for key in ('e','E','\x05'):
            self.assertEqual(app.EDIT_LYRIC_SIDECARS,app.interpret_console_key(key,ctrl=True))
            self.assertEqual(app.SRT_EDITOR_OPEN,app.interpret_console_key(key,ctrl=True,alt=True))
        self.assertEqual(app.SRT_EDITOR_OPEN,app.interpret_console_key('\x00',extended='@',alt=True))
    def test_buffered_modifier_loss_is_internal_and_no_input_does_not_fire(self):
        held={0x11,0x12,0x45};chars=['\x05']
        console=types.SimpleNamespace(kbhit=lambda:bool(chars),getwch=lambda:chars.pop(0))
        with mock.patch.dict(sys.modules,{'msvcrt':console}),mock.patch.object(app,'_windows_key_down',side_effect=lambda code:code in held),mock.patch.object(app,'control_hotkeys_enabled',return_value=False),mock.patch.object(app,'test_tone_enabled',return_value=False),mock.patch.object(app,'_GLOBAL_SEEK_CAPTURE',None):
            self.assertEqual(app.SRT_EDITOR_OPEN,app.read_windows_key_action())
            held.clear()
            self.assertIsNone(app.read_windows_key_action())
            held.update((0x11,0x12,0x45))
            self.assertIsNone(app.read_windows_key_action())

class CurationTests(unittest.TestCase):
    def test_son_daughter_and_inflections_are_distinct(self):
        for male,female in [('son','daughter'),('sons','daughters'),("son's","daughter's"),('son’s','daughter’s')]:
            a=app.emojimax_replacement_for_key(male);b=app.emojimax_replacement_for_key(female)
            self.assertIn('👦',a);self.assertIn('👧',b);self.assertNotEqual(a,b)
            self.assertFalse(a.startswith('\u200d'));self.assertFalse(b.startswith('\u200d'))
        self.assertEqual('👦 👧',app.emojimax_plain_with_solutions('son daughter',True)[0])
    def test_removed_todo_words_remain_literal(self):
        words='written singer volume fool finding bloom'
        self.assertEqual(words,app.emojimax_plain_with_solutions(words,True)[0])
        for word in words.split():self.assertIsNone(app.emojimax_replacement_for_key(word))

if __name__=='__main__':unittest.main()
