# Waveshare v1.0.35 / v1.0.36 validation — December 27, 2026

- Connected board: COM5, MAC 28:84:85:ae:aa:8c, Wi-Fi 192.168.87.100.
- The saved v1.0.35 peer-update test passed: temporary newer-touch leader, live status relay, verified app transfer, reboot, Wi-Fi reconnect and exact firmware response.
- v1.0.35 initially appeared aligned, but the user subsequently reported wrapping again. That build did not resolve the long-running alignment problem.
- Final installed firmware: v1.0.36. RGB setup runs on CPU1 alongside rendering, while Wi-Fi initialization remains on CPU0. Driver recovery responds to missed transfers rather than resetting DMA unconditionally every frame. Pixel clock remains 20 MHz.
- Final app SHA-256: `5535019E8E55840E51874E8B3D40D5908F44E18384B7AA3334126545BB912BC1`.
- The final image was installed using the live fleet **Force code update** action. Serial output confirmed verification, restart, v1.0.36 startup, Wi-Fi reconnect, full timeline retention and artwork restoration.
- The complete running image was downloaded from the screen's `/firmware` route and matched the final app SHA-256 exactly. Earlier readback attempts truncated; the final firmware increases send/receive timeouts to 15 seconds.
- Reboot was tested through the fleet action API on this same board, with restart and reconnect observed.
- The NVS partition at 0x9000, length 0x6000, was read before the first USB flash and after the final v1.0.36 installation. The files are byte-identical. SHA-256: `121A4F42415CDE33FDD4814A4FF763AAE277C416275C8211F6A3E13D78C20CED`.
- Captured warm lyric preparation generally took 2–9 ms; cold startup includes font/glyph preparation and takes longer. Cue-switch scheduling still occasionally reached 52 ms in the captured playback window. These measurements are relative to the supplied playback clock, not an acoustic synchronization measurement.
- Host tests passed: 200-cue retention, late cue access, backward seek, track isolation, stale status sample extrapolation, pause and local advancement. Five-node election, last-touch handoff, stale announcements and leader expiry passed.
- Four focused fleet tests passed, covering exact digest forwarding, reboot body, unknown target rejection, token checks, cross-origin rejection, Host validation and firmware download access. Browser JavaScript syntax, V833 Python syntax, embedded-module parity and release-copy parity passed.
- Only one physical Waveshare was available. Long-running physical alignment of v1.0.36 remains unconfirmed; framebuffer readback cannot reveal scanout displacement. A user confirmation request is pending.
- PAFPlayer's existing V832 process was kept running. The current playback snapshot was paused at the last check; testing did not change its transport state. V833 is prepared in the workspace, with the fleet link in web configuration. It has not replaced the running process.
- Fleet controls remain available at http://127.0.0.1:36662/screens through the companion service. Its source is `src/PAFPlayer_waveshare_fleet.py`.
- No files under C:\BAT were changed by this work.

Relevant logs: `waveshare-v36-timing-20261227.txt`, `waveshare-v36-isolated-display-update-20261227.txt`, `waveshare-v36-transfer-fix-update-20261227.txt`, and `waveshare-v36-verified-boot-20261227.txt` in this directory. Earlier unsuccessful test candidates and replacement backups were preserved in the integration's archive.
