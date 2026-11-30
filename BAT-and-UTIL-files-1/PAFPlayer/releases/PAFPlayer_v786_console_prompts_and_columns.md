# PAFPlayer V786

November 29, 2026

The Q menu heading pulses every half second, including in --simple previews.
Quitting replaces the reserved playback area with the Done line and erases the
remaining screen below it.

Raw SRT columns are capped at 48 terminal cells. Cue blocks stay together and
long lines wrap. Clock markers precede green start timestamps and orange end
timestamps. Microphone markers precede lyric lines. The moving color edge uses
green, and completed cues repaint when playback advances.

The commands #high, #vhigh, #hi, and #vhi enable the same Auto-set to tallest
setting as the web configuration checkbox. That setting persists and follows
terminal height changes.

Enter #restore for an interactive default-restoration prompt. Type p to see a
grey palette completion, use Tab to complete it, and press Enter to apply.
Enter also accepts the suggestion directly. Esc cancels. Direct #restore NAME
commands are supported. The choices reuse the existing defaults, granularity
confirmation, and Alt+F1 undo.

[Console controls](../docs/README.md#visualizer-commands-and-restoring-defaults)
[Hash commands](../docs/PAFPlayer_hash_commands.md)
