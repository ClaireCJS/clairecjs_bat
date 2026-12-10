"""Build static regular and bold WOFF2 files for ProgrammingFonts.org."""
import argparse
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont


def shape(blob, text, weight=None):
    font = hb.Font(hb.Face(blob))
    if weight is not None:
        font.set_variations({"wght": weight})
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def build(source, output):
    original = source.read_bytes()
    for weight, suffix in ((400, ""), (700, "-bold")):
        variable = TTFont(BytesIO(original), recalcTimestamp=False)
        assert variable["name"].getDebugName(1) == "Casclairedia Code"
        static = instantiateVariableFont(variable, {"wght": weight}, updateFontNames=True)
        static.flavor = "woff2"
        buf = BytesIO()
        static.save(buf)
        data = buf.getvalue()
        decoded = TTFont(BytesIO(data), recalcTimestamp=False)
        assert decoded.flavor == "woff2" and "fvar" not in decoded
        assert decoded["OS/2"].usWeightClass == weight
        assert decoded["name"].getDebugName(1) == "Casclairedia Code"
        assert decoded["name"].getDebugName(13) == variable["name"].getDebugName(13)
        decoded.flavor = None
        sfnt = BytesIO()
        decoded.save(sfnt)
        sfnt = sfnt.getvalue()
        for text in ("**", "***", "****"):
            assert shape(sfnt, text) == shape(sfnt, "*") * len(text), (weight, text)
        for text in ("*/", "*>", "*)", "->", "!=", "=>", "==="):
            assert shape(sfnt, text) == shape(original, text, weight), (weight, text)
        destination = output / f"casclairedia-code{suffix}.woff2"
        with destination.open("xb") as stream:
            stream.write(data)
        print(f"{destination} ({weight}; {len(data)} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source, args.output)
