# PAFPlayer V847 Release Notes — Interactive LGPL FFmpeg Self-Bootstrapping

**Date:** January 2, 2027
**Version:** `V847`
**Active runnable:** `C:\UTIL\PAFPlayer\PAFPlayer.py`
**Versioned release copy:** `C:\UTIL\PAFPlayer\releases\PAFPlayer_v847_ffmpeg_self_bootstrap.py`

## Summary of Changes

- **Self-bootstrapping FFmpeg startup check (`PAFPlayer.py` + `src/PAFPlayer_ffmpeg_setup.py`):**
  - On interactive startup, if `ffmpeg.exe` or `ffplay.exe` is missing from both private storage (`runtime/support/ffmpeg/`) and `PATH`, PAFPlayer prompts the user (`Install FFmpeg automatically now? [Y/n]: `).
  - On approval, PAFPlayer fetches BtbN's official `FFmpeg-Builds` `latest/checksums.sha256` manifest over HTTPS (using `certifi` when available), selects the highest stable Windows x64 **LGPL-2.1+ shared** ZIP (explicitly excluding GPL/nonfree builds), downloads with MB progress reporting, verifies the full SHA-256 digest and ZIP path safety, extracts into `runtime/support/ffmpeg/<sha256>/` without changing system `PATH`, verifies `ffmpeg.exe -version` and `ffplay.exe -version`, and continues playback.
  - Non-interactive sessions, `--tray-only`, `--readiness-check`, and test isolation never prompt or download.
- **Zero-argument CLI support:**
  - `PAFPlayer --setup-ffmpeg` (no arguments) launches the guided LGPL auto-installer directly; `PAFPlayer --setup-ffmpeg HTTPS-ZIP-URL EXPECTED-SHA256` continues to support custom archives.
- **Tests & Docs:**
  - Expanded `tests/test_v577_ffmpeg_setup.py` with offline unit tests for LGPL checksum selection (rejecting GPL builds), decline/non-interactive guards, full self-bootstrap installation, and zero-arg CLI dispatch.
  - Synced `src/PAFPlayer_ffmpeg_setup.py` into `PAFPlayer.py`, updated `docs/ffmpeg-setup.md`, `THIRD-PARTY-NOTICES.md`, and `docs/PAFPlayer_changelog.md`.
