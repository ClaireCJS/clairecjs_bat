# PAFPlayer V837 — Waveshare panel and timing

Moves the Waveshare panel into the main configuration tabs and keeps fleet controls expandable inline, with a ↗ pop-out link. Find and connect feedback identifies leader status and shows installed and target versions, screenshots, reboot reason and update direction. Artist and song title animations each expose 40 waveform choices with relevant dynamic controls. Four StackChan aliases open the installed PC face. Browser video progress follows a matching Windows media timeline when available.

Adds a saved Waveshare lyric display advance. Hardware telemetry records cue time, advance, measured full-refresh completion and actual net refresh offset separately; the web UI reads the last versioned test report. Fixes new attrib.lst headers so there is a blank line before the first Marked entry.

Validation: ten fleet and display-control unit tests passed, the V837 source compiles, and the versioned runnable matches the root source. On Waveshare firmware v1.0.58, five 30-second boots each reached full scanout with artwork and zero RGB underruns. A 100-failure wait test recorded the readable reboot reason and recovered the PAFPlayer connection while V835 stayed playing.

The 180-second lyric timing run rendered 83 measured cues and artwork with no new RGB underruns. With 200 ms advance, intrinsic full-refresh p95 was 214.4 ms and actual refresh offset p95 was +14.4 ms. One cue took 128.4 ms to prepare and refreshed 108.5 ms late, so the timing check did not pass its 5 ms preparation target. See `../tests/reports/waveshare-v58-final-measured-timing-20261229.json` and `../tests/reports/waveshare-v58-final-measured-timing-20261229.serial.txt`.
