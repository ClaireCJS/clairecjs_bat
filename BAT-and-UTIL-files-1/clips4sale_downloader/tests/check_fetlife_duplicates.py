import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modes.fetlife import report_duplicate_images

folder = Path(tempfile.mkdtemp(prefix='fetlife-duplicates-'))
for name, content in [('u@fetlife_a.jpg', b'abc'), ('u@fetlife_b.jpg', b'abc'),
                      ('u@fetlife_c.jpg', b'xyz'), ('other@fetlife_a.jpg', b'abc')]:
    (folder / name).write_bytes(content)
panel = SimpleNamespace(log=lambda *_: None, transfer_progress=lambda *_: None)
groups = report_duplicate_images(folder, 'u', panel)
assert len(groups) == 1 and len(groups[0]) == 2
assert len(list(folder.iterdir())) == 4
print('FetLife duplicate detection, account scope and preservation passed')
