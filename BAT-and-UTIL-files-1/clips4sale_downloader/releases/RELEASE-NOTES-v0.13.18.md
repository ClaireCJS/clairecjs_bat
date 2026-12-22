# v0.13.18

- Show FetLife relocation as a verified move (copy, verify, recycle original).
- Offer an interactive, verified move of history-tracked Clips4Sale media into
  per-studio `Studio Name@clips4sale` folders beneath the preview root.
- Before `--later` queues a job, check completed Clips4Sale run history and
  saved files under preview, studio, DONE, and _DONE folders; warn about
  existing FetLife account history. A rescan remains selectable.

Existing files are never overwritten. Relocation is optional and only tracked
Clips4Sale media whose studio identity is known from history is offered.
