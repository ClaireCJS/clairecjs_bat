"""Build Casclairedia Code from the upstream Cascadia Code 2102.25 TTF."""
import argparse
from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
import uharfbuzz as hb


VERSION = "2102.025.2"
FAMILY = "Casclairedia Code"


def shape(blob, text):
    font = hb.Font(hb.Face(blob))
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    return [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buffer.glyph_infos, buffer.glyph_positions)]


def build(source, output):
    original = source.read_bytes()
    font = TTFont(BytesIO(original), recalcTimestamp=False)
    if font["name"].getDebugName(5) != "Version 2102.025":
        raise ValueError("Expected Cascadia Code 2102.25")
    matches = [s.mapping for lookup in font["GSUB"].table.LookupList.Lookup
               for s in lookup.SubTable
               if getattr(s, "mapping", {}).get("asterisk") == "asterisk_asterisk.liga"]
    if len(matches) != 1:
        raise ValueError("Expected exactly one double-asterisk substitution")
    del matches[0]["asterisk"]
    names = {
        1: FAMILY,
        3: f"{VERSION};CasclairediaCode-Regular",
        4: f"{FAMILY} Regular",
        5: f"Version {VERSION}",
        6: "CasclairediaCode-Roman",
        16: FAMILY,
        21: FAMILY,
        25: "CasclairediaCodeRoman",
    }
    for record in font["name"].names:
        if record.nameID in names:
            record.string = names[record.nameID]
    buffer = BytesIO()
    font.save(buffer)
    result = buffer.getvalue()
    for text in ("**", "***", "****"):
        if shape(result, text) != shape(result, "*") * len(text):
            raise ValueError(f"Asterisks did not stay level: {text}")
    for text in ("*/", "*>", "*)", "->", "!=", "=>", "==="):
        if shape(result, text) != shape(original, text):
            raise ValueError(f"Unexpected shaping change: {text}")
    with output.open("xb") as target:
        target.write(result)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source, args.output)
