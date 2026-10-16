#!/usr/bin/env python3
"""Build Monochromator Mono from the Recursive variable font."""

import hashlib
import math
import os
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FAMILY = "Monochromator Mono"
VERSION = "1.000"
ORIGIN = "Fork of Recursive by The Recursive Project Authors (github.com/arrowtype/recursive)."
# OFL section 2: every copy must carry the copyright notice. Keep in sync with OFL.txt.
COPYRIGHT = (
    "Copyright 2020 The Recursive Project Authors (github.com/arrowtype/recursive); "
    "Copyright 2026 Josias Beem"
)

DIST = Path(__file__).parent / "dist"

# MONO, CASL and CRSV are defined by Recursive
# CUTS has the following scheme: style, axis values, usWeightClass, bold, italic
CUTS = [
    ("Regular", dict(MONO=1, CASL=0, wght=400, slnt=0, CRSV=0), 400, False, False),
    ("Bold", dict(MONO=1, CASL=0, wght=850, slnt=0, CRSV=0), 850, True, False),
    ("Italic", dict(MONO=1, CASL=0.5, wght=400, slnt=-15, CRSV=1), 400, False, True),
    (
        "Bold Italic",
        dict(MONO=1, CASL=0.5, wght=850, slnt=-15, CRSV=1),
        850,
        True,
        True,
    ),
]

# Recursive slants the bar of these ligatures; U+2264 and U+2265 have a flat one.
# Flat, the bar floats, so the build also sets the glyph on the baseline.
SLANTED_BARS = ["less_equal.code", "greater_equal.code"]


def build_id(source):
    """Short hash over every build input. Equal IDs mean equal output."""
    digest = hashlib.sha256()
    digest.update(Path(source).read_bytes())
    digest.update(Path(__file__).read_bytes())
    return digest.hexdigest()[:8]


def read_build_id(font):
    """Read back what set_names wrote into name ID 3. Keep both in sync."""
    return font["name"].getDebugName(3).rsplit(";", 1)[-1]


def set_names(font, style, build):
    font["head"].fontRevision = float(VERSION)

    postscript = (FAMILY + "-" + style).replace(" ", "")
    full = FAMILY if style == "Regular" else FAMILY + " " + style
    names = {
        0: COPYRIGHT,
        1: FAMILY,  # family
        2: style,  # subfamily
        3: VERSION + ";MCHR;" + postscript + ";" + build,  # unique identifier
        4: full,  # full name
        5: "Version " + VERSION + "; build " + build,  # version string
        6: postscript,  # PostScript name, no spaces
        10: ORIGIN,  # description
        16: FAMILY,  # typographic family
        17: style,  # typographic subfamily
    }

    # Write every name twice. Windows is necessary. Macintosh helps old programs.
    for name_id, value in names.items():
        font["name"].setName(value, name_id, 3, 1, 0x409)  # Windows, English
        font["name"].setName(value, name_id, 1, 0, 0)  # Macintosh, English


def set_flags(font, weight, bold, italic):
    os2 = font["OS/2"]
    os2.usWeightClass = weight
    # fsSelection: bit 0 italic, bit 5 bold, bit 6 regular
    os2.fsSelection &= ~0b1100001
    os2.fsSelection |= (italic << 0) | (bold << 5) | ((not bold and not italic) << 6)
    # macStyle: bit 0 bold, bit 1 italic
    font["head"].macStyle &= ~0b11
    font["head"].macStyle |= (bold << 0) | (italic << 1)
    font["post"].italicAngle = -15.0 if italic else 0.0


def enable_code_ligatures(font):
    moved = 0
    for feature in font["GSUB"].table.FeatureList.FeatureRecord:
        if feature.FeatureTag == "dlig":
            feature.FeatureTag = "calt"
            moved += 1
    return moved


def bake_ss12(font):
    gsub = font["GSUB"].table
    alternates = {}
    for feature in gsub.FeatureList.FeatureRecord:
        if feature.FeatureTag == "ss12":
            for index in feature.Feature.LookupListIndex:
                for subtable in gsub.LookupList.Lookup[index].SubTable:
                    alternates.update(subtable.mapping)

    baked = 0
    for table in font["cmap"].tables:
        for code, glyph in table.cmap.items():
            if glyph in alternates:
                table.cmap[code] = alternates[glyph]
                baked += 1
    return baked


def flattest(points, offset):
    """The factor f that makes y - f * offset(x) as flat as possible over the points."""

    def height(f):
        levels = [y - f * offset(x) for x, y in points]
        return max(levels) - min(levels)

    # The height bends only where two points reach the same level, so f levels a pair.
    pairs = [(a, b) for a in points for b in points if offset(a[0]) != offset(b[0])]
    factors = {(b[1] - a[1]) / (offset(b[0]) - offset(a[0])) for a, b in pairs}
    return min(factors, key=height)


def flatten_bar(font, name):
    """Lay the bar of one ligature flat on the baseline. Return the slant removed."""
    glyph = font["glyf"][name]
    assert glyph.numberOfContours == 2, name + " is not a bar under an arm"

    # Work upright: in the italics a point that moves down must also move along the
    # italic angle, or the bar slips out from under the arm.
    lean = math.tan(math.radians(-font["post"].italicAngle))
    upright = [(x - lean * y, y) for x, y in glyph.coordinates]

    # The bar lies under the arm, so its highest point is the lower one.
    split = glyph.endPtsOfContours[0] + 1
    contours = [range(split), range(split, len(upright))]
    bar = min(contours, key=lambda c: max(upright[i][1] for i in c))
    points = [upright[i] for i in bar]
    center = (min(x for x, _ in points) + max(x for x, _ in points)) / 2

    # Shear around the center: x stays put, so the vertical cut ends stay vertical.
    # Then take out the bend of the casual italics; the ends drop from the arm tips.
    slant = flattest(points, lambda x: x - center)
    sheared = [(x, y - slant * (x - center)) for x, y in points]
    bend = flattest(sheared, lambda x: (x - center) ** 2)
    for i, (x, y) in zip(bar, sheared):
        upright[i] = (x, round(y - bend * (x - center) ** 2))

    bottom = min(y for _, y in upright)
    for i, (x, y) in enumerate(upright):
        glyph.coordinates[i] = (x + lean * (y - bottom), y - bottom)
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = (font["hmtx"][name][0], glyph.xMin)
    return slant


def main(source):
    DIST.mkdir(exist_ok=True)
    build = build_id(source)
    print("build " + build)

    for style, axes, weight, bold, italic in CUTS:
        # Get Recursive font
        font = instancer.instantiateVariableFont(
            TTFont(source), axes, updateFontNames=False
        )
        set_names(font, style, build)
        set_flags(font, weight, bold, italic)

        assert enable_code_ligatures(font), "the font has no dlig feature"
        assert bake_ss12(font), "the font has no ss12 feature"

        for name in SLANTED_BARS:
            assert flatten_bar(font, name), name + " has no slant to remove"

        target = DIST / ("MonochromatorMono-" + style.replace(" ", "") + ".ttf")
        font.save(target)

        print("  %-32s %4d KB" % (target.name, target.stat().st_size // 1024))


if __name__ == "__main__":
    source = os.environ.get("RECURSIVE_VF")

    if not source:
        raise SystemExit(
            'No source font. Start the build with "nix develop --command python3 build.py"'
        )

    main(source)
