# Clips4Sale preview downloader

The daily FetLife filename doctor previews proposed changes and offers Y to
run, R to review all, S to skip today, or N to postpone. It records pending
renames before moving files and repairs interrupted history updates on the next
run. P pauses the scan; while paused, N skips it.

Use `--backup` to create a verified ZIP containing config and private history
under `private\backups`. SQLite databases are copied through SQLite's backup
API; their snapshot files are retained beside the ZIP. To restore into a new
or empty installation folder, use `--restore-backup ARCHIVE --output FOLDER`.
Restore preserves existing files by adding numbered suffixes to collisions; use
an empty folder so the program finds restored files under their standard names.
Keep the backup private: it contains your download history.

Completed jobs show a summary and a report path. Scan status includes time
since the last update. The browser focus guard watches longer during startup,
including when output is redirected; headed login still requires a browser.

Version 0.14.2 smoothly estimates the bar fill between completed items using
recent item timings. The displayed count and percentage remain the actual
completed work; the estimate never completes an item ahead of the download.

Version 0.14.1 cleans repeated FetLife usernames from new filenames. Once per
day, the filename doctor scans the accounts repository and fixes recognized
older names, retaining portable download history. During that scan, press P to
pause and N while paused to skip it. The job progress label shows the account
name, V displays the version, and F1 or ? shows the available controls. The
fixed-row progress bar animates using the shared rainbow color library.

Version 0.14.1 reuses a recent verified history-database backup during normal
startup instead of copying the entire ledger every time. Maintenance actions
that modify or prune history still force a fresh backup.

## Twitter/X mode (v0.14.0)

Pass `https://x.com/<handle>` or `https://twitter.com/<handle>` to scan the
account's media timeline for both photos and videos. `/<handle>/media` does the
same. `/<handle>/photos` and `/<handle>/videos` are downloader aliases that
select one media type; individual `/status/<id>` URLs download that post's
media. A `/status/<id>/photo/1` or `/status/<id>/video/1` URL selects just
that type. Only media visible to the signed-in browser can be saved.

The first X run opens a separate reusable browser profile. Media goes to
`%PRN%\accounts\<handle>@twitter` when that accounts directory exists; if it
does not, the tool asks where the accounts repository should be. Downloads are
checked for completeness and recorded per post in
`private/history/twitter-downloads.jsonl`. The portable
`private/history/clips4sale-downloads.db` records the job's caught-up date.
On a later run, a completed account scan stops at the previously seen post
boundary and checks only new or previously failed posts. Moving or deleting
old media does not make those posts new. `--fresh` requests a full rescan.
`--later` queues X URLs, `--jobs` includes their counts, and T in the resume
menu selects all Twitter/X jobs. The pause menu's F records a caught-up date.

The same portable caught-up rule now applies to completed FetLife and
Clips4Sale scans. A completed FetLife item does not redownload solely because
its file was moved or deleted. A completed Clips4Sale listing uses its saved
clip IDs as the boundary for a new scan, even when the old files are gone.
`private/` is ignored by Git but included when `C:\BAT\dist.bat full` recursively
copies the installation. Back up that folder with the program when moving to
another machine.

An optional read-only FetLife inbox monitor is maintained separately from this
downloader. It remembers seen conversation links in AppData and reports new
items; it never sends, deletes, marks, or replies to messages.

Version 0.13.23 records completed FetLife jobs in portable
`private/history/clips4sale-downloads.db`, with a caught-up timestamp even if
media files are later moved or removed. The resume menu and `--jobs` use the
newest job record, so old `--later` entries do not resurrect completed jobs.
Equivalent FetLife vanity URLs with case, `www`, or trailing-slash differences
share caught-up visibility. `--later` reminds you about a completed job
regardless of whether its files still exist; answer Y to deliberately queue
a new scan. Earlier FetLife downloads had no completed-job marker. In the
resume menu, press M, enter their job numbers, and type YES to mark them caught
up without browsing. No media is changed by that action.

For an active job, P pauses at the next safe checkpoint and shows P=resume,
F=mark caught up, N=skip to next job, and Q=stop while leaving it resumable.
Clips4Sale jobs also offer Ctrl+R to restart. F saves a completed marker in
private history; N keeps the job resumable and advances a selected batch.

Version 0.13.22 adds `A=Always` to the "Run/requeue this job here?" prompt.
It accepts the transfer for the remaining jobs in the current selection,
including a bulk F or A selection, without prompting for each one. The choice
resets when you make another selection or start a new downloader instance.

Version 0.13.21 adds `--jobs`. It reads pending/resumable job history without
starting a browser, cleanup, or relocation. It reports the distinct job total,
counts by site/scope type and status, and asks whether to print the compact
one-line-per-job list, newest first. Answer N or press Enter for counts only.
Older duplicate entries for the same job scope are counted separately but
hidden from the list, as in the resume menu.

Version 0.13.20 shows every incomplete or queued job in the resume menu,
25 per page. N and B change pages; G jumps to a page; A, F, and C select
from the entire list. A plain number selects that job, so `123` selects job
123. Use `1,2,3` or `S123` for jobs 1, 2, and 3. The history keeps every
`--later` submission, while the resume menu shows only the newest entry for
each distinct job scope.

Version 0.13.19 puts tracked Clips4Sale media in the accounts repository:
`%PRN%\accounts\Studio Name@clips4sale` (or `%PRN1%\accounts`, then
`M:\p\accounts`). If the preferred accounts folder is missing, startup asks
where it should be and offers to create it. It also finds files that v0.13.18
already put in `clips4sale_previews\Studio Name@clips4sale` and offers to move
those to the accounts repository. Each file is verified before its recorded
path changes and its old copy goes to the Recycle Bin. Queue checks include
the accounts repository and its DONE folders.

Version 0.13.18 labels the FetLife relocation accurately: each file is copied,
hash-verified, then its original is sent to the Recycle Bin. At interactive
startup it also offers to move Clips4Sale media tracked in the history database
from a flat `clips4sale_previews` folder (or its `DONE`/`_DONE` subfolders) to
`clips4sale_previews\Studio Name@clips4sale` (corrected by v0.13.19). It updates recorded paths after
verification. `--later` checks completed Clips4Sale run history and surviving
saved media in preview/studio/DONE folders before queueing another scan; it
also warns when FetLife history already has media for that account. You can
choose to queue a rescan. Only tracked Clips4Sale files are moved automatically.

Version 0.13.17 saves FetLife downloads under `%PRN%\accounts` (or `%PRN1%`,
then `M:\p\accounts`) in per-account folders, including batch resumes. On
interactive startup it offers to move misplaced `@fetlife` media from known
preview folders. Copies are hash-verified, existing names receive suffixes,
and originals go to the Recycle Bin only after successful copying.

Version 0.13.16 adds F=FetLife and C=Clips4Sale to the resume menu. A, F,
and C ask for random, newest, oldest, highest-error-rate, or lowest-error-rate
order before reserving jobs. Unknown error rates sort last.

Version 0.13.15 also splits directly adjoining URLs at `http://` or `https://`
when multiple URLs are pasted into a `--later` command without spaces.

Version 0.13.14 accepts multiple URLs after `--later` (or any enqueue alias),
including pasted non-breaking-space separators. Duplicate scopes within the
same command are skipped; all URLs are validated before jobs are added.

Version 0.13.13 checks the account's saved FetLife images for byte-identical
duplicates at the end of a job, reports matches, and preserves all files.

Version 0.13.12 checks direct response lengths when available and occasionally
uses a longer muted video viewing interval, capped at the video's duration.

Version 0.13.11 retries HTTP 416 range failures as full downloads while preserving
the previous partial file. It also prints running job success/error/skip counts.

Version 0.13.10 waits briefly and retries the requested URL once after an
apparent login redirect, prompting only if the login page persists.

Version 0.13.9 renders activity timestamps such as `at 12:20PM` in bold gold,
independently of the surrounding saved/attempt/error line color. Plain text log
files keep the same readable timestamp without ANSI escape sequences.

Version 0.13.8 gives shared-browser preparation its own colored transient
progress bar above the normal job bar. It displays the current host and total,
the remaining eight-second reuse budget, allocation-lock waiting out of 120
seconds, and fresh-browser startup out of 60 seconds. Detailed dead/full/live/
failed-host messages still go to the console log without turning the progress
updates into scrolling output.

Version 0.13.7 fixes silent stalls at `Preparing the browser session`. Shared
browser hosts are checked newest-first; records whose owner PID is dead are
rejected immediately and sent to the Recycle Bin instead of receiving a slow
CDP connection attempt. Every live-host attempt, full host, startup race, and
failure is shown in the fixed status row and run log. Individual connections
are capped at 1.5 seconds and the complete reuse scan at 8 seconds, after which
a fresh minimized shared browser is opened. Stale host records are recycled;
their profile directories are left intact by this startup repair.

Version 0.13.6 replaces the generic progress-bar ETA with a studio/category
workload estimate. It waits for three genuinely processed clips, uses a rolling
window of up to twenty recent real clip intervals—including long downloads and
pacing pauses—and ignores instant already-complete/cache skips. Fixed-duration
waits display their exact countdown without a redundant ETA. Transfer and scan
rows keep their byte/item counts but no longer inherit the unrelated studio
timer. Forbidden-category clips now advance total progress exactly once.

Version 0.13.5 stops downloader browsers from interrupting other work. Headed
Clips4Sale and FetLife browsers are launched minimized, tab navigation no
longer calls Playwright's focus-stealing `bring_to_front()`, and retained
browser handoffs also start minimized. On Windows, a five-second focus guard
monitors each browser launch or shared-tab allocation. If—and only if—a window
using that downloader-owned browser profile takes the foreground, it is
minimized and focus is restored to the window that was active beforehand. The
guard expires quickly so deliberately selecting the browser afterward still
works normally for login or inspection.

Version 0.13.4 adds daily housekeeping for disposable concurrent browser
profiles. New profiles are linked to their durable job-history row; once that
job is complete and no downloader/browser process is using the profile, the
folder is sent to the Recycle Bin. Inactive profiles at least 21 days old are
also recycled, including unmarked profiles created by older versions. Active
PIDs, active browser `--user-data-dir` command lines, and conservatively held
Chromium locks are never touched. Cleanup never falls back to permanent
deletion. The interval, age, and enabled switch are portable config settings.

Version 0.13.3 adds quality-edition patterns found in the existing target
store: `[MOV Format]`, `[MP4 Format]`, and `Mobile Version`. These now group
with plain-title copies; the actual quality ranking chooses the better file.
Content-changing labels such as `Full Length Version`, `Non Racial Version`,
and named editions remain distinct.

Version 0.13.2 treats suffixes such as `SD Version`, `HD Version`, and
`1080p Version` as quality labels. They now group with both each other and a
plain-title higher-quality edition during listing selection and local redundant
video review; the highest quality is preferred.

Version 0.13.1 adds a compact ETA to the fixed progress row, shortens the
displayed version prefix, removes doubled spaces, and labels the total as
Studio or Category instead of the ambiguous Global label. FetLife title
delimiters now consistently use ` - ` before the actual title text.

Version 0.13.0 preserves entered requeue order (`8,4` runs 8 before 4) and
asks for one confirmed destination before starting a multi-job resume. That
folder is passed to every child job, including FetLife, so no later job waits
for an unattended folder prompt.

Version 0.12.9 distinguishes jobs added with `--enqueue` as “queued for later”
from jobs actively reserved by another downloader instance. Resuming a queued
FetLife URL now routes back into FetLife mode instead of the Clips4Sale parser.

Version 0.12.8 adds `--enqueue` and aliases `--add`, `--queue`, `--job`,
`--addjob`, and `--later`. Pass a URL to add a durable queued job without
opening the browser, for example `clips4sale_downloader.bat --later URL`.
The placeholder starts at 100% errors so it is not removed by normal pruning.

Version 0.12.7 adds editable forbidden-category tables near the top of the
downloader and FetLife mode. Sounding, farting, belching, scat, feces, urine,
pee, piss, and vomit-related labels are skipped before media is downloaded;
spit is not forbidden. FetLife picture/video tags are checked the same way.
FetLife picture pacing is now 3.2–9 seconds between items.

Version 0.12.6 formats underscore separators in FetLife titles as ` - `, so a
title such as `Pineapple_June_ Picture` becomes `Pineapple_June - Picture` in
the saved filename.

Version 0.12.5 fixes picture pages that previously saved FetLife's generic logo
under every photo name. Picture selection now uses images on the item page,
rejects the known logo, and rechecks the affected cached entries on the next
run. After a correct replacement is saved, its old logo copy is sent to the
Recycle Bin. Videos are always muted while the browser seeks and plays short
segments totaling about 4–11% of each video's measured duration, with occasional
smaller or larger totals. The wait remains visible in the progress panel.

Version 0.12.4 lets a FetLife profile URL run both media galleries. A Pictures
gallery URL downloads pictures only, then asks whether to run Videos; a Videos
gallery URL downloads videos only, then asks whether to run Pictures. The
follow-up defaults to No, and its prompt appears after the progress panel is
released. Video discovery now checks player network responses and already-loaded
page/player JSON as well as page elements. It can briefly play a video muted to
reveal its source, then pauses it, and saves direct files or
ordinary HLS/DASH streams with FFmpeg. Saved videos are checked with ffprobe.
Unavailable or protected streams remain errors. Audio support is tracked in
`docs/TODO.md`.

Version 0.12.2 accepts an individual Clips4Sale clip page URL. It opens only
that clip, saves its preview and companion media with the usual studio and
primary-category filename, and gives the clip its own resume/history scope.
It does not scan the studio listing. For example:

```text
C:\BAT\clips4sale_downloader.bat https://www.clips4sale.com/studio/123456/789012/clip-title
```

FetLife vanity profile URLs such as `https://fetlife.com/Pineapple_June` also
work: the browser opens that profile, then its pictures and videos galleries.
Vanity gallery and individual item URLs are accepted as well.

Version 0.12.3 removes the member-ID prerequisite for vanity profiles. The
downloader now uses the supplied username to open its pictures and videos
galleries and accepts item links under that username. A numeric member ID is
used only if the gallery itself exposes one. An empty scan is reported as an
error instead of silently claiming a completed download.

## FetLife account mode (v0.12.0)

Version 0.12.1 also accepts an individual video link such as
`https://fetlife.com/users/123456/videos/789012`. It downloads only that video,
skipping both gallery scans. An individual picture link similarly selects only
that picture. The same destination confirmation, filename rules, and verified
history still apply.

Pass an HTTPS member profile to download both pictures and videos visible to
your logged-in account. A pictures or videos gallery URL selects just that
gallery, followed by an optional prompt for the other:

```text
C:\BAT\clips4sale_downloader.bat https://fetlife.com/users/123456/pictures
```

The first run opens a dedicated, reusable FetLife browser profile under
`%APPDATA%\Clips4SaleDownloader\fetlife-browser-profile`. Log in there once if
prompted. This does not attach to or close an unrelated existing browser.
Only media accessible in that session is included. The downloader scrolls each
gallery to a stable bottom, visits items in shuffled batches with up to 15
successive Next links. It spaces picture visits by 1.2–4 seconds and video
visits by 1.2–4 seconds, with occasional extra 1–5 second pauses. The waits
have a visible countdown. It stops on a rate-limit response. The browser also
seeks through each successfully downloaded video and plays a muted random share
of its duration, usually 4–11%.

When `PRN1\accounts` exists, its `username@fetlife` subfolder is the first
destination choice. Otherwise `M:\p\accounts\username@fetlife` is first when
`M:\p\accounts` exists. Both existing roots are offered, followed by a current
folder choice and an option to enter another path. You must confirm a numbered
choice. Saved names use `username@fetlife_YYYYMMDDHHMM_id_title.ext` for
pictures and `username@fetlife_video_YYYYMMDDHHMM_id_title.ext` for videos.
The page's posted time is used when available; otherwise the save time is used.
Extensions follow the actual media response. Separate rainbow progress bars
track pictures and videos. An append-only, portable ledger at
`private\history\fetlife-downloads.jsonl` records each verified item and lets
interrupted runs skip intact downloads. FetLife mode saves direct images and
videos exposed by the page and ordinary HLS/DASH video streams. FFmpeg and
ffprobe are required for streamed videos. Inaccessible or protected sources are
reported as errors.

`--max-clips N` limits the number of items per gallery for a small trial run.
`--profile-dir` selects an alternate reusable browser profile for a separate
FetLife login. The FetLife mode uses `--output` as another destination choice.

Version 0.11.6 automatically runs the redundant-video quality review after the
entire selected download queue finishes, before returning to the command line.
Each destination actually used by a completed job is scanned once, even when
several jobs share that folder. Single-job runs and jobs completed with errors
also receive the review. Dry runs and paused/cancelled jobs do not schedule it.
The existing grouped Y/N confirmation remains: **Enter means Yes**, N keeps
the proposed lower-quality files, and X stops the current folder's review.
No second destination-selection prompt is needed. The manual
`--kill-redundant-videos` command is still available.

Version 0.11.5 presents all eligible lower-quality files in one edition group
with one confirmation. Measurements appear in aligned columns before each
title. Groups have blank-line spacing, and recycled titles are red with ANSI
strikethrough (terminal support permitting).

Version 0.11.4 adds shared rainbow scanning/verification bars to local quality
review. Colored studio/category headers replace full paths; titles retain
categories only when they differ, and changed filename tokens are bold.
Long review lines are shortened to terminal width. The colored confirmation
prompt now defaults to **Yes on Enter**; N preserves the file and X stops.

Version 0.11.3 adds local quality-edition review:
`clips4sale_downloader.bat --kill-redundant-videos --output "T:\new\p\clips4sale_previews"`.
The folder is confirmed using the normal destination menu, then scanned recursively.
Studio/title filenames with different resolution labels are proposed as candidates.
Each removal needs explicit Y confirmation, and uses the Recycle Bin. Durations,
dimensions and aspect ratios are checked; different durations or crops are preserved.
Matching portable history records are redirected to the verified retained file.
Part/Full and language distinctions remain separate. Companion animation files
are excluded from this command. Filenames without a recognized resolution or
the `Studio - Category - Title` structure are left alone.

Version 0.11.0 keeps its version visible in the global progress row. Closed
browser errors during clip inspection reopen the browser and retry that clip
(up to two recoveries per clip), instead of marking the rest of the queue failed.

Headed runs now share downloader-owned browser windows by default. Each job
gets its own tab, including concurrent jobs from other downloader instances.
Allocation is serialized across processes; when all hosts have ten tabs, a new
host is opened. Finishing a job closes its assigned tab. Use
`--no-shared-browser` for a separate browser session. Existing ordinary browser
windows are not enrolled in this pool. The first pooled browser copies the
saved login; subsequent jobs reuse its cookies.

The resume menu accepts `P` to prune finished jobs with errors below an editable
percentage (default 5%). Each job requires Y/N; R approves the remaining jobs,
and X stops pruning. Pruned jobs disappear from resume choices while their
original history and download records remain recoverable. Interrupted and live
jobs are not treated as completed by this operation.

The Clips4Sale preview downloader scrolls a studio/category listing to the end,
selects the best-quality edition of repeated titles, visits the selected clip
pages, and saves their public preview videos, animations, and still images.

## Installed location and launcher

The runnable copy is installed at:

```text
C:\BAT\clips4sale_downloader\
```

Launch it without adding anything to `PATH` using:

```text
C:\BAT\clips4sale_downloader.bat
```

The launcher passes the listing URL and every option through to the installed
application. It uses the bundled environment when present, then the configured
system Python fallback.

Both supported launch names use the same installed application and behavior.

The canonical project root stays intentionally small:

```text
C:\BAT\clips4sale_downloader\
|-- installed downloader entry point
|-- README.md
|-- config\             portable, user-editable settings
|-- compatibility.deprecated\    older Python entry-point name
|-- development\      site-inspection helpers
|-- private\history\  portable private ledger, hashes, reports, and backups
|-- releases\         replacement backups and prior builds
`-- tests\            offline tests and verification helpers
```

Dot-prefixed environment and configuration entries may also remain in the
root. The external `C:\BAT\clips4sale_downloader.bat` launcher disables Python
bytecode files so normal runs do not add an `__pycache__` folder there.

## Login persistence

The default headed Chrome session uses a dedicated reusable profile at:

```text
%APPDATA%\Clips4SaleDownloader\browser-profile
```

Log in once in the Chrome window the downloader opens. Later runs reuse that
profile and its cookies, so they do not ask you to log in again. If another
downloader already owns the profile, the new run automatically clones the
login-bearing profile into an isolated sibling profile instead of failing with
Chrome's profile-lock error. The clone retains the same login cookies while
using its own lock, so concurrent runs do not require another login. Use
`--profile-dir "D:\somewhere"` to choose the preferred profile root.
On the first v0.9+ run, an existing login from the older `%TEMP%` profile is
copied into AppData through the same transaction-safe cookie snapshot process.
The old profile is left intact.
Each run navigates the initial tab opened by its own browser context, so a
concurrent run gets its own visible browser instance rather than leaving a
startup `about:blank` tab in front. A small OS-backed launch lease prevents two
processes from racing to start the shared profile before Chrome creates its own
singleton lock; the second process goes directly to its isolated login clone.
The downloader also recognizes the legacy `lockfile` left by older releases,
so an older active instance cannot make a new run wait on the shared profile.
Browser startup is shown in the transient status row and has a 30-second
launch timeout with a readable error instead of an indefinite pause.
Concurrent profile copies include only login settings, cookies, and site
storage. Browser metrics/history databases and component caches are omitted.
The current filename and elapsed copy time appear in the status row and log.
SQLite snapshots have a 5-second deadline; the whole copy has a 30-second
budget. A locked login file produces a named error, with the incomplete copy
preserved for inspection, instead of waiting forever or using incomplete
cookies.
Chrome can also exclusively lock its cookie file while a retained window is
open. The downloader keeps completed idle login copies in
AppData profile snapshots and falls back to one when that happens. These
copies retain Chrome's encrypted cookies; they do not export plaintext
passwords or cookie values. An older idle run profile can bootstrap the first
snapshot after upgrading. The source used is named in the log. Snapshots are
refreshed before launching an idle profile and after browser cleanup, before
the window is reopened. A snapshot reflects its saved login state; a new login
in another running browser will be available after that run finishes.
Disposable copies under `.browser-profile-runs` are checked once every 24
hours. A copy belonging to a completed job is recycled as soon as it is no
longer used by a downloader or retained browser; any other inactive copy is
recycled after 21 days. Legacy copies without job markers use the 21-day rule.
All removals go through the operating system Recycle Bin. Configure this in
`config\clips4sale_downloader.json` with `browser_profile_cleanup.enabled`,
`interval_hours`, and `maximum_age_days`.
Even when a completed listing cache avoids re-scraping, the headed browser
still opens the requested listing URL. When a headed persistent run ends or is
cancelled, the downloader hands its profile back to a normal visible Chrome or
Edge window at the last page visited, so it does not disappear with
Playwright's cleanup. Use `--close-browser-on-exit` if that hand-off is not
wanted. Headless and `--no-persistent-login` runs cannot leave a logged-in
window open.
The test-only `--no-persistent-login` option creates an isolated session.
The downloader does not write your username or password to a separate file. The
AppData profile stores the browser session/cookies using Chrome's normal
per-user storage, which avoids creating a plaintext password file. When a login page
redirects away from your requested listing, press Enter after completing it;
the downloader reopens the original URL automatically. A logged-in session
starts scanning without an Enter prompt, including concurrent instances.
Use `--pause-before-scrape` to explicitly stop for same-page overlays or other
manual browser setup before scrolling.

## Run on this computer

A project virtual environment is already set up. From this folder in PowerShell:

```powershell
C:\BAT\clips4sale_downloader.bat "https://www.clips4sale.com/studio/54509/latinass-locas/Cat183-cuckolding/Page1/recommended/Limit24"
```

1. Choose a destination by its number, or choose **Enter another location**.
   When `%USERNAME%` is `claire`, Enter selects
   `C:\new\p\clips4sale_previews` (and creates it after selection).
2. If a cached listing is completely downloaded, a Windows Yes/No dialog asks
   whether to re-scan it for new clips. Choosing No uses the cache without
   opening Chrome. Choosing Yes opens Chrome and performs a bounded new-clip
   scan. Complete any site prompts, then press Enter in the terminal.
3. The program scrolls the whole listing, selects editions, then saves each clip's media.
4. Between clips it counts down the duration measured from the downloaded preview.

After the listing reaches a stable end, its complete clip list is stored in the
download-history ledger. Resume and failure-retry runs reuse that cached list
instead of scrolling the listing again. For newest-first studios, a requested
re-scan stops after five consecutive previously cached clips. A lone pinned or
promoted older clip therefore cannot end the scan early. Change the boundary
with `--rescan-known-streak N`. Other sort orders stop at the previous clip
count or recorded scroll depth. Fresh records
are merged with the older cache, so the scan checks for additions without
walking farther down the studio than the prior scan. `--refresh-listing`
requests this bounded re-scan without showing the prompt.

The listing cache, media ledger, hashes, category preferences, append-only run
history, and JSON reports are kept in the portable private folder:

```text
C:\BAT\clips4sale_downloader\private\history\
```

At startup, a prior
whole-studio run or matching studio/category run produces a visible history
reminder; existing saved files are then reused instead of downloaded again.
The first v0.10 run imports the earlier AppData, `%TEMP%`, shared-private, or
destination-local ledger when one is available. The complete tool folder can
therefore move to another computer with its private history. Absolute media
paths are rechecked on the new computer; IDs and hashes remain available even
when the media itself moved. The browser profile and its short-lived
concurrent-run copies remain in AppData because Chrome protects login state for
the Windows user.

Public settings live at
`C:\BAT\clips4sale_downloader\config\clips4sale_downloader.json`. The file is
created on the first normal v0.10 startup. It includes browser, scrolling,
retries, shared pacing, image-similarity sensitivity, notifications, and the
editable category-prefix mapping. The downloader has no automatic
history-retention or history-deletion policy.

The menu offers the current folder and `C:\new\p\clips4sale_previews` **only if
that folder already exists**. It does not silently create or select the default.
Use `--output "D:\somewhere"` to add another choice. That choice is still subject
to the numbered prompt; a missing custom folder is created only after selection.
Choose `0` or press Ctrl+C to cancel.

## Installation in another environment

Requires Python 3.10+, Chrome (or Edge), FFmpeg's `ffprobe` on PATH, and Claire's
shared `clairecjs_utils.claire_progressbar` library. The library resides at
`C:\clairecjs_utils` and must be importable by your Python interpreter.

```powershell
py -3.10 -m venv --system-site-packages .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If using an existing environment, use its Python executable instead. For Edge,
pass `--browser msedge`. For Playwright's bundled Chromium, first run
`python -m playwright install chromium`, then pass `--browser chromium`.
Supply `--ffprobe "C:\path\to\ffprobe.exe"` if ffprobe is not on PATH.

The shared rainbow library is used directly. This project does not install or
replace copies of that library.

## Filenames and quality selection

The linked listing supplies this prefix:

```text
Jasmine Mendez LatinAss Locas - Cuckolding - <clip title>.mp4
Jasmine Mendez LatinAss Locas - Cuckolding - <clip title>-preview-gif.gif
Jasmine Mendez LatinAss Locas - Cuckolding - <clip title>-thumbnail.jpg
```

One primary preview and every distinct animation are downloaded. GIF, WebM,
MP4, and explicit size variants with the same animation identity are grouped;
the highest signaled quality wins, with GIF preferred when quality is tied.
Separate animations become `-preview-gif`, `-preview-gif-2`, and so on. Every
distinct still image is retained, but only at its best available resolution.
Clips4Sale's `previewlg_`, `thumb_`, `square_*`, and `rect_*` files with the
same trailing image ID are treated as alternate crops/sizes of one image;
`previewlg_` is preferred and the rest become download fallbacks. An unrelated
description image remains a separate `-image-N` file, while the main family is
named `-thumbnail`.

After download, Pillow verifies every still and creates crop-aware perceptual
hashes. The comparison includes full, 16:9, 4:3, and square views at multiple
crop alignments, so a 4:3 crop can match its region in a 16:9 source. When
separately named files resolve to the same image family, an arrow-key menu shows
every copy. Up/Down selects the keeper and Enter accepts the highest-resolution
default. Escape or `0` keeps every copy. Approved discards go to the Recycle Bin.

Older downloader versions may already have saved every square, rectangle,
thumbnail, and large copy. Add `--clean-old-variants` to a normal run to preview
those redundant files before any action. The downloader groups rows by the
site's source-image ID and crop-aware visual fingerprints, shows the best file
it will keep and every lower-quality file it proposes to remove, then requires
confirmation. Approved
files go through the operating system Recycle Bin. Distinct stills and all
GIF/WebM/MP4 animations are excluded from this cleanup.

`--studio-name` and `--category-name` override the prefix. Without a category
filter, each clip's own category is used. This is what makes a full-studio URL
such as `Cat0-AllCategories` produce the same studio/category/title structure
for every file instead of labeling every file `All Categories`.
Bare studio URLs without a `Cat...` segment and older cached listings with a
blank category behave the same way. The clip's explicit primary category wins;
otherwise its first listed category is used. Related categories never override
the site's primary `category_name`. Missing category data uses `Uncategorized`.

New videos also embed that category in their standard **Genre** metadata tag.
FFmpeg stream-copies the downloaded staging file without re-encoding its media,
and ffprobe verifies the tag before the final filename is published. The
untagged staging file goes to the Recycle Bin only after successful publication;
if recycling fails, it is retained with a warning (never permanently deleted).
Tagging failures preserve staging files and are reported, not marked complete.
Use `--ffmpeg PATH` if FFmpeg is not on `PATH`. Already-complete videos remain
untouched and are not downloaded again just to add a tag; GIF/JPEG sidecars
receive category-bearing filenames but are not remuxed as videos.

Optional sortable category abbreviations are disabled by default. Pass
`--category-prefixes` to add `sph -`, `cuck -`, or `ch -` where applicable;
without that option, filenames begin with the studio, category, and title.
Invalid Windows filename characters are replaced; overly long names are
shortened with the clip ID retained.

For a full-studio URL, the scanner keeps scrolling until the studio listing is
quiet at the bottom. It then uses each clip's own category for the filename,
for example `Holly Hardy - Small Penis Humiliation - <clip title>.mp4`.

Duplicates are matched within a studio using case-insensitive titles after
removing trailing edition labels such as `(HD)`, `- 4K`, `1080p`, and `MP4`.
Different parts retain their separate titles. Resolution/dimensions determine
quality, with advertised file size as a tie-breaker. Explicit resolution fields
take precedence over title labels; title labels are a fallback when resolution
is absent. The first listing wins ties. The report records discarded editions.

Downloaded files are also SHA-256 hashed. Videos receive a media-stream hash,
which ignores metadata-only differences. Matching content under a different
clip or category opens an arrow-key menu for the physical filename to keep.
Enter accepts a default based on earlier category choices, resolution, and file
size. The portable history learns kept/discarded category preferences. Only
copies confirmed by the content hash enter this exact-duplicate cleanup, and
discarded copies go to the Recycle Bin.

All discovery finishes before selection, including when `--max-clips` is used,
so a higher-quality edition later in the listing can still win. The preview's
resolution can differ from the full product's advertised resolution.

## Waiting and progress

The bottom terminal row is the persistent shared Claire rainbow global-progress
taskbar for the whole run. The row above is the reusable current-operation bar:
each media transfer gets its own progress value, but the same line is overwritten
for the next transfer; during pacing it becomes the wait/countdown line. An
ANSI scrolling region keeps logs above the two locked rows, and long log lines
are clipped so they cannot wrap into the taskbars. The original console mode and
scroll region are restored on exit. Windows Terminal/ConPTY is treated as ANSI
capable even when classic console-mode probing is unavailable. Set
`C4SDL_NO_ANSI=1` only when output is being redirected to a non-terminal.
If a terminal wrapper reports stderr as redirected while stdout is interactive,
the renderer automatically uses stdout; `C4SDL_FORCE_ANSI=1` is available for
wrappers that report both streams as redirected.
Both progress rows use the full available console width through the shared
`clairecjs_utils.claire_progressbar` renderer (with one edge cell reserved to
prevent wrapping). Long filenames are shortened to leave room for the bar.
Console messages are colored by purpose: green for saved files, muted cyan for
already-complete skips, amber for waits/retries, red for errors, violet for clip
headings, and blue for other information. Text logfiles remain uncolored.
The renderer checks the live output-device dimensions every 0.2 seconds, even
while browser or network calls are waiting. Like PAFPlayer, it anchors its two
rows to the current viewport, clears the previous footprint, and rebuilds the
scrolling region on width or height changes. It never needs a new download to
notice a resize, and stops its resize watcher before restoring the terminal.
Use a normal terminal such as Windows Terminal.

Download attempt, failure, and completion lines include a local 12-hour timestamp such as `at 6:53PM`, making the transfer pace visible in both the console and text log.

Press **P** to pause or resume at a safe checkpoint after the current transfer.
Press **Q** to stop after the current clip; the report is marked `paused` and
the saved work resumes normally next time. Press **Ctrl+R** to open a topmost
Yes/No restart prompt. Choosing Yes finishes the current media transfer, writes
the current report and a `restarting` history record, closes the controlled
browser without leaving a handoff window, and relaunches the same command with
the same confirmed destination. Choosing No continues the current job. Hotkeys
are enabled only in an interactive Windows console and suspend while an
arrow-key file chooser is active.

After saving a clip's media, `ffprobe` measures its video durations. The longest
saved preview/animation duration determines the pause before the next clip.
There is no duration-based inter-clip pause after the last clip. The per-video
pause described below still applies immediately after a newly downloaded final
video. If a duration cannot be measured, the fallback is 30 seconds;
`--fallback-wait` changes it. Errors are reported. A clip whose saved media is
already complete has no inter-clip wait at all; a short 1.00–5.00 second
coordination wait is reserved for media still owned by another active run.
The advertised duration of the paid full-length clip is never used for pacing.

Newly downloaded video files receive an additional random 0.40–4.20 second
pause, rounded to hundredths. After every five newly downloaded videos there is
also a random 1.20–7.30 second pause. After a randomly selected interval of
17–27 newly downloaded videos there is a random 3.30–13.70 second pause; the
next interval is selected independently. A video already complete in the job
database adds no inter-clip wait. If media is still being handled by another
concurrent run, the measured duration pause is replaced by a random 1.00–5.00
second coordination wait. These pauses are recorded in the live status line
rather than creating extra terminal rows. Obsolete failed media rows do not
push a clip marked complete to the end of the queue.

Each job remembers its previous positive scheduled wait across scrolling,
page settling, download pauses, and inter-clip backoffs. Consecutive waits
cannot use the same duration at hundredth-second precision. If a random pause
repeats, another hundredth-second value is chosen within the original range.
Fixed/minimum delays round upward to hundredths; an exact repeat receives an
additional random 0.01–1.00 seconds, never a shorter wait. Zero-delay skips stay
instant and do not reset the history. Logs and JSON reports use the adjusted
inter-clip duration. Internal refresh/polling timers are not pacing delays and
are unchanged; independent concurrent jobs keep independent delay histories.

Ctrl+C immediately releases the terminal before browser cleanup: it stops the
resize watcher, restores the full scrolling region and cursor, erases the two
status rows, and advances past the bottom row. Cancellation/report text and the
next shell prompt then use normal scrolling instead of landing inside the bars.

A clip with a failed media item also uses a random 1.00–5.00 second backoff
instead of the 30-second unknown-duration fallback, so one missing CDN asset
cannot make the queue appear stuck. Every run writes a timestamped log under
`C:\logs\c4sdl`; failed media entries include the role, attempt number, HTTP
status/type, URL, and the reason for the following wait. The JSON report
records the failed role and URL, and interrupted runs are marked
`completed: false` with an explicit interruption reason and traceback. Pacing
delays do not call the browser driver, so a browser cleanup problem cannot
interrupt an otherwise resumable queue. The downloader restores Python's
normal Ctrl+C handling because the shared console helper otherwise converts
SIGINT into an ambiguous `SystemExit(0)`.

Every page, listing-scroll, and media request also reserves a slot in the
portable SQLite ledger. Simultaneous downloader processes therefore share one
request schedule. The default shared gap is 0.65–1.75 seconds and is editable
in the JSON config or with `--shared-pacing-min` and `--shared-pacing-max`. Its
countdown uses the colored operation progress row.

Discovery uses a 2-second minimum scroll delay (with the repeat adjustment
above). A listing finishes after eight quiet checks
at the bottom, with no pending site data requests and no visible loader. Adjust
`--scroll-delay` and `--stable-rounds` for a slow connection. `--max-scrolls`
provides an abort limit; reaching it fails instead of downloading a partial list.
Previously failed clips are moved to the end of the queue, allowing pending
clips to be completed first. A clip already marked complete with all saved files
present skips detail-page/media discovery entirely.

## Useful options

```powershell
# Discover everything, inspect only one selected clip, and write a plan without saving media:
C:\BAT\clips4sale_downloader.bat "<listing URL>" --dry-run --max-clips 1

# Save at most three selected clips after scanning the entire listing:
C:\BAT\clips4sale_downloader.bat "<listing URL>" --max-clips 3

# Headless is useful only when the site needs no interactive prompts:
C:\BAT\clips4sale_downloader.bat "<listing URL>" --headless

# Show the installed version:
C:\BAT\clips4sale_downloader.bat --version

# Run dependency, browser, disk, portable-folder, and database checks now:
C:\BAT\clips4sale_downloader.bat --doctor

# Show the latest 20 recorded runs without asking for a URL or destination:
C:\BAT\clips4sale_downloader.bat --history

# Show a different number of recent runs:
C:\BAT\clips4sale_downloader.bat --history 50
```

`--help` lists all options. Headed Chrome is the default. Site gates require
manual interaction. HTTP authentication/rate-limit failures stop the run.
Extraction uses the site's exposed clip data and direct media files; HLS/DASH
manifests and DRM are not supported. If the site changes its data shape, the
program reports missing clip/media data rather than selecting unrelated media.

## Files, reports, and interrupted runs

Existing files are preserved. A collision produces `name (1).mp4`, then
`name (2).mp4`, and so forth, immediately before the final extension. Downloads
are streamed into exclusive `.part` files and published only when complete.
Failed/interrupted downloads retain their partial files.

The application keeps one SQLite job ledger at
`private\history\clips4sale-downloads.db`. It records clip IDs, media URLs,
saved paths, SHA-256 hashes, metadata-independent video hashes, crop-aware image
fingerprints, verification times, attempts, failures, and learned category
choices. A later run automatically
resumes: successful media is skipped, an interrupted/failed item is retried,
and a clip encountered through two categories is still stored once because the
ledger identity is the studio plus clip ID. SQLite claims also keep two
concurrent runs from downloading the same media twice.
Every existing saved file is checked again before it is accepted as complete:
videos must pass ffprobe stream/duration checks, images must pass Pillow, and
hashes are recalculated for the manifest. A missing or corrupt file is marked
failed and queued for a safe re-download.
Before an existing ledger is changed, the downloader creates or reuses a recent
transactionally consistent SQLite backup under `private\history\backups`
and verifies it with SQLite's integrity check. The first run is backed up after
its initial ledger is complete. Backup names include the date, time, and process
ID; existing backups are never overwritten.
Retries retain their original media reservation. On Windows, process ownership
is checked with a process handle, never `os.kill(pid, 0)` (which sends Ctrl+C
on Windows). Each failed attempt is saved before console output, so an
interrupted retry still goes to the end of the next run's queue. Abandoned
processing records from older releases also go to the end once their owner
process has exited.

Each run writes a new `clips4sale-run.json` or `clips4sale-plan.json` containing
selected clips, duplicate decisions, media URLs, saved paths, measured durations,
waits, and errors. Existing reports receive collision suffixes too.
Media claims are serialized in SQLite; a matching media URL is linked to its
existing saved path even if the site exposes it under another clip record, so
overlapping category runs do not create a second copy. Files already present at
their deterministic names are adopted into the ledger rather than renamed with
`(1)`.

Text logs are written to `C:\logs\c4sdl\`, with one collision-safe logfile per
run. The JSON report records the logfile path. The listing cache and all run
summaries are stored in `private\history`, so an aborted
download can resume without re-scraping the completed listing. Earlier
temporary, shared private,
and destination-local ledgers are imported automatically, preserving completed
URLs, listing caches, and run history.

On the first normal startup of each local day, the downloader runs a doctor
check for FFmpeg/ffprobe, Playwright, Pillow, Recycle Bin support, browser
availability, writable portable folders and destination, free space, and SQLite
integrity. The result and date are stored in portable history, so later starts
that day skip it. `--doctor` forces the check and exits.

At the end of every run, the console prints a prominent two-line completion
banner with the result and destination. No completion popup is opened, including
for headed runs. The legacy `--no-completion-notification` option remains
accepted for command-line compatibility.

To rerun only failures from a report or database:

```powershell
C:\BAT\clips4sale_downloader.bat --retry-failures "<private report or database path>"
```

To recover after a reboot without remembering the listing URL, run the tool
with no URL (or use `--resume`). It lists incomplete jobs newest-first, omits
jobs whose downloader process is still alive, and restores the selected job's
original listing URL and destination.

The picker accepts one job or several: `1-3`, `1,2,3`, `1 2 3`, `123`, `a`,
or `all` to resume multiple selected jobs sequentially.

The listing URL and destination are read from the report when available; they
can still be supplied explicitly. Each failed media item gets one additional
attempt by default. Use `--media-retries N` to change that. Exit status is `0`
for success, `1` for failures, or `130` for cancellation. Missing media (HTTP
404/410) is recorded as a failure and receives the normal retry attempt by
default. Browser cleanup errors after a disconnected driver do not replace the
saved report.
After the retry is exhausted, a missing preview does not stop the other media
or the next clip. Logs show the start and result of each attempt; reports include
the downloader version, process ID, and individual attempt errors.

## Tests

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

The tests exercise synthetic scrolling with multiple batches, a better edition
in a later batch, scoped media extraction, portable config/history migration,
shared pacing, verified hashes, 4:3/16:9 crop matching, learned duplicate
choices, pause controls, folder selection, collisions, HTTP failures, actual
FFmpeg duration measurement, and a complete two-clip run. All
browser requests use fixtures; the only HTTP server is local. Unique test
artifact folders are retained, so running tests does not delete files.

Browser API reference: [Playwright Python network documentation](https://playwright.dev/python/docs/network).
