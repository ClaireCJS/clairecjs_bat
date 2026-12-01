"""Offline parser and scheduling tests; never connect to FetLife."""
import datetime as dt
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('monitor', ROOT / 'src' / 'fetlife_inbox_monitor.py')
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)

class Timing(unittest.TestCase):
    def test_december_formula(self):
        self.assertAlmostEqual(monitor.interval(dt.date(2026, 12, 1), 8), 15.35)
        self.assertAlmostEqual(monitor.interval(dt.date(2026, 12, 1), 68), 75.35)

    def test_calendar_boundaries(self):
        self.assertAlmostEqual(monitor.interval(dt.date(2028, 12, 31), 8), 15.66)
        self.assertAlmostEqual(monitor.interval(dt.date(2027, 1, 1), 8), 8 + .01 + 1/3)

    def test_explicit_gender_only(self):
        for value in ['Female', '♀', 'F', 'Trans woman']:
            self.assertTrue(monitor.female(value))
        for value in ['male', '', None, 'Alice', 'Nonbinary', 'Female admirer']:
            self.assertFalse(monitor.female(value))

class PageParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        from PySide6.QtWebEngineWidgets import QWebEngineView
        cls.app = QApplication.instance() or QApplication(sys.argv)
        cls.view = QWebEngineView()

    def parse(self, html, config=None, path='/inbox/l/unread'):
        from PySide6.QtCore import QEventLoop, QTimer, QUrl
        loop = QEventLoop()
        result = []
        def received(value):
            result.append(json.loads(value))
            loop.quit()
        def loaded(ok):
            self.view.page().runJavaScript(monitor.EXTRACT.replace('CONFIG', json.dumps(config or monitor.DEFAULTS)), received)
        self.view.loadFinished.connect(loaded)
        self.view.setHtml(html, QUrl('https://fetlife.com'+path))
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(loop.quit)
        timer.start(10000)
        loop.exec()
        self.view.loadFinished.disconnect(loaded)
        self.assertTrue(result, 'DOM test timed out')
        return result[0]

    def test_badge_and_sender(self):
        result = self.parse('<header><a href="/conversations">Inbox <b>2</b></a></header><div class="conversation unread"><a href="/users/1">Example</a><span data-gender="Female"></span><a href="/conversations/2">Read</a></div>')
        self.assertEqual(result['count'], 2)
        self.assertEqual(result['senders'][0]['name'], 'Example')
        self.assertEqual(result['senders'][0]['gender'], 'Female')

    def test_login(self):
        self.assertEqual(self.parse('<input type="password">')['state'], 'login')

    def test_unknown_is_not_empty(self):
        self.assertEqual(self.parse('<h1>Unrecognized layout</h1>')['state'], 'unknown')

    def test_empty_inbox(self):
        self.assertEqual(self.parse('<header><a href="/conversations">Inbox</a></header>')['count'], 0)

    def test_challenge(self):
        self.assertEqual(self.parse('<title>Verify you are human</title>')['state'], 'challenge')

    def test_bad_selector(self):
        cfg = dict(monitor.DEFAULTS, badge_selector='[')
        self.assertEqual(self.parse('<p>Anything</p>', cfg)['state'], 'selector_error')

    def test_hidden_badge_ignored(self):
        self.assertEqual(self.parse('<header><a href="/conversations" style="display:none">9</a><a href="/conversations">Inbox</a></header>')['count'], 0)

    def test_label_badge(self):
        self.assertEqual(self.parse('<a aria-label="Inbox: 3 unread">Mail</a>')['count'], 3)

    def test_live_empty_inbox_title(self):
        result = self.parse('<header><a href="/inbox" title="Inbox (0)"><svg></svg><span style="display:none">Old 9</span></a></header>')
        self.assertEqual(result['state'], 'ok')
        self.assertEqual(result['count'], 0)

    def test_primary_nav_outside_header_and_nav(self):
        result = self.parse('<div><a href="/inbox" data-nav--links-target="inbox" title="Inbox (0)"><svg></svg></a></div>')
        self.assertEqual(result['state'], 'ok')
        self.assertEqual(result['count'], 0)

    def test_authoritative_badge_and_separate_events(self):
        html = '<a href="/inbox" data-nav--links-target="inbox" title="Inbox (0/16)">16</a><div data-clickable-url-value="/conversations/1"><a data-turbo-prefetch="false">Example</a></div>'
        result = self.parse(html)
        self.assertEqual(result['count'], 0)
        self.assertEqual(result['senders'], [])

    def test_live_card_sender_gender_and_timestamp(self):
        html = '<header><a href="/inbox" title="Inbox (1)"></a></header><div data-clickable-url-value="/conversations/123"><div><a data-turbo-prefetch="false" href="/example-name">Example sender</a><span aria-hidden="true">35F Switch</span></div><p data-chat-inbox-draft-activity-at-value="12345"></p></div>'
        result = self.parse(html)
        self.assertEqual(result['count'], 1)
        self.assertEqual(result['senders'][0]['name'], 'Example sender')
        self.assertTrue(monitor.female(result['senders'][0]['gender']))
        self.assertEqual(result['senders'][0]['stamp'], '12345')

    def test_normal_inbox_read_cards_are_not_unread(self):
        html = '<header><a href="/inbox" title="Inbox (0)"></a></header><div data-clickable-url-value="/conversations/123"><a data-turbo-prefetch="false">Old sender</a></div>'
        result = self.parse(html, path='/inbox')
        self.assertEqual(result['count'], 0)
        self.assertEqual(result['senders'], [])

    def test_duplicate_responsive_cards(self):
        card = '<div data-clickable-url-value="/conversations/123"><a data-turbo-prefetch="false">Example</a></div>'
        result = self.parse('<a href="/inbox" title="Inbox (1)"></a>'+card+card)
        self.assertEqual(len(result['senders']), 1)

    def test_live_woman_and_nonfemale_demographics(self):
        for marker, expected in [('28Woman sub', True), ('28Man sub', False), ('43M Dom', False), ('30NB Switch', False)]:
            html = '<header><a href="/inbox" title="Inbox (1)"></a></header><div data-clickable-url-value="/conversations/123"><div><a data-turbo-prefetch="false">Example</a><span aria-hidden="true">'+marker+'</span></div></div>'
            result = self.parse(html)
            self.assertEqual(monitor.female(result['senders'][0]['gender']), expected)

if __name__ == '__main__':
    unittest.main(verbosity=2)
