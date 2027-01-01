# audit_music_batch.py v232 — Built-in regression suite repairs

- Verified the failures against v231. Updated stale tests for the configured
  waveform viewports, direct Chafa and native Sixel, current key legends,
  folder-level ReplayGain, verified album art, and generated playlists
  that must remain untouched. Terminal fixtures now distinguish real TTY
  behavior from redirected output, and the asynchronous pager is drained
  before assertions.
- Fixed redundant-artist imports such as `da_da_dance_(feat._tak_matsumoto)`
  to produce `Da Da Dance (feat Tak Matsumoto)`. The change is limited to
  clearly underscore-delimited feature credits and preserves intentional
  question-mark underscores in ordinary modifiers.
- Kept waveform viewport height within the rows available after reserving
  prompt/status space. ReplayGain's supervised command now respects quiet
  versus visible status mode. The SRT backfill approval is phrased as a question.
- The audited-root rename test remains in the project TODO.
