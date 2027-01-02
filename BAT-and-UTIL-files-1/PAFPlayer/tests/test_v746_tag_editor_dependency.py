import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import uuid

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT/'src') not in sys.path:
    sys.path.insert(0, str(ROOT/'src'))
import PAFPlayer_taglib as taglib
spec=importlib.util.spec_from_file_location('tag_setup',ROOT/'src/PAFPlayer_playlist_window.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class DependencyTests(unittest.TestCase):
    def setUp(self):
        self.root=ROOT/'tests/runs'/('v747-'+uuid.uuid4().hex)

    def test_existing_runtime_requires_no_download(self):
        with patch('urllib.request.urlopen') as download:
            lib = module.load_taglib()
            self.assertIsNotNone(lib)
            download.assert_not_called()

    def test_missing_taglib_dll_raises_actionable_error_without_download(self):
        missing = self.root / 'tag_c.dll'
        with patch.object(taglib, '_TAGLIB_HANDLE', None), \
             patch.object(taglib, '_TAGLIB_LOADED_PATH', None), \
             patch.object(taglib, 'taglib_dll_candidates', return_value=[missing]), \
             patch('urllib.request.urlopen') as download:
            with self.assertRaisesRegex(RuntimeError, 'build_taglib_dll.py'):
                module.load_taglib()
            download.assert_not_called()
        self.assertFalse(self.root.exists())
