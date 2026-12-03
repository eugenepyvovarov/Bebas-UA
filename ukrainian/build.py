#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools==4.68.0", "brotli==1.2.1", "skia-pathops==0.9.2"]
# ///
"""Build Naranja Condensed UA from the pinned Bebas Neue v2 TTF."""

import argparse
import hashlib
from pathlib import Path

import pathops
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
FAMILY = "Naranja Condensed UA"
STEM = "NaranjaCondensedUA-Regular"
VERSION = "1.000"
ALPHABET = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ"
# Use v2 outlines directly where the Latin and Ukrainian shapes coincide.
SHARED = dict(zip("АВЕКМНОРСТХІ", "ABEKMHOPCTXI", strict=True))
DRAWN = "ГҐЄЇП"
BASE_SHA = "08e4623805102d819f58601e46e345648846075e363b2ceb23313c2d1c83ec73"
CYRILLIC_SHA = "c9ebed3530ead31e039e302ffec45b75b9c356906eb4d4f4b04df4d24fa57f39"


def load(name, sha):
    p = HERE / "sources" / name
    if hashlib.sha256(p.read_bytes()).hexdigest() != sha:
        raise SystemExit(f"Incorrect upstream binary: {p}")
    return TTFont(p, recalcTimestamp=False)


def polygon(pen, points):
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()


def outline(glyphset, name):
    path = pathops.Path()
    glyphset[name].draw(path.getPen(glyphset))
    return path


def unite(left, right):
    result = pathops.op(left, right, pathops.PathOp.UNION, clockwise=True)
    result.convertConicsToQuads(0.5)
    return result


def adapt_cyrillic(path, old_advance):
    # The donor has 77–79 unit stems. Add 32 units, then restore the
    # 700-unit cap height. Use the same offset for caps, accents and descenders.
    spread = 16
    expand = pathops.Path()
    expand.addPath(path)
    expand.stroke(2 * spread, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2)
    weighted = unite(path, expand)
    pen = TTGlyphPen(None)
    height_scale = 700 / (700 + 2 * spread)
    # Add a little width and preserve the original side-bearing proportions.
    weighted.draw(TransformPen(pen, (1, 0, 0, height_scale, spread, spread * height_scale)))
    return pen, old_advance + 2 * spread


def new_outline(letter, base, cmap):
    pen = TTGlyphPen(None)
    if letter in "ГҐ":
        points = [(41, 0), (41, 700), (220, 700)]
        points += [(220, 820), (330, 820)] if letter == "Ґ" else [(330, 700)]
        points += [(330, 600), (151, 600), (151, 0)]
        polygon(pen, points)
        return pen, 365
    if letter == "П":
        polygon(pen, [(41, 0), (41, 700), (379, 700), (379, 0), (269, 0),
                      (269, 600), (151, 600), (151, 0)])
        return pen, 420
    if letter == "Є":
        # Join the middle stroke to the left arc of the v2 C without altering its terminals.
        arc = outline(base, cmap[ord("C")])
        bar = pathops.Path()
        polygon(bar.getPen(), [(100, 315), (100, 415), (285, 415), (285, 315)])
        unite(arc, bar).draw(pen)
        return pen, 383
    if letter == "Ї":
        # Reuse the v2 I and its diaeresis, but give the dots their own side bearings.
        base[cmap[ord("I")]].draw(TransformPen(pen, (1, 0, 0, 1, 65, 0)))
        base[cmap[0x0308]].draw(TransformPen(pen, (1, 0, 0, 1, 161, 0)))
        return pen, 322
    raise ValueError(f"Unexpected drawn letter {letter}")


def build(output):
    font = load("BebasNeue-v2.000-Regular.ttf", BASE_SHA)
    donor = load("BebasNeue-Fontfabric-2014-Regular.ttf", CYRILLIC_SHA)
    if font["name"].getDebugName(5) != "Version 2.000" or font["head"].unitsPerEm != donor["head"].unitsPerEm:
        raise SystemExit("The base must be the v2.000 Regular TTF with matching units per em")
    latin = dict(font.getBestCmap())
    donor_map = donor.getBestCmap()
    donor_set = donor.getGlyphSet()
    glyphs = font["glyf"]
    base_set = font.getGlyphSet()
    order = list(font.getGlyphOrder())
    additions = {}
    for letter in ALPHABET:
        if letter in SHARED:
            name = latin[ord(SHARED[letter])]
        else:
            if letter in DRAWN:
                pen, advance = new_outline(letter, base_set, latin)
            else:
                original = donor_map[ord(letter)]
                pen, advance = adapt_cyrillic(outline(donor_set, original), donor["hmtx"][original][0])
            name = f"uni{ord(letter):04X}"
            glyph = pen.glyph()
            glyph.recalcBounds(glyphs)
            if glyph.numberOfContours < 1:
                raise ValueError(f"Glyph {letter} has no drawn contours")
            glyphs[name] = glyph
            font["hmtx"].metrics[name] = (advance, glyph.xMin)
            order.append(name)
        additions[ord(letter)] = name
        additions[ord(letter.lower())] = name

    if latin.keys() & additions.keys():
        raise ValueError("An addition would change an existing Unicode mapping")
    font.setGlyphOrder(order)
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap.update(additions)
    font["OS/2"].recalcUnicodeRanges(font)
    # The signer and trademark of the upstream binary do not apply to this derivative.
    del font["DSIG"]
    font["head"].fontRevision = float(VERSION)
    name_values = {
        0: ("Copyright 2019 The Bebas Neue Project Authors (https://github.com/dharmatype/Bebas-Neue). "
            "Copyright (c) 2010 Ryoichi Tsunekawa. "
            "Copyright 2026 Naranja Condensed UA contributors (https://github.com/eugenepyvovarov/Bebas-UA)."),
        1: FAMILY,
        2: "Regular",
        3: f"{VERSION};NCAU;{STEM}",
        4: f"{FAMILY} Regular",
        5: f"Version {VERSION}",
        6: STEM,
        7: "Bebas Neue is a trademark of Dharma Type. This adaptation is not an official release.",
        8: "Naranja Condensed UA contributors",
        9: "Ryoichi Tsunekawa; Fontfabric; Naranja Condensed UA contributors",
        10: "Bebas Neue v2.000 Regular with a Ukrainian Cyrillic extension.",
        11: "https://github.com/eugenepyvovarov/Bebas-UA",
        12: "https://github.com/dharmatype/Bebas-Neue",
        13: "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
        14: "https://openfontlicense.org/",
    }
    for record in font["name"].names:
        if record.nameID in name_values:
            record.string = name_values[record.nameID]

    output.mkdir(parents=True, exist_ok=True)
    for ext, flavor in (("ttf", None), ("woff", "woff"), ("woff2", "woff2")):
        font.flavor = flavor
        destination = output / f"{STEM}.{ext}"
        font.save(destination)
        print(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "fonts")
    build(parser.parse_args().output)


if __name__ == "__main__":
    main()
