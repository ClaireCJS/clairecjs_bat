"""Regression coverage for inline playback after a caller's console output."""

import unittest
from unittest.mock import patch

import PAFPlayer as app


class InlineConsoleTests(unittest.TestCase):
    def test_native_origin_is_the_reserved_row_even_with_stale_lines(self):
        before = app.ConsoleViewport(0, 477, 410, 310, 80)
        after = app.ConsoleViewport(0, 478, 410, 310, 80)
        area = app.InlinePlaybackArea()
        with patch.dict(app.os.environ, {"LINES": "32"}), \
                patch.object(app, "windows_console_viewport", side_effect=[before, after]), \
                patch.object(app, "write_console") as write:
            area.reserve(10, blank_line=True)

        self.assertIn("\033[69;1H", area.move_to(0))
        self.assertIn("\033[78;1H", area.move_to(9))
        self.assertTrue(write.call_args.args[0].startswith("\n" * 10 + "\033[9A"))

    def test_reservation_uses_the_viewport_baseline_after_scrolling(self):
        before = app.ConsoleViewport(0, 479, 400, 310, 80)
        after = app.ConsoleViewport(0, 480, 410, 310, 80)
        with patch.object(app, "windows_console_viewport", side_effect=[before, after]), \
                patch.object(app, "write_console"):
            area = app.InlinePlaybackArea()
            area.reserve(10, blank_line=True)
        self.assertIn("\033[71;1H", area.move_to(0))
        self.assertIn("\033[80;1H", area.move_to(9))

    def test_viewport_scroll_rebases_the_same_reserved_buffer_rows(self):
        start = app.ConsoleViewport(0, 477, 410, 310, 80)
        scrolled = app.ConsoleViewport(0, 488, 413, 310, 80)
        area = app.InlinePlaybackArea()
        with patch.object(app, "windows_console_viewport", side_effect=[start, start, scrolled]), \
                patch.object(app, "write_console") as write:
            area.reserve(10, blank_line=False)
            self.assertTrue(area.reflow(10))
            self.assertIn("\033[65;1H", area.move_to(0))
            write.assert_called_once()

    def test_resize_reserves_from_the_live_cursor_before_a_fresh_paint(self):
        old = app.ConsoleViewport(0, 37, 0, 310, 80)
        resized = app.ConsoleViewport(0, 52, 20, 120, 50)
        reserved = app.ConsoleViewport(0, 53, 20, 120, 50)
        area = app.InlinePlaybackArea()
        with patch.object(app, "windows_console_viewport",
                          side_effect=[old, old, resized, resized, reserved]), \
                patch.object(app, "write_console") as write:
            area.reserve(10, blank_line=False)
            self.assertFalse(area.reflow(10))

        self.assertIn("\033[34;1H", area.move_to(0))
        self.assertNotIn("\033[2K", "".join(call.args[0] for call in write.call_args_list))

    def test_preserves_an_unterminated_caller_line(self):
        before = app.ConsoleViewport(6, 40, 0, 310, 80)
        after = app.ConsoleViewport(0, 41, 0, 310, 80)
        area = app.InlinePlaybackArea()
        with patch.object(app, "windows_console_viewport", side_effect=[before, after]), \
                patch.object(app, "write_console") as write:
            area.reserve(1, blank_line=False)
        self.assertTrue(write.call_args.args[0].startswith("\n"))
        self.assertIn("\033[42;1H", area.move_to(0))

    def test_stream_fallback_stays_relative_to_the_reservation(self):
        with patch.object(app, "windows_console_viewport", return_value=None), \
                patch.object(app, "write_console") as write:
            area = app.InlinePlaybackArea()
            area.reserve(10, blank_line=True)
            self.assertTrue(area.reflow(10))

        self.assertEqual("\0337", write.call_args.args[0])
        self.assertIn("\0338", area.move_to(0))
        self.assertIn("\033[9B", area.move_to(9))
        self.assertNotIn(";1H", area.move_to(9))


if __name__ == "__main__":
    unittest.main()
