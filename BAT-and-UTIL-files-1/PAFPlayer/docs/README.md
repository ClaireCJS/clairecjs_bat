# PAFPlayer documentation

Type `#restart` and press Enter to close PAFPlayer cleanly and reopen the
current `PAFPlayer.py` with the saved playback session. When typing a hash
command, the gray suffix previews a match. Press Tab to cycle through matches
and Enter to run the displayed command.

Current release: **V843** with the signed Windows Lock Screen companion **V532**.
[Release notes](../releases/PAFPlayer_v839_multi_monitor_wallpaper.md).

With firmware v1.0.12, **Tiny emoji under lyric words on the frame** enables an experimental overlay for 25 common words. The checkbox applies to the current player session. The player renders the small color emoji sprites using the Windows emoji font, and the frame downloads them once when enabled.

Waveshare firmware v1.0.11 uses the same primary artwork lookup as the console spectrogram. The full cover stays centered, and related images fill and rotate in available margins.

Open **Waveshare Frame** in Web Config for the **Waveshare Frame Integration** section and a browser preview of tiny Emojimaxx icons under eligible lyric words.

The Waveshare bathroom display first tries the PC address saved in Settings. Firmware v1.0.4 can also discover a V817 player on the same broadcast network when the web server listens on all interfaces on port 666. Discovery uses UDP 666 and playback data uses TCP 666. Across routed networks, enter the reachable PC address manually.

Type `#shuffle` or `#historicalshuffle` and press Enter to enable history-based
shuffle and save it immediately for subsequent runs. Both work while paused;
neither cycles back to Sequential. `#shufflenext` still cycles modes. Explicit
enable commands supersede temporary CLI shuffle overrides without clearing
manually queued tracks or changing repeat mode.

Raw lyric previews now default to on for `--simple` / `--light`: SRT takes
priority, with LRC as the fallback. These defaults do not turn the full player
into simple mode. Use `--raw-srt-highlighting` (alias `--srt`) or
`--raw-lrc-highlighting` (alias `--lrc`) to explicitly choose one format and
enter simple mode for that run. If both explicit switches are supplied, the
last wins. Missing sidecars quietly omit the panel.

Save defaults with `--set-raw-srt-highlighting=on` or `=off`, and
`--set-raw-lrc-highlighting=on` or `=off`. A space before `on`/`off` also works.
Both factory defaults are on. A settings-only invocation saves and exits;
you can also include a media filename. Explicit `--srt`/`--lrc` flags do not
overwrite the saved defaults. An explicit `--use_srt`/`--use_lrc` source is
used when that preview format is enabled.

LRC uses the same column packing, forward context, seek-aware clock and
left-to-right highlighting as SRT. Its displayed end times are estimates
from lyric length, capped at the next cue; no converted subtitle file is
written. The final line has a bounded estimated duration too.

Emojimaxx now recognizes curated romanized Japanese lyric words. Namida maps
to 😭 and aishite to ❤️ me. See the release notes for the full list.

The raw SRT preview uses overlapping column windows when more columns exist
than fit on screen. The active cue keeps one later column visible whenever one
exists, and reaches the right edge only at the final column.

Run `PAFPlayer.py --create-full-lyric-database` to recursively collate every
SRT and LRC sidecar under `C:\mp3`. The command writes UTF-8
`all-lyrics-srt.DAT` and `all-lyrics-lrc.DAT` in `C:\mp3\lists` when that
directory exists. Otherwise it writes them to `%TEMP%`.

PAFPlayer includes a **MilkDrop karaoke integration** that sends the current
track's lyrics to MilkDrop 3. It reuses local LRC files when available and can
convert loaded SRT or embedded lyrics for MilkDrop's lyrics display. Open Web
Config → Integrations → MilkDrop 3 to control lyric export. See the [MilkDrop
karaoke integration details](#milkdrop-karaoke-integration) below.

The core runtime pins **fontTools 4.60.2**, fixing CVE-2025-66034. Updating
requirements alone does not upgrade installed runtimes: deploy the updated
runtime package too, then restart running players to load it.

The internal SRT editor accepts standalone `#` comment blocks before or between
cues, including headers without a blank separator. Comments are preserved on
save and follow their associated cue when reordered; deleting that cue keeps
its comments at the beginning. A `#` line inside timed cue text remains lyric
text. Invalid intervals still open for repair and must be corrected before save.

Tray hover cards and track-information popups show effective PAFPlayer tags
(such as learned) and the active playlist. The track viewer keeps its full media
tag table and adds the PAFPlayer tags/playlist to its summary and Tags tab.
Native Windows tooltips show a compact version due to their 127-character limit.
Tag and playlist changes use the existing server push updates; no new polling
is added. Older servers display an unavailable-tags indication.

The local and remote tray right-click menus include **Mark as learned** for the
current server track. It runs the existing learned workflow on the main player,
including the brief extra-tag prompt, attribute save and `attrib.lst` editor.
The editor opens only on the main server computer; remote clients only send the
command. Remote use requires a connected V807-or-newer server with a current track.

Floating-lyrics Autosize reserves outline space before wrapping and balances
wrapped rows by measured width. This lets long cues use a larger multi-row
layout instead of shrinking to one thin line. Words stay intact unless a single
word cannot fit a row; joined emoji and combining marks stay together.
Manual font sizing continues to use your chosen scale.

**Ctrl+Alt+E** opens the internal subtitle timing editor; **Ctrl+E** continues
to open sidecars in the external editor. **Alt+F6** and `#esrt` remain available.
When editing SRT, saving regenerates the associated LRC with a verified backup.
Emojimaxx distinguishes son (👦) from daughter (👧), including plurals and
possessives. Written, singer, volume, fool, finding and bloom remain literal.

The playlist editor opens at a size measured from its font, columns and controls.
The footer stays visible when resizing; a horizontal scrollbar reaches columns
that exceed the screen width. Ctrl+mousewheel updates its minimum size for the
new font. Dragging shows track names beside the pointer and a yellow insertion
marker; Escape or releasing outside the list cancels the move.

The core runtime includes pinned `fonttools` for glyph coverage checks. Artwork
lyrics use this to select Segoe UI Symbol when the emoji font lacks symbols
such as the Emojimaxx direction arrows. Restart the player after updating an
existing runtime so cached font coverage is refreshed.

The optional Windows media-controls publisher has a separate status from the
Lock Screen companion. A missing WinRT import names the module that could not
load; other failures show their actual cause instead of claiming PyWinRT is
not installed. Companion operation does not imply this publisher is available.

F2 updates the active playlist before finishing the rename. Repairs of other
neighboring playlists run on one serialized background worker. The HUD shows an
eight-cell progress bar counting playlist files checked, and displays a
discovery state while the worker enumerates them. If this work is still running
when a song ends, playback advances normally while the worker continues. A
playlist rename invalidates prepared successor data so the next transition uses
the current playlist state.

The tag editor artwork preview prefers embedded cover art, then checks beside
the audio file for `cover.jpg`, `cover.jpeg`, `cover.png`, `folder.jpg`,
`folder.jpeg`, or `folder.png`. The preview labels the source as either
“Embedded cover” or “External file”.

`--raw-srt-highlighting` quietly omits its subtitle panel when no matching SRT
exists. A refused or unavailable primary-player connection during simple-preview
interrupt cleanup is also quiet on the console and remains available in the trace log.

Ctrl+C or Ctrl+Break in a `--simple` preview now asks the primary player to play,
even if it was already paused before the preview. Cleanup waits for its playback
owner to acknowledge the playing state before returning to the prompt. If the
primary cannot acknowledge within six seconds, cleanup reports that failure.
The primary must also run V797 or newer to support this acknowledgement.

## Unique PAFPlayer features

PAFPlayer accepts live `#` commands during playback: press `#`, type a command, and
press Enter. `#commands` points to the complete command list. For example,
`#backwards` or `#backward` plays the current track backward; either command
toggles back to forward playback when already reversed. `#forward` always selects
forward playback. The reversed audio is prepared losslessly with FFmpeg and cached
under `%TEMP%\PAFPlayer\runtime-cache\<installation-id>\reversed-audio`. Karaoke follows the reversed source-time
position and the progress bar fills from the opposite side, including its
one-eighth-character fractional edge. The `Ctrl+Alt+B`
shortcut remains assigned to its existing visualizer action.

A paused `--simple` preview also takes audio focus when resumed from the keyboard,
pausing other registered PAFPlayer instances immediately before its audio resumes.

[Full `#` command list](PAFPlayer_hash_commands.md).

The SRT editor uses PAFPlayer's dark palette and keeps the playing track's clock visible above the cue list. Select a cue to edit its start, end and lyric text in the separate editor below. The active cue is highlighted, invalid timing gets a warning, and the cue list has an empty-state message. Press **Ctrl+Alt+E** / **Alt+F6** or enter `#edit srt` to open it. Use **F6** to mark a start, **F7** to mark its end, **Ctrl+S** to save, and **Ctrl+Tab** to switch to the read-only lyric reference.

Optional experimental Matter integration exposes player controls to compatible
smart-home controllers. PAFPlayer provisions its own portable runtime when you
enable it. Google Home currently requires development setup for this uncertified
software device. See [Matter smart home integration](#matter-smart-home-integration).

## Matter smart home integration

Matter is **disabled by default**. Open the official main player's web configuration
on the player computer, select **🏠 Matter**, and click **Enable / install**.
Installation runs in the background with progress. Playback remains available if
installation or the bridge fails. A running V789 or earlier player must be restarted
to load this feature. Enabling in a fresh command-line process saves the choice
for the next official player session.

The integration uses Matter.js directly, without Matterbridge, Home Assistant,
Docker, WSL, MQTT, or a cloud relay. It adds one Node child process while enabled.
Its command messages and acknowledgements use private parent/child pipes and the
player's existing command queue. There is no additional HTTP control listener.
Node closes when its owning player exits, and the player can restart it once after
an unexpected failure. Only the official main instance manages Matter. An OS file
lock prevents two bridges from owning the same identity. Previews do not start it.

### Google Home development requirement

PAFPlayer is **not Matter-certified**. This release uses test vendor ID **0xFFF1**
and product ID **0x8000**, plus development attestation provided by Matter.js.
It does not use another manufacturer's identity or certificates.

Google requires a developer integration with matching IDs for development or
field-trial commissioning; the commissioning account must be a project member or
field-trial user. Ordinary consumer distribution requires certification. Therefore
the requested universal “enable, scan, pair” onboarding cannot currently be offered
to ordinary Google Home users. See Google's [pairing restrictions](https://developers.home.google.com/matter/integration/pair)
and [integration setup](https://developers.home.google.com/matter/integration/create).

Apple Home, Alexa, and other Matter controllers are possible consumers of the
same endpoints. Their commissioning and voice behavior have not been verified.
No arbitrary artist name, song title, or spoken text is forwarded to PAFPlayer.

### Pairing and a first real-controller test

1. Use a Windows 10 or Windows 11 player computer on the same local network as
   your phone and a compatible Google Matter hub. Keep IPv6 and multicast/mDNS
   available between them. A Thread border router is not needed for this IP bridge.
2. In [Google Home Developer Console](https://console.home.google.com/), create a
   project and a Matter integration using test VID **0xFFF1**, PID **0x8000**.
   Use the same Google account in the Google Home app. Follow Google's current
   developer onboarding if the app requests additional setup.
3. Restart PAFPlayer into V790 or newer. Open its web configuration on this
   computer and select **Matter → Enable / install**. Wait for **Matter running**.
4. Select **Show pairing code locally**. Enter the numerical code in Google Home's
   Add / Set up device / Matter flow. The QR payload is also shown locally; no
   external QR-code website receives it. If discovery has expired, select
   **Open pairing window** and retry. The exact app labels may vary by release.
5. Confirm that the bridge's endpoints appear. Try turning **PAF Playback** off
   and on, triggering **PAF Next** twice, and setting **PAF Volume** to 35 percent.
   Verify playback, not just the Home app's displayed state.
6. Pause or change volume directly in PAFPlayer and check that the Home app
   follows. Momentary endpoints should return to off and should advance only once
   per trigger. A short state-reporting delay is normal.
7. Restart PAFPlayer. Verify the existing paired endpoints still work without
   pairing again. Disable Matter and verify the child process stops while music
   keeps playing. Enable it again and check that pairing is retained.

The software/network tests in this release do **not** establish successful Google
Home commissioning or voice operation. A real controller/account test remains required.
Google lists [supported devices and Matter hubs](https://developers.home.google.com/matter/supported-devices).

### Available controls

| Endpoint | Matter representation | Operation |
| --- | --- | --- |
| PAF Playback | Virtual on/off outlet | On plays/resumes; Off pauses |
| PAF Volume | Native Matter Speaker | Level sets 0–100%; Off mutes; On restores the previous volume |
| PAF Next / PAF Previous | Momentary virtual outlets | On advances or goes back one track |
| PAF Stop | Momentary virtual outlet | On stops/resets playback without exiting the player |
| PAF Toggle | Momentary virtual outlet | On toggles play/pause |
| PAF Shuffle | Stateful virtual outlet | On selects shuffle by history; Off selects sequential playback |
| PAF Mute | Stateful virtual outlet | On mutes; Off restores the previous volume |
| PAF Louder / PAF Quieter | Momentary virtual outlets | On adjusts volume by five percentage points |
| PAF Favorite | Stateful virtual outlet | On/Off saves or clears a private per-song favorite |
| PAF Rating | Virtual dimmable outlet | Level maps 0–100% to 0–5 stars; On sets five stars; Off clears the rating |

The Speaker endpoint supplies volume and mute, not native media transport or
casting. Other controls use virtual outlets because Google Home's supported
Matter clusters do not provide this application's transport-command interface.
Suggested voice tests include “turn on PAF Playback,” “turn off PAF Playback,”
“turn on PAF Next,” and “set PAF Volume to 35 percent.” Recognition depends on
the controller, room, and naming; these phrases have not been tested with hardware.
For custom phrases, create a Google Home personal/household automation with a
voice starter and an action that turns the appropriate endpoint on. PAFPlayer
does not receive the spoken phrase itself. Numeric controls use levels rather
than separate endpoints for every number.

Favorite and rating records are new private PAFPlayer preferences keyed by audio
path. They do not rewrite embedded tags, change existing style favorites, or
publish song information to a cloud service. The volume endpoint reports at most
100%; mute/unmute preserves an existing amplified player volume up to 400%.

### Runtime, data, and privacy

- Source assets and BAT launchers are in `integrations/matter/`.
- The private portable **Node.js 22.23.5** ZIP comes from `nodejs.org`. Its SHA-256
  must match the official release's `SHASUMS256.txt` before extraction.
- Node lives in `runtime/node/`. It is not an MSI, global npm installation, or
  permanent PATH change. The ZIP includes npm and its own license notices.
- **@matter/main 0.18.1** and ten transitive packages install under
  `runtime/matter/` with the checked-in lockfile using `npm ci --omit=dev`.
  Install scripts are disabled. There is no native compiler/toolchain dependency.
- The tested x64 Node ZIP was **35,630,346 bytes**. Its extracted runtime was
  about **94.6 MiB**, and the active Matter dependencies about **66.4 MiB**.
  Download cache, staging, and retained replacement versions add temporary space.
  An isolated 12-endpoint bridge initially used about **132 MiB RSS**; use varies.
- Every production identity, passcode, fabric, private key, configuration override,
  and per-song preference is under **`integrations/matter/data/private/`**.
  Matter.js receives this storage location before its platform bootstrap.
- Pairing codes appear only through an explicit local action. The bridge's
  ordinary output and exception messages do not expose them. Private directories
  at any depth, Node binaries, and generated dependencies are ignored by Git.
- Installed dependencies are reused. Failed installations remain recoverable and
  do not replace a working runtime before the new one passes its import check.
  Runtime updates leave private storage and stable endpoint IDs in place.
- The single-file player embeds the integration source, defaults, lockfile, and
  notices. It materializes those assets on installation, so a standalone
  `PAFPlayer.py` can provision the optional feature too.

The software has been exercised on **Windows 10 x64**. Windows 11 and ARM64
provisioning are supported by the selected runtime paths but have not been
tested here. Normal operation does not require administrator privileges.

### Commands, disable, uninstall, and reset

`pafplayer --matter status` reports the feature's state. The following operations
also work through `--matter`: `install`, `enable`, `disable`, `restart`, `pairing`,
`commission`, `uninstall`, and `reset-pairing`. `start` and `stop` alias enable and
disable. With an official player running, lifecycle commands are handed to it
through its authenticated local instance API. `install` can prepare dependencies
without enabling or starting the bridge. Pairing requires the running main player.

The web API is `GET /api/workflows/matter` for status and
`POST /api/workflows/matter` with `{"op":"enable"}` or another operation listed
above. Requests use the existing same-origin workflow authorization and
`X-PAF-Workflow-Token` header, and this API accepts only local clients. Ordinary
status omits pairing codes; an explicit local `{"op":"pairing"}` request reveals
them. The authenticated instance handoff accepts `{"matter":{"op":"status"}}`
and the same lifecycle operations. Neither API accepts shell text or new external
command definitions.

The optional `install-matter.bat`, `start-matter.bat`, and `stop-matter.bat` in
`integrations/matter/` resolve paths relative to themselves and call the existing
PAFPlayer launcher. They work from another current directory and do not require TCC.

**Disable** stops the bridge and retains the runtime and pairing. **Uninstall
Matter runtime** requires typing `UNINSTALL MATTER`, recycles downloaded Matter
dependencies/cache, and retains the shared Node runtime and private pairing data.
**Reset pairing** requires typing `RESET PAIRING`, disables Matter, and recycles
fabric storage and device identity. Private backups are not restored automatically.
Remove the old bridge from your controller, enable again, and pair again. If the
Recycle Bin is unavailable, the operation fails without permanent deletion.

### Custom commands

Copy the shipped `integrations/matter/commands.json` to
`integrations/matter/data/private/commands.json` and extend its endpoint list.
Do not change existing endpoint IDs after pairing. Restart Matter after editing.
Each endpoint has a stable `id`, a `name`, and kind `momentary`, `switch`, or
`level`. `on`, `off`, and `command` name built-in or locally allowlisted actions;
`state` can be `playing`, `volume`, `muted`, `shuffle`, `favorite`, or `rating`.
Use `"device":"speaker"` with a level control for a native Speaker endpoint.

For example, add this fixed command to `external_commands` and explicitly set
`external_commands_enabled` to `true` in that **private local file**:

```json
"my_numeric_script": {
  "argv": ["runtime/python.exe", "tools/my-smart-home-script.py", "{value}"]
}
```

Then add a level endpoint such as:

```json
{"id":"my-control","name":"My Control","kind":"level",
 "command":"my_numeric_script","on":"play","off":"pause"}
```

The example's On/Off still controls playback; change those to other allowlisted
actions if desired. Fixed EXE, BAT, or explicit Python/Perl interpreter argument
lists are supported. Executable paths are absolute or relative to PAFPlayer's
directory, and scripts must already exist. Only numeric values from 0 to 100 may
replace `{value}`. There is no arbitrary text substitution or remote shell.
Commands time out after ten seconds. BAT definitions reject shell metacharacters;
ordinary paths with spaces and Unicode work. Nothing external executes by default,
and no network operation can add a new allowlisted executable.

### Troubleshooting and implementation choice

If a bridge cannot start, check that its UDP port (default 5540) is free, IPv6 is
enabled, and the devices share a network without client isolation. mDNS uses UDP
5353. Review Windows Firewall prompts for the private `node.exe` on your trusted
network. PAFPlayer does not change firewall rules or weaken security settings;
changing such rules may require administrator rights. A VPN or isolated guest
network can prevent discovery even when ordinary web access works.

If download/install fails, check HTTPS access to `nodejs.org` and
`registry.npmjs.org`, then retry Enable or Install. If another player owns Matter,
use that official player's configuration. For pairing rejection, verify the Google
account, developer project, VID/PID, compatible hub, and certification restrictions
before resetting anything. A repeated bridge failure stops automatic retries;
correct the problem and use Restart. Moving the entire PAFPlayer folder on the
same machine preserves relative runtime paths and identity.

Matter.js directly supplies protocol, attestation defaults, networking, secure
fabrics, and endpoint persistence. Its [upstream bridge example](https://github.com/matter-js/matter.js/blob/main/examples/device-bridge-onoff/src/BridgedDevicesNode.ts)
provided the API reference. Matterbridge was considered; its plugin manager and
additional framework were unnecessary for the tested endpoints. The pinned Node
release's [platform requirements](https://github.com/nodejs/node/blob/v22.23.5/BUILDING.md)
include Windows 10. Complete installed dependency notices are retained, and
[`THIRD-PARTY-NOTICES.txt`](../integrations/matter/THIRD-PARTY-NOTICES.txt) covers
the optional Matter packages.

## SRT timing editor

During a track, press **Ctrl+Alt+E** or **Alt+F6**, or enter `#edit srt`, `#editsrt`, `#srtedit`, `#srt edit`,
`#esrt`, `#srte`, `#edsrt`, `#srted`, or `#e srt`. The editor looks for an
exact-stem `.srt` sidecar, asks you to choose when multiple matches are found,
and offers to create one if neither an SRT nor readable lyrics exist. If lyrics
exist without an SRT, the same window opens in limited plain-text mode: lyric
text can be edited and saved to the exact-stem `.txt`, while unavailable timing
controls remain disabled. It reads UTF-8 SRTs, including a BOM,
and reports malformed input without changing the original.

An SRT with readable timestamps and zero-length or reversed cues opens for
repair. The cue list marks each invalid end and selects the first affected cue.
Edit or retime those cues. Both **Save** and **Save As** require every end to
be later than its start at millisecond precision. A blocked save selects the
first cue that needs attention.

Select a cue and edit its start, end, and multiline text. **Add cue** and
**Delete cue** change the list; **Add reference lines** copies the read-only
reference into new untimed cues. F6 marks the selected cue's start and advances
the selection. F7 marks the end of the most recently started cue. If F7 is
skipped, the next F6 sets the prior end to the next start; the provisional end
for the last cue is the track duration (or one millisecond after the start if
duration is unavailable). Inferred and provisional ends are labeled and can be
edited. Times are saved to millisecond precision. Use Ctrl+Tab and
Ctrl+Shift+Tab to switch tabs; timing keys work in either tab.

**Save** writes the selected SRT; **Save As** chooses another `.srt` path.
Replacing an existing file requires a verified, collision-safe sibling backup,
and an externally changed source must be saved under another name. Closing with
unsaved edits asks whether to save. If the track ends or changes, timing is
disabled and the open editor retains its work for saving.

Every successful SRT save also regenerates the exact-stem `.lrc`. PAFPlayer
materializes a frozen `srt2lrc.py` under its runtime tools directory, runs it in
an isolated subprocess, and checks Claire's `clairecjs_bat` GitHub copy at most
once every 183 days. A downloaded candidate must parse as Python and expose the
expected converter function before it can replace the frozen copy. Existing LRC
and converter files receive verified collision-safe backups before replacement.
Alt+F6 previously selected the preceding processing style; that action is now
**Alt+Shift+F6**, while **Alt+F7** still selects the next processing style.

### Live lyric updates

When a recognized text editor is running, PAFPlayer checks the current track's
selected SRT or LRC for saved changes about every two seconds in a background
thread. Examples include EditPlus, Windows Notepad, Notepad++, Notepad3,
Notepad Next, Sublime Text, VS Code, VSCodium, TextPad, EmEditor, UltraEdit,
Vim, Neovim, WordPad, Kate, and AkelPad. Detection is by process name; PAFPlayer
does not claim that the current lyric file is open in that editor. SRT keeps its
normal precedence over LRC, and `--use_srt`/`--use_lrc` overrides are respected.

After **Save** in the internal SRT editor, the editor sends the saved text to
playback directly; it does not make the player poll the file merely because the
internal editor is open. Reloaded cues update the inline raw-SRT preview as well
as karaoke, artwork and web lyrics;
connected tray clients receive a change event and retrieve the updated timeline.
If an external editor is in the middle of writing or produces unreadable lyrics,
PAFPlayer keeps the last good cues and retries. No unsaved editor buffer is read.

## Console granularity safety

Shift+F4 requests a visualizer granularity change only while the console has input.
The prompt identifies the key or menu sequence that triggered it: press Y and then C
to confirm, or press N or Escape to cancel. It expires after 30 seconds. Favorites,
defaults, reset, and undo routes that would change granularity use the same protection.
Playback continues while the confirmation is displayed. Web settings remain separate.
Closing the playlist editor shows a notice for about 30 seconds.

## Inline lyric preview

PAFPlayer accepts MP4 `.mp4` media with a decodable audio stream, plus DTS `.dts`
and DTS-HD `.dtshd` audio files, including direct
`--simple --raw-srt-highlighting FILE.dtshd` playback. These extensions also work
through playlists, folder selection, search, and media drops. FFmpeg decodes the
audio; this does not add compressed DTS-HD bitstream passthrough.

If a simple preview fails during startup, its cleanup path preserves the
original startup exception instead of replacing it with a cleanup-variable
error. This keeps file-specific decoder or preview diagnostics visible.

### Raw SRT highlighting

Use `PAFPlayer.py --raw-srt-highlighting AUDIO` to give an inline preview a
`print_with_columns`-style raw subtitle panel above the ordinary compact player.
The option implies `--simple`. PAFPlayer uses the exact-stem `.srt` sidecar, or
an explicit `--use_srt FILE`. Source `#` comments are hidden from the preview;
the SRT file itself is left unchanged.

Each complete cue is an indivisible layout block. Its number, timestamp, and
lyric appear on one row when they fit. Longer lyrics wrap inside their cue's
column. Columns use at most 96 terminal cells. The panel reserves at most 12
rows and shrinks to its content, packing cues across the available width. When
three and four columns are equally compact on a wide terminal, it uses all four.
It starts below the calling script's output and preserves earlier console output.

Each cue heading uses a format such as `🕒  1: 01➜ 03:`. Numbers are right
aligned to the widest cue number in the file and displayed faintly. The preview
keeps the arrow tight against the ending timestamp (`01➜ 03:`).
removes leading `00:` segments and trailing fractional zeros only when *every*
timestamp permits the same removal. It uses decimal points rather than commas.
The SRT file retains its original timestamps. Start times use subdued green and
end times use subdued orange. A microphone marker precedes displayed lyrics. Empty
timed cues retain their heading.
PAFPlayer adds columns only when a complete block fits; if the whole subtitle
cannot fit at once, it changes pages at cue boundaries. A cue too tall for the
available panel is never split into the player rows—the raw panel is disabled
with a message asking for a wider or taller terminal.

During playback, the active cue changes from muted grey to bright color from
left to right using green, including the fractional leading character. Completed
cues repaint fully when playback moves on. This uses the same
millisecond-quantized playback timestamp as console karaoke and the progress
bar; it does not run a second lyric clock. `--use_lrc` and `--use_txt` are
rejected when raw-SRT highlighting is requested.

Use `PAFPlayer.py --simple --use_lrc FILE AUDIO`, `--use_srt FILE AUDIO`, or
`--use_txt FILE AUDIO` to preview a supplied lyric file without changing the
audio file's sidecars. The option selects the parser, so the filename may have
any extension. A trailing `.maybe` is ignored only when checking the apparent
extension; it remains part of the filename loaded (`hello.lrc.maybe` is opened
literally). If the file cannot be verified, or its apparent extension is
unexpected, PAFPlayer warns and waits for a key, then continues and attempts
the preview anyway. The override is
authoritative for the first dispatched audio item only; later playlist tracks
return to normal lyric lookup.

`--simple` is intended for inline console use. It preserves the existing
console history, does not clear the screen, does not replace the console title,
does not render the startup title splash or normal PAFPlayer playback title/header, and disables the
heavier art, web, now-playing, and visualizer surfaces.
The HUD begins at the rows reserved from the live cursor after launcher output.
On Windows it uses the current console viewport, so an inherited `LINES`
setting cannot move the preview into earlier script output.
It also bypasses the loose-script self-install screen, so launching a loose
copy with `--simple` does not print an installer title or clear the console.
Batch launchers may set `PAFPLAYER_SIMPLE=1` when command-line expansion could
consume `--simple`; this has the same inline behavior.
Simple mode also forcibly disables PAFPlayer artwork and every visualizer
surface, regardless of saved artwork/visualizer settings, including the
pre-play opening-art render.
The normal `PAFplayer V… • filename` playback HUD title/control line is also
hidden in simple mode.

The Q menu heading pulses every half second, including during inline previews.
Use Q to enqueue, H to search history, ! to quit, and Esc to cancel. When playback
ends or is quit, the final Done line replaces the reserved playback area and
erases the remaining screen below it.

### Visualizer commands and restoring defaults

`#high`, `#vhigh`, `#hi`, and `#vhi` enable **Auto-set to tallest**, using the same
saved setting as the web configuration checkbox. The console visualizer then
uses the available height and adapts when the terminal changes size.

Enter `#restore` to choose a default to restore. The prompt stays open until you
submit or cancel. Type a prefix to see its completion in dark grey. For example,
type `p` for `palette`, press Tab to complete the word, and press Enter to restore
the current default console palette. Enter also accepts the suggested completion
directly. Esc cancels. Direct commands such as `#restore palette` also work.

Choices include palette, visualizer style, visualizer treatment, processing,
granularity, karaoke style, karaoke treatment, Emojimaxx, persistence, frequency
warp, and all mode defaults. These use the existing default and undo controls.
Alt+F1 undoes the last restore. Restoring granularity or all modes retains the
existing confirmation for that change.

## Private Python runtime

Start an installed copy with `pafplayer.bat`. It uses the PAFPlayer-owned
`runtime\python.exe` when present, so changes to packages in your personal
Python do not change PAFPlayer. The core runtime is built with
`python -B tools/build_private_runtime.py`; exact core dependency versions are
in `requirements-core.txt`, including the Last.fm HTTP client dependencies. Build it before first-run installation to have the
self-installer copy it into the new installation under `C:\util\PAFPlayer`.
The runtime is a full app-local Python distribution with packages in a private
`site-packages` directory, not a virtual environment. Qwen/Piper model runtimes
and large model weights remain independently managed optional components.

The **AI DJ** tab groups related options into three cards. Its conversation
prompt, preset selector, editor, new-preset field, and save action occupy
predictable vertical rows and remain inside the configuration viewport.

## Lock-screen clock updates

Each client downloads the current track, lyric timeline, and timestamped playback anchor into its own memory. Its local lock-screen publisher advances the counter and selects timed lyrics from that cached payload. The master pushes a small event when the track/artist or transport anchor changes; one root client relays it through a binary phone tree, and each client fetches the full payload once for that event. There are no recurring status polls. The Windows lock-screen publisher reads only the local client endpoint, so second-by-second display updates stay on that computer.

## Remote playback update API

Tray clients register a callback with `POST /api/remote-tray/register` using the active player identity, a random client ID, an ephemeral callback port, and a random callback token. The master validates the registration against the active instance and limits callback destinations to private LAN addresses. A `topology` callback assigns up to two child clients; playback-change events go only to the root and are relayed down that tree. On a change, every client fetches `/api/remote-tray/hello?timeline=1` once to receive the full track, timestamp anchor, and lyric timeline. Clients unregister on shutdown; a failed branch is removed and the tree is rebalanced when the next event reaches it. The callback registry survives a master restart so online clients can be re-anchored by a pushed topology update. No client heartbeat or periodic master polling is used.

## Lock screen on a tray-only computer

The tray-only client enables lock-screen status by default. On startup, it checks Windows compatibility, the installed companion, and the certificate; if the companion needs installation or repair, it starts the existing bundled installer automatically. This check also runs when the music computer is temporarily disconnected. An earlier explicit choice to turn lock-screen status off is respected.

On the computer whose lock screen you want to update:

1. Start the main PAFPlayer on the music computer and leave it running with its web server reachable. Start `python PAFPlayer.py --tray-only MUSIC-COMPUTER:666` on this computer, replacing `MUSIC-COMPUTER` with the name or address shown by your player. You can omit the address to search the local network.
2. When the setup window appears, follow its instructions. If Windows asks an administrator to approve trusting the bundled **PAFPlayerLocal** certificate, approve the Windows prompt to continue. If the correct companion and certificate are already installed, PAFPlayer verifies them and does not reinstall.
3. Click **Open Windows settings** in the setup window. Under **Choose one app to show detailed status**, choose **PAFPlayer Lock Screen V532**. If Windows offers quick status, choose the same app there for the playback icon. Return to the setup window and click **I selected PAFPlayer in Windows**.
4. Leave the tray connected. Click **Test lock screen** or press **Windows+L**. Unlock with your normal PIN or password. Windows controls how quickly and where status appears; a successful installation alone does not prove it is visible.

The companion requires **64-bit Windows 10 build 19041 or later** and UAC enabled at the OS level. The **Never notify** slider setting controls elevation prompts and can coexist with enabled UAC. If Windows 11 offers the detailed-status slot, select the companion there. If setup fails, use **Install or repair** to retry. You can reopen setup from the tray icon under **Lock screen setup on this computer…**.

If the remote player disconnects, the local bridge stops supplying its previous song and resumes when the verified player reconnects. The setting is local to this computer and remote server; it does not change the music computer. If a full PAFPlayer is also running on this same computer, enable lock-screen publication in only one of the two clients.

Remote tray clients receive playback-change callbacks. The master sends each change to one root client, and registered clients relay the event through a binary phone tree. Each client fetches the full track payload, including the timestamped lyric timeline, and advances its clock locally. Track, artist, pause/stop, speed, and seek changes trigger a fresh payload. The companion displays elapsed time in whole seconds and uses the fractional clock sample to hold its cadence during brief local read delays.

## HUD messages and warning history

Ordinary HUD messages remain visible for twice their previous requested
duration. HUD warnings remain visible until the current song changes. Warning
conditions that remain active are eligible to reappear every tenth song, but
only when the condition is still reported. Press **Shift+W** for a compact
screen of active track warnings, persistent HUD warnings, and unresolved
runtime warning summaries. The lowercase **w** key is no longer assigned to
the SIXEL visualizer. Esc or Q closes the warning screen.

## Web layout and controls

The web page keeps the song title in a neutral translucent backdrop so it does
not compete with the page-background artwork. The filename, status bubbles, and
URLs share a wrapping header row. Song links hide the `http(s)://www.` prefix in
their displayed label while retaining the full clickable destination. On narrow
or portrait layouts, links wrap inside a bounded column and status bubbles span
the row below. Web Emojimaxx substitutions use the device emoji font first, so
Apple devices display Apple Color Emoji while Windows keeps the player font
fallback. The web visualizer switch is directly above Web Karaoke, and the
Web Karaoke tab opens that combined area.

The configuration panel is disabled by default to leave more room for karaoke.
Use the gear button in the bottom-right corner to enable or disable it; the
choice is remembered in that browser. With Web Karaoke auto-expand enabled,
the lyric dock now remeasures the finished grid layout and fills the space
released when configuration is hidden.

The Console Visualizer row-height slider uses a wide track for finer control.
While it is being dragged, stale status responses cannot move its thumb. A
manual row-height adjustment turns off **Auto-set to tallest** so the automatic
mode cannot immediately replace the chosen height.

The Windows / Lock Screen, Steam, Last.fm, MonkeyMote, Monitoring, and Global
Config tabs use explicit ordering. Steam's reduction option is real pacing
control: when a detected Steam game is running, the console visualizer target
FPS is multiplied by 0.5 at its scheduling points. It does not change audio or
lyric timing.

Run `PAFPlayer.py --tray-only` without a server address to search the local
private LAN. The discovery probes the web port 666 and MonkeyMote port 19371,
then offers verified PAFPlayer web servers for selection.

Set tray-only startup features on another computer with flags, for example:
`PAFPlayer.py --tray-only music-pc:666 --floating-lyrics --floating-lyrics-always-on-top --art-lyrics`.
See [Windows tray controls](windows-tray.md#tray-only-clients-on-other-windows-computers) for all options.

In **Idle Behavior**, **Beat arc width** is a numeric spinner controlling the
total horizontal travel of **Speed bump — beat arc**. It defaults to 100 px;
the wider idle movement range remains available to the other wander patterns.


The web player displays the song title over a rainbow backdrop. The **Title backdrop transparency** control adjusts the whole title box.

## Emojimax text files

Run `pafplayer --emojimax "C:\path\file.txt"` to create `file - Emojimax.txt` beside a UTF-8 or BOM-marked UTF-16 text file. The original is preserved; existing output names receive a numbered suffix. Line endings and surrounding whitespace are retained. `--emojimax-file` requires a file, while `--emojimax "a phrase"` continues to preview a phrase.

## Emojimax substitutions

Emojimaxx keeps clear object and emoji words such as **Rose** meaningful, while a curated set of common first names stays literal so a person's name is not replaced by an unrelated picture. The review list also removes several misleading word mappings and leaves weekday names literal. **Square** uses `⬜`. **Feature** uses `🌟`, and **features** renders as two stars by default; other recognized plurals use two repeated emoji by default as well. Set `--plural-emoji-count=N` to choose another count from 1 through 12 for the current run.

## Experimental remote mouse

Start the player on Windows with `pafplayer --remote-mouse`. The host console prints a new eight-digit pairing code for that run. On a device connected to the same network, open the player web page, enable its configuration panel, and choose **🖱️ Remote mouse** at the bottom. Enter the code in the new tab; its touchpad moves the host pointer and its buttons perform left and right clicks. The feature is off without the command-line option, and the code changes each run. Use it only on a trusted network: the web connection is HTTP, so its pairing code and mouse commands are not encrypted. The page does not display the host screen or support click-and-drag.

## DJ conversation comparison

The comparison displays artist and song names in different colors, the complete active DJ instructions and cast settings, and model headings at double height in supported terminals. Run `pafplayer --ollamainstructions` to inspect detected Ollama models, or append a model name for model-specific connection steps. The command only reports instructions; it does not download or change models.

Run `PAFPlayer.py --ollamainstructions [model-name]` for staged local diagnostics. It checks Windows process presence, API reachability, visible models, the expected model-store path, and manifests on disk, then gives next steps for the detected state. For example, if the API responds but lists no models while manifests exist, it directs you to check the active server’s `OLLAMA_MODELS` path and permissions before restarting.

Run `PAFPlayer.py --ai` for a read-only AI DJ setup evaluation. It checks configured provider keys without displaying them, Piper voice files, model storage, and local Ollama availability. It can run an optional live text comparison using only free providers (never the paid OpenAI model) and open the voice/text model manager. `--dj-test` compares actual text generations.

Run `PAFPlayer.py --dj-test playlist.m3u` (or `--djtest`) to sample random visits using the configured DJ interval, lyrics, prompt, and cast, then compare available free hosted and installed local Ollama text models. Without a playlist argument it reads the running player's playlist. A running player using an older version must have its web interface enabled, or be restarted to provide the authenticated snapshot. Hosted models receive the selected track data and lyrics. `--include-paid` additionally tests the configured OpenAI model and may use API credits. The command does not play audio or change the running playlist. Local models are optional. Ollama may be running and reachable while its API lists zero models; check the active server’s `OLLAMA_MODELS` location and permissions, and restart only after correcting its model-store setting. To install GPT-OSS locally, run `pafplayer --models`, choose **Text models**, then **Download local GPT-OSS 120B** (about 65 GB); install and start Ollama first.

## Playlist window

Right-click one playlist track and choose **Edit tags…** to open its tag editor.
From the player console, **Alt+3** opens the current file in that exact same
editor rather than opening a separate read-only tag screen. The editor previews
embedded album art and can replace it from an image file. Before changing tags
or artwork, PAFPlayer creates and verifies a sibling backup of the complete audio file.


Window opens, close requests and callback failures are recorded in the player trace log to help diagnose an unexpected disappearance.

With a playlist active, press **Alt+P** or **Ctrl+Alt+P** in the player to open or close the compact playlist window. Either shortcut also closes it while the playlist window has focus. Closing it shows “Playlist view closed” in the HUD for about 30 seconds. The list follows the active playback order; a fixed-width `>` marker and highlighted text mark the current track. Selecting a row does not play it. Use the arrow keys to select and scroll, and press Enter or double-click to play. Artist and title tags load in the background as `Artist - Title`, falling back to the filename; durations also load in the background and `--:--` means unavailable. Press **J** inside the playlist window to search the active list by filename, path, or loaded artist/title tags. Type multiple words to narrow the results, then press Enter or double-click a result to play it; Escape closes the search.

The playlist window now opens automatically for playlists by default. Use
`--dont-show-playlist-window` for one run or `--show-playlist-window` to force it
open. `--set-default-show-playlist-window=yes|no` saves the default; the factory
and Developer's Choice fallback is `yes`.

Shift-click selects a range; Ctrl-click adds or removes individual rows. Selections survive background metadata updates and current-track changes. Drag a selected row or group to move it within the active playback order. Play, tag editing, and Remove currently require exactly one selected track. As with console-browser reordering, this changes the live session order and does not rewrite the playlist file; another change to the playlist during a drag causes the move to be rejected rather than applied to the wrong track. Use **ADD FILE** or **ADD DIR**, or drop audio files and folders from Explorer onto the list. Folders are searched recursively. Existing PAFPlayer supported-format and duplicate rules apply; additions use its existing play-next behavior. Select a row and press Delete or **REMOVE**. Choose Yes to save the removal, No to keep it for this session only, or Cancel to leave it alone. The existing playlist undo behavior remains available in the player.

The window is inspired by the classic Winamp playlist editor, but it is a native PAFPlayer window rather than a Winamp skin: it does not reproduce skin bitmaps or every Winamp menu. Durations depend on optional Mutagen support and readable audio metadata. The classic editor's other controls remain available through PAFPlayer's console and web interfaces.

## Console command entry

During playback or pause, type `#` to show an editable command prompt in the console. The typed characters appear as you enter them; press Enter or wait 1.5 seconds to execute a nonempty command and dismiss the prompt. Backspace edits, Escape cancels, and an empty prompt simply disappears after 1.5 seconds. Holding Shift keeps the prompt open; the idle timer resumes after release. `#dj` toggles the AI DJ; `#djforce` requests commentary now. Ctrl+Alt+D retains album-art download / DRCS.

## Playlist errors

Missing playlist songs are skipped quietly, including consecutive missing entries; their paths and outcomes appear in the web configuration’s **Errors** tab. The list is newest-first and limited to the current player session. The error badge opens that tab. Other playback errors retain their configured alert delivery.

## Local voice model setup and comparison

Run `python PAFPlayer.py --models` (also `--model`, `--install-models`, or `--dj`) to open a separate window, including while another player is running. Choose Piper, Kokoro 82M, Qwen3-TTS 0.6B and/or Qwen3-TTS 1.7B, then use the buttons at the top to download the selected models or compare installed models. Initial interactive installation offers this as a skippable separate step. Downloads and their Python dependencies can require several GB. Models use isolated environments under `%LOCALAPPDATA%\PAFPlayer\support\voice-models`; existing Piper installations are reused. The comparison creates matching speech samples, per-sample generation timings and `results.json` in a new comparison folder, then opens that folder for listening. No model is downloaded without selecting it and clicking Download. The window displays live installer output, a current-step bar, overall model progress, and elapsed time. Direct model downloads show bytes, speed and a percentage when the server supplies a size; other stages use an animated bar rather than an invented percentage. The comparison does not automatically switch the DJ speech provider; PAFPlayer's DJ currently supports Piper and OpenAI speech. Qwen can use CUDA if its installed PyTorch supports it; otherwise CPU generation may be slow. Voice quality and speed should be judged on the actual machine.

## AI Podcaster / DJ

When AI DJ is enabled, the player prepares free Piper voices in the background at startup if needed. The AI DJ tab shows detected automatic executable and voice paths, missing configured paths, setup progress and a **Download / repair free Piper voices** retry button only when setup is missing or incomplete. The button is hidden when an automatic install or valid configured local voice setup is already available. **Talk Now!** queues the same forced commentary request as console `#djforce`. **Wake now** and **Sleep now** are session overrides matching `#djwake` and `#djsleep`; sleep cancels pending/current DJ commentary, and the saved schedule is unchanged. Blank paths mean automatic setup. Missing configured paths are skipped in favor of working paths or the automatic install; existing choices are preserved. Downloads use disk space and network bandwidth.

The console `#` prompt accepts named commands in addition to `#dj` and `#djforce`. `#djwake`/`#wakedj` wake the DJs for the session; `#djsleep`, `#sleepdj`, `#sleeping`, `#bed`, `#bedtime`, `#sleepy`, and `#sleep` put them to sleep. `#help` opens the normal key overlay, while `#commands` or the shorter `#?` gives a command-list reminder; the complete command table is in [PAFPlayer_hash_commands.md](PAFPlayer_hash_commands.md). `#volume` enters the same direct volume editor as the `V` key. `#quit` exits immediately; transport, shuffle/repeat, speed, playlist, warning, URL, visualizer, karaoke, artwork, and lyric-window aliases are also available.


The AI DJ tab exposes the editable dialogue prompt. Select an example to inject it; Restore previous / current prompt returns to the text from before choosing a preset. Save prompt settings to persist your selection, and use Save as new prompt to add a named preset. Random picks from current, previous, built-in and saved prompt texts for each conversation. The placeholders `{speakers}`, `{seconds}`, `{women}`, and `{men}` are replaced from the DJ settings. Track history contains artists and titles, not lyrics. The DJ marks newly played tracks separately and includes up to three recent DJ conversations to discourage repetition; this context is sent to whichever text provider is selected. Recent DJ dialogue is kept in memory for the current player session. The political example has no live news feed and asks the model not to invent current events. Custom prompts must request the expected JSON format. A visible fixed instruction asks speakers not to introduce themselves or use numbered speaker labels.

The AI DJ tab includes **AI DJs go to sleep**, defaulting to **never**. Pick an hourly sleep time to reveal a wake selector, which defaults to **sunrise**, or select a fixed hourly wake time. Sunrise reveals a US ZIP field: confirm or change the default **22312** for your location during setup. Sunrise uses approximate local solar calculations; ZIP 22312 works offline. Other US ZIP codes are sent to Zippopotam.us for approximate coordinates, which are cached locally. If the ZIP lookup or sunrise is unavailable (including polar day/night), 7:00 AM is used and a warning is shown. Times use the player computer’s local time zone.

**AI DJs go to sleep when screen is locked** is available both in the DJ controls and under Windows Lock Screen; the two checkboxes immediately save and reflect the same setting. When asleep, automatic DJ jobs do not start, prepared automatic segments wait, and active automatic speech stops. `#djforce` overrides both scheduled and screen-lock sleep for that request. Music resumes if the DJ owned its pause. Unlocking or the scheduled wake time allows the next eligible segment to play.


The **Conversation model precedence** section has five ordered dropdowns: OpenAI text, OpenRouter GPT-OSS 120B (free), OpenRouter free router, Gemini (free tier only), and local Ollama. The default uses that order. Move providers between priorities or set entries to **Off**; choosing a provider already in another slot swaps their positions. PAFPlayer tries each selected provider in order and advances after a failure. OpenAI may use API credits. Gemini runs only when its free-tier confirmation is enabled. Supply `OPENROUTER_API_KEY` and `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) through `C:\BAT\private.env` or the player environment; keys are never displayed in settings or written to DJ logs. Artist/title metadata goes to whichever hosted text provider is used, and provider data policies vary. Piper remains the local speech fallback.

If OpenAI returns the specific `credit_balance_exhausted` error, Help and the bottom **Warnings** web tab show the last confirmed observation. The warning persists across restarts for the same key and clears after a successful OpenAI text request. It does not claim a balance for an untested key, or treat an ordinary rate limit as exhausted credit.


DJ dialogue and recent artist/title metadata are appended to `C:\logs\PAFPlayer\dj.log` when text is generated, including when voice synthesis later fails or the prepared speech is not played. Entries show local date and time, most recent song first, and gender-marked speaker turns. This log contains listening history and dialogue. A write failure is shown in Help and Warnings; playback continues. In contrast, DJ diagnostics are saved as separate append-only JSONL files under `%LOCALAPPDATA%\PAFPlayer\workflows\dj-logs`. Each session records scheduling decisions, provider stages and failure types, HTTP status codes, cancellation, and playback outcomes. It does not record track metadata, generated dialogue, API keys, error bodies, or provider response text. The `?` screen shows the number of qualifying tracks while waiting, and shows progress for automatic as well as forced requests. When Help is open, prepared commentary waits until Help closes before it claims the music pause. Resuming a manual pause preserves a ready automatic segment. Help warns if the DJ diagnostic log could not be opened.

During playback, `#dj` toggles automatic commentary; `#djforce` requests it now after at least three seconds of the current track. Open `?` or F1 to see DJ status and generated dialogue below the track diagnostics and above the shortcut list. The text appears as soon as it is written, even if voice synthesis fails. Long dialogue uses Help's PgUp/PgDn pages. Help updates while open, including when playback is paused. A failed request retains the last successfully generated text; the status identifies the current failure.


The feature is off by default. Open the web configurator’s **AI DJ** tab to enable it and configure recent-track history (default 10), frequency (2 qualifying tracks), approximate length (90 seconds), and speaker counts (one woman and one man by default; previously saved choices are preserved). Changing either gender count balances the other; increasing the total adds women unless you change the counts. Gender is a requested cast, not a guaranteed characteristic of the provider’s voices. Piper uses configured voice models when provided; otherwise it automatically installs its default voices, including a second voice for the default cast. If the second voice cannot be downloaded, it falls back to one voice and reports a warning.

PAFPlayer prepares a conversation on a background worker from the artist and title of tracks actually heard. It asks the provider to focus on newly played tracks and a fresh angle; near-identical recent scripts are rejected and another provider may be tried. It prefetches from the history available at preparation time, so a prepared segment may not include a track completed while it was being generated. Automatic commentary waits for a track boundary: if it becomes ready during a song, it plays at the beginning of the next eligible track. `#djforce` is an immediate interruption. It pauses music for commentary and resumes only a pause it owns. Pausing, stopping, seeking, or changing tracks cancels the active interruption. A forced request while music is already paused leaves it paused. A forced request needs a played track: the current track becomes eligible after at least three seconds of playback. A forced request joins an existing job; its HUD message reports stages rather than a percentage. Automatic retries stop after a provider failure until settings change or a new force request is made.

OpenAI Responses supplies text and OpenAI Realtime supplies speech by default, using a valid `OPENAI_API_KEY` from `C:\BAT\private.env` when present, otherwise from the player’s environment. The private-file key takes precedence so a stale inherited environment value does not override it. Artist and title information are sent to OpenAI when cloud providers are selected; voice audio is AI-generated. Requests may incur API charges. The key is not entered into or displayed by the web settings. OpenAI speech requires the optional `websocket-client` Python package in the player’s interpreter. The documented Realtime voice presets are selectable in order; they are distinct when enough presets are provided. Accent is an instruction, not a guaranteed voice characteristic.

The configured order determines whether Ollama is tried after hosted text fails. If selected without a model name, PAFPlayer chooses the smallest model in Ollama’s visible catalog. Local model loading and generation can take minutes; the background request allows up to ten minutes. Ollama supplies text only. If cloud speech fails, the DJ automatically sets up Piper and a default local voice when needed. Setup downloads Piper and dependencies plus the 63.2 MB voice model into the configured **Model storage folder** under `Piper`. It runs in the background and verifies a real speech file before marking the install ready. Existing configured executable and voice paths are retained. Piper model order controls speaker voices; models repeat when fewer are supplied than speakers. The web section shows whether the executable and configured voice model files are found; detection does not prove they work.

You can still follow the [Piper installation and voice-download guide](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md) and provide executable and ONNX paths in the web settings. Model licences and accents vary; consult the chosen model’s card. An automatically installed default voice is reused for speakers without configured local voices. A running Ollama server with at least one downloaded model is separately required for local text. Setup failures appear in Help without stopping the music; retry with `#djforce` after correcting the cause. Incomplete setup folders are retained and are not reused.

Generated commentary WAVs are retained in uniquely named `PAFPlayer commentary` folders under the system temporary directory; they are not silently deleted. Speech currently uses FFplay’s default output device, which can differ from the configured music output. Provider and synthesis failures are shown without stopping music. On the test machine, a local Ollama model generated dialogue in about 79 seconds after an earlier request timed out; a subsequent test using automatic model selection took 110 seconds. The newer OpenAI service key authenticated, but an OpenAI text request returned HTTP 429 `credit_balance_exhausted`; OpenAI speech remains unverified. Live free-tier OpenRouter and Gemini dialogue plus Piper speech passed with synthetic track metadata. A live local Ollama-to-Piper test generated six speech files in about 54 seconds, and a muted FFplay check succeeded.

## Start and configure

- [What PAFPlayer is](../PAFPlayer.md)
- [Single-file installation, folder layout, and readiness checks](distribution-layout.md)
- [First-install survey rehearsal](install-survey.md)
- [Private FFmpeg setup](ffmpeg-setup.md)
- [Web configuration](web-config-playback.md)

## Playback and display

- [Playback controls and global shortcuts](playback-controls.md)
- [Playlist editing, Delete/undo, resume, and shuffle](playlist-controls.md)
- [Ways to queue files and folders; music library search](music-library-and-enqueue.md#ways-to-queue-files-in-the-active-playlist)
- [Artwork window controls, karaoke sizing, and shortcuts](window-shortcuts.md#v645-resize-cursors-and-focus-only-maximize)
- [Floating Lyrics](floating-lyrics.md)
- [Web visualizer, karaoke, and progress bar](#web-visualizer-karaoke-and-progress-bar)
- [Console rendering](console-rendering-v482.md)
- [Large-playlist transitions](large-playlist-transitions.md)

## Windows and household integrations

- [MilkDrop karaoke integration](#milkdrop-karaoke-integration)
- [Windows tray and remote tray-only controls](windows-tray.md)
- [Native tag viewer and tray popup](windows-tray.md#native-tag-viewer)
- [Windows lock-screen status and media panel](windows-lock-screen.md)
- [Visual screensaver](visual-screensaver.md)
- [Discord profile integration](discord-integration.md)
- [MonkeyMote remote control](monkeymote.md)
- [Remote-control API](remote-control-api.md)
- [Remote Floating Lyrics](remote-floating-lyrics-v574.md)
- [Steam-aware visualizer and artwork](steam.md)
- [Last.fm configuration](web-config-playback.md#v572-lastfm-tab)

## History and diagnostics

- [Current V645 release notes](../releases/PAFPlayer_v645_artwork_window_controls_release_notes.md)
- [Complete release history](PAFPlayer_changelog.md)
- [Open work](PAFPlayer_TODO.md)
- [Performance measurements](performance-v519.md)
- [V580 remote tray verification](PAFPlayer_v580_remote_tray_and_steam_manual.md)

Historical versioned manuals, measurements, and release artifacts remain in
`docs/` and `releases/`. Some older releases never had standalone notes; their
feature history is recorded in the changelog.

## Web visualizer, karaoke, and progress bar

The web visualizer has a **Web visualizer** checkbox in its toolbar. Turning it
off hides the canvas and stops its frames while leaving the player controls and
configuration available. Double-clicking the canvas toggles the same saved
setting. Opening the page only reads artwork-coloring and autoslide settings;
it sends changes to PAFPlayer when you change a control.

### Lyric size and panel height

**Auto-Expand Lyric Size** fits each current lyric to the web lyric panel.
Short lines grow, and long or wrapped lines shrink. Drag the handle below the
lyric panel to give it more or less height. The saved manual height takes
priority when you drag it smaller, and the font is refitted as the panel
changes size. The fitter checks rendered characters as well as the element's
scroll dimensions, so large glyphs stay inside the panel even when they
extend beyond their CSS line boxes. Long words can wrap. This web setting
does not change console or floating lyric font sizes.

### Seeking and lyric titles

Clicking the web progress bar moves its displayed position immediately. The
display reconciles with the player once the seek takes effect; audible seek
time can still vary with decoder startup or a busy player loop. Hovering over
the bar previews the lyric at that position. If there is no current lyric, a
recent line appears half faded for up to five seconds.

Timed lyrics stop occupying the console and taskbar title after the existing
15-second maximum, including when the next cue is much later or a sidecar
provides a long end time. The browser lyric title timeline uses the same
cutoff.

### Web configuration controls

The **Experimental** section includes **Idle artwork dance timeout** and
**Window-dance range**. The timeout is the number of seconds without Windows
keyboard or mouse input before artwork starts its idle dance; `0` disables
automatic activation. The range is a percentage of the artwork window's
current monitor, from `0%` (stationary) through `50%`. Changes are saved for
later runs, apply to the current artwork window immediately, and remain
clamped inside one monitor.

Enable **Dance to music** beneath those controls to drive both the main artwork
and related-art gallery windows from the same timestamped beat pulse used by
progress-bar coloration. Quiet passages pause movement; stronger pulses move
the windows farther per animation frame. The selected progress-bar beat
detector and timing correction remain the single analysis source—this option
does not run another FFT or decoder. Dance range and monitor-edge protection
still apply. The checkbox is off by default while the behavior is experimental.

When a missing, empty, or unreadable track reaches the same error-delivery path
used by the Wilhelm scream, a **⚠** badge appears beside the web song title.
Its tooltip says **Click for errors**. Clicking it opens a newest-first,
auto-refreshing error page containing the filename, reason, recovery outcome,
path, and time. The list is bounded to 250 entries, exists only in memory, and
is cleared when that PAFPlayer process exits.

The **Console Visualizer** section has a **Maximum console visualizer FPS**
number field. Enter a whole number from 1 through 120 and leave the field or
press Enter to save it. The factory setting is **60 FPS**. The console renderer
uses this as a ceiling immediately and remembers it for later runs; its
adaptive frame governor or Steam game load reduction may run it slower. This
field does not set the browser visualizer's frame rate or change audio timing.

The **Silence / overlap between tracks** control has an editable seconds box
beside its slider. Enter a value from -5 to +5 seconds. Positive values add
silence. Negative values are saved as overlap requests, but the current
renderer does not yet mix adjacent tracks. The configuration tabs follow the
page's section order as you scroll.

**Beat visual timing correction** has an editable millisecond box beside its
slider. The slider snaps to `0` within ±15 ms; the box accepts whole values
from -250 through +500 ms. Its factory value is `0 ms`. Beat energy uses the
same timestamp source as lyrics, the spectrum, and progress. Live spectrum
data is a fallback until the matching timestamped analyzer sample arrives.

The visualizer header has no extra “Live spectrum” caption. The output status
chip uses **Out:** for sample rate, bit depth, and optional source bitrate.

The AI DJ sends available local lyrics and track metadata to the selected text provider. Its prompt forbids invented personal experiences. Model comparison displays progress and playable samples in its window. `--install-wav-context-menu` adds a per-user WAV queue action.

During DJ commentary, available speech text appears in karaoke. Pause, play, seek, and previous/next operate on the DJ audio while it is active; the underlying song remains paused. Spectrum analysis uses the DJ audio. Conditions that remain active are reminded after ten songs.

During DJ commentary the external artwork window displays a collage of the discussed tracks’ available primary artwork; missing covers receive placeholders. Song artwork is restored afterward.

Run `PAFPlayer.py --models` and choose **Text models…** to compare free hosted GPT-OSS 120B and other text providers using the same editable prompt and example track data. The optional Ollama download is approximately 65 GB and needs substantial memory; it runs only when selected. To use that local model for the DJ, select Ollama in AI DJ configuration and set the Ollama model to `gpt-oss:120b`. Auto mode tries free hosted GPT-OSS before the free router, then the remaining configured providers. Free hosted availability can change. Gemini may charge unless project billing is disabled.

The model manager opens in a separate process and returns to the command prompt, where progress messages continue. The text-model window sizes itself for display scaling and shows local GPT-OSS download percentage, transfer rate, and ETA without terminal control codes.

`--no-ai` or `--noai` disables AI DJ generation and model setup for the process without changing saved settings. Piper synthesis uses a detached, hidden process. DJ conversations are instructed not to announce an unknown upcoming song. The DJ visualizer uses its own speech clock. Auto-mode console artwork remains available while paused unless competing playback is detected. Ctrl+O is available in the playlist window. A bare playlist supplied to an existing instance asks whether to replace or queue; `--playlist` replaces, `--queue` / `--enqueue` / `--en` queue next, and `--queue-at-end` / `--enqueue-at-end` queue at the end.

AI DJ settings save automatically; Load / save DJ profiles manages only DJ settings, with Factory Defaults and Developer’s Choice when the DCC contains DJ settings. Saving DJ settings to DCC is available on the designated developer computer. Ctrl+mousewheel changes the playlist window font size.

In the playlist window, right-click the column header to choose number, song, length, last played, year, album, folder, or genre. Right-click one selected track or press Alt+3 to edit its tags. Editing creates and verifies a uniquely named sibling backup before writing metadata. Ctrl+mousewheel changes playlist font size.

AI DJ settings include a **Model storage folder** field. The existing stores are already on `T:\\models`: PAFPlayer voice models and Ollama use verified junctions there. If you choose a different folder, use the `--models` window’s **Move models** action so files are copied, verified, and re-linked before future use.

The `--models` window can move model storage to a chosen empty directory, defaulting to `T:\models` when T: exists. It copies and verifies files before switching original paths to Windows junctions. Original directories are retained as sibling backups, so their space is not automatically reclaimed. Ollama uses a shared `Ollama` store under the destination; Piper uses `Piper`, and other voice model folders are at the destination root. Do not start downloads or model operations during the move.

A previously relocated unified model store can be moved again to a new empty destination; shared Piper and Ollama directories are copied only once. The model window reports byte progress.

## Tag-editor runtime support

Audio metadata reading/writing, embedded cover art, ReplayGain fallback, MP3
frame duration reconciliation, raw ID3v2 inspection, and embedded V32 lyrics
use TagLib 2.3.2 (`runtime/support/taglib/tag_c.dll`) loaded dynamically via
`ctypes` (`src/PAFPlayer_taglib.py`) instead of GPL Mutagen. The DLL is built
reproducibly from pinned sources by `tools/build_taglib_dll.py` (statically
linking TagLib core under MPL-1.1 and zlib 1.4 with `/MT`), and the runtime
builder verifies it before publishing a build. Readiness checks report TagLib
as required. Select one song and press Alt+3 or right-click → Edit tags. This
works offline and downloads nothing when opening the editor. See
`THIRD-PARTY-NOTICES.md` for full TagLib and third-party license notices.

## Download storage and legacy helper cleanup

Disposable playback caches live under `%TEMP%\PAFPlayer\runtime-cache\<installation-id>`.
The first playback with V781 looks for `runtime/cache` beside the active player
and moves its contents automatically. If a cache already exists at the new
location, migration preserves both copies of any file with a conflicting name.
Windows can clear these cached files as part of temp cleanup. PAFPlayer
regenerates them as needed.

Automatic application-support downloads now live under `PAFPlayer/runtime/`:
Claire helpers in `runtime/clairecjs_utils/`, FFmpeg in `runtime/support/ffmpeg/`,
lock-screen installation payloads in `runtime/downloads/LockScreenInstaller/`,
and model downloads by default in `runtime/models/`. A model directory explicitly
chosen in configuration and explicit media Save As destinations retain that
choice. Existing FFmpeg and metadata caches remain readable for compatibility;
new support files are never downloaded beside `PAFPlayer.py`. The runtime builder
keeps its Python installer cache inside the staged runtime as well.

At startup PAFPlayer moves root `claire_*.py` files into
`runtime/clairecjs_utils/`. If a name already exists, both copies are preserved;
the legacy copy goes under `runtime/clairecjs_utils/legacy/` with numbered
collision suffixes as needed. The runtime helper folder is in the import lookup.

## Native lock-screen publisher V532

V780 bundles signed companion V532. The publisher advances the counter from a
recent fractional position while a loopback request is in flight. Pause, seek,
speed, and track changes replace that sample on the next successful read. The
publisher uses a single current Windows tile and renews the badge on a glyph
change or after 30 seconds. Each badge update is followed by the current text.

Install the companion from the Windows Lock Screen section or run
`pafplayer --install-lockscreen`. Restart the main player with `pafplayer resume`
and restart tray-only clients on the other computers to load their updated
clock feeds. The package keeps the same Windows app identity. If the slot needs
to be selected again, choose **PAFPlayer Lock Screen V532** in Windows Lock
screen settings. Windows controls the visible paint cadence.

## Inline interruption and startup status

Ctrl+C and Ctrl+Break in `--simple` (or `--light`) stop playback without homing or
clearing the screen, resetting the cursor color, or replacing the inline display
with a full-screen reset. The cursor and current text rendition are restored for
the shell. Simple-mode interruption unwinds through cleanup, releases its audio
focus leases, and resumes a main player that the preview had paused. A main
player that was already paused stays paused.

Startup status rows share a colon column directly after the web-server port
label (for example `666:`). MonkeyMote and playlist-resume rows use that same
column. Resume output has three rows: Resuming playlist, Resuming song, and
Resuming at. Only the playlist and song filenames are italicized.

## Global pause keys and simple previews

While another PAFPlayer is running in the same Windows session, `--simple` and
`--light` previews ignore Win+C, Pause/Break and Media Play/Pause. This includes
older players, explicit instances and tray-only clients using PAFPlayer.py.
If the preview is the only player, it can respond to those keys. The process
check runs when the key is pressed, so starting or stopping another player during
a preview changes the decision on the next press. Space in the focused preview
remains available. Other playback instances keep their existing hotkey behavior.

## Speed multiplier entry

Press X, type any positive finite multiplier and press Enter: `x1.37` then Enter
sets exactly 1.37×, and `x0.75` sets 0.75×. Values are not restricted to the web
selector's presets or rounded to them. Decimal and scientific notation and an
optional `x`/`×` suffix are accepted. Zero, negative values, NaN and infinity are
rejected. Backspace edits, `=` resets to 1× and Esc cancels.

Custom speed follows playback, pause/resume, seeking and subsequent tracks in the
same session. A fresh process starts at 1×. Selecting a dropdown preset replaces
the custom multiplier; speed-up/down keys move to the next preset in that direction.
X opens the playback-speed multiplier menu. Ctrl+C and Alt+F4 stop playback; Ctrl+W is ignored.

## Seeking and local HTTP diagnostics

Seeking may close the decoder's previous RAM-audio HTTP connection. Disconnects
during request parsing, header writes, streaming or final flushing no longer
print socketserver tracebacks over the inline console. Expected disconnects go
to `trace.log` as `memory-audio.client-disconnected`; unexpected request failures
keep their traceback in the PAFPlayer error log. Seeking and byte-range reads
continue normally after a failed request.

## Normal-height output after playback

When playback completes, is stopped or is interrupted, subsequent stdout/stderr
text and console output reset each row with `BIG_OFF` (`ESC # 5`). This includes
wrapped completion status, blank lines, errors, cleanup messages and the next
prompt row. The guard remains active until another track starts; active karaoke
can then use double-height lines again. Simple mode keeps its existing screen
content and does not clear the screen to reset row sizes.


### V755: preview audio focus and console space

`--simple` pauses the main player and other simple previews immediately before starting its first decoder. A local authenticated loopback listener coordinates players even when their web servers are disabled. Closing a preview releases its pause requests; players that were already paused stay paused. Nested previews resume the preceding preview first and keep the main player paused until all preview requests have ended. If you explicitly press Space or Play on the paused main player, it asks active `--simple` previews to pause and release their leases, keeping the rest of the preview chain paused so the main track can resume. Crash recovery expires abandoned requests after approximately 12 seconds. Restart running players once to enable this coordination. The console visualizer now reserves one bottom safety row instead of two.


### V756: exact speed confirmation and minor credit warnings

The X menu labels the active speed as Playing and the typed value as Pending until Enter. Applying or resetting a speed clears the menu and redraws the HUD with the actual custom multiplier, including while paused. The decoder retains the precise multiplier.

Past OpenAI credit exhaustion stays in Web Warnings and DJ diagnostics as a minor issue. It appears in the HUD/help warning list only when DJs are enabled, OpenAI participates in the configured text/speech chain, and the latest generation has failed without a ready fallback result. This decision uses cached job state and makes no network requests on the playback thread.


### V757: idle artwork frame pacing

The idle artwork dance targets 60 frames per second using monotonic deadlines. Callback work no longer adds a full delay to every frame, and missed frames are skipped rather than replayed in bursts. Position-only dance Configure events reuse the existing artwork instead of resampling the image and scheduling border/title updates. Monitor geometry comes from the existing display watcher. Motion speed and monitor-safe bounds remain time based.

Every ten seconds while dancing, diagnostic tracing records `art.idle.pacing`: actual FPS, longest callback gap, longest callback duration, and extra-window count. These measurements help distinguish UI stalls from compositor/display issues. Restart the player to load this change; real visual smoothness still needs comparison on the affected display.


### V758: simple-preview startup recovery

`--simple` checks registered peer process liveness before connecting, archives registrations for exited processes under `workflows/playback-peers/retired/`, and traces focus startup, skipped dead peers, pause acknowledgements and readiness. This prevents accumulated crash leftovers from adding seconds of refused connections per old preview. A fresh preview starts unpaused and does not overwrite the main player's saved pause setting.

The newest preview takes priority over older preview startups. Older previews acknowledge their silent pre-decoder state and wait for the newer preview to finish, rather than both startup threads waiting for pause commands neither can consume. Existing pause leases continue to preserve the main player's original state.


### V759: preserve paused/stopped players during previews

A player that was already paused or stopped stays that way when a simple preview starts and exits. Preview-owned transport is resolved on the audio thread against current leases, so a pending restore cannot restart a player after another preview has taken over. Explicit Pause/Stop revokes preview restore ownership. Automatic external-media resume and stale Play commands are held while a preview lease is active. Diagnostic events record lease ownership and approved/blocked restoration without authentication data.

Restart the main player once as well as previews to load the receiver-side guards. Only players that a preview actually paused are eligible for automatic restoration.


### V760: Ctrl+C cleanup below the stop message

After printing `Playback stopped.`, the Ctrl+C handler emits ANSI erase-to-end-of-screen (`ESC[J`) before its newline and flushes the output. This clears leftover karaoke/progress content below the message while preserving text above it and the existing simple-mode terminal behavior.


### V761: faster preview startup

Metadata and edge-silence analysis survive process restarts in the runtime cache's `track-analysis` directory, keyed by the audio file identity, size, timestamps, analysis parameters and tool version. Unchanged preview files can reuse analysis while changes invalidate it. Failed scans are not persisted.

Isolated audio workers reuse compiled player code in the runtime cache's `worker-code` directory, keyed by source contents and Python bytecode version. Workers retain the real script path, isolated process and normal command/status protocol. Missing or unreadable caches fall back to source startup. The cache builds new entries only. Cold first-use analysis still takes time.


### V764: keep one visible gap after circled lyric numbers

Windows Terminal receives one safety cell after each contiguous run of ❶–❿ substitutions. Double-height rendering consumes that compatibility cell, while the lyric's own separator remains visible as one gap. A run such as ❶❽ is padded only after its final digit. The separate pen-glyph workaround remains.


### V762: pause peers only when preview audio is ready

Simple previews register for coordination during setup but leave the other players playing. The buffered audio renderer loads and primes silently first; only then does the preview acquire pause acknowledgements and release its prepared output. If preparation fails, the fallback pauses peers immediately before launching FFplay. Failed silent preparation never acquires focus. Existing focus ownership and previously paused-player protections remain in effect.

## VLC movie subtitles on the Waveshare

PAFPlayer can follow VLC 3 on the same PC and show dialogue on the Waveshare. Start VLC with its HTTP interface bound to the loopback address. Use the same password in VLC and in the environment of the PAFPlayer process. Example PowerShell commands:

```powershell
$env:PAFPLAYER_VLC_HTTP_PASSWORD = Read-Host 'VLC local HTTP password'
& 'C:\Program Files\VideoLAN\VLC\vlc.exe' --extraintf=http --http-host=127.0.0.1 --http-port=8080 "--http-password=$env:PAFPLAYER_VLC_HTTP_PASSWORD"
```

Close a previously running VLC instance before starting it this way. Start PAFPlayer V826 from the same PowerShell session so it inherits the password. Set `PAFPLAYER_VLC_HTTP_PORT` if VLC uses a port other than 8080. PAFPlayer connects to VLC only at `127.0.0.1`. Waveshare firmware v1.0.17 can use the subtitle feed with its existing Wi-Fi and PAFPlayer address.

Next to a local movie, name the external subtitle file after the movie, for example `Movie.srt` beside `Movie.mkv`. Without a usable sidecar, PAFPlayer uses the default embedded text track or the first supported text track if there is no default. Embedded extraction requires FFmpeg and FFprobe. To choose a different translation, supply its text as the matching sidecar. The display follows VLC's clock, pause, seek, speed and subtitle delay. When VLC stops, the Waveshare returns to PAFPlayer lyrics. Timing is approximate around seek operations. Bitmap subtitles, burned-in captions and remote streams are outside this mode.

While VLC plays, PAFPlayer also tries to show a new video still on the Waveshare about every five seconds. FFmpeg reads the video at VLC's current position. It uses the image pixels from the local file, so VLC menus and on-screen overlays stay on the PC. Subtitle text continues to use its own timing. The Waveshare holds its frame while VLC is paused, updates after a seek, and returns to music artwork when VLC stops. Local videos without supported subtitles can still show the video still and movie title.

With V826 and Waveshare firmware v1.0.20, movie captions clear normally between cues. The large movie label appears after ten seconds without dialogue. Video fades that are almost entirely black keep the last usable still. A one-pixel magenta line along the bottom shows playback position. The Waveshare preloads the next queued or sequential track's cover when available, and uses it only if that track actually plays.

Waveshare firmware v1.0.23 displays a local AM/PM clock using the PC time supplied by PAFPlayer V827. The clock works while music or VLC playback is paused and continues through brief Wi-Fi interruptions after its first sync.

### YouTube pictures on the Waveshare

When the Waveshare requests its display feed, PAFPlayer can show a screenshot of the foreground YouTube browser window about every five seconds. Chrome, Edge, Firefox, Brave, Vivaldi and Opera are recognized on Windows. The window title must identify a YouTube page. The capture includes visible browser controls and page content, so fullscreen video gives the cleanest picture. When the browser loses focus, the last usable picture is retained while the same browser window and title remain open. Fresh screenshots resume when that window returns to the foreground. Background tabs are not followed. Nearly black captures are discarded, and a waiting screen appears until a usable image is available. This title-based detection can also match a YouTube page that is not playing a video.

VLC's local video feed takes precedence. When the foreground window no longer qualifies, the display returns to PAFPlayer music artwork. Screen capture requires Pillow and a Windows desktop session. Screenshots are sent to the Waveshare over the existing PAFPlayer web connection. Avoid displaying sensitive information in the browser while using this feature.


### Waveshare startup recovery and display-requested updates (V843)

If a display's swarm leader stops answering four status polls in a row, the display temporarily ignores that peer and tries its configured PAFPlayer PC on port 666. It continues normal LAN discovery and retries the ignored peer after 30 seconds. On the display, open **Settings** and tap **Ask PAFPlayer to update**. PAFPlayer verifies the requesting display's private LAN address, then asks its existing fleet service to install the current app-only firmware image on that display. The screen confirms that the request was queued; the display reboots if the checked firmware transfer succeeds. The PC fleet service must be able to reach the display on port 36661 and serve firmware on port 36662 or 36663.

### Waveshare fleet controls (V833)

In web configuration, open **Waveshare Frame Integration → Manage screens** on the player PC. Each discovered screen has **Reboot** and **Force code update** buttons. Confirm the selected screen action. Firmware v1.0.36 or later is required. Current-song, next-song and last-touched leadership continue independently. Management runs on port 36662; keep the chosen app-only image in `integrations/waveshare-7b/releases`. An older player can keep playing while the standalone service described in [V833 release notes](../releases/PAFPlayer_v833_waveshare_fleet_controls.md) runs alongside it.


### MilkDrop karaoke integration

PAFPlayer's MilkDrop karaoke integration puts the current track's lyrics in
MilkDrop 3's local lyrics cache so MilkDrop can display them in time with
playback. It works through the Windows Media publisher; enable that publisher
and the MilkDrop lyric-export setting in Web Config → Integrations → MilkDrop
3. Existing cache files are preserved.

For a matching local LRC sidecar, PAFPlayer copies that file first. If there is
no LRC, it exports the lyrics already loaded by PAFPlayer, including SRT
sidecars and embedded lyrics, as LRC. Plain embedded lyrics have no timestamps,
so PAFPlayer estimates timing from the text. Use the **Song only** Windows
Media title format for clean MilkDrop lyrics lookup.


### MilkDrop SRT and embedded lyrics (V835)

MilkDrop uses an existing .lrc first. Otherwise PAFPlayer exports its loaded lyrics, including SRT sidecars and embedded lyrics, as LRC. Plain embedded lyrics use estimated timing. Existing cache entries are preserved.


### Waveshare controls and timing (V837)

Open **Waveshare Frame** from the main configuration tabs. Its panel expands inline; the ↗ link opens the screen fleet separately. Find screens first, then enter an IP if needed. Each card names whether the display is connected and is leader, follower, or waiting. It shows installed firmware, available update target, explicit from/to version, restart reason, and screenshot controls.

Use **Lyric display advance** to schedule lyric updates early. The saved last-test summary shows the selected advance and the measured full-screen refresh latency separately; it also shows the actual post-compensation refresh offset. Measurements come from completion of an LVGL refresh, including its artwork repaint, and are tied to a versioned hardware report.

Artist and song title animation each have 40 waveform choices. Speed and depth sliders appear when relevant, and some waveforms add a named shape control. #robot, #stackchan, #chan and #sc open the installed StackChan PC face, without enabling its physical robot mode. YouTube progress uses the matching browser Windows media timeline when that timeline is available.


The playlist editor clears Windows taskbar attention when opened automatically at startup (V838).


### Desktop Background

On the player PC, open **Web Config → Desktop Background**. On a computer running a separate tray client, open **Tray Options → Desktop Background settings**. Enable **Use album artwork as wallpaper**, then choose **Apply**. The feature refreshes when the artwork or monitor layout changes.

The primary monitor gets the first available artwork. Other monitors follow in left-to-right order, using your selected art priorities. The defaults are cover, back, disc, and inlay, followed by other artwork. Fit to screen shows the full main picture at 1×, with smaller related images in the gaps and edge extension behind them. Brightness, saturation, and opacity start at 100%. Stretch to width and height preserve the image proportions and may crop it. To show different parts of the same image, select **Same main artwork** and **Spread across monitors showing the same art**. The logarithmic scaling slider runs from 0.001× to 10× and snaps to 1×. Choose edge extension, mirror, blur, or black, and use the tiling controls to select which artwork fills gaps. Web Config supports named layout profiles.

When playback or the tray ends, a remote connection drops, or you disable the feature, PAFPlayer restores the prior wallpaper on each monitor it still owns. It keeps a restore record for temporarily disconnected monitors and preserves wallpaper images you selected yourself.


### Windows media session (V840)

Fix Windows media publishing with PyWinRT by awaiting the session manager inside a Python coroutine. This prevents repeated publication failures and lets Windows apps receive the playing track.


### Integrations (V841)

Web Config now groups MilkDrop 3, Windows media, Lock Screen, Screensaver, Windows tray, Desktop Background, Discord, Matter, Last.fm, MonkeyMote, Steam and Waveshare Frame under Integrations. The MilkDrop tab controls copying local lyrics to its cache and reports Windows media status. Existing settings are retained; MilkDrop export defaults on for existing installations.
