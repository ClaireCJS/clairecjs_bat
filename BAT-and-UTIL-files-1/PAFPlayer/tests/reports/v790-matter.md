# V790 Matter integration verification and file inventory

November 29, 2026

## Result

20 Matter tests passed with the real-runtime tests enabled. The final run used
`-W error::ResourceWarning` and completed without resource warnings. A further
36 existing subtitle, console, interruption, and audio-focus tests passed.
The full web page contains the Matter section; all 15 inline JavaScript blocks
passed Node syntax checks. All 42 embedded Python modules compile and match
their editable sources. Active and release runnables report V790 and match.

## What was exercised

- Real Matter.js network server startup with twelve endpoints on isolated test ports.
- Repeated momentary commands through the actual endpoint behavior, resetting to off
  without a state-sync feedback command; native Speaker level handling.
- Player-managed bridge startup, authenticated local instance handoff, dispatch
  through the real PAFPlayer action queue, duplicate ownership protection, one-time
  crash recovery, and clean child/pipe shutdown.
- Actual clean installation into a fresh folder with spaces and Unicode. The test
  began without node.exe, reused a cached official ZIP, fetched official checksums,
  extracted its private Node, and ran npm ci against the shipped lockfile. It did
  not use the system Node installation. The completed test runtime was recycled.
- Repeat installation reused the working runtime. Failed checksum/retry and
  installation cancellation were exercised. Cancellation terminates only the npm
  child launched by that installer.
- Disabled startup created no Matter directories, downloads, threads, or Node process.
- Persistent identity survived restart and relocating the installation fixture.
- Local-only HTTP pairing access and existing workflow-token authorization.
- Private per-song preferences, external-command opt-in, fixed numeric argument
  validation, and refusal to clean paths outside the application directory.
- Actual uninstall/reset recycled isolated test payloads while preserving the
  shared Node fixture. No permanent deletion fallback was used.
- The production `--matter install` and BAT install helper completed; repeating
  install reported that the runtime was already installed.

These tests invoke real Matter.js server code and behavior handlers. They do not
send commands from a commissioned Google Home device, establish a certified
product, or prove voice recognition. The main running player was left untouched.

## Privacy and Git audit

`git check-ignore -v --no-index` confirmed the `private/` rule at arbitrary depths,
including integration data and archived test data. Node and Matter runtime paths
are ignored. Bridge source, BAT helpers, manifests, command defaults, and lockfile
are not ignored. No Matter private files were already tracked.

The existing repository index contains one tracked file in a directory literally
named `private`: `.cpanm/work/1763422828.142568/Compress-Raw-Zlib-2.214/private/MakeUtil.pm`.
It is pre-existing build source. The index also lists **13 pre-existing .key files**
under `.chia.deprecated/mainnet/config/ssl/`; those may contain sensitive key material.
Their contents were not read, and they were not moved, deleted, untracked, or
removed from history. Adding ignore rules does not remove already tracked files.

All generated production Matter credentials and data reside in
`integrations/matter/data/private/`. Test installations used their own isolated
private directories. Pairing codes were captured only in memory during tests and
were not printed in reports or ordinary logs. No files under `C:\BAT` were changed.
No commit, push, publication, upload, or firewall modification was performed.

## Dependencies and measurements

- Official portable Node.js **22.23.5**, with bundled npm **10.9.9**.
- @matter/main, @matter/general, @matter/model, @matter/node, @matter/nodejs,
  @matter/protocol, and @matter/types, all **0.18.1**.
- @noble/ciphers, @noble/curves, and @noble/hashes **2.4.0**;
  @noble/post-quantum **0.7.1**.
- Node ZIP **35,630,346 bytes**, SHA-256
  `4a191082e9706866830379d577d2cc8a50c776fcd9436a8d061b063ed0d9a0e3`.
- Extracted Node **99,162,991 bytes**; active Matter dependency tree about
  **69,665,083 bytes**. npm cache and retained replacement versions are additional.
- Initial twelve-endpoint proof-of-concept RSS **138,158,080 bytes**. This is an
  observed startup sample, not a guaranteed memory ceiling.
- Host tested: **Windows 10 x64, build 19045**. Windows 11, ARM64, and real
  Google Home/Apple Home/Alexa commissioning remain unverified.

## Source and release files

Paths below are relative to `C:\codex\clairevironment\bat`.

Modified:

- `.gitignore`
- `PAFPlayer/PAFPlayer.py`
- `PAFPlayer/src/PAFPlayer_instance.py`
- `PAFPlayer/src/PAFPlayer_workflows.py`
- `PAFPlayer/src/PAFPlayer_web_workflows.py`
- `PAFPlayer/src/PAFPlayer_workflows_ui.py`
- `PAFPlayer/docs/README.md`
- `PAFPlayer/docs/PAFPlayer_changelog.md`

Created:

- `PAFPlayer/.gitignore`
- `PAFPlayer/src/PAFPlayer_matter.py`
- `PAFPlayer/src/PAFPlayer_matter_ui.py`
- `PAFPlayer/integrations/matter/bridge.js`
- `PAFPlayer/integrations/matter/package.json`
- `PAFPlayer/integrations/matter/package-lock.json`
- `PAFPlayer/integrations/matter/commands.json`
- `PAFPlayer/integrations/matter/install-matter.bat`
- `PAFPlayer/integrations/matter/start-matter.bat`
- `PAFPlayer/integrations/matter/stop-matter.bat`
- `PAFPlayer/integrations/matter/THIRD-PARTY-NOTICES.txt`
- `PAFPlayer/tools/build_matter_bundle.py`
- `PAFPlayer/tests/test_v790_matter.py`
- `PAFPlayer/tests/reports/v790-matter.md`
- `PAFPlayer/releases/PAFPlayer_v790_optional_portable_matter.py`
- `PAFPlayer/releases/PAFPlayer_v790_optional_portable_matter.md`

Generated Node/npm downloads and installed packages are beneath
`PAFPlayer/runtime/node/` and `PAFPlayer/runtime/matter/`. The installer lock is
beneath `integrations/matter/data/private/`; Matter remains disabled. Verified
replacement backups are retained in the designated backup/archive folders.
Completed test fixtures were moved to `PAFPlayer/archive/tests/runs/` before
release, including the initial installer probe script. No user media was changed.

## Remaining manual work and deviations

Follow the numbered controller procedure in the [manual](../../docs/README.md#matter-smart-home-integration).
The important platform limitation is Google's developer/certification requirement;
this release cannot provide ordinary uncertified consumer onboarding. Favorites
and ratings are new private PAFPlayer records rather than embedded tag edits.
Numerical pairing is displayed locally; no QR-image dependency was added.
The general command adapter supports locally allowlisted BAT/EXE/interpreter
argument lists and bounded numeric substitution, not arbitrary spoken text.
