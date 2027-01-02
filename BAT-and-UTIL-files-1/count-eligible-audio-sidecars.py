"""Count TXT and karaoke sidecars for the audio in a report's file lists."""

import argparse
from io import open
import ntpath
import re
from collections import Counter


def read_paths(filelist):
    """Read TCC's UTF-8 file list, which may begin with a BOM."""
    paths = set()
    with open(filelist, encoding="utf-8-sig") as rows:
        for line in rows:
            row = line.rstrip("\r\n")
            if row:
                paths.add(ntpath.normcase(row))
    return paths


# Exclusive category priority: sound effects, tracker/MIDI, instrumental,
# chiptune, untranscribeable. Sidecars never change audio eligibility.
CATEGORIES = ("sound", "tracker", "instrumental", "chiptune", "untranscribeable")

def classify(path, transcribed=None):
    path = ntpath.normcase(path)
    folder, filename = ntpath.split(path)
    if folder.rstrip("\\ ").endswith("sound effects"):
        return "eligible" if transcribed else "untranscribeable"
    if ("sound effect" in folder or
            re.search(r"\[sound effects?\]|\(sound effects?\)| - sound effects? - ", filename)):
        return "sound"
    if ntpath.splitext(filename)[1] in (".mid", ".midi", ".stm", ".s3m", ".mod", ".cmf", ".rol"):
        return "tracker"
    if re.search(r"\[instrumentals?\]|\(instrumentals?\)", path):
        return "instrumental"
    if "chiptune" in path and not re.search(r"\[(?:has|with) vocals\]", filename):
        return "chiptune"
    if re.search(r"\[(?:untranscribe?able|no vocals|no lyrics|no lyr)\]|\((?:untranscribe?able|no vocals|no lyrics|no lyr)\)", path):
        return "untranscribeable"
    return "eligible"


def count_report(audio_paths, lyrics, karaoke):
    karaoke_stems = set(karaoke)
    classified = {path: classify(path, ntpath.splitext(path)[0] in karaoke_stems)
                  for path in audio_paths}
    categories = Counter(classified.values())
    eligible = {path for path, category in classified.items() if category == "eligible"}
    stems = [ntpath.splitext(path)[0] for path in eligible]
    counts = (len(eligible), sum(s in lyrics for s in stems),
              sum(s in karaoke for s in stems), len(audio_paths),
              categories["instrumental"], categories["chiptune"],
              categories["tracker"], categories["sound"],
              categories["untranscribeable"],
              sum("audiobook" in path for path in eligible))
    assert counts[0] + sum(counts[4:9]) == counts[3]
    assert 0 <= counts[1] <= counts[0] and 0 <= counts[2] <= counts[0]
    return counts


def unit_tests():
    import unittest

    class ReportTests(unittest.TestCase):
        def test_terminal_sound_effects_folder_requires_karaoke(self):
            path = "C:/Music/Production Sound Effects/clip.mp3"
            self.assertEqual(classify(path), "untranscribeable")
            self.assertEqual(classify(path, False), "untranscribeable")
            self.assertEqual(classify(path, True), "eligible")
            self.assertEqual(classify("C:/Music/Sound Effects/clip.mp3", True), "eligible")
            self.assertEqual(classify("C:/Music/Sound Effects Extra/clip.mp3", True), "sound")
            audio = {ntpath.normcase(path), ntpath.normcase("C:/Music/Production Sound Effects/other.mp3")}
            transcribed = {ntpath.normcase(ntpath.splitext(path)[0])}
            counts = count_report(audio, transcribed, transcribed)
            self.assertEqual(counts[:3], (1, 1, 1))
            self.assertEqual(counts[3:9], (2, 0, 0, 0, 0, 1))

        def test_sound_rules(self):
            for label in ("[sound effect]", "[sound effects]", "(sound effect)",
                          "(sound effects)", " - sound effect - ", " - sound effects - "):
                self.assertEqual(classify("C:/Music/clip" + label + "x.mp3"), "sound")
            for folder in ("Sound Effects & Ambient Sound", "TV sound effect collection"):
                self.assertEqual(classify("C:/" + folder + "/clip.mp3"), "sound")
            for name in ("theme (with sound effects)", "sound effects song", "Sound Effect"):
                self.assertEqual(classify("C:/Music/" + name + ".mp3"), "eligible")

        def test_exclusions_and_override(self):
            for ext in ("mid", "midi", "stm", "s3m", "mod", "cmf", "rol"):
                self.assertEqual(classify("C:/Music/a." + ext), "tracker")
            self.assertEqual(classify("C:/[instrumentals]/a.mp3"), "instrumental")
            self.assertEqual(classify("C:/CHIPTUNES/a.mp3"), "chiptune")
            for marker in ("[has vocals]", "[with vocals]"):
                self.assertEqual(classify("C:/CHIPTUNES/a" + marker + ".mp3"), "eligible")
            for marker in ("untranscribeable", "untranscribable", "no lyrics", "no vocals", "no lyr"):
                self.assertEqual(classify("C:/Music/a[" + marker + "].mp3"), "untranscribeable")

        def test_overlap_and_sidecars(self):
            paths = {ntpath.normcase(p) for p in (
                "C:/Sound Effects/[instrumental] [chiptune].mp3",
                "C:/Music/1_A.I.R..mp3", "C:/Music/1_A.I.R..flac", "C:/Music/missing.mp3")}
            stem = ntpath.normcase("C:/Music/1_A.I.R.")
            counts = count_report(paths, {stem, "orphan"}, {stem, "orphan"})
            self.assertEqual(counts, (3, 2, 2, 4, 0, 0, 0, 0, 1, 0))
            self.assertEqual(count_report(set(), set(), set()), (0,) * 10)

    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReportTests))
    return 0 if result.wasSuccessful() else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio_list", nargs="?")
    parser.add_argument("txt_list", nargs="?")
    parser.add_argument("karaoke_list", nargs="?")
    parser.add_argument("--full-paths", action="store_true",
                        help="Read complete .srt and .lrc paths instead of legacy stems")
    parser.add_argument("--report", action="store_true",
                        help="Classify the master audio list; emit eligible, lyrics, karaoke, total, instrumental, chiptune, tracker, sound, untranscribeable, audiobook counts")
    parser.add_argument("--unit-tests", action="store_true", help="Run internal regression tests")
    args = parser.parse_args()
    if args.unit_tests:
        raise SystemExit(unit_tests())
    if not all((args.audio_list, args.txt_list, args.karaoke_list)):
        parser.error("audio_list, txt_list and karaoke_list are required")

    audio_paths = read_paths(args.audio_list)
    lyrics = {ntpath.splitext(path)[0] for path in read_paths(args.txt_list)
              if path.endswith(".txt")}
    karaoke = read_paths(args.karaoke_list)
    if args.full_paths:
        # Remove exactly one suffix, including for names like 1_A.I.R..lrc.
        karaoke = {ntpath.splitext(path)[0] for path in karaoke
                   if path.endswith((".srt", ".lrc"))}
    if args.report:
        print(*count_report(audio_paths, lyrics, karaoke))
        return
    # Keep one entry per audio path. Different formats can share one sidecar.
    audio_stems = [ntpath.splitext(path)[0] for path in audio_paths]
    print(len(audio_paths),
          sum(stem in lyrics for stem in audio_stems),
          sum(stem in karaoke for stem in audio_stems))


if __name__ == "__main__":
    main()
