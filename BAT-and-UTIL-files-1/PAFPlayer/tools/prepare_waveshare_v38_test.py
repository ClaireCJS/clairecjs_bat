"""Create the v38 hardware regression test, retaining the v37 test and report."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]/'integrations/waveshare-7b'
source = (root/'tests/test_v37_timing_scanout.py').read_text(encoding='utf-8')
source = source.replace('v37','v38').replace('1.0.37','1.0.38').replace('37000','38000').replace('37001','38001')
anchor = '        started = time.monotonic(); visit = 38001'
assert source.count(anchor) == 1
source = source.replace(anchor, '''        port.write(b'PAF_LAYOUT_TEST\\n')
        until = time.monotonic()+20
        while time.monotonic()<until:
            validation = read_line()
            if validation.startswith('PAFLAYOUT'):
                assert validation == 'PAFLAYOUT mismatches=0', validation
                print(validation, flush=True)
                break
        else: raise RuntimeError('Layout reference comparison did not finish')
'''+anchor)
target = root/'tests/test_v38_timing_scanout.py'
if target.exists(): raise FileExistsError(target)
target.write_text(source, encoding='utf-8', newline='\n')
