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

const APP_URI = 'ui://irfanview/app.html';
const IRFANVIEW_REGISTRY_KEYS = [
  'HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\i_view64.exe',
  'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\i_view64.exe',
  'HKCU\\SOFTWARE\\Classes\\Applications\\i_view64.exe\\shell\\open\\command',
  'HKLM\\SOFTWARE\\Classes\\Applications\\i_view64.exe\\shell\\open\\command',
  'HKCR\\IrfanView\\shell\\open\\command',
  'HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\i_view32.exe',
  'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\i_view32.exe',
  'HKCU\\SOFTWARE\\Classes\\Applications\\i_view32.exe\\shell\\open\\command',
  'HKLM\\SOFTWARE\\Classes\\Applications\\i_view32.exe\\shell\\open\\command',
];

function getStandardIrfanViewCandidates() {
  const programFiles = process.env.ProgramFiles || 'C:\\Program Files';
  const programFilesX86 = process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)';
  const localAppData = process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local');
  return [
    path.join(programFiles, 'IrfanView', 'i_view64.exe'),
    path.join(programFilesX86, 'IrfanView', 'i_view32.exe'),
    path.join(programFiles, 'IrfanView', 'i_view32.exe'),
    path.join(localAppData, 'Programs', 'IrfanView', 'i_view64.exe'),
    path.join(localAppData, 'Programs', 'IrfanView', 'i_view32.exe'),
    'C:\\IrfanView\\i_view64.exe',
    'C:\\IrfanView\\i_view32.exe',
  ];
}

const IMAGE_MIME_BY_EXT = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.jpe': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.bmp': 'image/bmp',
  '.ico': 'image/x-icon',
  '.svg': 'image/svg+xml',
  '.tif': 'image/tiff',
  '.tiff': 'image/tiff',
  '.avif': 'image/avif',
  '.heic': 'image/heic',
  '.heif': 'image/heif',
  '.psd': 'image/vnd.adobe.photoshop',
  '.tga': 'image/x-tga',
  '.pcx': 'image/x-pcx',
  '.ppm': 'image/x-portable-pixmap',
  '.pgm': 'image/x-portable-graymap',
  '.pbm': 'image/x-portable-bitmap',
  '.jp2': 'image/jp2',
  '.jxl': 'image/jxl',
  '.dds': 'image/vnd-ms.dds',
};

const BROWSER_PREVIEWABLE_MIMES = new Set([
  'image/png',
  'image/jpeg',
  'image/gif',
  'image/webp',
  'image/bmp',
  'image/x-icon',
  'image/svg+xml',
  'image/avif',
]);

function parseArgs(argv) {
  let dataDir = path.join(os.homedir(), '.gemini', 'config', 'plugin-data', 'irfanview');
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
  if (process.env.IRFANVIEW_APP_HTML) return process.env.IRFANVIEW_APP_HTML;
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

function detectIrfanViewFromRegistry() {
  if (process.platform !== 'win32') return null;
  for (const key of IRFANVIEW_REGISTRY_KEYS) {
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

function detectIrfanViewFromPath() {
  const pathEnv = process.env.PATH || '';
  const dirs = pathEnv.split(path.delimiter).filter(Boolean);
  for (const dir of dirs) {
    for (const exeName of ['i_view64.exe', 'i_view32.exe']) {
      const full = path.join(dir, exeName);
      if (fileExists(full)) return full;
    }
  }
  return null;
}

async function resolveIrfanViewPath() {
  const cfg = await readJsonSafe(CONFIG_FILE, {});
  if (cfg?.irfanviewPath && fileExists(cfg.irfanviewPath)) {
    return { path: cfg.irfanviewPath, exists: true, configured: true };
  }
  if (process.env.IRFANVIEW_PATH && fileExists(process.env.IRFANVIEW_PATH)) {
    return { path: process.env.IRFANVIEW_PATH, exists: true, configured: false };
  }
  if (cachedAutoDetectedPath && fileExists(cachedAutoDetectedPath)) {
    return { path: cachedAutoDetectedPath, exists: true, configured: false };
  }

  const fromReg = detectIrfanViewFromRegistry();
  if (fromReg) {
    cachedAutoDetectedPath = fromReg;
    return { path: fromReg, exists: true, configured: false };
  }

  const fromPath = detectIrfanViewFromPath();
  if (fromPath) {
    cachedAutoDetectedPath = fromPath;
    return { path: fromPath, exists: true, configured: false };
  }

  const standardCandidates = getStandardIrfanViewCandidates();
  for (const candidate of standardCandidates) {
    if (fileExists(candidate)) {
      cachedAutoDetectedPath = candidate;
      return { path: candidate, exists: true, configured: false };
    }
  }

  return {
    path: cfg?.irfanviewPath || process.env.IRFANVIEW_PATH || standardCandidates[0],
    exists: false,
    configured: Boolean(cfg?.irfanviewPath),
  };
}

function isImagePath(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  return Object.prototype.hasOwnProperty.call(IMAGE_MIME_BY_EXT, ext);
}

function readDimensionsFromBuffer(buf, ext) {
  if (!buf || buf.length < 16) return null;
  try {
    // PNG
    if (ext === '.png' && buf.length >= 24 && buf.readUInt32BE(0) === 0x89504e47) {
      return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
    }
    // GIF
    if (ext === '.gif' && buf.length >= 10 && buf.toString('ascii', 0, 3) === 'GIF') {
      return { width: buf.readUInt16LE(6), height: buf.readUInt16LE(8) };
    }
    // BMP
    if (ext === '.bmp' && buf.length >= 26 && buf.toString('ascii', 0, 2) === 'BM') {
      return { width: Math.abs(buf.readInt32LE(18)), height: Math.abs(buf.readInt32LE(22)) };
    }
    // WebP
    if (
      ext === '.webp' &&
      buf.length >= 30 &&
      buf.toString('ascii', 0, 4) === 'RIFF' &&
      buf.toString('ascii', 8, 12) === 'WEBP'
    ) {
      const chunk = buf.toString('ascii', 12, 16);
      if (chunk === 'VP8 ' && buf.length >= 30) {
        return {
          width: buf.readUInt16LE(26) & 0x3fff,
          height: buf.readUInt16LE(28) & 0x3fff,
        };
      }
      if (chunk === 'VP8L' && buf.length >= 25) {
        const bits = buf.readUInt32LE(21);
        return {
          width: (bits & 0x3fff) + 1,
          height: ((bits >> 14) & 0x3fff) + 1,
        };
      }
      if (chunk === 'VP8X' && buf.length >= 30) {
        const width = 1 + (buf[24] | (buf[25] << 8) | (buf[26] << 16));
        const height = 1 + (buf[27] | (buf[28] << 8) | (buf[29] << 16));
        return { width, height };
      }
    }
    // JPEG
    if ((ext === '.jpg' || ext === '.jpeg' || ext === '.jpe') && buf[0] === 0xff && buf[1] === 0xd8) {
      let offset = 2;
      while (offset + 9 < buf.length) {
        if (buf[offset] !== 0xff) {
          offset++;
          continue;
        }
        const marker = buf[offset + 1];
        if (marker === 0xd8 || marker === 0x01 || (marker >= 0xd0 && marker <= 0xd7)) {
          offset += 2;
          continue;
        }
        if (marker === 0xd9 || marker === 0xda) break;
        const size = buf.readUInt16BE(offset + 2);
        if (
          marker === 0xc0 ||
          marker === 0xc1 ||
          marker === 0xc2 ||
          marker === 0xc3 ||
          marker === 0xc5 ||
          marker === 0xc6 ||
          marker === 0xc7 ||
          marker === 0xc9 ||
          marker === 0xca ||
          marker === 0xcb ||
          marker === 0xcd ||
          marker === 0xce ||
          marker === 0xcf
        ) {
          return {
            height: buf.readUInt16BE(offset + 5),
            width: buf.readUInt16BE(offset + 7),
          };
        }
        if (size < 2) break;
        offset += 2 + size;
      }
    }
  } catch {
    return null;
  }
  return null;
}

async function readImageHeaderDimensions(filePath, ext) {
  let fh;
  try {
    fh = await fsp.open(filePath, 'r');
    const buf = Buffer.alloc(65536);
    const { bytesRead } = await fh.read(buf, 0, buf.length, 0);
    return readDimensionsFromBuffer(buf.subarray(0, bytesRead), ext);
  } catch {
    return null;
  } finally {
    if (fh) await fh.close().catch(() => {});
  }
}

async function inspectTarget(rawPath, { includeThumbnail = true, maxThumbBytes = 420_000 } = {}) {
  const resolved = normalizeUserPath(rawPath);
  const name = path.basename(resolved) || resolved;
  const ext = path.extname(resolved).toLowerCase();
  const mime = IMAGE_MIME_BY_EXT[ext] || null;

  let stat;
  try {
    stat = await fsp.stat(resolved);
  } catch {
    return {
      path: resolved,
      name,
      dir: path.dirname(resolved),
      ext: ext.replace(/^\./, '').toUpperCase() || 'FILE',
      exists: false,
      isDirectory: false,
      sizeBytes: 0,
      mtimeMs: 0,
      width: null,
      height: null,
      thumbnailDataUrl: null,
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
      width: null,
      height: null,
      thumbnailDataUrl: null,
    };
  }

  const dims = mime ? await readImageHeaderDimensions(resolved, ext) : null;
  let thumbnailDataUrl = null;
  if (
    includeThumbnail &&
    mime &&
    BROWSER_PREVIEWABLE_MIMES.has(mime) &&
    stat.size > 0 &&
    stat.size <= maxThumbBytes
  ) {
    try {
      const data = await fsp.readFile(resolved);
      thumbnailDataUrl = `data:${mime};base64,${data.toString('base64')}`;
    } catch {
      thumbnailDataUrl = null;
    }
  }

  return {
    path: resolved,
    name,
    dir: path.dirname(resolved),
    ext: ext.replace(/^\./, '').toUpperCase() || 'IMG',
    exists: true,
    isDirectory: false,
    sizeBytes: stat.size,
    mtimeMs: stat.mtimeMs,
    width: dims?.width ?? null,
    height: dims?.height ?? null,
    thumbnailDataUrl,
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
    width: targetInfo.width,
    height: targetInfo.height,
    lastUsedAt: Date.now(),
  };
  const next = [entry, ...filtered].slice(0, 30);
  await writeJsonSafe(RECENT_FILE, { items: next });
}

async function launchIrfanView(rawPath, mode = 'view') {
  const iv = await resolveIrfanViewPath();
  if (!iv.exists) {
    return {
      ok: false,
      error: `IrfanView executable not found at: ${iv.path}`,
      irfanviewPath: iv.path,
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

  const args = [];
  if (target) {
    let stat = null;
    try {
      stat = fs.statSync(target);
    } catch {
      stat = null;
    }
    if (mode === 'thumbs' || stat?.isDirectory()) {
      const folder = stat?.isDirectory() ? target : path.dirname(target);
      args.push(folder, '/thumbs');
    } else if (mode === 'fullscreen') {
      args.push(target, '/fs');
    } else {
      args.push(target);
    }
  } else if (mode === 'thumbs') {
    args.push('/thumbs');
  }

  try {
    const child = spawn(iv.path, args, {
      detached: true,
      stdio: 'ignore',
      windowsHide: false,
    });
    child.unref();

    if (target) {
      const info = await inspectTarget(target, { includeThumbnail: false });
      await recordRecentItem(info);
    }

    return {
      ok: true,
      path: target || null,
      mode,
      irfanviewPath: iv.path,
      message: target
        ? `Opened ${path.basename(target)} in IrfanView (${mode}).`
        : 'Launched IrfanView.',
    };
  } catch (err) {
    return {
      ok: false,
      error: `Failed to launch IrfanView: ${err instanceof Error ? err.message : String(err)}`,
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
    { label: 'Pictures', path: path.join(home, 'Pictures') },
    { label: 'Screenshots', path: path.join(home, 'Pictures', 'Screenshots') },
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

async function listImagesInDirectory(rawDir, sortBy = 'newest') {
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
  const imagePaths = [];

  for (const entry of entries) {
    if (entry.name.startsWith('.')) continue;
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      subfolders.push({ name: entry.name, path: fullPath });
    } else if (entry.isFile() && isImagePath(entry.name)) {
      imagePaths.push(fullPath);
    }
  }

  subfolders.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));

  const inspected = [];
  for (const p of imagePaths.slice(0, 200)) {
    const info = await inspectTarget(p, { includeThumbnail: false });
    if (info.exists) inspected.push(info);
  }

  if (sortBy === 'name') {
    inspected.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  } else {
    inspected.sort((a, b) => b.mtimeMs - a.mtimeMs);
  }

  // Attach lightweight thumbnails for up to 24 small images to keep responses snappy and well below 1 MiB.
  let thumbBudget = 420_000;
  let thumbCount = 0;
  const limited = inspected.slice(0, 120);
  for (const item of limited) {
    if (thumbCount >= 24 || thumbBudget <= 0) break;
    const ext = path.extname(item.path).toLowerCase();
    const mime = IMAGE_MIME_BY_EXT[ext];
    if (mime && BROWSER_PREVIEWABLE_MIMES.has(mime) && item.sizeBytes > 0 && item.sizeBytes <= 110_000) {
      const approxB64 = Math.ceil(item.sizeBytes * 1.37);
      if (approxB64 <= thumbBudget) {
        try {
          const data = await fsp.readFile(item.path);
          item.thumbnailDataUrl = `data:${mime};base64,${data.toString('base64')}`;
          thumbBudget -= approxB64;
          thumbCount++;
        } catch {
          // ignore
        }
      }
    }
  }

  const parentDir = path.dirname(dir);
  return {
    ok: true,
    directory: dir,
    parentDirectory: parentDir !== dir ? parentDir : null,
    totalImages: imagePaths.length,
    subfolders: subfolders.slice(0, 40),
    images: limited,
  };
}

async function buildPanelPayload(initialDirectory = null) {
  const iv = await resolveIrfanViewPath();
  const recentRaw = await getRecentItems();
  const recent = [];
  let thumbBudget = 320_000;
  for (const item of recentRaw.slice(0, 20)) {
    const exists = fileExists(item.path);
    let thumbnailDataUrl = null;
    if (exists && !item.isDirectory && item.sizeBytes > 0 && item.sizeBytes <= 90_000 && thumbBudget > 0) {
      const ext = path.extname(item.path).toLowerCase();
      const mime = IMAGE_MIME_BY_EXT[ext];
      if (mime && BROWSER_PREVIEWABLE_MIMES.has(mime)) {
        const approxB64 = Math.ceil(item.sizeBytes * 1.37);
        if (approxB64 <= thumbBudget) {
          try {
            const data = await fsp.readFile(item.path);
            thumbnailDataUrl = `data:${mime};base64,${data.toString('base64')}`;
            thumbBudget -= approxB64;
          } catch {
            thumbnailDataUrl = null;
          }
        }
      }
    }
    recent.push({ ...item, exists, thumbnailDataUrl });
  }

  const quickFolders = getQuickFolders(recent);
  let browse = null;
  if (initialDirectory) {
    const res = await listImagesInDirectory(initialDirectory, 'newest');
    if (res.ok) browse = res;
  }

  return {
    view: 'panel',
    irfanviewPath: iv.path,
    irfanviewExists: iv.exists,
    recent,
    quickFolders,
    browse,
  };
}

const server = new McpServer({
  name: 'irfanview',
  version: '1.1.0',
});

// UI Resource
registerAppResource(
  server,
  'IrfanView Launcher UI',
  APP_URI,
  {
    description: 'Interactive IrfanView image launcher card and side-pane browser.',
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

// Tool 1: Inline image card / direct launcher
registerAppTool(
  server,
  'irfanview_card',
  {
    title: 'Open or Preview Image for IrfanView',
    description:
      'Renders an inline card with clickable "Open in IrfanView", "Thumbnails", "Fullscreen", and "Reveal in Explorer" buttons for one or more image files or folders. Set launch_now=true to also launch IrfanView immediately.',
    inputSchema: {
      path: z
        .string()
        .optional()
        .describe('Absolute path to an image file or folder.'),
      paths: z
        .array(z.string())
        .optional()
        .describe('Optional list of multiple image file paths to show in the card.'),
      launch_now: z
        .boolean()
        .optional()
        .describe('If true, immediately opens the target in IrfanView in addition to rendering the card. Defaults to false.'),
      mode: z
        .enum(['view', 'thumbs', 'fullscreen'])
        .optional()
        .describe('Launch mode when launch_now is true: view (default), thumbs (/thumbs), or fullscreen (/fs).'),
    },
    _meta: {
      ui: { resourceUri: APP_URI },
    },
  },
  async ({ path: singlePath, paths, launch_now = false, mode = 'view' }) => {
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
            text: `Opened IrfanView launcher panel (IrfanView: ${panelPayload.irfanviewPath}, found=${panelPayload.irfanviewExists}).`,
          },
        ],
        structuredContent: panelPayload,
      };
    }

    const iv = await resolveIrfanViewPath();
    const maxThumb = rawTargets.length === 1 ? 420_000 : 120_000;
    const items = [];
    let remainingBudget = 480_000;

    for (const raw of rawTargets.slice(0, 12)) {
      const allowThumb = remainingBudget > 0;
      const info = await inspectTarget(raw, {
        includeThumbnail: allowThumb,
        maxThumbBytes: Math.min(maxThumb, Math.floor(remainingBudget / 1.38)),
      });
      if (info.thumbnailDataUrl) {
        remainingBudget -= info.thumbnailDataUrl.length;
      }
      if (info.exists) {
        await recordRecentItem(info);
      }
      items.push(info);
    }

    let launchResult = null;
    if (launch_now && items[0]?.exists) {
      launchResult = await launchIrfanView(items[0].path, mode);
    }

    const summaryLines = items.map((it) => {
      const dims = it.width && it.height ? ` (${it.width}x${it.height})` : '';
      return `- ${it.name}${dims}: ${it.exists ? it.path : 'NOT FOUND'}`;
    });
    const statusText = launchResult
      ? launchResult.ok
        ? launchResult.message
        : launchResult.error
      : `Ready to open in IrfanView (${items.length} item${items.length === 1 ? '' : 's'}).`;

    return {
      content: [
        {
          type: 'text',
          text: `${statusText}\n${summaryLines.join('\n')}`,
        },
      ],
      structuredContent: {
        view: 'card',
        irfanviewPath: iv.path,
        irfanviewExists: iv.exists,
        items,
        launchResult,
      },
    };
  },
);

// Tool 2: Side-pane & global sidebar launcher panel
registerAppTool(
  server,
  'irfanview_panel',
  {
    title: 'IrfanView',
    description:
      'Opens the IrfanView Quick Launcher panel in the side pane (or full page from the sidebar) to browse image folders, view recent images, and launch any image in IrfanView with one click.',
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
          { type: 'aux_pane', title: 'IrfanView' },
          { type: 'global', title: 'IrfanView' },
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
          text: `IrfanView panel ready. Executable: ${payload.irfanviewPath} (exists=${payload.irfanviewExists}). Recent items: ${payload.recent.length}.`,
        },
      ],
      structuredContent: payload,
    };
  },
);

// App-only Tool: Launch IrfanView
registerAppTool(
  server,
  'app_launch_irfanview',
  {
    title: 'Launch IrfanView (UI)',
    description: 'Launches IrfanView on the given image or folder path.',
    inputSchema: {
      path: z.string().optional(),
      mode: z.enum(['view', 'thumbs', 'fullscreen']).optional(),
    },
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async ({ path: targetPath, mode = 'view' }) => {
    const res = await launchIrfanView(targetPath, mode);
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

// App-only Tool: Browse folder
registerAppTool(
  server,
  'app_list_images',
  {
    title: 'List Images in Folder (UI)',
    description: 'Lists image files and subfolders inside a directory.',
    inputSchema: {
      directory: z.string(),
      sortBy: z.enum(['newest', 'name']).optional(),
    },
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async ({ directory, sortBy = 'newest' }) => {
    const res = await listImagesInDirectory(directory, sortBy);
    return {
      content: [
        {
          type: 'text',
          text: res.ok
            ? `Found ${res.totalImages} images in ${res.directory}`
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
    description: 'Returns IrfanView configuration, recent images, and quick folders.',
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

// App-only Tool: Set custom IrfanView path
registerAppTool(
  server,
  'app_set_irfanview_path',
  {
    title: 'Set IrfanView Path (UI)',
    description: 'Saves a custom i_view64.exe / i_view32.exe path.',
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
    cfg.irfanviewPath = normalized;
    cachedAutoDetectedPath = normalized;
    await writeJsonSafe(CONFIG_FILE, cfg);
    return {
      content: [{ type: 'text', text: `Saved IrfanView path: ${normalized}` }],
      structuredContent: { ok: true, irfanviewPath: normalized, irfanviewExists: true },
    };
  },
);

// App-only Tool: Clear recent items
registerAppTool(
  server,
  'app_clear_recent',
  {
    title: 'Clear Recent Images (UI)',
    description: 'Clears the saved recent images list.',
    inputSchema: {},
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async () => {
    await writeJsonSafe(RECENT_FILE, { items: [] });
    return {
      content: [{ type: 'text', text: 'Cleared recent images.' }],
      structuredContent: { ok: true },
    };
  },
);

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((err) => {
  console.error('[irfanview-mcp] fatal:', err);
  process.exit(1);
});
