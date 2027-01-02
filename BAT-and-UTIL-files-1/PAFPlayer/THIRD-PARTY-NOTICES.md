# PAFPlayer Third-Party Software Notices

This document records the third-party components used by or optionally integrated
with PAFPlayer, their pinned versions, licenses, and compliance notes for
commercial and non-commercial distribution.

> **Mutagen removal:** `mutagen` (GPL-2.0-or-later) has been completely removed
> from PAFPlayer (`PAFPlayer.py`, `src/PAFPlayer_playlist_window.py`,
> `requirements-core.txt`, and `tools/build_private_runtime.py`) and replaced by
> TagLib 2.x (`tag_c.dll`) loaded dynamically via Python `ctypes`.

---

## 1. Audio Metadata & Cover Art (`runtime/support/taglib/tag_c.dll`)

### TagLib 2.3.2
- **Upstream:** <https://taglib.org/> / <https://github.com/taglib/taglib>
- **Pinned archive:** `https://github.com/taglib/taglib/releases/download/v2.3.2/taglib-2.3.2.tar.gz`
- **Archive SHA-256:** `3ca2d8afaa7f1cf7f6ed10e511ebc368bfacd6dcaa3dbfa690b89e502e8963dc`
- **License election & compliance:**
  - **TagLib core (`tag.lib`):** Dual-licensed under the **Mozilla Public License 1.1 (MPL-1.1)** or **GNU Lesser General Public License 2.1 (LGPL-2.1)**. PAFPlayer **explicitly elects MPL-1.1** for the TagLib core library and builds with `-DWITH_MOD=OFF` (excluding the two tracker-module headers that carry LGPL-2.1-only notices).
  - **TagLib C bindings (`bindings/c/tag_c.cpp`, `bindings/c/tag_c.h`):** File headers carry **LGPL-2.1**. To comply cleanly with both MPL-1.1 and LGPL-2.1, `tag_c.dll` is built and distributed as an **independent, dynamically loaded DLL** accessed solely at runtime via Python `ctypes` (`src/PAFPlayer_taglib.py`). End users may freely replace `runtime/support/taglib/tag_c.dll` (or override its path via `PAFPLAYER_TAGLIB_DLL`) with their own compatible build of TagLib 2.x `tag_c.dll` — PAFPlayer degrades gracefully to stock `tag_c.h` symbols if the optional `paf_taglib_*` helpers are absent.
  - **Complete license texts shipped beside the DLL:**
    - `runtime/support/taglib/licenses/taglib-COPYING.MPL-1.1.txt`
    - `runtime/support/taglib/licenses/taglib-COPYING.LGPL-2.1.txt`
  - **Reproducible build script & PAFPlayer C++ helper source (MPL-1.1):**
    - `tools/build_taglib_dll.py`
    - `tools/taglib_ext/paf_taglib_ext.h` (MPL-1.1)
    - `tools/taglib_ext/paf_taglib_ext.cpp` (MPL-1.1)
    - `tools/taglib_ext/tag_c.def` and `tools/taglib_ext/CMakeLists.txt`
    - Copies of `paf_taglib_ext.h` and `paf_taglib_ext.cpp` are also placed in `runtime/support/taglib/licenses/`.

### zlib 1.4
- **Upstream:** <https://zlib.net/> / <https://github.com/madler/zlib>
- **Pinned archive:** `https://github.com/madler/zlib/releases/download/v1.4/zlib-1.4.tar.gz`
- **Archive SHA-256:** `02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584`
- **Usage:** Statically linked into `tag_c.dll` for compressed ID3v2 frame support.
- **License:** **zlib License** (permissive). Full text copied to `runtime/support/taglib/licenses/zlib-LICENSE.txt`.

### UTF8-CPP (`utfcpp`)
- **Upstream:** Bundled inside TagLib 2.3.2 (`3rdparty/utfcpp`).
- **License:** **Boost Software License 1.0 (BSL-1.0)**. Full text copied to `runtime/support/taglib/licenses/utfcpp-LICENSE-BSL-1.0.txt`.

---

## 2. FFmpeg / FFplay / FFprobe (External Subprocess Dependency)

- **Upstream:** <https://ffmpeg.org/>
- **Default on-demand LGPL source:** <https://github.com/BtbN/FFmpeg-Builds/releases/tag/latest> (`win64-lgpl-shared`, verified against `checksums.sha256`)
- **How PAFPlayer uses FFmpeg:**
  - PAFPlayer invokes `ffmpeg.exe`, `ffplay.exe`, and `ffprobe.exe` **strictly as separate external command-line subprocesses** (`subprocess.run` / `subprocess.Popen`). PAFPlayer does **not** link `libav*` / `libsw*` libraries into Python or native code.
  - PAFPlayer does **not** bundle FFmpeg binaries inside its distribution. When `ffmpeg.exe` or `ffplay.exe` is missing on interactive startup (or when running `PAFPlayer --setup-ffmpeg`), PAFPlayer prompts the user for consent, downloads a SHA-256-verified **LGPL-2.1+ shared** build from `BtbN/FFmpeg-Builds` into private storage (`runtime/support/ffmpeg/`), and leaves system `PATH` untouched. Users may also supply any custom HTTPS ZIP URL + SHA-256 via `PAFPlayer --setup-ffmpeg HTTPS-ZIP-URL EXPECTED-SHA256`.
- **Compliance guidance for future commercial / monetized distribution:**
  - **Self-bootstrapping on demand (current behavior):** PAFPlayer distributes no FFmpeg binaries itself and defaults to downloading a clean LGPL-2.1+ shared build only when requested by the user.
  - **If a future release bundles FFmpeg binaries directly:**
    1. **Recommended:** Bundle an **LGPL-2.1+ shared build** (compiled *without* `--enable-gpl`, `--enable-version3`, or `--enable-nonfree` — such as BtbN `win64-lgpl-shared`). Include the LGPL-2.1 license text, copyright notices, exact `ffmpeg -version` configuration flags, a link/offer to the exact corresponding FFmpeg source archive, and keep FFmpeg executables/DLLs user-replaceable.
    2. **If a GPL build is ever bundled** (such as `gyan.dev` essentials/full builds configured with `--enable-gpl --enable-version3`): Under GPLv2/GPLv3, you must accompany the FFmpeg binaries with the GPL license text **and** either distribute or provide a written offer for the **complete corresponding source code** (and build scripts) for that exact FFmpeg build and all GPL libraries compiled into it, while keeping FFmpeg strictly as a separate aggregate executable.
    3. **Never redistribute** a `--enable-nonfree` build (nonfree builds are unredistributable).

---

## 3. Private Python Runtime & Core Python Packages

Built by `tools/build_private_runtime.py` from `requirements-core.txt`:

| Component | Pinned Version | License | Notes |
| --- | --- | --- | --- |
| CPython (Windows amd64 + Tcl/Tk) | `3.12.10` | PSF-2.0 (+ Tcl/Tk BSD-like) | Full license in `runtime/LICENSE.txt` |
| `numpy` | `2.2.6` | BSD-3-Clause | Audio/DSP math |
| `Pillow` | `13.0.0` | MIT-CMU | Album art & image rendering |
| `send2trash` | `1.8.3` | BSD-3-Clause | Recycle Bin safe deletion |
| `requests` | `2.34.2` | Apache-2.0 | HTTP client |
| `charset-normalizer` | `3.5.2` | MIT | `requests` dependency |
| `idna` | `3.20` | BSD-3-Clause | `requests` dependency |
| `urllib3` | `2.8.0` | MIT | `requests` dependency |
| `certifi` | `2026.10.23` | MPL-2.0 | Mozilla CA bundle |
| `fonttools` | `4.60.2` | MIT | Glyph coverage & lyric font fallback |

### Optional Windows Python Packages (not required in `requirements-core.txt`)
- `PyAudioWPatch` (`0.2.12.9`) — **Apache-2.0** (optional WASAPI loopback capture)
- `winrt-runtime` & `winrt-Windows.*` — **MIT** (optional Windows media timeline / SMTC integration)
- `typing_extensions` — **PSF-2.0**

---

## 4. Optional Integrations

### Node.js & Matter.js (`integrations/matter/`)
- **Node.js** `22.23.5` — MIT (and bundled third-party licenses; complete `LICENSE` retained beside `node.exe` in `runtime/node/node-v22.23.5-win-x64/LICENSE`).
- **Matter.js** `0.18.1` (`@matter/*`) — **Apache-2.0**; `@noble/*` cryptography packages — **MIT**.
- Full license texts are maintained in `integrations/matter/THIRD-PARTY-NOTICES.txt`. PAFPlayer is not Matter-certified.

### Waveshare ESP32-S3-Touch-LCD-7B Firmware (`integrations/waveshare-7b/`)
- **DeskHUD board support reference** — **Apache-2.0**
- **ESP-IDF** `5.5.3` — **Apache-2.0** (with component licenses per `idf_component.yml`)
- **LVGL** `9.4.0` — **MIT**
- **`stb_image`** `2.30` — **MIT / Public Domain**
- Full attribution and commit hashes are maintained in `integrations/waveshare-7b/THIRD-PARTY-NOTICES.md`.

### Optional AI DJ / TTS Backends (Opt-In, User-Installed Subprocesses)
- **Piper (`OHF-Voice/piper1-gpl`) & `espeak-ng`:** **GPL-3.0**. PAFPlayer does **not** bundle Piper or `espeak-ng`; when opted in, PAFPlayer invokes a user-installed `piper.exe` as an external subprocess. For commercial distribution, do **not** bundle `piper1-gpl` / `espeak-ng` into the installer without complying with GPLv3 source-distribution terms for those executables.
- **Kokoro ONNX / Qwen TTS:** Opt-in external model/HTTP endpoints; subject to their respective upstream model licenses when downloaded by the user.

### First-Party `clairecjs_utils` Helpers
- Optional helpers (`claire_progressbar`, `claire_console`, `claire_lastfm`, `claire_terminal_geometry`, `claire_audio_processing`) are authored by ClaireCJS. While the public `clairecjs_bat` repository publishes them under GPLv3, as copyright holder ClaireCJS may dual-license or vendor proprietary copies separately when packaging PAFPlayer commercially, or omit them as optional extras.
