"""Read the last hardware timing measurement beside the Waveshare advance control."""
import json,math

def load_last_test(root):
    path=root/'runtime/logs/waveshare-last-timing.json'
    try:
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        for key in ('advance_ms','intrinsic_p95_ms','raw_p95_ms'):
            if not math.isfinite(float(data[key])):return None
        return data
    except (OSError,ValueError,KeyError,TypeError):return None
