"""Bundle the fleet controls and create V833 without restarting playback."""
from pathlib import Path
from datetime import datetime
import ast
import hashlib
import runpy
import shutil

ROOT = Path(__file__).resolve().parents[1]
write = runpy.run_path(str(ROOT/'tools/prepare_waveshare_fleet.py'))['write']
player = ROOT/'PAFPlayer.py'
source = player.read_text(encoding='utf-8-sig')
assert "PROGRAM_VERSION = 'V832'" in source
source = source.replace("PROGRAM_VERSION = 'V832'", "PROGRAM_VERSION = 'V833'")
source = source.replace("PROGRAM_RELEASE_LABEL = 'V832'", "PROGRAM_RELEASE_LABEL = 'V833'")
source = source.replace("2026-12-21-v832-srt-editor-refresh-test-alignment", "2026-12-27-v833-waveshare-fleet-controls")
marker = 'class _PAFBundledFeatures('
assert source.count(marker) == 1
module = (ROOT/'src/PAFPlayer_waveshare_fleet.py').read_text(encoding='utf-8')
source = source.replace(marker, "_PAF_BUNDLED_SOURCES['PAFPlayer_waveshare_fleet'] = " + repr(module) + '\n\n'+marker)
title = '  <h3>Waveshare Frame Integration</h3>'
assert source.count(title) == 1
source = source.replace(title, title+'\n  <p><a href="/screens" target="_blank" rel="noopener">Manage screens: reboot or force firmware update</a></p>')
route = '                if path == "/api/waveshare-options":'
assert source.count(route) == 2
source = source.replace(route, '''                if path == "/screens":
                    if not self._client_is_local():
                        self._json(403, {"error": "Open screen management on the PAFPlayer PC"}); return
                    from PAFPlayer_waveshare_fleet import ensure_server
                    try:
                        location = ensure_server(Path(__file__).resolve().parent)
                    except (OSError, ValueError) as exc:
                        self._json(503, {"error": str(exc)}); return
                    self.send_response(302)
                    self.send_header("Location", location)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
'''+route, 1)
ast.parse(source)
write(player, source)
release = ROOT/'releases/PAFPlayer_v833_waveshare_fleet_controls.py'
notes = ROOT/'releases/PAFPlayer_v833_waveshare_fleet_controls.md'
for path in (release, notes):
    if path.exists(): raise FileExistsError(path)
notes.write_text('''# PAFPlayer V833 — Waveshare fleet controls

The web configuration's Waveshare section links to screen management. Open it on the player PC to discover screens, see their firmware version and leader role, reboot one screen, or force the selected app-only firmware update. Actions require a per-session token and same-origin requests. Device command routes accept the configured PAFPlayer PC and reject browser-origin requests.

The management service listens on port 36662 and serves only the chosen app image to known fleet addresses. Screens retain their settings. Firmware v1.0.36 adds the device routes. Existing current/next payload sharing and last-touched election are retained.

For an already-running older player, run `src/PAFPlayer_waveshare_fleet.py --image integrations/waveshare-7b/releases/PAFPlayer_Waveshare_7B_v1.0.36_app.bin --version 1.0.36 --pc-ip <PC Wi-Fi IP> --screen <screen IP>` with the project's Python runtime. Open http://127.0.0.1:36662/screens. This leaves playback untouched. V833 starts the same service on demand from /screens; it selects the highest packaged firmware version.

Validation: focused fleet tests cover exact update digest forwarding, reboot payload, unknown-target rejection, local UI, token checks, cross-origin rejection and firmware download access. Live device results are recorded separately in tests/reports.
''', encoding='utf-8')
manual = ROOT/'docs/README.md'
write(manual, manual.read_text(encoding='utf-8-sig')+'\n\n### Waveshare fleet controls (V833)\n\nIn web configuration, open **Waveshare Frame Integration → Manage screens** on the player PC. Each discovered screen has **Reboot** and **Force code update** buttons. Confirm the selected screen action. Firmware v1.0.36 or later is required. Current-song, next-song and last-touched leadership continue independently. Management runs on port 36662; keep the chosen app-only image in `integrations/waveshare-7b/releases`. An older player can keep playing while the standalone service described in [V833 release notes](../releases/PAFPlayer_v833_waveshare_fleet_controls.md) runs alongside it.\n')
changelog = ROOT/'docs/PAFPlayer_changelog.md'
text = changelog.read_text(encoding='utf-8-sig')
heading = '# PAFPlayer changelog\n'
assert text.startswith(heading)
write(changelog, text.replace(heading, heading+'\n## V833 - December 27, 2026\n\n- Add per-screen reboot and forced app update controls, automatic fleet discovery and a companion service that preserves ongoing playback. [Release notes](../releases/PAFPlayer_v833_waveshare_fleet_controls.md).\n', 1))
shutil.copy2(player, release)
assert player.read_bytes() == release.read_bytes()
print('V833 release SHA256:', hashlib.sha256(release.read_bytes()).hexdigest())
