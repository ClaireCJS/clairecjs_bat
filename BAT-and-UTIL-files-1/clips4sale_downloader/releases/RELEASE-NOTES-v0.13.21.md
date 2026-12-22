# v0.13.21

- Add `--jobs`: read-only count of distinct pending/resumable jobs, broken down
  by Clips4Sale/FetLife scope type and job status.
- Ask Y/N before printing a newest-first compact list with one job per line.
- Report how many older duplicate history entries were hidden by scope
  deduplication. No history records are removed.
- This option skips startup relocation, browser maintenance, and downloads.
