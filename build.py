"""Build Monochromator Mono from Recursive and our own glyphs."""

import hashlib
import string
from pathlib import Path
from types import SimpleNamespace

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPointPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.otTraverse import dfs_base_table
from fontTools.ufoLib import UFOReader
from fontTools.varLib import instancer

FAMILY = "Monochromator Mono"
VERSION = "1.006"
VENDOR = "MCHR"
ORIGIN = "Fork of Recursive by The Recursive Project Authors (github.com/arrowtype/recursive)."
# OFL section 2: every copy must carry the copyright notice. Keep in sync with OFL.txt.
COPYRIGHT = (
    "Copyright 2020 The Recursive Project Authors (github.com/arrowtype/recursive); "
    "Copyright 2026 Josias Beem"
)

ROOT = Path(__file__).parent
DIST = ROOT / "dist"

# The unchanged variable font from github.com/arrowtype/recursive. It provides every
# glyph and feature that isn't ours.
RECURSIVE = ROOT / "recursive" / "Recursive_VF_1.085.ttf"

# fontTools packs GSUB and GPOS in another way when uharfbuzz is installed, as in the dev
# shell. With this turned off, every build gives the same files.
FONTTOOLS_CONFIG = {"fontTools.ttLib.tables.otBase:USE_HARFBUZZ_REPACKER": False}

# Our own glyphs, one UFO per style. glyphs/README.md says what's different about them.
GLYPHS = ROOT / "glyphs"

# MONO, CASL and CRSV are Recursive's own axes: monospace, casual and cursive.
CUTS = [
    ("Regular", dict(MONO=1, CASL=0, wght=400, slnt=0, CRSV=0)),
    ("Bold", dict(MONO=1, CASL=0, wght=850, slnt=0, CRSV=0)),
    ("Italic", dict(MONO=1, CASL=0, wght=400, slnt=-15, CRSV=1)),
    ("Bold Italic", dict(MONO=1, CASL=0, wght=850, slnt=-15, CRSV=1)),
]

# The rules we add to calt, in the feature language of fonts. add_rules fills in the
# classes that start with @.
RULES = """
lookup make_colon_equal {
    sub colon equal by colon_equal.code;
} make_colon_equal;

feature calt {
    # Recursive has no := ligature, so we add one. It doesn't form next to another :
    # or =, so ::= and ==:= stay as they are.
    lookup colon_equal {
        ignore sub @ends_with_colon_or_equal colon' equal';
        ignore sub colon' equal' @starts_with_colon_or_equal;
        sub colon' lookup make_colon_equal equal';
    } colon_equal;

    # The x in 0xFF and 1920x1080 turns into a multiplication sign at the height of the
    # digits. In names like mat2x3 and uint8x16, it stays a letter.
    lookup x_multiply {
        ignore sub @letter @digit @x';
        ignore sub @letter @digit @digit @x';
        ignore sub @letter @digit @digit @digit @x';
        ignore sub @letter @digit @digit @digit @digit @x';
        sub @zero @x' @hex_digit by x.multiply;
        sub @digit @x' @digit by x.multiply;
    } x_multiply;
} calt;
"""


def build_id():
    """Return a short hash of all build inputs. The same ID means the same output."""
    glyph_files = sorted(path for path in GLYPHS.glob("*.ufo/**/*") if path.is_file())
    digest = hashlib.sha256()
    for path in [Path(__file__), RECURSIVE, *glyph_files]:
        digest.update(path.read_bytes())
    return digest.hexdigest()[:8]


def remove_axis_names(font):
    """Remove Recursive's STAT table, which names the axes of the variable font. On Windows,
    it can keep Bold and Italic from being linked to Regular."""
    del font["STAT"]
    font["name"].removeUnusedNames(font)


def set_names(font, style, build):
    font["head"].fontRevision = float(VERSION)
    font["OS/2"].achVendID = VENDOR

    postscript = (FAMILY + "-" + style).replace(" ", "")
    full = FAMILY if style == "Regular" else FAMILY + " " + style
    names = {
        0: COPYRIGHT,
        1: FAMILY,  # family
        2: style,  # subfamily
        3: ";".join([VERSION, VENDOR, postscript, build]),  # unique identifier
        4: full,  # full name
        5: "Version " + VERSION + "; build " + build,  # version string
        6: postscript,  # PostScript name, no spaces
        10: ORIGIN,  # description
        16: FAMILY,  # typographic family
        17: style,  # typographic subfamily
    }

    # Write each name twice: Windows requires it, and Mac records help older apps.
    for name_id, value in names.items():
        font["name"].setName(value, name_id, 3, 1, 0x409)  # Windows, English
        font["name"].setName(value, name_id, 1, 0, 0)  # Macintosh, English


def mark_monospaced(font):
    """Say in every place that the font is monospaced. Programs like Windows Terminal only
    list fonts that say so."""
    font["post"].isFixedPitch = 1
    os2 = font["OS/2"]
    os2.panose.bFamilyType = 2  # Latin text, it decides what the other digits mean
    os2.panose.bProportion = 9  # monospaced
    # The average of all glyphs would be wider than a cell, because of the wide ligatures.
    os2.xAvgCharWidth = font["hmtx"]["space"][0]


def raise_underline(font):
    """Move the line under underlined text up to just below the _.

    VS Code puts this line at the typo descender. For the line height to stay the same,
    the typo metrics must not set it anymore, so USE_TYPO_METRICS goes off. Then hhea
    sets it, and on Windows usWin, which gets the values of hhea. The price is that old
    Windows programs may cut off the highest accents, as in Ů and Ấ."""
    os2, hhea = font["OS/2"], font["hhea"]
    height = hhea.ascent - hhea.descent
    # Any higher, and the line hides the _ in underlined names like string_view.
    os2.sTypoDescender = -round(0.15 * height)
    os2.sTypoAscender = height + os2.sTypoDescender
    os2.fsSelection &= ~(1 << 7)  # USE_TYPO_METRICS
    os2.usWinAscent, os2.usWinDescent = hhea.ascent, -hhea.descent


def enable_code_ligatures(font):
    """Move Recursive's code ligatures to a feature that is on by default."""
    for feature in font["GSUB"].table.FeatureList.FeatureRecord:
        if feature.FeatureTag == "dlig":
            feature.FeatureTag = "calt"


def use_simpler_at(font):
    """Show the @ from the stylistic set ss12 by default."""
    for table in font["cmap"].tables:
        table.cmap[ord("@")] = "at.alt"


def mark_anchors(font, name):
    """Return the anchors of a glyph, the points where combining marks attach to it. In
    our glyph files, an anchor has the name of the first mark that attaches there."""
    anchors = {}
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType == 4:  # mark to base
            for subtable in lookup.SubTable:
                bases = subtable.BaseCoverage.glyphs
                if name in bases:
                    (anchor,) = subtable.BaseArray.BaseRecord[bases.index(name)].BaseAnchor
                    anchors[subtable.MarkCoverage.glyphs[0]] = anchor
    return anchors


def add_glyphs(font, ufo):
    """Put our own glyphs into the font. They replace the ones of the same name."""
    glyf, metrics = font["glyf"], font["hmtx"]
    files = UFOReader(ufo).getGlyphSet()
    for name in sorted(files.keys()):
        if name not in glyf:
            font.setGlyphOrder(font.getGlyphOrder() + [name])

        # A file leaves out what's empty, such as a width of 0.
        glyph, pen = SimpleNamespace(width=0, anchors=[], lib={}), TTGlyphPointPen(glyf)
        files.readGlyph(name, glyph, pen)
        # The pen would only log a warning and leave the part out.
        missing = [part for part, _ in pen.components if part not in glyf]
        assert not missing, f"{name} is built from {missing}, which the font doesn't have"
        glyf[name] = pen.glyph()
        metrics[name] = (glyph.width, 0)
        # Contours may overlap. Some Apple renderers only fill overlaps correctly with a
        # flag, so every glyph gets it, unless its file says that nothing overlaps.
        if glyph.lib.get("public.truetype.overlap", True):
            instancer.setMacOverlapFlags({name: glyf[name]})

        anchors = mark_anchors(font, name)
        for new in glyph.anchors:
            anchor = anchors[new["name"]]
            anchor.XCoordinate, anchor.YCoordinate = new["x"], new["y"]


def ligatures(font):
    """Yield every ligature in the GSUB as (component glyphs, ligature glyph)."""
    for lookup in font["GSUB"].table.LookupList.Lookup:
        if lookup.LookupType == 4:
            for subtable in lookup.SubTable:
                for first, entries in subtable.ligatures.items():
                    for entry in entries:
                        yield [first, *entry.Component], entry.LigGlyph


def glyphs_of(font, characters):
    """Return the glyphs of the characters plus every glyph the GSUB swaps in for them
    one to one, like x.italic for x in the italics. The search stops at the glyphs of
    other characters: frac swaps 2 for ², but ² doesn't count as a digit here."""
    cmap = font.getBestCmap()
    own = {cmap[ord(character)] for character in characters}
    others = set(cmap.values()) - own
    mappings = []
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for subtable in lookup.SubTable:
            if lookup.LookupType == 1:
                mappings.append(subtable.mapping)
            elif lookup.LookupType == 2:
                # ss04 swaps i for i.simple with a multiple substitution of one glyph.
                swaps = subtable.mapping.items()
                mappings.append({g: seq[0] for g, seq in swaps if len(seq) == 1})
    glyphs = set(own)
    grown = True
    while grown:
        more = {mapping[g] for mapping in mappings for g in glyphs if g in mapping}
        more -= others
        grown = not more <= glyphs
        glyphs |= more
    return glyphs


def add_rules(font):
    letters = glyphs_of(font, string.ascii_letters + "_")
    # A ligature hides the glyphs it's made of, so __ counts as a letter, and == as a =.
    joined = list(ligatures(font))
    signs = ["colon", "equal"]
    classes = {
        "ends_with_colon_or_equal": signs + [lig for parts, lig in joined if parts[-1] in signs],
        "starts_with_colon_or_equal": signs + [lig for parts, lig in joined if parts[0] in signs],
        "letter": [*letters, *(lig for parts, lig in joined if set(parts) <= letters)],
        "digit": glyphs_of(font, string.digits),
        "hex_digit": glyphs_of(font, string.hexdigits),
        "zero": glyphs_of(font, "0"),
        "x": glyphs_of(font, "x"),
    }
    definitions = [f"@{name} = [{' '.join(sorted(glyphs))}];" for name, glyphs in classes.items()]

    # feaLib only writes whole tables, so let it fill an empty font and append the lookups
    # to Recursive's. They run last, so its own ligatures win, like => in :=>.
    rules = TTFont()
    rules.setGlyphOrder(font.getGlyphOrder())
    addOpenTypeFeaturesFromString(rules, "\n".join(definitions) + RULES)
    new, gsub = rules["GSUB"].table, font["GSUB"].table
    first = len(gsub.LookupList.Lookup)
    for path in dfs_base_table(new.LookupList):
        if isinstance(path[-1].value, otTables.SubstLookupRecord):
            path[-1].value.LookupListIndex += first
    gsub.LookupList.Lookup += new.LookupList.Lookup

    added = [first + index for index in new.FeatureList.FeatureRecord[0].Feature.LookupListIndex]
    for feature in gsub.FeatureList.FeatureRecord:
        if feature.FeatureTag == "calt":
            feature.Feature.LookupListIndex += added


def add_caret(font, ligature, x):
    """Let the text cursor stop at x in the ligature, as in Recursive's ligatures."""
    caret = otTables.CaretValue()
    caret.Format = 1
    caret.Coordinate = x
    carets = otTables.LigGlyph()
    carets.CaretValue = [caret]
    # Coverage and LigGlyph are parallel lists sorted by glyph ID. A new glyph has the
    # highest ID, so it goes last in both.
    caret_list = font["GDEF"].table.LigCaretList
    caret_list.Coverage.glyphs.append(ligature)
    caret_list.LigGlyph.append(carets)


def set_side_bearings(font):
    """Set the left side bearing of every glyph to the left edge of its outline.
    Composite glyphs like É change along with their parts, so this has to come last."""
    glyf, metrics = font["glyf"], font["hmtx"]
    for name in font.getGlyphOrder():
        if glyf[name].numberOfContours:
            glyf[name].recalcBounds(glyf)
            metrics[name] = (metrics[name][0], glyf[name].xMin)


def main():
    DIST.mkdir(exist_ok=True)
    build = build_id()
    print("build " + build)

    for style, axes in CUTS:
        recursive = TTFont(RECURSIVE, cfg=FONTTOOLS_CONFIG)
        font = instancer.instantiateVariableFont(recursive, axes)
        remove_axis_names(font)
        set_names(font, style, build)
        instancer.setRibbiBits(font)  # bold and italic, by the name of the style
        mark_monospaced(font)
        raise_underline(font)

        enable_code_ligatures(font)
        use_simpler_at(font)

        file_name = style.replace(" ", "")
        add_glyphs(font, GLYPHS / (file_name + ".ufo"))
        add_rules(font)
        add_caret(font, "colon_equal.code", font["hmtx"]["colon"][0])
        set_side_bearings(font)

        target = DIST / ("MonochromatorMono-" + file_name + ".ttf")
        font.save(target)

        print("  %-32s %4d KB" % (target.name, target.stat().st_size // 1024))


if __name__ == "__main__":
    main()
