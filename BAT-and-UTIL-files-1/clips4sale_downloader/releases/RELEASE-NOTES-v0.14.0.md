# v0.14.0

- Add Twitter/X profile, media timeline, and individual post URLs. Profile
  scans select photos and videos; `/photos`, `/videos`, `/photo/1`, and
  `/video/1` URLs select one type.
- Save verified visible media under `%PRN%\accounts\<handle>@twitter`, using
  a reusable, separate browser login profile.
- Record item IDs and verified file hashes in portable private history, and
  record the job's caught-up date in the portable SQLite run database.
- Resume completed account scans at the saved post boundary, regardless of
  whether previously downloaded files remain in the accounts directory.
- Include X jobs in `--later`, `--jobs`, and T in the resume menu.
- Apply the same file-independent caught-up behavior to completed FetLife
  items and Clips4Sale studio/category scans.

Twitter/X browser discovery has offline tests. The user must sign in to X in
the new browser profile to run an authenticated download.
