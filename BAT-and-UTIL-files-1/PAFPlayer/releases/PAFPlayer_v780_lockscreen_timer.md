# PAFPlayer V780

November 28, 2026

The bundled Windows Lock Screen companion is **V532** (package version
**532.0.0.0**). It advances elapsed time from the latest fractional playback
sample while a loopback request is pending. A new sample takes over when the
player pauses, seeks, changes speed, or changes tracks. The publisher configures
Windows to use a single current tile.

The signed package uses the same Recovery app identity and PAFPlayerLocal
certificate. To activate both parts on another computer, run
`pafplayer --install-lockscreen` and restart that computer’s player or tray
client. Each companion reads its local clock and uses the existing remote
playback change events.

[Signed V532 package](../lockscreen/dist/v532/PAFPlayerLockScreen_v532_x64.msix)
· [Player documentation](../docs/README.md)
