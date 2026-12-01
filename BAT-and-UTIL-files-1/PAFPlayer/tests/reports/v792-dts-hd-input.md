# V792 DTS-HD input verification

- Four input tests passed: direct uppercase `.DTSHD` and `.dts` paths, folder
  resolution, playlist loading/handoff, and continued rejection of missing or
  unsupported files.
- Five existing RAM-source/media-drop checks and seven playlist-window/tag-editor
  checks passed, for 16 tests total. A pre-existing mismatch in the embedded
  playlist-window module was synchronized from its unchanged editable source.
- The reported file exists and FFprobe identifies DTS-HD MA, 48 kHz, eight
  channels with layout `FL+FR+FC+LFE+SL+SR+TFL+TFR`, and duration 17.973333 seconds.
- Silent two-second FFmpeg decode returned exit code 0 for both file input and
  PAFPlayer's RAM-backed loopback source. No audio output device was used.
- Active and versioned launchers report V792; the release copy matches the active
  runnable. All embedded modules compile and match editable sources.
- The V791 live-SRT changes were preserved. Completed V792 fixtures were archived;
  unrelated test-run folders were left in place. No files under C:\BAT changed.
