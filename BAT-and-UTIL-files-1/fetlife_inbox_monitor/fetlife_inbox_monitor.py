"""FetLife Inbox Monitor 1.0.1 — local, read-only inbox observation."""
from __future__ import annotations

import argparse
import configparser
import hashlib
import datetime as dt
import json
import math
import random
import re
import sys
import time
from pathlib import Path

VERSION = "1.2.0"
ROOT = Path(__file__).resolve().parent
if ROOT.name in {"src", "releases"}:
    ROOT = ROOT.parent


def interval(day=None, base=None):
    day = day or dt.date.today()
    return (random.uniform(8, 68) if base is None else base) + day.timetuple().tm_yday / 100 + 4 * day.month / 12


def female(marker):
    # Use only an explicit site-provided gender, never a name or photograph.
    return str(marker).strip().casefold() in {"f", "female", "woman", "♀", "trans woman", "transgender woman"}


def male(marker):
    return str(marker).strip().casefold() in {"m", "male", "man", "♂", "trans man", "transgender man"}


APPEARANCE_DEFAULTS = {"woman_pulse_seconds": "2.1", "man_pulse_seconds": "2.1", "other_pulse_seconds": "2.1", "intensity_percent": "30", "woman_color": "#ff27c8", "man_color": "#9b42ff", "other_color": "#ff222f"}


def pulse_key(color_key):
    return color_key.replace('_color', '_pulse_seconds')


def appearance_from_ini(path):
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(path, encoding='utf-8')
    values = dict(APPEARANCE_DEFAULTS)
    if parser.has_section('Appearance'):
        old_period = parser['Appearance'].get('pulse_seconds')
        if old_period is not None:
            for key in ('woman_pulse_seconds', 'man_pulse_seconds', 'other_pulse_seconds'):
                values[key] = old_period
        values.update({key: parser['Appearance'].get(key, values[key]) for key in APPEARANCE_DEFAULTS})
    try:
        seconds = [float(values[key]) for key in ('woman_pulse_seconds', 'man_pulse_seconds', 'other_pulse_seconds')]
        intensity = int(values['intensity_percent'])
        if not all(math.isfinite(value) and 0.4 <= value <= 10 for value in seconds) or not 0 <= intensity <= 90:
            raise ValueError
        if not all(re.fullmatch(r'#[0-9a-fA-F]{6}', values[key]) for key in ('woman_color', 'man_color', 'other_color')):
            raise ValueError
    except ValueError:
        return dict(APPEARANCE_DEFAULTS)
    return values


def save_appearance(path, values):
    """Save only fixed UI keys; preserve and verify any existing file first."""
    from datetime import datetime
    path = Path(path)
    text = '; FetLife Inbox Monitor appearance only. No account or message data.\n[Appearance]\n'
    text += ''.join(f'{key} = {values[key]}\n' for key in APPEARANCE_DEFAULTS)
    if path.exists():
        old = path.read_bytes()
        stamp = datetime.now().strftime('%Y%m%d%H%M')
        backup = path.with_name(f'{path.name}.bak.{stamp}.replaced-by-chatgpt.bak')
        number = 1
        while backup.exists():
            backup = path.with_name(f'{path.name}.bak.{stamp}.replaced-by-chatgpt ({number}).bak')
            number += 1
        with backup.open('xb') as stream:
            stream.write(old)
        if hashlib.sha256(backup.read_bytes()).digest() != hashlib.sha256(old).digest():
            raise OSError('Settings backup could not be verified')
    path.write_text(text, encoding='utf-8')


DEFAULTS = {
    "inbox_url": "https://fetlife.com/inbox/l/unread",
    "badge_selector": 'a[data-nav--links-target~="inbox"], a[href="/inbox"][class~="group/nav-item"], a[href="/inbox"][title^="Inbox ("], header a[href="/conversations"], nav a[href="/conversations"], a[aria-label*="Inbox"], a[aria-label*="Messages"]',
    "unread_row_selector": '[data-unread="true"], [data-read="false"], .conversation.unread, .conversation--unread, [data-testid="conversation-unread"]',
    "sender_selector": 'a[href^="/users/"], [data-sender-name]',
    "gender_selector": '[data-gender], .gender, [data-testid="gender"]',
}

# Runs against the already loaded DOM. This does NOT issue HTTP requests.
EXTRACT = r"""(() => {
  const cfg = CONFIG;
  const text = e => (e?.innerText || e?.textContent || '').trim();
  const visible = e => !!e && !!(e.getClientRects().length);
  if (document.querySelector('input[type="password"]') || /\/(login|sign_in)(\/|$)/.test(location.pathname))
    return JSON.stringify({state:'login'});
  if (/just a moment|verify you are human|access denied|too many requests/i.test(document.title))
    return JSON.stringify({state:'challenge'});
  try {
    const badges = [...document.querySelectorAll(cfg.badge_selector)].filter(visible);
    const counts = badges.map(e => {
      const inboxTitle = (e.getAttribute('title') || '').match(/^Inbox\s*\(([\d,]+)(?:\/[\d,]+)?\)/i);
      if (inboxTitle) return Number(inboxTitle[1].replaceAll(',', ''));
      const explicit = e.getAttribute('data-unread-count') ?? e.querySelector('[data-count]')?.getAttribute('data-count');
      const label = explicit ?? [text(e), e.getAttribute('aria-label') || '', e.getAttribute('title') || ''].join(' ');
      const match = label.match(/\b(\d[\d,]*)\b/);
      return match ? Number(match[1].replaceAll(',', '')) : 0;
    });
    const filteredInbox = location.pathname.replace(/\/$/, '') === '/inbox/l/unread';
    const cards = filteredInbox ? [...document.querySelectorAll('[data-clickable-url-value]')].filter(e => /^\/conversations\/\d/.test(e.getAttribute('data-clickable-url-value'))) : [];
    const rows = [...new Set([...document.querySelectorAll(cfg.unread_row_selector), ...cards])].filter(visible);
    const senders = rows.map(row => {
      const who = row.querySelector(cfg.sender_selector) || [...row.querySelectorAll('a[data-turbo-prefetch]')].find(a => text(a));
      const gender = row.querySelector(cfg.gender_selector);
      const demographic = text(who?.parentElement?.querySelector('span[aria-hidden]'));
      const explicitGender = demographic.replace(/^\d{1,3}\s*/, '').match(/^(Transgender Woman|Trans Woman|Transgender Man|Trans Man|Female|Woman|Male|Man|F|M|♀|♂)(?=\s|$)/i);
      const conversation = row.matches('a[href]') ? row : row.querySelector('a[href*="/conversations/"]');
      return {name: who?.getAttribute('data-sender-name') || text(who) || 'Sender unavailable',
        gender: gender?.getAttribute('data-gender') || text(gender) || (explicitGender ? explicitGender[1] : ''),
        key: row.getAttribute('data-clickable-url-value') || conversation?.getAttribute('href') || text(who),
        stamp: row.getAttribute('data-updated-at') || row.querySelector('[data-chat-inbox-draft-activity-at-value]')?.getAttribute('data-chat-inbox-draft-activity-at-value') || row.querySelector('time')?.getAttribute('datetime') || ''};
    });
    if (!badges.length && !rows.length) return JSON.stringify({state:'unknown'});
    const count = counts.length ? Math.max(0,...counts) : rows.length;
    const uniqueSenders = [...new Map(senders.map(s => [s.key, s])).values()];
    return JSON.stringify({state:'ok', count,senders:count ? uniqueSenders : []});
  } catch(error) { return JSON.stringify({state:'selector_error'}); }
})()"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo', action='store_true', help='Offline notification demonstration; no FetLife access')
    parser.add_argument('--smoke-test', action='store_true', help='Offline GUI test, automatically exits')
    args = parser.parse_args()
    from PySide6.QtCore import Qt, QTimer, QUrl, QLockFile
    from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
    from PySide6.QtWidgets import (QApplication, QColorDialog, QDialog, QDoubleSpinBox,
                                  QFormLayout, QHBoxLayout, QLabel, QMainWindow, QMenu,
                                  QMessageBox, QPushButton, QSpinBox, QSystemTrayIcon,
                                  QVBoxLayout, QWidget)
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
    from PySide6.QtWebEngineWidgets import QWebEngineView

    app = QApplication(sys.argv)
    app.setApplicationName('FetLife Inbox Monitor')
    app.setQuitOnLastWindowClosed(False)
    data = ROOT / 'runtime' / ('demo' if args.demo or args.smoke_test else 'browser')
    data.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(data / 'monitor.lock'))
    if not lock.tryLock(0):
        QMessageBox.information(None, 'Already running', 'FetLife Inbox Monitor is already running. Look for its F in the system tray (including hidden icons).')
        return 0
    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.critical(None, 'No system tray', 'Windows did not provide a system tray. The monitor cannot start.')
        return 1

    config = dict(DEFAULTS)
    ini = configparser.ConfigParser(interpolation=None)
    ini.read(ROOT / 'fetlife-inbox-monitor.ini', encoding='utf-8')
    if ini.has_section('FetLife'):
        config.update(ini['FetLife'])
    appearance_path = ROOT / 'fetlife-inbox-monitor-appearance.ini'
    if QUrl(config['inbox_url']).host() != 'fetlife.com' or QUrl(config['inbox_url']).scheme() != 'https':
        QMessageBox.critical(None, 'Invalid inbox address', 'The inbox address must use https://fetlife.com/.')
        return 1

    class Window(QMainWindow):
        def closeEvent(self, event):
            event.ignore()
            self.hide()

    class Monitor:
        def __init__(self):
            self.count = 0
            self.gender_color = 'other_color'
            self.appearance = appearance_from_ini(appearance_path)
            self.phase = 0
            self.preview_until = 0
            self.preview_color = 'other_color'
            self.seen = None
            self.state = 'starting'
            self.paused = False
            self.loading = False
            self.reading = False
            self.generation = 0
            self.next_refresh = time.monotonic() + interval()
            self.last_check = 'Not checked yet'
            self.message = 'Starting browser…'
            self.people = ''
            self.profile = QWebEngineProfile('fetlife-monitor', app)
            self.profile.setPersistentStoragePath(str(data / 'profile'))
            self.profile.setCachePath(str(data / 'cache'))
            self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
            self.profile.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, True)
            self.browser = Window()
            self.browser.setWindowTitle('FetLife — sign in or read your inbox')
            self.browser.resize(1100, 800)
            self.view = QWebEngineView()
            self.page = QWebEnginePage(self.profile, self.view)
            self.view.setPage(self.page)
            self.browser.setCentralWidget(self.view)
            self.view.loadStarted.connect(self.started)
            self.view.loadFinished.connect(self.loaded)
            self.status = Window()
            self.status.setWindowTitle(f'FetLife Inbox Monitor {VERSION}')
            self.status.resize(560, 360)
            central = QWidget()
            layout = QVBoxLayout(central)
            self.label = QLabel()
            self.label.setWordWrap(True)
            self.label.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(self.label)
            for title, callback in [('Sign in / open inbox', self.open_inbox), ('Refresh now', self.refresh),
                                    ('Hide to tray', self.status.hide), ('Quit monitor', app.quit)]:
                button = QPushButton(title)
                button.clicked.connect(callback)
                layout.addWidget(button)
            self.status.setCentralWidget(central)
            self.toast = QLabel('', None, Qt.WindowType.ToolTip | Qt.WindowType.WindowStaysOnTopHint)
            self.toast.setTextFormat(Qt.TextFormat.PlainText)
            self.toast.setStyleSheet('background:#080808;color:#ffffff;border:2px solid #e32344;padding:14px;font:12pt "Segoe UI";')
            self.toast_timer = QTimer()
            self.toast_timer.setSingleShot(True)
            self.toast_timer.timeout.connect(self.toast.hide)
            self.tray = QSystemTrayIcon(app)
            menu = QMenu()
            menu.addAction('Sign in / open inbox', self.open_inbox)
            menu.addAction('Status and refresh countdown', self.show_status)
            menu.addAction('Refresh now', self.refresh)
            menu.addAction('Settings…', self.show_settings)
            self.pause_action = menu.addAction('Pause monitoring', self.toggle_pause)
            menu.addSeparator()
            menu.addAction('Preview woman color', lambda: self.preview('woman_color'))
            menu.addAction('Preview man color', lambda: self.preview('man_color'))
            menu.addAction('Preview other/unknown color', lambda: self.preview('other_color'))
            menu.addSeparator()
            menu.addAction('Quit', app.quit)
            self.tray.setContextMenu(menu)
            self.menu = menu
            self.tray.activated.connect(self.activated)
            self.draw_icon()
            self.tray.show()
            self.tick_timer = QTimer()
            self.tick_timer.timeout.connect(self.tick)
            self.tick_timer.start(1000)
            self.animation = QTimer()
            self.animation.timeout.connect(self.animate)
            self.animation.start(100)
            self.status.show()
            if args.demo or args.smoke_test:
                self.view.setHtml('<html><header><a href="/conversations" data-unread-count="1">Inbox 1</a></header><div class="conversation unread"><a href="/users/123">Demo sender</a><span data-gender="Female">Female</span><a href="/conversations/123">Conversation</a></div></html>', QUrl('https://fetlife.com/conversations'))
            else:
                self.view.setUrl(QUrl(config['inbox_url']))
            if args.smoke_test:
                QTimer.singleShot(15000, self.smoke_finish)

        def smoke_finish(self):
            ok = self.state == 'ok' and self.count == 1 and self.gender_color == 'woman_color'
            print(json.dumps({'smoke_test': 'PASS' if ok else 'FAIL', 'state': self.state, 'count': self.count, 'woman_color': self.gender_color == 'woman_color'}), flush=True)
            app.exit(0 if ok else 1)

        def started(self):
            self.loading = True
            self.generation += 1
            self.load_started = time.monotonic()

        def loaded(self, ok):
            self.loading = False
            self.next_refresh = time.monotonic() + interval()
            if ok:
                self.inspect()
            else:
                self.problem('network', 'Page could not load. Check your connection; automatic retry is scheduled.')

        def inspect(self):
            if self.loading or self.reading or self.paused:
                return
            if not (args.demo or args.smoke_test) and self.page.url().host() != 'fetlife.com':
                self.problem('unknown', 'The browser is outside FetLife. Use “Sign in / open inbox”.')
                return
            self.reading = True
            generation = self.generation
            self.page.runJavaScript(EXTRACT.replace('CONFIG', json.dumps(config)), lambda value: self.receive(value, generation))

        def receive(self, value, generation):
            self.reading = False
            if generation != self.generation or self.paused:
                return
            try:
                result = json.loads(value)
            except (ValueError, TypeError):
                self.problem('unknown', 'Waiting for the inbox page to become readable…')
                return
            state = result.get('state', 'unknown')
            errors = {
                'login': 'You are not logged in. Click “Sign in / open inbox” and log in on FetLife.',
                'challenge': 'FetLife needs your attention. Open the browser to complete its verification. Refreshes are suspended.',
                'unknown': 'Inbox indicator not recognized. Open the inbox; the page may still be loading or its layout may have changed.',
                'selector_error': 'A page selector in the INI is invalid. Correct it and restart the monitor.',
            }
            if state != 'ok':
                self.problem(state, errors.get(state, errors['unknown']))
                return
            self.state = 'ok'
            self.count = int(result['count'])
            senders = result.get('senders', [])
            self.gender_color = ('woman_color' if any(female(s.get('gender')) for s in senders)
                                 else 'man_color' if any(male(s.get('gender')) for s in senders)
                                 else 'other_color')
            names = list(dict.fromkeys(s['name'] for s in senders))
            self.people = ', '.join(names) if names else ('Sender details unavailable' if self.count else '')
            self.message = f'{self.count} unread conversation(s)' if self.count else 'Logged in · No unread messages'
            if self.people:
                self.message += '\nFrom: ' + self.people
            self.last_check = dt.datetime.now().strftime('%I:%M:%S %p').lstrip('0')
            signature = (self.count, tuple(sorted((s['key'], s['stamp']) for s in senders)))
            if self.count and signature != self.seen:
                self.notify(self.message)
            self.seen = signature
            self.tray.setToolTip(('FetLife · ' + self.message)[:127])

        def problem(self, state, message):
            changed = state != self.state
            self.state, self.message = state, message
            self.tray.setToolTip(('FetLife · ' + message)[:127])
            if changed and state in {'login', 'challenge'}:
                self.notify(message)
                self.show_status()

        def notify(self, message):
            # Native Windows notification duration is OS-controlled. A custom tooltip
            # provides the requested 1.5-second lifetime instead.
            self.toast.setText(message[:350])
            self.toast.adjustSize()
            rect = app.primaryScreen().availableGeometry()
            self.toast.move(rect.right() - self.toast.width() - 18, rect.bottom() - self.toast.height() - 18)
            self.toast.show()
            self.toast_timer.start(1500)

        def open_inbox(self):
            if self.state != 'login' and self.page.url().toString() != config['inbox_url'] and not self.loading:
                self.view.setUrl(QUrl(config['inbox_url']))
            self.browser.show()
            self.browser.raise_()
            self.browser.activateWindow()

        def show_status(self):
            self.status.show()
            self.status.raise_()
            self.status.activateWindow()

        def show_settings(self):
            dialog = QDialog(self.status)
            dialog.setWindowTitle('FetLife Inbox Monitor · Settings')
            dialog.setMinimumWidth(420)
            form = QFormLayout(dialog)
            chosen = dict(self.appearance)
            samples = {}
            rates = {}
            for key, title in [('woman_color', 'Woman:'), ('man_color', 'Man:'), ('other_color', 'Other / unknown:')]:
                row = QHBoxLayout()
                sample = QLabel()
                sample.setFixedSize(72, 72)
                row.addWidget(sample)
                seconds = QDoubleSpinBox()
                seconds.setRange(0.4, 10)
                seconds.setDecimals(1)
                seconds.setSingleStep(0.1)
                seconds.setSuffix(' seconds per pulse')
                seconds.setValue(float(chosen[pulse_key(key)]))
                row.addWidget(seconds)
                button = QPushButton(chosen[key])
                button.setStyleSheet(f'background:{chosen[key]};color:white;min-height:28px;')
                def select_color(checked=False, key=key, button=button):
                    color = QColorDialog.getColor(QColor(chosen[key]), dialog, 'Choose tray color')
                    if color.isValid():
                        chosen[key] = color.name()
                        button.setText(chosen[key])
                        button.setStyleSheet(f'background:{chosen[key]};color:white;min-height:28px;')
                        update_samples()
                button.clicked.connect(select_color)
                row.addWidget(button)
                form.addRow(title, row)
                samples[key] = sample
                rates[key] = seconds
            intensity = QSpinBox()
            intensity.setRange(0, 90)
            intensity.setSuffix('% brightness change')
            intensity.setValue(int(self.appearance['intensity_percent']))
            form.addRow('Throb intensity:', intensity)
            def update_samples():
                for key, label in samples.items():
                    phase = 2 * math.pi * time.monotonic() / rates[key].value()
                    label.setPixmap(self.icon_pixmap(chosen[key], intensity.value(), phase).scaled(64, 64))
            sample_timer = QTimer(dialog)
            sample_timer.timeout.connect(update_samples)
            sample_timer.start(50)
            update_samples()
            hint = QLabel('These samples respond before Save. Save applies them to the tray icon. No login, sender, or message details are stored here.')
            hint.setWordWrap(True)
            form.addRow(hint)
            actions = QHBoxLayout()
            save = QPushButton('Save')
            cancel = QPushButton('Cancel')
            actions.addWidget(save)
            actions.addWidget(cancel)
            form.addRow(actions)
            cancel.clicked.connect(dialog.reject)
            def commit():
                for key, widget in rates.items():
                    chosen[pulse_key(key)] = f'{widget.value():.1f}'
                chosen['intensity_percent'] = str(intensity.value())
                try:
                    save_appearance(appearance_path, chosen)
                except OSError as error:
                    QMessageBox.critical(dialog, 'Settings could not be saved', str(error))
                    return
                self.appearance = chosen
                self.draw_icon()
                dialog.accept()
            save.clicked.connect(commit)
            dialog.exec()

        def activated(self, reason):
            if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
                self.open_inbox()
            elif reason == QSystemTrayIcon.ActivationReason.Trigger:
                self.show_status()

        def toggle_pause(self):
            self.paused = not self.paused
            self.pause_action.setText('Resume monitoring' if self.paused else 'Pause monitoring')
            self.next_refresh = time.monotonic() + interval()

        def refresh(self):
            if args.demo or args.smoke_test or self.loading or self.paused:
                return
            # Never interrupt login, verification, or a user reading/composing.
            if self.state in {'login', 'challenge'} or self.browser.isVisible():
                self.notify('Close the browser window to resume scheduled refreshes. Login and verification pages are never refreshed automatically.')
                return
            self.view.setUrl(QUrl(config['inbox_url']))

        def tick(self):
            remaining = max(0, math.ceil(self.next_refresh - time.monotonic()))
            suspended = self.paused or self.browser.isVisible() or self.state in {'login', 'challenge'}
            if self.loading and time.monotonic() - self.load_started > 45:
                self.view.stop()
                self.loading = False
                self.problem('network', 'Loading timed out. Automatic retry is scheduled.')
                self.next_refresh = time.monotonic() + interval()
            if not suspended and not remaining and not self.loading:
                self.next_refresh = time.monotonic() + interval()
                self.refresh()
            self.inspect()
            day = dt.date.today()
            adjustment = interval(day, 0)
            timing = 'Refresh paused while browser is open / login is needed' if suspended else f'Next page refresh in {remaining} seconds'
            if self.paused:
                timing = 'Monitoring paused'
            self.label.setText(f'{self.message}\n\n{timing}\nLast successful local check: {self.last_check}\n\nRefresh: random 8–68 seconds + day {day.timetuple().tm_yday} ÷ 100 + 4 × month {day.month} ÷ 12\nToday: {8+adjustment:.2f}–{68+adjustment:.2f} seconds\nLocal badge inspection: every second (no page request)\n\nClose either window to keep monitoring in the tray.')

        def draw_icon(self):
            preview = time.monotonic() < self.preview_until
            active = preview or (self.count > 0 and self.state == 'ok' and not self.paused)
            key = self.preview_color if preview else self.gender_color
            color = self.appearance[key] if active else ('#ffd400' if self.state != 'ok' else '#888888')
            phase = 2 * math.pi * time.monotonic() / float(self.appearance[pulse_key(key)])
            self.tray.setIcon(QIcon(self.icon_pixmap(color, int(self.appearance['intensity_percent']) if active else 0, phase)))

        def icon_pixmap(self, hex_color, intensity_percent, phase):
            pix = QPixmap(64, 64)
            pix.fill(QColor('black'))
            painter = QPainter(pix)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            color = QColor(hex_color)
            intensity = intensity_percent / 100
            strength = 1 - intensity + intensity * (math.sin(phase) + 1) / 2
            color.setRedF(color.redF() * strength)
            color.setGreenF(color.greenF() * strength)
            color.setBlueF(color.blueF() * strength)
            painter.setPen(color)
            painter.setFont(QFont('Arial Black', 45, QFont.Weight.Black))
            painter.drawText(3, 53, 'F')
            tail = QPainterPath()
            tail.moveTo(22, 49)
            tail.cubicTo(54, 69, 60, 37, 49, 36)
            painter.setPen(QPen(color, 4))
            painter.drawPath(tail)
            tip = QPainterPath()
            tip.moveTo(43, 34)
            tip.lineTo(54, 31)
            tip.lineTo(50, 43)
            tip.closeSubpath()
            painter.fillPath(tip, color)
            painter.end()
            return pix

        def animate(self):
            self.draw_icon()

        def preview(self, color_key):
            self.preview_until, self.preview_color = time.monotonic() + 5, color_key
            self.notify('Preview only · ' + color_key.replace('_color', '').capitalize() + ' notification')

    monitor = Monitor()
    result = app.exec()
    monitor.tray.hide()
    monitor.view.setPage(None)
    monitor.page.deleteLater()
    app.processEvents()
    lock.unlock()
    return result


if __name__ == '__main__':
    raise SystemExit(main())
