---
name: typora
description: >-
  Open Markdown files or folders in Typora on demand, render an inline card with
  a clickable "Open in Typora" button, or open the Typora side-pane Markdown
  browser. Use when the user runs /typora, asks to open or view a Markdown file
  in Typora, or wants an optional Typora launcher button for a .md file.
---

# Typora Launcher Skill

Use this skill to open Markdown files or folders in Typora on Windows without changing the user's system default editor.

## Automatic Executable Detection

The bundled `typora` MCP server automatically locates `Typora.exe` in this order:
1. Custom path saved in the Typora panel settings (`config.json`)
2. `TYPORA_PATH` environment variable
3. Windows Registry (`App Paths`, `Applications\Typora.exe`, and `HKCR\Typora.md\shell\open\command`)
4. `PATH` lookup
5. Standard install locations (`%LOCALAPPDATA%\Programs\Typora\Typora.exe`, `%ProgramFiles%\Typora\Typora.exe`, `%ProgramFiles(x86)%\Typora\Typora.exe`)

## How to Handle Requests

1. **User runs `/typora` with a Markdown file or folder (via `@file`, path, or "the last markdown file" / recently created or referenced `.md` file):**
   - Call the `typora_card` MCP tool on the `typora_typora` MCP server:
     - Pass `path` (or `paths` for multiple files).
     - Set `launch_now: true` when the user explicitly asks to open the file right now (e.g., `/typora C:\path\README.md` or *"open that in Typora"*).
     - Set `launch_now: false` when rendering an optional clickable **"Open in Typora"** button without auto-launching.

2. **User runs `/typora` with no target, or asks to browse folders / open the Typora panel:**
   - Call the `typora_panel` MCP tool on `typora_typora` (optionally passing `directory` if the user named a folder).

3. **Fallback (only if the `typora_typora` MCP server tools are unavailable):**
   - Locate `Typora.exe` via `TYPORA_PATH`, `Get-Command`, Windows Registry (`HKCR:\Typora.md\shell\open\command`), `%LOCALAPPDATA%\Programs\Typora\Typora.exe`, or `%ProgramFiles%\Typora\Typora.exe`, and launch it with:
     ```powershell
     Start-Process -FilePath $typora -ArgumentList @('<absolute-path>')
     ```
