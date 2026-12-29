# PAFPlayer V833 — Waveshare fleet controls

The web configuration's Waveshare section links to screen management. Open it on the player PC to discover screens, see their firmware version and leader role, reboot one screen, or force the selected app-only firmware update. Actions require a per-session token and same-origin requests. Device command routes accept the configured PAFPlayer PC and reject browser-origin requests.

The management service listens on port 36662 and serves only the chosen app image to known fleet addresses. Screens retain their settings. Firmware v1.0.36 adds the device routes. Existing current/next payload sharing and last-touched election are retained.

For an already-running older player, run `src/PAFPlayer_waveshare_fleet.py --image integrations/waveshare-7b/releases/PAFPlayer_Waveshare_7B_v1.0.36_app.bin --version 1.0.36 --pc-ip <PC Wi-Fi IP> --screen <screen IP>` with the project's Python runtime. Open http://127.0.0.1:36662/screens. This leaves playback untouched. V833 starts the same service on demand from /screens; it selects the highest packaged firmware version.

Validation: focused fleet tests cover exact update digest forwarding, reboot payload, unknown-target rejection, local UI, token checks, cross-origin rejection and firmware download access. Live device results are recorded separately in tests/reports.
