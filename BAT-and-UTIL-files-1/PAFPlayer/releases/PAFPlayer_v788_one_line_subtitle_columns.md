# PAFPlayer V788

November 29, 2026

The `--raw-srt-highlighting` preview hides `#` source comments without changing
the SRT file. A cue's clock, number, timestamps, microphone, and lyric share
one row whenever the column is wide enough. Longer lyrics wrap within their
cue's column. Cues are distributed across columns to minimize panel height.

The preview remains inline in `--simple` mode and does not clear earlier console
output. A 379-column, three-cue example uses three columns and one row.

Thirty related tests passed. The active single-file runnable and all 40 embedded
module sources passed syntax and source parity checks.

[Raw SRT preview documentation](../docs/README.md#raw-srt-highlighting)
