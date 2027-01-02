# Typora Plugin for Google Antigravity

Open local Markdown files and folders in **Typora** on demand from inside Google Antigravity—without changing your system default editor.

## Quick Install (Windows PowerShell — 1 Command)

Paste this into **PowerShell** (no `git` or `npm install` required—downloads only the pre-bundled plugin files into `%USERPROFILE%\.gemini\config\plugins\typora\`):

```powershell
$ErrorActionPreference='Stop'; $r='https://raw.githubusercontent.com/ClaireCJS/clairecjs_bat/main/BAT-and-UTIL-files-1/antigravity_plugins/plugins/typora'; $d="$env:USERPROFILE\.gemini\config\plugins\typora"; 'plugin.json','mcp_config.json','README.md','LICENSE','assets/logo.svg','rules/AGENTS.md','skills/typora/SKILL.md','bundle/server.mjs','bundle/app.html' | % { $p=Join-Path $d $_; $null=New-Item -ItemType Directory -Force (Split-Path $p); Invoke-WebRequest -UseBasicParsing "$r/$_" -OutFile $p }; Write-Host "Installed Typora plugin to $d"
```

Antigravity picks up the plugin automatically (refresh or restart the Antigravity app if the **Typora** entry does not appear immediately in the sidebar or side-pane **`+`** menu). Re-run the same command anytime to update.

## Features

- **Automatic Inline Launcher Cards (`rules/AGENTS.md` + `typora_card`)**: Whenever one or more local Markdown files (`.md`, `.markdown`, `.mdown`, `.mkd`, `.mkdn`, `.mdx`, `.mmd`, `.rmd`, `.qmd`) are mentioned, inspected, created, or edited in chat, Antigravity renders a compact inline card showing the filename, top heading, line/word counts, a short preview snippet, and clickable **Open in Typora** and **Explorer** buttons. Typora is never auto-launched unless you click a button or explicitly ask to open the file.
- **`/typora` Slash Command (`skills/typora/SKILL.md`)**: Type `/typora` with an `@file`, path, or *"the last markdown file"* to launch Typora directly, or run `/typora` with no target to open the launcher panel.
- **Typora Side-Pane & Sidebar Browser (`typora_panel`)**: Accessible from the side pane **`+`** menu and the left sidebar as **Typora**. Includes a quick path launcher, folder browser with quick folders (**Documents**, **Desktop**, **Downloads**, plus recent folders), recent Markdown file history, and a built-in executable path picker.
- **Zero-Dependency Runtime Bundle**: Ships pre-bundled in `bundle/server.mjs` and `bundle/app.html` so it runs out of the box with Node.js—no `npm install` step required.

## Requirements

- **Windows** with [Typora](https://typora.io/) installed
- **Node.js 20+** available as `node` on `PATH`

## Automatic Typora Detection

The server automatically finds `Typora.exe` in this order:

1. Custom path saved via the panel's gear icon (`config.json` inside `${PLUGIN_DATA}`)
2. `TYPORA_PATH` environment variable
3. Windows Registry (`App Paths`, `Applications\Typora.exe`, and `HKCR\Typora.md\shell\open\command`)
4. `PATH` lookup
5. Standard install folders (`%LOCALAPPDATA%\Programs\Typora\`, `%ProgramFiles%\Typora\`, `%ProgramFiles(x86)%\Typora\`)

If Typora is installed in a custom location that isn't registered in Windows, set its path once using the gear icon in the **Typora** panel (or set `TYPORA_PATH`).

## Manual Install & Toggling Auto-Buttons

To install manually instead of using the one-liner, copy this plugin directory to `%USERPROFILE%\.gemini\config\plugins\typora\`.

To disable the automatic inline buttons without uninstalling, toggle the **Typora** plugin off in Antigravity's **Plugins** settings (or remove `rules/AGENTS.md` if you only want `/typora` and the side panel).

## Rebuilding from Source (Optional)

From the root of the `antigravity-plugins` collection:

```powershell
npm install
npm run build
```

This rebuilds `bundle/app.html` and `bundle/server.mjs` using `esbuild`.

## License

Licensed under the [MIT License](LICENSE). Typora itself is separate software subject to its own license.
