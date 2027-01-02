# IrfanView Plugin for Google Antigravity

Open local image files and folders in **IrfanView** on demand from inside Google Antigravity—without changing your system default image viewer.

## Quick Install (Windows PowerShell — 1 Command)

Paste this into **PowerShell** (no `git` or `npm install` required—downloads only the pre-bundled plugin files into `%USERPROFILE%\.gemini\config\plugins\irfanview\`):

```powershell
$ErrorActionPreference='Stop'; $r='https://raw.githubusercontent.com/ClaireCJS/clairecjs_bat/main/BAT-and-UTIL-files-1/antigravity_plugins/plugins/irfanview'; $d="$env:USERPROFILE\.gemini\config\plugins\irfanview"; 'plugin.json','mcp_config.json','README.md','LICENSE','assets/logo.svg','rules/AGENTS.md','skills/irfanview/SKILL.md','bundle/server.mjs','bundle/app.html' | % { $p=Join-Path $d $_; $null=New-Item -ItemType Directory -Force (Split-Path $p); Invoke-WebRequest -UseBasicParsing "$r/$_" -OutFile $p }; Write-Host "Installed IrfanView plugin to $d"
```

Antigravity picks up the plugin automatically (refresh or restart the Antigravity app if the **IrfanView** entry does not appear immediately in the sidebar or side-pane `+` menu). Re-run the same command anytime to update.

## Features

- **Automatic Inline Launcher Cards (`rules/AGENTS.md` + `irfanview_card`)**: Whenever one or more local image files (`.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`, `.bmp`, `.tif`, `.tiff`, `.svg`, `.ico`, `.avif`, `.heic`, `.psd`) are mentioned, inspected, edited, or generated in chat, Antigravity renders a compact inline card with thumbnail preview, resolution/size metadata, and clickable **Open in IrfanView**, **Thumbnails**, **Fullscreen**, and **Explorer** buttons. IrfanView is never auto-launched unless you click a button or explicitly ask to open the image.
- **`/irfanview` Slash Command (`skills/irfanview/SKILL.md`)**: Type `/irfanview` with an `@file`, file/folder path, or *"the last image"* to launch IrfanView directly, or run `/irfanview` with no target to open the launcher panel.
- **IrfanView Side-Pane & Sidebar Browser (`irfanview_panel`)**: Accessible from the side pane **`+`** menu and the left sidebar as **IrfanView**. Includes a quick path launcher, folder browser with quick folders (**Pictures**, **Screenshots**, **Desktop**, **Downloads**, plus recent folders), recent image history, and a built-in executable path picker.
- **Zero-Dependency Runtime Bundle**: Ships pre-bundled in `bundle/server.mjs` and `bundle/app.html` so it runs out of the box with Node.js—no `npm install` step required.

## Requirements

- **Windows** with [IrfanView](https://www.irfanview.com/) (64-bit or 32-bit, installed or portable)
- **Node.js 20+** available as `node` on `PATH`

## Automatic IrfanView Detection

The server automatically finds `i_view64.exe` or `i_view32.exe` in this order:

1. Custom path saved via the panel's gear icon (`config.json` inside `${PLUGIN_DATA}`)
2. `IRFANVIEW_PATH` environment variable
3. Windows Registry (64-bit `App Paths` / `Applications\i_view64.exe`, `HKCR\IrfanView\shell\open\command`, then 32-bit keys)
4. `PATH` lookup
5. Standard install folders (`%ProgramFiles%\IrfanView\`, `%ProgramFiles(x86)%\IrfanView\`, `%LOCALAPPDATA%\Programs\IrfanView\`, `C:\IrfanView\`)

If you use a portable IrfanView copy that isn't registered in Windows, set its path once using the gear icon in the **IrfanView** panel (or set `IRFANVIEW_PATH`).

## Manual Install & Toggling Auto-Buttons

To install manually instead of using the one-liner, copy this plugin directory to `%USERPROFILE%\.gemini\config\plugins\irfanview\`.

To disable the automatic inline buttons without uninstalling, toggle the **IrfanView** plugin off in Antigravity's **Plugins** settings (or remove `rules/AGENTS.md` if you only want `/irfanview` and the side panel).

## Rebuilding from Source (Optional)

From the root of the `antigravity-plugins` collection:

```powershell
npm install
npm run build
```

This rebuilds `bundle/app.html` and `bundle/server.mjs` using `esbuild`.

## License

Licensed under the [MIT License](LICENSE). IrfanView itself is separate software subject to its own license.
