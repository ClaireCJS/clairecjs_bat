"""Enable optional VSYNC telemetry in the ESP-IDF 5.5 RGB driver."""
import argparse
from datetime import datetime
import hashlib
import os
from pathlib import Path
import shutil

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--idf-root', type=Path, default=os.environ.get('IDF_PATH'))
args = parser.parse_args()
if not args.idf_root:
    parser.error('Set IDF_PATH or supply --idf-root')
path = args.idf_root/'components/esp_lcd/rgb/esp_lcd_panel_rgb.c'
data = path.read_bytes()
source = data.decode('utf-8-sig')
if 'paf_rgb_frame_probe' not in source:
    anchor = 'static IRAM_ATTR void lcd_rgb_panel_try_restart_transmission(esp_rgb_panel_t *panel)'
    condition = '    if (panel->bb_eof_count < panel->expect_eof_count) {'
    if source.count(anchor) != 1 or source.count(condition) != 1:
        raise RuntimeError('Unrecognized RGB driver; no modification made')
    source = source.replace(anchor, 'extern void paf_rgb_frame_probe(unsigned completed, unsigned expected) __attribute__((weak));\n'+anchor)
    source = source.replace(condition, '    if (paf_rgb_frame_probe) paf_rgb_frame_probe(panel->bb_eof_count, panel->expect_eof_count);\n'+condition)
    backup = path.with_name(path.name+datetime.now().strftime('.bak.%Y%m%d%H%M.replaced-by-chatgpt.bak'))
    original_backup = backup
    number = 0
    while backup.exists():
        number += 1
        backup = original_backup.with_name(original_backup.stem+f' ({number})'+original_backup.suffix)
    shutil.copy2(path, backup)
    if hashlib.sha256(backup.read_bytes()).digest() != hashlib.sha256(data).digest():
        raise RuntimeError('Backup verification failed')
    path.write_text(source, encoding='utf-8', newline='\n')
print('Optional RGB frame probe is enabled. Build with CONFIG_LCD_RGB_RESTART_IN_VSYNC=n.')
