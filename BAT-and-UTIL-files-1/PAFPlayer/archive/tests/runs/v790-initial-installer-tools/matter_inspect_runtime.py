"""Download the private Node runtime and prepare the initial pinned npm lockfile."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import urllib.request
import zipfile

root = Path(__file__).resolve().parents[1]
version = '22.23.5'
name = f'node-v{version}-win-x64.zip'
folder = root / 'runtime' / 'node'
folder.mkdir(parents=True, exist_ok=True)
archive = folder / name
checksums = urllib.request.urlopen(f'https://nodejs.org/dist/v{version}/SHASUMS256.txt', timeout=60).read().decode()
expected = next(line.split()[0] for line in checksums.splitlines() if line.split()[-1] == name)
if not archive.exists():
    with archive.open('xb') as target, urllib.request.urlopen(f'https://nodejs.org/dist/v{version}/{name}', timeout=60) as source:
        while chunk := source.read(1024 * 1024): target.write(chunk)
assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected
node = folder / name[:-4] / 'node.exe'
if not node.exists():
    with zipfile.ZipFile(archive) as source: source.extractall(folder)
print('Node', subprocess.check_output([str(node), '--version'], text=True).strip(), 'ZIP bytes', archive.stat().st_size, 'sha256', expected, flush=True)
integration = root / 'integrations' / 'matter'
env = dict(os.environ, PATH=str(node.parent) + os.pathsep + os.environ.get('PATH',''), npm_config_cache=str(root/'runtime'/'matter'/'npm-cache'))
subprocess.run([str(node), str(node.parent/'node_modules'/'npm'/'bin'/'npm-cli.js'), 'install', '--package-lock-only', '--ignore-scripts', '--no-audit', '--no-fund'], cwd=integration, env=env, check=True)
stage = root/'runtime'/'matter'/'0.18.1'
stage.mkdir(parents=True, exist_ok=True)
for name in ('package.json','package-lock.json'):
    path=stage/name
    if not path.exists(): path.write_bytes((integration/name).read_bytes())
subprocess.run([str(node), str(node.parent/'node_modules'/'npm'/'bin'/'npm-cli.js'), 'ci', '--omit=dev', '--ignore-scripts', '--no-audit', '--no-fund'], cwd=stage, env=env, check=True)
print('Installed', flush=True)
