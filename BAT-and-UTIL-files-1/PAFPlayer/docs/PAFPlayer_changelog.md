# PAFPlayer changelog

## V847 — January 2, 2027

Add interactive FFmpeg self-bootstrapping: when `ffmpeg.exe` or `ffplay.exe` is missing at interactive startup (or when running `PAFPlayer --setup-ffmpeg` with no arguments), PAFPlayer asks the user for consent, resolves the latest official Windows x64 LGPL-2.1+ shared build from `BtbN/FFmpeg-Builds` (`checksums.sha256`), verifies its SHA-256 digest and archive paths, installs privately into `runtime/support/ffmpeg/` without modifying `PATH`, and continues playback. Custom `PAFPlayer --setup-ffmpeg HTTPS-ZIP-URL EXPECTED-SHA256` remains supported. [Release notes](../releases/PAFPlayer_v847_ffmpeg_self_bootstrap_release_notes.md).

## V846 — January 2, 2027

Replace GPL `mutagen` completely with TagLib 2.3.2 (`runtime/support/taglib/tag_c.dll`, static TagLib core elected under MPL-1.1 + static zlib 1.4 + `/MT`) loaded dynamically via `ctypes` (`src/PAFPlayer_taglib.py`, bundled into `PAFPlayer.py`). Migrated `src/PAFPlayer_playlist_window.py` and all direct `PAFPlayer.py` call sites (playlist history fallback, ReplayGain fallback, MP3 duration reconciliation, Alt+3 raw ID3v2 frame browser, V32 embedded lyrics read/write, front-cover extraction, readiness checks, and tests). Added reproducible DLL builder (`tools/build_taglib_dll.py`), `THIRD-PARTY-NOTICES.md`, proprietary All Rights Reserved `LICENSE`, FFmpeg LGPL/GPL redistribution compliance docs, and `tests/test_taglib_metadata.py`. [Release notes](../releases/PAFPlayer_v846_taglib_and_licensing_release_notes.md).

## V845 — January 2, 2027

Remove the `squeezing` Emojimaxx substitution. [Release notes](../releases/PAFPlayer_v845_remove_squeezing_emojimaxx.md).

## V844 — January 1, 2027

Apply the current root Emojimaxx TODO entries: remove the listed ambiguous substitutions, use paired theater masks for `masks`, and add the Christmas-tree `tannenbaum` mapping. [Release notes](../releases/PAFPlayer_v844_emojimaxx_cleanup_release_notes.md).

## V843 - January 1, 2027

- Recover Waveshare displays from an unresponsive swarm leader by trying the configured PAFPlayer host and LAN discovery, with a timed peer retry. Add a display Settings button that asks PAFPlayer to update that display through the existing digest-verified fleet OTA path.

## V842 - December 31, 2026

- Add `#restart` to reopen the current player with the saved playback session. Hash commands show a gray completion preview, with Tab cycling matches and Enter running the displayed command.

## V841 - December 30, 2026

- Web Config now groups MilkDrop 3, Windows media, Lock Screen, Screensaver, Windows tray, Desktop Background, Discord, Matter, Last.fm, MonkeyMote, Steam and Waveshare Frame under Integrations. The MilkDrop tab controls copying local lyrics to its cache and reports Windows media status. Existing settings are retained; MilkDrop export defaults on for existing installations.

## V840 - December 30, 2026

- Fix Windows media publishing with PyWinRT by awaiting the session manager inside a Python coroutine. This prevents repeated publication failures and lets Windows apps receive the playing track.

## V839 - December 30, 2026

- Set album artwork independently on each Windows monitor and restore previous wallpapers when the feature stops. Add the Desktop Background tab, monitor and crop settings, tiling and edge fills, color controls, and layout profiles. [Release notes](../releases/PAFPlayer_v839_multi_monitor_wallpaper.md).

## V838 - December 29, 2026

- Clear unwanted taskbar attention when the playlist editor opens automatically at startup.

## V837 - December 29, 2026

- Fix new attrib.lst records so the Marked comment starts after a blank line in the generated header. Add a timing advance and report measured full-refresh latency separately, plus inline Waveshare fleet controls, screen screenshots, 40 artist/title throb types and StackChan PC-face aliases.

## V835 - December 28, 2026

- MilkDrop uses an existing .lrc first. Otherwise PAFPlayer exports its loaded lyrics, including SRT sidecars and embedded lyrics, as LRC. Plain embedded lyrics use estimated timing. Existing cache entries are preserved.

## V834 - December 27, 2026

- When Windows media publishing is enabled, PAFPlayer copies a matching local LRC sidecar into the MilkDrop lyrics cache before publishing the track. It preserves existing cache files. Use the Song only Windows media title format for clean lyrics lookup.

## V833 - December 27, 2026

- Add per-screen reboot and forced app update controls, automatic fleet discovery and a companion service that preserves ongoing playback. [Release notes](../releases/PAFPlayer_v833_waveshare_fleet_controls.md).

## V832 - December 21, 2026

- Align the SRT preview regression test with the player’s exact-path refresh behavior. [Release notes](../releases/PAFPlayer_v832_srt_editor_refresh_test_alignment.md).

## V831 - December 21, 2026

- Refresh the SRT editor with PAFPlayer colors, clearer cue and playback panels, readable timestamp fields, and direct save shortcuts. [Release notes](../releases/PAFPlayer_v831_srt_editor_refresh.md).

## V830 - December 21, 2026

- Retain the last usable YouTube picture while the same browser window is in the background, reject near-black captures, and tolerate brief window detection failures. [Release notes](../releases/PAFPlayer_v830_youtube_frame_retention.md).

## V829 — December 21, 2026

- Show periodic foreground YouTube browser screenshots on the Waveshare, with VLC taking precedence. [Release notes](../releases/PAFPlayer_v829_youtube_waveshare_frames.md).

## V828 — December 21, 2026

- Waveshare 7B firmware v1.0.25 gives the title the full header width, wraps long titles, places the clock at the lower right, and shifts the header colors toward magenta. [Release notes](../integrations/waveshare-7b/releases/PAFPlayer_Waveshare_7B_v1.0.25_release_notes.md).

## V827 — December 21, 2026

- Send local time to the Waveshare clock. [Release notes](../releases/PAFPlayer_v827_waveshare_local_clock.md).

## V826 — December 21, 2026

- Verify the FFmpeg cover fallback with a JPEG marker check. [Release notes](../releases/PAFPlayer_v826_waveshare_artwork_compatibility.md).

## V825 — December 21, 2026

- Filter near-black VLC frames in FFmpeg and prepare upcoming artwork when Pillow is unavailable. [Release notes](../releases/PAFPlayer_v825_waveshare_movie_frame_filter.md).

## V824 — December 21, 2026

- Prefetch upcoming Waveshare artwork, report VLC duration and skip near-black samples. [Release notes](../releases/PAFPlayer_v824_waveshare_movie_and_playlist.md).

## V823 — December 21, 2026

- Support older FFmpeg builds for VLC stills and refresh the still after smaller seeks while paused. [Release notes](../releases/PAFPlayer_v823_vlc_waveshare_frames.md).

## V822 — December 21, 2026

- Show a new still from a local VLC video on the Waveshare about every five seconds, alongside synced subtitles. [Release notes](../releases/PAFPlayer_v822_vlc_waveshare_frames.md).

## V821 — December 20, 2026

- Show subtitles from local VLC movies on the Waveshare and restore PAFPlayer lyrics when VLC stops. [Release notes](../releases/PAFPlayer_v821_vlc_waveshare_subtitles.md).

## V820 — December 20, 2026

- Add a session toggle and color emoji sprites for the Waveshare reverse Emojimaxx experiment. [Release notes](../releases/PAFPlayer_v820_waveshare_reverse_emojimaxx.md).

## V819 — December 20, 2026

- Serve the Waveshare a full-size artwork composition using the spectrogram cover and related images. [Release notes](../releases/PAFPlayer_v819_waveshare_artwork.md).

## V818 — December 20, 2026

- Add the Waveshare Frame Integration tab with a reverse Emojimaxx browser preview. [Release notes](../releases/PAFPlayer_v818_waveshare_frame_preview.md).

## V817 — December 19, 2026

- Answer Waveshare display discovery broadcasts while the LAN web player is running on port 666. [Release notes](../releases/PAFPlayer_v817_display_discovery.md).

## V816 — December 19, 2026

- `#shuffle` and `#historicalshuffle` explicitly enable historical shuffle and immediately save it, including while paused and after temporary CLI overrides. `#shufflenext` retains cycling behavior.
- Add `--raw-lrc-highlighting`, `--lrc`, and `--srt`, using the existing raw column renderer. Add persistent `--set-raw-srt-highlighting=on|off` and `--set-raw-lrc-highlighting=on|off`; both default on in simple previews, preferring SRT then LRC.
- [Release notes](../releases/PAFPlayer_v816_historical_shuffle_raw_lyrics.md).

## V815 — December 18, 2026

- Added `#learned` and `#l` as aliases for the existing Ctrl+Alt+L mark-learned action. [Release notes](../releases/PAFPlayer_v815_hash_learned_aliases.md).

## V814 — December 18, 2026

- Add curated romanized Japanese Emojimaxx mappings. [Release notes](../releases/PAFPlayer_v814_romanized_japanese_emojimaxx.md).

## V813 — December 15, 2026

- Reduced the web player’s title and karaoke lyric scaling so the live interface stays compact and usable on wide screens instead of expanding into an oversized banner.
- [Release notes](../releases/PAFPlayer_v813_web_layout_scale.md).

## V812 — December 14, 2026

- Untimed lyric cues now estimate their display duration from line length, then fade and expire instead of remaining stuck for the fixed maximum interval. The same estimate is used by console, title, browser timeline, and emphasis timing.
- [Release notes](../releases/PAFPlayer_v812_untimed_lyric_expiry.md).

## V811 — December 10, 2026

Keep one column of forward context in the raw SRT preview when the subtitle
content is wider than the terminal. The active cue only reaches the rightmost
visible column at the end of the column sequence.
[Release notes](../releases/PAFPlayer_v811_raw_srt_forward_context.md).

## V810 — December 9, 2026

Upgrade the pinned and bundled fontTools package to 4.60.2 for CVE-2025-66034.
Verify glyph fallback and floating-lyric rendering against the patched library.
[Release notes](../releases/PAFPlayer_v810_fonttools_security_update.md).

## V809 — December 8, 2026

Accept and preserve standalone # comment blocks in the internal SRT editor,
without counting them as cues. Retain literal # lyric lines inside timed cues
and keep existing invalid-interval repair behavior.
[Release notes](../releases/PAFPlayer_v809_commented_srt_editor.md).

## V808 — December 8, 2026

Show effective PAFPlayer tags and playlist in local/remote tray hover cards,
compact tooltips and track viewer summaries/tag tables. Publish background
attribute results with stale-track protection and push changes to clients.
[Release notes](../releases/PAFPlayer_v808_tray_tags_playlist.md).

## V807 — December 8, 2026

Add Mark as learned to local and remote tray menus. Queue the existing learned
action on the main player so attrib.lst editing occurs only on the server.
Gate the remote menu item on server support, connection and current track.
[Release notes](../releases/PAFPlayer_v807_tray_mark_learned.md).

## V806 — December 8, 2026

Fix floating-lyrics Autosize by reserving outline space before wrapping, then
balancing line widths at word boundaries. Split only overlong words and keep
display clusters intact. Correct above-line solution-label spacing.
[Release notes](../releases/PAFPlayer_v806_balanced_floating_lyrics.md).

## V805 — December 8, 2026

Add Ctrl+Alt+E for the internal subtitle editor while retaining Ctrl+E external
editing. Distinguish son/daughter and inflections. Remove the six requested
Emojimaxx mappings: written, singer, volume, fool, finding and bloom.
[Release notes](../releases/PAFPlayer_v805_subtitle_shortcut_emojimax_curation.md).

## V804 — December 8, 2026

Measure playlist editor geometry from DPI-scaled controls and fonts, reserve
footer space, and add horizontal scrolling. Show dragged track names and a
drop-position marker, with Escape/outside-drop cancellation and stale-snapshot
protection.
[Release notes](../releases/PAFPlayer_v804_playlist_layout_drag_preview.md).

## V803 — December 7, 2026

Include pinned fontTools in the core runtime and runtime import verification;
require it in readiness checks so artwork font fallback can detect unsupported
Emojimaxx arrows. Repair the current runtime dependency.
[Release notes](../releases/PAFPlayer_v803_artwork_font_coverage_runtime.md).

## V802 — December 7, 2026

Correct misleading missing-PyWinRT status: identify the failed import or actual
exception and label the optional Windows media-controls publisher separately
from the Lock Screen companion.
[Release notes](../releases/PAFPlayer_v802_accurate_windows_media_status.md).

## V801 — December 6, 2026

Show an eight-cell HUD progress bar while neighboring playlists are checked
after F2 rename. If repair is still running at song end, playback advances
while the serialized worker continues.
[Release notes](../releases/PAFPlayer_v801_rename_repair_hud_progress.md).

## V800 — December 6, 2026

Keep F2 rename responsive by repairing the active playlist synchronously and
serializing neighboring-playlist repairs on a bounded background worker. Show
the background state in the HUD and invalidate prepared successor data after
the playlist path changes.
[Release notes](../releases/PAFPlayer_v800_nonblocking_f2_playlist_repair.md).

## V799 — December 6, 2026

Show external folder artwork in the tag editor when a track has no embedded
cover. Prefer embedded art and label the preview source clearly.
[Release notes](../releases/PAFPlayer_v799_tag_editor_folder_art_preview.md).

## V798 — December 5, 2026

Treat a missing exact-stem SRT as a normal `--raw-srt-highlighting` fallback and
keep it off the console. Also keep refused primary-player IPC during interrupt
cleanup out of the console while retaining the diagnostic trace.
[Release notes](../releases/PAFPlayer_v798_quiet_expected_fallbacks.md).

## V797 — December 5, 2026

On Ctrl+C/Ctrl+Break in a simple preview, request primary playback explicitly
and wait for the owner's playing-state acknowledgement before returning to the
prompt. This also resumes a primary which was paused before the preview. Report
unreachable, old, or unresponsive peers instead of silently treating release as
successful playback. Normal preview completion retains its existing restore rule.
[Release notes](../releases/PAFPlayer_v797_simple_interrupt_resume_ack.md).

## V796 — December 1, 2026

Accept `.mp4` media at the shared direct-file, playlist, folder, search, and drop
gate so FFmpeg can decode its audio stream, including the reported AC-3 5.1 test
file. Make Alt+3 open the current song in the playlist window's canonical tag
editor. Add saved/default and per-run playlist-window startup controls, defaulting
to visible. Prefer four raw-SRT columns over three when both fit equally well.
Add Alt+F6 for `#esrt`, move processing-previous to Alt+Shift+F6, support limited
plain-lyrics editing when no SRT exists, and regenerate LRC via a runtime-frozen
converter with a validated six-month GitHub update check.
[Release notes](../releases/PAFPlayer_v796_mp4_tag_editor_playlist_window_and_srt.md).

## V795 — November 30, 2026

Fix the raw-SRT renderer to split the tightened timestamp heading on `➜ `.
V793 removed the space before the arrow but left this renderer on the old
delimiter, causing `not enough values to unpack` during preview rendering.
[Release notes](../releases/PAFPlayer_v795_srt_arrow_render_split.md).

## V794 — November 30, 2026

Initialize the seek/resume process cleanup sentinel before entering the
protected playback setup. This prevents an early `--simple` preview startup
failure from being masked by an `UnboundLocalError` in final cleanup.
[Release notes](../releases/PAFPlayer_v794_simple_preview_cleanup_sentinel.md).

## V793 — November 30, 2026

Tighten raw-SRT timestamp headings by removing the space immediately before the
`➜` arrow, while retaining the separating space after it.
[Release notes](../releases/PAFPlayer_v793_tight_srt_timestamp_arrow.md).

## V792 — November 30, 2026

Accept `.dtshd` and `.dts` in the shared audio extension list so DTS-HD/DTS files
reach the existing decoder from direct paths, playlists, folders, searches, and
drops. Verified a silent decode of the reported DTS-HD MA eight-channel file.
[Release notes](../releases/PAFPlayer_v792_dts_hd_audio_input.md).

## V791 — November 30, 2026

When the background lyrics monitor detects a changed SRT on disk, carry the
new SRT text with the parsed cues. The playback owner now rebuilds the inline
raw-SRT preview from that same text, reflows the compact panel when needed,
and force-renders it immediately alongside the existing karaoke/artwork/web
timeline refresh.
[Release notes](../releases/PAFPlayer_v791_live_srt_preview_refresh.md).

## V790 — November 29, 2026

Add optional experimental Matter smart-home integration using pinned Matter.js
and a checksum-verified portable Node runtime. Add a local Matter configuration
tab, private commissioning/storage, native Speaker volume/mute, virtual playback
and song-preference endpoints, authenticated CLI handoff, lifecycle management,
allowlisted custom commands, and BAT helpers. Document Google's development and
certification restrictions and the remaining real-controller testing.
[Release notes](../releases/PAFPlayer_v790_optional_portable_matter.md).

## V789 — November 29, 2026

Align raw SRT cue numbers, display them with ANSI faint, use the `➜` arrow,
and shorten timestamps consistently across the entire file without changing the
SRT. Let a Ctrl+Break-stopped `--simple` preview finish releasing its pause
leases so the previously playing main instance resumes. [Release notes](../releases/PAFPlayer_v789_aligned_compact_timestamps_and_preview_exit.md).

## V788 — November 29, 2026

Hide `#` source comments in the raw SRT preview. Put each cue's timestamp and
lyric on the same row when they fit, and distribute short cues across columns
so the simple-mode panel reserves less height. [Release notes](../releases/PAFPlayer_v788_one_line_subtitle_columns.md).

## V787 — November 29, 2026

Keep raw subtitles in compact inline columns with at most 12 panel rows,
preserving the calling script output above playback. Combine each cue number
and timestamps into one heading with a single clock and a trailing colon.
Retain headings for empty timed cues. [Release notes](../releases/PAFPlayer_v787_compact_inline_subtitle_columns.md).

## V786 — November 29, 2026

Pulse the Q menu heading and erase the remaining playback area below the final
Done line on quit. Cap raw SRT columns at 48 cells, distinguish start and end
timestamps, add clock and microphone markers, and finish lyric highlighting in
green. Add `#high`, `#vhigh`, `#hi`, and `#vhi` for automatic tallest visualizer
height. Add persistent `#restore` prefix completion with Tab and Enter, using
the existing saved defaults and undo. [Release notes](../releases/PAFPlayer_v786_console_prompts_and_columns.md).

## V784 — November 29, 2026

Add `--raw-srt-highlighting`, an inline `--simple` raw-subtitle panel that packs complete number/timestamp/content cue blocks into columns without orphans. Highlight the active cue from left to right using the same timestamp as playback, and page only at complete cue boundaries when needed. [Release notes](../releases/PAFPlayer_v784_raw_srt_highlighting_release_notes.md).

## V783 — November 29, 2026

Open SRT files with zero-length or reversed cues for repair. Flag the invalid ends, show cue numbers, and select the first affected cue. Save validates every cue before writing or choosing a destination. [Release notes](../releases/PAFPlayer_v783_srt_cue_repair.md).

## V782 — November 29, 2026

Anchor the `--simple` and `--light` HUD to the rows actually reserved below the calling script. Use the live Windows cursor and viewport for positioning. After a resize, reserve fresh space before painting again. [Release notes](../releases/PAFPlayer_v782_inline_preview_anchor.md).

## V781 — November 28, 2026

Store generated track analysis, reversed audio, and compiled playback workers under the system temp directory. Migrate each installation's existing `runtime/cache` on first use, preserving any filename collisions. [Release notes](../releases/PAFPlayer_v781_temp_runtime_cache.md).

## V780 — November 28, 2026

Bundle signed Windows companion V532. Advance the elapsed counter locally from fractional playback samples while loopback reads are pending, and explicitly publish to a single current Windows tile. Upgrade the companion and restart the player to load both parts. [Release notes](../releases/PAFPlayer_v780_lockscreen_timer.md).

## V779 — November 28, 2026

Refresh the active SRT or LRC when a recognized external editor is running and the file changes, using a two-second background check. The internal SRT editor sends saved text directly to the playback owner. Updated timelines propagate to artwork, web, and remote tray clients. Leave “writes” and “polish” literal in Emojimaxx. [Release notes](../releases/PAFPlayer_v779_live_lyric_reload.md).

## V778 — November 28, 2026

Add a nonblocking SRT editor with a read-only lyric-reference tab. F6 marks cue starts against the track clock, optional F7 marks ends, and skipped ends are inferred from the next start. Support the requested `#` aliases, editable cues, Ctrl+Tab, safe SRT saving, and verified backups. [Release notes](../releases/PAFPlayer_v778_srt_editor.md).

## V777 — November 28, 2026

Mirror the fractional progress-bar boundary in backwards mode. Its sub-character fill now grows from the right edge along with the full character segments, including the beat-glow and layered-color variants. [Release notes](../releases/PAFPlayer_v777_reverse_subcell_progress.md).

## V776 — November 28, 2026

Sync the remote lock-screen clock lease from its editable source into the single-file player. Client lock screens can now advance locally for the current track's full duration between pushed playback changes, instead of expiring the extrapolated position after 30 seconds. No recurring status polling was added. [Release notes](../releases/PAFPlayer_v776_lockscreen_clock_lease_sync.md).

## V775 — November 28, 2026

Apply the Emojimaxx review list: square now uses `⬜`; rejected mappings and weekday names remain literal; common first names remain literal except clear emoji words such as Rose; feature uses `🌟` and features repeats it twice by default. Set the default plural repetition count to two, while retaining the `--plural-emoji-count` override. `loved` now renders as the love emoji followed by `d`, and `dancing` as the dance emoji followed by `ing`. [Release notes](../releases/PAFPlayer_v775_emojimax_review_list.md).

## V774 — November 28, 2026

Change the Emojimaxx phrase “no one” from `🚫❶` to the requested `🚫①` glyph. The first TODO entry’s removals (`template`, `simple`, `actions`, `objective`, and `refrain`) were already present and are recorded as completed in `todo-emojimaxx.txt`. [Release notes](../releases/PAFPlayer_v774_emojimax_no_one_glyph.md).

## V773 — November 28, 2026

Make J/INS “enqueue” put selected tracks at the head of the manual next queue, preserving the selected order and overriding shuffle. Newly added files use the same play-next priority instead of random queue placement. Capture Shift around the picker key read so Shift+Enter reliably jumps to the selected track. [Release notes](../releases/PAFPlayer_v773_j_enqueue_and_jump.md).

## V772 — November 28, 2026

When a memory-buffered source is active, backwards mode now explicitly bypasses that forward-only source and plays the prepared reversed audio cache. The original source-time playhead continues backward so timed karaoke follows the audio in reverse. Unbind Ctrl+W from STOP; retain Ctrl+C/Ctrl+Break/Alt+F4 stop handling and document Ctrl+W as ignored. [Release notes](../releases/PAFPlayer_v772_backwards_audio_ctrlw_release_notes.md).

## V771 — November 28, 2026

Preserve original whitespace-only chunks verbatim during Emojimax rendering instead of sending them through karaoke styling. This keeps distinct word replacements visibly separated, including radioactive + spider, in terminal and other lyric rendering paths. [Release notes](../releases/PAFPlayer_v771_emojimax_word_spacing_release_notes.md).

## V770 — November 28, 2026

When the main player receives explicit Space or Play while preview leases are active, request each `--simple` client to pause and release its leases before resuming. Remove expired leases from exited preview processes and log acknowledged/failed manual reclaim attempts, avoiding a focus deadlock that could leave the main player stuck paused. [Release notes](../releases/PAFPlayer_v770_simple_focus_manual_reclaim_release_notes.md).

## V769 — November 28, 2026

Decode standard ANSI/VT arrow sequences in the playback key reader as well as legacy Windows console scan codes. This restores Up/Down volume control in `--simple` terminals that deliver ANSI input, while a lone Escape still dismisses overlays normally. [Release notes](../releases/PAFPlayer_v769_simple_ansi_arrow_volume_release_notes.md).

## V768 — November 27, 2026

Replace recurring remote-tray status polling with master-pushed playback-change events. The master notifies one root client, clients relay changes through a binary phone tree, and every client fetches the full current-track and lyric payload once per change before advancing its own lock-screen clock locally. Persist callback registrations so active clients can be re-anchored after a master restart; remove failed branches and rebalance the tree when a later event exposes a client that went offline. [Release notes](../releases/PAFPlayer_v768_event_driven_phone_tree_release_notes.md).

## V767 — November 27, 2026

Reduce each remote tray client’s master status reconciliation from once per second to once every five seconds. Keep the lyric timeline and timestamped clock anchor cached on each client; its local lock-screen publisher advances seconds and timed lyrics independently between reconciliations. [Release notes](../releases/PAFPlayer_v767_client_local_lock_screen_clock_release_notes.md).

## V766 — November 27, 2026

Publish a lightweight playback-clock anchor once per second even when no browser is connected and Discord is not configured. Keep lock-screen time advancing from cached local state without full web-status serialization or repeated client-to-master timeline requests. [Release notes](../releases/PAFPlayer_v766_lock_screen_clock_heartbeat_release_notes.md).

## V765 — November 27, 2026

Pause all other PAFPlayer instances when a keyboard resume starts a paused `--simple` preview. Add lossless cached reverse playback through `#backwards`/`#backward` and `#forward`, reverse karaoke/source timing and progress-bar direction, and document the `#` command feature near the top of the user guide. Keep Ctrl+Alt+B on its existing visualizer action. [Release notes](../releases/PAFPlayer_v765_simple_focus_backwards_audio_release_notes.md).

## V764 — November 27, 2026

Restore one Windows Terminal safety cell after ❶–❿ substitutions. The renderer consumes that cell, leaving the lyric's own separator visible as one gap; contiguous number glyphs receive padding only after the whole run. [Release notes](../releases/PAFPlayer_v764_circled_number_single_gap_release_notes.md).

## V763 — November 27, 2026

Remove terminal-added padding after ❶–❿ lyric substitutions so only the lyric's own whitespace remains. Preserve the unrelated pen-glyph safety spacing. [Release notes](../releases/PAFPlayer_v763_circled_number_spacing_release_notes.md).

## V762 — November 26, 2026

Prime preview audio silently before pausing peers, then acquire focus immediately before releasing output; delay FFplay fallback focus until process launch. [Release notes](../releases/PAFPlayer_v762_late_preview_handoff_release_notes.md).

## V761 — November 26, 2026

Cache unchanged-file metadata/silence analysis across previews and reuse compiled code for isolated audio-worker startup. [Release notes](../releases/PAFPlayer_v761_faster_preview_startup_release_notes.md).

## V760 — November 25, 2026

Erase from the end of the Ctrl+C Playback stopped message to the bottom of the screen, clearing leftover karaoke/progress content. [Release notes](../releases/PAFPlayer_v760_erase_after_interrupt_release_notes.md).

## V759 — November 25, 2026

Resolve preview restore on the audio thread, preserve explicit Pause/Stop intent, and block stale/automatic resume while another preview holds a lease. [Release notes](../releases/PAFPlayer_v759_preserve_main_pause_release_notes.md).

## V758 — November 25, 2026

Recover simple-preview startup by skipping/archiving exited peer registrations, tracing pause coordination, handling overlapping startups without mutual waits, and isolating preview initial/persisted pause state. [Release notes](../releases/PAFPlayer_v758_simple_startup_release_notes.md).

## V757 — November 25, 2026

Avoid artwork re-rendering during position-only dance steps, use 60-Hz deadline scheduling, reuse monitor snapshots, and record aggregated animation pacing diagnostics. [Release notes](../releases/PAFPlayer_v757_smooth_idle_artwork_release_notes.md).

## V756 — November 25, 2026

Clear the X menu after applying the exact multiplier; distinguish Playing from Pending. Keep OpenAI credit history in Web Warnings and logs, escalating only for an enabled, failed DJ chain that uses OpenAI. [Release notes](../releases/PAFPlayer_v756_speed_credit_release_notes.md).

## V755 — November 25, 2026

Use one bottom safety row and coordinate simple-preview pauses with the main player and other previews, preserving prior pause state and nested preview ownership. [Release notes](../releases/PAFPlayer_v755_preview_focus_release_notes.md).

## V754 — November 25, 2026

Accept arbitrary positive finite multipliers in the X menu, preserve their exact value in playback and session state, and retain presets as shortcuts. [Release notes](../releases/PAFPlayer_v754_arbitrary_speed_release_notes.md).

## V753 — November 25, 2026

Prefix post-playback output rows with BIG_OFF, including completion overflow, blank rows, stdout/stderr and interruption/cleanup output; disable the guard when the next track starts. [Release notes](../releases/PAFPlayer_v753_normal_height_stop_release_notes.md).

## V752 — November 24, 2026

Contain RAM-audio HTTP failures across the complete request lifecycle so seek-related disconnects do not splash tracebacks over the console. Preserve expected-disconnect tracing and unexpected-error diagnostics; add the same outer lifecycle protection to the web server. [Release notes](../releases/PAFPlayer_v752_quiet_seek_http_release_notes.md).

## V751 — November 24, 2026

Make X open a direct speed-multiplier menu with Enter, reset and cancel, applying the selected preset through existing playing and paused speed controls. [Release notes](../releases/PAFPlayer_v751_speed_entry_release_notes.md).

## V750 — November 24, 2026

Gate simple-mode global pause gestures when another PAFPlayer process exists in the same Windows session, while preserving focused Space and normal player behavior. [Release notes](../releases/PAFPlayer_v750_simple_global_pause_release_notes.md).

## V749 — November 24, 2026

Preserve console content on Ctrl+C/Ctrl+Break in simple mode, align startup colons directly after the web-server port, and put the resume timestamp on its own Resuming at row. [Release notes](../releases/PAFPlayer_v749_simple_interrupt_startup_alignment_release_notes.md).

## V748 — November 24, 2026

Put automatic support downloads under runtime, migrate root claire_*.py files without losing collisions, and bundle signed native lock-screen companion V531. Publish one-second text changes without redundant badge submissions and tolerate brief LAN timeouts using cached cues. [Release notes](../releases/PAFPlayer_v748_runtime_downloads_lockscreen_release_notes.md).

## V747 — November 24, 2026

Ship pinned Mutagen in the private runtime, verify it during builds, and require it in readiness checks. Remove editor-time downloads and repair this checkout's runtime. [Release notes](../releases/PAFPlayer_v747_runtime_mutagen_release_notes.md).

## V746 — November 24, 2026

Automatically download verified, app-local Mutagen support when the playlist tag editor needs it, including pip-less runtimes. Run setup asynchronously with visible elapsed status and actionable failures, then open the selected file. [Release notes](../releases/PAFPlayer_v746_tag_editor_dependency_release_notes.md).

## V745 — November 23, 2026

Restore one-second lock-screen counter ticks, extrapolate the host's cached audio clock, and let remote lock-screen lyrics follow cached cues through brief status delays. Preserve pause, seek, duration, disconnect, and owner checks. [Release notes](../releases/PAFPlayer_v745_lockscreen_local_clock_release_notes.md).

## V744 — November 20, 2026

Prevent slow remote lock-screen refreshes by pacing only the decorative playback counter to five-second steps. Lyric selection still uses the full-resolution synchronized timestamp and its 250 ms lock-screen lead, so title, lyric, pause/stop, and track changes are no longer buried beneath one complete Windows badge-and-tile update every second. [Release notes](../releases/PAFPlayer_v744_lockscreen_cadence_release_notes.md).

## V743 — November 20, 2026

Require two explicit console confirmations, identifying the triggering shortcut or menu sequence, before changing visualizer granularity; stop polling Shift+F4 globally and restore the 30-second playlist-close notice. [Release notes](../releases/PAFPlayer_v743_granularity_confirmation_release_notes.md).

## V742 — November 20, 2026

Suppress the startup title splash during simple playback without changing normal playback. [Release notes](../releases/PAFPlayer_v742_simple_no_splash_release_notes.md).

## V741 — November 20, 2026

Add Ctrl+Alt+P as a focus-scoped playlist-window toggle, alongside Alt+P. [Release notes](../releases/PAFPlayer_v741_playlist_hotkey_release_notes.md).

## V740 — November 20, 2026

Remove the `feature` Emojimaxx substitution. [Release notes](../releases/PAFPlayer_v740_emojimaxx_feature_removal_release_notes.md).

## V739 — November 20, 2026

Apply the current `C:\todo-emojimaxx.txt` review: remove the listed low-value substitutions, make `no one` `🚫❶`, change `train` to `🚂`, use a square-box glyph for `square`, use two stars for `feature`, and use `👩‍⚖️` for `judge`. [Release notes](../releases/PAFPlayer_v739_emojimaxx_todo_cleanup_release_notes.md).

## V738 — November 20, 2026

Suppress the playback HUD title/control line in `--simple`, including the visible `PAFplayer V…` title text. Audio and lyric playback continue normally. [Release notes](../releases/PAFPlayer_v738_simple_no_title_hud_release_notes.md).

## V737 — November 17, 2026

Suppress the pre-play console artwork rendered by `main()` when `--simple` is active. [Release notes](../releases/PAFPlayer_v737_simple_no_preplay_art_release_notes.md).

## V736 — November 17, 2026

Make `--simple` authoritative inside playback: artwork, DRCS/SIXEL, bars, layered artwork, and visualizer background-art surfaces are forcibly disabled even when persisted settings or a wrapper supplies them. [Release notes](../releases/PAFPlayer_v736_simple_artwork_hard_disable_release_notes.md).

## V735 — November 17, 2026

Add a launcher-safe `PAFPLAYER_SIMPLE=1` handoff so batch wrappers cannot accidentally lose inline mode. [Release notes](../releases/PAFPlayer_v735_preview_inline_handoff_release_notes.md).

## V734 — November 17, 2026

Preserve the original `--simple` request across launcher/workflow argument normalization and disable full-player redraw paths in simple mode. [Release notes](../releases/PAFPlayer_v734_simple_launcher_path_release_notes.md).

## V733 — November 17, 2026

Prevent `--simple` from entering the loose-script self-install UI path, which could print a startup title and clear the console before inline playback began. [Release notes](../releases/PAFPlayer_v733_simple_bypasses_installer_ui_release_notes.md).

## V732 — November 17, 2026

Suppress the normal playback title/header rows in `--simple`, completing its inline-console behavior. [Release notes](../releases/PAFPlayer_v732_simple_no_title_header_release_notes.md).

## V731 — November 17, 2026

Correct tolerant lyric filenames: `.maybe` remains part of the filename passed to the loader and is removed only for the advisory extension check. [Release notes](../releases/PAFPlayer_v731_preserve_maybe_lyric_filenames_release_notes.md).

## V730 — November 17, 2026

Make explicit lyric previews tolerant of filenames: a trailing `.maybe` is removed, the option (`--use_lrc`, `--use_srt`, or `--use_txt`) selects the parser rather than the filename extension, and an unverifiable file produces a press-any-key warning before playback continues. [Release notes](../releases/PAFPlayer_v730_tolerant_lyric_override_filenames_release_notes.md).

## V729 — November 17, 2026

Add `--use_lrc`, `--use_srt`, and `--use_txt` lyric preview overrides. The explicit file is used only for the first dispatched audio item, which makes it useful with `--simple`. The simple mode is now inline-friendly: it preserves existing console history, does not clear the screen, and leaves the console title unchanged. [Release notes](../releases/PAFPlayer_v729_simple_lyric_overrides_release_notes.md).

## V728 — November 16, 2026

Pin Requests and its HTTP dependencies in the private runtime so Last.fm Now Playing and scrobbling work when PAFPlayer is launched with its bundled Python. [Release notes](../releases/PAFPlayer_v728_lastfm_private_requests_release_notes.md).

## V727 — November 16, 2026

Move first-run installation to `C:\util`, add the `pafplayer.bat` runtime-selecting launcher, pin the core Python package versions, and provide a builder for an app-private embedded Python runtime. The runtime is copied into a new install when it has been built; voice-model runtimes remain separate. [Release notes](../releases/PAFPlayer_v727_private_python_runtime_release_notes.md).

## V726 — November 16, 2026

Allow the lock-screen companion installer and tray-only automatic setup to attempt installation on Windows 11. [Release notes](../releases/PAFPlayer_v726_windows11_lockscreen_release_notes.md).

## V725 — November 15, 2026

Enable tray-only lock-screen status by default, automatically check and install the companion when needed, and open actionable setup guidance for Windows-controlled steps or failures. [Release notes](../releases/PAFPlayer_v725_auto_remote_lockscreen_release_notes.md).

## V724 — November 15, 2026

Add a local, read-only lock-screen bridge and guided installation and setup window to tray-only clients. [Release notes](../releases/PAFPlayer_v724_remote_lockscreen_release_notes.md).

## V723 — November 15, 2026

Fix tray-only Reload to reuse the resolved server address, including launches that discovered a server on the LAN or included startup flags. Startup flags still initialize per-server preferences; reload uses those saved preferences so later tray-menu changes remain effective. [Release notes](../releases/PAFPlayer_v723_tray_only_startup_options_release_notes.md).

## V722 — November 14, 2026

Make the Console Visualizer height slider substantially wider, preserve its
local value throughout dragging and server acknowledgement, and automatically
disable **Auto-set to tallest** when a manual height is chosen.
[Release notes](../releases/PAFPlayer_v722_visualizer_height_slider_release_notes.md).

## V721 — November 14, 2026

Add `--tray-only` startup flags for all tray menu boolean settings, local floating/artwork visibility, sung-lyric tooltip, wallpaper, hotkey capture, full tooltip, both windows’ always-on-top states, and whether presentation follows the server. Add `--art-lyrics` for enabling lyrics over local artwork, with explicit on/off and server-inherit forms. Flags work through detached launch and save per-server local preferences. [Release notes](../releases/PAFPlayer_v721_tray_only_startup_options_release_notes.md).

## V720 — November 14, 2026

Synchronize the standalone player with the ordered AI DJ provider priorities and stage-aware Ollama diagnostics. The diagnostics now explicitly identify a reachable service as running, distinguish an empty API catalog from a stopped service, and show model-store next steps based on manifests on disk. [Release notes](../releases/PAFPlayer_v720_ai_provider_precedence_release_notes.md).

## V719 — November 14, 2026

Replace the AI DJ text-provider selector with ordered priority dropdowns, and make `--ollamainstructions` report process, API, catalog, model-store, and manifest state with stage-specific next steps. [Release notes](../releases/PAFPlayer_v719_ai_provider_precedence_release_notes.md).

## V717 — November 14, 2026

Use the device emoji font for Web Emojimaxx substitutions, preferring Apple Color Emoji on iOS and the PAFPlayer/Segoe UI Emoji fallback on Windows. [Release notes](../releases/PAFPlayer_v717_ios_emoji_presentation_release_notes.md).

## V716 — November 14, 2026

Shorten displayed song-source links by hiding the `http(s)://www.` prefix while preserving the full target. Wrap long links within a bounded column on narrow and portrait layouts, letting status bubbles use the full row below. [Release notes](../releases/PAFPlayer_v716_web_song_url_wrap_release_notes.md).

## V715 — November 14, 2026

Clarify that Ollama can be running and reachable while its API lists zero models; give model-store guidance without incorrectly telling users to start or reinstall it. [Release notes](../releases/PAFPlayer_v715_ollama_diagnostics_release_notes.md).

## V714 — November 14, 2026

Show embedded album art in the playlist tag editor and allow replacing it with a verified audio-file backup. Add `--ai` for read-only AI DJ provider/model diagnostics and a guided model-manager launch. Save the model storage folder in AI DJ settings and use that preference for local voice installs; the current model stores are already on `T:\\models`. [Release notes](../releases/PAFPlayer_v714_ai_repair_artwork_release_notes.md).

## V713 — November 14, 2026

Add an opt-in, session-paired touchpad page for moving the Windows pointer and sending left/right clicks. [Release notes](../releases/PAFPlayer_v713_remote_mouse_release_notes.md).

## V712 — November 14, 2026

Allow Emojimax to create collision-safe transformed copies of UTF-8 and UTF-16 text files while preserving the phrase preview. [Release notes](../releases/PAFPlayer_v712_emojimax_files_release_notes.md).

## V711 — November 14, 2026

Restore the rainbow background behind the web-player song title and apply backdrop transparency to the whole title box. [Release notes](../releases/PAFPlayer_v711_web_title_rainbow_release_notes.md).

## V710 — November 13, 2026

Add manual AI DJ wake/sleep controls in the web interface and the requested
hash-command aliases. Manual sleep cancels DJ work without changing the saved
schedule. Fix Web Karaoke auto-expand so hiding configuration lets the lyric
dock claim the released space after the grid finishes resizing.
[Release notes](../releases/PAFPlayer_v710_dj_wake_sleep_karaoke_expand_release_notes.md).

## V709 — November 13, 2026

Improve DJ-test colors, model headings, error formatting, and settings detail; add `--ollamainstructions` for model-specific local connection steps. [Release notes](../releases/PAFPlayer_v709_dj_test_display_release_notes.md).

## V708 — November 13, 2026

Rearrange AI DJ configuration into responsive Schedule & cadence, Conversation
model, and Voices & speech cards. Give the prompt editor a true vertical layout
with bounded fields and responsive save controls, eliminating page-wide
horizontal overflow down to a 420 px viewport.
[Release notes](../releases/PAFPlayer_v708_ai_dj_responsive_layout_release_notes.md).

## V707 — November 13, 2026

Fix floating lyrics strobing between focused edit chrome and transparent
runtime mode after either web centering command. Programmatic placement now
moves the transparent window without forcing focus or synthesizing a click.
[Release notes](../releases/PAFPlayer_v707_floating_center_focus_release_notes.md).

## V706 — November 13, 2026

Explain optional local models and distinguish an empty Ollama catalog from model files that Ollama cannot see. [Release notes](../releases/PAFPlayer_v706_local_model_guidance_release_notes.md).

## V705 — November 13, 2026

Accept `--djtest` as an alias for `--dj-test`. [Release notes](../releases/PAFPlayer_v705_djtest_alias_release_notes.md).

## V704 — November 13, 2026

Make `#?` an alias for `#commands`, so the hash-command list is discoverable with the familiar question-mark shortcut. [Release notes](../releases/PAFPlayer_v704_hash_question_command_list_release_notes.md).

## V703 — November 13, 2026

Add a **Talk Now!** button to the AI DJ web configuration and add named `#` console commands for common playback, volume, navigation, playlist, visualizer, karaoke, warning, URL, help, and quit actions. [Release notes](../releases/PAFPlayer_v703_web_dj_talk_and_hash_commands_release_notes.md).

## V702 — November 13, 2026

Hide the AI DJ **Download / repair free Piper voices** button when an automatic Piper installation or valid configured local voice setup is already available; keep it visible when setup is missing or incomplete. [Release notes](../releases/PAFPlayer_v702_hide_ready_piper_setup_release_notes.md).

## V701 — November 13, 2026

Simplify the web title backdrop, compact the filename/status header, move the web-visualizer switch above Web Karaoke, default the configuration panel closed behind a gear button, reorder and clarify configuration tabs, style Steam controls consistently, and let `--tray-only` discover verified PAFPlayer servers on the LAN through web port 666 plus MonkeyMote port 19371. [Release notes](../releases/PAFPlayer_v701_web_layout_and_lan_tray_release_notes.md).

## V700 — November 13, 2026

Remove the lowercase `w` SIXEL visualizer shortcut so `Shift+W` is the dedicated warning-history shortcut; the SIXEL visualizer remains available through its other controls. [Release notes](../releases/PAFPlayer_v700_w_warning_history_release_notes.md).

## V699 — November 13, 2026

Keep ordinary HUD notices visible twice as long, keep HUD warnings through the current song, repeat still-active warning conditions every tenth track, and add a Shift+W screen for currently applicable and unresolved warnings. [Release notes](../releases/PAFPlayer_v699_hud_warning_history_release_notes.md).

## V698 — November 13, 2026

Add a read-only `--dj-test` comparison using random playlist visits, the live DJ prompt, available free hosted models, and installed Ollama models. [Release notes](../releases/PAFPlayer_v698_dj_test_release_notes.md).

## V696 — November 13, 2026

Fix Shift-click and Ctrl-click playlist selection, preserve selections through refreshes, and support dragging selected groups. [Release notes](../releases/PAFPlayer_v696_playlist_selection_release_notes.md).

## V695 — November 13, 2026

Supply the selected next playlist track to the DJs, discard stale introductions, and ask for music criticism instead of lyric recitation. [Release notes](../releases/PAFPlayer_v695_dj_next_track_release_notes.md).

## V694 — November 13, 2026

Refresh DJ warnings off the track-start path to avoid waiting on DJ work and disk reads. [Release notes](../releases/PAFPlayer_v694_nonblocking_dj_warnings_release_notes.md).

## V693 — November 13, 2026

Align the playlist, web server, and MonkeyMote startup status lines using terminal-cell widths. [Release notes](../releases/PAFPlayer_v693_startup_alignment_release_notes.md).

## V692 — November 13, 2026

Support moving an already relocated unified model store and report byte progress. [Release notes](../releases/PAFPlayer_v692_repeatable_model_moves_release_notes.md).

## V691 — November 13, 2026

Verify each model-store junction targets the copied directory before declaring success. [Release notes](../releases/PAFPlayer_v691_junction_verification_release_notes.md).

## V690 — November 13, 2026

Add verified model-store relocation and a destination control in the model window. [Release notes](../releases/PAFPlayer_v690_model_storage_release_notes.md).

## V689 — November 13, 2026

Add configurable playlist columns and a single-selection tag editor with verified backups. [Release notes](../releases/PAFPlayer_v689_playlist_columns_release_notes.md).

## V688 — November 12, 2026

Restore karaoke after DJ playback, autosave DJ settings, add DJ-only profiles, and zoom the playlist font with Ctrl+wheel. [Release notes](../releases/PAFPlayer_v688_dj_profiles_release_notes.md).

## V687 — November 12, 2026

Detach Piper synthesis, add an AI-off switch, fix DJ visualization and paused artwork, improve playlist handoff and Ctrl+O, and narrow and reorder the DJ settings. [Release notes](../releases/PAFPlayer_v687_dj_window_safety_release_notes.md).

## V686 — November 12, 2026

Align playlist rows, support drag reordering and J jump search, and display background-loaded artist/title tags. [Release notes](../releases/PAFPlayer_v686_playlist_editor_release_notes.md).

## V685 — November 12, 2026

Bind playlist-window status to its own Tk interpreter and log window lifecycle, close reasons, and callback failures to aid diagnosis of unexpected closures. [Release notes](../releases/PAFPlayer_v685_playlist_lifetime_release_notes.md).

## V684 — November 12, 2026

Add a compact Alt+P playlist window with live playlist and playing-track updates, keyboard and mouse playback, file and folder additions, Explorer drop support, and saved or session-only removals. [Release notes](../releases/PAFPlayer_v684_playlist_view_release_notes.md).

## V683 — November 12, 2026

Fit the model window to display scaling, show clean local-model download progress, and return the launcher to the console while streaming status. [Release notes](../releases/PAFPlayer_v683_model_ui_release_notes.md).

## V682 — November 12, 2026

Limit the Speed bump — beat arc to a configurable pixel width rather than the
entire idle wander area. Add a persistent Idle Behavior numeric spinner with a
100 px default and a 10–1000 px range; the final path remains monitor-clamped.
[Release notes](../releases/PAFPlayer_v682_idle_beat_arc_width_release_notes.md).

## V681 — November 12, 2026

Add free GPT-OSS fallback and DJ text-model comparisons with an optional local Ollama download. [Release notes](../releases/PAFPlayer_v681_text_models_release_notes.md).

## V680 — November 12, 2026

Split the official tray's right-click exit into **Close PAFPlayer tray (only)**, which leaves playback running, and **Shut PAFPlayer down completely**, which retains full-process shutdown. [Release notes](../releases/PAFPlayer_v680_tray_close_only_release_notes.md).

## V678 — November 12, 2026

Display a stitched collage of discussed song artwork in the external artwork window during DJ commentary. [Release notes](../releases/PAFPlayer_v678_dj_collage_release_notes.md).

## V677 — November 12, 2026

Route DJ speech text to karaoke, analyze its spectrum, add DJ transport controls and recurring active-warning reminders, and restore the editor handoff. [Release notes](../releases/PAFPlayer_v677_dj_transport_release_notes.md).

## V676 — November 12, 2026

Show model comparison progress and playable samples, provide lyrics to the DJ, remove delayed synthetic window input, and add a WAV Explorer action. [Release notes](../releases/PAFPlayer_v676_dj_model_ui_release_notes.md).

## V675 — November 12, 2026

Stream model installer output and show current-step and overall progress in the model window. [Release notes](../releases/PAFPlayer_v675_model_progress_release_notes.md).

## V674 — November 12, 2026

Keep voice model download and comparison buttons visible above the model list and output. [Release notes](../releases/PAFPlayer_v674_model_buttons_release_notes.md).

## V673 — November 12, 2026

Add an independent local voice model download and comparison window, with a skippable first-install option and four command-line aliases. [Release notes](../releases/PAFPlayer_v673_voice_models_release_notes.md).

## V672 — November 12, 2026

Prepare free Piper voices on AI DJ startup, show discovered paths and setup progress, and recover from missing custom paths. [Release notes](../releases/PAFPlayer_v672_piper_startup_release_notes.md).

## V671 — November 12, 2026

Give the DJ newly played tracks and recent conversation context to reduce repetitive scripts; reject near-identical responses. [Release notes](../releases/PAFPlayer_v671_dj_variety_release_notes.md).

## V670 — November 12, 2026

Hold Shift to keep # entry open; move AI DJ to its own tab with editable, restorable, saved, political and randomized conversation prompts; prevent numbered self-introductions. [Release notes](../releases/PAFPlayer_v670_dj_prompts_release_notes.md).

## V669 — November 12, 2026

Show an editable `#` extended-command prompt in the console while playing or paused. [Release notes](../releases/PAFPlayer_v669_hash_prompt_release_notes.md).

## V668 — November 12, 2026

Skip missing playlist entries without interrupting playback and show encountered missing files in the web configuration Errors tab. [Release notes](../releases/PAFPlayer_v668_playlist_errors_release_notes.md).

## V667 — November 12, 2026

Append generated DJ conversation and recent tracks to a readable local DJ log, with write failures surfaced in Help and Warnings. [Release notes](../releases/PAFPlayer_v667_dj_conversation_log_release_notes.md).

## V666 — November 12, 2026

Allow `#djforce` through scheduled and lock-screen sleep, including generation and playback; default to one woman and one man. [Release notes](../releases/PAFPlayer_v666_dj_force_release_notes.md).

## V665 — November 12, 2026

Add scheduled DJ sleep and sunrise/fixed-hour wake with configurable ZIP, plus a shared DJ/lock-screen sleep-on-lock checkbox. [Release notes](../releases/PAFPlayer_v665_dj_sleep_release_notes.md).

## V664 — November 12, 2026

Use the native Gemini API and current free-tier model, including Google authorization keys; verify real free OpenRouter and Gemini dialogue. [Release notes](../releases/PAFPlayer_v664_gemini_native_release_notes.md).

## V663 — November 12, 2026

Defer automatically prepared DJ segments until the next track boundary, while preserving the explicit immediate `#djforce` command. [Release notes](../releases/PAFPlayer_v663_dj_between_tracks_release_notes.md).

## V662 — November 11, 2026

Add free OpenRouter and explicitly confirmed Gemini fallback, preserve Ollama/Piper, and show persistent evidence-based OpenAI credit warnings in Help and the bottom Warnings web tab. [Release notes](../releases/PAFPlayer_v662_free_dj_providers_release_notes.md).

## V661 — November 11, 2026

Load the DJ OpenAI key from Claire’s private environment file when present, falling back to the process environment, without putting keys in settings or logs. [Release notes](../releases/PAFPlayer_v661_dj_private_key_release_notes.md).

## V660 — November 11, 2026

Log private, metadata-free DJ scheduling, provider, and playback events; show automatic progress and qualifying-track counts; defer automatic playback until modal Help closes. [Release notes](../releases/PAFPlayer_v660_dj_diagnostics_release_notes.md).

## V659 — November 11, 2026

Automatically install and verify private Piper speech and a default voice when local DJ speech is needed. Existing configured paths are retained; setup runs in the background and keeps incomplete attempts. [Release notes](../releases/PAFPlayer_v659_piper_auto_setup_release_notes.md).

## V658 — November 11, 2026

Show AI DJ generation status and dialogue in Help as soon as text is ready, even if speech fails; refresh during playback and pause, and preserve the last dialogue on failure. Restore the editable DJ implementation and bundle parity. [Release notes](../releases/PAFPlayer_v658_dj_help_commentary_release_notes.md).

## V657 — November 11, 2026

Add opt-in AI Podcaster / DJ mode with nonblocking preparation, `#dj` and
`#djforce`, Experimental settings, transport-aware interruption, OpenAI and
Ollama text, and OpenAI Realtime / local Piper speech paths. Provider access
and actual Piper synthesis remain unverified live on this machine.
[Release notes](../releases/PAFPlayer_v657_experimental_ai_dj_release_notes.md).

## V656 — November 11, 2026

Add nonblocking, editable, timeout-based console command entry during playback
and pause. This is a foundation only: AI DJ commands and commentary are not yet
implemented. [Release notes](../releases/PAFPlayer_v656_hash_command_foundation_release_notes.md).

## V655 — November 11, 2026

Move every idle-artwork option into a dedicated **Idle Behavior** web tab in
document/settings order. Add persistent return-to-origin and five wander-pattern
choices, including a beat-paced speed-bump arc. Replace 140 ms integer stepping
with monitor-bounded, time-based ~30 FPS motion shared by the main and related-art
windows; edge targets now reverse or choose a meaningful destination instead of
stalling. Three focused motion tests plus syntax and source verification pass.
[Release notes](../releases/PAFPlayer_v655_idle_behavior_motion_release_notes.md).

## V654 — November 11, 2026

Reuse the existing native artwork encoder for full-frame row formatting with
byte-exact output and a Python fallback. The isolated 200-frame benchmark drops
from 5.50 to 0.66 ms per frame for this step. Eight new tests pass; the 115- and
188-test selections retain only baseline failures. Live verification after
restart confirmed all displays active, zero audio underruns and no popup backlog.
An occasional diagnostic delay still coincided with full GC; visible smoothness
and multi-hour stability remain unconfirmed.
[Release notes](../releases/PAFPlayer_v654_native_full_frame_formatting_release_notes.md).

## V653 — November 11, 2026

Add an experimental, persistent **Dance to music** checkbox beside the idle
artwork timeout and range controls. Main and related-art windows now optionally
consume the existing timestamped progress-color beat pulse: silence pauses
motion and stronger beats increase the bounded movement step. No duplicate
audio analysis is added, stale pulses stop motion, and monitor/range guards are
unchanged. Four focused V653 tests and the six V651/V86 idle-art regression
tests pass, plus syntax and release verification.
[Release notes](../releases/PAFPlayer_v653_idle_art_music_dance_release_notes.md).

## V652 — November 11, 2026

Fix steadily retained ctypes pointer/signature definitions in external-audio,
Steam and diagnostic polling; avoid disposable COM pointer cycles and reuse
cursor/idle-input types. The isolated repeated-poll workload went from roughly
129,000 extra retained objects to two, without changing GC policy or rendering.
Nine new tests pass; 107-test and 188-test selections match the old failures in
their V651 baselines. The changes are preserved in the newer V653 working file.
Live smoothness and a multi-hour playback soak remain pending restart.
[Release notes](../releases/PAFPlayer_v652_native_poll_retention_release_notes.md).

## V651 — November 11, 2026

Add persistent Experimental controls for the idle artwork dance timeout and
monitor-relative movement range, including immediate live-window updates and
monitor-safe gallery footprints. Record deduplicated Wilhelm-class playback
failures in a bounded session-only ledger; the web player now shows a caution
badge that opens a newest-first, auto-refreshing error tab. Four focused V651
tests plus the two existing idle-art tests pass, with source/bundle and syntax
verification.
[Release notes](../releases/PAFPlayer_v651_idle_dance_session_errors_release_notes.md).

## V650 — November 10, 2026

Reduce the large artwork rebuild when the three-line karaoke area appears or
disappears. Reuse one bounded cover source across heights and batch fixed-DRCS
cell conversion without changing pixels, glyphs or layout. Cold conversion is
about 6–7 times faster after NumPy setup in the synthetic benchmark. Ten new
tests pass; 188 existing tests match V649's 11 failures and one error. The
combined suite's order-sensitive silent-playback timeout is documented. After
restart, two 45-second live traces (889 snapshots) no longer caught the prolonged
artwork rebuild; they reported 48.4–54.43 FPS toward 60 FPS. User confirmation of
visible smoothness remains pending.
[Release notes](../releases/PAFPlayer_v650_karaoke_resize_release_notes.md).

## V649 — November 9, 2026

Fix two blocking paths found in live V648 stacks: event/HUD publication no longer
waits for the library scan's filesystem lock, and empty input polls no longer
reload bass settings for undo every frame. Preserve event ordering, bounded log
history, individual setting undo, and all render treatments. 155/162 relevant
checks pass with the same seven historical failures and no errors; compilation,
27-module parity and eight web-script syntax checks pass. Live V649 sampling no
longer catches either targeted path; terminal output still consumes substantial
time. Overall freeze resolution remains subject to sustained playback feedback.
[Release notes](../releases/PAFPlayer_v649_render_blocking_release_notes.md).

## V648 — November 9, 2026

Add bounded, on-demand, local-only thread locations to runtime diagnostics after
external profiling failed. No local variables, source contents, frame retention,
background sampler, or render-loop work. Preserve the V647 status fix. Remaining
visualizer freezes are still under investigation. 131/138 relevant checks pass;
the same seven historical failures remain, with no errors, plus compilation,
27-module parity, and eight web-script syntax checks.
[Release notes](../releases/PAFPlayer_v648_local_stack_diagnostics_release_notes.md).

## V647 — November 9, 2026

Use the live title style/content in periodic web status instead of loading all
111 saved settings twice on the visualizer thread. Live V646 timings identified
133–237 ms status preparation; a contention fixture reproduces the registry/GIL
delay and confirms zero bulk reads after the change. No other playback or
rendering behavior changes. 125/132 relevant tests pass, with the same seven
historical failures as V646, plus compilation, 27-module parity, and eight web
script checks. Live V647 confirms a much smaller status cost, but overall
console freezes remain unresolved; interactive stack capture is the next check.
[Release notes](../releases/PAFPlayer_v647_status_publication_stalls_release_notes.md).

## V646 — November 9, 2026

Replace the per-pixel Python search for inherited Emojimaxx answer colors with
native Pillow mask operations, preserving exact color selection. The large
empty-mask fixture falls from 332 ms to 0.269 ms. Cancel old artwork animation
timers at new cues and remove the immediate redundant repaint; cue delivery and
normal animation cadence remain intact. 122/129 relevant tests pass; all seven
failures also occur on V645. No new failures, 27-module parity, compilation, and
eight JavaScript syntax checks pass. Live all-display FPS remains unverified.
[Release notes](../releases/PAFPlayer_v646_karaoke_render_load_release_notes.md).

## V645 — November 6, 2026

Show directional resize cursors over focused artwork borders and add a
focus-only maximize/restore button overlaying the title. Maximize uses the
current monitor's work area; Restore keeps the original normal rectangle,
clamping it only if monitor layout changed. Preserve normal saved placement
and the stable borderless HWND. Focus changes cause no header/artwork reflow.
All 44 focused/related tests pass, including real Windows maximize/restore,
27-module bundle parity, compilation, and eight web-script syntax checks.
Interactive focus visibility checks pass; screenshot capture timed out.
[Release notes](../releases/PAFPlayer_v645_artwork_window_controls_release_notes.md).

## V644 — November 5, 2026

Remove the “bigger” → 🦣 Emojimaxx mapping and mark that word explicitly removed
so candidate synchronization cannot restore it. Capitalization and punctuation
remain text in console, web, and popup lyrics. The separate “biggest” mapping
is unchanged. Six literal cases pass across all three rendering paths; four
existing curation tests, Python compilation, and all 27 module/source parity
checks pass. [Release notes](../releases/PAFPlayer_v644_emojimax_bigger_text_release_notes.md).

## V643 — November 5, 2026

Expand artwork karaoke to the largest size that fits its canvas, replacing the
8.5%-of-window/260-point ceiling in both native and Pillow rendering. Account
for shadows during wrapping and reserve space for enabled emoji answers.
Preserve manual zoom below full fit, old setting IDs, efficient binary search,
and V642's header/borders. All 36 focused/related tests pass, including actual
Tk canvas bounds and Pillow masks through 4K. Compilation, 27-module source
parity, and all eight web script syntax checks pass.
[Release notes](../releases/PAFPlayer_v643_artwork_karaoke_fit_release_notes.md).

## V642 — November 4, 2026

Replace the artwork popup's two-row control area with one large song title and
one web button linking directly to Artwork configuration. Handle URL anchors
inside the web configuration scroller. Remove the native caption and frame that
overlapped the title and remained visible when unfocused. Keep the header visible
on focus loss while making only the border transparent. Preserve title dragging,
focused-edge resizing, window options, lyric zoom shortcuts and saved settings.
All 25 focused/related tests pass, as do 27-module bundle parity and web syntax
checks. Interactive focus transitions pass native geometry/style checks; desktop
screenshot capture timed out. [Release notes](../releases/PAFPlayer_v642_artwork_popup_chrome_release_notes.md).

## V641 — November 2, 2026

Corrected Emojimaxx solution coloring across Web Karaoke and Floating Lyrics.
Fixed-color answers and hover tooltips now use the chosen solution color.
When **Inherit lyric colors** is enabled, the floating answer samples the
first solid lyric glyph instead of a shadow or outline and refreshes as the
lyric color animates. Web hover answers now follow the same fixed/inherited
choice. Each surface retains its independently saved appearance settings.
Focused color and related renderer tests cover the behavior. [Release
notes](../releases/PAFPlayer_v641_emojimax_solution_color_parity_release_notes.md).

## V640 — November 2, 2026

The RAM-backed loopback input now asks FFmpeg to reconnect when a paced HTTP
read is interrupted. The loopback server's Range support resumes the stream
at the requested byte offset. V639's bounded early-end recovery remains in
place if a decoder still stops before the track ends. Floating Lyrics now
selects an installed Japanese-capable font for characters missing from Segoe
UI; TrueType collection coverage is checked correctly as well. A focused
regression covers the reported Japanese text and both audio command paths,
and the reported MP3 is checked in an isolated muted worker. [Release
notes](../releases/PAFPlayer_v640_loopback_reconnect_unicode_lyrics_release_notes.md).

## V639 — November 2, 2026

Fixed premature playlist advances after a RAM-backed decoder returned a clean
exit before the track's known end. The player now compares the consumed audio
clock with the expected end, resumes the remaining portion, and uses the source
file for recovery when available. Retries are bounded; an unresolved early end
raises a runtime warning and is not classified as a full play. A muted,
isolated regression with the reported Red Hot Chili Peppers MP3 checks playback
through the end without contacting the official player. [Release
notes](../releases/PAFPlayer_v639_premature_audio_eof_recovery_release_notes.md).

## V638 — November 2, 2026

Added a **Maximum console visualizer FPS** number field to the Console
Visualizer web configuration. It accepts whole numbers from 1 to 120, saves
through the existing `ConsoleVisualizerMaxFps` global setting, and defaults to
60 FPS when unset. Changes cap the running console frame scheduler immediately;
the adaptive governor and Steam load reduction can still paint more slowly.
The browser visualizer and audio timing are unchanged. Focused tests cover
default and saved values, validation, and frame-ceiling precedence. [Release
notes](../releases/PAFPlayer_v638_console_visualizer_fps_cap_release_notes.md).

## V637 — November 2, 2026

Corrected Web Karaoke's **Auto-Expand Lyric Size** at large panel sizes. V636
measured the lyric element's line boxes, but some oversized glyphs extend above
or below those boxes. The fitter now also checks the rendered characters against
the actual lyric panel edges. A real Edge regression covers the wide browser
layout and Portuguese lyric text shown in the reported overflow. The manual
panel-height handle now takes precedence over an earlier, larger reservation,
so dragging the configuration panel changes the lyric size in both directions.
Web progress seeks move the local progress display immediately and reconcile
with confirmed playback. Console/taskbar lyric titles expire after the existing
15-second cue maximum during long instrumental gaps. The inter-track timing
control accepts -5 to +5 seconds in a text box next to its slider, while
retaining the millisecond setting internally. Configuration tabs now follow the
actual order of their page sections. [Release
notes](../releases/PAFPlayer_v637_web_karaoke_ink_bounds_release_notes.md).

## V636 — November 1, 2026

Fixed Web Karaoke **Auto-Expand Lyric Size** so each cue grows or shrinks to the
largest font that fits the assigned lyric panel. The width check previously
added a margin to an element width that already included the full panel, so it
rejected even short lyrics and left them at the ordinary size. Long words now
wrap within the panel. A real Edge layout test checks small and tall panels,
short and long cues, and verifies that a 5% larger font no longer fits. [Release
notes](../releases/PAFPlayer_v636_web_karaoke_panel_fit_release_notes.md).

## V635 — November 1, 2026

Moved the playlist resume checkpoint out of the high-rate console visualizer
callback. A single background worker coalesces positions when a Registry write
is slow, and the player waits for outstanding writes before advancing the
playlist bookmark to another track. This removes a synchronous two-Registry-
write operation that previously ran on a visualizer frame every two seconds.
The existing five-second visualizer performance counters remain available for
diagnosing terminal throughput separately. [Release
notes](../releases/PAFPlayer_v635_async_resume_checkpoints_release_notes.md).

## V634 — November 1, 2026

Require two web confirmations to enable the experimental SIXEL visualizer;
cancelling either prompt leaves it off. Warn once when a playback instance
starts with SIXEL active, including saved or command-line activation. Reduce
the optional Wilhelm error sound from FFplay volume 10% to 1%, preserving its
saved preference and per-file deduplication. The live V633 Windows Terminal
test confirmed that bounded SIXEL output keeps HUD frames in place. [Release
notes](../releases/PAFPlayer_v634_sixel_confirmation_quiet_error_sound_release_notes.md).

## V633 — November 1, 2026

Corrected Chafa SIXEL sizing: `--view-size` uses terminal cells, and PAFPlayer
now checks the emitted raster against the reserved pixel area before painting.
It discards Chafa's trailing CR/LF, which could advance the console viewport
and leave repeated HUD frames in scrollback. The static cover layer also uses
a valid Chafa color count. Both `resume` and `--resume` now accept additional
options such as `--theory=7`. Focused renderer and CLI tests pass; the live
Windows Terminal reproduction still needs confirmation. [Release notes](../releases/PAFPlayer_v633_bounded_sixel_viewport_release_notes.md).

## V632 — November 1, 2026

The console spectrum now reserves two terminal rows below its paint area. Full
frames always re-home with an absolute viewport row, including diagnostic modes
that formerly moved upward from the assumed previous cursor position. This
addresses visualizer frames accumulating in scrollback when a bottom-edge paint
or interleaved HUD/prompt write moves the cursor. The spectrum can be up to two
rows shorter. [Release notes](../releases/PAFPlayer_v632_visualizer_viewport_guard_release_notes.md).

## V631 — October 30, 2026

Web and remote queue status now refresh file availability on one background
worker. Frequent polls avoid per-track filesystem checks, and queue edits no
longer stat every entry while holding the playback lock. The embedded test
suite now runs all tests with 57 audited V630 baseline failures visibly marked
as expected; raw mode retains the unmarked failures for investigation.
[Release notes](../releases/PAFPlayer_v631_queue_status_test_triage_release_notes.md).

## V630 — October 29, 2026

Playlist randomization now checks command admission before changing the live
shuffle state. The background history worker preserves an already randomized
session order when the playlist slots still match, including duplicate entries.
Playlist handoff also retains repeated file entries instead of collapsing them.
An official-instance handoff checks that randomization is available before
loading a new playlist; if randomization fails after the load, the caller gets
an explicit partial-success warning instead of an error that suggests nothing
was loaded. Error alerts rearm after a track becomes healthy and later fails
again. Delivery failures no longer interrupt recovery. The single-file
Windows media bundle now matches its editable source, including the existing
owner check and Chrome card reassertion logic. [Release notes](../releases/PAFPlayer_v630_randomize_reliability_release_notes.md).

## V629 — October 29, 2026

An empty, missing, or unreadable playlist entry now raises a visible warning and
moves to the next playable entry instead of ending playback on the empty-file
exception. If no playable entry remains, the session stops cleanly. The new
**Error delivery** web tab controls a nonblocking Windows popup, a notification
through the official tray icon, and a bundled Wilhelm scream through FFplay at
10% volume. Duplicate alerts for the same error and unchanged file are
suppressed within a run. `randomize` or `--randomize` now randomizes the
running official playlist, while `playlist.m3u --randomize` loads and
randomizes that playlist for this run. `--resume` aliases `resume`.
[Release notes](../releases/PAFPlayer_v629_playback_error_delivery_release_notes.md).

## V628 — October 27, 2026

The queueing guide now shows when an argument becomes a regular expression and
spells out that `-qa` plays next while `-qe` waits at the playlist end. If the
full-library filelist is absent, enqueue searches audio from the invoking
folder outward through nearby branches, within a bounded scan, alongside its
index and configured roots. [Release notes](../releases/PAFPlayer_v628_outward_library_search_release_notes.md).

## V627 — October 27, 2026

Startup resume now shows the playlist filename and the resumed song filename
on separate lines. The filenames align vertically and use terminal italics;
the song line keeps its saved playhead. The queueing guide now collects all
supported command-line, console, web, Windows-window, tray-icon, and remote
routes in one section. [Release notes](../releases/PAFPlayer_v627_queue_guide_resume_labels_release_notes.md).

## V626 — October 27, 2026

Files and folders dropped on the notification-area icon now use a temporary
Windows drop target aligned with that icon. Official and tray-only icons enqueue
through their existing verified owner paths, while regular icon clicks retain
their previous timing. Whole-file memory playback no longer has a fixed 64 MiB
limit: it checks available physical and commit memory and reserves room for
Windows and the decoder. Tracks without sufficient headroom use disk playback.
[Release notes](../releases/PAFPlayer_v626_tray_drop_dynamic_memory_release_notes.md).

## V625 — October 27, 2026

Artwork and floating-lyrics windows on a tray-only computer now send dropped
local files and folder contents to the verified central player through its
remote enqueue API. Filename, trailing folder names, and file size help match
client files when drive letters differ. An ambiguous or missing server-library
match is rejected rather than queued to a different song or local player.
[Release notes](../releases/PAFPlayer_v625_remote_window_drop_release_notes.md).

## V624 — October 27, 2026

`--simple` now starts independent playback even when the official player is
running. Playlist Delete recognizes queued-only tracks. The PgUp/PgDn browser
refreshes after external inserts and supports selected-row Delete, Ctrl+Z,
session-order moves, and Ctrl+C path copy. The console repaints its Play header
after automatic height changes. Browser drops and native artwork/floating lyric
window drops queue files or folders. Tray-only Pause and Media Play/Pause keys
relay to the central player. For files up to 64 MiB, the decoder reads a
seekable memory-backed source so it need not hold the original file open.
[Release notes](../releases/PAFPlayer_v624_playlist_tray_memory_release_notes.md).

## V623 — October 26, 2026

Regex enqueue now prints a live searching status while the official player
resolves the music library, then previews filenames in alternating colors
with each folder heading shown once. Requests matching over 20 tracks require
explicit interactive confirmation; Enter, cancellation, missing stdin, or
Ctrl+C before commit leaves the queue unchanged. A one-use owner-side preview
token avoids repeating the slow search and expires after ten minutes. The
commit rechecks matched files and keeps the official-instance identity check
for remote clients. Direct requests show progress too.
[Release notes](../releases/PAFPlayer_v623_enqueue_preview_release_notes.md).

## V622 — October 26, 2026

Command-line enqueue now inserts requested songs after the playing track in
the visible running playlist by default, preserving request order and moving
existing rows instead of leaving them elsewhere. The Playlist web tab saves an
optional **End of playlist** placement for ordinary `-q`/`--enqueue` calls.
`-qa` and `-qe` force after-current and end placement per request without
rewriting that preference. Local and remote clients send the override to the
official player, which owns the settings and queue edit. End placement waits
for normal playlist traversal rather than forcing the play-next queue.
[Release notes](../releases/PAFPlayer_v622_enqueue_placement_release_notes.md).

## V621 — October 26, 2026

Web playlist and remote queue jobs now report accepted enqueue and clear
actions on the third console HUD detail line, completing the external queue
activity coverage added in V620. The update happens after the queue callback
accepts the tracks and does not put filesystem paths on the HUD.
[Release notes](../releases/PAFPlayer_v621_web_queue_hud_release_notes.md).

## V620 — October 26, 2026

`en.bat`'s `--q` spelling now takes the enqueue path instead of being
misinterpreted as `--queue-regex`. Existing local audio files enqueue directly
without consulting the full-library filelist. The default searchable filelist
is `C:\mp3\lists\everything.m3u`, and its path is remembered in web
configuration. When that filelist is missing, regex and filename searches can
still use indexed tracks and configured music folders, with a warning for
command-line regex searches. The third console HUD detail line briefly shows
external queue and control activity. Loopback handoff distinguishes a timeout
from an unreachable listener, waits briefly for the queue bridge during owner
startup, and gives slow queue resolution more time. The
enqueue receipt now separates queued-next count from newly added playlist rows.
[Release notes](../releases/PAFPlayer_v620_external_hud_enqueue_release_notes.md).

## V619 — October 26, 2026

When karaoke starts after a full-height visualizer gap, the normal console
compositing mode now paints the first sung cue before doing the spectrum's
height-changing render. All lyric rows and their double-height line settings
are sent in one synchronized terminal write, avoiding separate row flushes.
Modes that draw the visualizer through the lyric rows retain their existing
paint order. Playback still uses its existing audio process; the console
transition adds no worker process.
[Release notes](../releases/PAFPlayer_v619_karaoke_entry_latency_release_notes.md).

## V618 — October 26, 2026

The Playback tab's mirrored **Device: Def** control now sends its click to the
real default-save handler and shows the saved mark after confirmation. The
device chooser and Fav/Def marks share one row. Other mirrored default radios
use the same click forwarding. The mirror uses separate radio groups so its
checked state cannot clear the original control's mark.
[Release notes](../releases/PAFPlayer_v618_audio_source_default_release_notes.md).

## V617 — October 26, 2026

Emojimaxx now uses emoji presentation for the `hot` symbol. Windows Terminal
can paint the bare symbol wider than its measured width, causing the following
space to disappear visually. The explicit two-cell emoji keeps punctuation
separated in console lyrics, including `Too ♨️ & too fast`, without adding
extra literal spaces. Rainbow and per-character color treatments now keep
emoji selectors attached to their glyphs. The same glyph is used by plain/web
lyric substitutions.
[Release notes](../releases/PAFPlayer_v617_hot_emoji_cell_width_release_notes.md).

## V616 — October 25, 2026

`PAFPlayer -q metallica.*justice` is now shorthand for
`PAFPlayer --enqueue metallica.*justice`. A nonexistent filename containing
`.*` is treated as a case-insensitive regular expression and matched against
the official player's `everything.m3u`, active queue, and persistent library
index. When the defined `everything.m3u` is missing, the official player
starts a background scan of its configured music roots and publishes a new
M3U atomically. Existing master playlists are left untouched; an unavailable
music root produces a build error rather than an empty replacement.
[Release notes](../releases/PAFPlayer_v616_short_enqueue_master_build_release_notes.md).

## V615 — October 25, 2026

`PAFPlayer --enqueue` queues music in the official running player. `en` and
`enqueue` use that command on PAFPlayer systems. A tray-only computer remembers
its most recent server, and `--server HOST:PORT` selects a server explicitly.
File names and client paths are resolved on the server using name, trailing
folders, and optional file size, so different drive letters work. Ambiguous
matches are rejected. `re:PATTERN`, `--regex PATTERN`, and recognizable regex
syntax search `everything.m3u`, active playlist membership, and a persistent
index of nearby files discovered from playlist folders. The player verifies
official-instance ownership before editing its queue. See the
[remote-control API](remote-control-api.md) for examples and limits.
[Release notes](../releases/PAFPlayer_v615_remote_library_enqueue_release_notes.md).

## V614 — October 25, 2026

F2 now preloads the current filename into a one-row editor with a visible
caret. Arrow/Home/End, Backspace and Delete edit in place; Enter commits and
Esc cancels. The editor does not block the playback loop and carries the
original target across a track handoff, so an automatic next song plays while
the rename remains open. Existing live hard-link staging and playlist/queue
repair remain in use. The controls row redraws the editor after HUD changes,
and visualizer writes restore its caret.
[Release notes](../releases/PAFPlayer_v614_inline_live_rename_release_notes.md).

## V613 — October 25, 2026

Tray-only `Ctrl+Alt+A` and `Ctrl+Alt+F` now show and raise the local artwork and
Floating Lyrics windows without toggling an already visible window off. Shift
remains a local alias. The native Options window exposes the existing portable,
per-server roaming AppData JSON path and opens its folder. The remote overlay
visibility and presentation choices remain local to that client and server.
[Release notes](../releases/PAFPlayer_v613_remote_overlay_hotkeys_release_notes.md).

## V612 — October 25, 2026

`PAFPlayer resume` recovers the most recent playlist from a read-only global
bookmark lookup, then uses ordinary playlist startup to restore the saved song
and playhead. Checkpoints now record the playlist path alongside track, position,
and successor. Bare invocation adds a blinking, double-height resume hint after
help only when the saved playlist remains usable. Older bookmarks need one
explicit playlist launch to acquire the new field.
[Release notes](../releases/PAFPlayer_v612_bare_session_resume_release_notes.md).

## V611 — October 25, 2026

While PAFPlayer is playing, the optional Windows media bridge reasserts its
session if Chrome owns the selected media card, including an active Nest camera
stream. Pausing PAFPlayer stops this Chrome-specific reassertion. The lock-screen
companion source formats detailed status with 🎸 before the first line, 💿 before
the album, and `– PAFPlayer v611` after it when version display is enabled.
The companion formatting is not installed yet: its signed MSIX must be rebuilt
and deployed before the new text appears on a physical lock screen.
[Release notes](../releases/PAFPlayer_v611_lockscreen_media_priority_release_notes.md).

## V610 — October 24, 2026

Verify and close the already implemented Discord Rich Presence two-line layout.
Repair regression tests that still referenced the old project-root feature
sources after V604 moved them to `src/`. No Discord publication behavior or
saved settings change in this release. Social SDK live validation and physical
remote-client checks remain open.
[Release notes](../releases/PAFPlayer_v610_discord_presence_verification_release_notes.md).

## V609 — October 24, 2026

Leave `product` unchanged in Emojimaxx lyrics. Numbered learned-song selectors
now end at the track separator instead of `.*`, and the `attrib.lst` writer
rejects a future trailing wildcard before touching the file. Existing rules
are unchanged. Whip's remote-client visual check remains open.
[Release notes](../releases/PAFPlayer_v609_emojimax_learned_regex_release_notes.md).

## V608 — October 24, 2026

Correct first-install and diagnostic readiness checks. The bundled-module
probe now examines the candidate file rather than the already-running copy;
`ffplay` is required for local playback. Remote tray-only readiness treats
Pillow and Recycle Bin support as optional, matching its own rendering and
cleanup fallbacks. Playback, settings, and existing installations are unchanged.
[Release notes](../releases/PAFPlayer_v608_readiness_corrections_release_notes.md).

## V607 — October 23, 2026

Audit the current documentation against V606 behavior. Correct the live CLI
help's executable name, Delete/save/undo description, and session-only wording;
update the current shuffle default and tray-icon chooser guides; expand the
documentation index. Repair local changelog and versioned-manual links where
their targets exist, and remove links to standalone notes absent from this
checkout. Playback,
settings, and integration behavior are unchanged.
[Release notes](../releases/PAFPlayer_v607_documentation_audit_release_notes.md).

Historical entries describe their release at that time. Standalone release
notes are linked only when the corresponding file exists in this checkout.

## V606 — October 23, 2026

A loose single-file launch now creates a verified, collision-safe installation
in `C:\BAT` when present, otherwise in Local AppData, and launches that copy
only after required checks pass. `--install` requests the same copy explicitly.
`--readiness-check` prints every read-only prerequisite and installed-copy
integrity result; `--readyness-check` is an accepted spelling alias. Existing
installations, playlists, and settings are left untouched. Emojimaxx no longer
substitutes the words “passion” or “passions”; “compassion” remains distinct.
[Release notes](../releases/PAFPlayer_v606_self_install_readiness_release_notes.md).

## V605 — October 23, 2026

Add a whole-window Floating Lyrics opacity slider in Web Configuration. Its
10–100% value is stored in the existing global FloatingLyrics settings and
applies immediately; an absent setting remains fully opaque. Add
`--floating-lyrics-opacity` for a current-run override and
`--default-floating-lyrics-opacity` for the saved default. An authenticated
single-instance handoff sends a current-run override to the official player
without saving it. The edit chrome stays legible while arranging the window.
[Release notes](../releases/PAFPlayer_v605_floating_lyrics_opacity_release_notes.md).

## V604 — October 22, 2026

Keep the launchable player as one Python file at the project root. Move its
matching editable feature sources into src, put the test runner under tests,
and keep only a short PAFPlayer.md beside the script. Archive historical
lock-screen staging, probes, and scripts; move screensaver build sources into
subfolders. The live Developer's Choice profile, playlist, and Last.fm
marker remain in place so cleanup does not change playback or settings.
Update bundle-sync and build/test paths, and document a future self-install
destination policy. Self-installation itself is not yet implemented.
[Release notes](../releases/PAFPlayer_v604_single_file_layout_release_notes.md).

## V603 — October 22, 2026

Improve the existing Windows media-session bridge so a stale paused Chrome
video is less likely to remain selected while PAFPlayer plays. The bridge
reasserts on play start and track change, shortens paused-Chrome reclaim to
five seconds, and retries at a bounded rate when Windows session read-back is
unavailable. It publishes only for the official instance, clears on stop, and
blocks transport commands in other instances. Existing opt-in settings remain.
Physical locked-screen selection against Chrome remains to be checked.
[Windows lock-screen guide](windows-lock-screen.md)
[Release notes](../releases/PAFPlayer_v603_windows_media_session_release_notes.md).

## V602 — October 22, 2026

Remove the obsolete V416 test file that imports the no longer available
`play_audio_file` module. This is test-suite cleanup; playback behavior is
unchanged. [Release notes](../releases/PAFPlayer_v602_retire_obsolete_v416_test_release_notes.md).

## V601 — October 22, 2026

Global Ctrl+Alt+Left/Right taps retain their order and seek separately, even
when another window has focus. The Windows buffered renderer now prepares seek
outputs inside its existing audio worker, uses a shorter seek preroll, and
keeps the old stream playing until handoff. Existing fallback remains.
[Playback controls](playback-controls.md)
[Release notes](../releases/PAFPlayer_v601_responsive_global_seek_release_notes.md).

## V600 — October 22, 2026

Delete now removes the current track from the live playlist immediately while
audio continues, then asks whether to save that deletion to the named playlist.
Yes is the eight-second timeout default; No keeps a session-only removal.
Ctrl+Z restores the latest deletion, including its saved file when safe, and
next/previous history excludes removed tracks. Playlist rewrites get verified
sibling backups. [Release notes](../releases/PAFPlayer_v600_playlist_delete_save_undo_release_notes.md).

## V599 — October 22, 2026

Default the existing independent **Reduce bass while computer is locked**
switch to on when no choice has been saved; keep existing saved choices and
session overrides. Switching it off restores ordinary bass without affecting
Windows lock-screen status. Emojimaxx now leaves `heavy` in lyric text.
[Release notes](../releases/PAFPlayer_v599_lock_bass_and_emojimaxx_release_notes.md).

## V598 — October 22, 2026

Fix Playlist browser **Last play** cells that could remain **Never** after a
song had earned local history. Stale zero-value cache entries are now
asynchronously revalidated after each successful history write; positive dates
remain instant. [Release notes](../releases/PAFPlayer_v598_refresh_stale_playlist_never_release_notes.md).

## V597 — October 22, 2026

Add a saved **Discord lag** slider and editable seconds field (0–5 seconds) in
Web Config. Discord publishes timed lyrics ahead of playback by that amount,
checks for changes every 200 ms, and receives a lightweight lyric clock even
when no web client is open. Paused playback stays on the current lyric; privacy
and stopped-playback clearing remain unchanged. Desktop IPC and Social SDK use
the same timing path.
[Release notes](../releases/PAFPlayer_v597_discord_lyric_lag_release_notes.md).

## V596 — October 21, 2026

Add two-choice Emoji coloring selectors to the player's artwork/floating lyric
configurator and official/remote tray Options. The monochrome label names the
active coloring treatment, and selections reuse the existing saved emoji
rendering preference without changing coloring mode IDs. Remote tray choices
remain local to that server's presentation profile.
[Release notes](../releases/PAFPlayer_v596_emoji_coloring_release_notes.md).

## V595 — October 21, 2026

Refine the dry-run install survey with color, native arrow-key preset choices,
clear selection feedback, section-aware abort, Developer's Choice defaults,
combined bass controls, seconds-based overlap, and guided Last.fm, Discord,
MonkeyMote, tray, screensaver, and lock-screen questions. Keep normal answers
inert; exact typed overrides may install or test Windows integrations. A
user-requested lock-screen install deferred by disabled UAC retries after UAC
becomes available. Discord activity now places song, artist, album/year on its
first line and the displayed lyric (or `🎤 ♪`) on its second. Both Desktop IPC
and Social SDK share the payload and publish on lyric text changes rather than
visual animation progress. The application name remains PAFPlayer.
[Release notes](../releases/PAFPlayer_v595_survey_and_discord_lyrics_release_notes.md).

## V594 — October 21, 2026

Make Discord profile song data readable with labeled artist/song and album/year,
including a paused indicator. Add public cover-art assets via explicit HTTPS art
tags or exact MusicBrainz release IDs. Deliver the same image and tooltip to
Desktop IPC and the Social SDK helper without exposing local art files or LAN
URLs. Local-only artwork remains unavailable to Discord; the native SDK helper
still awaits the official download and live verification.
[Release notes](../releases/PAFPlayer_v594_discord_metadata_art_release_notes.md).

## V593 — October 21, 2026

Add an Automatic Discord connection choice that uses Desktop IPC while Discord
Desktop is available and switches to the Social SDK helper when it is not.
The connection paths do not publish simultaneously; Desktop is retried and can
reclaim publication when it returns. Web Config shows actionable setup guidance
only while enabled and not working, including missing SDK, authorization, and
title-sharing cases. Existing saved Desktop-only and SDK-only selections remain
valid. The Social SDK still requires Discord enablement and its official Windows
package before native and live verification.
[Release notes](../releases/PAFPlayer_v593_discord_automatic_release_notes.md).

## V592 — October 21, 2026

Add a selectable Discord Social SDK transport with OAuth account connection,
refresh-token storage in Windows Credential Manager, private native helper
process, and no dependency on Discord Desktop. Preserve the existing Desktop
IPC option for older settings, keep privacy filtering, and repair the
single-file bundle's stale Discord Application ID Save handler. The official
SDK is not yet enabled/downloaded for this application, so the native helper
cannot be built or live-tested; Web Config reports that prerequisite rather
than silently falling back to IPC. Focused transport tests pass.
[Release notes](../releases/PAFPlayer_v592_discord_social_sdk_release_notes.md).

## V591 — October 21, 2026

Remove the decoder-restart silence when locked-session bass reduction changes
on buffered WaveOut playback. Keep a named FFmpeg bass filter and send live gain
commands through a private pipe, retaining the same decoder, output queue and
playback clock. Route web bass controls and all selected output devices through
the same path. Preserve settings, shelf response and legacy FFplay fallback.
Real PCM continuity and muted native WaveOut checks passed; 69/70 relevant tests
passed with the previously recorded seek-test failure unchanged.
[Release notes](../releases/PAFPlayer_v591_live_bass_transitions_release_notes.md).

## V590 — October 20, 2026

Repair bass reduction while locked with a read-only Windows session lock query,
private pointer-safe API declarations, and correctly captured fallback errors.
Fix the bass-change restart so stopping the decoder rebuilds the current song
instead of entering natural EOF and advancing the playlist. Expose the last
observed lock state and effective bass shelf in web status diagnostics. Retain
all existing setting IDs, percentage mapping, CLI overrides, and one-second
polling. Real lock/unlock and decoded-audio checks confirm the repaired path.
[Release notes](../releases/PAFPlayer_v590_locked_bass_session_detection_release_notes.md).

## V589 — October 20, 2026

Add editable percentage fields beside both Web Playback bass sliders and
describe their current reduction or boost in plain language. Keep the shuffle
lifetime unit beside its numeric value and disable the control outside Shuffle
by history, which is the mode that uses the saved history shuffle cache.
Preserve existing setting IDs and stored values.
[Release notes](../releases/PAFPlayer_v589_bass_and_shuffle_controls_release_notes.md).

## V588 — October 20, 2026

Remove the redundant “Live spectrum” text above the web visualizer and shorten
the output-format status chip from “Output:” to “Out:”. Audio, visualizer data,
and configuration behavior are unchanged.
[Release notes](../releases/PAFPlayer_v588_web_visualizer_labels_release_notes.md).

## V587 — October 20, 2026

Keep the current song playing through the F2 rename prompt and filename
change. Windows FFmpeg blocks direct renames of an open source, so F2 stages
the new name as a hard link to the same audio bytes, updates session playlist
references, and recycles the old name after the decoder closes. This preserves
the running decoder and output stream. Document the brief period when both
names exist and the hard-link volume requirement. Correct the stale F2 key
table in the main manual.
[Release notes](../releases/PAFPlayer_v587_live_f2_rename_release_notes.md).

## V586 — October 20, 2026

Add `--install-survey-dry-run`, a ten-section first-install rehearsal that
shows current defaults, saved values, favorites, effects, and valid choices.
Sections and questions can be skipped, aborted, or finished early with assumed
defaults. A proposed-change summary precedes discard, restart, or an explicitly
confirmed save to the existing named Global Config profile store. The optional
post-save load requires two separate typed confirmations. Survey registry reads
do not trigger legacy migration; playback, playlists, tray ownership, and active
settings are untouched unless the user explicitly loads the saved profile.
[Release notes](../releases/PAFPlayer_v586_install_survey_dry_run_release_notes.md).

## V585 — October 20, 2026

Replace the web configuration's 200-item tray-icon combination gallery with
two compact button groups: twenty button types and ten colors. Selecting either
immediately applies the resulting type/color combination, highlights both
active choices, and redraws the type previews in the selected color.
[Release notes](../releases/PAFPlayer_v585_tray_icon_selector_release_notes.md).

## V584 — October 20, 2026

Change the factory/default saved-shuffle lifetime from 5 hours to 72 hours.
Keep Fav, Def, and their cycle button on one horizontal row, with the cycle
button to the right, so choice tools do not add unnecessary vertical height.
Place the Floating Lyrics song-title duration textbox immediately to the right
of its slider on that same row. Keep the main Playlist panel focused on options
and open the active track list/editing tools in a separate tab; explain exactly
what Playlist repair changes. Replace the experimental large-title button grid
with independent title-type, coloring, and content dropdowns with Fav/Def/Cycle.
Preserve large playback-device default masks through the durable fallback store.
Add a live-sized tray hover-art control. Add lock-screen install detection,
conditional UAC/reboot guidance, install/repair, and confirmed Test Lock Screen
Now controls. Start Folder Monitoring results collapsed and document its modes
and file-safety boundaries.
[Release notes](../releases/PAFPlayer_v584_shuffle_default_choice_layout_release_notes.md).

## V583 — October 20, 2026

Prepare one predicted playlist successor as a coherent, bounded result and
reuse its metadata, ReplayGain decision, edge-silence bounds, lyrics, artwork
cache, and warmed file data at handoff. Use a single latest-wins worker with
generation and file-signature invalidation so rapid navigation, queue changes,
missing files, and mutations cannot publish stale data or grow memory without
bound. Add structured transition timing, a focused 6,000-slot diagnostic, and
a Playback silence/overlap control. Positive timing adds an intentional gap;
negative values are saved but remain inactive until safe dual-stream mixing is
implemented. Decoder/device startup remains single-stream, so zero lag is not
claimed. [Release notes](../releases/PAFPlayer_v583_large_playlist_transition_release_notes.md).

## V582 — October 20, 2026

Remove the `broth`, `grown`, `lean`, and `kidding` Emojimaxx substitutions.
[Release notes](../releases/PAFPlayer_v582_emojimaxx_cleanup_release_notes.md).

## V581 — October 20, 2026

Show ten-second Steam game start/stop notices in the console HUD and directly
below the web song title. Include the game name and the current visualizer and
idle-gallery effects. Keep notices across track changes, expire them while
paused, and avoid resetting them on routine detection or web polls. Failed scans
do not masquerade as a game exit. Reuse the existing web poll and cached monitor;
audio, command routing, configuration IDs, and Steam defaults are unchanged.
[Release notes](../releases/PAFPlayer_v581_steam_activity_notices_release_notes.md).

## V580 — October 19, 2026

Add default-on Steam controls to halve the console visualizer frame budget and
suppress idle artwork galleries while a local Steam game runs. Detection uses
a cached background process/library scan and never gates audio. Remote artwork
now uses the full player renderer, inherits server appearance, and supports
independent server/on/off timed lyrics. Both trays have Options; remote Options
shares the renderer's GUI thread. Tray-only launches detach with unique logs;
`--foreground` retains attached diagnostic behavior. Record the two-mode Emoji
coloring selector in the TODO. Preserve existing settings IDs and V579's test
instance isolation. [Release notes](../releases/PAFPlayer_v580_remote_tray_and_steam_release_notes.md).

## V579 — October 19, 2026

Prevent embedded unit tests, standalone `unittest` methods, and in-process
pytest playback tests from forwarding their temporary playlists to a running
official player. Test calls
to `main()` use a trayless, non-owning additional-instance path and do not
start an ownership-claim watcher. The live 174-track playlist file was intact;
the old test run had replaced only the owner's in-memory queue with a temporary
one-track playlist. A focused regression test now asserts that the one-track
scenario neither acquires nor forwards to the official instance.
[Release notes](../releases/PAFPlayer_v579_test_instance_isolation_release_notes.md).

## V578 — October 19, 2026

Predict the next playlist track after normal shuffle rotation and recent-play
cooldown, and honor queued songs, resume successors, and forward visit history.
Run the prediction and its file/history checks in the bounded background
prefetch worker. This lets V577's metadata and cover-art cache target the song
more likely to play and removes the old synchronous neighbor scan from current
track startup. Random selection and late queue changes remain unpredictable;
the per-track audio worker still restarts between songs, so zero audible lag is
not claimed. [Release notes](../releases/PAFPlayer_v578_successor_prediction_release_notes.md).

## V577 — October 19, 2026

The tray-only menu can save the official player's current source audio through
a native Save As dialog. The streamed transfer verifies the owner and logical
track visit, refuses overwrites, shows progress, and remembers destination
folders separately for each remote server. Add explicit, checksum-verified
private FFmpeg setup via `--setup-ffmpeg`, with version reporting and no PATH
change. Warm likely playlist successor metadata, ReplayGain, silence bounds,
and console cover art on a bounded background worker; full gapless output is
still pending. Align the reported Vial album HUD field with its Play-path
occurrence, remove `graveyard`/`fried` Emojimaxx substitutions, and clarify
the custom frequency spread editor while retaining named profiles. The install
survey remains deferred. [Release notes](../releases/PAFPlayer_v577_remote_save_setup_release_notes.md).

## V576 — October 18, 2026

Add independent Progress Bar Invert order and Invert palette controls while
retaining existing color mode IDs. Add a beat-triggered color mode overlay that
blends a per-cell gradient over another base mode. Route standalone positive
and negative command-line timestamps through the authenticated official-instance
handoff, with boundary clamping in the playing and paused seek paths. Add 25
half-screen rainbow DRCS console title designs and an Experimental Web Config
selector and timed preview. Align the startup resume line and simplify the
MonkeyMote listener message; its multiple-client support is documented in the
MonkeyMote guide. [Release notes](../releases/PAFPlayer_v576_progress_seek_title_release_notes.md).

## V575 — October 18, 2026

Keep the compact console volume readout readable at every rainbow hue by
preserving its hue while lifting dark blue and violet foreground colors to a
minimum luminance. Add an all-volume regression test. [Release notes](../releases/PAFPlayer_v575_readable_volume_rainbow_release_notes.md).

## V574 — October 18, 2026

Stop the remote tray client from restarting the Floating Lyrics track intro and
its hide timer every 50 milliseconds. Apply visibility changes once, including
startup with lyrics already enabled, and cancel stale intro timers on real cues.
Use the owning Tk interpreter for lyric controls and a native HICON argument for
tray cleanup. Render Whip Emojimaxx hieroglyphs through Segoe UI Historic when
needed. Preserve V573 character recovery and setting IDs. Document the existing
`--web-port=PORT` override for port 666.

143 focused/related tests passed. Player and 21 embedded modules compiled; two
actual isolated player/client runs showed stable lyric visibility and clean
shutdown. V575 was published by another chat before this V574 snapshot was
finalized; the newer working source retains these fixes and was not rolled back.
[Release notes](../releases/PAFPlayer_v574_stable_remote_floating_lyrics_release_notes.md).

# Detailed release history

This retrospective index covers V1–V570, followed by the V571 documentation release, the V572 Last.fm web-tab release, and the V573 lyric character recovery release. Original detailed entries are retained. The 241 formerly filename-only entries were checked against archived code: 239 have a source diff against the nearest earlier full snapshot, one is the earliest surviving source, and one is an integration script rather than a full player build. Version-specific tests and changed code informed the summaries; they are historical inferences, not runtime validation. Gaps and internal-version conflicts remain identified rather than assigned invented behavior.

Archive filename/internal-version conflicts: V57→V56, V60→V59, V62→V61, V63→V61, V189→V120, V195→V192, one V199 snapshot→V120, and V415→V414. These filenames alone do not establish the named release.

## V573 — October 18, 2026

Recover defined Windows-1252 symbols that arrived in lyrics as U+0080–U+009F controls, including U+0089 as `‰`. Decode invalid UTF-8 lyric sidecars as Windows-1252, normalize embedded and direct lyric text, and guard Floating Lyrics just before bitmap rendering. Lyric files remain unchanged. Add focused regression tests. [Release notes](../releases/PAFPlayer_v573_lyric_character_recovery_release_notes.md).

## V572 — October 17, 2026

Move the Last.fm profile and forced-scrobble controls out of Metadata / Maintenance into a dedicated Last.fm web configuration tab. Retain the existing profile endpoint, local-only username update rule, playback action routing, and scrobble eligibility. Add focused tab and action-group regression checks. [Release notes](../releases/PAFPlayer_v572_lastfm_web_tab_release_notes.md).

## V571 — October 17, 2026

Replace 241 filename-derived history entries with specific descriptions inferred from archived source changes and version-specific regression checks. Record the source-comparison evidence, identify source-only version gaps, and state when a file is an integration script or only a version-marker change. Playback behavior is unchanged. [Release notes](../releases/PAFPlayer_v571_code_verified_release_history_release_notes.md).

## V570 — October 17, 2026

Reconstruct the historical release index from surviving archived source, release notes, and replacement backups. Preserve existing detailed descriptions, identify ambiguous labels and gaps, and organize root backups and generated reports. Playback behavior is unchanged. [Release notes](../releases/PAFPlayer_v570_release_history_reconstruction_release_notes.md).

## V569 — October 16, 2026

Fix the tray lyric popup's repeated `ctypes.ArgumentError` while paused.
Wallpaper queries assigned a string parameter type to the shared Windows API
wrapper, while tray placement passed a rectangle. Give popup and wallpaper
calls private typed wrappers; preserve pointer-sized window/GDI handles and
one shared paint-structure type. Release popup window classes on close.
Contain lyric popup failures and retry on changed content or disable/re-enable,
without repeatedly throwing from the timer callback on the same paused lyric.

116 focused and relevant regression tests passed, including real Windows
popup painting and resource checks under the conflicting legacy signature.
An older track-details test fixture now supplies the existing runtime app
settings interface; its assertions remain unchanged. Both real MonkeyMote
clients and lyrics were confirmed working by the user on V568; protocol code
is unchanged. Manual full-player V569 restart verification remains outstanding.
[Release notes](../releases/PAFPlayer_v569_tray_popup_api_isolation_release_notes.md).

## V568 — October 16, 2026

Support up to eight simultaneous MonkeyMote clients with independent sessions
and a synchronized command gate. Add the MonkeyMote web tab, enabled by default,
confirmed permanent disable, editable live port and session/permanent choices.
Add --monkeymote-port; preserve legacy JSON configuration, saved preference IDs
and official-owner-only commands. Bind a replacement port before retiring the
old listener; retain pause acknowledgments across local changes between polls.
Return an empty correlated list for unsupported artist/genre Details drill-down.
The user verified V567 Details and Lyrics on the real iPad. V568 multiple-device
and web behavior has focused automated checks; physical two-device testing is
still pending. No full library browsing or automatic discovery is added.
[Release notes](../releases/PAFPlayer_v568_monkeymote_multiple_clients_release_notes.md).

## V567 — October 16, 2026

Add read-only MonkeyMote Details for selected future playlist members, bounded
metadata caching, proactive lyric-text publication, and loopback-only bounded
protocol diagnostics. Prefix the opt-in listener announcement with 💰.
The iPad verified V566 controls, queue order/selection, artwork, and backlog
prevention; V567 future-track Details and Lyrics still require its restart test.

## V566 — October 16, 2026

Publish the active upcoming playback sequence and notify MonkeyMote when it
changes. Resolve phone selection to its originally displayed track, prioritize
that track through the official play-next/transport path, and suppress repeated
transport commands until the prior transition is acknowledged. Add current
cover transfer. These behaviors were verified on the user's iPad; the initial
lyric response did not display there, leading to V567 follow-up work.

## V565 — October 16, 2026

Introduce an opt-in home-network MonkeyMote Winamp compatibility listener,
manual host/port connection, playback status and controls, and current playlist.
The user's real MonkeyMote Music Remote HD iPad connected and controlled the
official player. Follow-up testing exposed stale order/selection and repeated
transport backlog, addressed in V566. Android remains unverified.

## V564 — October 15, 2026

Add a narrow open remote-control API for mobile remotes and homescreen widgets:
status, pause, resume, and toggle-pause. No secret or account setup is
required; existing browser control routes remain unchanged.

## V563 — October 15, 2026

Replace the tray-only client's simplified floating-lyric label with the exact
`ExternalAlbumArtWindow` floating renderer used by the player. Remote state now
drives that shared renderer's lyric, progress, track identity, playback clock,
animation phase, and running/paused state. Its unchanged preference API is
redirected per server to the tray's roaming AppData JSON rather than the local
player registry.

## V562 — October 15, 2026

Add **Reload tray from updated PAFPlayer.py** to the remote tray's right-click
menu. Reload relinquishes tray ownership, closes its overlays and connections,
then replaces the process from the current single-file player on disk. Permit
only one tray-only client per Windows logon, make callback diagnostics optional
for the intentionally small remote runtime, and correct 64-bit native window
handle declarations during popup shutdown. Remote icon and tooltip choices now
persist per server under roaming AppData instead of a portable sidecar.

## V561 — October 15, 2026

Replace proactive Windows lyric notifications with PAFPlayer's own bright,
click-through lyric tooltip above the notification-area icon. It updates when
the sung line changes, requires no mouse hover, never activates or covers the
tray icon, and works for both official and remote tray clients.

## V560 — October 15, 2026

Color the HUD `Play:` label bright yellow while paused and bright red after
Stop, while retaining its original green during playback. Prewarm the first
three lyric lines before audio starts so the first sung cue does not pay cold
Emojimaxx/Unicode layout costs. Remote tray clients now toggle local floating
lyrics with Ctrl+Alt+F and local album art with Ctrl+Alt+A, synchronize at one
heartbeat per second while overlays are active, extrapolate against server
timestamps between heartbeats, and download the lyric timeline only when its
revision changes.

## V559 — October 15, 2026

Make Ctrl+C/Ctrl+Break a genuinely immediate console reset: restore the ANSI/DEC
terminal state (including the character-set reset used by the pentagram display),
kill the active decoder without a wait, and exit directly instead of entering
tray, web-server, media-session, and GUI shutdown joins.

## V558 — October 15, 2026

Reduce recurring work across the player, tray, library search, and Web Config:
debounce superseded whole-library reconciliation walks, coalesce tray registry
reads, throttle mouse-move snapshots for the album-art hover card, and retain the
200-icon web gallery DOM/canvases between status polls instead of rebuilding them.

## V557 — October 15, 2026

Give J and QQ the same indexed song-selection dialog with deliberately different
scopes: J is restricted to current-playlist members, while QQ searches the broad
known music catalog (`everything.m3u`, its fallback index, and live library
reconciliation). Selecting a song already in the playlist now queues it next
instead of reporting that it is already present.

## V556 — October 15, 2026

Make the lyric tray option proactively publish a Windows notification whenever
a new lyric is displayed, with no mouse hover required. Keep playlist visit
history synchronized when the shuffle cooldown substitutes a candidate, so a
triple-left click returns to the track that actually just played.

## V555 — October 15, 2026

Render native tray-chooser previews at the icon renderer's intended 32×32 size,
so symbols are centered and fully visible before selection. Decode packed
notification-area callback events through `LOWORD(lParam)`, restoring the
deliberate 0.666-second full-information album-art hover on newer Windows shells.

## V554 — October 15, 2026

Place every ordinary single/base key—including arrow and navigation keys—before
F1–F10 in key-ordered Help, while retaining all modifiers on the base key's
line. Make the console playlist browser poll for decoder completion instead of
blocking indefinitely in `getwch`, so reaching EOF closes the view and advances
to the next playlist track normally.

## V553 — October 15, 2026

Keep tray right-click responsive by rendering 20 genuine type previews instead
of allocating 200 GDI bitmaps synchronously before opening the menu, and contain
menu errors inside the tray thread. Turning Test Tone off now immediately
repaints the normal controls row, removing its instructions.

## V552 — October 15, 2026

Add Fav/Def controls to Playback **Channels**. Correct locked-session detection
by testing whether Windows permits switching to the returned input desktop;
the previous handle-only check could mistake the secure lock desktop for an
unlocked session and therefore leave the bass shelf unchanged.

## V551 — October 15, 2026

Replace the recolor-heavy tray gallery with 20 distinct icon types and 10
independent colorways (200 combinations), arranged as type → color in the
native menu. Fix saved styles above the old 20-icon limit reverting during the
two-second tray refresh. Add the persistent, opt-in **Full info on tooltip**
menu setting; a stationary 0.666-second hover opens the click-through album-art
and track-information card.

## V550 — October 14, 2026

Change floating-lyrics hit testing from the lyric image's rectangular bounds
to its actual painted glyph pixels. Transparent padding, letter/line gaps, and
empty window space now click through, while Ctrl and explicit edit mode retain
whole-window interaction.

## V549 — October 14, 2026

Make the explicit `--bass-reduction-while-locked=on|off` form permanently
update the saved checkbox while retaining bare switches as session-only
overrides. Add `--default-bass-reduction-percent-while-locked=0..100` to set
the restore-default percentage; its factory value remains 50%.

## V548 — October 14, 2026

Make Bass Reduction while Locked audible through the default buffered WaveOut
renderer by applying its low-shelf filter before channel expansion. Add
validated, session-only CLI overrides for enabling/disabling the feature and
selecting a 0–100% reduction amount.

## V547 — October 14, 2026

Spell out `Repeat track` in the console HUD whenever single-track repeat is
active. While Test Tone mode is active, replace the normal controls row with
the selected tone's live values and concise keyboard/mouse instructions.

## V546 — October 14, 2026

Remove the over-eager `entire` and `powder` Emojimaxx substitutions, and change
the singular `secret` substitution from a padlock to 🤫 for a clearer lyrical
meaning.

## V545 — October 14, 2026

Guarantee that the alternate key-ordered help view places A–Z before F1–F10,
then all remaining keys. Make native and Web Config tray-icon selections
reliable by tracking the requested style until the tray thread applies it,
acknowledging web changes, and re-adding the notification icon if Explorer
rejects an in-place refresh.

## V544 — October 14, 2026

Expand the native tray picker to 50 pictorial choices in five compact columns,
add an alternate alphabetic/function-key console-help view toggled by a bare
modifier, make `Shift+F2` the preferred previous karaoke treatment key, and
replace Discord channel webhooks with local Discord profile Rich Presence.
The progress demo now spells out every temporary setting it demonstrates.

## V543 — October 14, 2026

Make `F2` rename the current audio file and optionally repair its exact path in
the current and neighboring playlists, with live HUD progress and verified
playlist backups. Reorganize and clarify Web Config, reverse live-log order,
confirm global-hotkey disabling, eliminate the literal `\\n\\n` fragment, and
keep tray-hover callback failures in the logfile instead of the console.

## V542 — October 14, 2026

Complete the Test Tone TODO: add a native-output tone studio to Speaker
Expansion Matrix, `Ctrl+T` mode switching, held arrow/mouse editing, five
patterns, unlimited simultaneous independently editable tones, tone selection
and creation gestures, and named save/load sets with dated console previews.

## V541 — October 14, 2026

Add a 20-design tray-icon gallery to Web Config and the native right-click
menu, persist the selected design, and apply changes without restarting.
Make the artwork hover deliberate, non-overlapping, and click-through so it
cannot obstruct tray interaction.

## V540 — October 14, 2026

Add working favorite/default controls for exact Playback Device selections and
Bar artwork blend modes. Repair the rejected **Auto-set to tallest** web action.
Replace the Floating Lyrics **EMX cfg** caption with a tooltip-equipped 🌐 link
to its Web Config section. Add a dedicated Discord setup help page that explains
secure webhook creation and the important distinction between channel webhook
posts and Discord profile Rich Presence.

## V539 — October 13, 2026

Repair the changelog's release ordering so all version entries appear in
reverse numerical chronology, newest first. Entries that share a version remain
together with the newer dated entry first.

## V538 — October 13, 2026

Move the **Beat visual timing correction** millisecond value to an editable box
on the right of its slider, add an easy ±15 ms snap-to-zero zone, and make `0 ms`
the default. Phase-lock progress-bar beat lookup to the canonical millisecond
source timestamp shared by lyrics, spectrum, and playback progress, retaining
live spectrum only as a startup fallback.

## V537 — October 13, 2026

Make playlist resume bookmarks durable during playback: save the selected track
before decoder startup and checkpoint its playhead about every two seconds. This
fixes Ctrl+C/Ctrl+Break exits bypassing the prior save-on-`stopped` path and
relaunching on an unrelated shuffled song.

## V536 — October 13, 2026

Restore adaptive progress-bar flashing during ordinary file playback by consuming
the current spectrum instead of depending exclusively on the precomputed beat
timeline. Color-intensity flashes now decay spatially behind the playhead instead
of coloring every filled cell identically. Repair 0-based Artwork Seaming
favorite/default validation. Rename **Tallest** to **Set to tallest** and add a
persistent **Auto-set to tallest** visualizer-row control that follows terminal
geometry changes.

## V535 — October 13, 2026

Resume near-end playlist bookmarks fifteen seconds before the end instead of
restarting the track. Playlist bookmarks now remember their queue successor, so
if the bookmarked file disappears before the next launch, playback continues at
that next track (legacy bookmarks use the first remaining playlist entry). Add a
persisted **Fresh shuffle after** hour control to Web Config's Playback section;
the five-hour default remains unchanged.

## V534 — October 13, 2026

Add `--simulated-playlist-run PLAYLIST`, a three-minute audio-free stress run of
the real history shuffle, rotating queue, and bounded recent-track selection
core. Simulated visits remain process-local, progress is shown every ten seconds,
and a detailed JSON pass/fail audit is saved under `tests\reports`. The optional
`--simulated-playlist-seconds=N` override supports quick diagnostics and tests.
The simulator exposed an adjacent-album-alias hole, so launch cooldown visits now
persist both literal path and Artist+Song identity; alternate album copies are
rejected immediately rather than waiting for earned play history.

## V533 — October 13, 2026

Revalidate shuffle candidates whose per-path history was cached as “Never,” allowing shared Artist+Song history to enforce the three-hour cooldown across duplicate album, EP, and single copies.

## V532

Removed both `stripe` and `stripes` Emojimaxx substitutions so those words remain plain text.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v532_emojimaxx remove_stripes_release_notes.md`, `PAFPlayer_v532_emojimaxx remove_stripes.py`.

## V531

Removed the misleading `stripes` Emojimaxx substitution while retaining the separate singular `stripe` mapping.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v531_emojimaxx remove_stripes_release_notes.md`, `PAFPlayer_v531_emojimaxx remove_stripes.py`.

## V530 — October 12, 2026

Put elapsed/total time at the end of the lock-screen title row, reserve the second row for `🎤` lyrics, and optionally append `v530` after album/year. Existing enabled lock-screen users receive the version display once during migration; new/default configurations leave it off. When PAFPlayer is playing, its Windows media card now reclaims focus after Chrome has remained paused or stopped for 60 seconds, without interrupting actively playing Chrome media.

## V529 — October 12, 2026

Ship a versioned V529 lock-screen companion so first run detects and upgrades V528 without renewed elevation while the existing signing certificate remains trusted. Apply a subtle 2%-of-lyric-font rightward optical correction to Emojimaxx solution labels in Web Karaoke, Floating Lyrics, and Artwork Lyrics.

## V528 — October 12, 2026

Embed the signed lock-screen MSIX, certificate, installer, and integration in the single-file player. Add `--install-lockscreen` and read-only `--check-lockscreen`; normal first run attempts the same guarded installation once per Windows user.

## V527 — reused version identifier

Two distinct historical entries use V527; both are retained below.

### V527 — October 13, 2026

Preserve the visible space after the `cut` Emojimaxx scissors glyph in Windows Terminal by adding the same terminal-only safety treatment used for other glyphs with inaccurate cell advances.

### V527 — October 12, 2026

Move the canonical lock-screen Python module into `lockscreen/src` and update the installer, diagnostics, bundle synchronizer, and regression tests to use its new source location. Runtime behavior remains embedded in the single-file player.

## V526 — reused version identifier

Two distinct historical entries use V526; both are retained below.

### V526 — October 13, 2026

Remove the `sneak`/`sneaked`/`sneaking` Emojimaxx substitutions and clarify repeat-mode labels as `Repeat track`, `Repeat current folder`, `Repeat playlist`, and `Repeat OFF`.

### V526 — October 11, 2026

Rearrange lock-screen detailed status as artist/title, playback counter with current lyric, and album with optional year. Use an en dash between artist and title.

## V525 — October 11, 2026

Remove the `fund` and `talent` Emojimaxx substitutions. No active Emojimaxx TODO entries remain.

## V524 — October 11, 2026

Fix tray-only hover-window startup after the main tray module configured `RegisterClassW` with its own ctypes structure. Enable the three-hour shuffle cooldown at selection time, searching one bounded queue rotation for a non-recent alternative and falling back safely for short/all-recent playlists.

## V523

household tray controls and native hover card.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v523_networked tray_controls_release_notes.md`, `PAFPlayer_v523_networked tray_controls.py`.

## V522

household tray controls.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v522_networked tray_controls_release_notes.md`, `PAFPlayer_v522_networked tray_controls.py`.

## V521

responsive audio controls.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v521_responsive audio_controls_release_notes.md`, `PAFPlayer_v521_responsive audio_controls.py`.

## V520

lock-screen album and playback counter.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v520_lock screen_album_and_counter_release_notes.md`, `PAFPlayer_v520_lock screen_album_and_counter.py`.

## V519

leaner visualizer output and earlier lock-screen lyrics.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v519_lean visualizer_and_early_lock_lyrics_release_notes.md`, `PAFPlayer_v519_lean visualizer_and_early_lock_lyrics.py`.

## V518

stable lock-screen lyric updates.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v518_lockscreen stable_lyrics_release_notes.md`, `PAFPlayer_v518_lockscreen stable_lyrics.py`.

## V517 — October 8, 2026

Remove the `goddamn` Emojimaxx substitution.

## V516 — October 8, 2026

Remove the low-value `answer`, `job`, `creep`, `halo`, and `speck` Emojimaxx substitutions, and replace the `guys` handshake sequence with a people-group symbol. No exact `lightly` mapping existed.

## V515

managed lock-screen publisher.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v515_managed lockscreen_release_notes.md`, `PAFPlayer_v515_managed lockscreen.py`.

## V514

lock-screen background registration.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v514_lockscreen background_registration_release_notes.md`, `PAFPlayer_v514_lockscreen background_registration.py`.

## V513

versioned lock-screen app name.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v513_lockscreen versioned_name_release_notes.md`, `PAFPlayer_v513_lockscreen versioned_name.py`.

## V512

visible native lock-screen status.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v512_lockscreen visible_status_release_notes.md`, `PAFPlayer_v512_lockscreen visible_status.py`.

## V511

A replacement backup declares this version internally, but no dedicated release snapshot or release note was found. Its specific changes remain unknown.

Evidence: `PAFPlayer.py.bak.202610071348.replaced-by-chatgpt.bak` in `C:\BAT\PAFPlayer\releases`.

## V510

lock-screen identity, badges and activation diagnostics.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v510_lockscreen identity_and_badges_release_notes.md`, `PAFPlayer_v510_lockscreen identity_and_badges.py`.

## V509

lock-screen activation diagnostics.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v509_lockscreen activation_release_notes.md`, `PAFPlayer_v509_lockscreen activation.py`.

## V508 — October 6, 2026

Add a guided Windows 10 lock-screen companion installer that validates the signed package and bundled x64 dependencies, prompts before certificate trust, installs in the interactive user's account, and verifies registration. Provide a portable bundle and archive superseded lock-screen setup files and build output.

## V507 — October 5, 2026

Enlarge the screensaver settings window; add per-machine sign-in on normal fullscreen exit; require a one-second key or mouse-button hold, two key hits, or two seconds of pointer motion to dismiss. Player Close requests a normal sidecar exit so the sign-in setting can take effect.

## V506 — October 5, 2026

Apply the saved Floating Lyrics title duration at startup, retain changes through track transitions, and use 25 seconds when no preference exists.

## V505 — October 5, 2026

Add a packaged Windows 10 lock-screen companion with a detailed-status declaration, official-instance status verification, and a 15-minute background refresh task. The signed package awaits certificate trust and registration on this machine.

## V504

options on each tray computer.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v504_machine tray_options_release_notes.md`, `PAFPlayer_v504_machine tray_options.py`.

## V503

household tray clients and native tag viewer.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v503_remote tray_native_tag_viewer_release_notes.md`, `PAFPlayer_v503_remote tray_native_tag_viewer.py`.

## V502

web progress lyric hover.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v502_progress lyric_hover_release_notes.md`, `PAFPlayer_v502_progress lyric_hover.py`.

## V501

Floating Lyrics title duration persistence.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v501_floating lyrics_title_duration_persistence_release_notes.md`, `PAFPlayer_v501_floating lyrics_title_duration_persistence.py`.

## V500

tray double-click Play/Pause.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v500_tray double_click_release_notes.md`, `PAFPlayer_v500_tray double_click.py`.

## V499

Windows tray icon.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v499_tray release_notes.md`, `PAFPlayer_v499_windows tray.py`.

## V498

Focused solution-distance range.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v498_release notes.md`, `PAFPlayer_v498_solution distance_fifty_percent_range.py`.

## V497

Signed solution distance percentages.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v497_release notes.md`, `PAFPlayer_v497_signed solution_distance_percent.py`.

## V496 — October 4, 2026

Fix floating cues disappearing whenever an Emojimaxx solution is present; isolate solution rendering errors from the lyric. Add Artwork and Floating Lyrics solution controls to Web Config and place each surface's Emojimaxx settings on its own row.

## V495 — October 4, 2026

Bound Ctrl+Break shutdown when the artwork GUI thread stalls, keep fast aborts during track transitions, and fix Web queue status reads during startup.

## V494 — October 4, 2026

Add independent Floating, Web, and Artwork Lyrics solution size, distance, over/under, color, opacity, and lyric-color inheritance controls. Split mixed-coverage emoji runs for font fallback. Shorten queue lock sections implicated in slow track handoffs.

## V493

track handoff profiling.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v493_release notes.md`, `PAFPlayer_v493_track handoff_profiling.py`.

## V492 — October 4, 2026

Align floating teeny answers with mixed-font lyrics, fall back to Segoe UI Symbol for missing emoji-font glyphs, and save only changed settings at track handoff.

## V491

Removed the nonexistent EmojiMaxx configuration buttons from the web Artwork and Floating Lyrics sections while retaining the real controls.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v491_release notes.md`.

## V490

Floating teeny solutions.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v490_release notes.md`, `PAFPlayer_v490_floating teeny_solutions.py`.

## V489

Volume keys and bass-lock persistence.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v489_release notes.md`, `PAFPlayer_v489_volume keys_bass_lock_persistence.py`.

## V488

Console volume entry.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v488_release notes.md`, `PAFPlayer_v488_console volume_entry.py`.

## V487

Restored the intermediate half-scrolled frame during sequential Console Karaoke line changes by matching the scroll step to its 5 Hz refresh cadence.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v487_release notes.md`.

## V486 — October 1, 2026

Fuse exact luma artwork composition, reduce Ghost Frames allocations, cache lyric fonts and restart floating color pacing on cue changes. Short actual-terminal renderer tests reached 59.7/89.8/118.5 FPS at 60/90/120 targets; sustained full-player results remain unverified. Sandbox-only release.

## V485 — October 1, 2026

Accelerate artwork-cell composition and native delta encoding without changing visual settings; use high-resolution frame pacing on Windows Python 3.10. Avoid audio restarts for inactive bass preferences and reduce bass-settings registry polling. The actual-terminal, real-spectrum renderer benchmark reached 59.9/85.2/91.9 FPS at 60/90/120 targets; full-player post-restart throughput is not yet verified.

## V484

Restored the intermediate half-scrolled frame during sequential Console Karaoke line changes by matching the scroll step to its 5 Hz refresh cadence.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v484_release notes.md`, `PAFPlayer_v484_instant_ctrl_break_cleanup.py`.

## V483

Reorganized web Playback rows: Volume leads the second row; bass boost/reduce has its own row; locked-bass reduction has its own checkbox-and-slider row.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v483_release notes.md`.

## V482

Based on V481; retains bass-while-locked and floating-title-duration changes.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v482_release notes.md`, `PAFPlayer_v482_fixed rows_and_windows_lyrics.py`.

## V481

Added a functioning Bass Reduction while Locked checkbox with a dependent 0–100% reduction slider.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v481_release notes.md`.

## V480

keep playing after current-track removal.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v480_release notes.md`.

## V479

Floating Lyrics center-button chrome fix.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v479_release notes.md`.

## V478

quiet web visualizer initialization.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v478_release notes.md`, `PAFPlayer_v478_floating lyrics_center_over_visualizer.py`.

## V477

web visualizer toggle interaction.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v477_release notes.md`.

## V476

direct screensaver bridge launch.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v476_release notes.md`, `PAFPlayer_v476_next track_title_seconds.py`.

## V475

preserve console output during shutdown.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v475_release notes.md`, `PAFPlayer_v475_web error_reporting.py`.

## V474 — September 29, 2026

Added an optional standalone visual screensaver with timed lyrics, artist/title, artwork brightness and local Show/Close controls. Default off; keeps existing configuration IDs. Separate process, bounded polling/images and Windows preview support. [Architecture and manual checks](../screensaver/docs/README.md);

## V473

A replacement backup declares this version internally, but no dedicated release snapshot or release note was found. Its specific changes remain unknown.

Evidence: `PAFPlayer.py.bak.202609291554.replaced-by-chatgpt.bak` in `C:\BAT\PAFPlayer\releases`.

## V472

The surviving V472 file is a one-time integration script, not a full player snapshot. It embeds the visual screensaver module into V471, adds screensaver web routes and activity tracking, and updates the program version after checking and backing up the starting source. The resulting V472 source is not present in this archive.

Evidence: `PAFPlayer_v472_integrate.py` in `C:\BAT\PAFPlayer\releases`; not a full source snapshot.

## V471

live screen-lock bass transition.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v471_release notes.md`, `PAFPlayer_v471_before visual_screensaver.py`.

## V470

persistent Discord and sleep bass controls.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v470_release notes.md`, `PAFPlayer_v470_persistent_discord_and_bass_comfort.py`.

## V469

Reorganized the web control surface: Playlist and Tags appear before Console.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v469_release notes.md`, `PAFPlayer_v469_control_organization_and_rainbow_range.py`.

## V468

Made the web Tags section functional with an explicit Expand all tags.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v468_release notes.md`, `PAFPlayer_v468_web_tags_expander_and_artwork_rendering.py`.

## V467

Fixed the web Progress Bar control crash. progress_color_mode is now shared.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v467_release notes.md`, `PAFPlayer_v467_progress_control_stability_and_choice_cycle_layout.py`.

## V466

Sandbox fresh playlist start.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v466_release notes.md`, `PAFPlayer_v466_sandbox fresh_playlist_start.py`.

## V465

Progress controls and labels.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v465_release notes.md`, `PAFPlayer_v465_progress controls_and_labels.py`.

## V464

Choice controls restored.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v464_release notes.md`, `PAFPlayer_v464_choice controls_restored.py`.

## V463

Progress colors and HUD cleanup.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v463_release notes.md`, `PAFPlayer_v463_progress colors_and_hud_cleanup.py`.

## V462

Web controls and tags.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v462_release notes.md`, `PAFPlayer_v462_web controls_and_tags.py`.

## V461

configurable floating-track introduction.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v461_release notes.md`, `PAFPlayer_v461_configurable floating_track_intro.py`.

## V460

instant abort and floating-track introductions.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v460_release notes.md`, `PAFPlayer_v460_instant abort_and_floating_track_intro.py`.

## V459 — September 28, 2026

Preserve complete song endings at slower playback speeds by applying the native decoder's duration limit to source audio before tempo processing. Faster bounded segments also stop at their requested source end. Includes V458's memory and regression repairs. Verified with real decoded ending tones and natural-completion/drain tests; the full-suite report retains historical failures explicitly.

## V458 — September 28, 2026

Bound cover-art retention and coalesce stale popup presentation work to prevent session growth. Repair partial console writes, noninteractive history reports, release identity, and legacy entry-point routing. Add full-suite discovery and on-demand memory diagnostics. The release notes report accelerated retention/frame measurements and the remaining historical test failures explicitly.

## V457

Bundled feature modules into the single-file player through an import finder and loader, allowing the archived release to run without separate feature files.

Evidence: compared V456→V457 archived source; added `_PAFBundledFeatures`, `find_spec`, `create_module`.

## V456 — September 25, 2026

Released the work already started from the V455 TODO pass: queue editing and single-instance handoff, managed drops/uploads, guided repair, folder monitoring, render books, teeny EmojiMaxx solutions, redacted live logs, opt-in Discord and CUDA experiments, Windows media settings (off by default), DCC backup/path reporting, cursor cleanup, throb persistence, and web/artwork polish. Thirty-three focused tests pass. Sixty TODO entries were completed/verified; 21 untouched entries remain. GPU acceleration and Windows lock-screen appearance require optional backends and are not claimed as live-verified.

## V455

Reorganized the web configuration into tabs and adjusted artwork controls and beat-timing presentation; the added regression check covers the tab layout and those controls.

Evidence: compared V454→V455 archived source; tests `test_v455_web_tabs_artwork_controls_and_beat_polish`.

## V454

Made Ctrl+Break restore the console cursor promptly and skip shutdown waits that delayed interruption; close paths received the same cleanup handling.

Evidence: compared V453→V454 archived source; added `close`, `close`, `close`; tests `test_v454_ctrl_break_restores_cursor_and_skips_slow_shutdown_waits`.

## V453

Expanded the web configuration tabs and frequency-warp presets, with additional layout and control polish; the diff includes a dedicated web-tab regression check.

Evidence: compared V452→V453 archived source; added `stored_lastfm_username`, `set_stored_lastfm_username`, `lastfm_profile_url`; tests `test_v453_web_tabs_frequency_warp_and_polish_contract`.

## V452

Added guarded, bidirectional loudness matching for external media so PAFPlayer volume can track external playback without an unsafe feedback loop.

Evidence: compared V450→V452 archived source; added `loudness_match_volume`, `loudness_fallback_volume`, `safety_duck`; tests `test_v452_external_media_loudness_match_is_guarded_and_bidirectional`.

## V451

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V450

Curated EmojiMaxx cow and lotus substitutions; the archived source adds a regression check for the selected replacements.

Evidence: compared V448→V450 archived source; added `_paf_registry_location`, `_paf_registry_path`, `_paf_registry_query_new_only`; tests `test_v450_emojimaxx_cow_and_lotus_curation`.

## V449

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V448

Reordered web playback controls into the requested rows. This archived source still used the pre-migration registry values; it is the last comparable snapshot before the registry change.

Evidence: compared V447→V448 archived source; tests `test_v448_web_playback_controls_have_requested_row_order`.

## V447

Fixed native audio endpoint mute probing to read the mute state without invoking SetMute; a regression check guards that read-only behavior.

Evidence: compared V445→V447 archived source; added `normalized_learned_title_selector`, `hud_play_song_anchor`, `align_hud_value_anchors`; tests `test_v447_native_audio_probe_reads_mute_without_calling_setmute`.

## V446

Added Global Config profiles and Developer’s Choice, corrected the console Pause/Unpause message, and made `PAFPlayer.py` the canonical source.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v446_release_notes.md`.

## V445

V445 — Pause reasons and artwork-detail applicability.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v445_release_notes.md`, `PAFPlayer_v445_pause_reasons_artwork_controls.py`.

## V444

V444 — V427 plus the console row-alignment fix only.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v444_release_notes.md`, `PAFPlayer_v444_v427_console_row_fix_only.py`.

## V443

Half-cell artwork performance and console stability.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v443_release_notes.md`, `PAFPlayer_v443_halfcell_artwork_native_console.py`.

## V442

Scheduled console-overlay painting.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v442_release_notes.md`, `PAFPlayer_v442_scheduled_console_overlay_painting.py`.

## V441

Atomic DRCS console chunks.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v441_release_notes.md`, `PAFPlayer_v441_atomic_drcs_console_chunks.py`.

## V440

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V439

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V438

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V437

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V436

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V435

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V434

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V433

restore artwork transport performance.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v433_release_notes.md`, `PAFPlayer_v433_restore_artwork_transport_performance.py`.

## V432

artwork delta-background safety.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v432_release_notes.md`, `PAFPlayer_v432_artwork_delta_background_safety.py`.

## V431

ANSI-safe visualizer chunking.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v431_release_notes.md`, `PAFPlayer_v431_ansi_safe_console_chunking_last_beore_v437_which-was_stable-but-didn’t-save.py`.

## V430 — September 22, 2026

Completed the active TODO list: removed the requested low-value Emojimaxx word substitutions, corrected `ladies` to use a distinct feminine mapping, and bounded/flushed large Unicode writes to real Windows console streams so half-block artwork cannot become replacement characters. Binary terminal payloads and optional direct writes now preserve all bytes across partial writes; adapters that return `None` after accepting text no longer abort playback. Eight new focused regressions plus the prior V416/V429 checks pass.

## V429 — September 22, 2026

Added the missing circled ten (❿) to Windows Terminal's generated-number spacing rule, fixing the unprotected gap in `ten of`. Extended the former 1–9 regression through 10 and added screenshot-phrase/wrapping/color tests; 13 focused checks pass. Preserves V428.

## V428

fast Ctrl+Break shutdown.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v428_release_notes.md`, `PAFPlayer_v428_fast_ctrl_break_shutdown.py`.

## V427

attribute-rule alternation repair.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v427_release_notes.md`, `PAFPlayer_v427_attribute_trailing_alternation.py`.

## V426

audible VLC resume.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v426_release_notes.md`, `PAFPlayer_v426_audible_vlc_resume.py`.

## V425

Filtered a Nest camera's ‘Live video from your Nest camera’ media session out of the active-audio monitor. The media probe now reads each session title before deciding whether its app family should count, and the HUD-row handling is adjusted with that exclusion.

Evidence: compared V424→V425 archived source.

## V424

compact HUD diagnostics.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v424_release_notes.md`, `PAFPlayer_v424_compact_hud_diagnostics.py`.

## V423

paused HUD controls and asynchronous console feedback.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v423_release_notes.md`, `PAFPlayer_v423_hud_pause_reasons_async_feedback.py`.

## V422

external-media pause reasons.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v422_release_notes.md`, `PAFPlayer_v422_external_media_pause_reasons.py`.

## V421 — September 21, 2026

Restored immediate manual Play/Space after automatic pause. Already-playing background applications are ignored at startup; overrides apply only to current applications and expire independently after inactivity, so newly started VLC can still interrupt an overridden Chrome video. Retains automatic 15-second fade and manual Pause/Stop ownership. 51 focused tests and real-worker manual-resume validation passed.

## V420 — September 21, 2026

Removed the Play/resume bypass that could disable external-media priority indefinitely while a browser stayed active. Enabled automatic pause now keeps competing media in priority; manual Pause/Stop ownership and the configured fade remain. Added decision diagnostics and verified actual audio-worker shutdown with live Chrome and VLC. Preserves V419's album-art spacing repair.

## V419

album-art emoji spacing.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v419_release_notes.md`, `PAFPlayer_v419_album_art_emoji_spacing.py`.

## V418 — September 21, 2026

Fixed browser detection's dependency on a failing helper: native Windows audio/Winamp monitoring now works independently, while an optional media-session reader provides silent-playback state. Audible tabs override conflicting paused-tab reports. Added helper diagnostics, stale-feed handling and Edge application-ID recognition; preserved manual pause ownership and the 15-second fade.

## V417 — September 21, 2026

Added WAWI-compatible GET/HEAD transport URLs and legacy state output for the existing Winamp BAT scripts. Stop now resets and waits for Play without closing the web session. Filename clicks open Explorer locally and download remotely; a small adjacent download button always saves the original audio. See  for setup, exact semantics, and validation.

## V416 — September 20, 2026

Completed the saved TODO pass; added consumed-sample playback clocks, future browser spectrum delivery and independent popup cue scheduling; eliminated stale/silence beat pulses; preserved Windows Terminal safety spaces through sung-line wrapping; retained rapid/held seeks; clarified J/Insert selection behavior; curated EmojiMaxx; corrected control icons/URL display; added persisted artwork seam strategies 0–5; and added read-only external-media detection with automatic pause/resume, manual-pause ownership, and a persisted 15-second audio fade setting. See  for decisions and validation limits.

This changelog was reconstructed from the recoverable project artifacts: the illustrated comprehensive manual and documentation archive through V30; the V97 source/supplement; the V100–V110 app-and-docs releases and canonical merged manuals; V111–V112 source/tests/docs; embedded regression contracts that preserve behavior from earlier releases; and the recovered visual-reference assets. It does not invent change details for release numbers that have no standalone or embedded evidence.

## V415

The V416 release notes refer to a saved V415 experiment. The archived file named V415 still declares V414 internally, so V415 behavior and release status remain unverified.

Evidence: `PAFPlayer_v415_up_windows_terminal_spacing.py` in `C:\BAT\PAFPlayer\releases`; `PAFPlayer_v416_release_notes.md`.

## V414

Added explicit repeat and shuffle play-order modes, including Repeat 1, Repeat Folder, Repeat playlist, Sequential, history shuffle, random shuffle, and Repeat OFF. Added actions to cycle modes forward, backward, or by double action, with bounded saved mode values.

Evidence: compared V413→V414 archived source.

## V413

Added a Repeat transport button and a playback-speed selector to the web interface. The repeat state is reflected in the button, and changing speed dispatches the existing web-set action.

Evidence: compared V412→V413 archived source.

## V412

Removed extra control and status redraws from the volume restart path, reducing work done during a volume adjustment.

Evidence: compared V411→V412 archived source.

## V411

Carried the current DRCS and Sixel enable state into visualizer transitions so a transition uses the live state rather than a stale captured value.

Evidence: compared V410→V411 archived source.

## V410

Kept visualizer command-line choices session-only and added a Ctrl+Alt+V visualizer toggle to both character and asynchronous key handling, with a latch that prevents duplicate actions while held.

Evidence: compared V409→V410 archived source.

## V409

Reduced pause/resume audio-start latency by capping the buffer used on resume at 50 ms while leaving normal launches on their configured buffer.

Evidence: compared V408→V409 archived source.

## V408

Made shuffle and repeat state visible and unambiguous: the web transport uses distinct active styling, the console announces the resulting enabled/disabled state, and the help/status display shows both modes.

Evidence: compared V407→V408 archived source; added `announce_loop_state`; tests `test_v408_shuffle_loop_web_console_and_help_state_clarity`.

## V407

Centralized detection of command-line preference overrides and kept those values in runtime settings only. Saving through the web interface no longer writes temporary CLI choices into global preferences.

Evidence: compared V406→V407 archived source; added `command_line_player_setting_override_keys`; tests `test_v407_all_cli_preference_overrides_are_session_only`.

## V406

Kept --no-visualizers and related visualizer command-line overrides temporary for the current run, using a runtime settings merge rather than persisting them.

Evidence: compared V405→V406 archived source; added `merge_runtime_player_settings`; tests `test_v406_visualizer_cli_overrides_are_not_persisted`.

## V405

lyric control labels.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v405_lyric_control_labels_report.md`, `PAFPlayer_v405_lyric_control_labels.py`.

## V404

floating lyrics speed and sync.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v404_floating_lyrics_speed_and_sync_report.md`, `PAFPlayer_v404_floating_lyrics_speed_and_sync.py`.

## V403

Changed the default visualizer/karaoke compositing mode to the legacy layout, validated the saved mode range, and regrouped web controls into their playback and visualizer sections.

Evidence: compared V402→V403 archived source.

## V402

Moved buffered stereo and MatrixMixer playback into a separate audio worker process; added bar-opacity controls and native popup placement recovery.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v402_verification_report.md`, `PAFPlayer_v402_isolated_audio_and_window_recovery.py`.

## V401

V401 visualizer bar artwork performance.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v401_performance_report.md`, `PAFPlayer_v401_batched_bar_artwork_colors_VISUALIZER_AT_59FPS_EVEN_WITH_BAR_ARTWORK_ON!!!!_RELEASE.py`.

## V400

Expanded help output to resolve named/default audio endpoints, depth and multi-output options, and to wrap long playlist details cleanly.

Evidence: compared V399→V400 archived source; added `windows_default_render_device_name`, `_IMMDevice`, `_IMMDeviceEnumerator`; tests `test_v400_help_output_resolves_devices_depth_multioutput_and_wraps_playlist`.

## V399

Changed EmojiMaxx directional replacements to the requested heavy arrows.

Evidence: compared V398→V399 archived source; tests `test_v399_emojimaxx_uses_requested_heavy_directional_arrows`.

## V398

Added one Windows Terminal safety cell after EmojiMaxx glyphs written through the console path to prevent adjacent text from visually crowding them.

Evidence: compared V397→V398 archived source; added `windows_terminal_emojimax_replacement`; tests `test_v398_write_emojimaxx_gets_one_windows_terminal_safety_cell`.

## V397

Added a faster artwork-color lookup for visualizer bars so the 60 fps bar path can reuse its color result.

Evidence: compared V396→V397 archived source; added `artwork_bar_color`.

## V396

Highlighted the experimental cursive-fix control in the web karaoke section with its own color treatment so it remains visually distinct.

Evidence: compared V395→V396 archived source.

## V395

Made a missing playlist produce a warning and tightened floating-lyrics animation safety and render debouncing, reducing work on the playback path.

Evidence: compared V394→V395 archived source; added `floating_lyrics_animation_is_safe`, `floating_lyrics_render_debounce_ms`, `publish_notice`.

## V394

V394 console visualizer performance.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v394_performance_report.md`, `PAFPlayer_v394_console_visualizer_VISUALIZER_60FPS_RELEASE_CANDIDATE.py`.

## V393

Moved selected DRCS twin-glyph table construction out of the per-cell path and into one per-frame build for the console artwork visualizer.

Evidence: compared V392→V393 archived source.

## V392

Added --simple and --light as lightweight-run presets that disable console and popup artwork, the web server, the now-playing sidecar, and visualizers for the current launch.

Evidence: compared V391→V392 archived source.

## V391

Added --no-chafa-album-art-in-console to suppress the pre-play Chafa artwork grid while retaining popup artwork, web artwork, and visualizers. The same source also adjusts several EmojiMaxx mappings.

Evidence: compared V390→V391 archived source.

## V390

Kept EmojiMaxx numbers out of unsupported chess-symbol glyphs, preserved spacing in compound replacements, and used spare HUD cells to align metadata colons.

Evidence: compared V389→V390 archived source; added `align_label_to_reference_if_close`; tests `test_v390_emojimax_numbers_avoid_unsupported_chess_symbol_block_and_keep_compound_spacing`, `test_v390_dead_kennedys_hud_uses_spare_cells_for_obvious_colon_alignment`.

## V389

Staged a new microtile DRCS bank with its first target frame in one atomic terminal transaction, avoiding visible cells being redefined mid-transition.

Evidence: compared V388→V389 archived source; added `atomic_drcs_frame_transition_payload`; tests `test_v389_drcs_bank_and_first_target_frame_commit_atomically`, `test_v389_microtile_detail_changes_stage_drcs_instead_of_redefining_visible_cells`.

## V388

Added web controls for artwork and floating-lyrics window order, including bring-to-front and persistent topmost settings.

Evidence: compared V387→V388 archived source; added `art_topmost`, `set_art_topmost`, `bring_floating_to_foreground`; tests `test_v388_web_lyric_window_controls_are_four_buttons_in_requested_order`, `test_v388_art_and_floating_topmost_web_contract`.

## V387

Prioritized local artwork fallbacks by cover/folder/disc/band names and made floating-lyrics animation safer; Ctrl+Home/End no longer arms an unrelated visualizer overlay.

Evidence: compared V386→V387 archived source; added `floating_lyrics_animation_interval_ms`, `ensure_floating_color_animation`; tests `test_v387_local_art_fallback_priority_matches_cover_folder_disc_band_other`, `test_v387_ctrl_end_and_home_do_not_arm_visualizer_overlay`.

## V386

Added web controls for floating-lyrics topmost state and a separate visualizer bar-artwork switch with its dependency reflected in the UI.

Evidence: compared V385→V386 archived source; added `floating_topmost`, `set_floating_topmost`; tests `test_v386_floating_lyrics_web_topmost_control_contract`, `test_v386_visualizer_bar_artwork_is_dedicated_switch_and_dependency`.

## V385

Persisted the visualizer overlay-message switch, enabled by default, and curated EmojiMaxx replacements by removing shovel and using sunrise for daylight.

Evidence: compared V384→V385 archived source; tests `test_v385_visualizer_overlay_messages_is_visualizer_control_default_on_and_persisted`, `test_v385_emojimaxx_removes_shovel_and_uses_sunrise_for_daylight`.

## V384

Split visualizer layer switches from alert controls, added an alert master control, and separated artwork-detail choices from the broken/experimental section.

Evidence: compared V383→V384 archived source; tests `test_v384_console_visualizer_layer_switches_and_alert_master_contract`, `test_v384_visualizer_art_detail_split_and_broken_section_bottom_contract`.

## V383

Grouped exact artwork-detail modes before approximate ones and spent adaptive 2×4 DRCS slots on glyphs needed by the current artwork for smoother transitions.

Evidence: compared V382→V383 archived source; added `art_detail_is_seamless_adaptive`, `art_detail_active_drcs_codebook`, `_art_detail_fixed_drcs_char_by_mask`; tests `test_v383_exact_art_detail_modes_are_grouped_before_approximate_modes`, `test_v383_adaptive_seamless_2x4_spends_drcs_slots_on_current_artwork`.

## V382

Added selectable/favorite microtile detail modes with explicit default markings; adaptive exact modes avoid substituting a merely near mask for a requested mask.

Evidence: compared V381→V382 archived source; added `art_detail_is_adaptive_exact`, `art_detail_uses_unicode_glyphs`, `_resample_art_detail_samples`; tests `test_v382_microtile_dropdown_order_labels_default_and_marks`, `test_v382_adaptive_exact_modes_never_use_nearest_wrong_mask`.

## V381

Placed an absolute cursor fence after each hybrid Unicode artwork cell to keep the next cell aligned, and removed interaction feedback from the help overlay.

Evidence: compared V380→V381 archived source; added `append_cell_glyph`; tests `test_v381_hybrid_unicode_cells_get_absolute_next_column_fences`, `test_v381_help_overlay_has_no_interaction_feedback_box`.

## V380

Added hybrid Unicode/DRCS artwork-detail modes and a glyph pool able to emit either representation while preserving exact selections.

Evidence: compared V379→V380 archived source; added `art_detail_is_hybrid`, `art_detail_base_mode`, `art_detail_drcs_layout_mode`; tests `test_v380_hybrid_art_detail_modes_are_exposed_and_exact`, `test_v380_hybrid_pool_can_emit_both_unicode_and_drcs`.

## V379

Expanded microtile artwork detail to seven density choices and packed their masks into fixed-cell DRCS glyphs.

Evidence: compared V378→V379 archived source; added `_normalize_art_detail_layout_mode`, `art_detail_geometry`, `art_detail_horizontal_subcells`; tests `test_v379_microtile_detail_has_seven_selectable_density_modes`, `test_v379_all_art_detail_modes_use_fixed_cell_drcs`.

## V378

Completed the dense-art soft-font codebook and constrained mask approximation to at most one subcell, keeping DRCS cells safe for terminal rendering.

Evidence: compared V377→V378 archived source; added `define_twin_visualizer_drcs_patterns`, `twin_drcs_char_for_layout`, `_canonical_dense_art_mask`; tests `test_v378_dense_art_soft_font_is_complete_and_cell_safe`, `test_v378_dense_art_mask_codebook_is_never_more_than_one_subcell_wrong`.

## V377

Switched to the normal Unicode character set only for dense-art modes that actually emit Unicode mosaics, leaving pure DRCS modes in their expected set.

Evidence: compared V376→V377 archived source; added `art_detail_uses_unicode_glyphs`, `append_cell_glyph`; tests `test_v377_dense_art_modes_use_normal_unicode_charset`, `test_v377_dense_art_renderer_switches_charset_only_for_unicode_mosaics`.

## V376

Made row-delta artwork repaints use absolute, wrap-safe positioning; retained multi-art strip tiling and removed dither work from the hot path.

Evidence: compared V374→V376 archived source; tests `test_v376_row_delta_artwork_repaint_is_wrap_safe_and_absolute`, `test_v376_keeps_multi_art_strip_tiling_and_removes_hotpath_dither`.

## V375

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V374

Published offset-adjusted karaoke cue deadlines with artwork frames and prepared the next artwork cue early without advancing the other lyric surfaces.

Evidence: compared V373→V374 archived source; added `artwork_karaoke_render_lead_seconds`, `_calibrate_artwork_karaoke_render_lead`; tests `test_v374_karaoke_frame_exposes_offset_adjusted_cue_deadlines`, `test_v374_artwork_prepares_next_cue_without_advancing_other_surfaces`.

## V373

Added a solid octant artwork-detail mode and RGB dithering that breaks up flat quantization bands in dense artwork.

Evidence: compared V372→V373 archived source; added `art_octant_char`, `_art_detail_dither_quantize_rgb`; tests `test_v373_octant_mode_is_solid_not_braille_and_maps_all_masks`, `test_v373_art_detail_dither_breaks_flat_32_step_bands`.

## V372

Added a native vector path for large artwork-window lyrics, logarithmic font fitting, and cached Pillow fonts to reduce 4K text-rendering cost.

Evidence: compared V371→V372 archived source; added `candidate`, `candidate`, `measure`; tests `test_v372_large_artwork_lyrics_have_native_vector_fast_path`, `test_v372_font_fitting_is_logarithmic_and_pillow_fonts_are_cached`.

## V371

Fixed smooth-audio settings ownership in play_audio_file and passed those settings from main dispatch to the renderer.

Evidence: compared V370→V371 archived source; tests `test_v371_play_audio_file_owns_smooth_audio_settings`, `test_v371_main_dispatch_passes_smooth_audio_settings`.

## V370

Reconciled track duration metadata, compacted URL display without losing its link target, and used available HUD space rather than a separate URL row where possible.

Evidence: compared V369→V370 archived source; added `_mutagen_duration_seconds`, `_reconcile_mp3_duration`, `compact_url_display_text`; tests `test_v370_url_display_hides_implied_scheme_and_www_but_keeps_link_target`, `test_v370_rammstein_hud_uses_spare_space_instead_of_a_separate_url_row`.

## V369

Used a global count for plural EmojiMaxx substitutions and adjusted the stereo waveOut format/command path for smoother audio playback.

Evidence: compared V368→V369 archived source; added `_emojimax_plural_singular_key`, `_emojimax_existing_plural_repeat_count`, `emojimax_replacement_for_key`; tests `test_v369_plural_emojimax_uses_global_count`, `test_v369_stereo_waveout_format_and_command`.

## V368

Kept floating-window outer geometry fixed in edit mode, stopped a focus loop, and added a foreground fail-safe when focus is lost.

Evidence: compared V367→V368 archived source; added `floating_window_is_foreground`, `cancel_floating_focus_watch`, `floating_focus_watch`; tests `test_v368_floating_edit_mode_preserves_outer_geometry_and_avoids_focus_loop`, `test_v368_floating_focus_loss_has_foreground_fail_safe`.

## V367

Curated EmojiMaxx symbols and spacing, including circled-number safety cells, while refining HUD alignment and floating-window controls.

Evidence: compared V366→V367 archived source; added `save_player_setting_value`, `hud_metadata_label_colons_by_row`, `hud_metadata_label_colons`; tests `test_v367_emojimaxx_curated_remove_planets_and_add_shine`, `test_v367_circled_number_terminal_spacing_has_two_generated_safety_cells`.

## V366

Expanded the EmojiMaxx CLI preview into three stages, adjusted floating-lyrics sizing controls, and kept dense Album/Comment HUD rows right-aligned.

Evidence: compared V365→V366 archived source; added `load_external_floating_lyrics_autosize`, `save_external_floating_lyrics_autosize`, `load_external_floating_lyrics_font_scale`; tests `test_v366_emojimaxx_cli_preview_has_three_stages_and_resets_every_normal_row`, `test_v366_freezepop_one_cell_album_comment_alignment_keeps_album_value_right_edge`.

## V365

Extended the EmojiMaxx CLI preview to print both the normal substituted lyric and a double-height karaoke preview using the terminal's upper/lower line sequences.

Evidence: compared V364→V365 archived source.

## V364

Pruned the early EmojiMaxx survey mappings so the reviewed words remain literal lyric text instead of receiving uncertain substitutions.

Evidence: compared V363→V364 archived source.

## V363

The compared source changes release identity strings only; no playback or UI code change is visible in the surviving V362→V363 diff. Its ‘extended release summary’ title cannot be verified from this source alone.

Evidence: compared V362→V363 archived source.

## V362

full --emojimaxx terminal preview.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v362_documentation.md`, `PAFPlayer_v362_recycled_v108_historical_manual.py`.

## V361

Rendered eighteen as two circled digit glyphs and removed the unwanted ‘seem’ EmojiMaxx replacement.

Evidence: compared V360→V361 archived source; tests `test_v361_removes_seem_and_uses_two_circled_digits_for_eighteen`.

## V360

The compared source changes release identity strings only; no command-line parser or help-text change is visible in the surviving V359→V360 diff.

Evidence: compared V359→V360 archived source.

## V359

Added an EmojiMaxx command-line preview that takes one text argument, prints the transformed text, and exits without starting playback.

Evidence: compared V358→V359 archived source; tests `test_v359_emojimaxx_cli_preview_prints_and_exits`, `test_v359_emojimaxx_cli_preview_requires_one_text_argument`.

## V358

Extended enclosed-number handling through fifty, including the reviewed eighteen glyph, and removed the unwanted ‘seem’ replacement.

Evidence: compared V357→V358 archived source; tests `test_v358_removes_seem_and_uses_enclosed_eighteen`.

## V357

Applied user-reviewed EmojiMaxx survey curation for entries 001–020 and recorded rejected mappings so they do not return accidentally.

Evidence: compared V356→V357 archived source; added `_v357_rejected_emojimax_mapping`; tests `test_v357_survey_curation_and_requested_emojimax_replacements`.

## V356

Made the web karaoke line auto-expand for the anniversary presentation and added readable descriptions for Unicode survey sequences.

Evidence: compared V355→V356 archived source; added `describe_unicode_sequence`; tests `test_v356_anniversary_auto_expand_and_unicode_survey_descriptions`.

## V355

Inserted the circled-number spacing workaround only for Windows Terminal substitutions, avoiding extra spaces in unrelated lyric text.

Evidence: compared V354→V355 archived source; added `windows_terminal_emojimax_spacing_enabled`, `windows_terminal_emojimax_replacement`; tests `test_v355_circled_number_bugfix_space_is_terminal_and_substitution_only`.

## V354

Changed the pause action's on-screen interaction label to ‘Pause’ when the pause toggle is pressed.

Evidence: compared V353→V354 archived source.

## V353

Anchored the final HUD field to the right edge whenever there is room, while preserving the minimum gap from the preceding field.

Evidence: compared V352→V353 archived source.

## V352

Included Album among the HUD metadata fields allowed to anchor at the right edge of a row.

Evidence: compared V351→V352 archived source.

## V351

Treated circled-number symbols as text-width glyphs during HUD/lyric cell measurement instead of letting them take emoji-width spacing.

Evidence: compared V350→V351 archived source.

## V350

Closed the all-tags view when navigation or natural track completion changes the active track, instead of carrying the old tag panel into the next track.

Evidence: compared V349→V350 archived source.

## V349

Added continuous volume adjustment while a volume key is held: repeat begins after about 320 ms and continues every 85 ms until release.

Evidence: compared V348→V349 archived source.

## V348

Stopped toggling the native Tk artwork-window style on focus changes. Keeping the HWND style stable prevents focus and position bounce, while the transparent wrapper still supplies the focus border.

Evidence: compared V347→V348 archived source.

## V347

Added alignment of HUD labels to reference columns. The archived filename flags this artwork-window build as unusable; the source diff alone does not establish a safe release.

Evidence: compared V346→V347 archived source; added `align_label_to_reference`.

## V346

Added popup focus chrome that can be set without relying on implicit window-state changes, alongside popup-control adjustments.

Evidence: compared V345→V346 archived source; added `set_native_focus_chrome`.

## V345

Centered Song between Act and a right-side metadata field, and Genre between Year and a right-side field, when the HUD row has enough space.

Evidence: compared V344→V345 archived source.

## V344

Routed web actions for popup karaoke through the playback action queue so the owner applies them in order.

Evidence: compared V343→V344 archived source; tests `test_v344_popup_karaoke_web_actions_reach_the_playback_queue`.

## V343

Restored natural left-to-right placement for ordinary metadata rows. Only selected tail fields take the right edge, avoiding large gaps in wide terminals.

Evidence: compared V342→V343 archived source.

## V342

Suppressed a startup interaction notice for web requests that lock or unlock artwork-color autoslide; the setting action still runs.

Evidence: compared V341→V342 archived source.

## V341

Made the album-art karaoke toggle a hard gate for artwork lyrics: when disabled, the current artwork lyric is cleared rather than rendered through an old state.

Evidence: compared V340→V341 archived source.

## V340

Delayed the visualizer interaction overlay for four seconds after startup and suppressed its notice for the dismiss action.

Evidence: compared V339→V340 archived source.

## V339

Removed the automatic EmojiMaxx substitution of ‘shocked’ with the surprised-face symbol.

Evidence: compared V338→V339 archived source.

## V338

Rendered floating karaoke lyrics immediately on the synchronization path instead of only scheduling a later floating-window render.

Evidence: compared V337→V338 archived source.

## V337

Shortened web karaoke status polling to 200 ms so browser lyrics follow the shared playback clock more closely.

Evidence: compared V336→V337 archived source.

## V336

Persisted the album-art popup karaoke enable switch and added helpers to apply its current state.

Evidence: compared V335→V336 archived source; added `load_external_album_art_karaoke_enabled`, `save_external_album_art_karaoke_enabled`, `artwork_karaoke_enabled`.

## V335

Added live web sections for artwork and floating lyrics, including controls that open their local configurators.

Evidence: compared V334→V335 archived source; added `lyrics_mode`, `open_karaoke_color_configurator`, `set_artwork_karaoke_enabled`; tests `test_v335_web_artwork_and_floating_sections_have_live_controls_and_config_actions`.

## V334

Made a missing playlist a warning followed by a clean return rather than an unhandled playback failure.

Evidence: compared V333→V334 archived source; tests `test_v334_missing_playlist_is_a_warning_and_clean_return`.

## V333

Moved decensor controls into the web sections for the windows they affect.

Evidence: compared V332→V333 archived source; tests `test_v333_web_decensor_controls_follow_their_destination_sections`.

## V332

Made the removal of the EmojiMaxx ‘forget’ mapping explicit and reversible.

Evidence: compared V331→V332 archived source; tests `test_v332_forget_emojimax_removals_are_explicit_and_reversible`.

## V331

Compacted the low end of the frequency warp and repeated the interaction feedback while the setting changes.

Evidence: compared V330→V331 archived source; tests `test_v331_frequency_warp_compacts_low_end_and_repeats_feedback`.

## V330

Suppressed track artwork for live visualizer inputs while retaining the user's stored artwork preferences for ordinary tracks.

Evidence: compared V329→V330 archived source; added `visualizer_track_artwork_allowed`; tests `test_v330_live_inputs_suppress_track_artwork_without_losing_settings`.

## V329

Added an HUD layout survey limited to colored placement algorithms so alternative arrangements can be compared without changing other presentation behavior.

Evidence: compared V328→V329 archived source; added `_hud_survey_fields`, `_hud_survey_render_field`, `_hud_survey_partition_fields`; tests `test_v329_hud_survey_compares_colored_placement_algorithms_only`.

## V328

Added a paged emoji-word survey with word/color listings and an export path for reviewing replacements.

Evidence: compared V327→V328 archived source; added `emojimax_live_substitutions_by_glyph`, `emoji_symbol_survey_log_path`, `build_emoji_symbol_survey`; tests `test_v328_emoji_survey_lists_words_colors_pages_and_exports`.

## V327

Curated EmojiMaxx 16-symbol mappings and added an interaction-feedback box with survey aliases.

Evidence: compared V326→V327 archived source; added `interaction_feedback_box_rows`, `start_interaction_visual_feedback`, `interaction_feedback_label`; tests `test_v327_emoji16_curations_box_cells_and_survey_aliases`.

## V326

Changed HUD row finalization to anchor each completed row's last field, with survey support for placement choices.

Evidence: compared V325→V326 archived source; added `finalize_hud_layout_rows`, `field_cells`, `colon_locations`; tests `test_v326_completed_hud_rows_anchor_their_last_field`.

## V325

Restored the normal terminal character set while drawing the volume feedback box border, preventing the bottom border glyphs from inheriting the visualizer's soft-font state.

Evidence: compared V324→V325 archived source.

## V324

Capped the EmojiMaxx symbol set to retain the most useful common replacements instead of allowing hundreds of low-value substitutions.

Evidence: compared V323→V324 archived source.

## V323

Preserved internal spaces in learned extra-tag values rather than collapsing distinct tag text.

Evidence: compared V322→V323 archived source; tests `test_v323_learned_extra_tag_preserves_internal_spaces`.

## V322

Added a callable emoji-symbol survey and removed or adjusted selected EmojiMaxx mappings.

Evidence: compared V321→V322 archived source; added `run_emoji_symbol_survey`.

## V321

Removed four reviewed EmojiMaxx associations that produced unwanted lyric substitutions.

Evidence: compared V320→V321 archived source; tests `test_v321_removes_four_requested_emojimaxx_associations`.

## V320

Added a red HUD alert when the active track lacks ReplayGain data, with a setting to disable that alert.

Evidence: compared V319→V320 archived source; tests `test_v320_missing_replaygain_is_a_disableable_red_hud_alert`.

## V319

Changed volume feedback so the readout blinks three times and the visualizer briefly throbs; adjusted karaoke fading and retained only the reviewed EmojiMaxx removals.

Evidence: compared V318→V319 archived source; added `feedback_rgb`, `volume_visualizer_brightness_factor`, `start_volume_visual_feedback`; tests `test_v319_restores_off_but_keeps_two_unclear_emojimax_removals`, `test_v319_volume_readout_blinks_three_times_and_visualizer_throbs`.

## V318

Made the volume readout inverse-blink exactly twice after an adjustment.

Evidence: compared V317→V318 archived source; added `volume_inverse_blink_phase`, `volume_status`; tests `test_v318_volume_readout_inverse_blinks_exactly_twice`.

## V317

Counted a short track played cleanly from start to end as a full play for local history and scrobbling even when its reported duration is bad; rejected three unclear EmojiMaxx substitutions.

Evidence: compared V316→V317 archived source; added `playback_ranges_cover_from_start`, `is_short_track_full_play`, `record_segment`; tests `test_v317_clean_full_short_play_logs_and_scrobbles_despite_bad_duration`, `test_v317_rejects_three_unclear_emojimax_substitutions`.

## V316

Recorded a clean natural end of malformed short audio in local history without treating it as a Last.fm scrobble.

Evidence: compared V315→V316 archived source; tests `test_v316_clean_eof_logs_malformed_short_audio_without_scrobbling`.

## V315

Added extra spacing after a sung circled number in the current double-height lyric line so Windows Terminal does not visually glue the number to the following word. Adjacent lyric lines retain their original spacing.

Evidence: compared V314→V315 archived source.

## V314

Cached shuffle metadata across process-cache resets and invalidated it when needed; rows with the same known filename identity avoid redundant metadata probes.

Evidence: compared V313→V314 archived source; added `playlist_shuffle_metadata_cache_path`, `_load_playlist_shuffle_metadata_cache`, `save_playlist_shuffle_metadata_cache`; tests `test_v314_same_identity_filename_rows_need_no_metadata_probe`, `test_v314_shuffle_metadata_cache_survives_process_cache_reset_and_invalidates`.

## V313

Accepted either Claire audio-processing API version attribute and parsed its numeric value defensively, improving compatibility with older helper modules.

Evidence: compared V312→V313 archived source.

## V312

Emojimaxx verb removals.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v312_emojimaxx_removals.md`, `PAFPlayer_v312_HUGE_ULTRA_SPEEDUPOPTIMIZATION_CODEX.py`.

## V311

Added dependency lookup and compatibility checks for Claire utility modules while carrying forward artwork motion, frozen-state, and learned-glyph work from the intervening snapshots. The archived predecessor gap prevents attributing every carried-forward change to V311 alone.

Evidence: compared V308→V311 archived source; added `clairecjs_dependency_search_dirs`, `_load_clairecjs_module_from_path`, `_clairecjs_dependency_api_ok`.

## V310

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V309

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V308

Unified shuffle-history identity resolution: bulk history can use Artist/Title when a filename bucket is missing, and the newest safe source wins when records disagree.

Evidence: compared V307→V308 archived source; added `playlist_history_resolve_authoritative_loaded`; tests `test_v308_bulk_history_uses_artist_title_when_filename_bucket_is_missing`, `test_v308_authoritative_history_uses_newest_safe_identity_source`.

## V307

Placed never-played tracks in bucket zero and known play dates into ten age deciles; recent-avoidance is disabled by default.

Evidence: compared V305→V307 archived source; tests `test_v307_recent_avoidance_is_disabled_by_default`, `test_v307_never_is_bucket_zero_and_known_dates_get_ten_deciles`.

## V306

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V305

Added an experimental choice for how cover-art detail blends into filled visualizer bars: legacy color mix, luminance detail, or a hybrid.

Evidence: compared V304→V305 archived source.

## V304

Repaired structured Last.fm history aliases only when Album and track-number evidence confirms a polluted pipeline suffix, avoiding unsafe Artist/Title merges.

Evidence: compared V303→V304 archived source; added `_playlist_history_track_number_hint`, `_playlist_history_polluted_suffix_matches_current_track`, `playlist_history_repair_polluted_lastfm_alias`; tests `test_v304_structured_lastfm_alias_repairs_pipeline_album_track_pollution`, `test_v304_structured_lastfm_alias_requires_album_and_track_proof`.

## V303

Added tenths-of-a-second karaoke offset controls and history-database merge/archival helpers; the diff also adjusts EmojiMaxx spacing.

Evidence: compared V302→V303 archived source; added `set_karaoke_display_offset_tenths`, `adjust_karaoke_display_offset_tenths`, `_history_companion_is_fully_merged`.

## V302

Shared karaoke state and playlist last-play dates with the browser while persisting floating-lyrics position independently of edit-window size.

Evidence: compared V301→V302 archived source; added `format_playlist_browser_last_played`, `_ensure_playlist_browser_history_worker`, `worker`; tests `test_v302_shared_karaoke_playlist_date_and_floating_position_contract`.

## V301

Published MatrixMixer meter levels from the final PCM output for web polling, stabilized justified floating lyrics, and repaired playlist-history handling.

Evidence: compared V300→V301 archived source; added `matrixmixer_pcm_channel_peaks`, `publish_matrix_output_levels`, `remove_matrix_output_levels`; tests `test_v301_matrix_live_levels_are_final_pcm_and_web_polled`, `test_v301_floating_lyrics_are_stable_justified_and_baseline_aligned`.

## V300

Made MatrixMixer factory reset section-scoped with a save prompt and added priority loading of a preferred emoji font across output surfaces.

Evidence: compared V299→V300 archived source; added `preferred_custom_emoji_font_path`, `_install_preferred_private_emoji_font`, `_remove_preferred_private_emoji_font`; tests `test_v300_matrix_factory_reset_is_section_scoped_and_save_prompted`, `test_v300_preferred_emoji_font_priority_and_surfaces`.

## V299

Reset incremental visualizer transport when karaoke reclaims the screen, made F5 a true transport redraw, and kept shuffle state continuous on the V266-derived trunk.

Evidence: compared V298→V299 archived source; tests `test_v299_karaoke_reclaim_resets_incremental_visualizer_transport`, `test_v299_f5_redraw_is_a_true_transport_repair_without_profiler_work`.

## V298

Added an A/B switch for prequantized Twin DRCS rendering so the visualizer path can be compared without changing the normal mode by default.

Evidence: compared V297→V298 archived source; added `_twin_drcs_tap_sequence_step`; tests `test_v298_twin_drcs_prequantize_ab_toggle_contract`.

## V297

Added a runtime Ctrl+Z undo stack and fast visualizer paths intended to preserve output while reducing generation cost; the regression check covers both.

Evidence: compared V295→V297 archived source; added `_visualizer_mode_geometry`, `observe_runtime_settings_for_undo`, `undo_last_runtime_change`; tests `test_v297_ctrl_z_operator_removal_megamix_and_zero_loss_fastpath_contract`.

## V296

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V295

Salvaged nonvisual features onto the V266-derived trunk, including playlist-history scoring, monochrome EmojiMaxx handling, and low-rate detection of edits to the active playlist. The archive gap prevents assigning every carried-forward change solely to V295.

Evidence: compared V293→V295 archived source; added `emojimax_monochrome_safe_replacement`, `emojimax_plain_with_solutions`, `playlist_history_scores`.

## V294

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V293

Restored the V266 visualizer's generation-only governor budget and related renderer settings after the intervening experimental branch.

Evidence: compared V291→V293 archived source; added `_v293_v266_visualizer_restoration_selftest`.

## V292

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V291

Applied visualizer persistence/brightness every display frame while keeping expensive palette changes slower, and wrote related semantic rows coherently to reduce tearing.

Evidence: compared V290→V291 archived source; added `_visualizer_scale_rgb_per_frame_cached`, `write_coherent_semantic_rows`; tests `test_v291_per_frame_persistence_and_tear_safe_semantic_rows`.

## V290

Placed the album-art title in its own row above popup controls and curated popup EmojiMaxx behavior; continued playlist-worker adjustments.

Evidence: compared V289→V290 archived source; tests `test_v290_emojimax_curations`, `test_v290_album_art_title_has_its_own_row_above_controls`.

## V289

Kept playlist startup from waiting for history shuffle, added popup EmojiMaxx/monochrome controls, and carried the V285 semantic visualizer repair behavior.

Evidence: compared V287→V289 archived source; tests `test_v289_playlist_startup_never_waits_for_history_shuffle`, `test_v289_popup_emoji_controls_and_monochrome_filter`.

## V288

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V287

Made playlist startup independent of history-shuffle completion and exposed popup EmojiMaxx and monochrome filters while refining semantic presentation.

Evidence: compared V286→V287 archived source; added `emojimax_monochrome_safe_replacement`, `emojimax_plain_with_solutions`, `load_external_album_art_popup_emojimax`; tests `test_v287_playlist_startup_never_waits_for_history_shuffle`, `test_v287_popup_emoji_controls_and_monochrome_filter`.

## V286

Replaced periodic replay of cached semantic rows with authoritative transition bootstraps, aligned HUD colons, and corrected selected EmojiMaxx night/plural mappings.

Evidence: compared V285→V286 archived source; tests `test_v286_semantic_transport_uses_authoritative_bootstraps_not_periodic_cached_replay`, `test_v286_night_emojimax_is_city_at_night_and_plural_suffix`.

## V285

Hardened playlist-history identity checks so a unique filename does not override conflicting Artist/Title evidence; added a semantic-row repair path.

Evidence: compared V284→V285 archived source; added `playlist_history_tag_is_usable`, `playlist_history_resolve_filename_candidates`, `native_probe`; tests `test_v285_unique_filename_never_overrides_conflicting_artist_title`, `test_v285_legacy_duration_one_is_unknown_not_identity_evidence`.

## V284

Compiled artwork lookup tables for the visualizer and made NumPy/CUDA acceleration optional, asynchronous after the first snapshot, and output-equivalent to the existing renderer.

Evidence: compared V283→V284 archived source; added `_visualizer_art_array_backend`, `compiled_art_backend_label`, `_visualizer_unpack_compiled_art_cell`; tests `test_v284_precompiled_art_lut_is_output_exact_and_geometry_lookup_only`, `test_v284_art_lut_compiler_is_async_after_first_snapshot_and_cuda_optional`.

## V283

Added source-aware multichannel handling that preserves native 5.1 and synthesizes only missing 7.1 rear channels, plus progressive history shuffle and native metadata probing. The archived build notes visualizer banding.

Evidence: compared V282→V283 archived source; added `find_progressive_history_start_candidate`, `_infer_standard_channel_layout`, `_native_audio_metadata_probe`; tests `test_v283_release_defaults_to_semantic_without_auto_diagnostic`, `test_v283_native_51_is_preserved_and_only_missing_71_rears_are_synthesized`.

## V282

Changed history shuffle from 15% groups to global ten-percent deciles, placing never-played items oldest, and reloaded file-backed playlists when their source signature changed.

Evidence: compared V281→V282 archived source; added `history_decile_shuffle_from_scores`, `playlist_source_signature`, `first_load_status`; tests `test_v282_history_shuffle_is_global_deciles_with_never_oldest`, `test_v282_build_shuffle_uses_ten_percent_buckets_not_fifteen`.

## V281

Added a compiled artwork-color mixer with an F8 toggle and lazy scaling of only accessed art cells; repaired visualizer bootstrap after leaving the playlist view.

Evidence: compared V280→V281 archived source; added `_visualizer_scale_art_rgb_cached`, `_LazyScaledArtRow`, `__init__`; tests `test_v281_compiled_art_mixer_f8_and_playlist_exit_bootstrap_contract`, `test_v281_lazy_art_grid_scales_only_accessed_cells`.

## V280

Isolated transport benchmarks from mode-change settling, removed the unwanted ‘always’ EmojiMaxx substitution, and kept web artwork navigation from moving its background.

Evidence: compared V279→V280 archived source; added `center_middle_hud_pair_in_gap`, `locate`, `resolve_artwork_pillow_emoji_font`; tests `test_v280_emojimax_always_is_hard_removed`, `test_v280_web_art_navigation_does_not_move_background`.

## V279

Made the rendering benchmark report persistent, extended collection and log migration, and interleaved artwork-style refreshes for smoother visualizer cadence. The archived build still notes banding.

Evidence: compared V278→V279 archived source; added `migrate_legacy_pafplayer_log_directory`, `pafplayer_rendering_report_log_path`, `append_pafplayer_rendering_report`; tests `test_v279_profiler_dump_long_collection_and_log_migration_contract`, `test_v279_artwork_style_refresh_is_interleaved_for_smoother_cadence`.

## V278

Served web status only when clients need it and changed visualizer deadline pacing to reduce jitter; the source adds a focused lazy-web/smooth-pacing regression check.

Evidence: compared V277→V278 archived source; added `wait_for_visualizer_deadline`, `_refresh_status_json_locked`, `flush_status_if_client_active`; tests `test_v278_lazy_web_and_smooth_pacing_contract`.

## V277

Protected the transport benchmark from shuffle work, constrained quality choices, and gave Act/Song visual feedback its own light cadence while updating color deltas.

Evidence: compared V276→V277 archived source; added `bar_color_at`, `update_cell`, `playlist_shuffle_blocks_transport_benchmark`; tests `test_v277_shuffle_safe_benchmark_and_quality_safe_mode_set`, `test_v277_act_song_throb_has_independent_lightweight_cadence`.

## V276

Added a native Windows waitable timer for 120 Hz visualizer pacing and bounded color-update frequency when frame rate drops, with quality-safe transport modes.

Evidence: compared V275→V276 archived source; added `boost_current_visualizer_thread_priority`, `revert_visualizer_thread_priority`, `create_visualizer_waitable_timer`; tests `test_v276_quality_safe_color_and_native_timer`.

## V275

Replaced the visualizer worker's imprecise event wait with a coarse sleep followed by a short deadline spin for 120 Hz pacing. Synchronized profiler totals between worker and owner threads, kept the profiler open until Escape, and refreshed benchmark progress between samples.

Evidence: compared V274→V275 archived source; added `wait_for_visualizer_deadline`, `refresh_transport_benchmark_hud_between_samples`; tests `test_v275_precise_scheduler_persistent_report_and_benchmark_progress`.

## V274

Moved visualizer rendering onto a dedicated thread, enabled finer Windows timer resolution for the worker, and made profiler collection cumulative and explicit.

Evidence: compared V273→V274 archived source; added `enable_visualizer_timer_resolution`, `_restore_timer_resolution`, `enable_visualizer_python_thread_cadence`; tests `test_v274_dedicated_visualizer_thread_and_timer_resolution`, `test_v274_profiler_collection_is_explicit`.

## V273

Bootstrapped semantic rendering at defined geometry-frame boundaries and capped profiler pages to visible rows. The archived build reports faster output but visible banding.

Evidence: compared V272→V273 archived source; tests `test_v273_color_snapshot_bootstraps_by_geometry_frames`, `test_v273_profiler_pages_are_visibility_capped`.

## V272

Added exact incremental Twin DRCS artwork rendering with a cached microtile container and split the profiler into terminal-sized pages.

Evidence: compared V271→V272 archived source; added `_incremental_artwork_twin_rows`, `background_at`, `cell_for`; tests `test_v272_artwork_incremental_twin_is_exact_and_microtile_container_is_cached`, `test_v272_profiler_is_terminal_paged`.

## V271

Moved the visualizer toward incremental 120 Hz frames, added artwork-color autoslide controls on Ctrl+B, kept Ctrl+U for URL choice, and updated F1 help accordingly.

Evidence: compared V270→V271 archived source; added `save_art_color_autoslide_enabled_states`, `next_art_color_autoslide_state`, `_visualizer_height_plan`; tests `test_v271_ctrl_b_autoslide_ctrl_u_url_chooser`, `test_v271_ctrl_u_url_ctrl_b_autoslide_and_f1_help`.

## V270

Isolated the web gateway in a separate process and attributed complete visualizer frame time in the profiler, including transport and waiting costs.

Evidence: compared V269→V270 archived source; added `_paf_shared_bytes_write`, `_paf_shared_bytes_read`, `_paf_web_gateway_process`; tests `test_v270_gateway_process_isolation_contract`, `test_v270_profiler_has_full_frame_attribution`.

## V269

Expanded transport profiling with observation and cost metrics and isolated web startup more carefully; --no-webserver avoids creating an alias server object. The archived build notes an unresolved visual feel.

Evidence: compared V268→V269 archived source; added `_pin_current_web_thread`, `setup`, `serve_web`; tests `test_v269_rich_transport_results_include_observation_and_cost_metrics`, `test_v269_no_webserver_alias_is_true_no_server_object`.

## V268

Made the transport benchmark wait for live spectrum data, run candidate modes in forward and reverse order, and show a second profiler row for benchmark results.

Evidence: compared V267→V268 archived source; added `_average_transport_samples`, `_finish_visualizer_transport_autotune`, `cycle_visualizer_transport_mode`; tests `test_v268_transport_benchmark_waits_for_spectrum_and_runs_forward_reverse`, `test_v268_profiler_has_transport_benchmark_second_row`.

## V267

Added faster parser-light row transport choices for a 60 fps visualizer target and made the physical Ctrl+Alt+F profiler hotkey reliable.

Evidence: compared V266→V267 archived source; added `V267SixtyFpsTransportRegressionTests`; tests `test_v267_ctrl_alt_f_physical_profiler_chord_is_reliable`, `test_v267_autotune_includes_parser_light_row_transports`.

## V266

Restored a transport-independent visualizer governor that budgets generation work rather than terminal write time, with real transport-mode choices. The archived release was marked a candidate after earlier speed/banding regressions.

Evidence: compared V265→V266 archived source; added `write_visualizer_console`, `reset_visualizer_transport_cache`, `set_visualizer_transport_mode`; tests `test_v266_restores_transport_independent_governor_and_real_transport_choices`.

## V265

Made the browser own its visualizer rendering and gated its updates to active clients so console rendering does not have to drive an idle web view.

Evidence: compared V264→V265 archived source; added `_stylize_karaoke_with_emojimax_uncached`, `_lyrics_are_timed`, `web_visualizer_active`; tests `test_v265_web_visualizer_is_browser_owned_and_gated`.

## V264

Cached and throttled browser status/spectrum updates on demand, reducing contention with the console visualizer while keeping direct transport POST actions immediate.

Evidence: compared V263→V264 archived source; added `_encode_json_bytes`, `_refresh_status_json_locked`, `_refresh_spectrum_json_locked`; tests `test_v264_web_is_demand_driven_cached_and_browser_animation_is_throttled`.

## V263

Split heavy karaoke and HUD updates from the higher-rate spectrum schedule, added profiler measurements, and constrained idle artwork motion to one monitor.

Evidence: compared V262→V263 archived source; added `external_album_art_idle_monitor_for_rect`, `external_album_art_idle_safe_outer_rect`, `neighboring_entry`; tests `test_v263_release_identity_split_hud_profiler_and_geometry_contract`, `test_v263_idle_art_dance_never_straddles_monitor_seam`.

## V262

Exposed semantic visualizer cells for delta-cell transport without changing full-frame output and moved geometry toward a five-second maintenance cadence.

Evidence: compared V261→V262 archived source; added `_resample_visualizer_values`; tests `test_v262_release_identity_and_five_second_geometry_contract`, `test_v262_twin_renderer_exposes_semantic_cells_without_changing_full_output`.

## V261

Restored a lower-cost visualizer hot loop after a throughput regression, with a dedicated regression check for the active render path.

Evidence: compared V260→V261 archived source; tests `test_v261_visualizer_throughput_hot_loop_contract`.

## V260

Applied the longest matching EmojiMaxx phrase first so a shorter mapping cannot consume text meant for a longer replacement.

Evidence: compared V259→V260 archived source; added `_emojimax_phrase_items`; tests `test_v260_emojimaxx_longest_substitution_wins`.

## V259

Added an F5 live-fps HUD and let Windows input polling go dormant when idle; rolled back a direct high-rate terminal write path that had regressed measured output.

Evidence: compared V258→V259 archived source; added `toggle_fps_hud`, `roll_fps_hud`, `fps_hud_ansi`; tests `test_v259_f5_live_fps_and_auto_input_dormancy_contract`.

## V258

Added a direct fast path for visualizer spectrum writes and adjusted karaoke autosizing, while ordinary HUD writes still use the normal console path.

Evidence: compared V257→V258 archived source; tests `test_v258_visualizer_fast_path_and_karaoke_autosize_contract`.

## V257

Bound Alt+F to the floating-lyrics action with a key latch that prevents repeated toggles from one press.

Evidence: compared V256→V257 archived source; tests `test_v257_alt_f_floating_lyrics_contract`.

## V256

Added shuffle/performance profiling and steadier idle-art positioning, together with saved per-output latency settings for multi-output playback.

Evidence: compared V254→V256 archived source; added `output_device_identity`, `normalize_multi_output_latency_ms`, `load_multi_output_latencies_ms`; tests `test_v256_shuffle_perf_and_idle_origin_contract`.

## V255

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V254

readable web karaoke and selectable floating lyrics.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v254_documentation.md`, `PAFPlayer_v254_readable_web_and_selectable_floating_lyrics.py`.

## V253

Added live visualizer inputs from what-you-hear and microphone capture, with an auto-pause policy and bounded mixing/silence handling.

Evidence: compared V252→V253 archived source; added `_ensure_pyaudiowpatch`, `live_pcm_spectrum_levels`, `live_visualizer_capture_mode`; tests `test_v253_release_identity_and_three_layer_coloring_model`, `test_v253_live_visualizer_input_selector_and_auto_pause_contract`.

## V252

Expanded web title and multi-output controls, artwork profiles, EmojiMaxx synchronization, and related hotkeys in one combined release.

Evidence: compared V251→V252 archived source; added `lastfm_profile_url`, `output_devices_from_mask`, `output_devices_mask`; tests `test_v252_release_identity_and_three_layer_coloring_model`, `test_v252_combined_web_title_multi_output_art_profiles_and_hotkeys`.

## V251

Added web karaoke tooltips and checkerboard layout, extended artwork-color autoslide timing, and kept autoslide control local to the console.

Evidence: compared V250→V251 archived source; added `_art_color_autoslide_triangle`, `art_color_visualizer_effective_strengths`, `emojimax_plain_with_solutions`; tests `test_v251_web_karaoke_checkerboard_tooltips_and_help_contract`, `test_v251_autoslide_contract_is_console_local_and_extended_interval`.

## V250

Kept web artwork from covering the resize gutter and added a microtile opt-out group with matching CLI control; this archived build was labeled a beta candidate.

Evidence: compared V249→V250 archived source; tests `test_v250_web_art_resize_gutter_never_overlays_artwork`, `test_v250_microtile_opt_out_group_and_cli_contract`.

## V249

Merged companion playlist-history databases forked by filename, backfilled legacy rows into the full Artist/Title identity table, and refined idle/table progress.

Evidence: compared V248→V249 archived source; added `playlist_history_companion_database_paths`, `_playlist_history_database_signature`, `merge_playlist_history_companion_databases`; tests `test_v249_history_companion_filename_fork_merges_artist_song_history`, `test_v249_active_database_legacy_rows_are_backfilled_into_full_identity_table`.

## V248

Removed an obsolete last-play regex option and made plain last-play search Unicode-casefolded and insensitive to smart-quote differences.

Evidence: compared V247→V248 archived source; added `history_search_match`, `fake_page`; tests `test_v248_obsolete_last_play_regex_option_is_removed`, `test_v248_last_played_plain_search_is_unicode_casefold_and_quote_insensitive`.

## V247

Made web progress dropdowns update the active owner state through its action queue; kept their diagnostic mode available only for tests.

Evidence: compared V246→V247 archived source; added `append_web_progress_control_diagnostic`; tests `test_v247_progress_web_dropdowns_mutate_live_owner_state`, `test_v247_progress_control_diagnostic_is_test_only_and_queue_visible`.

## V246

Corrected 7.1 MatrixMixer channel ordering so muting back speakers uses the native PCM channel positions.

Evidence: compared V245→V246 archived source; tests `test_v246_7_1_back_only_mute_uses_native_pcm_channel_order`.

## V245

Blended bar microtiles at the requested strength over the live visualizer bar color instead of replacing it with an incorrectly weighted result.

Evidence: compared V244→V245 archived source; added `_visualizer_blend_bar_art_cached`, `colored_cell`; tests `test_v245_bar_microtiles_blend_exact_requested_strength_over_live_bar_color`.

## V244

Applied web MatrixMixer edits through the native speaker-mapped renderer and made the bar-microtile switch explicit and reflected in status.

Evidence: compared V243→V244 archived source; tests `test_v244_matrix_web_apply_uses_native_speaker_mapped_renderer`, `test_v244_bar_microtile_checkbox_is_explicit_and_roundtrips_status`.

## V243

Reorganized web controls for progress, autoslide, and playlists, and made manual idle motion use the current four screen corners without reloading the track.

Evidence: compared V242→V243 archived source; tests `test_v243_web_layout_progress_autoslide_playlist_and_unique_actions`, `test_v243_manual_idle_uses_current_native_four_corners_without_track_reload`.

## V242

Applied MatrixMixer coefficient and final-mute edits live, and drove progress activity from cached visualizer levels with an adaptive demo path.

Evidence: compared V241→V242 archived source; tests `test_v242_matrix_final_mute_filter_is_valid_and_coefficients_are_live`, `test_v242_progress_uses_cached_visualizer_levels_and_adaptive_demo`.

## V241

Matched play-history identities across case, smart quotes, and duration differences; imported Artist/Title history becomes a normal playback fallback. The same source adds multimonitor and web-persistence work.

Evidence: compared V240→V241 archived source; added `_choice_marks_fallback_path`, `_load_choice_marks_fallback`, `_save_choice_marks_fallback`; tests `test_v241_history_identity_folds_case_smart_quotes_and_duration`, `test_v241_imported_artist_song_history_is_normal_playback_fallback`.

## V240

Saved popup geometry from the native window origin and a signal-safe snapshot so placement survives exit and restart.

Evidence: compared V239→V240 archived source; added `windows_tk_geometry_from_hwnd`; tests `test_v240_popup_geometry_uses_native_origin_and_signal_safe_snapshot`.

## V239

Made last-play search cover complete Artist/Title history, rescaled artwork across all visible rows when the visualizer is truncated, and refined autoslide, geometry, and web transport.

Evidence: compared V238→V239 archived source; added `_ensure_playlist_full_identity_table`, `playlist_history_mark_artist_title_played`, `playlist_history_backfill_full_identities_from_csv`; tests `test_v239_last_played_searches_complete_artist_and_title_history`, `test_v239_truncated_visualizer_rescales_art_to_all_visible_rows`.

## V238

Added a MatrixMixer factory layout with side-surround channels and future Atmos slots, plus web matrix playback and experimental controls.

Evidence: compared V237→V238 archived source; added `_normalize_mm_mutes`, `active_matrixmixer_mutes`, `save_active_matrixmixer_matrices`; tests `test_v238_matrix_factory_uses_side_surrounds_sub_unity_and_future_atmos`, `test_v238_web_matrix_playback_and_experimental_control_contract`.

## V237

Added resizable web splitters, output-depth/background controls, and semantic style mapping for browser karaoke.

Evidence: compared V236→V237 archived source; added `stylize_web_karaoke_text`, `trans`, `spaced`; tests `test_v237_web_splitters_output_depth_and_background_contract`, `test_v237_web_karaoke_semantic_style_mapping`.

## V236

Resized the web layout to reserve a larger lyric area, added a dedicated Web Karaoke section with its own enable switch and controls, and placed autoslide and lyric actions alongside it.

Evidence: compared V235→V236 archived source.

## V235

Added MatrixMixer subwoofer crossover profiles and guarded registry writes, with web layout and geometry changes. The archived build is marked buggy, so these are implementation changes rather than verified working behavior.

Evidence: compared V234→V235 archived source; added `_safe_winreg_set_value`, `_normalize_mm_crossover`, `_factory_matrix_profile_payload`; tests `test_v235_matrix_profiles_have_default_and_crossovers`, `test_v235_output_expansion_respects_sub_crossover`.

## V234

Added opt-in progress beats and DRCS microtile artwork using spare soft-font slots, exposed through web controls. The archived build is marked buggy.

Evidence: compared V233→V234 archived source; added `art_microtile_drcs_char`, `define_art_microtile_drcs_patterns`, `_art_microtile_quantize_cached`; tests `test_v234_progress_beat_and_drcs_microtiles_are_opt_in_web_controls`, `test_v234_drcs_microtiles_use_spare_soft_font_slots`.

## V233

Added a web editor for MatrixMixer, history, and audio settings; it normalizes matrix coefficients and preserves front-channel identity.

Evidence: compared V231→V233 archived source; added `_matrix_factory`, `_normalize_upmix_matrix`, `_matrix_to_jsonable`; tests `test_v233_web_configuration_matrix_marks_and_compact_layout_contract`, `test_v233_matrix_editor_normalizes_coefficients_and_keeps_front_identity`.

## V232

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V231

Cached scaled artwork for each track and geometry instead of recomputing static color transforms inside the visualizer's per-cell path.

Evidence: compared V230→V231 archived source; added `_visualizer_scaled_art_grid`.

## V230

Buffered short MMInspo pipe reads until a complete audio block is available and added master switches for console karaoke and progress sections in the web UI.

Evidence: compared V229→V230 archived source; added `matrixmixer_read_pcm_block`, `_configure_kernel32`, `_configure_avrt`; tests `test_v230_mminspo_accumulates_short_pipe_reads_into_real_audio_blocks`, `test_v230_web_console_karaoke_and_progress_have_master_switches`.

## V229

Kept the two artwork samples in Twin DRCS blackness cells, capped browser artwork work, and ordered transport before visualizer controls in the compact web layout.

Evidence: compared V228→V229 archived source; tests `test_v229_web_art_is_capped_and_transport_precedes_visualizer`, `test_v229_twin_drcs_blackness_keeps_two_art_samples`.

## V228

Added experimental MMInspo audio rendering with WAVEFORMATEXTENSIBLE channel masks and a PCM command, plus matching web and visualizer controls.

Evidence: compared V226→V228 archived source; added `_MMGUID`, `_MMWaveFormatEx`, `_MMWaveFormatExtensible`; tests `test_v228_mminspo_waveformatextensible_masks_and_pcm_command`, `test_v228_web_mminspo_and_visualizer_control_contract`.

## V227

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V226

Constrained the web document title to the Act/Title heading with cover credit rather than letting it expand into a long multi-line heading.

Evidence: compared V225→V226 archived source; tests `test_v226_web_document_title_is_single_line_act_title_with_cover_credit`.

## V225

Added HDMI PCM routing and stereo-copy pan filters for multichannel output, along with web karaoke controls. The archived test also checks the Act/Title document heading.

Evidence: compared V224→V225 archived source; added `_stereo_copy_pan_filter`, `paf_web_choice_value_is_valid`, `paf_web_choice_default_value`; tests `test_v225_web_document_title_is_single_line_act_title_with_cover_credit`.

## V224

Made direct web controls resilient to status polling by tracking a pending user change for up to 2.5 seconds. Poll updates no longer immediately snap a newly changed control back to its old value.

Evidence: compared V223→V224 archived source.

## V223

Tried a shared artwork/karaoke compositor that can apply separate background strengths to karaoke rows and visualizer rows. The archived experiment is marked broken; the source diff establishes the implementation attempt, not a working release.

Evidence: compared V222→V223 archived source.

## V222

Switched fitted cover art from bilinear resize to Lanczos and cached an edge-aware unsharp-mask pass for the console artwork grid.

Evidence: compared V221→V222 archived source.

## V221

Reduced the browser analyzer to 48 bins and made karaoke-owned artwork rows use delta-row updates. Also preserved natural art-strip alignment when the strip already fills the width.

Evidence: compared V220→V221 archived source.

## V220

Cached ANSI foreground/background sequences for tall Twin DRCS visualizer rows to reduce repeated terminal-string construction.

Evidence: compared V219→V220 archived source; added `_visualizer_ansi_fg_bg_cached`.

## V219

Built a multi-artwork strip from each cover's fitted natural width, then tiled the strip only when it was narrower than the console area.

Evidence: compared V218→V219 archived source.

## V218

Added a tall visualizer layout and an alternate HUD action on Ctrl+Alt+H. The renderer also uses row-independent colors when available.

Evidence: compared V217→V218 archived source.

## V217

Expanded the console artwork colormap from one cover to as many as four embedded artwork variants, fitting each panel to the terminal cell aspect ratio.

Evidence: compared V216→V217 archived source.

## V216

Saved visualizer row count, top-row truncation, artwork coloring, and karaoke-expansion choices as player settings. Karaoke expansion now defaults off.

Evidence: compared V215→V216 archived source.

## V215

Changed the web grid so the karaoke lyric area can occupy the full content width rather than sharing the narrower left column.

Evidence: compared V214→V215 archived source.

## V214

Widened the web controls layout and split Console Visualizer and Console Karaoke into visible groups. Renamed artwork saturation controls and added a cover-art visualizer demo action.

Evidence: compared V213→V214 archived source.

## V213

Fitted cover art using the actual terminal cell aspect ratio and reserved karaoke background rows in the artwork-colored visualizer when those modes are active.

Evidence: compared V212→V213 archived source.

## V212

Added a live karaoke display offset that shifts lyric lookup without altering audio or lyric files. The web transport exposes K−/K+ buttons and shows the active offset.

Evidence: compared V211→V212 archived source.

## V211

Made console cover art fit vertically and tile across the available width. Replaced the demo dropdown with a reversible Cover Demo button that restores the prior artwork-color settings.

Evidence: compared V210→V211 archived source.

## V210

Repaired the web control builder's JavaScript selection logic by replacing a nested conditional with explicit control-group branches.

Evidence: compared V209→V210 archived source.

## V209

Split experimental artwork coloring into independent checkboxes for blackness, bars, karaoke sides, and karaoke text, with matching web-control state and aspect-aware tiling.

Evidence: compared V208→V209 archived source.

## V208

Sampled artwork background color for console cover compositing so the image can bleed into unused visualizer cells.

Evidence: compared V207→V208 archived source; added `artwork_background`.

## V207

Grouped web configuration controls into Playback, Visualizer, Karaoke, and Progress sections with distinct colors and separate hosts for each control type.

Evidence: compared V206→V207 archived source.

## V206

Expanded and regrouped command-line help into playback history, karaoke, and progress sections, with more room for explanations and defaults.

Evidence: compared V205→V206 archived source.

## V205

Added experimental web controls for artwork color source, strength, and cover demos, and split the configuration page into Visualizer and Karaoke groups.

Evidence: compared V204→V205 archived source.

## V204

Added a configurable web-interface URL link and default-choice handling for artwork and web controls.

Evidence: compared V203→V204 archived source; added `set_web_interface_url`.

## V203

Added an experimental album-art color grid that maps cover colors onto visualizer geometry.

Evidence: compared V202→V203 archived source; added `album_art_visualizer_color_grid`.

## V202

Changed the artwork lyrics-mode control to switch between artwork-enabled and floating-lyrics modes, save the selected mode, and expose a command to reveal the floating lyrics window.

Evidence: compared V201→V202 archived source.

## V201

- Split web visualizer selection into pattern and treatment controls.
- Grouped SIXEL, DRCS, album-art visualizer, karaoke expansion, and related experimental toggles under “Experimental / broken”.
- Kept status chips on one line with horizontal scrolling and reclaimed two unused terminal rows for visualizer height.

## V200

- Added centered/tiled cover-art visualizer treatments: cover on black, dim cover beneath bars, and cover masked to bars, selectable with `--album-art-style`.
- Added `--last-played REGEX`, a paginated rainbow audit query over stored track history.

## V199

The V198→V199 source diff changes release identity only. The archived label mentions history and idle fixes, but this source does not show those changes; they may have been in an unarchived intermediate build.

Evidence: compared V198→V199 archived source.

## V198 — history regex query and idle lyric stability

- Added `--last-play-regex REGEX`, a playback-free SQLite query over normalized filename and Artist/Song identity. It reports the newest matching play, or `NEVER` when there is no match; invalid expressions return exit code 2.
- Idle artwork crossfades now replace only the tagged base image and lower it beneath the existing lyric layer. Over-art color animation pauses during idle-gallery rotation, eliminating repeated lyric blink while many images are displayed.

## V197 — stable floating layout and shared-cost rendering optimization

- Floating edit-mode geometry is captured on focus exit, covering native Windows resizing that never reaches the canvas mouse-release binding. The rectangle center remains the compact lyric anchor, and its separately persisted size now governs font scale and line wrapping.
- The coloring destination tabs swap order and use explicit identities: **🎨 Artwork Lyric Coloring** and **☁ Floating Lyric Coloring**.
- The retained SIXEL artwork experiment no longer extracts cover data on every restore. Its encoded 64-color layer is cached by track and terminal geometry, and restore cadence adapts from 2 FPS down to 1 FPS for fullscreen-like areas while the ordinary console visualizer keeps its independent adaptive cadence.
- Animated lyric rendering applies tone controls before enlarging the small pattern tile, uses bilinear expansion, caches glyph runs and 360° shadow masks, and scales animation cadence with mask area. This removes duplicated full-frame work when artwork and floating lyrics are both large.

## V196 — experimental retained-artwork layering

- `Ctrl+Alt+F6` now toggles a separate console-layering experiment. It caches the current cover as static SIXEL, restores it at 2 FPS, and immediately renders the normal DRCS/Unicode spectrum above it.
- This does not reuse the existing single-bitmap album-art spectrum composite. Its purpose is to exercise Windows Terminal's actual image/text layer ordering and compensate for text-cell image erasure by redrawing the retained source cover.
- V196 preserves the V192 floating-lyric placement and artwork-window geometry repairs. The canonical source and build identifiers are now V196.

## V195

An archived file is labeled V195, but its embedded program version is V192. The V195 release contents cannot be established from this snapshot alone.

Evidence: `PAFPlayer_v195_mislabeled_as_192.py` in `C:\BAT\PAFPlayer\releases`.

## V194

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V193

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V192 refinement — compact floating lyric placement and low-rate console continuity

- Floating lyrics now measure on a temporary layout surface but immediately shrink their real transparent window to the exact rendered lyric-and-shadow bounds; idle is a one-pixel transparent window. Saved placement is an exact, unclamped screen X/Y so edge placement is possible, and the floating right-click menu can set that coordinate directly.
- Entering edit chrome rebases the drag anchor after Tk/Windows changes the client origin. The lyric color animation holds while dragging, preventing the renderer from fighting the pointer.
- Opening the lyric-color configurator no longer blanks the console or browser spectrum. Those visualizers retain a two-FPS heartbeat while the configurator is active.
- The experimental, saved-off-by-default frequency warp remains display-only: it leaves the first 55% of display frequencies untouched and monotonically compresses source 70–100% into approximately the last 15% of display width. `Ctrl+Alt+F9` toggles it.

## V191

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V190

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V189

An archived file is labeled V189, but its embedded program version is V120. The V189 release contents cannot be established from this snapshot alone.

Evidence: `PAFPlayer_v189-mislabeled-as-v120_v112player_v124auditor_corrected.py` in `C:\BAT\PAFPlayer\releases`.

## V188

Gave coloring-style controls more table width and made row previews use a consistent height-driven text size.

Evidence: compared V187→V188 archived source; tests `test_v188_coloring_table_gives_extra_width_to_style_controls`, `test_v188_row_samples_use_large_consistent_height_driven_text`.

## V187

Separated each coloring mode's live sample from its controls and kept solid palettes spatially uniform while allowing them to animate over time.

Evidence: compared V186→V187 archived source; added `pillow_measure`; tests `test_v187_solid_palette_is_spatially_solid_but_time_animated`, `test_v187_release_identity`.

## V186

Moved the coloring-configurator header outside the scroller, fixed palette selection behavior, and added a working preview selector.

Evidence: compared V185→V186 archived source; added `pillow_measure`, `choose`, `select_color_config_preview`; tests `test_v186_release_identity`, `test_v186_coloring_header_is_sticky_outside_scroller`.

## V185

Rebuilt the coloring configurator as one aligned five-column table with compact centered row samples and hover tooltips.

Evidence: compared V184→V185 archived source; added `install_tooltip`, `hide_tooltip`, `show_tooltip`; tests `test_v185_coloring_configurator_is_one_shared_five_column_table`, `test_v185_row_samples_are_single_line_centered_and_compact`.

## V184

Made coloring rows compact while giving the sample column flexible width; visible row samples continue animating during scrolling.

Evidence: compared V183→V184 archived source; tests `test_v184_release_identity`, `test_v184_coloring_rows_give_sample_all_flexible_width`.

## V183

Distributed free HUD space more evenly without disturbing established colon anchors; the source also includes artwork topmost state and controls carried across the archive gap.

Evidence: compared V180→V183 archived source; added `spread`, `load_external_album_art_topmost`, `save_external_album_art_topmost`; tests `test_v183_release_identity`, `test_v183_grlwood_dense_row_equalizes_every_free_visible_gap`.

## V182

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V181

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V180

🎧 PAFPlayer / play_audio_file.py.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v180_manual.md`, `PAFPlayer_v180_dual_lyric_modes_and_shared_color_controls.py`.

## V179

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V178

Clipped coloring previews to their rows and adapted row-preview scheduling under load without slowing the large hero preview; simplified the artwork border.

Evidence: compared V177→V178 archived source; added `adapt_karaoke_color_config_row_interval`, `pillow_measure`, `color_config_window_is_viewable`; tests `test_v178_release_identity`, `test_v178_row_preview_scheduler_adapts_without_changing_hero_speed`.

## V177

Added twelve karaoke lettering modes for fifteen total and allowed independent, persisted palettes per mode.

Evidence: compared V176→V177 archived source; added `normalize_external_album_art_karaoke_color_palettes`, `load_external_album_art_karaoke_color_palettes`, `save_external_album_art_karaoke_color_palettes`; tests `test_v177_release_identity`, `test_v177_twelve_more_lettering_modes_and_independent_palettes`.

## V176

Made the coloring configurator responsive with a large live hero preview, TV-show style controls, and a maximized layout that uses available space.

Evidence: compared V174→V176 archived source; added `hard_stop_process`, `render_karaoke_color_config_preview`, `truncate_for_measure`; tests `test_v176_coloring_configurator_has_large_live_hero_and_tv_show_controls`, `test_v176_maximized_configurator_expands_stage_and_rows_instead_of_gray_dead_space`.

## V175

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V174

Debounced native album-art border changes to avoid reentrant UI work and persisted the last clean play/pause state, defaulting to playing when absent.

Evidence: compared V173→V174 archived source; added `schedule_native_windows_border_suppression`, `apply_once`; tests `test_v174_release_identity`, `test_v174_album_art_native_border_is_debounced_and_not_reentrant`.

## V173

Changed configurator animation to incremental, cancelable work and restored console focus after Tk artwork startup could steal it.

Evidence: compared V172→V173 archived source; added `next_karaoke_color_config_preview_index`, `catalog_picker_q_sequence_step`, `windows_foreground_window_handle`; tests `test_v173_release_identity`, `test_v173_configurator_animation_is_incremental_and_close_cancels_it`.

## V172

Added a scrollable, persistent karaoke color configurator, 20 Hz web spectrum endpoint, real web pause toggle, and artwork-window chrome controls.

Evidence: compared V171→V172 archived source; added `compact_external_album_art_geometry_to_fitted_image`, `spectrum_snapshot`, `publish_spectrum`; tests `test_v172_release_identity`, `test_v172_karaoke_color_configurator_is_scrollable_live_and_persistent`.

## V171

Persisted multiple favorite karaoke-color modes and one startup default, with controls to mark and select them.

Evidence: compared V170→V171 archived source; added `normalize_external_album_art_karaoke_color_favorites`, `external_album_art_karaoke_color_is_favorite`, `load_external_album_art_karaoke_color_favorites`; tests `test_v171_release_identity`, `test_v171_karaoke_color_favorite_mask_supports_multiple_modes`.

## V170

Added artwork-window focus transparency and zoom controls, plus spatially varied, time-changing plasma karaoke coloring.

Evidence: compared V169→V170 archived source; added `load_external_album_art_lyric_font_scale`, `save_external_album_art_lyric_font_scale`, `load_external_album_art_karaoke_color_mode`; tests `test_v170_release_identity`, `test_v170_art_window_focus_transparency_zoom_and_plasma_contract`.

## V169

Added a smart HUD placement optimizer and toggle that aligns semantic colon pairs when row space permits.

Evidence: compared V168→V169 archived source; added `optimize_hud_field_positions`, `natural_start`, `place`; tests `test_v169_release_identity`, `test_v169_smart_hud_alignment_toggle_and_source_default_contract`.

## V168

Aligned inline Last play with nearby metadata colons using available row width and exposed a toggle for the layout.

Evidence: compared V167→V168 archived source; added `hud_metadata_label_colons`, `aligned_inline_last_play_gap`, `refresh_inline_last_play_alignment`; tests `test_v168_release_identity`, `test_v168_supplied_hud_screenshots_align_inline_last_play_when_spare_width_exists`.

## V167

Recovered Unicode source text from inherited mojibake while retaining single-cell progress-bar glyphs.

Evidence: compared V166→V167 archived source; tests `test_v167_release_identity`, `test_v167_progress_bar_glyphs_are_single_terminal_cells`.

## V166

Replaced progress-bar characters with terminal-safe single-cell glyphs so the bar width remains stable.

Evidence: compared V165→V166 archived source; tests `test_v166_release_identity`, `test_v166_progress_bar_glyphs_are_single_terminal_cells`.

## V165

The V165 source contains a viewport-based HUD anchor that follows terminal resizing, plus floating-lyrics geometry handling. The nearest earlier full snapshot is V119, so the archive cannot isolate which intervening version introduced each part; the archived build is also marked as having title-bar trouble.

Evidence: compared V119→V165 archived source; added `options`, `update_lyric`, `schedule_floating_geometry_save`; tests `test_v165_release_identity`, `test_v165_hud_anchor_tracks_resize_without_scrollback_drift`.

## V164

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V163

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V162

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V161

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V160

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V159

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V158

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V157

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V156

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V155

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V154

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V153

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V152

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V151

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V150

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V149

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V148

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V147

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V146

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V145

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V144

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V143

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V142

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V141

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V140

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V139

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V138

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V137

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V136

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V135

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V134

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V133

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V132

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V131

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V130

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V129

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V128

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V127

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V126

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V125

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V124

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V123

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V122

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V121

No version-specific release artifact or reliable change description was found in the inspected archives. This number may have been unused; no behavior is attributed to it.

## V120

A source snapshot filed under V189 declares `PROGRAM_VERSION = "V120"` internally. Its filename says it was mislabeled, so this is evidence of a V120 code state, not proof of a published V120 release.

Evidence: `PAFPlayer_v189-mislabeled-as-v120_v112player_v124auditor_corrected.py` in `C:\BAT\PAFPlayer\releases`.

## V119

Let the private-screen visualizer adapt frame rate from generation cost without throttling itself on terminal transport time.

Evidence: compared V118→V119 archived source; added `adapt_visualizer_fps`; tests `test_v119_release_identity`, `test_v119_private_screen_visualizer_does_not_self_throttle_on_transport`.

## V118

Moved the player renderer into an alternate terminal screen with fixed coordinates and made floating-lyrics opacity/geometry updates nonblinking.

Evidence: compared V117→V118 archived source; added `enter_player_screen`, `leave_player_screen`; tests `test_v118_alternate_screen_renderer_owns_fixed_coordinates`, `test_v118_floating_geometry_focus_and_nonblinking_opacity_contract`.

## V117

Restored the complete V113 terminal transaction after V114–V116 experiments while keeping persistent floating-lyrics geometry and shared audio bootstrap.

Evidence: compared V116→V117 archived source; added `_claire_helper_raw_url`, `move_to`; tests `test_v117_restores_complete_v113_terminal_transaction`, `test_v117_floating_geometry_and_focus_border_contract`.

## V116

Anchored redraws to the bottom of the visible viewport so reflow does not scroll or delete terminal lines; persisted floating-lyrics geometry and focus border state.

Evidence: compared V115→V116 archived source; added `restore_external_floating_lyrics_geometry`, `remember_floating_geometry_now`, `apply_floating_geometry`; tests `test_v116_bottom_anchored_reflow_never_scrolls_or_deletes_lines`, `test_v116_floating_geometry_and_focus_border_contract`.

## V115

Added a fixed viewport and sectioned adaptive HUD, including the full web-visible processing name, with reflow constrained to owned terminal rows.

Evidence: compared V114→V115 archived source; added `hud_console_processing_name_ansi`, `format_hud_controls_grammar`, `clamp_ui_origin_to_viewport`; tests `test_v115_sectioned_adaptive_hud_and_web_full_name_contract`, `test_v115_reflow_never_scrolls_or_deletes_physical_terminal_lines`.

## V114

Consolidated ReplayGain baking in shared audio processing, hardened Last-play and Last.fm reliability, improved HUD and artwork/lyric windows, completed playlist selection, and added a MiniLyrics-inspired local web view.

Evidence (`C:\BAT\PAFPlayer\releases`): `PAFPlayer_v114_release_notes.md`, `PAFPlayer_v114_shared_replaygain_reliability_art_and_web.py`.

## V113

Separated lyric windows, added an interactive playlist queue browser and tag view, and refined inline Last play/Album/Comment HUD placement.

Evidence: compared V112→V113 archived source; added `playlist_queue_search_matches`, `interactive_playlist_queue_picker`, `gui`; tests `test_v113_release_identity_and_new_key_contract`, `test_v113_inline_last_play_layout_aligns_album_and_separates_comment`.

## V112

Made artwork geometry permanently user-owned, reversed the resize modifier so ordinary resizing is free-form and Ctrl forces 1:1, contained new art in the existing rectangle with black letterboxing, merged singular/plural instrumental display tags, placed Tags directly under Last play in Help, and added a persisted three-row detail HUD on Ctrl+Alt+/.

Preserved executable/regression contracts:

Implementation and rationale details:

- Foreground and track-refresh paths no longer reapply stale geometry to a visible artwork window. Idle initialization synchronously captures the current valid geometry before any transient drift, so idle teardown returns to the user's live location.
- Source-image dimensions are diagnostic only. Neither first decode nor later artwork rotation changes the popup rectangle. Both static render and crossfade frames use contain semantics against a black canvas, preserving the complete image and creating letterbox/pillarbox bars as needed.
- Tk's native aspect constraint is inactive during ordinary resizing. While Ctrl is physically down it is set to exactly 1:1, with an explicit square-snap fallback for builds that ignore the native constraint.
- `merge_attribute_display_tags` changes only presentation: exact case-insensitive `instrumental` and `instrumentals` entries collapse at their earliest list position to synthesized `instrumental(s)`. Renderers multiply that entry's color factor by 1.25 and cap RGB channels normally.
- The Help masthead is repeated on each compact page in the order Last play, Tags, divider, ReplayGain/playlist. The three optional main-HUD rows use the same async attribute snapshot and share row reflow with controls, lyrics, and visualizers.
- `HudDetails` is persisted with ordinary player settings. Enabling it moves the controls/status origin down by exactly three rows; disabling it clears the union of the old/new region and returns those rows to the visualizer.
- The supplied phrase “The lyrics over artwork” contained no requested change, so V112 preserves the existing off/over-art/floating lyric modes rather than guessing at a new contract.

- Effective instrumental tag merge.
- HUD details hotkey and persistence contract.
- User-owned art geometry contract.
- Artwork letterboxes without cropping contract.
- Release identity.

## V111

Queued INS selections to play next, added global Ctrl+Alt+Up/Down volume, reset speed at session/playlist/insert boundaries, froze per-visit Last play, removed duplicate Dir reflow, restored illustrated docs, and made truncation close delimiters.

Preserved executable/regression contracts:

Implementation and rationale details:

- INS and Shift+INS now converge on a manual-next queue. Shift+INS accepts Windows multi-selection; shuffle randomizes the inserted batch/queue order but cannot allow an ordinary shuffle candidate to jump ahead of it.
- A successful insert resets both the live and shared speed indices to 1×. Non-paused playback restarts FFplay at the current source position when that reset changes speed; paused playback resumes at 1×. Process startup and Ctrl+O playlist relaunch also initialize at 1× rather than restoring the prior speed.
- Ctrl+Alt+Up/Down are polled before the focused-console input gate and use a physical-key latch plus buffered-scan suppression, making them genuinely global without double-applying a normal Up/Down step in Windows Terminal.
- The one-third history threshold still writes SQLite, but no longer rebuilds Last play or reflows the current HUD. This preserves the track-start snapshot and removes the stale second `Dir:` row seen after the threshold repaint.
- Plain and ANSI-aware cell truncation track unmatched delimiters. When clipping would leave an opener, the matching closer replaces the final visible cell without exceeding the requested terminal width.
- Documentation history moved to this file. The operational manual contains current behavior only and ends with its 111 one-line summaries; 28 recovered image assets restore real playback, visualizer, karaoke, palette, persistence, history, and geometry coverage.

- Truncation closes open delimiters as last character.
- Last play is a track start snapshot without dir reflow.
- Insert is multiselect play next and resets speed.
- Speed starts at one and playlist relaunch inherits that rule.
- Ctrl alt arrows are global volume hotkeys.
- Release identity.

## V110

Split diagnostics into rotating errors/trace logs and fixed Tk lyric font ownership (`root=` instead of invalid `master=`).

Preserved executable/regression contracts:

## V109

Made Last play lookup pending-aware, wrote local history at 33%, coupled learned to history, and made Alt+3 live across tracks.

Preserved executable/regression contracts:

## V108

Added an immediate recent-visit shuffle ledger, removed stale cache history, and made Alt+3 human-oriented and one-row-per-tag.

Preserved executable/regression contracts:

## V107

Preindexed/cached INS search, kept visualizers live during prompts, made prompts blink, and cleaned Tk shutdown.

Preserved executable/regression contracts:

## V106

Separated artwork decode/lyric errors, added warning-ledger logging, dense metadata tails, foreground art toggle, and media-key modifiers.

Preserved executable/regression contracts:

## V105

Replaced the fragile saved-cursor HUD anchor with absolute viewport rows and isolated lyric layers from cover rendering.

Preserved executable/regression contracts:

## V104

Isolated GUI lyric color animation from full artwork repainting and made empty floating state visibly diagnosable.

Preserved executable/regression contracts:

## V103

Made F5 art-safe, added independent floating-lyrics control, compact Last play packing, header track text, and aspect-fill art updates.

Preserved executable/regression contracts:

## V102

Added conventional artwork controls, native-size-until-resized behavior, and pointer-safe floating-lyric hit testing.

Preserved executable/regression contracts:

## V101

Made art position/DPI ownership persistent, introduced the three-way lyric mode, and separated the web Choices scroller.

## V100

Made `=` reset volume to 100% and playback speed to 1× together.

Preserved executable/regression contracts:

## V99

Intentionally skipped; no V99 release was issued.

## V98

Intentionally skipped; no V98 release was issued.

## V97

Fixed WAV sample-rate timing, enforced MISC exact-stem art, added explicit cover downloads/global base attributes, and refined HUD/history/art behavior.

Preserved executable/regression contracts:

## V96

Unified native/web related artwork and mouse behavior, clickable metadata URLs, taskbar acknowledgement, and colon-safe HUD alignment.

Preserved executable/regression contracts:

## V95

Expanded the web controller with real transport/settings, clickable progress, live analyzer data, large rainbow lyrics, and exact Never display.

Preserved executable/regression contracts:

## V94

Fixed an immediate web-enabled playback crash caused by publishing before the loop timestamp existed.

Preserved executable/regression contracts:

## V93

Added Ctrl+O clean playlist relaunch, VLC art fallback, compact Last play, denser metadata, and faster Artist/Song throbs.

Preserved executable/regression contracts:

## V92

Eliminated duplicate metadata rows, unified layout timing, cleared repaint rows, refined learned timing, and corrected EmojiMaxx low.

Preserved executable/regression contracts:

## V91

Added near-EOF resume safety, multidisc learned selectors, bounded three-hour shuffle avoidance, and branch-audit sentinels.

Preserved executable/regression contracts:

## V90

Made Dir conditional on Play-line fit and restored the localhost web server and clean editor activation.

Preserved executable/regression contracts:

## V89

Hardened next-track distinctness, strict metadata grids, learned-input commit rules, and dense three-field rows.

Preserved executable/regression contracts:

## V88

Added the raw-tag browser, collection aliases, inherited attrib editing, dense Dir/HUD semantics, and 30-second typed-tag idle behavior.

Preserved executable/regression contracts:

## V87

Deduplicated physical path aliases, added the idle artwork gallery/weighted crossfades, and removed filesystem work from playlist browsing.

Preserved executable/regression contracts:

## V86

Added fast playlist INS/DEL/browser editing, idle art, hard redraw/reflow cleanup, catalog search, and extensive HUD/help polish.

Preserved executable/regression contracts:

## V85

Improved editor focus handoff, inherited-learned detection, duplicate avoidance, and automatic attrib editor opening.

Preserved executable/regression contracts:

## V84

Made nearly all modifier-heavy controls focus-only while retaining only deliberately global physical controls.

Preserved executable/regression contracts:

## V83

Added learned extra-tag/removal workflows, robust playlist mutation, art foreground/border behavior, URL errors, and stable Dir rows.

Preserved executable/regression contracts:

## V82

Added full playback-time ReplayGain, unified URL controls, Help on F1, and an exact defaults manager.

Preserved executable/regression contracts:

## V81

Restored persistence bindings and built a numbered URL chooser with All/None/Escape handling.

Preserved executable/regression contracts:

## V80

Finalized physically exact two-line learned records and clean selector character classes.

Preserved executable/regression contracts:

## V79

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V78

Preserved history order through rebuilds, promoted the current track safely, and prevented removed tracks from reappearing.

Preserved executable/regression contracts:

## V77

Added separate progress reporting for history resolution and playlist-analysis generation.

Preserved executable/regression contracts:

## V76

Added the full-path playlist-analysis table, paging, ANSI-free export, and editor handoff.

Preserved executable/regression contracts:

## V75

Added colorful, sorted playlist-history reporting and its usage-level diagnostic.

Preserved executable/regression contracts:

## V74

Made the Tk artwork thread own shutdown and close cleanly even when the GUI never fully started.

Preserved executable/regression contracts:

## V73

Added aspect-aware art resizing, mouse controls, stable origin, playlist counts, and terminal glyph-spacing fixes.

Preserved executable/regression contracts:

## V72

Introduced the persistent external album-art window, monitor-safe geometry, and Alt+A control contract.

Preserved executable/regression contracts:

## V71

Aligned Last play under Album even when optional Comment consumes a competing row.

Preserved executable/regression contracts:

## V70

Made lyric-corpus tooling preserve written output through editor failures and avoid dumping generated code to stdout.

Preserved executable/regression contracts:

## V69

Made learned selectors durable across one/two-digit track prefixes and standardized record separators.

Preserved executable/regression contracts:

## V68

Greatly expanded usage examples and moved keystroke guidance next to playback options.

Preserved executable/regression contracts:

## V67

Added compound timed-lyric selection/parsing, asynchronous history startup, and corrected the Up-arrow vocabulary.

Preserved executable/regression contracts:

## V66

Implemented four karaoke/visualizer compositing modes and corrected expansion/genre behavior.

Preserved executable/regression contracts:

## V65

Made narrow HUD layouts relax alignment before wasting additional terminal rows.

Preserved executable/regression contracts:

## V64

Aligned semantic metadata columns by label rather than arbitrary string position.

Preserved executable/regression contracts:

## V63

Captured resume successors before queue rotation and rejected physical aliases during resumed forward navigation.

Preserved executable/regression contracts:

## V62

The archived file is labeled “resume next successor fix”, but declares V61 internally. Changes attributable specifically to V62 remain unverified.

Evidence: `PAFPlayer_v62_resume_next_successor_fix.py` in `C:\BAT\PAFPlayer\releases`.

## V61

Made visualizer modes genuinely distinct and preserved exact legacy per-column geometry.

Preserved executable/regression contracts:

## V60

Preferred the canonical C:\bat history database and added karaoke/visualizer compositing plus EmojiMaxx and learned-record refinements.

Preserved executable/regression contracts:

## V59

Separated Last.fm Now Playing from earned scrobbling and serialized the per-visit network lifecycle.

Preserved executable/regression contracts:

## V58

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V57

Added embedded-cover extraction/materialization when no usable sidecar cover exists.

## V56

Limited ordinary Last.fm submission to one scrobble per logical visit with explicit duplicate confirmation.

Preserved executable/regression contracts:

## V55

Made learned writes contain only the explicit learned rule and report the exact written result.

Preserved executable/regression contracts:

## V54

Established learned/scrobble hotkeys, standard attrib.lst creation, EmojiMaxx aliases, and clean Done/scrollback behavior.

Preserved executable/regression contracts:

## V53

Prevented forward history repeats and made missing attrib.lst creation safe and non-destructive.

Preserved executable/regression contracts:

## V52

Standardized analyzer launch/logging state and prevented shuffle from selecting the current physical track.

Preserved executable/regression contracts:

## V51

Tested safer FFmpeg launch approaches through theories 46–49, including direct executable resolution and a suspended-process probe without hidden/detached launch flags.

Evidence: compared V50→V51 archived source; added `direct_ffmpeg_executable`, `launch_suspended_ffmpeg_probe`.

## V50

Added FFmpeg child-process detachment diagnostics in theories 41–45, including a suspended-launch probe for comparing Windows startup behavior.

Evidence: compared V49→V50 archived source; added `launch_suspended_ffmpeg_probe`.

## V49

Added analyzer diagnostic theories 36–40 to separate spectrum capture cost from visualizer rendering: disable or delay capture, use dummy levels, discard publication, or render synthetic levels without the analyzer.

Evidence: compared V48→V49 archived source.

## V48

Extended theory-mode range and architecture diagnostics for visualizer/process investigation.

Preserved executable/regression contracts:

## V47

Added window-output and visualizer-frequency diagnostics for theories 25–31, including a measured visualizer origin.

Evidence: compared V46→V47 archived source; added `visualizer_origin`; tests `test_v47_theory_range_and_frequency_diagnostics`.

## V46

Expanded theory diagnostics, ordered help output, and trimmed unused bottom terminal reservation.

Preserved executable/regression contracts:

## V45

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V44

Added diagnostic theories 17–20 for window-query bandwidth and visualizer writes, with ordered help text and bottom-trim checks.

Evidence: compared V43→V44 archived source; added `write_visualizer_console`; tests `test_v44_theory_range_help_order_and_bottom_trim`.

## V43

Deferred filesystem checks for huge playlists and made lexical path identity independent of file existence.

Preserved executable/regression contracts:

## V42

Added renderer theories 13–16 to compare console-window drawing approaches and expose progress-reading behavior.

Evidence: compared V40→V42 archived source; added `reading_progress`.

## V41

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V40

Made large playlist loading report progress in five-percent steps.

Preserved executable/regression contracts:

## V39

Guarded playlist startup so a positional M3U stays in playlist mode instead of falling into the single-track ffplay path.

Evidence: compared V38→V39 archived source; tests `test_v39_theory_range_help_order_and_bottom_trim`.

## V38

Added theory-12 help/layout diagnostics and nonintrusive terminal-cell measurements; the archived diff also tightens majority-play and Last.fm eligibility checks.

Evidence: compared V32→V38 archived source; added `terminal_cell_pixel_size_nonintrusive`, `terminal_display_signature`, `is_majority_play_eligible`; tests `test_v38_theory_range_help_order_and_bottom_trim`.

## V37

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V36

Preferred written-word EmojiMaxx mappings and added renderer diagnostics that remove window-sensitive terminal sequences.

Preserved executable/regression contracts:

## V35

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V34

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V33

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V32

Added hierarchical/permanent attribute rules, extended timed-lyric formats, and verified embedded lyric round-trips.

Preserved executable/regression contracts:

## V31

Corrected compact Help keys, history wording, and top-visualizer crop defaults.

Preserved executable/regression contracts:

## V30

Made multi-row visualizer paints atomic with synchronized output and explicit row advances.

Preserved executable/regression contracts:

## V29

Separated glyph treatment, processing, palette, persistence, fade, and granularity; added Signal Aurora variants and adaptive high-rate painting.

Preserved executable/regression contracts:

## V28

Locked visualizer rows to column one and normalized circled-number spacing around the compact Play header.

Preserved executable/regression contracts:

## V27

Moved shuffle-cache writes off track handoff, made terminal geometry focus-safe, and refined EmojiMaxx vocabulary.

Preserved executable/regression contracts:

## V26

Added display-only AGC, exact-stem sidecar editing, verified history upserts, persistent queue rotation, and three granularity modes.

Preserved executable/regression contracts:

## V25

Added bounded persistence modes, correct analyzer-behind behavior, physical top-row crop, robust SRT parsing, and EmojiMaxx refinements.

Preserved executable/regression contracts:

## V24

Added bootstrap checks and download progress for missing Claire helper modules, along with an initial color-system path.

Evidence: compared V23→V24 archived source; added `_claire_helper_available`, `_bootstrap_download_progress`, `_download_missing_claire_helper`.

## V23

Established the lower-rate visualizer presentation baseline later used to diagnose high-rate tearing.

## V22

Expanded the visual reference set for SIXEL, glyph families, and karaoke treatments.

## V21

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V20

The surviving V20 source adds karaoke centering and a persistent playlist-shuffle cache, plus tag-recovery tests. Because V14–V19 full sources are absent, this comparison cannot isolate every intervening change.

Evidence: compared V13→V20 archived source; added `playlist_shuffle_cache_path`, `load_playlist_shuffle_cache`, `save_playlist_shuffle_cache`.

## V19

Documented real artwork, karaoke, visualizer, metadata, shuffle, fade, and progress behavior with reference plates.

## V18

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V17

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V16

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V15

Made upcoming EmojiMaxx immediate and added OSC-8 clickable URLs without breaking terminal-cell width.

Preserved executable/regression contracts:

## V14

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V13

The earliest surviving full source already includes DRCS and Sixel visualizer actions, album-art visualizer and karaoke overlay controls, and URL extraction from track comments. No earlier full source survives to isolate what V13 introduced.

Evidence: `PAFPlayer_v13_VISUAL_ART_URLS.py` in `C:\BAT\PAFPlayer\releases`; no earlier full source snapshot.

## V12

Separated Artist/Song animation, stabilized lyric-title ownership, EmojiMaxx fading, and real playlist visit history.

Preserved executable/regression contracts:

## V11

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V10

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V9

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V8

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V7

Refined the terminal UI and established regression coverage for the compact live player surface.

## V6

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V5

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V4

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V3

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V2

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

## V1

No standalone change artifact was recovered; behavior is preserved only cumulatively in later source/manual artifacts.

Evidence note: no version-specific artifact or embedded regression name was recovered for this number; later cumulative sources remain the only authority.

# Artifact provenance

The retrospective pass inspected the workspace changelog and release folder plus numbered source, notes, and replacement backups in `C:\BAT\PAFPlayer\releases`. Existing historical descriptions remain when they contain more information than a filename. Newly generated source-only lines are explicitly identified as filename-derived; missing numbers and conflicting internal versions are not presented as verified releases. The 2026-10-17 V570 change made no playback-behavior change.
