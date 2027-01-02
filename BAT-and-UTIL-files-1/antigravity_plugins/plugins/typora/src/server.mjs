import fs from 'node:fs';
import fsp from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { execFileSync, spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  registerAppResource,
  registerAppTool,
  RESOURCE_MIME_TYPE,
} from '@modelcontextprotocol/ext-apps/server';
import { z } from 'zod';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PLUGIN_ROOT = path.resolve(__dirname, '..');

const APP_URI = 'ui://typora/app.html';
const TYPORA_REGISTRY_KEYS = [
  'HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\Typora.exe',
  'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\Typora.exe',
  'HKCU\\SOFTWARE\\Classes\\Applications\\Typora.exe\\shell\\open\\command',
  'HKLM\\SOFTWARE\\Classes\\Applications\\Typora.exe\\shell\\open\\command',
  'HKCR\\Typora.md\\shell\\open\\command',
  'HKCR\\Applications\\Typora.exe\\shell\\open\\command',
];

function getStandardTyporaCandidates() {
  const localAppData = process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local');
  const programFiles = process.env.ProgramFiles || 'C:\\Program Files';
  const programFilesX86 = process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)';
  return [
    path.join(localAppData, 'Programs', 'Typora', 'Typora.exe'),
    path.join(programFiles, 'Typora', 'Typora.exe'),
    path.join(programFilesX86, 'Typora', 'Typora.exe'),
  ];
}

const MARKDOWN_EXTS = new Set([
  '.md',
  '.markdown',
  '.mdown',
  '.mkd',
  '.mkdn',
  '.mdx',
  '.mmd',
  '.rmd',
  '.qmd',
]);

function parseArgs(argv) {
  let dataDir = path.join(os.homedir(), '.gemini', 'config', 'plugin-data', 'typora');
  for (const arg of argv) {
    if (arg.startsWith('--data-dir=')) {
      const v = arg.slice('--data-dir='.length).trim();
      if (v) dataDir = v;
    }
  }
  return { dataDir };
}

const { dataDir: DATA_DIR } = parseArgs(process.argv.slice(2));
const CONFIG_FILE = path.join(DATA_DIR, 'config.json');
const RECENT_FILE = path.join(DATA_DIR, 'recent.json');

function resolveHtmlPath() {
  if (process.env.TYPORA_APP_HTML) return process.env.TYPORA_APP_HTML;
  const sibling = path.join(__dirname, 'app.html');
  if (fs.existsSync(sibling)) return sibling;
  return path.join(PLUGIN_ROOT, 'bundle', 'app.html');
}

const HTML_PATH = resolveHtmlPath();

async function ensureDataDir() {
  await fsp.mkdir(DATA_DIR, { recursive: true });
}

async function readJsonSafe(filePath, fallback) {
  try {
    const raw = await fsp.readFile(filePath, 'utf8');
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
}

async function writeJsonSafe(filePath, data) {
  await ensureDataDir();
  const tmp = `${filePath}.${process.pid}.tmp`;
  await fsp.writeFile(tmp, JSON.stringify(data, null, 2), 'utf8');
  await fsp.rename(tmp, filePath);
}

function fileExists(p) {
  if (!p) return false;
  try {
    return fs.existsSync(p);
  } catch {
    return false;
  }
}

function normalizeUserPath(rawPath) {
  if (!rawPath || typeof rawPath !== 'string') return '';
  let p = rawPath.trim();
  if ((p.startsWith('"') && p.endsWith('"')) || (p.startsWith("'") && p.endsWith("'"))) {
    p = p.slice(1, -1).trim();
  }
  if (p.toLowerCase().startsWith('file:///')) {
    try {
      p = decodeURIComponent(p.slice('file:///'.length));
    } catch {
      p = p.slice('file:///'.length);
    }
    // Strip optional #L10-L20 line anchors
    const hashIdx = p.indexOf('#');
    if (hashIdx !== -1) p = p.slice(0, hashIdx);
    if (/^[a-zA-Z]:\//.test(p)) {
      p = p.replace(/\//g, '\\');
    }
  }
  if (p.startsWith('~\\') || p.startsWith('~/') || p === '~') {
    p = path.join(os.homedir(), p.slice(1));
  }
  return path.resolve(p);
}

let cachedAutoDetectedPath = null;

function expandWindowsEnvVars(str) {
  return str.replace(/%([^%]+)%/g, (full, name) => {
    const val = process.env[name];
    return val !== undefined ? val : full;
  });
}

function extractExeFromRegistryValue(rawValue) {
  if (!rawValue) return null;
  const trimmed = expandWindowsEnvVars(rawValue.trim());
  const quoted = trimmed.match(/^"([^"]+?\.exe)"/i);
  if (quoted) return quoted[1];
  const bare = trimmed.match(/^([^\s"]+?\.exe)(?:\s|$)/i);
  if (bare) return bare[1];
  if (/\.exe$/i.test(trimmed)) return trimmed.replace(/^"|"$/g, '');
  return null;
}

function detectTyporaFromRegistry() {
  if (process.platform !== 'win32') return null;
  for (const key of TYPORA_REGISTRY_KEYS) {
    try {
      const out = execFileSync('reg.exe', ['query', key, '/ve'], {
        encoding: 'utf8',
        windowsHide: true,
        timeout: 2500,
        stdio: ['ignore', 'pipe', 'ignore'],
      });
      const match = out.match(/REG_(?:EXPAND_)?SZ\s+(.+)/i);
      if (!match) continue;
      const exe = extractExeFromRegistryValue(match[1]);
      if (exe && fileExists(exe)) return exe;
    } catch {
      // Key does not exist or unreadable; continue checking
    }
  }
  return null;
}

function detectTyporaFromPath() {
  const pathEnv = process.env.PATH || '';
  const dirs = pathEnv.split(path.delimiter).filter(Boolean);
  for (const dir of dirs) {
    const full = path.join(dir, 'Typora.exe');
    if (fileExists(full)) return full;
  }
  return null;
}

async function resolveTyporaPath() {
  const cfg = await readJsonSafe(CONFIG_FILE, {});
  if (cfg?.typoraPath && fileExists(cfg.typoraPath)) {
    return { path: cfg.typoraPath, exists: true, configured: true };
  }
  if (process.env.TYPORA_PATH && fileExists(process.env.TYPORA_PATH)) {
    return { path: process.env.TYPORA_PATH, exists: true, configured: false };
  }
  if (cachedAutoDetectedPath && fileExists(cachedAutoDetectedPath)) {
    return { path: cachedAutoDetectedPath, exists: true, configured: false };
  }

  const fromReg = detectTyporaFromRegistry();
  if (fromReg) {
    cachedAutoDetectedPath = fromReg;
    return { path: fromReg, exists: true, configured: false };
  }

  const fromPath = detectTyporaFromPath();
  if (fromPath) {
    cachedAutoDetectedPath = fromPath;
    return { path: fromPath, exists: true, configured: false };
  }

  const standardCandidates = getStandardTyporaCandidates();
  for (const candidate of standardCandidates) {
    if (fileExists(candidate)) {
      cachedAutoDetectedPath = candidate;
      return { path: candidate, exists: true, configured: false };
    }
  }

  return {
    path: cfg?.typoraPath || process.env.TYPORA_PATH || standardCandidates[0],
    exists: false,
    configured: Boolean(cfg?.typoraPath),
  };
}

function isMarkdownPath(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  return MARKDOWN_EXTS.has(ext);
}

function stripFrontmatter(text) {
  if (!text.startsWith('---')) return text;
  const endMatch = text.match(/^---\r?\n[\s\S]*?\r?\n---\r?\n?/);
  return endMatch ? text.slice(endMatch[0].length) : text;
}

function extractMarkdownSummary(text) {
  const body = stripFrontmatter(text);
  const lines = text.split(/\r?\n/);
  const lineCount = lines.length;
  const words = body
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/[#>*_`[\]()!-]+/g, ' ')
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  const wordCount = words.length;

  let heading = null;
  let snippet = null;
  for (const rawLine of body.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    if (!heading && /^#{1,3}\s+/.test(line)) {
      heading = line.replace(/^#{1,3}\s+/, '').replace(/\s+#*$/, '').trim().slice(0, 100);
      continue;
    }
    if (!snippet && !line.startsWith('```') && !line.startsWith('---') && !line.startsWith('<!--')) {
      const cleaned = line
        .replace(/^#{1,6}\s+/, '')
        .replace(/^[-*+]\s+/, '')
        .replace(/^>\s+/, '')
        .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
        .replace(/[*_`~]/g, '')
        .trim();
      if (cleaned) {
        snippet = cleaned.length > 140 ? `${cleaned.slice(0, 137)}...` : cleaned;
      }
    }
    if (heading && snippet) break;
  }

  return { lineCount, wordCount, heading, snippet };
}

async function inspectTarget(rawPath, { includeSnippet = true } = {}) {
  const resolved = normalizeUserPath(rawPath);
  const name = path.basename(resolved) || resolved;
  const ext = path.extname(resolved).toLowerCase();

  let stat;
  try {
    stat = await fsp.stat(resolved);
  } catch {
    return {
      path: resolved,
      name,
      dir: path.dirname(resolved),
      ext: ext.replace(/^\./, '').toUpperCase() || 'MD',
      exists: false,
      isDirectory: false,
      sizeBytes: 0,
      mtimeMs: 0,
      lineCount: null,
      wordCount: null,
      heading: null,
      snippet: null,
    };
  }

  if (stat.isDirectory()) {
    return {
      path: resolved,
      name,
      dir: resolved,
      ext: 'FOLDER',
      exists: true,
      isDirectory: true,
      sizeBytes: 0,
      mtimeMs: stat.mtimeMs,
      lineCount: null,
      wordCount: null,
      heading: null,
      snippet: null,
    };
  }

  let lineCount = null;
  let wordCount = null;
  let heading = null;
  let snippet = null;

  if (includeSnippet && stat.size > 0 && stat.size <= 512_000) {
    try {
      const text = await fsp.readFile(resolved, 'utf8');
      const summary = extractMarkdownSummary(text);
      lineCount = summary.lineCount;
      wordCount = summary.wordCount;
      heading = summary.heading;
      snippet = summary.snippet;
    } catch {
      // ignore read errors
    }
  }

  return {
    path: resolved,
    name,
    dir: path.dirname(resolved),
    ext: ext.replace(/^\./, '').toUpperCase() || 'MD',
    exists: true,
    isDirectory: false,
    sizeBytes: stat.size,
    mtimeMs: stat.mtimeMs,
    lineCount,
    wordCount,
    heading,
    snippet,
  };
}

async function getRecentItems() {
  const data = await readJsonSafe(RECENT_FILE, { items: [] });
  return Array.isArray(data.items) ? data.items : [];
}

async function recordRecentItem(targetInfo) {
  if (!targetInfo || !targetInfo.exists) return;
  const current = await getRecentItems();
  const normalizedLower = targetInfo.path.toLowerCase();
  const filtered = current.filter((x) => (x.path || '').toLowerCase() !== normalizedLower);
  const entry = {
    path: targetInfo.path,
    name: targetInfo.name,
    dir: targetInfo.dir,
    ext: targetInfo.ext,
    isDirectory: targetInfo.isDirectory,
    sizeBytes: targetInfo.sizeBytes,
    lineCount: targetInfo.lineCount,
    wordCount: targetInfo.wordCount,
    heading: targetInfo.heading,
    lastUsedAt: Date.now(),
  };
  const next = [entry, ...filtered].slice(0, 30);
  await writeJsonSafe(RECENT_FILE, { items: next });
}

async function launchTypora(rawPath) {
  const tp = await resolveTyporaPath();
  if (!tp.exists) {
    return {
      ok: false,
      error: `Typora executable not found at: ${tp.path}`,
      typoraPath: tp.path,
    };
  }

  const target = rawPath ? normalizeUserPath(rawPath) : '';
  if (target && !fileExists(target)) {
    return {
      ok: false,
      error: `File or folder not found: ${target}`,
      path: target,
    };
  }

  const args = target ? [target] : [];

  try {
    const child = spawn(tp.path, args, {
      detached: true,
      stdio: 'ignore',
      windowsHide: false,
    });
    child.unref();

    if (target) {
      const info = await inspectTarget(target, { includeSnippet: true });
      await recordRecentItem(info);
    }

    return {
      ok: true,
      path: target || null,
      typoraPath: tp.path,
      message: target ? `Opened ${path.basename(target)} in Typora.` : 'Launched Typora.',
    };
  } catch (err) {
    return {
      ok: false,
      error: `Failed to launch Typora: ${err instanceof Error ? err.message : String(err)}`,
      path: target || null,
    };
  }
}

function revealInExplorer(rawPath) {
  const target = normalizeUserPath(rawPath);
  if (!target || !fileExists(target)) {
    return { ok: false, error: `Path not found: ${target || rawPath}` };
  }
  try {
    const isDir = fs.statSync(target).isDirectory();
    const child = isDir
      ? spawn('explorer.exe', [target], { detached: true, stdio: 'ignore' })
      : spawn('explorer.exe', [`/select,"${target}"`], {
          detached: true,
          stdio: 'ignore',
          windowsVerbatimArguments: true,
        });
    child.unref();
    return { ok: true, path: target, message: `Revealed ${path.basename(target)} in Explorer.` };
  } catch (err) {
    return {
      ok: false,
      error: `Failed to open Explorer: ${err instanceof Error ? err.message : String(err)}`,
    };
  }
}

function getQuickFolders(recentItems) {
  const home = os.homedir();
  const baseCandidates = [
    { label: 'Documents', path: path.join(home, 'Documents') },
    { label: 'Desktop', path: path.join(home, 'Desktop') },
    { label: 'Downloads', path: path.join(home, 'Downloads') },
  ];

  const seen = new Set();
  const folders = [];
  for (const item of baseCandidates) {
    if (fileExists(item.path)) {
      const key = item.path.toLowerCase();
      if (!seen.has(key)) {
        seen.add(key);
        folders.push(item);
      }
    }
  }

  for (const rec of recentItems) {
    const dir = rec.isDirectory ? rec.path : rec.dir;
    if (dir && fileExists(dir)) {
      const key = dir.toLowerCase();
      if (!seen.has(key)) {
        seen.add(key);
        folders.push({ label: path.basename(dir) || dir, path: dir, recent: true });
      }
    }
    if (folders.length >= 9) break;
  }

  return folders;
}

async function listMarkdownInDirectory(rawDir, sortBy = 'newest') {
  const dir = normalizeUserPath(rawDir);
  if (!dir || !fileExists(dir)) {
    return { ok: false, error: `Folder not found: ${dir || rawDir}` };
  }
  let stat;
  try {
    stat = await fsp.stat(dir);
  } catch {
    return { ok: false, error: `Cannot access folder: ${dir}` };
  }
  if (!stat.isDirectory()) {
    return { ok: false, error: `Not a folder: ${dir}` };
  }

  const entries = await fsp.readdir(dir, { withFileTypes: true });
  const subfolders = [];
  const mdPaths = [];

  for (const entry of entries) {
    if (entry.name.startsWith('.') || entry.name === 'node_modules') continue;
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      subfolders.push({ name: entry.name, path: fullPath });
    } else if (entry.isFile() && isMarkdownPath(entry.name)) {
      mdPaths.push(fullPath);
    }
  }

  subfolders.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));

  const inspected = [];
  for (const p of mdPaths.slice(0, 150)) {
    const info = await inspectTarget(p, { includeSnippet: true });
    if (info.exists) inspected.push(info);
  }

  if (sortBy === 'name') {
    inspected.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  } else {
    inspected.sort((a, b) => b.mtimeMs - a.mtimeMs);
  }

  const parentDir = path.dirname(dir);
  return {
    ok: true,
    directory: dir,
    parentDirectory: parentDir !== dir ? parentDir : null,
    totalFiles: mdPaths.length,
    subfolders: subfolders.slice(0, 40),
    files: inspected.slice(0, 120),
  };
}

async function buildPanelPayload(initialDirectory = null) {
  const tp = await resolveTyporaPath();
  const recentRaw = await getRecentItems();
  const recent = recentRaw.slice(0, 20).map((item) => ({
    ...item,
    exists: fileExists(item.path),
  }));

  const quickFolders = getQuickFolders(recent);
  let browse = null;
  if (initialDirectory) {
    const res = await listMarkdownInDirectory(initialDirectory, 'newest');
    if (res.ok) browse = res;
  }

  return {
    view: 'panel',
    typoraPath: tp.path,
    typoraExists: tp.exists,
    recent,
    quickFolders,
    browse,
  };
}

const server = new McpServer({
  name: 'typora',
  version: '1.1.0',
});

// UI Resource
registerAppResource(
  server,
  'Typora Launcher UI',
  APP_URI,
  {
    description: 'Interactive Typora Markdown launcher card and side-pane browser.',
    mimeType: RESOURCE_MIME_TYPE,
    _meta: {
      ui: { prefersBorder: false },
      'com.google.antigravity/ui': { scrollable: false },
    },
  },
  async (uri) => {
    const html = await fsp.readFile(HTML_PATH, 'utf8');
    return {
      contents: [
        {
          uri: uri.href,
          mimeType: RESOURCE_MIME_TYPE,
          text: html,
          _meta: {
            ui: { prefersBorder: false },
            'com.google.antigravity/ui': { scrollable: false },
          },
        },
      ],
    };
  },
);

// Tool 1: Inline Markdown card / direct launcher
registerAppTool(
  server,
  'typora_card',
  {
    title: 'Open or Preview Markdown in Typora',
    description:
      'Renders an inline card with clickable "Open in Typora" and "Explorer" buttons for one or more local Markdown files or folders. Set launch_now=true to also launch Typora immediately.',
    inputSchema: {
      path: z
        .string()
        .optional()
        .describe('Absolute path to a Markdown file or folder.'),
      paths: z
        .array(z.string())
        .optional()
        .describe('Optional list of multiple Markdown file paths to show in one card.'),
      launch_now: z
        .boolean()
        .optional()
        .describe('If true, immediately opens the target in Typora in addition to rendering the card. Defaults to false.'),
    },
    _meta: {
      ui: { resourceUri: APP_URI },
    },
  },
  async ({ path: singlePath, paths, launch_now = false }) => {
    const rawTargets = [];
    if (singlePath) rawTargets.push(singlePath);
    if (Array.isArray(paths)) {
      for (const p of paths) {
        if (p && !rawTargets.includes(p)) rawTargets.push(p);
      }
    }

    if (rawTargets.length === 0) {
      const panelPayload = await buildPanelPayload();
      return {
        content: [
          {
            type: 'text',
            text: `Opened Typora launcher panel (Typora: ${panelPayload.typoraPath}, found=${panelPayload.typoraExists}).`,
          },
        ],
        structuredContent: panelPayload,
      };
    }

    const tp = await resolveTyporaPath();
    const items = [];
    for (const raw of rawTargets.slice(0, 15)) {
      const info = await inspectTarget(raw, { includeSnippet: true });
      if (info.exists) {
        await recordRecentItem(info);
      }
      items.push(info);
    }

    let launchResult = null;
    if (launch_now && items[0]?.exists) {
      launchResult = await launchTypora(items[0].path);
    }

    const summaryLines = items.map((it) => {
      const stats = it.lineCount ? ` (${it.lineCount} lines)` : '';
      return `- ${it.name}${stats}: ${it.exists ? it.path : 'NOT FOUND'}`;
    });
    const statusText = launchResult
      ? launchResult.ok
        ? launchResult.message
        : launchResult.error
      : `Ready to open in Typora (${items.length} item${items.length === 1 ? '' : 's'}).`;

    return {
      content: [
        {
          type: 'text',
          text: `${statusText}\n${summaryLines.join('\n')}`,
        },
      ],
      structuredContent: {
        view: 'card',
        typoraPath: tp.path,
        typoraExists: tp.exists,
        items,
        launchResult,
      },
    };
  },
);

// Tool 2: Side-pane & global sidebar launcher panel
registerAppTool(
  server,
  'typora_panel',
  {
    title: 'Typora',
    description:
      'Opens the Typora Quick Launcher panel in the side pane (or full page from the sidebar) to browse Markdown folders, view recent .md files, and open any file in Typora with one click.',
    inputSchema: {
      directory: z
        .string()
        .optional()
        .describe('Optional folder path to browse immediately in the panel.'),
    },
    _meta: {
      ui: { resourceUri: APP_URI },
      'com.google.antigravity/ui': {
        entrypoints: [
          { type: 'aux_pane', title: 'Typora' },
          { type: 'global', title: 'Typora' },
        ],
      },
    },
  },
  async ({ directory } = {}) => {
    const payload = await buildPanelPayload(directory || null);
    return {
      content: [
        {
          type: 'text',
          text: `Typora panel ready. Executable: ${payload.typoraPath} (exists=${payload.typoraExists}). Recent items: ${payload.recent.length}.`,
        },
      ],
      structuredContent: payload,
    };
  },
);

// App-only Tool: Launch Typora
registerAppTool(
  server,
  'app_launch_typora',
  {
    title: 'Launch Typora (UI)',
    description: 'Launches Typora on the given Markdown file or folder path.',
    inputSchema: {
      path: z.string().optional(),
    },
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async ({ path: targetPath }) => {
    const res = await launchTypora(targetPath);
    return {
      content: [{ type: 'text', text: res.ok ? res.message : res.error }],
      structuredContent: res,
      isError: !res.ok,
    };
  },
);

// App-only Tool: Reveal in Explorer
registerAppTool(
  server,
  'app_reveal_in_explorer',
  {
    title: 'Reveal in Explorer (UI)',
    description: 'Opens Windows File Explorer with the target file selected.',
    inputSchema: {
      path: z.string(),
    },
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async ({ path: targetPath }) => {
    const res = revealInExplorer(targetPath);
    return {
      content: [{ type: 'text', text: res.ok ? res.message : res.error }],
      structuredContent: res,
      isError: !res.ok,
    };
  },
);

// App-only Tool: Browse folder for Markdown files
registerAppTool(
  server,
  'app_list_markdown',
  {
    title: 'List Markdown Files in Folder (UI)',
    description: 'Lists Markdown files and subfolders inside a directory.',
    inputSchema: {
      directory: z.string(),
      sortBy: z.enum(['newest', 'name']).optional(),
    },
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async ({ directory, sortBy = 'newest' }) => {
    const res = await listMarkdownInDirectory(directory, sortBy);
    return {
      content: [
        {
          type: 'text',
          text: res.ok
            ? `Found ${res.totalFiles} Markdown files in ${res.directory}`
            : res.error,
        },
      ],
      structuredContent: res,
      isError: !res.ok,
    };
  },
);

// App-only Tool: Get panel state
registerAppTool(
  server,
  'app_get_state',
  {
    title: 'Refresh State (UI)',
    description: 'Returns Typora configuration, recent Markdown files, and quick folders.',
    inputSchema: {},
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async () => {
    const payload = await buildPanelPayload(null);
    return {
      content: [{ type: 'text', text: 'State loaded.' }],
      structuredContent: payload,
    };
  },
);

// App-only Tool: Set custom Typora path
registerAppTool(
  server,
  'app_set_typora_path',
  {
    title: 'Set Typora Path (UI)',
    description: 'Saves a custom Typora.exe path.',
    inputSchema: {
      path: z.string(),
    },
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async ({ path: exePath }) => {
    const normalized = normalizeUserPath(exePath);
    const exists = fileExists(normalized);
    if (!exists) {
      return {
        content: [{ type: 'text', text: `Executable not found: ${normalized}` }],
        structuredContent: { ok: false, error: `Executable not found: ${normalized}` },
        isError: true,
      };
    }
    const cfg = await readJsonSafe(CONFIG_FILE, {});
    cfg.typoraPath = normalized;
    await writeJsonSafe(CONFIG_FILE, cfg);
    return {
      content: [{ type: 'text', text: `Saved Typora path: ${normalized}` }],
      structuredContent: { ok: true, typoraPath: normalized, typoraExists: true },
    };
  },
);

// App-only Tool: Clear recent items
registerAppTool(
  server,
  'app_clear_recent',
  {
    title: 'Clear Recent Files (UI)',
    description: 'Clears the saved recent Markdown files list.',
    inputSchema: {},
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async () => {
    await writeJsonSafe(RECENT_FILE, { items: [] });
    return {
      content: [{ type: 'text', text: 'Cleared recent files.' }],
      structuredContent: { ok: true },
    };
  },
);

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((err) => {
  console.error('[typora-mcp] fatal:', err);
  process.exit(1);
});
