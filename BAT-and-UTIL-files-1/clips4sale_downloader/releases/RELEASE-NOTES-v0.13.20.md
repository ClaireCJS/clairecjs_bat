# v0.13.20

- Load all incomplete and queued job rows before deduplicating by scope.
- Display the resume menu in pages of 25, with N/B navigation and G page jump.
- A/F/C bulk selections cover all pages.
- Treat a plain numeric entry as one job index (`123` means job 123);
  comma/space lists or `S123` select jobs 1, 2, and 3.
- Preserve selected order in lists and ranges.

`--later` was already recording jobs in history. The previous menu queried
only the newest 25 history rows, so older queued jobs were hidden.
