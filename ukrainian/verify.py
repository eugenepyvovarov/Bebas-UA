#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools==4.68.0", "brotli==1.2.1", "uharfbuzz==0.57.0"]
# ///
"""Verify shipped fonts against the original v2 TTF and Ukrainian shaping samples."""

import argparse
import io
from pathlib import Path
import unicodedata

from fontTools.ttLib import TTFont
import uharfbuzz as hb

HERE = Path(__file__).resolve().parent
STEM = "NaranjaCondensedUA-Regular"
UKRAINIAN = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ"
MIXED = "Coco Choco · Санді в апельсиновій шкірці · 1,99\u00a0€"
UK_TEXT = "Їжак, ґанок, єдність, Київ, Україна, Йосип, п’єса, пʼєса, № 22"
LATIN = "AVATAR · TOFFEE · Wi-Fi · Crème brûlée · ¡Hola! · 1,99\u00a0€"


def shape(font, text, lang):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = lang
    hb.shape(font, buf)
    return [(g.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def verify(path, original, original_hb):
    font = TTFont(path, recalcTimestamp=False)
    ensure(font["name"].getDebugName(1) == "Naranja Condensed UA", "Wrong family name")
    ensure(font["OS/2"].fsType == 0, "Restricted embedding flag")
    ensure(font["head"].unitsPerEm == original["head"].unitsPerEm, "Units per em changed")
    base_map = original.getBestCmap()
    cmap = font.getBestCmap()
    chars = UKRAINIAN + UKRAINIAN.lower() + "€’ʼ№0123456789"
    ensure(len(UKRAINIAN) == len(set(UKRAINIAN)) == 33, "Incomplete alphabet test")
    ensure(all(ord(ch) in cmap for ch in chars), "Missing Ukrainian or storefront characters")
    ensure(all(cmap.get(cp) == glyph for cp, glyph in base_map.items()), "v2 Unicode mapping changed")
    for name in set(base_map.values()):
        a, b = font["glyf"][name], original["glyf"][name]
        ensure(a.getCoordinates(font["glyf"]) == b.getCoordinates(original["glyf"]), f"v2 outline changed: {name}")
        ensure(font["hmtx"][name] == original["hmtx"][name], f"v2 metrics changed: {name}")
        ensure(font.getGlyphID(name) == original.getGlyphID(name), f"v2 glyph index changed: {name}")
    for ch in UKRAINIAN:
        ensure(cmap[ord(ch)] == cmap[ord(ch.lower())], f"Not caps-only: {ch}")
        glyph = font["glyf"][cmap[ord(ch)]]
        ensure(glyph.numberOfContours != 0, f"Empty Ukrainian glyph: {ch}")
        ensure(glyph.yMax <= font["OS/2"].usWinAscent and -glyph.yMin <= font["OS/2"].usWinDescent,
               f"Vertical bounds clip: {ch}")

    sfnt = io.BytesIO()
    font.flavor = None
    font.save(sfnt)
    shaped = hb.Font(hb.Face(sfnt.getvalue()))
    ensure(shape(shaped, LATIN, "en") == shape(original_hb, LATIN, "en"), "v2 Latin shaping changed")
    for phrase in (UK_TEXT, MIXED, UKRAINIAN, UKRAINIAN.lower()):
        glyphs = shape(shaped, phrase, "uk")
        ensure(glyphs and all(g[0] != 0 for g in glyphs), f"Missing glyph in {phrase}")
        ensure(glyphs == shape(shaped, unicodedata.normalize("NFD", phrase), "uk"),
               f"Decomposed accent shaping differs in {phrase}")
    print(f"{path.name}: original v2 outlines, metrics and Latin shaping; all 66 Ukrainian letter code points")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=HERE / "fonts")
    args = parser.parse_args()
    source = HERE / "sources" / "BebasNeue-v2.000-Regular.ttf"
    original = TTFont(source)
    original_hb = hb.Font(hb.Face(source.read_bytes()))
    for ext in ("ttf", "woff", "woff2"):
        verify(args.fonts / f"{STEM}.{ext}", original, original_hb)


if __name__ == "__main__":
    main()
