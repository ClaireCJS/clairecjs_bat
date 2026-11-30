"""Embed optional Matter source assets and synchronize the single-file player."""
from pathlib import Path
import ast
import hashlib
import shutil
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]


def replace(path, data):
    if path.read_bytes() == data: return
    backup = path.with_name(path.name+datetime.now().strftime('.bak.%Y%m%d%H%M.replaced-by-chatgpt.bak'))
    number = 0; candidate = backup
    while candidate.exists():
        number += 1; candidate = backup.with_name(backup.stem+f' ({number})'+backup.suffix)
    shutil.copy2(path,candidate)
    assert hashlib.sha256(path.read_bytes()).digest() == hashlib.sha256(candidate.read_bytes()).digest()
    path.write_bytes(data)


def build():
    module = ROOT/'src/PAFPlayer_matter.py'
    source = module.read_text(encoding='utf-8-sig')
    assets = {}
    for name in ('bridge.js','commands.json','package.json','package-lock.json','install-matter.bat','start-matter.bat','stop-matter.bat','THIRD-PARTY-NOTICES.txt'):
        assets[name] = (ROOT/'integrations/matter'/name).read_text(encoding='utf-8-sig')
    lines = source.splitlines(keepends=True)
    for i,line in enumerate(lines):
        if line.startswith('ASSETS = '): lines[i] = 'ASSETS = '+repr(assets)+'\n'; break
    replace(module,''.join(lines).encode('utf-8'))
    player = ROOT/'PAFPlayer.py'; text = player.read_bytes().decode('utf-8-sig')
    newline = '\r\n' if '\r\n' in text else '\n'
    for name in ('PAFPlayer_matter','PAFPlayer_matter_ui'):
        if f"_PAF_BUNDLED_SOURCES['{name}'] = " not in text:
            marker = 'class _PAFBundledFeatures('
            text = text.replace(marker,f"_PAF_BUNDLED_SOURCES['{name}'] = ''"+newline+newline+marker,1)
    replace(player,text.encode('utf-8'))
    from sys import path
    path.insert(0,str(ROOT/'tests'))
    from sync_embedded_modules import synchronize
    # synchronize writes only after the verified sibling backup above.
    synchronize(['PAFPlayer_matter','PAFPlayer_matter_ui','PAFPlayer_workflows','PAFPlayer_web_workflows','PAFPlayer_workflows_ui','PAFPlayer_instance'])
    ast.parse(player.read_text(encoding='utf-8-sig'))
    print('Embedded Matter assets and synchronized six feature modules.')


if __name__ == '__main__': build()
