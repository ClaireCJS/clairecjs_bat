"""Synthetic integration tests against the installed auditor; never scan music."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import wave

PROGRAM = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("installed_audit_e2e", PROGRAM)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class SyntheticAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not audit.FLAC:
            raise unittest.SkipTest("Mutagen FLAC support is unavailable")
        cls.root = Path(tempfile.mkdtemp(prefix="audit_phase123_synthetic_"))
        cls.album = cls.root / "Synthetic Artist" / "2020 - Synthetic Album"
        cls.album.mkdir(parents=True)
        wav = cls.root / "source.wav"
        with wave.open(str(wav), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(8000)
            stream.writeframes(b"\x00\x00" * 8000)
        for number in (1, 3):
            target = cls.album / f"{number:02d}_Synthetic {number}.flac"
            subprocess.run(["flac", "--silent", "-o", str(target), str(wav)],
                           check=True, capture_output=True)
            audio = audit.FLAC(target)
            audio["title"] = f"Synthetic {number}"
            audio["artist"] = "Synthetic Artist"
            audio["album"] = "Synthetic Album"
            audio["tracknumber"] = str(number)
            audio["genre"] = "Test"
            audio.save()
        (cls.album / "01_Synthetic 1.lrc").write_text(
            "[00:00.10]synthetic line\n[00:04.00]outside duration\n", encoding="utf-8"
        )
        (cls.album / "stray.lrc").write_text("[00:00.10]stray\n", encoding="utf-8")

    def test_scan_finds_gap_bad_timing_and_orphan_without_modification(self):
        before = audit.folder_file_states(self.root)
        report = audit.BatchAudit(self.root).audit(embed_lyrics_first=False)
        after = audit.folder_file_states(self.root)
        self.assertEqual(before, after)
        categories = {f["category"] for f in report["findings"]}
        self.assertIn("missing_album_tracks", categories)
        self.assertIn("lyric_sidecar_review", categories)
        self.assertIn("orphan_lyric_sidecar", categories)
        coverage = report["check_coverage"]
        self.assertGreaterEqual(coverage["audio_read_ok"], 2)
        self.assertGreaterEqual(coverage["lyric_needs_review"], 1)

    def test_subfolder_rename_from_interactive_review_and_rescan(self):
        report = audit.BatchAudit(self.root).audit(embed_lyrics_first=False)
        gap = next(f for f in report["findings"] if f["category"] == "missing_album_tracks")
        def scan():
            fresh = audit.BatchAudit(self.root).audit(embed_lyrics_first=False)
            fresh["findings"] = [f for f in fresh["findings"]
                                 if f["category"] == "missing_album_tracks"]
            return fresh
        with mock.patch.object(audit, "RememberedNoStore"):
            verification, result, state = audit.fresh_convergence_passes(
                {"findings": []}, {"decisions": []}, scan,
                lambda found: audit.interactive_apply(found, use_color=False, key_reader=lambda: "i"),
                max_passes=3)
        self.assertEqual("settled", state)
        self.assertEqual([], verification["findings"])
        self.assertTrue(result["applied_codes"])
        renamed = self.album.with_name(self.album.name + " [incomplete]")
        self.assertTrue(renamed.is_dir())
        self.assertFalse(self.album.exists())
        fresh = audit.BatchAudit(self.root).audit(embed_lyrics_first=False)
        self.assertNotIn("missing_album_tracks", {f["category"] for f in fresh["findings"]})
        self.assertTrue((renamed / "01_Synthetic 1.lrc").is_file())
        self.__class__.album = renamed

    @classmethod
    def tearDownClass(cls):
        # Preserve generated fixtures; never use tempfile's permanent deletion.
        print(f"Synthetic fixtures retained: {cls.root}")


if __name__ == "__main__":
    unittest.main()
