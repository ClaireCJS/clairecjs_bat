"""Run the real auditor CLI on a synthetic album and inspect its report."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_cli_fixture", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class RealCliTest(unittest.TestCase):
    def test_read_only_cli_audit_reports_gaps_and_lyric_errors(self):
        root = Path(tempfile.mkdtemp(prefix="audit_cli_synthetic_"))
        music = root / "music"
        folder = music / "Synthetic Artist" / "2020 - Synthetic Album"
        folder.mkdir(parents=True)
        wav = root / "source.wav"
        with wave.open(str(wav), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(8000)
            stream.writeframes(b"\x00\x00" * 8000)
        for number in (1, 3):
            target = folder / f"{number:02d}_Synthetic.flac"
            subprocess.run(["flac", "--silent", "-o", str(target), str(wav)],
                           check=True, capture_output=True)
            tags = audit.FLAC(target)
            tags["title"] = "Synthetic"
            tags["artist"] = "Synthetic Artist"
            tags["album"] = "Synthetic Album"
            tags["tracknumber"] = str(number)
            tags["genre"] = "Test"
            tags.save()
        lyric = folder / "01_Synthetic.lrc"
        lyric.write_text("[00:00.10]synthetic\n[00:05.00]too late\n", encoding="utf-8")
        before = audit.folder_file_states(music)
        output = root / "reports"
        result = subprocess.run(
            [sys.executable, "-B", str(p), str(music), "--no-interactive",
             "--no-embed-lyrics", "--no-silence-check", "--no-review-waveforms",
             "--no-pager", "--no-color", "--write-reports", "--output-dir", str(output)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.DEVNULL, timeout=90,
        )
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        report = json.loads((output / "audit_music_batch_report.json").read_text(encoding="utf-8"))
        categories = {f["category"] for f in report["findings"]}
        self.assertIn("missing_album_tracks", categories)
        self.assertIn("lyric_sidecar_review", categories)
        self.assertEqual(before, audit.folder_file_states(music))
        print(f"Synthetic fixtures retained: {root}")


if __name__ == "__main__":
    unittest.main()
