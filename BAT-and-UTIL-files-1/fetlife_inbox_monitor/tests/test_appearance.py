import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('monitor', Path(__file__).resolve().parents[1] / 'src/fetlife_inbox_monitor.py')
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)


class Appearance(unittest.TestCase):
    def test_gender_categories(self):
        self.assertTrue(monitor.female('Woman'))
        self.assertTrue(monitor.male('Man'))
        self.assertTrue(monitor.male('M'))
        self.assertFalse(monitor.male('Woman'))
        self.assertFalse(monitor.female('Man'))

    def test_private_data_never_persists(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fetlife-inbox-monitor-appearance.ini'
            values = dict(monitor.APPEARANCE_DEFAULTS)
            values['sender_name'] = 'PRIVATE_SENTINEL'
            monitor.save_appearance(path, values)
            self.assertNotIn('PRIVATE_SENTINEL', path.read_text(encoding='utf-8'))
            self.assertEqual(monitor.appearance_from_ini(path), monitor.APPEARANCE_DEFAULTS)
            values['intensity_percent'] = '65'
            monitor.save_appearance(path, values)
            backups = list(Path(directory).glob('*.replaced-by-chatgpt*.bak'))
            self.assertEqual(len(backups), 1)
            self.assertIn('30', backups[0].read_text(encoding='utf-8'))
            self.assertEqual(monitor.appearance_from_ini(path)['intensity_percent'], '65')

    def test_invalid_values_revert_to_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'appearance.ini'
            path.write_text('[Appearance]\npulse_seconds = nan\n', encoding='utf-8')
            self.assertEqual(monitor.appearance_from_ini(path), monitor.APPEARANCE_DEFAULTS)

    def test_legacy_rate_migrates_to_each_gender(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'appearance.ini'
            path.write_text('[Appearance]\npulse_seconds = 0.5\n', encoding='utf-8')
            values = monitor.appearance_from_ini(path)
            self.assertEqual([values[key] for key in ('woman_pulse_seconds', 'man_pulse_seconds', 'other_pulse_seconds')], ['0.5'] * 3)

    def test_rates_are_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'appearance.ini'
            values = dict(monitor.APPEARANCE_DEFAULTS, woman_pulse_seconds='0.5', man_pulse_seconds='3.2', other_pulse_seconds='7.0')
            monitor.save_appearance(path, values)
            self.assertEqual(monitor.appearance_from_ini(path), values)


if __name__ == '__main__':
    unittest.main(verbosity=2)
