"""Phase 5 regressions using generated silent FLAC/MP3 and a private journal."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave


candidate = Path(os.environ.get("AUDIT_PHASE5_PROGRAM", r"C:\BAT\audit_music_batch\audit_music_batch.py"))
spec = importlib.util.spec_from_file_location("audit_phase5_under_test", candidate)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


def with_category(report, category):
    return [finding for finding in report["findings"] if finding["category"] == category]


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.fixture = Path(tempfile.mkdtemp(prefix="audit_phase5_synthetic_"))
        self.root = self.fixture / "scope"
        self.root.mkdir()
        self.source = self.fixture / "silent.wav"
        with wave.open(str(self.source), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(8000)
            wav.writeframes(bytes(16000))
        self.database = self.fixture / "choices.sqlite3"
        journal = patch.object(audit, "remembered_no_database_path", return_value=self.database)
        journal.start()
        self.addCleanup(journal.stop)

    def flac(self, path, *tags):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["flac", "--silent", "-o", str(target),
                        *(f"--tag={tag}" for tag in tags if tag.isascii()), str(self.source)],
                       check=True, capture_output=True)
        unicode_tags = [tag.split("=", 1) for tag in tags if not tag.isascii()]
        if unicode_tags:
            audit.backup_before_inline_replacement(target)
            audio = audit.FLAC(target)
            for field, value in unicode_tags:
                audio[field] = list(audio.get(field, [])) + [value]
            audio.save()
        return target

    def scan(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return audit.BatchAudit(self.root).audit(embed_lyrics_first=False)

    def apply(self, report, key="y"):
        report = dict(report, findings=with_category(report, "metadata_placeholder"))
        with contextlib.redirect_stdout(io.StringIO()):
            return audit.interactive_apply(report, use_color=False, key_reader=lambda: key)

    def test_flac_tag_hygiene_reporting_and_no_metadata_change(self):
        dirty = self.flac("dirty.flac", "TITLE=  Synthetic  Title  ", "ARTIST=Sample\u200bArtist",
                          "GENRE=Example", "GENRE=eXAMPLE", "COMPOSER=Example Composer",
                          "ALBUMARTIST=Mirror", "ALBUM ARTIST=Mirror",
                          "COMPOSER=Second Composer", "COMMENT=Use promo code TEST",
                          "ENCODER=Subscribe to our channel", "DOWNLOADER=Use promo code IGNORED",
                          "REPLAYGAIN_TRACK_GAIN=+2.0 dB")
        clean = self.flac("clean.flac", "TITLE=Ma\u200dker\u200c Test", "ARTIST=Case Test",
                          "COMMENT=Downloaded from example.invalid", "COMMENT=Visit https://example.invalid",
                          "ARTIST=Another Artist", "COMMENT=Bandcamp studio edition",
                          "URL=https://example.invalid/Case", "URL=https://example.invalid/case")
        original = {p: p.read_bytes() for p in [dirty, clean]}
        report = self.scan()
        for category, expected_field in {
            "metadata_whitespace": "title", "metadata_hidden_characters": "artist",
            "metadata_duplicate_values": "genre", "metadata_promotional_spam": "comments",
        }.items():
            rows = with_category(report, category)
            self.assertEqual([(dirty.name, expected_field)], [(f["path"], f["details"]["field"]) for f in rows])
        self.assertEqual(original, {p: p.read_bytes() for p in [dirty, clean]})
        self.assertEqual(2, report["check_coverage"]["metadata_examined"])

    def test_mp3_id3_comments_fields_and_year_roles(self):
        from mutagen.id3 import ID3, TIT2, TPE1, TDOR, TDRL, TDRC, TCON, COMM, WXXX, TSSE
        track = self.root / "synthetic.mp3"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(self.source),
                        "-c:a", "libmp3lame", str(track)], check=True, capture_output=True)
        tags = ID3(track)
        tags.add(TIT2(encoding=3, text=["Synthetic\u202e"]))
        tags.add(TPE1(encoding=3, text=["Unknown Artist"]))
        tags.add(TCON(encoding=3, text=["Example", "Example"]))
        tags.add(TDOR(encoding=3, text=["1989"]))
        tags.add(TDRL(encoding=3, text=["2020"]))
        tags.add(TDRC(encoding=3, text=["1989"]))
        tags.add(COMM(encoding=3, lang="eng", desc="",
                      text=["Subscribe to our YouTube channel"]))
        tags.add(TSSE(encoding=3, text=["Use promo code ignored"]))
        tags.add(WXXX(encoding=3, desc="official", url="https://example.invalid/"))
        audit.backup_before_inline_replacement(track)
        tags.save(track)
        snapshot = audit.BatchAudit(self.root).tag_snapshot(track)
        self.assertEqual(["1989"], snapshot["metadata_fields"]["original_date"])
        self.assertEqual(["2020"], snapshot["metadata_fields"]["release_date"])
        self.assertEqual(["https://example.invalid/"], snapshot["urls"])
        report = self.scan()
        for category in ("metadata_hidden_characters", "metadata_duplicate_values",
                         "metadata_placeholder", "metadata_promotional_spam"):
            self.assertEqual(1, len(with_category(report, category)))
        self.assertEqual([], with_category(report, "metadata_conflicting_years"))

    def test_keep_is_per_file_and_value_and_survives_rename(self):
        first = self.flac("first.flac", "ARTIST=Unknown Artist")
        second = self.flac("second.flac", "ARTIST=Unknown Artist")
        initial = self.scan()
        self.assertEqual(2, len(with_category(initial, "metadata_placeholder")))
        first_only = dict(initial, findings=[f for f in initial["findings"] if f["path"] == first.name])
        self.assertEqual([], self.apply(first_only, "n")["decisions"][0]["actions"])
        self.assertEqual(2, len(with_category(self.scan(), "metadata_placeholder")))
        before = first.read_bytes()
        answer = self.apply(first_only)["decisions"][0]
        self.assertEqual(["permanent_metadata_placeholder_acceptance"], answer["actions"])
        self.assertEqual(before, first.read_bytes())
        renamed = self.root / "renamed.flac"
        first.rename(renamed)
        final = self.scan()
        self.assertEqual([second.name], [row["path"] for row in with_category(final, "metadata_placeholder")])
        self.assertEqual(1, final["check_coverage"]["metadata_placeholders_acknowledged"])

    def test_stale_approval_does_not_accept_replaced_evidence(self):
        first = self.flac("first.flac", "ARTIST=Unknown Artist")
        initial = self.scan()
        other = self.flac("new.flac", "ARTIST=Unknown")
        audit.backup_before_inline_replacement(first)
        shutil.copyfile(other, first)
        answer = self.apply(initial)["decisions"][0]
        self.assertIn("Tags changed", answer["error"])
        self.assertEqual(set(), audit.RememberedNoStore().metadata_placeholders(first))

    def test_unavailable_acknowledgment_store_leaves_finding_visible(self):
        self.flac("first.flac", "ARTIST=Unknown Artist")
        with patch.object(audit.RememberedNoStore, "metadata_placeholders",
                          side_effect=audit.sqlite3.OperationalError("Synthetic lock")):
            report = self.scan()
        self.assertEqual(1, len(with_category(report, "metadata_ack_unavailable")))
        self.assertEqual(1, len(with_category(report, "metadata_placeholder")))
        with patch.object(audit.RememberedNoStore, "remember_metadata_placeholders",
                          side_effect=audit.sqlite3.OperationalError("Synthetic lock")):
            self.assertIn("Synthetic lock", self.apply(report)["decisions"][0]["error"])

    def test_real_remaster_compilation_and_conflicting_roles(self):
        for number in ("01", "02"):
            self.flac(f"2020 - Valid Remastered/{number}_Song.flac", "ALBUM=Valid", "DATE=1987",
                      "ORIGINALYEAR=1987")
            self.flac(f"2020 - Explicit Edition/{number}_Song.flac", "ALBUM=Explicit",
                      "DATE=1987-04-12", "ORIGINALDATE=1987", "RELEASEDATE=2020")
            self.flac(f"2020 - No Edition Evidence/{number}_Song.flac", "ALBUM=Conflicting",
                      "DATE=1987")
            self.flac(f"2020 - Wrong Edition Remastered/{number}_Song.flac", "ALBUM=Wrong Edition",
                      "ORIGINALDATE=1987", "RELEASEDATE=2021", "DATE=1987")
            self.flac(f"C - Mix [comp]/{number}_Song.flac", "ALBUM=Mix",
                      f"DATE={'1980' if number == '01' else '1982'}")
        self.flac("bad_dates.flac", "DATE=1987", "YEAR=1988", "ORIGINALDATE=2023",
                  "RELEASEDATE=2020", "ALBUM=First", "ALBUM=Second")
        report = self.scan()
        self.assertEqual({"2020 - No Edition Evidence", "2020 - Wrong Edition Remastered"},
                         {f["path"] for f in with_category(report, "album_folder_year_conflict")})
        self.assertEqual(4, report["check_coverage"]["metadata_edition_year_distinctions"])
        self.assertEqual({"date", "original_date_vs_release_date"},
                         {f["details"]["field"] for f in with_category(report, "metadata_conflicting_years")})
        self.assertEqual(1, len(with_category(report, "metadata_conflicting_album_titles")))
        self.assertTrue(any(f["severity"] == "ask_first" and f["details"]["field"] == "date"
                            for f in with_category(report, "album_metadata_inconsistent")))

    def test_fresh_convergence_rechecks_a_new_acknowledgment(self):
        self.flac("first.flac", "ARTIST=Unknown Artist")

        def scan():
            data = self.scan()
            return dict(data, findings=with_category(data, "metadata_placeholder"))

        with contextlib.redirect_stdout(io.StringIO()):
            report, result, status = audit.fresh_convergence_passes(
                {"findings": []}, {"decisions": []}, scan, self.apply)
        self.assertEqual("settled", status)
        self.assertEqual([], report["findings"])
        self.assertEqual(1, len(result["decisions"]))


if __name__ == "__main__":
    unittest.main()
