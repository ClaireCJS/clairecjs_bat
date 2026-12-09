# PAFPlayer V802 — Accurate Windows media status

December 7, 2026

The optional Windows media-controls publisher is now labeled separately from
the Lock Screen companion. Its availability does not determine whether the
companion works. Import errors no longer all claim PyWinRT is not installed:
missing winrt modules are named; other failures retain their actual exception.

This release corrects the diagnosis and web wording. It does not change the
companion clock cadence. Restart PAFPlayer to load the updated publisher/UI.

Verification: four diagnostic cases passed (missing WinRT, missing PIL,
generic import failure, runtime failure); five existing media selection tests
passed. Active source and all 42 embedded modules compile; source parity passed.
Existing tests/runs directories were reviewed and left intact because their
completion/ownership is not established. No test fixtures were created by this
verification. Working roots were inspected for release debris.
