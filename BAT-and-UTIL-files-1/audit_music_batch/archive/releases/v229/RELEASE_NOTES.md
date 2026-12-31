# audit_music_batch.py v229 — Metadata hygiene and release years

Normal scans review active MP3 and FLAC metadata for padding, repeated
whitespace, invisible/control characters, redundant values and likely
advertising. The audit recognizes common promotional calls to action, but
does not assume an ordinary URL, attribution, or routine encoder/downloader
field is spam. Distinct credits and exact compatibility mirrors are not
treated as repeated values. The new checks never rewrite audio tags.

Common placeholder values such as Unknown Artist can be kept permanently
with **Yes** at the per-file prompt. The journal remembers only the displayed
values for that file; other tracks and newly detected values are unaffected.
An acknowledgment follows a same-volume rename when the file identity is
available. **No** or Enter leaves the finding unresolved.

Track, original-release and edition-release dates are distinguished. A
coherent dated album folder can legitimately carry a later remaster/reissue
year while its tracks retain the original year. An explicit release tag
that disagrees with the edition folder still needs review. Existing
compilation exceptions and their acknowledgment workflow remain in place.
ReplayGain baked-marker contradictions are not audited.

Run the existing batch launcher as usual, or use `--no-interactive
--no-embed-lyrics --no-find-cover --no-silence-check` for a report-only scan.
