# PAFPlayer V801 — Rename Repair HUD Progress

The HUD shows a compact eight-cell progress bar while neighboring playlist
files are checked after F2 rename. It reports files checked versus the total
found and shows a discovery state while the worker enumerates the folder.

The active playlist is already updated before rename handling returns. If the
neighbor repair has not finished when a song ends, playback advances and the
serialized worker continues while PAFPlayer remains running.
