---
name: irfanview
description: >-
  Open image files or folders in IrfanView on demand, render an inline card with
  a clickable "Open in IrfanView" button, or open the IrfanView side-pane image
  browser. Use when the user runs /irfanview, asks to open or view an image in
  IrfanView, or wants an optional IrfanView launcher button for an image.
---

# IrfanView Launcher Skill

Use this skill to open images or folders in IrfanView on Windows without changing the user's system default image viewer.

## Automatic Executable Detection

The bundled `irfanview` MCP server automatically locates `i_view64.exe` / `i_view32.exe` in this order:
1. Custom path saved in the IrfanView panel settings (`config.json`)
2. `IRFANVIEW_PATH` environment variable
3. Windows Registry (`App Paths`, `HKCR\IrfanView\shell\open\command`, and `Applications\i_view*.exe` — automatically finds both installed and portable copies registered with Windows)
4. `PATH` lookup
5. Standard install locations (`%ProgramFiles%\IrfanView\`, `%ProgramFiles(x86)%\IrfanView\`, `%LOCALAPPDATA%\Programs\IrfanView\`, `C:\IrfanView\`)

## How to Handle Requests

1. **User runs `/irfanview` with an image/folder (via `@file`, path, or "the last image" / recently generated or referenced image):**
   - Call the `irfanview_card` MCP tool on the `irfanview_irfanview` MCP server:
     - Pass `path` (or `paths` for multiple images).
     - Set `launch_now: true` when the user explicitly asks to open the image right now (e.g., `/irfanview C:\path\photo.png` or *"open that image in IrfanView"*).
     - Set `launch_now: false` when showing an optional clickable **"Open in IrfanView"** button without launching immediately.
     - Set `mode`:
       - `"view"` (default) for normal viewing.
       - `"thumbs"` if the user asks for thumbnails or gives a folder path.
       - `"fullscreen"` if the user asks for fullscreen.

2. **User runs `/irfanview` with no target, or asks to browse folders / open the IrfanView panel:**
   - Call the `irfanview_panel` MCP tool on `irfanview_irfanview` (optionally passing `directory` if the user named a folder).

3. **Fallback (only if the `irfanview_irfanview` MCP server tools are unavailable):**
   - Locate `i_view64.exe` / `i_view32.exe` via `IRFANVIEW_PATH`, `Get-Command`, Windows Registry (`HKCR:\IrfanView\shell\open\command`), or `%ProgramFiles%\IrfanView\`, and launch it with `Start-Process`:
     - Normal view: `Start-Process -FilePath $iv -ArgumentList @('<absolute-path>')`
     - Thumbnails: `Start-Process -FilePath $iv -ArgumentList @('<folder-path>', '/thumbs')`
     - Fullscreen: `Start-Process -FilePath $iv -ArgumentList @('<file-path>', '/fs')`
