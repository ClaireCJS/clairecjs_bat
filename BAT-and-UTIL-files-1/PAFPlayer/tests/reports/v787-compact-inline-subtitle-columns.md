# V787 verification

November 29, 2026

25 focused tests passed using simulated playback.

The 380-column, 120-row regression checks verify that raw previews reserve at
most 12 panel rows, use multiple columns, preserve whole cues, and emit no
full-screen erase or cursor-home sequence. Cue numbers share their timestamp
heading, with one clock and a trailing colon. Empty timed cues retain headings.

Existing raw-SRT packing, progressive color, command completion, height and
restore dispatch, Q-menu pulse, exit cleanup, interruption, and simple startup
checks also passed.

Compiled the active runnable and all 40 embedded modules. Embedded sources
match editable sources. The release runnable matches the active runnable.

SHA-256

9f421b83455f98029941bc81af5ecf99d590b544924311087f5669bf05cb898b
