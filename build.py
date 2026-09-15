#!/usr/bin/env python3
"""Build Monochromator Mono from the Recursive variable font."""

import hashlib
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
