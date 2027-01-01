# V843 Waveshare recovery and update checks

- PAFPlayer syntax and embedded fleet module parity: passed.
- V843 unit tests embedded in `PAFPlayer.py`: 2 passed (requester IP validation and target/token forwarding; bundle parity and firmware route/fallback wiring).
- ESP-IDF C/C++ app sources: compiled, including `main.c`, `network.c`, `swarm.c`, and `swarm_update.c`.
- PlatformIO wrapper: blocked by its `-include` argument handling for the LVGL alignment header; generated CMake/Ninja app target compiled successfully.
- App image: generated with pinned esptool 4.11.0 and validated as firmware v1.0.61; size 1687696 bytes; SHA-256 `d710e2a2d0d816745351cfa8612fd85a404e2d005a3c69c290b66bc5c2eddf2b`.
- Live hardware: the latest retained reboot log is from 2026-12-29 and reports a successful v1.0.56 firmware-update restart. The screen at that logged IP did not answer the read-only device probe; fleet discovery currently sees no screens. Live display UI and OTA transfer remain unverified.
