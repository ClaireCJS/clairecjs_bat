"""Explicit persistent shuffle commands and shared SRT/LRC preview behavior."""
import ast
from pathlib import Path
import unittest
from unittest import mock
import PAFPlayer as app
from test_v786_console_prompts import ConsolePromptTests


class ShuffleTests(unittest.TestCase):
    def test_aliases_enable_while_cycle_command_is_preserved(self):
        for command in ('shuffle', 'historicalshuffle', 'HISTORICALSHUFFLE'):
            self.assertEqual(app.HISTORICAL_SHUFFLE_ENABLE, app.hash_command_action(command))
        self.assertEqual(app.SHUFFLE_NEXT, app.hash_command_action('shufflenext'))

    def test_both_commands_save_immediately_playing_and_paused(self):
        original = app.play_audio_file
        for paused in (False, True):
            for command in ('shuffle', 'historicalshuffle'):
                with self.subTest(paused=paused, command=command):
                    mode, enabled = [0], [False]
                    def play(*args, **kwargs):
                        kwargs.update(shuffle_mode_state=mode, shuffle_state=enabled)
                        return original(*args, **kwargs)
                    with mock.patch.object(app, 'play_audio_file', side_effect=play):
                        result, _, _, _, saved = ConsolePromptTests().run_preview(
                            ['hash-command:' + command, 'hash-command:' + command, app.STOP], paused=paused)
                    self.assertEqual('stopped', result)
                    self.assertEqual([1], mode)
                    self.assertEqual([True], enabled)
                    self.assertIn(mock.call('Shuffle', 1), saved)
                    self.assertIn(mock.call('ShuffleMode', 1), saved)

    def test_owner_commit_survives_temporary_overrides_and_next_flush(self):
        tree = ast.parse(Path(app.__file__).read_text(encoding='utf-8'))
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
                  and n.name == 'enable_historical_shuffle_permanently')
        disk = {}
        env = dict(save_player_setting_value=lambda k, v: disk.setdefault(k, v) == v,
                   persisted_settings={'Shuffle': 0, 'ShuffleMode': 0, 'Volume': 71},
                   command_line_session_only_values={'Shuffle': 0, 'ShuffleMode': 0, 'Volume': 71},
                   playlist_randomized_for_run=[True], shuffle_mode_state=[0], shuffle_state=[False],
                   successor_preparation=mock.Mock(), playlist_path=Path('example.m3u'),
                   force_rebuild_playlist_shuffle=mock.Mock())
        exec(compile(ast.Module(body=[fn], type_ignores=[]), 'owner', 'exec'), env)
        env[fn.name]()
        self.assertEqual({'Shuffle': 1, 'ShuffleMode': 1}, disk)
        self.assertEqual({'Volume': 71}, env['command_line_session_only_values'])
        self.assertFalse(env['playlist_randomized_for_run'][0])
        app.merge_runtime_player_settings(env['persisted_settings'], disk,
                                         session_only_values=env['command_line_session_only_values'])
        self.assertEqual(1, env['persisted_settings']['ShuffleMode'])
        env['successor_preparation'].invalidate.assert_called_once()
        env['force_rebuild_playlist_shuffle'].assert_called_once()
        env['save_player_setting_value'] = lambda *a: False
        with self.assertRaises(OSError): env[fn.name]()


class RawLyricsTests(unittest.TestCase):
    def test_default_setters_validate_before_writing_and_allow_off(self):
        with mock.patch.object(app, 'save_player_setting_value', return_value=True) as save:
            remaining, changed = app.consume_raw_highlighting_defaults([
                '--set-raw-srt-highlighting=off', '--set-raw-lrc-highlighting', 'on', '--simple', 'song.mp3'])
            self.assertTrue(changed)
            self.assertEqual(['--simple', 'song.mp3'], remaining)
            self.assertEqual([mock.call('RawSrtHighlighting', 0), mock.call('RawLrcHighlighting', 1)], save.call_args_list)
            save.reset_mock()
            with self.assertRaises(ValueError):
                app.consume_raw_highlighting_defaults(['--set-raw-srt-highlighting=on', '--set-raw-lrc-highlighting=oops'])
            save.assert_not_called()
        self.assertEqual(1, app.PLAYER_SETTING_DEFAULTS['RawSrtHighlighting'])
        self.assertEqual(1, app.PLAYER_SETTING_DEFAULTS['RawLrcHighlighting'])

    def test_settings_only_cli_does_not_start_playback(self):
        with mock.patch.object(app, 'save_player_setting_value', return_value=True) as save, \
             mock.patch.object(app, 'play_audio_file') as play:
            self.assertEqual(0, app.main(['--set-raw-srt-highlighting=on', '--set-raw-lrc-highlighting=on']))
            self.assertEqual(2, save.call_count)
            play.assert_not_called()

    def test_lrc_uses_shared_columns_with_estimated_ends_and_seek(self):
        text = '[ar:Example]\n[00:01.00][00:10.00]Hello there\n[00:20.00]Last line\n'
        panel = app.RawSrtHighlighter(text, 180, 8, format_hint='lrc')
        self.assertEqual([1, 10, 20], list(panel.cue_starts))
        for cue in panel.cues:
            self.assertGreater(cue.end, cue.start)
            self.assertLess(cue.end - cue.start, 5)
        self.assertEqual(0, panel._active(1.5).cue_index)
        self.assertEqual(2, panel._active(20.5).cue_index)
        self.assertEqual(0, panel._active(1.5).cue_index)
        line = next(x for x in panel.pages[0] if x.cue_index == 0 and x.kind in ('text', 'timed_text'))
        self.assertNotEqual(panel._styled_text(line, 1.1), panel._styled_text(line, 2))
        with self.assertRaises(ValueError): app.RawSrtHighlighter('[ar:Metadata only]', 180, 8, 'lrc')

    def test_source_precedence_and_missing_files(self):
        audio = Path('song.mp3')
        with mock.patch.object(app, 'raw_srt_sidecar_for_audio', return_value=Path('song.srt')), \
             mock.patch.object(Path, 'is_file', return_value=True):
            self.assertEqual(Path('song.srt'), app.raw_lyric_sidecar_for_audio(audio, None, None, True, True))
            self.assertEqual(Path('song.lrc'), app.raw_lyric_sidecar_for_audio(audio, None, None, False, True))
            self.assertIsNone(app.raw_lyric_sidecar_for_audio(audio, None, None, False, False))
            self.assertEqual(Path('custom.lrc'), app.raw_lyric_sidecar_for_audio(audio, Path('custom.lrc'), 'lrc', True, True))
        with mock.patch.object(app, 'raw_srt_sidecar_for_audio', return_value=None), \
             mock.patch.object(Path, 'is_file', return_value=False), \
             mock.patch.object(Path, 'iterdir', return_value=iter(())):
            self.assertIsNone(app.raw_lyric_sidecar_for_audio(audio, None, None, True, True))


if __name__ == '__main__': unittest.main()
