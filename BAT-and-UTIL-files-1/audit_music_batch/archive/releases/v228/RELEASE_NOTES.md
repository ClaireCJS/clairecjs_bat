# audit_music_batch.py v228 — Normal and cached deep audio integrity

Normal scans check active MP3/FLAC signatures and readable headers, report
sample-rate, bit-depth and channel-count outliers in coherent numbered albums,
and flag conservatively selected very short tracks. S.O.D., sound effects,
interludes, and similarly labeled intentional short tracks are exempt.

Run `audit_music_batch.bat . --deep` to request full audio integrity analysis;
add `--no-interactive --no-embed-lyrics --no-find-cover --no-silence-check`
for a read-only on-media integrity report without unrelated actions. A
successful interactive normal audit offers an optional deep scan; declining
or pressing Enter skips it. If accepted, the final audit status includes deep
findings. No prompt is shown for an empty, unresolved, or already-deep audit.

Deep mode requires FFmpeg for full decoding and sample analysis, and the
FLAC command-line tool for reference stream/MD5 verification. It reports
missing tools/checksums separately, checks declared lengths when available,
and flags silent or identical channels and sustained near-full-scale runs
(at least 5 ms). A clean decode cannot establish how long a file was meant
to be when there is no trustworthy stored length or checksum. No automatic
repairs or lossy-source guesses are performed.

Results are cached in `%TEMP%\audit_music_batch\deep_audio_integrity.sqlite3`
by content digest, check version, and tool identity. FLAC frame content and
STREAMINFO are hashed; routine FLAC tag/artwork/padding changes can reuse a
result. MP3 uses the full file conservatively. Every lookup rereads bytes to
detect edits without depending on modification timestamps alone.
