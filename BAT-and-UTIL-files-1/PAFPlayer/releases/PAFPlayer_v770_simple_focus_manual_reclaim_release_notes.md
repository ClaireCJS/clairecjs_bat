# PAFPlayer V770 — manual reclaim of preview audio focus

## What changed

- Explicit Space or Play on a paused main player now asks each active `--simple` preview holding a focus lease to pause and release its lease.
- Preview clients yield on their own audio thread, then release their claims on other players. The main player resumes only after those leases clear.
- Exited preview processes with stale leases are retired from the live lease set.
- Trace events record successful and failed manual focus reclaim attempts. If a live preview does not acknowledge, the player keeps the paused state and displays a retry message.

## Validation

Static Python syntax and embedded-module/release parity were checked. No multi-process Windows audio session was available for a live reproduction.
