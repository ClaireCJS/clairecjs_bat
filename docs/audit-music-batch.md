# `audit_music_batch` (`v229`)

## Overview

`audit_music_batch.py` (`v229`, `2026-12-31`) audits music folders for metadata hygiene, ReplayGain tags and sample-data baking, embedded and sidecar cover artwork, plain/timed karaoke lyrics, audio integrity, excessive silence, duplicate formats, and archive/do-not-play rules.

- **Non-destructive inspection available:** run with `--no-interactive` for strictly read-only audits; approved repairs create timestamped backups first and verify up to 5 fresh re-audit passes.
- **Multi-source artwork discovery & Sixel previews:** searches MusicBrainz / Cover Art Archive, Discogs, Bandcamp, and Apple Music/iTunes; renders terminal Sixel/Chafa/ANSI artwork and diagnostic waveforms.
- **ReplayGain baking:** `B=Bake ReplayGain` losslessly re-encodes FLAC or highest-VBR LAME-re-encodes MP3, backs up originals, recalculates tags, and compares red-to-purple (before) vs. cyan-to-green (after) waveforms.

## Quick start

The active source is now `C:\BAT\audit_music_batch`. The older sandbox copy is not the development target.

Run `C:\BAT\audit_music_batch.bat` from your music directory, with the same arguments as before. The launcher preserves the working directory and propagates the exit code.

```powershell
# Interactive audit of current folder
C:\BAT\audit_music_batch.bat .

# Strictly read-only report (no prompts or changes)
C:\BAT\audit_music_batch.bat . --no-interactive

# Deep FLAC MD5 / MP3 decode check + silence analysis
C:\BAT\audit_music_batch.bat . --deep
```

## Interactive keybindings

| Context | Key | Action |
|---|---|---|
| **Artwork preview** | `Y` / `N` | Approve or reject artwork (only one approved Front image is embedded) |
| **Artwork preview** | `V` | Open the original full-resolution image in external viewer |
| **Waveform review** | `P` | Revisit the previous waveform |
| **Waveform review** | `L` | Listen via `play_audio_file.py` (`←`/`→` seek 5 s, `Shift+←`/`→` seek 15 s; `Esc`/`X`/`Q`/`Ctrl+W`/`Alt+F4`/`Ctrl+C`/`Ctrl+Break` stop) |
| **Waveform review** | `B` | Bake ReplayGain into audio samples (keeps backup, recalculates tags, shows before/after comparison) |
| **End-of-audit waveform offer** | `Y` / `F` | `Y` reviews only new waveforms (default); `F` forces all |
| **Console pager** | *More-style keys* | Single-key paging (disable with `--no-pager`) |

## Common command cheat sheet

```powershell
# Audit a specific folder interactively
C:\BAT\audit_music_batch.bat "C:\soulseek\READY-FOR-TAGGING-AND-TRANSCRIBED"

# Read-only audit + export Markdown/JSON/text reports to a separate folder
C:\BAT\audit_music_batch.bat . --no-interactive --write-reports --format markdown --output-dir C:\logs\audits

# Resolve missing covers and embed approved Front artwork
C:\BAT\audit_music_batch.bat . --find-cover

# Refresh embedded plain lyrics and timed karaoke from validated sidecars
C:\BAT\audit_music_batch.bat . --refresh-embedded-lyrics

# Review waveforms directly (1-8 parallel pre-render workers)
C:\BAT\audit_music_batch.bat --review-waveforms --waveform-workers 8

# Bake ReplayGain for a single MP3 or FLAC with before/after waveform comparison
C:\BAT\audit_music_batch.bat --bake "01 - Track.flac"

# Inspect recorded recovery journal without modifying music
C:\BAT\audit_music_batch.bat . --show-batch-journal --no-pager

# Calibrate Chafa vs. built-in Sixel waveform rendering
C:\BAT\audit_music_batch.bat --calibrate-waveform-terminal .
```

## Architecture & subsystems

- **Single active Python file (`v164+`):** All audit-specific runtime helpers are bundled into `C:\BAT\audit_music_batch\audit_music_batch.py`. Shared reusable utilities live in `C:\clairecjs_utils` (such as `claire_progressbar`).
- **Concurrency & preflight guards (`BatchSession`, `ActionChangeGuard`):** Windows file-range locks under `%TEMP%` block overlapping parent/child modifying audits while allowing independent siblings. `ActionChangeGuard` rejects stale actions if files change while an approval prompt is open. SQLite contexts (`closing_database`) close explicitly.
- **Metadata & audio integrity:** Checks missing/questionable tags, release years, track/disc gaps, duplicate MP3/FLAC pairs, archive/do-not-play `attrib.lst` markers, excessive silence (`> 10 s` default), and `--deep` FLAC MD5 / MP3 full-decode integrity.
- **Artwork & lyrics:** Searches MusicBrainz / Cover Art Archive, Discogs, Bandcamp, and Apple Music/iTunes; saves full archive sets locally while embedding only one approved Front cover; embeds comment-filtered plain lyrics and timed karaoke.
- **Waveforms & ReplayGain baking:** Renders 60%-width terminal waveforms (80% for pre/post-bake comparisons) with 1–8 background workers (`--waveform-workers`); baking checks free space for **4× source size + 64 MiB** and exclusive read/write access before re-encoding.

## Safety checks

- Windows file locks block concurrent modifying audits of the same resolved root and overlapping parent/child roots. Windows releases locks when their owner exits or crashes.
- Before baking, check room for four source-sized copies plus 64 MiB and probe exclusive read/write access. Recheck before replacement. This is a best-effort preflight, not a guarantee against another program locking the file or consuming space afterward. Failure skips the file without starting its bake.
- Recovery tests verify family rename round trips for audio, lyric sidecars, backup suffixes, playlists, waveform approvals, and before/after caches. Injected mid-rename failure verifies rollback. No music-library files are used.
- SQLite contexts now close explicitly, preventing persistent database-file locks.
- Resume remains optional. Recovery journal inspection: `audit_music_batch ROOT --show-batch-journal --no-pager`. Recycle Bin restoration and recovery from interrupted operations remain manual; this is not automatic undo.

Run the focused suite from this directory with:

```
py -3 -B -m unittest discover -s archive/tests -p "test_*.py"
```

Tests leave new safety-test scratch directories in TEMP for inspection.

## Layout

- Root: active `audit_music_batch.py`, `README.md`, and `AGENTS.md` only.
- `runtime/`: project-local Python packages; downloaded helper scripts go in `runtime/downloads/`. Offline converter snapshots stay in `runtime/frozen/`.
- `--wipe-packages` recycles managed package installs and re-downloadable helper scripts, then exits. Frozen converters, unknown files, system packages and music are not reset.
- `archive/tests/` and `archive/tools/`: regression tests and historical launcher source; not needed for normal audits.
- `archive/releases/`: named version snapshots, including the historical v163 runtime.
- `archive/backups/`: after making and verifying required sibling backups of project files, move them here, preserving collisions. This does not relocate backups of music files.

Keep future tests, snapshots, and support files in these subfolders rather than adding them to the root. The external BAT launcher remains in C:\BAT and does not change the caller's working directory.

## Command-line flags reference (`v229`)

| Flag | Default | Description & Example |
|---|---|---|
| `[foldername]` | Menu / help | Target folder to audit (`C:\BAT\audit_music_batch.bat .`) |
| `--interactive` / `--no-interactive` | `Yes` | Prompt for supported actions, or run strictly read-only (`--no-interactive`) |
| `--preview-ALL-changes-first` | `No` | Show full proposed-change report before action prompts (`--preview-ALL-changes-first`) |
| `--write-reports` | `No` | Write JSON, Markdown, and text reports (`--write-reports`) |
| `--output-dir FOLDER` | Target folder | Write reports to another folder (`--write-reports --output-dir C:\logs\audits`) |
| `--format text\|json\|markdown` | `text` | Choose report output format (`--format json`) |
| `--max-examples NUMBER` | `80` | Max findings per section; `0` prints all (`--max-examples 0`) |
| `--include-archives` | `No` | Include archived/deprecated audio in active tag checks (`--include-archives`) |
| `--embed-lyrics` / `--no-embed-lyrics` | `Yes` | Enable or suppress comment-filtered plain-lyrics and timed-karaoke embedding (`--no-embed-lyrics`) |
| `--refresh-embedded-lyrics` | `No` | Force-refresh plain lyrics and timed karaoke from validated sidecars (`--refresh-embedded-lyrics`) |
| `--bake AUDIO_FILE` | `No` | Force ReplayGain baking for one MP3/FLAC (`--bake track.flac`) |
| `--find-cover` / `--no-find-cover` | `No` | Enable or suppress missing-cover lookup (`--find-cover`) |
| `--check-silence` / `--no-silence-check` | `Yes` | Enable or suppress excessive-silence analysis (`--no-silence-check`) |
| `--deep` | `No` | Fully decode active MP3/FLAC, verify FLAC MD5, and check channels/clipping (`--deep`) |
| `--silence-threshold SECONDS` | `10` | Flag silence strictly longer than N seconds (`--silence-threshold 15`) |
| `--review-waveforms` / `--no-review-waveforms` | `No` | Run waveform review directly or suppress the end-of-audit offer (`--review-waveforms`) |
| `--waveform-workers NUMBER` | `8` | Set `1–8` pre-render workers for waveform previews (`--waveform-workers 4`) |
| `--calibrate-waveform-terminal [AUDIO_OR_WAVEFORM]` | `No` | Calibrate Chafa vs. built-in Sixel against one waveform (`--calibrate-waveform-terminal .`) |
| `--configure-defaults` / `--show-defaults` | `No` | Change persistent automatic defaults or display effective values (`--show-defaults`) |
| `--no-color` | `No` | Disable ANSI styling (`--no-color`) |
| `--no-pager` | `No` | Disable More-style paging (`--no-pager`) |
| `--wipe-packages` | `No` | Recycle local `runtime/` packages and downloaded helpers (`--wipe-packages`) |
| `--show-batch-journal` | `No` | Show recorded recovery paths without modifying music (`--show-batch-journal --no-pager`) |
| `--unit-tests` | `No` | Run legacy disposable generated-audio tests (`--unit-tests`) |
| `-h`, `--help` | — | Show help screen (`--help`) |

## Release history (newest first)

## v165 — safer batches, explicit retries, backup review

- Windows file-range locks now cover overlapping parent/child audit roots; siblings can run independently. Locks are coordinated under this user's TEMP directory and released by Windows on process exit.
- Interactive actions detect changed/deleted source files and folder changes while a proposal is displayed. Stale actions are rejected and can be retried after a fresh audit and approval. This is best-effort protection, not an atomic lock against unrelated programs.
- Folder-level Yes/No, missing-album skips, and selected genres survive an explicitly resumed batch. Starting fresh does not inherit them.
- Failed actions, ReplayGain bakes, and waveform reviews offer an optional failure-only retry. Successful work is not replayed. Each retry gets fresh checks; no automatic retry loop.
- At the end of interactive runs, backup count and storage usage are shown. Optional cleanup requires a preview and separate confirmation, rechecks the listed backups, and uses the Recycle Bin only. Unresolved failures suppress cleanup to preserve recovery copies.
- New isolated tests cover hierarchical locking, stale proposals, resumed decisions, retries, cleanup confirmation, and multichannel FLAC plus malformed metadata under long Unicode paths. Existing interruption tests remain in the recovery suite.

Validation: the external suite passes. The legacy inline `--unit-tests` suite has 23 pre-existing failures also reproduced in the unchanged v164 snapshot; it is not a clean release gate. Run it with `py -3 -X utf8 -B audit_music_batch.py --unit-tests --no-pager` when output is redirected on Windows.

## v164 — single active Python file

The audit-specific runtime is now included in `audit_music_batch.py`; no separate runtime module is needed. The safety behavior below is unchanged.

## Launchers

- **Global launcher:** `C:\BAT\audit_music_batch.bat` — preserves caller working directory, invokes `py -3 -B "%~dp0audit_music_batch\audit_music_batch.py" %*`, and propagates exit codes.
- **Direct invocation:** `py -3 -B C:\BAT\audit_music_batch\audit_music_batch.py [foldername] [flags]`.

## Troubleshooting

- **Stale proposal / external file change rejected:** `ActionChangeGuard` detected that an audio file or folder changed while an approval prompt was open. Let the fresh re-audit pass run (up to 5 bounded passes) and approve the updated proposal.
- **Overlapping root locks:** Windows file-range locks under `%TEMP%` block concurrent modifying audits on parent/child trees; wait for the active audit to exit or run `--no-interactive` / `--show-batch-journal --no-pager`.
- **Incomplete root rename deferred:** Renaming the audited root waits until scanning finishes or the shell changes directory so Windows releases the directory handle.
- **Waveform or Sixel preview misaligned:** Run `C:\BAT\audit_music_batch.bat --calibrate-waveform-terminal .` or pass `--no-color` / `--no-pager`.
- **`--find-cover` `album_art_downloader.py` lookup:** `downloader_release_candidate()` looks for `C:\BAT\album_art_downloader.py`, whereas the canonical downloader lives at `C:\util2\album_art_downloader\album_art_downloader.py`. Run `C:\util2\album_art_downloader\album-art-downloader.bat` directly first if needed.
- **Resetting managed local packages:** Run `C:\BAT\audit_music_batch.bat --wipe-packages` to recycle `runtime/` package installs and downloaded helpers while keeping `runtime/frozen/`, system Python, and music intact.
- **Running external tests:** Run `py -3 -B -m unittest discover -s archive/tests -p "test_*.py"` **from `C:\BAT\audit_music_batch`** so `audit_music_batch` is on `sys.path` (note: legacy inline `--unit-tests` has pre-existing failures).

## Credits and attribution

- **Metadata & artwork sources:** MusicBrainz / Cover Art Archive, Discogs, Bandcamp, Apple Music / iTunes.
- **Shared utilities & rendering:** `clairecjs_utils.claire_progressbar`, Chafa / Sixel terminal rendering, LAME / FLAC / FFmpeg tooling, and `play_audio_file.py`.
