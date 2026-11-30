# PAFPlayer V789

November 29, 2026

Raw SRT cue numbers align within each column and use ANSI faint. The preview
uses `➜` and decimal points. It removes leading `00:` segments, trailing
fractional zeros, and a final decimal point only when every timestamp in the
file permits the same removal. The source SRT is unchanged.

Stopping a `--simple` preview with Ctrl+Break now completes audio-focus cleanup
before exit. The main player resumes if that preview paused it; a main player
that was already paused remains paused.

Thirty-six related tests passed. The active and versioned runnables match, and
all 40 embedded modules compile and match their editable sources.

[Player documentation](../docs/README.md)
