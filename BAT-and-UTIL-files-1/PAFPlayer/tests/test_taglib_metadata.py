"""Comprehensive tests for TagLib 2.x metadata, cover art, lyrics, ReplayGain, and safety."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import ctypes
import hashlib
import io
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "taglib"
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import PAFPlayer_taglib as tl
import PAFPlayer_playlist_window as pw


def _make_image_bytes(fmt: str, color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color).save(buf, format=fmt)
    return buf.getvalue()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _count_pictures(path: Path) -> int:
    with tl._open_file(path) as (lib, handle):
        if handle is None:
            return 0
        props = lib.taglib_complex_property_get(handle, b"PICTURE")
        if not props:
            return 0
        try:
            count = 0
            while props[count]:
                count += 1
            return count
        finally:
            lib.taglib_complex_property_free(props)


class TagLibMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lib = tl.load_taglib()
        cls.jpg_bytes = _make_image_bytes("JPEG", (220, 40, 60))
        cls.png_bytes = _make_image_bytes("PNG", (30, 180, 240))
        cls.jpg2_bytes = _make_image_bytes("JPEG", (50, 210, 80))

    def _copy_fixture(self, temp_dir: Path, fixture_name: str, target_name: str | None = None) -> Path:
        src = FIXTURES / fixture_name
        self.assertTrue(src.is_file(), f"Missing fixture: {src}")
        dst = temp_dir / (target_name or fixture_name)
        shutil.copy2(src, dst)
        return dst

    def test_load_taglib_and_missing_dll_actionable_error(self) -> None:
        self.assertIsNotNone(tl.load_taglib())
        loaded = tl.loaded_taglib_path()
        self.assertIsNotNone(loaded)
        self.assertTrue(loaded.is_file())
        with mock.patch.object(tl, "_TAGLIB_HANDLE", None), \
             mock.patch.object(tl, "_TAGLIB_LOADED_PATH", None), \
             mock.patch.object(tl, "taglib_dll_candidates", return_value=[Path(r"C:\nonexistent\tag_c.dll")]):
            with self.assertRaisesRegex(RuntimeError, "build_taglib_dll.py"):
                tl.load_taglib()

    def test_tag_roundtrip_unicode_dates_and_clear_across_all_formats(self) -> None:
        formats = (
            "silent.mp3",
            "silent.flac",
            "silent.m4a",
            "silent.mp4",
            "silent.ogg",
            "silent.opus",
            "silent.wav",
        )
        full_tags = {
            "title": "Björk — 日本語 🎵",
            "artist": "Sigur Rós & 宇多田ヒカル",
            "album": "Ágætis byrjun 💿",
            "date": "2026-12-31",
            "genre": "Post-Rock",
            "tracknumber": "7",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for fname in formats:
                with self.subTest(fixture=fname):
                    audio = self._copy_fixture(root, fname)
                    # Untagged fallback retains filename and valid duration.
                    disp0, dur0 = tl.metadata_display(audio)
                    self.assertEqual(fname, disp0)
                    self.assertRegex(dur0, r"^\d+:\d{2}$")

                    # Write all 6 fields including Unicode/emoji and full ISO date.
                    before_hash = _sha256(audio)
                    backup = tl.write_audio_tags(audio, full_tags)
                    self.assertTrue(backup.is_file())
                    self.assertEqual(before_hash, _sha256(backup))
                    self.assertIn(".bak.", backup.name)
                    self.assertTrue(backup.name.endswith(".replaced-by-chatgpt.bak"))

                    # Verify readback via metadata_display, metadata_extra, and read_basic_tags.
                    disp1, dur1 = tl.metadata_display(audio)
                    self.assertEqual(f"{full_tags['artist']} - {full_tags['title']}", disp1)
                    self.assertRegex(dur1, r"^\d+:\d{2}$")

                    extra = tl.metadata_extra(audio)
                    self.assertEqual("2026-12-31", extra["year"])
                    self.assertEqual(full_tags["album"], extra["album"])
                    self.assertEqual(full_tags["genre"], extra["genre"])
                    self.assertEqual(str(audio.parent), extra["folder"])

                    basic, dur_sec = tl.read_basic_tags(audio)
                    self.assertIsNotNone(dur_sec)
                    self.assertGreater(dur_sec, 0.5)
                    for key, expected in full_tags.items():
                        self.assertEqual(expected, basic[key], f"{fname} field {key}")

                    # Verify 4-digit year string is also preserved cleanly.
                    tl.write_audio_tags(audio, {"date": "2026"})
                    self.assertEqual("2026", tl.metadata_extra(audio)["year"])

                    # Clear all 6 fields and confirm untagged fallback returns filename.
                    tl.write_audio_tags(audio, {k: "" for k in full_tags})
                    basic_cleared, _ = tl.read_basic_tags(audio)
                    for key in full_tags:
                        self.assertEqual("", basic_cleared[key], f"{fname} cleared {key}")
                    disp_cleared, _ = tl.metadata_display(audio)
                    self.assertEqual(fname, disp_cleared)

    def test_unsupported_tag_key_rejected_without_backup_or_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            audio = self._copy_fixture(Path(tmp), "silent.mp3")
            original = audio.read_bytes()
            with self.assertRaisesRegex(ValueError, "Unsupported tag"):
                tl.write_audio_tags(audio, {"evil_key": "nope"})
            self.assertEqual(original, audio.read_bytes())
            self.assertEqual([], list(Path(tmp).glob("*.bak")))

    def test_cover_art_roundtrip_jpeg_png_no_duplicates_and_size_limit(self) -> None:
        art_formats = (
            "silent.mp3",
            "silent.flac",
            "silent.m4a",
            "silent.mp4",
            "silent.ogg",
            "silent.opus",
            "silent.oga",
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for fname in art_formats:
                with self.subTest(fixture=fname):
                    audio = self._copy_fixture(root, fname)
                    self.assertEqual((None, None), tl.read_audio_art(audio))

                    # Write JPEG cover -> exact bytes + MIME + single picture.
                    orig_hash = _sha256(audio)
                    bak1 = tl.write_audio_art(audio, self.jpg_bytes, "image/jpeg")
                    self.assertEqual(orig_hash, _sha256(bak1))
                    data1, mime1 = tl.read_audio_art(audio)
                    self.assertEqual(self.jpg_bytes, data1)
                    self.assertEqual("image/jpeg", mime1)
                    self.assertEqual(1, _count_pictures(audio))

                    # Replace with PNG cover -> exact bytes + MIME + STILL only 1 picture (no duplicates).
                    bak2 = tl.write_audio_art(audio, self.png_bytes, "image/png")
                    self.assertNotEqual(bak1, bak2)
                    data2, mime2 = tl.read_audio_art(audio)
                    self.assertEqual(self.png_bytes, data2)
                    self.assertEqual("image/png", mime2)
                    self.assertEqual(1, _count_pictures(audio))

                    # Replace again with different JPEG -> exact bytes + no duplicates.
                    tl.write_audio_art(audio, self.jpg2_bytes, "image/jpeg")
                    data3, mime3 = tl.read_audio_art(audio)
                    self.assertEqual(self.jpg2_bytes, data3)
                    self.assertEqual("image/jpeg", mime3)
                    self.assertEqual(1, _count_pictures(audio))

    def test_cover_art_rejects_oversize_empty_and_unsupported_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mp3 = self._copy_fixture(root, "silent.mp3")
            wav = self._copy_fixture(root, "silent.wav")
            orig_mp3 = mp3.read_bytes()
            orig_wav = wav.read_bytes()

            with self.assertRaisesRegex(ValueError, "50 MB"):
                tl.write_audio_art(mp3, b"", "image/jpeg")
            with self.assertRaisesRegex(ValueError, "50 MB"):
                tl.write_audio_art(mp3, b"x" * (tl.MAX_ARTWORK_BYTES + 1), "image/jpeg")
            with self.assertRaisesRegex(ValueError, "not supported"):
                tl.write_audio_art(wav, self.jpg_bytes, "image/jpeg")

            self.assertEqual(orig_mp3, mp3.read_bytes())
            self.assertEqual(orig_wav, wav.read_bytes())
            self.assertEqual([], list(root.glob("*.bak")))

    def test_external_cover_jpg_fallback_and_embedded_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audio = self._copy_fixture(root, "silent.flac")
            (root / "cover.jpg").write_bytes(self.jpg_bytes)

            # No embedded art yet -> external cover.jpg used.
            data, mime, source = pw.read_art_preview(audio)
            self.assertEqual(self.jpg_bytes, data)
            self.assertEqual("image/jpeg", mime)
            self.assertEqual("External file · cover.jpg", source)

            # Embed PNG art -> embedded cover takes precedence.
            pw.write_audio_art(audio, self.png_bytes, "image/png")
            data2, mime2, source2 = pw.read_art_preview(audio)
            self.assertEqual(self.png_bytes, data2)
            self.assertEqual("image/png", mime2)
            self.assertEqual("Embedded cover", source2)

    def test_backup_verification_failure_aborts_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            audio = self._copy_fixture(Path(tmp), "silent.mp3")
            original = audio.read_bytes()
            with mock.patch.object(tl.shutil, "copyfileobj", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    tl.write_audio_tags(audio, {"title": "Should Not Save"})
                with self.assertRaises(OSError):
                    tl.write_audio_art(audio, self.jpg_bytes, "image/jpeg")
            self.assertEqual(original, audio.read_bytes())

    def test_corrupt_empty_and_unsupported_files_handled_safely(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [
                ("empty.mp3", b""),
                ("corrupt.mp3", b"\x00\x01\x02not an mp3 file" * 8),
                ("corrupt.flac", b"fLaC\xff\xff\xff\xffgarbage"),
                ("corrupt.m4a", b"\x00\x00\x00\x10ftypjunkdata"),
                ("notes.txt", b"hello world"),
            ]
            for name, payload in cases:
                with self.subTest(name=name):
                    path = root / name
                    path.write_bytes(payload)
                    label, dur = tl.metadata_display(path)
                    self.assertEqual(name, label)
                    self.assertEqual("--:--", dur)
                    extra = tl.metadata_extra(path)
                    self.assertEqual("", extra["year"])
                    self.assertEqual((None, None), tl.read_audio_art(path))
                    self.assertIsNone(tl.duration_seconds(path))
                    self.assertEqual([], tl.read_replaygain_items(path))
                    self.assertEqual([], tl.read_id3v2_frames(path))
                    with self.assertRaises(ValueError):
                        tl.write_audio_tags(path, {"title": "X"})
                    with self.assertRaises(ValueError):
                        tl.write_audio_art(path, self.jpg_bytes, "image/jpeg")

            missing = root / "does_not_exist.mp3"
            self.assertEqual(("does_not_exist.mp3", "--:--"), tl.metadata_display(missing))
            self.assertEqual((None, None), tl.read_audio_art(missing))

    def test_windows_unicode_and_emoji_filenames(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            samples = [
                ("silent.mp3", "café 🎵.mp3"),
                ("silent.flac", "日本語.flac"),
                ("silent.m4a", "Björk — résumé 🎧.m4a"),
                ("silent.opus", "Ελληνικά 🎶.opus"),
            ]
            for fixture_name, unicode_name in samples:
                with self.subTest(filename=unicode_name):
                    audio = self._copy_fixture(root, fixture_name, unicode_name)
                    tl.write_audio_tags(audio, {"artist": "Björk", "title": "日本語 🎵", "date": "2026-05-01"})
                    tl.write_audio_art(audio, self.png_bytes, "image/png")
                    label, dur = tl.metadata_display(audio)
                    self.assertEqual("Björk - 日本語 🎵", label)
                    self.assertRegex(dur, r"^\d+:\d{2}$")
                    self.assertEqual("2026-05-01", tl.metadata_extra(audio)["year"])
                    art_data, art_mime = tl.read_audio_art(audio)
                    self.assertEqual(self.png_bytes, art_data)
                    self.assertEqual("image/png", art_mime)

    def test_concurrent_multithreaded_reads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files: list[tuple[Path, str, bytes]] = []
            for idx, (fixture_name, ext) in enumerate([
                ("silent.mp3", ".mp3"),
                ("silent.flac", ".flac"),
                ("silent.m4a", ".m4a"),
                ("silent.ogg", ".ogg"),
                ("silent.opus", ".opus"),
            ]):
                p = self._copy_fixture(root, fixture_name, f"track_{idx}_🎵{ext}")
                artist = f"Artist {idx}"
                title = f"Song {idx} 日本語"
                art = self.jpg_bytes if idx % 2 == 0 else self.png_bytes
                mime = "image/jpeg" if idx % 2 == 0 else "image/png"
                tl.write_audio_tags(p, {"artist": artist, "title": title, "date": f"2026-0{idx + 1}-15"})
                tl.write_audio_art(p, art, mime)
                files.append((p, f"{artist} - {title}", art))

            def worker(iteration: int) -> None:
                p, expected_label, expected_art = files[iteration % len(files)]
                label, dur = tl.metadata_display(p)
                extra = tl.metadata_extra(p)
                art_data, _ = tl.read_audio_art(p)
                assert label == expected_label, (label, expected_label)
                assert dur != "--:--", dur
                assert extra["year"].startswith("2026-"), extra
                assert art_data == expected_art

            with ThreadPoolExecutor(max_workers=8) as pool:
                futures = [pool.submit(worker, i) for i in range(80)]
                for fut in futures:
                    fut.result()

    def test_embedded_lyrics_and_id3v2_frames_and_replaygain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for fname in ("silent.mp3", "silent.flac", "silent.m4a", "silent.ogg", "silent.opus"):
                with self.subTest(lyrics_fixture=fname):
                    audio = self._copy_fixture(root, fname)
                    tl.write_embedded_lyrics(audio, "plain line 1\nplain line 2", "[00:01.00]timed 🎵", "lrc")
                    got = tl.read_embedded_lyrics(audio)
                    self.assertEqual("plain line 1\nplain line 2", got["plain"])
                    self.assertEqual("[00:01.00]timed 🎵", got["timed"])
                    self.assertEqual("lrc", got["format"])

            mp3 = self._copy_fixture(root, "silent.mp3", "frames_test.mp3")
            tl.write_audio_tags(mp3, {"title": "FrameTitle", "artist": "FrameArtist"})
            tl.write_audio_art(mp3, self.jpg_bytes, "image/jpeg")
            frames = tl.read_id3v2_frames(mp3)
            frame_ids = {row[1] for row in frames}
            self.assertIn("TIT2", frame_ids)
            self.assertIn("TPE1", frame_ids)
            self.assertIn("APIC", frame_ids)
            apic_row = next(row for row in frames if row[1] == "APIC")
            self.assertEqual(str(len(self.jpg_bytes)), apic_row[2])
            self.assertEqual("image/jpeg", apic_row[3])

            # ReplayGain round-trip via TagLib PropertyMap.
            flac = self._copy_fixture(root, "silent.flac", "rg_test.flac")
            with tl._open_file(flac) as (lib, handle):
                self.assertIsNotNone(handle)
                lib.taglib_property_set(handle, b"REPLAYGAIN_TRACK_GAIN", b"-6.50 dB")
                lib.taglib_property_set(handle, b"REPLAYGAIN_TRACK_PEAK", b"0.875")
                self.assertTrue(lib.taglib_file_save(handle))
            items = dict((k.casefold(), v) for k, v in tl.read_replaygain_items(flac))
            self.assertEqual("-6.50 dB", items.get("replaygain_track_gain"))
            self.assertEqual("0.875", items.get("replaygain_track_peak"))


if __name__ == "__main__":
    unittest.main()
