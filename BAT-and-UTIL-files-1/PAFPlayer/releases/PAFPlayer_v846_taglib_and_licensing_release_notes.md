# PAFPlayer V846 Release Notes — TagLib 2.3.2 Migration & Licensing Prep

**Date:** January 2, 2027
**Version:** `V846`
**Active runnable:** `C:\UTIL\PAFPlayer\PAFPlayer.py`
**Versioned release copy:** `C:\UTIL\PAFPlayer\releases\PAFPlayer_v846_taglib_and_licensing.py`

## Summary of Changes

1. **Complete replacement of `mutagen` (GPL-2.0-or-later) with TagLib 2.3.2 (`tag_c.dll`)**
   - Built pinned `runtime/support/taglib/tag_c.dll` (`win_amd64`, static TagLib 2.3.2 core built with `-DWITH_MOD=OFF` elected under MPL-1.1 + static `zlib 1.4` + static `/MT` CRT; depends only on `KERNEL32.dll`).
   - Added reproducible builder `tools/build_taglib_dll.py` and minimal MPL-1.1 C++ extension `tools/taglib_ext/paf_taglib_ext.cpp` / `.h` (with graceful degradation to stock upstream `tag_c.dll` symbols for full LGPL-2.1 replaceability).
   - Added thread-safe `ctypes` wrapper `src/PAFPlayer_taglib.py` (embedded into `PAFPlayer.py` via `tools/sync_embedded_modules.py`) using `taglib_file_new_wchar` for full Windows Unicode/emoji filename support, `taglib_property_*` for tags (preserving full ISO dates such as `2026-12-31`), and `taglib_complex_property_*` for embedded cover art across MP3, FLAC, MP4/M4A, Ogg Vorbis, Ogg Opus, and Ogg FLAC.
   - Migrated `src/PAFPlayer_playlist_window.py` and all 7 additional Mutagen call sites in `PAFPlayer.py` (`playlist_window_last_played`, `_taglib_replaygain_tags`, `_taglib_duration_seconds`, `complete_audio_tag_rows`, `read_embedded_lyrics_tags` / `write_embedded_lyrics_tags`, `_extract_tagged_embedded_cover_art`, readiness checks, CLI hints, and embedded self-tests).
   - Removed `mutagen==1.47.0` from `requirements-core.txt` and `tools/build_private_runtime.py`, and archived `mutagen` out of the local `runtime/Lib/site-packages/`.

2. **FFmpeg License Audit & Distribution Guidance**
   - Audited `src/PAFPlayer_ffmpeg_setup.py` and all FFmpeg/FFplay/FFprobe invocations: PAFPlayer invokes them strictly as external subprocesses and bundles no FFmpeg binaries or default URLs.
   - Documented LGPL-2.1+ vs GPL redistribution rules (recommending BtbN `win64-lgpl-shared` if a future commercial installer bundles FFmpeg) in `docs/ffmpeg-setup.md` and `THIRD-PARTY-NOTICES.md`.

3. **Explicit Licensing & Third-Party Notices**
   - Added root `LICENSE` (Proprietary / All Rights Reserved, Copyright ClaireCJS).
   - Added comprehensive root `THIRD-PARTY-NOTICES.md` covering TagLib 2.3.2 (MPL-1.1 core + replaceable LGPL-2.1 `tag_c.dll`), zlib 1.4, utfcpp, FFmpeg, CPython + pinned `requirements-core.txt` packages, Node.js/Matter.js, Waveshare firmware, optional Piper/TTS backends, and first-party `clairecjs_utils`.

4. **Verification**
   - Added `tests/test_taglib_metadata.py` with minimal silent fixtures under `tests/fixtures/taglib/` covering tag round-trips, Unicode/emoji tags & filenames, JPEG/PNG cover art, duplicate prevention, >50 MB rejection, external `cover.jpg` fallback, sibling SHA-256 backup verification, corrupt/0-byte safety, multi-threaded reads, embedded lyrics, ID3v2 frames, and ReplayGain.
   - Verified with `mutagen` completely absent from `runtime/Lib/site-packages/`, readiness check passing (`[PASS] TagLib metadata`), and zero TagLib/Mutagen regressions across `run_PAFPlayer_tests.py` (993 tests).
