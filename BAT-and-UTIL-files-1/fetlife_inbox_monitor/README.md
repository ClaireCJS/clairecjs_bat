# FetLife Inbox Monitor 1.2.0

Run `fetlife-inbox-monitor.cmd`. The monitor uses the bundled Qt Python
environment in `runtime/python/` and the Python 3.14 installation already on
this computer. It is a Windows tray application, not a browser extension.

## Sign in and use

Click **Sign in / open inbox** in the status window. Sign in directly on
FetLife, including any verification it requests. The app never asks for your
password in its own dialog. The dedicated browser profile remembers your
session under `runtime/browser/profile/`. Treat that directory as private.
Your normal browser's login is independent.

Close the browser window when finished; this hides it and resumes background
refreshes. Closing the status window also leaves the monitor running. Use
**Quit** in the tray menu to stop. Check Windows' hidden tray icons if needed.
Single-click F for status; double-click for the inbox. Right-click for actions,
pause/resume, and previews of both notification colors.

## Timing

Each completed page load schedules a fresh random interval:

`random(8, 68) + (day of year / 100) + 4 * (month / 12)` seconds.

December 1, 2026 is day 335: **15.35–75.35 seconds**. The status window shows
the calculation, range, and countdown. Once each second the app inspects the
already-loaded DOM without making a request. If FetLife updates its badge live,
the monitor can notice it between refreshes. Local system date is used.
Refreshes wait while the browser is visible so they cannot interrupt typing.
Login and challenge pages suspend automatic refreshes until resolved.
Network failures retry on the randomized schedule; page loads time out after
45 seconds. Pause suspends local checks and page refreshes.

## Notifications and colors

Unread messages: large red F on black, with a drawn devil tail and gentle
brightness pulse. An explicitly female sender marker changes it to magenta;
with mixed unread senders, any explicit female marker enables magenta.
Unknown or other gender stays red. Gender is read only from page metadata;
it is never guessed from names or photos. No profile crawling is performed.
Gray means no unread messages; yellow means attention is needed or the page
cannot be recognized. Status explains the condition.

Hover over F for the unread count and available sender names. Windows limits
tray hover text to 127 characters; the status window keeps the full list.
New unread state displays a custom tooltip for 1.5 seconds near the bottom
right of the primary screen. This avoids Windows overriding balloon duration.
Existing unread messages notify once on startup. Identical observations do not
repeat the popup. A changed unread count, conversation ID, or available update
timestamp triggers another popup. A new message in the same already-unread
conversation cannot be distinguished if the site exposes no changing timestamp.

The monitor loads only the inbox listing. It never automatically opens a
conversation, sends messages, or marks conversations read. You can interact
normally with FetLife in its visible browser.

## Current FetLife page support

Version 1.0.1 was checked against the signed-in FetLife inbox on December 1,
2026. FetLife redirects the old /conversations listing to /inbox. The monitor
loads /inbox/l/unread so that conversation cards describe unread senders, and
reads the primary mail icon's data-nav--links-target="inbox" and Inbox (N)
title. That count is authoritative, including a real zero. Separate event
counts in Inbox (N/events) do not inflate the message count.

Sender extraction supports current profile-slug links, demographic labels such
as 35F or 28Woman, and inbox activity timestamps. Duplicate responsive cards
are combined by conversation identity. It does not open conversations or
profiles. The live check returned one unread conversation and one sender;
empty-inbox, female/male/unknown gender, events, and duplicate cases are covered
by offline Chromium fixtures derived from the observed page structure.

The page can still change. If the indicator is not recognized, the app warns
instead of claiming there are no messages. A positive badge without recognized
rows still notifies but says sender details are unavailable. Gender unavailable
on a row remains red. New group-conversation layouts may need additional parsing.
The inbox window initially shows the unread filter; use FetLife's Inbox link
to see all conversations. Closing the window resumes scheduled unread checks.

Advanced selectors live in fetlife-inbox-monitor.ini; restart after editing.
Back up the file before changing it.

## Project layout and verification

`src/`: maintained single-file program. `build/tools/`: release preparation.
`docs/`: full manual and change history. `releases/`: immutable version snapshots
and notes. `tests/`: offline tests, with reports in `tests/reports/`.
`runtime/`: Python dependencies and private browser state. `backups/` and
`archive/`: preserved material. `autodownloaded/`: any future Claire helper copies.
Root README and docs/README have identical full content.

Offline tests exercise actual Chromium DOM extraction, unread/empty/login/
challenge/unknown states, hidden badges, selectors, explicit gender classification,
and calendar arithmetic. Run with `runtime/python/Scripts/python.exe -B
tests/test_monitor.py`. Run the active launcher with `--demo` for an offline
sample or run the source with `--smoke-test` for an automatically exiting GUI test.
Release scripts are snapshots; run them with the bundled Python interpreter.

Qt/PySide6 is distributed under its upstream licenses, retained with the runtime.
Qt browser profile reference: https://doc.qt.io/qtforpython-6/PySide6/QtWebEngineCore/QWebEngineProfile.html

## Appearance settings (1.1.0)

Right-click the tray F and choose **Settings…**. Set the pulse period from 0.4
to 10 seconds and its brightness change from 0% to 90%. Choose separate F colors
for a woman, a man, and another or unknown gender. Defaults are pink, purple,
and red respectively. The color picker shows the exact hex color. Press Save
to apply immediately. Use the tray previews to see each choice.

The appearance file is `fetlife-inbox-monitor-appearance.ini` in the project
root, beside the launcher. It contains only five appearance values: pulse
seconds, intensity percent, and three colors. It contains no username, login,
sender, message, or browsing data. A verified sibling backup is made before
each replacement. The existing `fetlife-inbox-monitor.ini` still holds inbox
selectors and the inbox address. Sign-in and page gathering problems show a
yellow F. When several unread senders have different genders, woman color takes
precedence, then man color, then other/unknown color.

## Separate pulse rates and live samples (1.2.0)

Open Settings from the tray menu. Woman, man, and other/unknown each have an
independent pulse period (0.4–10 seconds) and color. Three sample F icons
pulse in the dialog while you adjust their rates, intensity, and colors.
The actual tray icon keeps its saved appearance until you press Save. Cancel
discards the draft. Save writes only appearance values beside the launcher,
with a verified sibling backup of an existing settings file.

An existing single pulse period is copied into all three rate controls in
memory, preserving your prior preference. Save writes the new three-rate
format. The batch launcher now starts pythonw and closes its console after
launch. Run fetlife_inbox_monitor.bat from this project root.
