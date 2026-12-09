# PAFPlayer V810 — fontTools security update

December 9, 2026

Upgrade requirements-core.txt and the active bundled runtime from fontTools
4.51.0 to 4.60.2, fixing CVE-2025-66034. The upstream advisory identifies a
path-traversal/arbitrary-file-write issue in varLib.main when it processes a
malicious designspace file. PAFPlayer reads installed fonts through ttLib for
glyph coverage; it does not use that varLib CLI path.

Advisory: https://github.com/fonttools/fonttools/security/advisories/GHSA-768j-98cg-p3fv
Dependabot PR: https://github.com/ClaireCJS/clairecjs_bat/pull/2

The Windows CPython 3.12 wheel was downloaded into runtime/downloads/fonttools
and its SHA-256 checked against official PyPI metadata:
310035802392f1fe5a7cf43d76f6ff4a24c919e4c72c0352e7b8176e2584b8a0
Stage-test before activation. Preserve both old package directories and all four
CLI launchers under archive/runtime, verifying every archived file hash. Move
in the new package, metadata and launchers without uninstalling/permanently
deleting files. Update the runtime manifest's requirements/packages and record
the dependency update. Verified sibling backups preserve edited project files
and the runtime manifest. Extra staged manpage files are archived too.
See tests/reports/v810-fonttools-runtime-update.json for exact runtime paths.

Verification: fresh staged and active-runtime processes report 4.60.2. Four real
Windows direction-arrow coverage checks select Segoe UI Symbol; seven existing
floating-lyric rendering/wrapping tests pass against the new library. Repeat
verification after activation passed. Main syntax and all 42 embedded source
compilation/parity checks pass. Release/active bytes match. Existing test run
folders reviewed and retained because completion was not established; no new
run fixtures were generated. Working roots audited without backup/staging debris.

GitHub merge remains blocked: connector merge API returned 403 Resource not
accessible by integration; local gh credentials returned 401; the Chrome
profile is signed out of GitHub. The PR diff was reviewed: only the dependency
pin changes. No statuses or Actions runs were reported. No PR was merged or
GitHub setting/credential changed. A signed-in owner must merge PR #2 or restore
an authorized authenticated path before this remaining step can complete.

No C:\BAT files changed. Running playback was not restarted. Restart PAFPlayer
to ensure already-running processes load the patched dependency.
