"""A=Always transfers the rest of one selected batch without repeat prompts."""

import contextlib
import io
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

rows = [
    {'scope_key': f'job:{number}', 'listing_url': f'https://fetlife.com/member{number}',
     'status': 'queued'}
    for number in range(3)
]
prompts = []
claims = []
with patch.object(d, 'job_is_reserved', return_value=True), \
     patch.object(d, 'acquire_profile_lease', return_value=None), \
     patch.object(d, 'claim_queue_job', side_effect=lambda key, takeover: claims.append((key, takeover)) or True), \
     patch.object(d, 'job_menu_input', side_effect=lambda prompt: prompts.append(prompt) or 'a'), \
     contextlib.redirect_stdout(io.StringIO()):
    selected = d.reserve_job_selection(rows)
assert selected == rows
assert len(prompts) == 1 and '[A]lways' in prompts[0]
assert claims == [(row['scope_key'], True) for row in rows]
for row in rows:
    d._QUEUE_LEASES.pop(row['scope_key'], None)

# The setting is local to one call; selecting jobs again must ask again.
prompts.clear()
with patch.object(d, 'job_is_reserved', return_value=True), \
     patch.object(d, 'acquire_profile_lease', return_value=None), \
     patch.object(d, 'claim_queue_job', return_value=True), \
     patch.object(d, 'job_menu_input', side_effect=lambda prompt: prompts.append(prompt) or 'n'), \
     contextlib.redirect_stdout(io.StringIO()):
    assert d.reserve_job_selection(rows[:1]) == []
assert len(prompts) == 1
print('A=Always applies to one selected batch and resets for the next')
