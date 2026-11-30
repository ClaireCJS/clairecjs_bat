# PAFPlayer V606 installed guide

Run `python PAFPlayer.py --readiness-check` to see every prerequisite. For a tray-only computer, add `--tray-only` to that check.

Run `python PAFPlayer.py --help` for all playback options and controls. Use `python PAFPlayer.py --tray-only HOST:PORT` for a remote household tray.

Web Configuration is available at the address printed when the player starts. The single-file player bundles its feature modules. Start with pafplayer.bat to use the app-private runtime when installed; FFmpeg and optional Windows integrations may need separate setup.

Disposable playback caches live under the system temp folder. PAFPlayer moves an older runtime/cache directory automatically.

Your playlists and saved settings are not copied or replaced by first-run setup. An existing PAFPlayer folder is preserved; each new installation gets its own folder.
