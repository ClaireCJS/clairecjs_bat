import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modes import fetlife

base = Path(tempfile.mkdtemp(prefix='fetlife-move-'))
source = base / 'clips4sale_previews'
source.mkdir()
name = 'Alice@fetlife_202601010000_123_Picture.jpg'
(source / name).write_bytes(b'correct image')
(source / 'other.jpg').write_bytes(b'other')
accounts = base / 'accounts'
destination = accounts / 'Alice@fetlife'
destination.mkdir(parents=True)
(destination / name).write_bytes(b'existing')
history = base / 'history.jsonl'
digest = fetlife.hash_file(source / name)
fetlife.record_history(history, {'key': 'alice:pictures:123', 'file': name, 'sha256': digest})
recycled = []
with patch.dict(os.environ, {'PRN': str(base)}, clear=False), \
     patch('send2trash.send2trash', side_effect=lambda path: recycled.append(path)):
    assert fetlife.review_misplaced_downloads([source], history, lambda _: 'n') == 0
    assert not recycled
    assert fetlife.review_misplaced_downloads([source], history, lambda _: 'y') == 1
assert (destination / name).read_bytes() == b'existing'
newfile = destination / (Path(name).stem + ' (1).jpg')
assert newfile.read_bytes() == b'correct image'
assert fetlife.read_history(history)['alice:pictures:123']['file'] == newfile.name
assert recycled == [str(source / name)]
print('FetLife relocation prompt, verification, collision, history and recycle checks passed')
