import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import * as esbuild from 'esbuild';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');
const PLUGINS_DIR = path.join(REPO_ROOT, 'plugins');
const ZIPS_DIR = path.join(REPO_ROOT, 'zips');
const RAW_BASE_URL =
  'https://raw.githubusercontent.com/ClaireCJS/clairecjs_bat/main/BAT-and-UTIL-files-1/antigravity_plugins';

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

async function copyRuntimeOnly(src, dst) {
  const stat = await fs.stat(src);
  if (stat.isDirectory()) {
    await fs.mkdir(dst, { recursive: true });
    for (const item of await fs.readdir(src, { withFileTypes: true })) {
      if (item.name.endsWith('.bak')) continue;
      await copyRuntimeOnly(path.join(src, item.name), path.join(dst, item.name));
    }
  } else {
    await fs.mkdir(path.dirname(dst), { recursive: true });
    await fs.copyFile(src, dst);
  }
}

async function createZipFromPlugin(pluginName, pluginRoot) {
  await fs.mkdir(ZIPS_DIR, { recursive: true });
  const stageParent = await fs.mkdtemp(path.join(ZIPS_DIR, `.stage-${pluginName}-`));
  const stageDir = path.join(stageParent, pluginName);
  const zipPath = path.join(ZIPS_DIR, `${pluginName}.zip`);

  try {
    for (const rel of RUNTIME_ITEMS) {
      const src = path.join(pluginRoot, rel);
      if (await exists(src)) {
        await copyRuntimeOnly(src, path.join(stageDir, rel));
      }
    }
    const itemsToZip = [];
    for (const rel of RUNTIME_ITEMS) {
      if (await exists(path.join(stageDir, rel))) itemsToZip.push(rel);
    }
    if (await exists(zipPath)) {
      await fs.unlink(zipPath);
    }
    execFileSync('tar.exe', ['-a', '-cf', zipPath, '-C', stageDir, ...itemsToZip], {
      stdio: 'inherit',
      windowsHide: true,
    });
    const zipBytes = await fs.readFile(zipPath);
    const sha256 = crypto.createHash('sha256').update(zipBytes).digest('hex');
    console.log(`[${pluginName}] Built zips/${pluginName}.zip (${zipBytes.length} bytes, sha256=${sha256.slice(0, 12)}...)`);
    return { zipPath, sha256 };
  } finally {
    await fs.rm(stageParent, { recursive: true, force: true }).catch(() => {});
  }
}

async function buildPlugin(pluginName) {
  const pluginRoot = path.join(PLUGINS_DIR, pluginName);
  const srcDir = path.join(pluginRoot, 'src');
  const outDir = path.join(pluginRoot, 'bundle');

  const appJsPath = path.join(srcDir, 'app.js');
  const appCssPath = path.join(srcDir, 'app.css');
  const serverPath = path.join(srcDir, 'server.mjs');
  const manifestPath = path.join(pluginRoot, 'plugin.json');

  if (!(await exists(manifestPath)) || !(await exists(serverPath))) {
    console.log(`Skipping ${pluginName} (missing plugin.json or src/server.mjs)`);
    return null;
  }

  const manifest = JSON.parse(await fs.readFile(manifestPath, 'utf8'));
  const title = `${manifest.displayName || pluginName} Launcher`;

  await fs.mkdir(outDir, { recursive: true });

  // 1. Build self-contained single-file MCP App HTML UI
  if ((await exists(appJsPath)) && (await exists(appCssPath))) {
    const uiOut = await esbuild.build({
      entryPoints: [appJsPath],
      bundle: true,
      minify: true,
      format: 'iife',
      target: ['es2022'],
      write: false,
      absWorkingDir: REPO_ROOT,
    });

    const jsCode = uiOut.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
    const cssCode = (await fs.readFile(appCssPath, 'utf8')).replace(/<\/style/gi, '<\\/style');

    const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>${title}</title>
  <style>${cssCode}</style>
</head>
<body>
  <div id="app"></div>
  <script>${jsCode}</script>
</body>
</html>
`;
    const htmlOutPath = path.join(outDir, 'app.html');
    await fs.writeFile(htmlOutPath, html, 'utf8');
    console.log(`[${pluginName}] Built bundle/app.html (${Buffer.byteLength(html, 'utf8')} bytes)`);
  }

  // 2. Build self-contained single-file MCP server (zero node_modules required at runtime)
  const serverOutPath = path.join(outDir, 'server.mjs');
  await esbuild.build({
    entryPoints: [serverPath],
    outfile: serverOutPath,
    bundle: true,
    minify: false,
    platform: 'node',
    format: 'esm',
    target: ['node20'],
    absWorkingDir: REPO_ROOT,
    banner: {
      js: [
        "import { createRequire as __bundleCreateRequire } from 'node:module';",
        'const require = __bundleCreateRequire(import.meta.url);',
      ].join('\n'),
    },
  });

  const serverStat = await fs.stat(serverOutPath);
  console.log(`[${pluginName}] Built bundle/server.mjs (${serverStat.size} bytes)`);

  // 3. Package runtime-only zip archive for marketplace.json
  const { sha256 } = await createZipFromPlugin(pluginName, pluginRoot);
  return {
    name: manifest.name || pluginName,
    version: manifest.version || '1.0.0',
    description: manifest.description || '',
    source: {
      url: `${RAW_BASE_URL}/zips/${pluginName}.zip`,
      sha256,
    },
  };
}

const requested = process.argv.slice(2);
const entries = await fs.readdir(PLUGINS_DIR, { withFileTypes: true });
const pluginNames = entries
  .filter((e) => e.isDirectory())
  .map((e) => e.name)
  .filter((name) => requested.length === 0 || requested.includes(name))
  .sort();

if (pluginNames.length === 0) {
  console.error('No matching plugins found under plugins/');
  process.exit(1);
}

const catalogPlugins = [];
for (const name of pluginNames) {
  const entry = await buildPlugin(name);
  if (entry) catalogPlugins.push(entry);
}

// Update marketplace.json only on full build
if (requested.length === 0) {
  const marketplace = {
    name: 'clairecjs-antigravity-plugins',
    interface: {
      displayName: 'ClaireCJS Antigravity Plugins',
    },
    plugins: catalogPlugins,
  };
  await fs.writeFile(
    path.join(REPO_ROOT, 'marketplace.json'),
    `${JSON.stringify(marketplace, null, 2)}\n`,
    'utf8',
  );
  console.log(`Updated marketplace.json (${catalogPlugins.length} plugins)`);
}
