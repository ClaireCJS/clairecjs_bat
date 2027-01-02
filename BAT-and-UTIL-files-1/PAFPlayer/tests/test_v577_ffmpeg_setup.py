"""Private FFmpeg setup is explicit, hash-checked, path-safe, and self-bootstrapping."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import PAFPlayer_ffmpeg_setup as setup


def make_zip(entries):
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return output.getvalue()


class FFmpegSetupTests(unittest.TestCase):
    def test_explicit_consent_precedes_network_and_disk_changes(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw) / 'private'
            with self.assertRaises(InterruptedError):
                setup.install('https://example.test/ffmpeg.zip', 'a' * 64,
                              confirm=lambda _prompt: 'NO',
                              opener=lambda *_a, **_kw: self.fail('opened without consent'), root=root)
            self.assertFalse(root.exists())

    def test_validated_zip_is_installed_privately_and_rescanned(self):
        data = make_zip({'ffmpeg-package/bin/ffmpeg.exe': b'ffmpeg',
                         'ffmpeg-package/bin/ffplay.exe': b'ffplay',
                         'ffmpeg-package/bin/ffprobe.exe': b'ffprobe',
                         'ffmpeg-package/LICENSE.txt': b'license'})
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as raw, patch.object(setup, '_version', return_value='ffmpeg version test'):
            root = Path(raw) / 'support'
            opened = []
            def opener(url, timeout):
                opened.append(url)
                return io.BytesIO(data)
            result = setup.install('https://example.test/build.zip', digest,
                                   confirm=lambda _prompt: 'YES', opener=opener, root=root)
            self.assertEqual(1, len(opened))
            self.assertEqual('ffmpeg version test', result['version'])
            bin_dir = Path(result['path'])
            self.assertEqual(b'ffmpeg', (bin_dir / 'ffmpeg.exe').read_bytes())
            self.assertEqual(b'ffplay', (bin_dir / 'ffplay.exe').read_bytes())
            self.assertEqual(digest, json.loads((root / digest / 'manifest.json').read_text())['sha256'])
            self.assertEqual(bin_dir / 'ffmpeg.exe', setup.private_binary('ffmpeg', root))
            second = setup.install('https://example.test/build.zip', digest,
                                   confirm=lambda _prompt: 'YES', opener=opener, root=root)
            self.assertTrue(second['already_installed'])
            self.assertEqual(1, len(opened))

    def test_zip_path_escape_is_rejected(self):
        data = make_zip({'../outside.exe': b'bad'})
        with tempfile.TemporaryDirectory() as raw:
            archive = Path(raw) / 'archive.zip'
            archive.write_bytes(data)
            with self.assertRaises(ValueError):
                setup._safe_extract(archive, Path(raw) / 'payload')
            self.assertFalse((Path(raw).parent / 'outside.exe').exists())

    def test_source_requires_https_and_complete_digest(self):
        for source, digest in [('http://example.test/build.zip', 'a' * 64),
                               ('https://user:pass@example.test/build.zip', 'a' * 64),
                               ('https://example.test/build.zip', 'short')]:
            with self.subTest(source=source, digest=digest), self.assertRaises(ValueError):
                setup._validate_source(source, digest)

    def test_parse_lgpl_checksums_prefers_highest_stable_lgpl_and_ignores_gpl(self):
        sample = (
            f"{'1' * 64}  ffmpeg-n10.0-latest-win64-gpl-shared-10.0.zip\n"
            f"{'2' * 64}  ffmpeg-n8.1-latest-win64-lgpl-shared-8.1.zip\n"
            f"{'3' * 64}  ffmpeg-n9.1-latest-win64-lgpl-shared-9.1.zip\n"
            f"{'4' * 64}  ffmpeg-master-latest-win64-lgpl-shared.zip\n"
            f"{'5' * 64}  ffmpeg-n9.1-latest-win64-lgpl-9.1.zip\n"
        )
        url, digest, filename = setup.parse_lgpl_checksums(sample, base_url='https://example.test/latest')
        self.assertEqual('ffmpeg-n9.1-latest-win64-lgpl-shared-9.1.zip', filename)
        self.assertEqual('3' * 64, digest)
        self.assertEqual('https://example.test/latest/ffmpeg-n9.1-latest-win64-lgpl-shared-9.1.zip', url)

        # Fallback to master LGPL shared if no versioned nX.Y release exists.
        master_only = f"{'4' * 64}  ffmpeg-master-latest-win64-lgpl-shared.zip\n"
        _, m_digest, m_name = setup.parse_lgpl_checksums(master_only)
        self.assertEqual('ffmpeg-master-latest-win64-lgpl-shared.zip', m_name)
        self.assertEqual('4' * 64, m_digest)

        # Reject GPL-only checksums manifest.
        gpl_only = f"{'9' * 64}  ffmpeg-n9.1-latest-win64-gpl-shared-9.1.zip\n"
        with self.assertRaises(ValueError):
            setup.parse_lgpl_checksums(gpl_only)

    def test_ensure_ffmpeg_available_skips_when_already_present(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw) / 'support'
            ok = setup.ensure_ffmpeg_available(
                interactive=True,
                confirm=lambda _p: self.fail('should not prompt when already on PATH'),
                opener=lambda *_a, **_kw: self.fail('should not open network'),
                root=root,
                which=lambda name: f'C:\\tools\\{name}.exe',
                output=lambda *_a: None,
            )
            self.assertTrue(ok)
            self.assertFalse(root.exists())

    def test_ensure_ffmpeg_available_respects_decline_and_noninteractive(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw) / 'support'
            # Non-interactive returns False without touching network or disk.
            self.assertFalse(setup.ensure_ffmpeg_available(
                interactive=False,
                opener=lambda *_a, **_kw: self.fail('should not open network'),
                root=root,
                which=lambda _name: None,
                output=lambda *_a: None,
            ))
            # Interactive decline returns False without touching network or disk.
            self.assertFalse(setup.ensure_ffmpeg_available(
                interactive=True,
                confirm=lambda _p: 'n',
                opener=lambda *_a, **_kw: self.fail('should not open network'),
                root=root,
                which=lambda _name: None,
                output=lambda *_a: None,
            ))
            self.assertFalse(root.exists())

    def test_ensure_ffmpeg_available_self_bootstraps_lgpl_on_approval(self):
        payload = make_zip({
            'ffmpeg-n9.1-latest-win64-lgpl-shared-9.1/bin/ffmpeg.exe': b'lgpl-ffmpeg',
            'ffmpeg-n9.1-latest-win64-lgpl-shared-9.1/bin/ffplay.exe': b'lgpl-ffplay',
            'ffmpeg-n9.1-latest-win64-lgpl-shared-9.1/bin/ffprobe.exe': b'lgpl-ffprobe',
            'ffmpeg-n9.1-latest-win64-lgpl-shared-9.1/LICENSE.txt': b'LGPL-2.1',
        })
        digest = hashlib.sha256(payload).hexdigest()
        checksums_txt = f"{digest}  ffmpeg-n9.1-latest-win64-lgpl-shared-9.1.zip\n".encode('utf-8')
        requested = []

        def fake_opener(url, timeout=30):
            requested.append(url)
            if url.endswith('checksums.sha256'):
                return io.BytesIO(checksums_txt)
            if url.endswith('ffmpeg-n9.1-latest-win64-lgpl-shared-9.1.zip'):
                return io.BytesIO(payload)
            raise AssertionError('Unexpected URL: ' + url)

        with tempfile.TemporaryDirectory() as raw, patch.object(setup, '_version', return_value='ffmpeg version n9.1-lgpl'):
            root = Path(raw) / 'support'
            ok = setup.ensure_ffmpeg_available(
                interactive=True,
                confirm=lambda _p: 'y',
                opener=fake_opener,
                root=root,
                which=lambda _name: None,
                output=lambda *_a: None,
            )
            self.assertTrue(ok)
            self.assertEqual(2, len(requested))
            self.assertIsNotNone(setup.private_binary('ffmpeg', root))
            self.assertIsNotNone(setup.private_binary('ffplay', root))
            self.assertIsNotNone(setup.private_binary('ffprobe', root))

    def test_run_cli_zero_args_uses_default_lgpl_installer(self):
        with patch.object(setup, 'install_default_lgpl', return_value={
            'version': 'ffmpeg version n9.1', 'path': r'C:\private\bin', 'sha256': 'a' * 64,
        }) as auto:
            self.assertEqual(0, setup.run_cli([]))
            auto.assert_called_once()


if __name__ == '__main__':
    unittest.main()
