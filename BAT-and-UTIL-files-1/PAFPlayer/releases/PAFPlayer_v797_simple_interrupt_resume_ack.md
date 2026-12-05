# PAFPlayer V797 — December 5, 2026

Ctrl+C and Ctrl+Break in a simple instance now request that the primary play,
including when it was initially paused. The authenticated focus endpoint waits
for the playback owner to accept Play before acknowledging cleanup. The request
has a six-second acknowledgement limit and seven-second client timeout; failure
is printed rather than hidden. Other active preview leases still prevent an
overlapping resume. Both primary and preview need V797 for this protocol.

Four focused tests passed: initially paused primary with delayed owner handling,
interrupt-close routing, normal release preserving pause, and embedded-source
parity. Syntax verification passed. Actual audible output was not exercised.
