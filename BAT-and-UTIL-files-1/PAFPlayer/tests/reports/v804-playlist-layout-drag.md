# PAFPlayer V804 — Playlist sizing and drag preview

December 8, 2026

Replace the playlist editor's fixed 660x380 geometry and sequential packing
with a grid that reserves the header, horizontal scrollbar and footer. Compute
initial width from selected columns and measured font metrics, and height from
12 list rows plus actual controls. Clamp initial size to the Windows work area;
set a minimum accommodating the controls and four rows. Font zoom recalculates
the minimum. Wide column sets can be reached with the horizontal scrollbar.

During a reorder, show a label beside the pointer with up to three track names
and the selected track count, plus a yellow insertion marker. Feedback uses
child widgets, so it does not create another native window or take keyboard
focus. Clear feedback after release, Escape or cancellation. Reject moves from
stale playlist snapshots and releases outside the list. Existing group movement
and owner-thread mutation queue remain in use.

Verification: two real-Tk tests at scaling 1.0 and 2.0 confirm initial footer
visibility, minimum-height footer visibility, group-drag text/marker, queued
reorder and cancellation on outside release. Thirteen existing playlist tests
passed (V684, V686, V689, V696). All 42 embedded modules compile and equal their
editable source. No live playback instance was restarted or modified.

Release audit: PAFPlayer, lockscreen and screensaver roots contain no backup or
staging debris. Two pre-existing run folders remain because their completion
was not established. This verification created no disposable run folders.

Restart PAFPlayer to load the updated playlist window implementation.
