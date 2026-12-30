# txt_comparator.py

<span style="color:#66c2ff">Compare</span> · <span style="color:#64c987">Correct</span> · <span style="color:#e7af55">Review</span>

A word and punctuation comparator for fixing transcription errors.

The usual workflow uses a more trustworthy TXT file to correct an SRT file's wording while retaining timing and cue structure. The program displays differences, then lets you approve, skip, edit, or undo proposed corrections.

This guide describes the current single-file implementation. The active runnable is [C:\BAT\txt_comparator.py](C:/BAT/txt_comparator.py). The workspace copy is [txt_comparator.py](C:/codex/clairevironment/bat/txt_comparator.py).

The master guide is [C:\BAT\txt_comparator.md](C:/BAT/txt_comparator.md). Documentation-folder copies are synchronized from that master.

## Contents

1. [Quick start](#quick-start)
2. [Manual editing](#manual-editing)
3. [Installation and packaging](#installation-and-packaging)
4. [Inputs and file roles](#inputs-and-file-roles)
5. [Command reference](#command-reference)
6. [Reading the comparison](#reading-the-comparison)
7. [Reading reconciliation](#reading-reconciliation)
8. [Keyboard reference](#keyboard-reference)
9. [Group toggles](#group-toggles)
10. [Matching rules and safeguards](#matching-rules-and-safeguards)
11. [Subtitle handling](#subtitle-handling)
12. [Saves and backups](#saves-and-backups)
13. [Undo and recovery](#undo-and-recovery)
14. [Diagnostic logging](#diagnostic-logging)
15. [Terminal presentation](#terminal-presentation)
16. [Command recipes](#command-recipes)
17. [Troubleshooting](#troubleshooting)
18. [Maintenance reference](#maintenance-reference)
19. [Limitations](#limitations)

## Quick start

~~~powershell
python C:\BAT\txt_comparator.py lyrics.txt subtitles.srt
~~~

An explicit Python invocation works too.

~~~powershell
python C:\BAT\txt_comparator.py lyrics.txt subtitles.srt
~~~

The default is equivalent to the following.

~~~powershell
python C:\BAT\txt_comparator.py lyrics.txt subtitles.srt --fix 2 via 1 with punctuation 1
~~~

File 1 supplies preferred words and punctuation. File 2 receives accepted corrections.

### Transcription Reconciliation Process

How to fix an inaccurate transcription (file 2) from an accurate reference (file 1).

1. Confirm the file order was correct (good file first, bad file last).
2. Inspect the red/green comparisons.
3. **Proposed** is the result that will be saved.
4. Tab and Shift-Tab move you between review sections.
5. Choose corrections with individual keys (0–9, a–z). Space toggles the entire section. + toggles all corrections that add new text. P toggles punctuation-only corrections.
6. Press y or n to save or skip the selected proposals in the displayed batch.
7. Press U to undo the last applied batch.
8. In the event of a key collision, use Shift+Key. If n selects a correction, capital N still answers No. The same rule applies to U and P and the other command keys.
9. Inspect the comparison reread from disk after review ends.

## Manual editing

E or T opens a single-line editor prefilled with the complete Proposed text. Move the cursor, use Home/End, insert, delete, and use the editor's standard bindings to make the desired correction.

| Key inside editor | Effect |
| --- | --- |
| Enter | Return the draft to the preview |
| Escape | Cancel editing and return to review |
| Ctrl+C / Ctrl+D | Quit through the application's binding |

Ordinary selector and category keys become typed characters while editing.

Editing alone does not save. Return to the preview and press Y. Manual edits can deliberately remove words even when -id was omitted.

The editor uses normalized continuous lyric text. Its content can span several original subtitle text lines. Save logic maps changes back to existing text positions. Highly divergent manual changes spanning cues can fail verification.


## Installation and packaging

All comparator application code is embedded in one Python file. This includes reconciliation, column rendering, and the rainbow-divider dataset.

Installed dependencies are still required.

| Dependency | Purpose |
| --- | --- |
| Python 3.10 or newer recommended | Runtime matching the development environment |
| wcwidth | Unicode terminal-cell widths and wrapping |
| prompt_toolkit | Interactive review, immediate keys, editing, and completion prompt |

~~~powershell
python -m pip install prompt_toolkit wcwidth
~~~

Missing required libraries are detected at startup. The program asks for consent before running pip with the current Python interpreter. Declining, unavailable input, installation failure, or a dependency that still cannot import stops startup with an error.

Markdown viewers supporting inline HTML styles show this guide’s color accents. Other viewers may display plain text.

Interactive review needs a real console. Unicode, ANSI colors, and true-color terminal support give the intended display.

## Inputs and file roles

Files receive one-based numbers in command-line order.

| Role | Default | Purpose |
| --- | --- | --- |
| Wording source | File 1 | Supplies preferred words and punctuation/formatting |
| Target | File 2 | Receives accepted changes |
| Punctuation source | Wording source | Contributes punctuation for matched words |

At least two inputs are required. Target and wording source must be different valid file numbers. Punctuation may come from either of those or another input.

Inputs are UTF-8, optionally with a UTF-8 BOM. Files with .srt extensions receive subtitle filtering, without regard to extension case. Other extensions and extensionless temporary files are ordinary text.

Quote paths containing spaces and shell-sensitive characters.

### Reversing file order

~~~powershell
python C:\BAT\txt_comparator.py truth.txt transcription.srt --fix 2 via 1
python C:\BAT\txt_comparator.py transcription.srt truth.txt --fix 1 via 2
~~~

Both use the TXT to correct the SRT. The target number comes first.

### Separate punctuation authority

~~~powershell
python C:\BAT\txt_comparator.py words.txt target.srt punctuation.txt --fix 2 via 1 with punctuation 3
~~~

File 1 supplies words. File 3 contributes leading/trailing punctuation where its words match the wording source. Unmatched authority words retain their own punctuation.

This is matching-based punctuation transfer. It does not provide a general grammar or typography engine.

## Command reference

| Option or phrase | Effect |
| --- | --- |
| --fix TARGET [via] SOURCE | Select target and wording source |
| Fix TARGET [via] SOURCE | Alternative case-insensitive form |
| with punctuation NUMBER | Select punctuation authority |
| --include-deletions | Permit proposals removing unmatched target words |
| -id | Alias for --include-deletions |
| --all | Include matching passages in the initial comparison |
| -hi, --hi, --hide-identical-lines | Initial comparison focused on differences and context |
| --plain | Force one column; initially includes matching passages unless overridden |
| -sf, --sf, --show-filenames | Compatibility options; filenames are already shown |
| --key, -key | Compatibility options for the filename key |
| -h, --help | Print usage and exit |
| -C, --comparison-only | Compare and exit without reconciliation |
| --unit-tests | Run the internal regression test and exit |

### Flexible fix phrases

Fix and --fix are case-insensitive. The word via is optional.

~~~powershell
python C:\BAT\txt_comparator.py truth.txt target.srt --fix 2 1
~~~

Accepted punctuation phrases include these forms.

~~~text
with punctuation 1
with puncutation 1
withpunctuation 1
withpuncutation 1
withpunctuation1
withpuncutation1
~~~

The phrase may occur before or after the fix phrase, or alone. Explicit punctuation selection overrides the implicit default.

A quoted complete phrase works.

~~~powershell
python C:\BAT\txt_comparator.py truth.txt target.srt "Fix 2 via 1 withpuncutation 1"
~~~

### Display option precedence

The initial display defaults to differences with context. Display flags are processed in order. The last --all or -hi controls inclusion of matching passages. --plain determines the initial default and forces one column.

The final comparison always focuses on remaining differences, including when --all was used initially.

### Comparison without review

Use -C or --comparison-only to display differences and exit without entering reconciliation.

~~~powershell
python C:\BAT\txt_comparator.py truth.txt target.srt -C
python C:\BAT\txt_comparator.py truth.txt target.srt --comparison-only
~~~

Redirected standard input also skips interactive editing.

### Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Normal completion, including differences, skipped review, or ordinary quitting |
| 1 | Handled argument/read/save error or failed internal regression test |
| Other nonzero result | Uncaught exception, interruption, or interpreter failure may terminate the process |

Differences alone do not produce a nonzero status.

## Reading the comparison

The key prints each full input path, colored number, and [line break reference] beside the layout reference.

When token sequences match, the program prints the following and exits before the normal key/display.

~~~text
No word or punctuation differences found.
~~~

Whitespace and final newline differences alone are ignored.

### Rows, colors, and columns

File 1 is red and file 2 is green. Further inputs use additional colors.

Each yellow heading introduces a comparison unit with the versions vertically paired. Matching tokens are faint. Changed tokens are emphasized. One blank row separates pairs. Empty versions are omitted. Unmatched content is displayed as a clump with continuation indentation.

Headings use projected reference-line ranges. A range can span wording originally split across several timed cues.

Units fill columns from top to bottom and then continue in the next column. Read down the first column, then move right. Units remain together. Up to four columns fit according to width and content. --plain forces one.

Long sections prefer splits at shared-token boundaries. Oversized words can wrap at terminal-cell boundaries when required by narrow output.

### Numbering

| Location | Meaning of circled markers |
| --- | --- |
| Filename key / normal comparison | Input file numbers |
| Reconciliation preview | Baseline, Proposed, and Current view numbers |

Review view ❸ is the target's Current text. It does not imply that a third input is being edited.

### Final comparison

After review ends normally or through Q, inputs are reread from disk. Remaining differences use an alternate bright palette and bold/blinking emphasis. Matching wrapped pairs are suppressed.

A handled save exception exits through the error path before the normal final comparison.

## Reading reconciliation

~~~text
✪ Line 3/12, target source line 81
 ❶ Baseline: The lantern glows.
 ❷ Proposed: The lantern glows.
 ❸ Current:  The lantern glows
   Changes:  1: glows→glows.
~~~

This example adds a period.

| View | Meaning | Base color |
| --- | --- | --- |
| Baseline | Corresponding authority wording | <span style="color:#e46b6b">Red</span> |
| Proposed | Target after current selections | <span style="color:#64c987">Green</span> |
| Current | Existing target wording | <span style="color:#e7af55">Muted amber</span> |

<span style="color:#64c987"><strong>Y saves Proposed.</strong></span> The Changes legend reads **Current → Proposed**, or **before → after**.

| Legend | Meaning |
| --- | --- |
| old→new | Replace existing target wording |
| +new words | Insert wording |
| −old words | Remove wording |
| A→a | Change capitalization |
| word,→word | Remove comma |

Long legend entries can be truncated with an ellipsis. Inspect the preview or prefilled editor for full context.

Changed baseline/current spans use yellow-toned highlighting, and proposed replacements use bright yellow. Shared text is faint. Punctuation-only changes emphasize changed marks with bold and blink. Case-only changes emphasize changed letters with bold, blink, and a slightly different color.

### Review headings

Line 3/12 is the third generated review record among twelve. It is unrelated to SRT cue number 3.

Target source line 81 refers to the original target file, including identifiers, timestamps, comments, and blanks. Coordinates remain based on the session's original content.

Records project complete baseline lyric lines onto target text. One record can span several cue text lines. Multiple records can reference the same original source line.

### Approving displayed sections

The screen shows up to four sections. Tab selects the section you want to adjust. The question counts sections whose Proposed wording differs from Current.

Y saves the displayed selections together. N skips them. The permanent Answer line records what was saved or skipped so you can check scrollback later.

## Keyboard reference

Commands act immediately during review. Y and N do not need Enter.

| Key | Action |
| --- | --- |
| Tab | Next displayed section |
| Shift+Tab | Previous displayed section |
| Y | Apply selected proposals in the batch |
| N | Skip pending proposals in the batch |
| Enter | Skip the batch |
| U | Undo the last applied review batch and return to it |
| Space | Toggle all pending automatic corrections in the selected section |
| + | Toggle word additions in the selected section |
| P / Shift+p | Toggle punctuation-only suggestions in the selected section |
| E or T | Edit the selected Proposed text in a prefilled editor |
| 1–9, 0, a–z | Toggle one correction on the active selector page |
| Page Down / Page Up | Next / previous selector page |
| Q | Quit review and show the final comparison |
| Ctrl+C / Ctrl+D | Quit through the application's review binding |

### Lowercase selector conflicts

Each page supports 36 individual selectors.

~~~text
1 2 3 4 5 6 7 8 9 0 a b c d e f g h i j k l m n o p q r s t u v w x y z
~~~

Lowercase command aliases work only when that letter is unassigned on the active page. Assigned letters toggle individual suggestions.

Uppercase Y, N, U, E, T, P, and Q always perform their commands. Shift+Y/N in the prompt means uppercase Y/N.

For example, lowercase p selects the 26th correction when enough suggestions exist. Uppercase P remains the punctuation command.

Selectors are page-local. Category toggles act across every selector page in the selected section.

## Group toggles

### Word additions with +

If every addition is selected, + disables the whole additions group. Press again to enable it. If the group is partially selected, + enables all additions.

The category includes insertions containing word characters whose old text is empty or whitespace. These normally appear as +wording in the legend.

| Change | Category |
| --- | --- |
| +extra words | Additions |
| +, | Punctuation |
| word→word, | Punctuation |
| word,→word | Punctuation |
| word→Word | Other |
| flower bed→flowerbed | Other |
| going→goin’ | Other |

### Punctuation-only edits with P

P toggles edits whose sequences of Unicode word runs are identical before and after. This covers punctuation additions, removals, and replacements.

Capitalization remains significant. A combined word→Word, edit is outside the punctuation-only group.

P selects or deselects whole punctuation-only suggestions. Older descriptions of P as a general punctuation-preservation mode describe previous behavior. Mixed wording-and-punctuation changes remain selectable individually or through editing.

Classification uses regular-expression word runs. Unusual whitespace-only edits with identical word runs can fall into the punctuation category.

### Whole-section selection and combinations

Space toggles all pending automatic corrections for the selected section. Use individual selectors to refine the selection.

Each section retains selections while you Tab to another. Group toggles update the preview and apply count immediately.

To focus on replacements, select a section, press + to turn additions off, then P to turn punctuation-only edits off. Inspect what remains before applying the batch.

Pressing Space, an individual selector, or a category toggle with matching suggestions clears a manual draft and restores the automatic proposal.

Previously learned decisions can be locked into a proposal separately from pending suggestions. A displayed change can therefore remain after pending edits are deselected.

## Matching rules and safeguards

### Sequence alignment

Matching uses difflib.SequenceMatcher with autojunk disabled, prefix/suffix anchors, and case-insensitive positioning.

The ordinary comparator tokenizes words, contractions, and punctuation. Reconciliation uses whitespace-delimited units and keys that strip surrounding punctuation.

Original characters remain available for exact changes. Capitalization, punctuation, and Unicode differences can still be proposed after positioning matches.

### Long extra passages

The matcher can skip long extra passages and resume at later shared words. TXT words 101–110 can match SRT words 1–10.

MAX_UNANCHORED_SUBTITLE_WORDS is 36. A mismatch containing more than 36 extra source words is excluded from automatic subtitle proposals and the corresponding review baseline. A large excess of unmatched target words is also weak evidence for replacement.

Those passages remain visible in the comparison. The threshold controls proposals rather than imposing a maximum alignment offset. Short missing phrases may still be inserted at existing text anchors.

### Reordered lyric lines

For two-file text/subtitle display, the comparator looks for confirmed swapped lines and builds a temporary reference in subtitle playback order.

Current checks require substantial shared phrases, at least five words and four distinct word keys, plus reciprocal placement evidence or a simple adjacent unique swap. A trailing parenthetical backing vocal can be excluded from matching evidence.

A notice reports the original reference lines paired in playback order. The source file keeps its stored order. Subtitle reconciliation uses the temporary reference as well.

General rearrangements and repeated near-identical lines can remain ambiguous.

### Repeated phrases

A safeguard trims an insertion when the same phrase already sits next to its insertion point. It favors a small missing prefix over duplicating an adjacent refrain.

This remains a heuristic. Repeated lyrics can have several plausible alignments.

### Compound words and speech joins

Clear joins such as flower bed→flowerbed and factory direct→factory-direct can be offered as one correction without enabling deletion of unrelated target words. Neighboring changes can remain separate.

For fragments split across subtitle text lines, the code retains the structural gap and places the complete compound where both cues keep text. Automatic placement is skipped if it would leave a cue empty.

A narrow English-oriented speech heuristic handles some split recognitions such as on her→honored when matching context bounds the correction on one text line. This is a specific rule set rather than a general phonetic model.

### Unknown authority wording

Unknown spans in the wording source cannot justify replacing or deleting known target text. Known authority wording can still correct an unknown target.

Protected question markers include standalone ?, repeated marks, supported Unicode/fullwidth variants, and bracket-wrapped runs such as [?] or [[???]]. Sentence punctuation such as word? remains eligible.

These bracketed markers are case-insensitive.

| Family | Supported markers |
| --- | --- |
| Unclear wording | [inaudible], [unintelligible], [unclear], [unknown], [unrecognized], [undecipherable], [indistinct], [unk], <unk> |
| Missing lyrics | [missing lyrics], [lyrics unknown] |
| Structural labels | [instrumental], [chorus], [intro], [outro] |
| Ambiguous symbols | [xxx], [...], […], [___], [***] |

Other annotations can be treated as literal text. A mixed mismatch containing a protected marker can cause the complete candidate span to be skipped.

### Unicode lookalikes

A narrow mapping normalizes selected Cyrillic lookalikes inside otherwise Latin authority words. Pure Cyrillic and other scripts remain outside that normalization.

A visually identical correction may show a Unicode note containing code points and character names. The authority file itself is preserved.

### Reusing decisions

The session remembers exact substitution decisions and exact whole-line decisions, including manually edited results. A repeated decision can be applied automatically when a later record is reached.

Declined substitutions are remembered as well. Undo restores decision state from the checkpoint being undone.

These decisions last for the run. There is no persistent decision database.

## Subtitle handling

### SRT filtering

For .srt files, timestamps and numeric cue identifiers immediately preceding recognized timing lines are masked. Lines beginning with # after optional leading whitespace are masked too.

Masked lines retain their original character width and line endings so proposed text edits can use original offsets.

A number elsewhere can remain literal text. Malformed timestamp syntax can also remain visible.

### Ordinary text behavior

Other extensions retain comments, numbers, and lines that resemble subtitle metadata. Filtering is extension-driven.

### Timing and structure

The normal subtitle save path edits existing cue text slots, preserving timestamps, identifiers, comments, BOM where present, and structural line endings.

The tool does not retime or synchronize audio, or generate new timed cues. A missing source lyric without a suitable text position may remain a comparison difference.

The TXT can include words absent from the performance. The SRT can include spoken additions absent from the TXT. Review decides which proposals to accept.

## Saves and backups

### Save sequence

For an accepted batch, the implementation performs these steps.

1. Obtain the selected wording and exact approved edits.
2. Convert wrapped compound joins into text-slot edits.
3. Reconstruct the proposed target wording.
4. Compare it with the approved preview after whitespace normalization.
5. Combine it with accepted edits from previous batches.
6. Check that target bytes match the expected disk state.
7. Create and verify a sibling backup.
8. Check again for an external target change.
9. Write the replacement bytes.
10. Read the file back and verify the result.
11. Print a permanent answer receipt.

If ordinary re-alignment cannot reproduce an approved single-line result, a literal character-diff fallback can reconstruct the exact text. That fallback is restricted when line breaks or cue metadata may be involved.

### Backup filenames

~~~text
target.srt.bak.YYYYMMDDHHMMSS.microseconds.replaced-by-txt_comparator.bak
target.srt.bak.20261229123045.123456.replaced-by-txt_comparator.bak
~~~

Timestamps use the machine's local time, including seconds and microseconds to identify the exact save. A filename collision adds collision- followed by a unique identifier before the final extension. Exclusive creation preserves both backups.

A backup contains the target immediately before that overwrite. The earliest backup from a run is useful for restoring the run's initial target.

Approvals, automatically reused accepted decisions, and undo can all create backups. No new write is needed when resulting bytes equal the expected target.

Successful saves suppress routine backup and modified-file announcements.

### External changes and failure boundaries

When another application changes the target between reads or saves, a byte comparison can stop the overwrite. Finish editing in that application, inspect disk content, and restart with fresh inputs.

A preview reconstruction failure occurs before the failing batch is written. Earlier batches can already be saved.

A write/read-back error occurs after a write attempt. Inspect the target, backup, and log to establish disk state.

Writes use direct file writes. There is no atomic rename transaction or exclusive lock. Checks and backups reduce risk but cannot eliminate every race with another writer or operating-system failure.

A pipeline's generated successfully banner can refer to subtitle generation that happened before reconciliation. Assess reconciliation using its own receipts, errors, log, and disk content.

## Undo and recovery

U restores the most recent applied review checkpoint, restores accepted edit and decision state, and returns to its review position.

Undo writes through the same backup mechanism. It is available during review and at the final prompt.

The final bright-green blinking prompt accepts U or Enter for up to eight seconds. Enter finishes. Timeout leaves a steady bright-green completion notice and ends review.

After the program exits, recovery uses the sibling backups. Select the correct backup by timestamp and contents. Preserve the current target before replacing it according to the normal replacement-backup convention.

Undo is a review checkpoint mechanism. Automatically repeated decisions are saved as the program advances and can interact with a checkpoint's earlier saved state.

## Diagnostic logging

### Destination rules

| Condition | Behavior |
| --- | --- |
| C:\logs\txt_comparator exists as a directory | Write there |
| Only C:\logs exists and input is interactive | Ask whether to create the subfolder or use temp |
| User answers y or yes | Create the subfolder and log there |
| User declines or leaves the question unanswered | Use the system temp directory |
| C:\logs is absent | Use the system temp directory |
| Preferred log cannot be opened | Report the problem and attempt temp |

No routine startup log-path announcement is printed. The folder-creation question and logging errors can still appear.

A log is opened when interactive reconciliation begins. The no-differences early exit and ordinary noninteractive comparison do not normally create logs.

Each run gets a unique UTF-8 JSON Lines file named txt_comparator-<unique suffix>.jsonl. Each line contains one JSON object. Writes are flushed after each event.

### Event reference

| Event | Fields / meaning |
| --- | --- |
| start | Absolute target path, source/target numbers, deletion setting, original target SHA-256, script path and SHA-256 |
| decision | Batch answer and target source-line numbers |
| verify_line | Baseline, Current, approved result, reconstructed result, original offsets, offered/selected/planned/write edits, and match result |
| write_started | Edits about to be written |
| write_verified | Source lines whose changes passed save/read-back verification |
| undo | Whether the undo restored different bytes |
| failed | Exception traceback |
| finished | Reconciliation returned normally |

Finished can follow Q or a run with no eligible corrections. It does not mean every proposed edit was applied.

The script hash is computed from the runnable file on disk when reconciliation starts. If a process loaded older code before that file was replaced, this hash alone cannot prove which code objects are already in memory.

### Locating and reading logs

~~~powershell
Get-ChildItem -LiteralPath 'C:\logs\txt_comparator' -Filter 'txt_comparator-*.jsonl' |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 10 FullName, LastWriteTime, Length
~~~

For temp fallback, use the following.

~~~powershell
Get-ChildItem -LiteralPath $env:TEMP -Filter 'txt_comparator-*.jsonl' |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 10 FullName, LastWriteTime, Length
~~~

~~~powershell
Get-Content -LiteralPath 'C:\logs\txt_comparator\txt_comparator-example.jsonl' |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object event -In 'verify_line', 'write_started', 'write_verified', 'failed'
~~~

### Diagnostic scope

A failed reconstruction event records the exact approved and reconstructed strings plus the responsible edit spans. This supports diagnosis beyond screenshots.

Logs contain lyric text and local paths. Retain the relevant input and pre-save backup with a log when reporting a problem.

Logs are not complete session replays. They do not snapshot every input, record every keystroke, or monitor later overwrites by other applications.

There is no rotation or retention limit. Cleanup is manual. A log-write failure is reported and the comparator continues, so later events can be missing.

## Terminal presentation

| Element | Current behavior |
| --- | --- |
| Comparison columns | Up to four, based on width and unit count |
| Review panes | Up to four, approximately one pane per 63 terminal cells |
| Comparison pane width | Capped around 100 cells |
| Vertical dividers | Yellow separators between columns/panes |
| Rainbow rules | Before filename key, before comparison, after comparison |
| Active heading | Inverse colors |
| Heading orange | ANSI_COLOR_ORANGE, falling back to RGB 235,107,0 |
| Current review color | Muted amber, RGB 205,145,45 |
| Virtual alignment spaces | Subtle background RGB 0,0,3 |
| Normal short-variant blinking | Changed runs containing 1–3 words |
| Final remaining differences | Bold/blinking alternate palette |

The embedded rainbow dataset covers widths 1–1000, originating from the CP437 divider files. Wider terminals resample the widest gradient.

Virtual spaces help align related words and punctuation. They are display-only and excluded from saved content. Padding is applied at token boundaries and leading punctuation. Exceptionally long tokens can still wrap to fit.

The review requests true-color output. Actual blink, faint intensity, glyph widths, and color appearance depend on the terminal and font.

Wrapped review continuations are omitted when Proposed and Current match. The editor still opens the full proposal.

## Command recipes

### Correct subtitles from trusted text

~~~powershell
python C:\BAT\txt_comparator.py C:\Lyrics\truth.txt C:\Music\target.srt --fix 2 via 1
~~~

### Include automatic word deletions

~~~powershell
python C:\BAT\txt_comparator.py truth.txt target.srt --include-deletions
~~~

By default, unmatched target words are retained. Manual editing can explicitly remove them regardless of this option. Joins that consume word fragments can qualify as corrections without enabling unrelated deletions.

### Include matching passages initially

~~~powershell
python C:\BAT\txt_comparator.py truth.txt target.srt --all
~~~

### Force one comparison column with changes and context

~~~powershell
python C:\BAT\txt_comparator.py truth.txt target.srt --plain -hi
~~~

### Use a third file for punctuation

~~~powershell
python C:\BAT\txt_comparator.py words.txt target.srt punctuation.txt --fix 2 via 1 with punctuation 3
~~~

Only the chosen target is edited. With several inputs, file order can affect progressive alignment.

### Focus on word substitutions

Start a normal run. For each selected section, use + to deselect additions and P to deselect punctuation-only edits. Review remaining replacements and case changes, refine individual selections, then Y.

These are section controls. There is no command-line switch applying either category toggle to every review section.

### Undo an accidental approval

Press uppercase U at the next review batch or within the final eight-second prompt. Inspect the reopened batch and adjust choices before applying it again.

### Run the internal regression check

~~~powershell
python C:\BAT\txt_comparator.py --unit-tests
~~~

The current internal test checks literal reconstruction of approved repeated wording and parenthetical additions using several examples. It is a focused regression check, rather than full UI/parser/filesystem coverage.

## Troubleshooting

| Symptom | Explanation / next check |
| --- | --- |
| A change looks reversed | Current is before; Proposed is after; the arrow follows that direction |
| Proposed and Current look identical | Check punctuation, capitalization, Unicode notes, and hidden display normalization |
| y toggles an individual suggestion | Use uppercase Y when lowercase y is reserved on the active selector page |
| p toggles one correction | Use uppercase P for the punctuation group |
| + leaves punctuation selected | Punctuation-only additions belong to the P group |
| P leaves a mixed correction enabled | A word/case-and-punctuation change is outside the punctuation-only group |
| No changes selected for this line | Its current proposal matches Current after normalization |
| A missing source line has no proposal | It may lack a reliable timed slot, exceed the unmatched threshold, or be protected/ambiguous |
| A large paragraph is proposed | Inspect matching anchors and repeated phrases; deselect additions or use the editor |
| An unwanted word fragment remains | Inspect the full join preview, use E/T, and retain the diagnostic log |
| Fewer than four columns appear | Width, content count, and layout rules constrain the count |
| Horizontal space remains | Comparison widths are capped and there are at most four columns |
| Blink cannot be seen | Terminal rendering may ignore ANSI blink |
| Blue virtual spaces are too visible | Check true-color support and VIRTUAL_SPACE_BACKGROUND |
| No word or punctuation differences found | Token sequences match; whitespace-only differences are ignored |
| No eligible corrections | Visible differences were excluded by proposal filters or placement rules |
| Interactive input unavailable | Standard input is redirected, piped, or not a terminal |
| No Windows console found | prompt_toolkit cannot access a usable console |
| Could not reproduce the approved text | The failing batch was rejected before writing; inspect verify_line and failed events |
| File changed outside this session / before saving | Target bytes changed unexpectedly between checks |
| Saved contents could not be verified | A write was attempted but read-back differed; inspect target and backup |
| Wrapper prints generated successfully after an error | That message can refer to another pipeline stage; inspect the comparator result |
| Target changes after verified save | Check the path, timestamps, backups, and later pipeline stages |
| UTF-8 decode error | Inspect input encoding and convert through the established workflow |
| Missing wcwidth / prompt_toolkit | Install into the interpreter actually running the file |
| Editing a former helper has no effect | Runtime application modules are embedded in txt_comparator.py |

### Reporting a problem

Include the exact command, target path, relevant diagnostic log, answer receipt, and full Current/Proposed wording. Keep the source input and pre-save backup when available.

For failed saves, the log's approved and reconstructed values are especially useful. Screenshots can show the failed check while leaving its exact internal cause uncertain.

### Checking whether an approval reached disk

1. Locate the target named in the filename key and start event.
2. Read the permanent Answer receipt.
3. Inspect write_started and write_verified events for the batch.
4. Compare the target with its immediately preceding backup.
5. Check for later pipeline writes or manual edits.

A saved result follows Proposed. For example, a goin’→going legend means accepting Y writes going.

## Maintenance reference

### Embedded application modules

The runnable registers itself as txt_comparator when started as a script. It creates the divider, renderer, and reconciliation modules in memory and executes their embedded source strings.

Those module names remain visible in imports and tracebacks. They do not require separate application files.

The embedded modules point __file__ at the runnable. Synthetic traceback names can add a suffix identifying the embedded component.

### Updating the single file

Edit the relevant embedded source in txt_comparator.py. Source strings use escaped concatenated literals, so changes must remain valid in the outer Python program and in the embedded module.

Creating an old helper file alongside the runnable does not change the embedded implementation.

Synchronize the workspace and active C:\BAT copy when deploying. Follow the sibling-backup convention and disclose every changed C:\BAT path.

### Settings defined in code

| Name | Current value | Purpose |
| --- | --- | --- |
| CONTEXT | 4 | Comparison context tokens |
| MAX_GROUP_TOKENS | 28 | Preferred comparison section size |
| maximum_number_of_words_to_blink | 3 | Short changed-run blink threshold |
| MAX_UNANCHORED_SUBTITLE_WORDS | 36 | Long unmatched subtitle proposal safeguard |
| CHANGE_KEYS | 1234567890abcdefghijklmnopqrstuvwxyz | Selector order |
| VIRTUAL_SPACE_BACKGROUND | RGB 0,0,3 | Display-only padding color |
| ANSI_COLOR_ORANGE environment variable | Optional | Review heading color override |

These settings are implementation details. The current command line does not expose options for changing them.

### Verification after changes

Use --help and --unit-tests, then verify the changed behavior through its normal entry point.

Save changes need an approved batch check with preserved cue metadata and an exact before/after result. Key changes need active-section behavior, lowercase selector conflict checks, and a second press that restores a toggled group.

The internal regression test is narrow. Passing it alone does not verify all reconciliation behavior.

## Limitations

- Matching uses sequence algorithms and specific safeguards. It does not listen to audio or interpret lyric meaning.
- Repeated, reordered, missing, and divergent wording can admit several alignments.
- The preferred TXT can include lyrics absent from a live performance.
- SRT recognition depends on current extension and timing patterns.
- There is no automatic retiming or new cue creation.
- Punctuation authority operates through matched words.
- Mixed case/word/punctuation changes can remain outside punctuation-only toggles.
- Category toggles act on pending suggestions in the selected section.
- Learned exact decisions can apply later in the same run.
- Automatic-selection toggles reset manual drafts.
- Unusual joins and manual changes spanning cues can fail verification.
- Direct writes leave a concurrency window despite backup and byte checks.
- Backups and diagnostic logs accumulate until managed externally.
- Logs cannot establish every change made later by another application.
- Font, terminal width, color support, and blink support affect rendering.
- Failures outside handled error classes can surface as Python tracebacks.
