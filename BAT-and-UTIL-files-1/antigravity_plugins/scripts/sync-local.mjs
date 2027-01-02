import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');
const PLUGINS_DIR = path.join(REPO_ROOT, 'plugins');
const TARGET_ROOT = path.join(os.homedir(), '.gemini', 'config', 'plugins');

const RUNTIME_ITEMS = [
  'plugin.json',
  'mcp_config.json',
  'README.md',
  'LICENSE',
  'assets',
  'rules',
  'skills',
  'bundle',
];

async function exists(p) {
  try {
    await fs.access(p);
    return true;
  } catch {
    return false;
  }
}

async function copyRecursive(src, dst) {
  const stat = await fs.stat(src);
  if (stat.isDirectory()) {
    await fs.mkdir(dst, { recursive: true });
    const items = await fs.readdir(src, { withFileTypes: true });
    for (const item of items) {
      if (item.name.endsWith('.bak')) continue;
      await copyRecursive(path.join(src, item.name), path.join(dst, item.name));
    }
  } else {
    await fs.mkdir(path.dirname(dst), { recursive: true });
    await fs.copyFile(src, dst);
  }
}

const requested = process.argv.slice(2);
const entries = await fs.readdir(PLUGINS_DIR, { withFileTypes: true });
const pluginNames = entries
  .filter((e) => e.isDirectory())
  .map((e) => e.name)
  .filter((name) => requested.length === 0 || requested.includes(name))
  .sort();

for (const name of pluginNames) {
  const srcRoot = path.join(PLUGINS_DIR, name);
  const dstRoot = path.join(TARGET_ROOT, name);
  await fs.mkdir(dstRoot, { recursive: true });

  for (const rel of RUNTIME_ITEMS) {
    const src = path.join(srcRoot, rel);
    if (await exists(src)) {
      await copyRecursive(src, path.join(dstRoot, rel));
    }
  }
  console.log(`[${name}] Synced runtime files -> ${dstRoot}`);
}
