# PAFPlayer V843: Waveshare recovery and update request

- Recover from an unresponsive swarm leader by trying the configured PAFPlayer host, resuming LAN discovery, and retrying the ignored peer after a 30-second cooldown.
- Add **Ask PAFPlayer to update** to the Waveshare display settings. The request is limited to the calling display's private LAN IP and uses PAFPlayer's existing fleet service, release selection, and digest-checked OTA transfer.
- Existing fleet controls remain available in Web Config → Waveshare Frame.

The display shows that a request was queued. Successful firmware transfer reboots into the new app; a failed transfer keeps the current app partition.
