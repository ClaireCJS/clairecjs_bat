# PAFPlayer V809 — Commented SRT editor

December 8, 2026

The internal SRT editor treated a leading # metadata block as cue 1, refusing
to open otherwise readable subtitle files. Recognize standalone comment blocks
before cue numbering/timestamps and preserve them with the editable cue list.
Comments follow their cue if reordered; comments whose cue is deleted remain
in a preamble, and trailing comments remain at the end. Hash-prefixed text
inside an actual timed cue remains literal lyric text. Cue numbering and
malformed-input validation no longer count standalone comments as cues.

The reported Who Let The Jugs Out short-version SRT in My Encodes was read
without modifying it: all 18 cues loaded in repair mode, with zero-length
intervals at cues 3, 11 and 15. Those intervals must still be repaired before
Save, as intended. The original SRT bytes were verified unchanged.

Verification: four new comment-preservation/validation tests and nine existing
SRT editor tests passed (13 total). All 42 bundled modules compile and match
editable sources. Active/release bytes match. Completed SRT test fixtures were
archived under archive/tests/runs; unrelated older runs retained. Working roots
were audited with no backup/staging debris. No C:\BAT files or user media
sidecars were modified. Restart PAFPlayer to load the new editor parser.
