"""Count TXT and karaoke sidecars for the audio in a report's file lists."""

import argparse
from io import open
import ntpath


def read_paths(filelist):
    """Read TCC's UTF-8 file list, which may begin with a BOM."""
    paths = set()
    with open(filelist, encoding="utf-8-sig") as rows:
        for line in rows:
            row = line.rstrip("\r\n")
            if row:
                paths.add(ntpath.normcase(row))
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio_list")
    parser.add_argument("txt_list")
    parser.add_argument("karaoke_list")
    parser.add_argument("--full-paths", action="store_true",
                        help="Read complete .srt and .lrc paths instead of legacy stems")
    args = parser.parse_args()

    audio_paths = read_paths(args.audio_list)
    lyrics = {ntpath.splitext(path)[0] for path in read_paths(args.txt_list)
              if path.endswith(".txt")}
    karaoke = read_paths(args.karaoke_list)
    if args.full_paths:
        # Remove exactly one suffix, including for names like 1_A.I.R..lrc.
        karaoke = {ntpath.splitext(path)[0] for path in karaoke
                   if path.endswith((".srt", ".lrc"))}
    # Keep one entry per audio path. Different formats can share one sidecar.
    audio_stems = [ntpath.splitext(path)[0] for path in audio_paths]
    print(len(audio_paths),
          sum(stem in lyrics for stem in audio_stems),
          sum(stem in karaoke for stem in audio_stems))


if __name__ == "__main__":
    main()
