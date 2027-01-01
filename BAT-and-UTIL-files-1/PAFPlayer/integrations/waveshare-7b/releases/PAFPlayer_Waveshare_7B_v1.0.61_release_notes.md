# Waveshare 7B firmware v1.0.61

The Settings screen now has **Ask PAFPlayer to update**, which requests the configured PAFPlayer fleet service to update this display using the current app-only image and existing SHA-256 verification.

If a swarm leader stops answering four status polls, the display falls back to its configured PAFPlayer host and LAN discovery. It retries the ignored leader after a 30-second cooldown.

This is an app-only update for existing installations. Wi-Fi, PC address, orientation, colors, and clock preferences remain in NVS.

App-only image: `PAFPlayer_Waveshare_7B_v1.0.61_app.bin` (1687696 bytes). SHA-256: `d710e2a2d0d816745351cfa8612fd85a404e2d005a3c69c290b66bc5c2eddf2b`.
