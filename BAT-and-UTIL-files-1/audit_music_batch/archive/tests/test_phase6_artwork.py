"""Synthetic artwork and silent audio only; never access the music library."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

from PIL import Image, ImageDraw


program = Path(os.environ.get("AUDIT_PHASE6_PROGRAM", r"C:\BAT\audit_music_batch\audit_music_batch.py"))
spec = importlib.util.spec_from_file_location("audit_phase6_under_test", program)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


def by_category(report, category):
    return [row for row in report["findings"] if row["category"] == category]


class ArtworkAuditTests(unittest.TestCase):
    def setUp(self):
        self.fixture = Path(tempfile.mkdtemp(prefix="audit_phase6_synthetic_"))
        self.root = self.fixture / "scope"
        self.root.mkdir()
        self.wave = self.fixture / "silence.wav"
        with wave.open(str(self.wave), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(8000)
            wav.writeframes(bytes(16000))
        for attr, value in {
            "remembered_no_database_path": self.fixture / "choices.sqlite3",
            "render_artwork_preview": "Synthetic preview",
        }.items():
            mocked = patch.object(audit, attr, return_value=value)
            mocked.start()
            self.addCleanup(mocked.stop)

    def image(self, relative, size=(128, 128), variant=0, fmt="PNG"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        w, h = size
        colors = [
            ((18, 31, 210), (218, 220, 24)),
            ((240, 25, 155), (20, 209, 110)),
            ((235, 24, 21), (9, 40, 34)),
        ]
        background, foreground = colors[variant]
        image = Image.new("RGB", size, background)
        ImageDraw.Draw(image).rectangle((w // 6, h // 5, w * 4 // 5, h * 3 // 5), fill=foreground)
        image.save(path, format=fmt)
        return path

    def track(self, relative, picture=None, *, album="Synthetic Album"):
        audio = self.root / relative
        audio.parent.mkdir(parents=True, exist_ok=True)
        command = ["flac", "--silent", "--tag=ARTIST=Synthetic", f"--tag=ALBUM={album}",
                   "--tag=DATE=2020", "--tag=TITLE=Fixture"]
        if picture:
            command.append(f"--picture=3|image/png|Cover||{picture}")
        subprocess.run([*command, "-o", str(audio), str(self.wave)], check=True, capture_output=True)
        return audio

    def scan(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return audit.BatchAudit(self.root).audit(embed_lyrics_first=False)

    def review(self, report, key):
        report = dict(report, findings=by_category(report, "replace_differing_front_art"))
        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = audit.interactive_apply(report, use_color=False, key_reader=key)
        return result["decisions"], output.getvalue()

    def test_track_sidecar_first_and_folder_cover_for_other_tracks(self):
        prefix = "Synthetic/2020 - Album"
        single = self.image(f"{prefix}/01_Single.png", variant=1)
        cover = self.image(f"{prefix}/cover.png")
        first = self.track(f"{prefix}/01_Single.flac")
        second = self.track(f"{prefix}/02_Album Track.flac")
        report = self.scan()
        pending = {row["path"]: row for row in by_category(report, "missing_embedded_art")}
        self.assertEqual(str(single.relative_to(self.root)), pending[str(first.relative_to(self.root))]["details"]["sidecars"][0])
        self.assertEqual(str(cover.relative_to(self.root)), pending[str(second.relative_to(self.root))]["details"]["sidecars"][0])
        for audio, selected in ((first, single), (second, cover)):
            audit.apply_art(audio)
            actual = audit.inspect_artwork_bytes(audit.embedded_pictures(audio)[0][0])
            self.assertTrue(audit.artwork_images_match(actual, audit.inspect_artwork_path(selected)))

    def test_resolution_protection_and_reencoding_not_a_different_cover(self):
        larger = self.image("source-large.png", size=(320, 320))
        smaller = self.image("Smaller.png", size=(160, 160), variant=1)
        audio = self.track("Smaller.flac", larger)
        self.image("Same.jpg", size=(160, 160), fmt="JPEG")
        self.track("Same.flac", larger)
        before = audio.read_bytes()
        report = self.scan()
        retained = by_category(report, "retained_embedded_art_resolution")
        self.assertEqual(["Smaller.flac"], [f["path"] for f in retained])
        self.assertIn(f"{smaller.stat().st_size:,} bytes", retained[0]["message"])
        self.assertEqual([], by_category(report, "replace_differing_front_art"))
        self.assertEqual(before, audio.read_bytes())

    def test_mixed_release_folder_does_not_inherit_an_unverified_cover(self):
        folder = "Synthetic/2020 - Mixed"
        self.image(f"{folder}/cover.png")
        track_specific = self.image(f"{folder}/01_Single.png", variant=1)
        first = self.track(f"{folder}/01_Single.flac", album="First Release")
        second = self.track(f"{folder}/02_Other.flac", album="Other Release")
        report = self.scan()
        pending = {row["path"]: row for row in by_category(report, "missing_embedded_art")}
        self.assertEqual([str(track_specific.relative_to(self.root))],
                         pending[str(first.relative_to(self.root))]["details"]["sidecars"])
        self.assertEqual([], pending[str(second.relative_to(self.root))]["details"]["sidecars"])

    def test_approval_shows_both_images_and_rewrites_only_with_backup(self):
        source = self.image("source.png", size=(90, 90))
        sidecar = self.image("Song.png", size=(180, 180), variant=2)
        track = self.track("Song.flac", source)
        before = track.read_bytes()
        report = self.scan()
        needs_review = by_category(report, "replace_differing_front_art")
        self.assertEqual(1, len(needs_review))
        decisions, output = self.review(report, lambda: "n")
        self.assertTrue(decisions[0]["skipped"])
        self.assertEqual(before, track.read_bytes())
        for image, dims in ((source, "90×90"), (sidecar, "180×180")):
            self.assertIn(f"{dims}, {image.stat().st_size:,} bytes", output)
        approved, _ = self.review(report, lambda: "y")
        self.assertTrue(approved[0]["applied"], approved)
        backup = next(Path(a.removeprefix("backup:")) for a in approved[0]["actions"] if a.startswith("backup:"))
        self.assertEqual(before, backup.read_bytes())
        self.assertEqual(sidecar.read_bytes(), audit.embedded_pictures(track)[0][0])
        self.assertEqual([], by_category(self.scan(), "replace_differing_front_art"))

    def test_stale_approval_does_not_write(self):
        source = self.image("source.png")
        sidecar = self.image("Song.png", variant=1)
        alternative = self.image("other.png", variant=2)
        track = self.track("Song.flac", source)
        before = track.read_bytes()

        def change_candidate():
            audit.backup_before_inline_replacement(sidecar)
            sidecar.write_bytes(alternative.read_bytes())
            return "y"

        decisions, _ = self.review(self.scan(), change_candidate)
        self.assertIn("changed during review", decisions[0]["error"])
        self.assertEqual(before, track.read_bytes())

    def test_review_only_format_blank_and_album_outliers(self):
        majority = self.image("regular.png")
        alternate = self.image("alternate.png", variant=1)
        self.image("Wrong.jpg", fmt="PNG")
        blank = self.root / "blank.png"
        Image.new("RGB", (128, 128), "white").save(blank)
        self.track("Blank.flac", blank)
        for prefix in ("Artist/2020 - Coherent", "Artist/C - Synthetic",
                       "Artist/2020 - Set [compilation]", "COMPILATIONS/2020 - Set",
                       "Artist/2020 - Per-track edition"):
            for index, picture in enumerate([majority, majority, alternate], 1):
                self.track(f"{prefix}/{index:02d}_Song.flac", picture)
        self.image("Artist/2020 - Per-track edition/03_Song.png", variant=1)
        report = self.scan()
        mismatches = by_category(report, "artwork_format_extension_mismatch")
        self.assertEqual(["Wrong.jpg"], [row["path"] for row in mismatches])
        blanks = by_category(report, "artwork_placeholder")
        self.assertEqual({"blank.png", "Blank.flac"}, {row["path"] for row in blanks})
        outliers = by_category(report, "album_artwork_outlier")
        self.assertEqual([str(Path("Artist/2020 - Coherent/03_Song.flac"))], [f["path"] for f in outliers])
        self.assertTrue(all(f.get("code") is None for f in mismatches + blanks + outliers))

    def test_compacting_multiple_pictures_does_not_substitute_sidecar(self):
        front = self.image("front.png", size=(320, 320))
        back = self.image("back.png", variant=1)
        self.image("Song.png", size=(64, 64), variant=2)
        track = self.track("Song.flac", front)
        audit.backup_before_inline_replacement(track)
        source = audit.FLAC(track)
        extra = audit.Picture()
        extra.type, extra.mime, extra.data = 4, "image/png", back.read_bytes()
        source.add_picture(extra)
        source.save()
        self.assertEqual(2, len(audit.embedded_pictures(track)))
        actions = audit.apply_art(track)
        self.assertIn("retained_preferred_embedded_art", actions)
        self.assertEqual([front.read_bytes()], [p[0] for p in audit.embedded_pictures(track)])

    def test_mp3_front_comparison_and_approval(self):
        from mutagen.id3 import APIC, ID3

        front = self.image("front.png", size=(120, 120))
        sidecar = self.image("Song.png", size=(200, 200), variant=2)
        track = self.root / "Song.mp3"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(self.wave),
                        "-c:a", "libmp3lame", str(track)], check=True, capture_output=True)
        tags = ID3(track)
        tags.add(APIC(encoding=3, mime="image/png", type=3, desc="Front", data=front.read_bytes()))
        audit.backup_before_inline_replacement(track)
        tags.save(track)
        decisions, _ = self.review(self.scan(), lambda: "y")
        self.assertTrue(decisions[0]["applied"], decisions)
        self.assertEqual(sidecar.read_bytes(), audit.embedded_pictures(track)[0][0])
        self.assertFalse(by_category(self.scan(), "replace_differing_front_art"))


if __name__ == "__main__":
    unittest.main()
