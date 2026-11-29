# Local lock-screen timer diagnosis — November 28, 2026

The user reports that the elapsed song time next to the artist/title on the
local Windows lock screen updates only every 3–8 seconds. They report that it
worked roughly 25–50 PAFPlayer releases earlier.

## Observations

- The local PAFPlayer V779 lock-screen endpoint returned a new whole-second
  position each second during a direct sample while music was playing.
- The local controller reported its publisher running and native companion
  version `531.0.0.0` installed. A loopback connection belonged to the publisher.
- Windows PushNotification-Platform event 3053 recorded delivery of PAFPlayer
  tile notifications at one-second intervals during most of the observed
  18:16:40–18:16:57 lock/unlock interval. Delivery to the notification platform
  does not itself demonstrate what the lock-screen renderer painted.
- V748 introduced companion V531 and changed the older behavior of refreshing
  the badge with every changed text tile. To compare, 40 activations of the
  installed companion's `--verify` mode published both badge and text while
  music was playing. The generated reports show a progressing counter and
  successful publication; the user reported that the visible timer still
  skipped. The comparison reports are under
  `tests/runs/lockscreen-playing-comparison-e89cd5d866a9483c8e9bcd620be95ea1/`.
  This observation does not support restoring the old paired update alone as a
  fix.
- A 90-second bounded ETW observation was captured at
  `tests/reports/lock-renderer-20261128183043-baecaa.etl` with companion JSONL,
  decoded XML, and summary files. Its JSONL reports `saw_lock: false`, so it
  cannot establish how the lock-screen renderer behaved while locked.

## Next diagnostic

Run the project's bounded lock-screen renderer observer for a user-observed
lock/unlock cycle while music is playing, then correlate the lock-screen content
provider's detailed-status events with notification arrivals and the user's
visible timer. The archived observer is
`lockscreen/archive/legacy-tools/observe_lock_renderer.py`; its historical
`ROOT` must be pointed at the PAFPlayer project when run from that location.
The user performs the lock and unlock; the observer does not do so.

No PAFPlayer code or installed companion was replaced during this investigation.
The comparison used the companion's existing verification mode, which submits
notifications and ensures its background registration. No application release
was created.
