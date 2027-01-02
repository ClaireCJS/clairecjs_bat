# v0.14.3

- Journal filename repairs and recover interrupted renames after verifying file
  contents. Preview and review proposed repairs before applying them.
- Add `--backup` and `--restore-backup`; SQLite files are snapshotted through
  SQLite, and restore assigns numbered names to collisions.
- Show time since the last activity update and save account job summaries with
  failure reasons under private reports.
- Extend the downloader-owned browser focus guard during startup, including
  redirected-output launches. Headless browser launches do not run the guard.
- Improve X post URL handling and track completed photo/video passes for top-off.

Live X limitation: the image-saving function downloaded an observed image from
the user's signed-in browser, but the separate headless downloader profile
could not load the X post in this environment; video and full top-off are not
verified against the live site.
