"""Visual progress is bounded and never changes completed counts."""
from pathlib import Path
from types import SimpleNamespace
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clip4sale_preview_downloader import ProgressPanel

panel = ProgressPanel.__new__(ProgressPanel)
panel.total = SimpleNamespace(n=4, total=10)
panel._eta_samples = [10.0, 10.0, 10.0]
panel._eta_last_update = 100.0
panel._eta_last_was_representative = True
assert panel._visual_progress(100) == 4
assert 4 < panel._visual_progress(105) < 5
assert panel._visual_progress(1000) == 4.9
assert panel.total.n == 4
panel._eta_last_was_representative = False
assert panel._visual_progress(1000) == 4
panel._eta_last_was_representative = True
panel.total.n = 10
assert panel._visual_progress(1000) == 10
panel.total.n = 0
panel._eta_samples.clear()
assert panel._visual_progress(1000) == 0
print('Progress interpolation bounds and count preservation passed.')
