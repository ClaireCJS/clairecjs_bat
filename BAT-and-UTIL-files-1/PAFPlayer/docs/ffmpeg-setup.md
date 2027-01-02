# Private FFmpeg setup & self-bootstrapping (V577 / V847)

PAFPlayer uses FFplay for audio playback and FFmpeg/FFprobe for decoding,
visualization, metadata, and speaker tests.

## Automatic first-run self-bootstrap (V847)

When PAFPlayer starts interactively and notices that `ffmpeg.exe` or
`ffplay.exe` is missing from both private storage and `PATH`, it asks whether
you want PAFPlayer to install a verified **LGPL-2.1+ shared** Windows x64
FFmpeg build automatically into private storage (`runtime/support/ffmpeg/`),
with no changes to system `PATH`:

1. Fetches BtbN's official `FFmpeg-Builds` `latest/checksums.sha256` manifest
   over HTTPS.
2. Selects the highest stable `win64-lgpl-shared` archive (never GPL or
   nonfree builds).
3. Streams the ZIP download with progress reporting, verifies its complete
   SHA-256 digest against the manifest, rejects unsafe archive paths/symlinks,
   and extracts into `runtime/support/ffmpeg/<sha256>/`.
4. Verifies `ffmpeg.exe -version` and `ffplay.exe -version`, then continues
   normal playback immediately.

You can also run the same guided LGPL installer explicitly anytime:

```powershell
python PAFPlayer.py --setup-ffmpeg
```

## Custom archive mode (V577)

To install a specific Windows FFmpeg ZIP of your own choosing, pass its HTTPS
URL and expected SHA-256 digest explicitly:

```powershell
python PAFPlayer.py --setup-ffmpeg HTTPS-ZIP-URL EXPECTED-SHA256
```

PAFPlayer shows the source host, expected hash, and private destination and
waits for you to type `YES`. It hashes the complete ZIP, rejects any mismatch
or unsafe archive path, extracts into `runtime/support/ffmpeg/<sha256>/`
(while still reading legacy `%LOCALAPPDATA%\PAFPlayer\support\ffmpeg` installs),
and verifies `ffmpeg.exe` and `ffplay.exe`. Existing builds remain intact; the
newest valid private build is preferred without changing system `PATH`. Failed
staging files are sent to the Recycle Bin.

## License and redistribution notes

PAFPlayer invokes `ffmpeg.exe`, `ffplay.exe`, and `ffprobe.exe` strictly as
external subprocesses and does **not** bundle FFmpeg binaries inside PAFPlayer
distributions. Its self-bootstrapper downloads an **LGPL-2.1+ shared** build
(`BtbN/FFmpeg-Builds` `win64-lgpl-shared`, compiled without `--enable-gpl`,
`--enable-version3`, or `--enable-nonfree`) only after user consent.

- If a future commercial installer ever chooses to bundle FFmpeg binaries
  directly, bundle an **LGPL-2.1+ shared** build with LGPL license text,
  copyright notices, replaceable DLLs/exes, and corresponding source link.
- Never redistribute `--enable-nonfree` FFmpeg builds.

See `THIRD-PARTY-NOTICES.md` for complete compliance details.
