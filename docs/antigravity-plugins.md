# Antigravity Plugins Collection

A modular collection of Windows desktop launcher plugins for **Google Antigravity**, pre-bundled with zero runtime `npm install` requirements.

## Included Plugins

| Plugin | Version | Purpose |
| :--- | :--- | :--- |
| **[IrfanView](plugins/irfanview/README.md)** | `1.1.0` | Open local image files or folders in IrfanView via `/irfanview`, automatic inline clickable launcher cards, and a side-pane image browser. |
| **[Typora](plugins/typora/README.md)** | `1.1.0` | Open local Markdown files or folders in Typora via `/typora`, automatic inline clickable launcher cards, and a side-pane Markdown browser. |

## Quick Install (Windows PowerShell)

Each plugin installs independently into `%USERPROFILE%\.gemini\config\plugins\<name>\` without requiring `git` or `npm install`.

### Install IrfanView Plugin

```powershell
$ErrorActionPreference='Stop'; $r='https://raw.githubusercontent.com/ClaireCJS/clairecjs_bat/main/BAT-and-UTIL-files-1/antigravity_plugins/plugins/irfanview'; $d="$env:USERPROFILE\.gemini\config\plugins\irfanview"; 'plugin.json','mcp_config.json','README.md','LICENSE','assets/logo.svg','rules/AGENTS.md','skills/irfanview/SKILL.md','bundle/server.mjs','bundle/app.html' | % { $p=Join-Path $d $_; $null=New-Item -ItemType Directory -Force (Split-Path $p); Invoke-WebRequest -UseBasicParsing "$r/$_" -OutFile $p }; Write-Host "Installed IrfanView plugin to $d"
```

### Install Typora Plugin

```powershell
$ErrorActionPreference='Stop'; $r='https://raw.githubusercontent.com/ClaireCJS/clairecjs_bat/main/BAT-and-UTIL-files-1/antigravity_plugins/plugins/typora'; $d="$env:USERPROFILE\.gemini\config\plugins\typora"; 'plugin.json','mcp_config.json','README.md','LICENSE','assets/logo.svg','rules/AGENTS.md','skills/typora/SKILL.md','bundle/server.mjs','bundle/app.html' | % { $p=Join-Path $d $_; $null=New-Item -ItemType Directory -Force (Split-Path $p); Invoke-WebRequest -UseBasicParsing "$r/$_" -OutFile $p }; Write-Host "Installed Typora plugin to $d"
```

After installing, refresh or restart the Antigravity app if the new sidebar or side-pane **`+`** entry does not appear immediately. Re-run the same command anytime to update.

## Repository Layout

```text
antigravity-plugins/
├── marketplace.json       # Catalog listing all plugins in this collection
├── package.json           # Shared build dependencies (esbuild + MCP SDKs)
├── scripts/
│   ├── build.mjs          # Bundles every plugin into plugins/<name>/bundle/
│   └── sync-local.mjs     # Copies built runtime files to ~/.gemini/config/plugins/
└── plugins/
    ├── irfanview/
    └── typora/
```

## Development & Building

All dependencies are shared at the repository root and bundled into each plugin's `bundle/server.mjs` and `bundle/app.html` so published plugins run out of the box with Node.js 20+:

```powershell
npm install
npm run build
```

To copy the built runtime files into your local Antigravity plugins folder (`%USERPROFILE%\.gemini\config\plugins\`):

```powershell
npm run sync
```

*(Or run `npm run build:sync` to do both.)*

To validate all plugins with the Antigravity CLI:

```powershell
agy plugin validate --strict ./marketplace.json
```

## License

Licensed under the [MIT License](LICENSE). Third-party applications launched by these plugins (such as IrfanView and Typora) remain subject to their own respective licenses.
