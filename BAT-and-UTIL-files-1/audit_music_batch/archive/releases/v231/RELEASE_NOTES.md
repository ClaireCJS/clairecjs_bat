# audit_music_batch.py v231 — Persistent content-keyed analysis cache

- Deep integrity and excessive-silence results are kept in the per-user
  ClaireCJS cache under Local AppData (with the existing AppData/home
  fallback). A new analysis uses a content fingerprint, the check version
  and the decoder identity; silence also keys on its time and noise
  thresholds. An audio edit invalidates the key even when size and
  modification time are unchanged.
- Native FLAC hashes its audio frames and STREAMINFO, not ordinary
  comments, art or padding. Renames and ordinary FLAC tag edits can
  reuse results. MP3 is hashed conservatively in full; a tag-only MP3
  edit can therefore trigger analysis again.
- A valid v230 deep measurement in the previous temporary cache can
  be promoted to the durable cache on first reuse. Legacy silence rows
  keyed only on file path, size and timestamp are left untouched and
  ignored. Failed decodes and files that change during analysis aren't
  written as valid results.
- Reports distinguish fresh analyses, reused results, disabled/declined
  checks and unavailable tools. The JSON report lists individual
  tracks and cache notes; the interactive final report retains the
  initial pass as well so final verification cache hits are not confused
  with the original run.

Use `--deep` for full integrity analysis and `--check-silence` for
excessive-silence analysis. Caching does not enable either check. It
does not alter the separate workflow for waveform approvals.
