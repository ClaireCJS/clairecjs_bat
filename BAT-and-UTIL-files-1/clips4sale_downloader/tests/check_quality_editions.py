"""Offline checks for quality-title grouping and explicit local cleanup approval."""
import sys
from pathlib import Path
import tempfile
from unittest.mock import patch, Mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

assert d.title_key('Example (720p - EN sub)') == d.title_key('Example (1080p - EN sub)')
assert d.title_key('Example Part 1 720p') != d.title_key('Example Full 1080p')
root = Path(tempfile.mkdtemp(prefix='c4sdl-editions-'))
low = root / 'Studio - Category - Example (720p).mp4'
high = root / 'Studio - Category - Example (1080p).mp4'
for path in (low, high):
    path.write_bytes(b'fixture')

def probe(path, executable):
    height = 1080 if path == high else 720
    return {'width': height*16//9, 'height': height, 'duration': 20.0}

manifest = dict(bytes=7, duration=20, width=1920, height=1080,
                sha256='fixture', content_hash='fixture', mtime_ns=high.stat().st_mtime_ns,
                verified_at='fixture')
recycle = Mock()
with patch.object(d, 'PRIVATE_DATABASE_PATH', root / 'absent.db'), \
     patch.object(d, 'probe_video', side_effect=probe), \
     patch.object(d, 'verify_saved_file', return_value=manifest), \
     patch('send2trash.send2trash', recycle):
    d.kill_redundant_videos(root, 'ffprobe', 'ffmpeg', input_fn=lambda prompt: 'n')
    recycle.assert_not_called()
    third = root / 'Studio - Category - Example (480p).mp4'
    third.write_bytes(b'fixture')
    approve = Mock(return_value='')
    d.kill_redundant_videos(root, 'ffprobe', 'ffmpeg', input_fn=approve)
    approve.assert_called_once()
    assert recycle.call_count == 2
    assert {call.args[0] for call in recycle.call_args_list} == {str(low), str(third)}
    recycle.reset_mock()
    third.rename(root / 'excluded.fixture')
    d.kill_redundant_videos(root, 'ffprobe', 'ffmpeg', input_fn=lambda prompt: '')
    recycle.assert_called_once_with(str(low))
    recycle.reset_mock()
    with patch.object(d, 'probe_video', side_effect=lambda path, exe:
                      {**probe(path, exe), 'duration': 40 if path == high else 20}):
        d.kill_redundant_videos(root, 'ffprobe', 'ffmpeg', input_fn=lambda prompt: 'y')
    recycle.assert_not_called()
print('Quality normalization, confirmation and duration safeguards passed')
