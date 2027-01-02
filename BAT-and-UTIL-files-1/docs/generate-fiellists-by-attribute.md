# generate-fiellists-by-attribute.py

**Tag your files with plain text. Get playlists out the other end.**

This tool started life as a way to build smart MP3 playlists across a huge, decades-old music library without locking metadata inside a single media player. That is still its main job — running `gap` scans tens of thousands of audio files, reads their ID3 tags and dates, applies your tagging rules, and writes out `.m3u` playlists for moods, genres, parties, years, and everything in between.

Underneath, though, it is really a general-purpose filelist generator. You can point it at almost any collection of files with whatever extensions you care about. The author also uses it to manage large folders of **photos** tagged with the people, places, and events in them — effectively creating "playlists for photos" that can be dropped straight into a slideshow viewer or batch script.

This is the single-file Python version (`2026.08.21`), a behavior-preserving replacement for the long-running Perl `generate-filelists-by-attribute.pl` script. It tracks zero listening history, cooldowns, or playback sessions; it simply turns folders + plain-text tag rules into clean, repeatable lists.

*Active script:* [C:\BAT\generate-fiellists-by-attribute.py](C:/BAT/generate-fiellists-by-attribute.py) (invoked by `gap` via [gap.bat](C:/BAT/gap.bat) → [generate-audio-playlists.bat](C:/BAT/generate-audio-playlists.bat)).  
*Workspace copy:* [generate-fiellists-by-attribute.py](C:/codex/clairevironment/bat/generate-fiellists-by-attribute.py).  
*Master guide:* [C:\BAT\generate-fiellists-by-attribute.md](C:/BAT/generate-fiellists-by-attribute.md) (synced to `docs\` and the workspace; all screenshots live strictly inside `docs\images\`).

---

## Contents

1. [What it looks like in action](#what-it-looks-like-in-action)
2. [How it works (the 30-second version)](#how-it-works-the-30-second-version)
3. [Quick start & everyday commands](#quick-start--everyday-commands)
4. [Using it for photos and other files](#using-it-for-photos-and-other-files)
5. [Tagging files with `attrib.lst`](#tagging-files-with-attriblst)
6. [Combining tags into meta playlists](#combining-tags-into-meta-playlists)
7. [Dates, genres, and weighted playlists](#dates-genres-and-weighted-playlists)
8. [Installation & dependencies](#installation--dependencies)
9. [Command-line reference](#command-line-reference)
10. [INI configuration reference](#ini-configuration-reference)
11. [Under the hood: encodings, backups & safety](#under-the-hood-encodings-backups--safety)
12. [Generated cache & index files](#generated-cache--index-files)
13. [Troubleshooting](#troubleshooting)
14. [Perl compatibility & intentional differences](#perl-compatibility--intentional-differences)
15. [Maintenance, tests, changelog & known quirks](#maintenance-tests-changelog--known-quirks)

---

## What it looks like in action

Running `gap` kicks off a scan across your configured folders, prints a summary of where everything lives, and tracks progress with live rainbow ETA bars:

![Live startup banner and rainbow file-indexing progress bar](images/gfba_live_startup_and_indexing.png)

As it moves through file stats, dates, rules, and writing playlists, any unmatched rules print cleanly above the active progress bar without tearing the terminal line:

![Live rainbow progress bars across phases, synchronized rule warnings, and completion summary](images/gfba_live_progress_and_completion.png)

---

## How it works (the 30-second version)

The whole system rests on three tiny plain-text ideas:

1. **Drop an `attrib.lst` file inside any folder** to tag the files in that folder (and its subfolders) using simple `regex:tag1,tag2` lines. Because tags live right beside your media, they travel with your folders when you move or back them up.
2. **Keep a global base rule file** (`BASE_ATTRIBUTE_FILE`) for cross-library rules or overrides that apply everywhere — applied *after* all scattered `attrib.lst` files.
3. **Keep a meta-attribute file** (`META_ATTRIBUTE_FILE`) to combine tags like building blocks: *"give me everything in `party`, minus `cheese`, plus `current holidays`"* — or even *"only include this playlist in December."*

When you run the generator, it reads all of those rules alongside filesystem dates (and MP3 ID3 tags, if enabled), never touches a single source file, and writes out ready-to-play `.m3u` lists organized into four folders: direct attributes, rolling/exact dates, genres, and meta playlists.

---

## Quick start & everyday commands

For the standard audio setup, just run:

~~~powershell
gap
~~~

`gap.bat` calls `generate-audio-playlists.bat`, which runs `generate-fiellists-by-attribute.py -g -i%BAT%\generate-filelists-by-attribute-audio.ini`.

If you call the Python script directly in a shell where `%MP3%` isn't already set, export `mp3` first (the audio INI references `$ENV{"mp3"}`):

~~~powershell
$env:mp3 = "T:\mp3"
python C:\BAT\generate-fiellists-by-attribute.py -g -iC:\BAT\generate-filelists-by-attribute-audio.ini
~~~

### Handy everyday recipes

| What you want to do | Command |
| --- | --- |
| Sanity-check your INI and folders without scanning | `python C:\BAT\generate-fiellists-by-attribute.py -g --ini C:\BAT\generate-filelists-by-attribute-audio.ini --validate-only` |
| Do a full dry run with zero writes and a JSON summary | `python C:\BAT\generate-fiellists-by-attribute.py -g --ini C:\BAT\generate-filelists-by-attribute-audio.ini --seed 42 --dry-run --diagnostics --report-json -` |
| Fast rule/meta check without re-reading MP3 ID3 tags | `python C:\BAT\generate-fiellists-by-attribute.py -q2 --ini C:\BAT\generate-filelists-by-attribute-audio.ini --dry-run --no-metadata-cache` |
| Super-fast parse/meta check reusing cached indexes | `python C:\BAT\generate-fiellists-by-attribute.py -q123 -iC:\BAT\generate-filelists-by-attribute-audio.ini --dry-run --quiet --report-json -` |
| Automatically open every `.lst` file with a warning | `python C:\BAT\generate-fiellists-by-attribute.py -g -iC:\BAT\generate-filelists-by-attribute-audio.ini --open-warning-files` |
| Rebuild just the file and date caches (`-r13`) | `python C:\BAT\generate-fiellists-by-attribute.py -r13 -iC:\BAT\generate-filelists-by-attribute-audio.ini` |
| Scaffold a new `attrib.lst` in the current folder | `python C:\BAT\generate-fiellists-by-attribute.py -n -iC:\BAT\generate-filelists-by-attribute-audio.ini` |
| Turn file paths on stdin into escaped regexes | `Get-Content tracks.m3u \| python C:\BAT\generate-fiellists-by-attribute.py -t -iC:\BAT\generate-filelists-by-attribute-audio.ini` |
| Generate a reviewable `.bat` script to tag a list of files | `python C:\BAT\generate-fiellists-by-attribute.py -c files.m3u regexes.txt acoustic > apply-acoustic.bat` |

---

## Using it for photos and other files

Nothing in the core engine requires audio files. Point the INI at a photo archive, turn off ID3 genre reading with `PROCESS_GENRES=0`, list your image extensions, and you have a tag-driven **"playlist generator for photos"**.

```ini
COLLECTION=D:/photos
EXTENSION=jpg
EXTENSION=jpeg
EXTENSION=png
EXTENSION=webp

PROCESS_GENRES=0
FILELIST_EXTENSION=m3u

METAFILELIST_DIR=D:/photos/lists
ATTRIBUTELIST_DIR=D:/photos/lists/by-attribute
DATEFILELIST_DIR=D:/photos/lists/by-date
GENREFILELIST_DIR=D:/photos/lists/by-genre
BASE_ATTRIBUTE_FILE=D:/photos/photo-base-attributes.lst
META_ATTRIBUTE_FILE=D:/photos/photo-meta-attributes.lst
SKIP_INVERSE_LIST=1
```

Drop an `attrib.lst` in a trip folder:

```text
:DATE 20260704
:vacation,seattle
DSC_0142|DSC_0143:alex,sam,harbor
DSC_0201:sunset,favorite
```

Now every person, place, and trip automatically gets its own list (`alex.m3u`, `seattle.m3u`, `sunset.m3u`, `range-H - last 1 year.m3u`), and your meta file can build slideshow playlists like *"favorite vacation photos of Alex, excluding blurry shots."* It works just as well for video clips, sound effects, documents, or anything else you want sliced into reusable lists.

---

## Tagging files with `attrib.lst`

Here is a real `attrib.lst` straight from the author's collection alongside the rolling date-range playlists and `STATS.DAT` summary generated from a run:

![Real Spike Jones attrib.lst file, generated rolling date-range playlists, and STATS.DAT output](images/gfba_live_stats_and_outputs.png)

In that `Spike Jones` album folder:
- `:vinyl rip` has nothing before the colon, so it tags **every** track in that folder (and any subfolders) as `vinyl rip`.
- `07_:learned,Christmas` tags track 7 with two comma-separated attributes.
- `05_:learned,blue party` tags track 5 with `learned` and the multi-word attribute `blue party`.

### The rule format at a glance

```text
[RegEx[|RegEx...]]:attr1,attr2,attr3
```

- **Regex on the left:** Case-insensitive, matched against **both** the full file path and just the filename. Use `|` to match multiple patterns on one line (for example, `02_|13_:party`). Leave the left side blank (`:acoustic`) to match everything in the folder tree.
- **Comments and TODOs:** Lines starting with `#` are ignored. If a `#` comment contains `todo` or `question` (any case), it gets gathered into `TODO.DAT` so you don't lose track of open notes.
- **Caption lines:** Lines containing `:caption-` or `:postcaption-` belong to a separate legacy captioning tool and are safely skipped.
- **Colons:** A line needs `:` followed by at least one character. Ordinary `a::b` rules leave the second field empty and do nothing.
- **Silencing expected warnings:** Put `!nowarningsfornextline!` (or `!nowarningsnextline!`) before a rule that intentionally matches nothing right now. Use `!nowarningson!` / `!nowarningsoff!` to toggle warnings persistently (that state carries across subsequent `.lst` files). Patterns exactly equal to `unsorted` or `currently[-.*]*judging` are also exempt from no-match warnings.

### Precedence: `+`, `++`, `-`, and `--`

Scattered `attrib.lst` files run in alphabetical path order, and `BASE_ATTRIBUTE_FILE` always runs **last**. Each `(attribute, file)` pair holds a simple numeric state: `0` (unset), `1` (added), `-1` (removed), `2` (locked add / whitelist), or `-2` (permanent blacklist). Only states `>= 1` make it into a playlist.

| Prefix | Meaning | Can it change… | New state |
| --- | --- | --- | :---: |
| `attr` | Ordinary add | `0`, `1`, or `-1` (blocked by `±2`) | `1` |
| `-attr` | Ordinary remove | `0`, `1`, or `-1` (blocked by `±2`) | `-1` |
| `+attr` / `++attr` | Protected force-add (whitelist) | Anything except `-2` | `2` |
| `--attr` | Permanent blacklist | Anything (even `2`!) | `-2` |

> **Watch out for `+` vs `++` between direct files and meta files:**  
> In `attrib.lst` and `BASE_ATTRIBUTE_FILE` (direct rules), a single **`+attr` is a protected force-add** (state `2`, same as `++attr`).  
> In `META_ATTRIBUTE_FILE` (meta rules), a single **`+ref` is an ordinary reversible add** (state `1`) so later `-other` subtractions on the same line still work, while **`++ref`** is the protected force-add (state `2`).

### Special directives: `DATE` and `ACCESS-*`

- **`DATE <value>`** overrides a file's effective date so an album you ripped yesterday still sorts into the year it really came from. Use `DATE NOW` to pin a file to the current run's timestamp (`YYYYMMDDHHMM`). Rough annotations like `ish`, plural `s`, `to <num>...`, `(early)`, `(mid)`, and `(late)` are cleaned up before checking against accepted lengths (`3, 4, 5, 6, 8, 10, 12` digits). Future dates and impossible calendar dates (like February 30) are rejected with an error pointing at the exact file and line.
- **`ACCESS-<level>`** assigns a numeric privacy/audience level written into `ACCESS.DAT`:

| Keyword | Level |
| --- | ---: |
| `nobody`, `private` | `9999` |
| `admin` | `1000` |
| `intimate` | `900` |
| `closefriend` | `777` |
| `friend` | `666` |
| `family`, `familyonly` | `500` |
| `stranger`, `temp-private`, `public` (default) | `250` |

---

## Combining tags into meta playlists

`META_ATTRIBUTE_FILE` (such as `mp3-meta-attributes.lst`) builds composite playlists top-to-bottom from direct attributes, genres (`id3-rock`, `genre-id3-pop`), years (`year-1994`), lowercased date ranges (`range-f - last 6 months`), `everything`, and earlier meta targets:

```text
[MMDD=MM1DD1-MM2DD2:]target:ref1,ref2,-ref3,--ref4,++ref5
```

A few real-world examples:

```text
music:+everything,-nonmusic,-non-music
studio:+music,-live
non-cheese:+everything,-cheese,+current holidays
MMDD=1201-1231:holiday:Christmas,winter,-grinch
```

- **Operators** (acting on every file where the source tag has state `>= 1`):
  - `ref` or `+ref`: set target to `1` (unless locked at `±2`).
  - `++ref`: set target to `2` (unless blacklisted at `-2`).
  - `-ref`: set target to `0` (unless locked at `±2`).
  - `--ref`: permanently blacklist target (`-2`).
- **Seasonal `MMDD=` gating:** Checks whether today's local month/day (`MM*100 + DD`) sits inside the inclusive, non-wrapping range. Outside that window, the line is skipped.
- **Self-references are safe:** Source keys are snapshotted before updating the target, so a rule can refine a meta playlist using itself without looping forever.
- **Delimiters & baseline:** Splits on `::` if present, otherwise `:`. Target and reference names are ASCII-lowercased, an empty target becomes `unknown`, and `everything` is always included in the meta output set. Any meta playlist that ends up empty has its stale prior `.m3u` sent to the Recycle Bin.

---

## Dates, genres, and weighted playlists

### Rolling date ranges and exact slices

Every file gets its effective date from an explicit `DATE` rule if one exists, or else from its filesystem modification time (hour precision, `YYYYMMDDHH`). From there, up to 11 inclusive rolling playlists are written to `DATEFILELIST_DIR` using `PREFIX_DATE_RANGE_FILELISTS` (for example, `range-`):

| Days back | Playlist label (Perl's exact spelling) | Name visible to meta rules |
| ---: | --- | --- |
| `7` | `A - last 1 week` | `range-a - last 1 week` |
| `14` | `B - last 2 weeks` | `range-b - last 2 weeks` |
| `30` | `C - last 1 month` | `range-c - last 1 month` |
| `60` | `D - last 2 months` | `range-d - last 2 months` |
| `90` | `E - last 3 months` | `range-e - last 3 months` |
| `180` | `F - last 6 months` | `range-f - last 6 months` |
| `270` | `G - last 9 months` | `range-g - last 9 months` |
| `365` | `H - last 1 year` | `range-h - last 1 year` |
| `730` | `I - last 2 years` | `range-i - last 2 years` |
| `1825` | `J - last 5 years` | `range-j - last 5 years` |
| `3650` | `K - last 10 years` | `range-k - last 10 years` |

Exact date slices always emit **year** playlists (`YYYY.m3u`). Month playlists emit unless `SKIP_MONTH_TIMESLICING=1`, and day/hour playlists emit unless either `SKIP_MONTH_TIMESLICING=1` or `SKIP_DAYS_AND_HOURS_TIMESLICING=1`.

### MP3 ID3 tags and genres

When `PROCESS_GENRES=1` (and `-q2` isn't active), every unique `.mp3` goes through a fast parallel metadata pass:

- **Cache first:** `ID3CACHE.PYTHON.JSON` (format 2) stores `(size, mtime_ns, tags)`. Unchanged files skip disk parsing entirely; incompatible or corrupt cache files are ignored and rebuilt automatically.
- **Parallel reading:** Cache misses read concurrently across `--workers` threads using `mutagen` (`load_v1=False, translate=False`) for ID3v2, a built-in 128-byte ID3v1 reader (with the 148-entry Winamp genre table), and a filename-based autoinfo fallback matching `MP3::Tag`'s behavior (joining `TIT1`/`TIT2`/`TIT3` titles and keeping raw ID3v2.3 `TYER` years).
- **Genre playlists:** Each MP3 lands in `id3-<best>`, `id3v1-<v1>`, and `id3v2-<v2>` (plus `genre-*` attributes). Missing tags are routed to `NEEDS-ID3-TAGGING`, `NEEDS-ID3v1-TAGGING`, or `NEEDS-ID3v2-TAGGING` so they're easy to find and fix. Non-zero years also create `year-<year>` attributes.
- **Windows-safe filenames:** Colons in genre names (like `id3-rock: alternative`) are converted to `--` in the output filename only, avoiding `WinError 87` while preserving the original name inside indexes.

### Weighted playlist repeats

If you want certain songs to show up more or less often on shuffle, both direct and meta rules support legacy `*weight` syntax:

- **Fractional weights `< 1`** (e.g. `party*.5`) randomly include a track with that probability. On direct playlists, excluded tracks are also dropped from that attribute before the meta pass runs.
- **Weights `> 1`** repeat a track multiple times. Meta weights emit `floor(w)` plus one extra copy with probability equal to the fractional part. Direct weights keep the Perl script's exact quirks (including keeping `*` in direct filenames such as `changer{ASTERISK}.5.m3u`, and exempting `caption-`, `postcaption-`, `thing-`, `person-`, `activity-`, and `place-`).
- Pass `--seed <int>` whenever you want repeatable weighted results in Python.

---

## Installation & dependencies

Everything lives in one standalone Python file (`generate-fiellists-by-attribute.py`, 4,734 lines) — no package subfolder or directory junctions required.

| Package | What it's for | If missing |
| --- | --- | --- |
| **Python 3.10+** | Runtime (uses `slots=True` dataclasses and `\|` unions) | Required |
| `mutagen` | Parallel ID3v2 tag reading when `PROCESS_GENRES=1` | Built-in ID3v1 + filename fallback still run |
| `Send2Trash` | Safe OS Recycle Bin cleanup for empty lists and temp files | Raises `RecyclingUnavailableError` (never permanently deletes) |
| `clairecjs_utils.claire_progressbar` | Shared rainbow ETA progress bars | Falls back cleanly to plain status lines |
| `pytest`, `coverage` | Running the test suite and coverage reports | Development only |

```powershell
py -3.10 -m pip install mutagen Send2Trash pytest coverage
```

---

## Command-line reference

Legacy single-token flags (`-iC:\path\file.ini`, `-q123`, `-r12`) work the same way as the original Perl script. Only the first recognized mode token is used.

### Modes

| Mode | INI required? | What it does |
| --- | :---: | --- |
| `-g` | Yes | Normal full generation across all phases. |
| `-q[1234]` | Yes | Combinable quick flags: `1` reuses `FILES.DAT`/`ATTRIBFILES.DAT`/`GENRES.DAT` (preserving Perl's `ALLFILES=1` quirk), `2` skips live ID3 reads, `3` reuses `DATES.DAT`, `4` ignores `BASE_ATTRIBUTE_FILE`. Bare `-q` fails with exit `255`. |
| `-r[123]` | Yes | Rebuilds selected caches without generating playlists (`1` = files/lists, `2` = genres/artists/albums/songs, `3` = `DATES.DAT`). Bare `-r` rebuilds all three. Unrecognized suffixes (like `-r0`) select no rebuild parts and skip scanning. |
| `-t` | Optional | Reads file paths from `stdin`, strips directories and known extensions (defaults to `mp3, wav, flac, ogg, m4a, wma, aac`), and prints legacy-escaped regexes to `stdout`. |
| `-n` | Optional | Writes a starter `attrib.lst` in the current directory with comments and eligible filenames. Never overwrites an existing file. |
| `-c FILELIST REGEXLIST ATTRIBUTE` | Optional | Validates paired lines and prints a reviewable Windows (`cd` / `:::::`) or Unix (`chdir` / `;;;;;`, with `UNIX=1`) batch script to `stdout` without editing anything on disk. |
| `-p` | — | Explicitly rejected because the 2026-06-05 Perl oracle marks it unfinished. |

### Options

| Option | Default | Effect |
| --- | --- | --- |
| `--ini PATH` | — | Modern spelling of `-iPATH` (takes precedence if both are given). |
| `--seed INT` | random | Seeds Python's `random.Random` for reproducible weighted outputs. |
| `--workers N` | `min(32, cpu+4)` | Worker thread count for parallel MP3 tag reads (`1` = single-threaded). |
| `--now YYYYMMDDHHMM` | current time | Overrides local clock for testing, `DATE NOW`, rolling ranges, and `MMDD=` gates. |
| `--dry-run` | off | Runs everything except writes, backups, and Recycle Bin calls. |
| `--validate-only` | off | Checks INI and required paths, prints `Configuration is valid: ...`, and exits `0`. |
| `--diagnostics` | off | Includes recoverable per-file tag read errors in warnings/logs. |
| `--quiet` | off | Suppresses banner, status lines, and progress bars (handy for automation). |
| `--no-metadata-cache` | off | Skips reading and writing `ID3CACHE.PYTHON.JSON`. |
| `--open-warning-files` | off | On Windows, opens each warning-producing `.lst` file in its default app. |
| `--report-json PATH_OR_DASH` | off | Writes a structured JSON summary report to a file (with safe backup) or `-` (stdout). |
| `--version` | — | Prints `generate-fiellists-by-attribute.py 2026.08.21` and exits. |

### Exit codes & JSON output

Exit status is `0` on success (even if non-fatal rule warnings were emitted) and `255` on fatal config, rule, I/O, or decode errors (printed to `stderr` as `FATAL ERROR: ...`).

![Live CLI version, validate-only, and dry-run JSON report output](images/gfba_live_cli_and_json_report.png)

---

## INI configuration reference

Lines starting with `#` or lacking `=` are skipped. Option names are case-insensitive, values are trimmed, and splitting on `=` keeps only the first two fields. Unknown options or empty values stop immediately with a clear `ConfigError`.

| Option | Repeatable? | Type / Default | Notes |
| --- | :---: | --- | --- |
| `COLLECTION` | Yes | Folder | Required (≥ 1). Order and duplicates preserved. Validated unless `SKIP_ERROR_COLLECTION_MISSING` is set. |
| `POTENTIAL_COLLECTION` | Yes | Folder | Included only if the directory currently exists. |
| `EXTENSION` | Yes | Regex fragment | Required (≥ 1). Matched unescaped as `\.FRAGMENT$` (case-insensitive) against the full path. |
| `METAFILELIST_DIR` | No | Folder | Required; must exist. Anchors all derived `.DAT`/`.LST`/`.LOG`/`.TRG`/`.JSON` files. |
| `ATTRIBUTELIST_DIR` | No | Folder | Required; must exist. Output folder for direct attribute playlists. |
| `DATEFILELIST_DIR` | No | Folder | Required; must exist. Output folder for rolling date ranges and exact date slices. |
| `GENREFILELIST_DIR` | No | Folder | Required; must exist. Output folder for genre playlists. |
| `BASE_ATTRIBUTE_FILE` | No | File | Optional global rules run last (skipped under `-q4`). |
| `META_ATTRIBUTE_FILE` | No | File | Optional sequential meta-attribute rules. |
| `PREFIX_ATTRIB_FILELISTS` | No | String (`""`) | Filename prefix for direct attribute playlists. |
| `PREFIX_META_FILELISTS` | No | String (`""`) | Filename prefix for meta playlists. |
| `PREFIX_DATE_FILELISTS` | No | String (`""`) | Filename prefix for exact year/month/day/hour playlists. |
| `PREFIX_DATE_RANGE_FILELISTS` | No | String (`""`) | Filename prefix for rolling ranges (e.g. `range-`). |
| `PREFIX_GENRE_FILELISTS` | No | String (`""`) | Parsed, but intentionally ignored by the genre writer (matches Perl). |
| `FILELIST_EXTENSION` | No | String (`"m3u"`) | Extension for generated playlists. |
| `UNIX` | No | Checked bool (`False`) | Must compare numerically to `0` or `1`. |
| `PROCESS_GENRES` | No | Checked bool (`True`) | Must compare numerically to `0` or `1`. Set `0` for non-audio collections. |
| `SKIP_MONTH_TIMESLICING` | No | Perl bool (`False`) | Skips month playlists (and implicitly skips day/hour too). |
| `SKIP_DAYS_AND_HOURS_TIMESLICING` | No | Perl bool (`False`) | Skips day and hour playlists while keeping year/month. |
| `USE_BACKSLASHES_INSTEAD_OF_SLASHES` | No | Always `True` | Preserves Perl quirk: setting it always turns it on. |
| `SKIP_ERROR_COLLECTION_MISSING` | No | Perl bool (`False`) | Ignores missing `COLLECTION` directories. |
| `SKIP_INVERSE_LIST` | No | Perl bool (`False`) | Skips building `INVERSE2.DAT`. |
| `SKIP_FILEMATCH_ERRORS` | No | Perl bool (`False`) | Suppresses unmatched-pattern warnings. |

### Safe `$ENV` expressions

Instead of calling Perl's `eval`, `expand_perl_environment()` accepts only quoted strings and `$ENV{"NAME"}` / `$ENV{'NAME'}` joined with `.`:

```ini
METAFILELIST_DIR=$ENV{"mp3"} . "/lists"
BASE_ATTRIBUTE_FILE=$ENV{'mp3'} . '/mp3-base-attributes.lst'
```

On Windows, variable names match case-insensitively and `/` normalizes to `\`. Undefined variables expand to `""`; anything outside this grammar (such as unquoted `$ENV{NAME}` or function calls) is rejected.

---

## Under the hood: encodings, backups & safety

### BOM-aware Unicode reading (`read_text_with_bom`)

Every text file read — INI configs, scattered `attrib.lst` files, base and meta lists, `.DAT` caches, inverse `.m3u` inputs, and `-c` inputs — goes through `read_text_with_bom()`:

- Checks BOM signatures longest-first: **UTF-8 BOM** (`EF BB BF` → `utf-8-sig`), **UTF-32 LE/BE** (`FF FE 00 00` / `00 00 FE FF` → `utf-32`, checked before UTF-16 so it's never misread), **UTF-16 LE/BE** (`FF FE` / `FE FF` → `utf-16`), and otherwise strict **UTF-8**.
- Normalizes `\r\n` and `\r` line endings to `\n`.
- If decoding still fails, it raises `SafeIOError` naming the **exact file path**, attempted encoding, and byte offset — no more mysterious codec crashes with no clue which file broke.

### Verified backups, atomic writes & Recycle Bin only

- **Sibling backups before replacing:** Every overwrite creates `<name>.bak.YYYYMMDDHHMM.replaced-by-chatgpt.bak` (adding ` (1)`, ` (2)`, etc. before the final `.bak` on collision), fsyncs it, copies timestamps, and checks **both** byte size and full `blake2b` digest before touching the target. If verification fails, the original file is left alone.
- **Atomic writes:** Outputs are written as UTF-8 without a BOM (using platform line endings) to a sibling temp file, fsynced, and swapped into place with `os.replace()`.
- **No permanent deletion:** Empty regenerated playlists and failed temp files go strictly to the OS Recycle Bin via `send2trash`. If recycling isn't available, it fails safely with `RecyclingUnavailableError` instead of unlinking.

### Scanning & matching performance

- **Junction safety:** A Windows junction supplied directly as a `COLLECTION` root (like `C:\mp3` → `T:\mp3`) **is traversed**, matching `File::Find`. Nested symlinks and nested Windows reparse points are never followed, avoiding loops and cross-drive surprises.
- **Fast matching without losing accuracy:** Local `attrib.lst` rules use binary search (`bisect_left`) over sorted casefolded paths (preserving Perl's boundary-free sibling-prefix scope). Global base rules extract mandatory 3+ character literal seeds via `sre_parse` and scan all paths once with an **Aho-Corasick automaton**, falling back safely when no literal seed exists. The compiled regex (with `\z` → `\Z` and `\Q...\E` → `re.escape`) always makes the final match decision.

---

## Generated cache & index files

All derived files sit inside `METAFILELIST_DIR`:

| File | Emitted? | Purpose |
| --- | :---: | --- |
| `COLLECTIONS.DAT` | Yes | Configured collection root paths. |
| `FILES.DAT` | Live / `-r1` | Every eligible file path in scan order (duplicates kept). Read by `-q1`. |
| `ATTRIBFILES.DAT` | Live / `-r1` | Discovered scattered `attrib.lst` paths. Read by `-q1`. |
| `GENRES.DAT`, `GENRES.LST` | `PROCESS_GENRES=1` / `-r2` | `<genre>::::<filename>` pairs and sorted unique genre list. |
| `ARTISTS.LST`, `ALBUMS.LST`, `SONGS.LST` | Yes | Sorted unique artist, album, and song strings. |
| `DATES.DAT` | Normal / `-r3` | `<effective_date>::::<filename>` pairs (read by `-q3`). |
| `ATTRIBUTES.LST` | Yes | Sorted names of active attributes and date playlists. |
| `ATTRIBUTES.DAT` | Yes | Full `<attribute>:<filename>:<value>` state dump. |
| `ACCESS.DAT` | Yes | `<filename>\|<access_level>` for every eligible file. |
| `INVERSE2.DAT` | If `SKIP_INVERSE_LIST=0` | `<track>\|<meta_attribute>` reverse lookup built from meta `.m3u` files. |
| `STATS.DAT` | Yes | Total files/dirs/bytes plus per-type (`AUDIO`, `VIDEO`, `IMAGE`, `TEXT`, `OTHER`) totals. |
| `TODO.DAT` | Yes | Harvested `# TODO` and `# question` comments from rule files. |
| `TRIGGER.TRG` | Yes | Empty marker file signaling that playlist generation finished. |
| `INDEXER.LOG` | Yes | Phase log, warnings, recycled empty lists, and elapsed time. |
| `ID3CACHE.PYTHON.JSON` | Unless `--no-metadata-cache` | Format-2 Python ID3 cache keyed by path, size, and `mtime_ns`. |
| `PROGRESS.PYTHON.JSON` | Live scan (non-dry-run) | Remembers last file count so the next indexing bar starts with an honest ETA. |
| `YEARS.LST`, `INVERSE.DAT` | No | Legacy path constants kept for parity; neither Perl main nor Python writes them. |

### What those `.DAT` and cache files actually look like

Here are real excerpts straight from a production `T:\mp3\lists` folder — first the core scan, date, genre, and access indexes:

![Real excerpts from COLLECTIONS.DAT, FILES.DAT, ATTRIBFILES.DAT, DATES.DAT, GENRES.DAT, and ACCESS.DAT](images/gfba_dat_samples_indexes.png)

And the attribute state database (showing states `1`, `2`, `-1`, `-2`, and `DATE` overrides), harvested `# TODO` comments, and the two Python JSON caches:

![Real excerpts from ATTRIBUTES.DAT, TODO.DAT, PROGRESS.PYTHON.JSON, and ID3CACHE.PYTHON.JSON](images/gfba_dat_samples_rules_and_todo.png)

---

## Troubleshooting

| Symptom | What's going on & how to fix it |
| --- | --- |
| `FATAL ERROR: Could not open attribute list <path>: Could not decode <path> as utf-8` | That specific file has non-UTF-8 bytes and no Unicode BOM (e.g. Windows-1252 or corruption). Back it up and re-save as UTF-8. |
| `FATAL ERROR: METAFILELIST_DIR directory "\lists" does not exist` | `%MP3%` isn't set in your shell. Run `$env:mp3 = "T:\mp3"` (PowerShell) or `set mp3=T:\mp3` (CMD/TCC) first. |
| `WARNING: /pattern/ at <file>:<line> matches no files` | A track was renamed or removed since you wrote the rule. Re-run with `--open-warning-files` on Windows to open those `.lst` files automatically, or add `!nowarningsfornextline!`. |
| `-q1` prints a flood of "matches no files" warnings | Expected Perl quirk: `-q1` reloads `ALLFILES` entries as `1` instead of `2`. Use `-g`, `-q2`, or `-q3` (without `1`) when evaluating rules for real. |
| `Invalid DATE '...'` or `Invalid filesystem mtime` | A track has a future `mtime` or a typo in a `DATE` tag (e.g. `20260230`). Fix the timestamp or the line shown in the error. |
| `RecyclingUnavailableError: send2trash is unavailable` | Install `Send2Trash` into the Python interpreter running the script (`py -3.10 -m pip install Send2Trash`). |
| Everything ends up in `NEEDS-ID3v2-TAGGING` | Confirm `mutagen` is installed in that Python environment (`python -c "import mutagen"`), or re-run with `--diagnostics`. |
| `BackupVerificationError` | Backup size or `blake2b` hash didn't match the source (disk full or concurrent edit). The original file was untouched; retry once things settle. |

---

## Perl compatibility & intentional differences

The behavioral oracle is `bat/generate-filelists-by-attribute-beta-20260605.pl` (SHA-256 `d90120fe9c538a1baa3f5ab469a2600e0e24d6cc40c22415e9891925c2a615c8`), tested against Strawberry Perl 5.12.3 (`MP3::Tag`, `File::Find`).

- **Deliberately preserved Perl quirks:** unescaped `EXTENSION` regex fragments; unescaped dot in `attrib.lst$`; post-scan global sibling-prefix `attrib.lst` discovery (and duplicates); sibling-prefix directory scope bleed; duplicate matches across pipe alternatives; ordinary `::` no-op; literal `*` in direct weighted names; `q1`'s `ALLFILES=1` bug; ignoring `PREFIX_GENRE_FILELISTS`; `YYYYMMDDHHSS` (actually hour/minute) timestamps; literal-`1` date labels (`A - last 1 week`, etc.); case-asymmetric inverse `.M3U` stripping; and non-emission of `YEARS.LST` / `INVERSE.DAT`.
- **Intentional improvements:** safe `$ENV` parser instead of `eval`; byte-verified `.bak` backups and atomic `os.replace`; Recycle Bin-only cleanup; BOM-aware UTF-8/16/32 input with path-named decode errors; Windows-safe `:` → `--` on output filenames; Aho-Corasick + prefix-search matching; parallel Mutagen with format-2 cache; `random.Random` with `--seed`; `--dry-run` / `--validate-only` / `--report-json` / `--quiet` / `--open-warning-files`; and utility modes (`-t`, `-n`, `-c`) allowed without an INI.

---

## Maintenance, tests, changelog & known quirks

### Single-file layout (11 sections)

`generate-fiellists-by-attribute.py` reads cleanly top-to-bottom in dependency order with zero package or relative imports:

1. **Data Models** (`MediaKind`, `ScannedFile`, `ScanResult`, `AttributeRule`, `RunStats`, …)
2. **Safe I/O, BOM-Aware Reading & Recycle Bin** (`read_text_with_bom`, `create_replacement_backup`, `write_utf8_text`, `recycle_path`, …)
3. **Progress Bar Adapter** (`write_status`, `phase_progress` wrapping `clairecjs_utils.claire_progressbar`)
4. **Perl Compatibility Helpers** (`perl_number`, `clean_name_for_windows_output`, token parsers, weighting, legacy dates)
5. **INI Configuration Parser** (`Config`, `DerivedPaths`, `expand_perl_environment`)
6. **Indexed Path Matcher** (`_LiteralAutomaton`, `mandatory_literal_seed`, `IndexedPathMatcher`)
7. **MP3 ID3 Metadata Reader & Cache** (`read_id3v1`, `parse_filename_autoinfo`, `read_mp3_tags`, `MetadataCache`, `gather_mp3_tags`)
8. **Collection Scanner** (`scan_collections`, `scan_config`)
9. **Attribute-List Rule Parser** (`parse_attribute_file`, `parse_rule_stream`)
10. **Playlist Generation Engine** (`PlaylistGenerator`, `EngineOptions`, `GenerationReport`)
11. **Command-Line Interface & Entry Point** (`VERSION`, `_parser`, `_legacy_tokens`, `-t`/`-n`/`-c`, `main`)

### Running tests & deploying changes

1. Make a verified `.bak.YYYYMMDDHHMM.replaced-by-chatgpt.bak` backup before editing [C:\codex\clairevironment\bat\generate-fiellists-by-attribute.py](C:/codex/clairevironment/bat/generate-fiellists-by-attribute.py).
2. Run the single-file test suites from `C:\codex\clairevironment\bat`:

~~~powershell
python -m pytest tests/test_generate_filelists_foundations.py tests/test_generate_filelists_cli.py tests/test_generate_filelists_statistical.py -q

# Optional 100,000-iteration weighting stress test
$env:GFBA_RUN_STRESS = "1"
$env:GFBA_STRESS_ITERATIONS = "100000"
python -m pytest tests/test_generate_filelists_statistical.py -m stress -q
~~~

3. Copy the verified script to [C:\BAT\generate-fiellists-by-attribute.py](C:/BAT/generate-fiellists-by-attribute.py) (with a verified sibling backup first), check matching `blake2b` digests, and disclose changed `C:\BAT` paths.
4. Keep this guide synced across `C:\BAT\generate-fiellists-by-attribute.md`, `C:\BAT\docs\generate-fiellists-by-attribute.md`, `C:\codex\clairevironment\bat\generate-fiellists-by-attribute.md`, and `C:\codex\clairevironment\bat\docs\generate-fiellists-by-attribute.md`, with all screenshots strictly inside `docs\images\`.

Archived notes from the initial 2026-08-21 port remain in `C:\codex\clairevironment\bat\docs\generate-filelists-by-attribute\` (`README.md`, `COMPATIBILITY.md`, `DISCOVERY_LEDGER.md`).

### Verification snapshot

| Date | What was tested | Result |
| --- | --- | --- |
| 2027-01-02 | Post-consolidation unit, CLI & statistical suites (no package folder/junctions) | **36 passed, 1 opt-in stress skipped** (2.47s) |
| 2027-01-02 | Full real-library attribute parse (`ATTRIBFILES.DAT` + base + meta) | **3,046 scattered + base (15,319 commands / 34,775 lines) + meta (453 lines)**, 0 errors |
| 2027-01-02 | Live `-q2 --dry-run` against real audio INI (303,755 files encountered, 75,608 indexed) | Exit `0` (183.5s), 0 writes/backups |
| 2026-08-21 | Original Python migration (differential vs Strawberry Perl 5.12.3, E2E, coverage) | 67 non-stress passed; 13 differential/oracle passed; 100k stress passed; 84.8% branch coverage |
| 2026-08-21 | Production-scale `-q2 --dry-run --no-metadata-cache` | 287,653 paths, 75,289 unique files, 15,253 rules, 1,206,312 assignments in 101.3s (83.8s warm), 0 writes/backups |

### Change history

- **2027-01-02** — Consolidated the former 11-module `generate_filelists_by_attribute` package into the single standalone file `generate-fiellists-by-attribute.py` (4,734 lines), recycled both `C:\BAT` junctions and the old sandbox subfolder, added BOM-aware decoding (`read_text_with_bom()`) with path-named decode errors (triggered by a UTF-16 BE `attrib.lst` in the Nirvana collection), migrated tests to load the single file directly, and created this companion guide with live terminal and `.DAT` sample screenshots in `docs\images\`.
- **2026-08-21 to 2026-08-22** — Initial Python 3.10 port of `generate-filelists-by-attribute-beta-20260605.pl`, adding indexed matching, threaded Mutagen/ID3v1 reading, format-2 `ID3CACHE.PYTHON.JSON`, rainbow `claire_progressbar` phases, `PROGRESS.PYTHON.JSON`, `--open-warning-files`, empty-playlist recycling, and verified replacement backups.

### Known quirks & limitations

- Exotic auxiliary `MP3::Tag` providers beyond ID3v2, ID3v1, and the filename autoinfo fallback aren't emulated.
- Python's `random.Random` preserves Perl's weighting semantics and distributions rather than matching Perl `rand()` draw-for-draw.
- Legacy `-q1` keeps Perl's `ALLFILES=1` cache bug on purpose — skip `1` for production runs.
- Replacement `.bak` files build up in output directories over repeated runs until you archive or prune them.
- The historical `fiellists` spelling in `generate-fiellists-by-attribute.py` is kept intentionally so `generate-audio-playlists.bat` and existing shortcuts keep working without duplicate scripts.
