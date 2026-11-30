import contextlib
import io
from pathlib import Path
import unittest
from unittest import mock

import PAFPlayer as app
import PAFPlayer_dj
from test_v657_dj_playback import FakeDJ, Monitor, Process


ROOT = Path(__file__).resolve().parents[1]
SRT = "1\n00:00:01,000 --> 00:00:03,000\nAn example line\n\n2\n00:00:03,000 --> 00:00:05,000\nThe following line\n"


class ConsolePromptTests(unittest.TestCase):
    def test_restore_waits_and_completes_without_consuming_transport_keys(self):
        entry = app.PAFHashCommandEntry()
        for key in '#restore\r':
            self.assertEqual((True, None), entry.feed(key, 0))
        self.assertIsNone(entry.expire(300))
        entry.feed('p', 300)
        prompt = app.hash_command_prompt(entry)
        self.assertIn('#restore p\033[38;2;95;95;95malette', prompt)
        self.assertIsNone(entry.expire(600))
        self.assertEqual((True, 'restore palette'), entry.feed('\r', 600))
        entry.start_restore('p')
        entry.feed('\t', 700)
        self.assertEqual('restore palette', entry.buffer)
        self.assertEqual((True, 'restore palette'), entry.feed('\n', 701))
        entry.start_restore()
        entry.feed('\x1b', 702)
        self.assertEqual((False, None), entry.feed('v', 702))

    def test_direct_and_case_insensitive_restore(self):
        for value, expected in [('PA', 'palette'), ('pers', 'persistence'),
                                ('karaoke', 'karaoke'), ('KARAOKE T', 'karaoke treatment')]:
            entry = app.PAFHashCommandEntry()
            for key in '#restore ' + value:
                entry.feed(key, 0)
            self.assertEqual((True, 'restore ' + expected), entry.feed('\r', 1))

    def test_height_aliases_use_web_checkbox_action(self):
        for command in ('high', 'HI', 'vhigh', 'VHI'):
            self.assertEqual(app.WEB_SET_PREFIX + 'visualizer_rows_auto_tallest:1',
                             app.hash_command_action(command))

    def test_wide_columns_fit_and_emoji_fit(self):
        highlighter = app.RawSrtHighlighter(SRT * 15, 380, 28)
        for page in highlighter.pages:
            for line in page:
                self.assertLessEqual(line.width, 96)
                self.assertLessEqual(app.terminal_cell_width(line.prefix + line.text), line.width)
                self.assertLessEqual(line.column + line.width, 380)
                if line.kind == 'text':
                    self.assertIn(line.prefix, ('🎤 ', '   '))
        timing = next(line for line in highlighter.pages[0] if line.kind in {'timing', 'timed_text'})
        self.assertEqual(1, timing.text.count('🕒'))
        self.assertTrue(timing.text.startswith('🕒 1: 01 ➜ 03:'))
        colored = highlighter._styled_text(timing, 2)
        self.assertIn('\033[38;2;65;135;90m', colored)
        self.assertIn('\033[38;2;180;115;65m', colored)

    def test_old_cue_is_repainted_when_playback_moves_to_next_cue(self):
        highlighter = app.RawSrtHighlighter(SRT, 100, 15)
        area = mock.Mock()
        area.move_to.return_value = ''
        with mock.patch.object(app, 'write_console') as write:
            highlighter.render(area, 2.9)
            write.reset_mock()
            highlighter.render(area, 3.1)
        output = ''.join(call.args[0] for call in write.call_args_list)
        self.assertIn('\033[2;38;2;80;190;145mAn example line', output)
        self.assertNotIn('255;235;105', output)

    def run_preview(self, actions, *, paused=False, q_wait=False):
        clock = [100.0]
        commands = iter(actions)
        dj = FakeDJ()
        dj.prepared = False
        coordinator = app.PAFExternalPlaybackCoordinator(Monitor())
        coordinator.filter_action(None, paused, 0)
        tallest = [False]
        palette = [1]
        default_values = app.effective_player_defaults()
        default_values["ColorStyle"] = 2

        def next_action():
            clock[0] += 0.1
            return next(commands, app.STOP)

        def sleep(_seconds):
            clock[0] += 0.1

        with contextlib.ExitStack() as stack:
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            stack.enter_context(mock.patch.object(PAFPlayer_dj, 'get_controller', return_value=dj))
            stack.enter_context(mock.patch.object(app, 'paf_workflows', return_value=mock.Mock()))
            stack.enter_context(mock.patch.object(app, 'LASTFM_SCROBBLING', False, create=True))
            for name in ('update_lastfm_now_playing_async', 'append_pafplayer_trace',
                         'record_local_play_history', 'write_now_playing_files',
                         'start_background_audio_health_check', 'save_player_setting_value',
                         'set_console_title', 'scrobble_track_async', 'playlist_history_mark_played',
                         'save_spectrum_timeline_cache'):
                if hasattr(app, name):
                    stack.enter_context(mock.patch.object(app, name))
            stack.enter_context(mock.patch.object(app, 'windows_console_viewport', return_value=None))
            write = stack.enter_context(mock.patch.object(app, 'write_console'))
            defaults = stack.enter_context(mock.patch.object(app, 'effective_player_defaults', return_value=default_values))
            save = stack.enter_context(mock.patch.object(app, 'save_player_setting_value'))
            if q_wait:
                import msvcrt
                stack.enter_context(mock.patch.object(msvcrt, 'kbhit', side_effect=lambda: clock[0] >= 101.6))
                stack.enter_context(mock.patch.object(msvcrt, 'getwch', return_value='!'))
            result = app.play_audio_file(
                ROOT / 'tests/fixtures/test-tone.wav', ffplay=Path('ffplay.exe'),
                duration_probe=lambda _: 60, key_action_reader=next_action,
                process_factory=lambda *args, **kwargs: Process(),
                monotonic=lambda: clock[0], sleeper=sleep, install_signal_handlers=False,
                drcs_visualizer=False, sixel_visualizer=False, lyrics_display=False,
                looping=False, now_playing_targets=[], manage_winamp=False,
                external_media_controller=coordinator, visualizer_input_source_state=[0],
                attribute_management_enabled=False, theory_modes={13, 36}, simple_mode=True,
                initially_paused=paused, visualizer_rows_auto_tallest_state=tallest,
                color_style_state=palette,
            )
            output = ''.join(str(call.args[0]) for call in write.call_args_list if call.args)
            return result, output, tallest, palette[0], save.call_args_list

    def test_quit_menu_pulses_and_quit_erases_below_done_line(self):
        result, output, _, _, _ = self.run_preview([app.Q_COMMAND_MENU], q_wait=True)
        self.assertEqual('stopped', result)
        self.assertIn('255;215;80', output)
        self.assertIn('115;130;145', output)
        final = output[output.rfind('Done:'):]
        self.assertIn('\033[J\n', final)
        self.assertNotIn('Q COMMAND MENU', final)
        self.assertNotIn('\033[2J', output)

    def test_height_and_restore_dispatch_during_playback_and_pause(self):
        for paused in (False, True):
            result, output, tallest, palette, saved = self.run_preview(
                ['hash-command:vhi', 'hash-command:restore palette', app.STOP], paused=paused)
            self.assertEqual('stopped', result)
            self.assertTrue(tallest[0])
            self.assertEqual(2, palette)
            self.assertTrue(any(call.args == ('VisualizerRowsAutoTallest', 1) for call in saved))


if __name__ == '__main__':
    unittest.main()
