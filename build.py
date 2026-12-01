#!/usr/bin/env python3
"""Build Monochromator Mono from the Recursive variable font."""

import hashlib
import math
import os
import string
from pathlib import Path

from fontTools.otlLib.builder import (
    buildCoverage,
    buildLigatureSubstSubtable,
    buildLookup,
    buildSingleSubstSubtable,
)
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.pens.recordingPen import RecordingPen, replayRecording
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._g_l_y_f import (
    OVERLAP_COMPOUND,
    ROUND_XY_TO_GRID,
    flagOverlapSimple,
)
from fontTools.varLib import instancer

FAMILY = "Monochromator Mono"
VERSION = "1.005"
ORIGIN = "Fork of Recursive by The Recursive Project Authors (github.com/arrowtype/recursive)."
# OFL section 2: every copy must carry the copyright notice. Keep in sync with OFL.txt.
COPYRIGHT = (
    "Copyright 2020 The Recursive Project Authors (github.com/arrowtype/recursive); "
    "Copyright 2026 Josias Beem"
)

DIST = Path(__file__).parent / "dist"

# MONO, CASL and CRSV are Recursive's own axes: monospace, casual and cursive.
# One entry per style: name, axis values, usWeightClass, bold, italic.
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

# In Recursive, these ligatures have a slanted bar and an arm that rises above < and >.
# We lay the bar flat on the baseline and bring the arm down. Each ligature maps to
# (the glyph whose height and position in the cells it copies, the glyph whose gap
# between bar and arm it copies). The width stays Recursive's, because a wider
# ligature makes the lowered arm even flatter.
SLANTED_BARS = {
    "less_equal.code": ("less", "lessequal"),
    "greater_equal.code": ("greater", "greaterequal"),
}

# Recursive draws round brackets as one long arc. We redraw them with a straight
# stem, corners that curve inward and flat ends.
# Pairs of (opening, closing) glyphs. Round shapes look smaller than [ and { at the
# same size, so the brackets extend by PAREN_GROW times their height at each end and
# reach PAREN_WIDEN units further in. In every weight, the inner corner is at least
# PAREN_INNER_CORNER of the height, so bold brackets stay round inside instead of
# looking like [. The straight part of the stem is at most PAREN_STRAIGHT of the
# height. Otherwise the thin stroke of Regular and Italic leaves a long straight
# stem, and the brackets look like [ with rounded corners.
PARENS = [("parenleft", "parenright"), ("parenleft.case", "parenright.case")]
PAREN_GROW = 0.04
PAREN_WIDEN = 40
PAREN_INNER_CORNER = 0.19
PAREN_STRAIGHT = 0.20

# Recursive draws -> and <- with a tapering bar running into an open head, higher up
# than - and >. We build them from - and > or < instead, each in its own cell, and run
# the bar of - into the tip of the head. Each ligature maps to its characters, one per
# cell.
ARROWS = {
    "hyphen_greater.code": "->",
    "hyphen_hyphen_greater.code": "-->",
    "less_hyphen.code": "<-",
}
# These ligatures already have a straight bar, so they only move down to the height
# of -.
LOWERED_ARROWS = [
    "greater_hyphen.code",  # >-
    "hyphen_less.code",  # -<
    "greater_greater_hyphen.code",  # >>-
    "hyphen_less_less.code",  # -<<
]
# <!-- starts with the arrow <- and pairs with -->, so its arrow is drawn like <- and
# its line moves down to the height of -. The ! stays where it is.
COMMENT_OPEN = "less_exclam_hyphen_hyphen.code"

# Recursive has no := ligature, so we add one: a period dot level with each bar of the
# =, one bar thickness to its left. Like the other ligatures, it sits in the middle of
# its two cells. It doesn't form next to another : or =, whether that one stands alone
# or at the edge of another ligature, so ::=, =:= and ==:= stay as they are.
COLON_EQUAL = "colon_equal.code"
COLON_EQUAL_NOT_NEXT_TO = ["colon", "equal"]

# Recursive shows the x in 0xFF and 1920x1080 as a letter. We swap it for a
# multiplication sign raised to the middle of the digits, when the x follows a 0 and
# comes before a hex digit, or sits between two digits. Up to X_MULTIPLY_LOOKBACK
# digits after a letter or _ belong to a name, as in mat2x3 or uint8x16_t, so the x
# after them stays a letter.
X_MULTIPLY = "x.multiply"
X_MULTIPLY_LOOKBACK = 4


def build_id(source):
    """Return a short hash of all build inputs. The same ID means the same output."""
    digest = hashlib.sha256()
    digest.update(Path(source).read_bytes())
    digest.update(Path(__file__).read_bytes())
    return digest.hexdigest()[:8]


def read_build_id(font):
    """Return the build ID that set_names wrote into name ID 3. Keep both in sync."""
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

    # Write each name twice: Windows requires it, and Mac records help older apps.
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
    """Return the factor f that makes y - f * offset(x) flattest across the points."""

    def height(f):
        levels = [y - f * offset(x) for x, y in points]
        return max(levels) - min(levels)

    # height(f) only bends where two points are level, so the best f levels some pair.
    pairs = [(a, b) for a in points for b in points if offset(a[0]) != offset(b[0])]
    factors = {(b[1] - a[1]) / (offset(b[0]) - offset(a[0])) for a, b in pairs}
    return min(factors, key=height)


def bar_and_arm(glyph, coordinates):
    """Split a <= or >= glyph into (bar, arm). The bar is the lower contour."""
    split = glyph.endPtsOfContours[0] + 1
    contours = [range(split), range(split, len(coordinates))]
    return sorted(contours, key=lambda c: max(coordinates[i][1] for i in c))


def flatten_bar(font, name, height_from, gap_from):
    """Flatten the bar, lower the arm and center a ligature. Return the removed slant."""
    glyph = font["glyf"][name]
    assert glyph.numberOfContours == 2, name + " is not a bar under an arm"

    # Work in upright coordinates: in the italics, a point that moves down also has to
    # move along the italic angle, or the bar slides out from under the arm.
    lean = math.tan(math.radians(-font["post"].italicAngle))
    upright = [(x - lean * y, y) for x, y in glyph.coordinates]
    bar, arm = bar_and_arm(glyph, upright)
    points = [upright[i] for i in bar]
    center = (min(x for x, _ in points) + max(x for x, _ in points)) / 2

    # Shear around the center so that x stays put and the vertical ends stay vertical.
    # Then remove the curve of the casual italics, whose ends droop from the arm tips.
    slant = flattest(points, lambda x: x - center)
    sheared = [(x, y - slant * (x - center)) for x, y in points]
    bend = flattest(sheared, lambda x: (x - center) ** 2)
    for i, (x, y) in zip(bar, sheared):
        upright[i] = (x, round(y - bend * (x - center) ** 2))

    # Fold both halves of the arm around its tip until the glyph is as tall as
    # height_from, then move the arm down until its gap matches gap_from. The arm is
    # highest at its open end, so the tip is on the other side.
    other = font["glyf"][gap_from]
    other_bar, other_arm = bar_and_arm(other, other.coordinates)
    other_ys = [y for _, y in other.coordinates]
    gap = min(other_ys[i] for i in other_arm) - max(other_ys[i] for i in other_bar)
    font["glyf"][height_from].recalcBounds(font["glyf"])
    bar_ys = [upright[i][1] for i in bar]
    arm_ys = [upright[i][1] for i in arm]
    target = font["glyf"][height_from].yMax - (max(bar_ys) - min(bar_ys)) - gap
    xs = [upright[i][0] for i in arm]
    highest = max(arm, key=lambda i: upright[i][1])
    tip = min(xs) if upright[highest][0] > (min(xs) + max(xs)) / 2 else max(xs)
    span = max(abs(x - tip) for x in xs)
    fold = (max(arm_ys) - min(arm_ys) - target) / 2 / span
    assert fold > 0, name + " is not taller than " + height_from
    middle = (min(arm_ys) + max(arm_ys)) / 2
    # Points near the middle move less, ramping up over the size of the largest drop,
    # so the overlapping strokes at the inner tip keep their order and never cross.
    for i in arm:
        x, y = upright[i]
        side = max(-1, min(1, (y - middle) / (fold * span)))
        upright[i] = (x, y - side * fold * abs(x - tip))
    lift = min(upright[i][1] for i in arm) - max(bar_ys) - gap
    for i in arm:
        upright[i] = (upright[i][0], upright[i][1] - lift)

    # Center the ink the way height_from sits in its cell. Recursive puts <= a little
    # left of the middle and >= a little right of it.
    ink_xs = [x for x, _ in upright]
    reference = [x - lean * y for x, y in font["glyf"][height_from].coordinates]
    cell = font["hmtx"][height_from][0]
    middle = font["hmtx"][name][0] / 2 + (min(reference) + max(reference)) / 2 - cell / 2
    shift = middle - (min(ink_xs) + max(ink_xs)) / 2
    upright = [(x + shift, y) for x, y in upright]

    bottom = min(y for _, y in upright)
    for i, (x, y) in enumerate(upright):
        glyph.coordinates[i] = (x + lean * (y - bottom), y - bottom)
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = (font["hmtx"][name][0], glyph.xMin)
    return slant


def draw_paren(pen, stem, reach, bottom, top, stroke, corner):
    """Draw an opening round bracket: stem at x = stem, curved corners out to reach."""
    k = 0.5523  # handle length of a cubic quarter ellipse
    rx, ry = reach - stem, corner
    rxi, ryi = rx - stroke, ry - stroke
    pen.moveTo((reach, top))
    pen.curveTo((reach - k * rx, top), (stem, top - ry + k * ry), (stem, top - ry))
    pen.lineTo((stem, bottom + ry))
    pen.curveTo((stem, bottom + ry - k * ry), (reach - k * rx, bottom), (reach, bottom))
    pen.lineTo((reach, bottom + stroke))
    pen.curveTo(
        (reach - k * rxi, bottom + stroke),
        (stem + stroke, bottom + ry - k * ryi),
        (stem + stroke, bottom + ry),
    )
    pen.lineTo((stem + stroke, top - ry))
    pen.curveTo(
        (stem + stroke, top - ry + k * ryi),
        (reach - k * rxi, top - stroke),
        (reach, top - stroke),
    )
    pen.closePath()


def rebuild_parens(font, opening, closing):
    """Redraw a pair of round brackets with the position, height, stroke and reach of
    Recursive's opening bracket. The italics get the same shape, slanted."""
    glyf = font["glyf"]
    glyphs = font.getGlyphSet()
    lean = math.tan(math.radians(-font["post"].italicAngle))
    bounds = BoundsPen(glyphs)
    glyphs[opening].draw(bounds)
    left, bottom, right, top = bounds.bounds
    middle = (bottom + top) / 2

    def inside(x):
        pen = PointInsidePen(glyphs, (x, middle))
        glyphs[opening].draw(pen)
        return pen.getResult()

    # Scan across the middle to find where the stem starts and how thick it is.
    stem = [x for x in range(int(left), int(right) + 1) if inside(x)]
    stroke = stem[-1] + 1 - stem[0]
    start = stem[0] - lean * middle
    reach = max(x - lean * y for x, y in glyf[opening].coordinates) + PAREN_WIDEN
    grow = PAREN_GROW * (top - bottom)
    bottom, top = bottom - grow, top + grow
    height = top - bottom
    round_inside = stroke + PAREN_INNER_CORNER * height
    short_stem = (1 - PAREN_STRAIGHT) * height / 2
    corner = max(round_inside, short_stem)
    advance = font["hmtx"][opening][0]

    # The closing bracket mirrors the opening one around the axis of Recursive's own
    # pair. Upright, that's the middle of the cell; in the italics it's further left.
    def upright_middle(name):
        xs = [x - lean * y for x, y in glyf[name].coordinates]
        return (min(xs) + max(xs)) / 2

    axis = (upright_middle(opening) + upright_middle(closing)) / 2
    for name, mirror in ((opening, False), (closing, True)):
        pen = TTGlyphPen(None)
        flip, shift = (-1, 2 * axis) if mirror else (1, 0)
        # draw_paren draws counterclockwise; mirroring the closing one reverses that.
        outline = Cu2QuPen(pen, max_err=1.0, reverse_direction=not mirror)
        slanted = TransformPen(outline, (flip, 0, lean, 1, shift, 0))
        draw_paren(slanted, start, reach, bottom, top, stroke, corner)
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        font["hmtx"][name] = (advance, glyph.xMin)


def covers(glyphs, name, x, y, lean):
    """Return whether the glyph covers the upright point (x, y)."""
    pen = PointInsidePen(glyphs, (x + lean * y, y))
    glyphs[name].draw(pen)
    return pen.getResult()


def tip_middle(font, name, y, from_right):
    """Return the upright x halfway between the point of a > or < glyph and its inner
    corner, at height y. The glyph is solid there, so a bar can end inside it."""
    glyphs = font.getGlyphSet()
    lean = math.tan(math.radians(-font["post"].italicAngle))
    xs = [round(x - lean * py) for x, py in font["glyf"][name].coordinates]
    scan = range(max(xs), min(xs) - 1, -1) if from_right else range(min(xs), max(xs) + 1)
    # Walk in from the point and keep the first solid run, from the tip to the corner.
    run = []
    for x in scan:
        if covers(glyphs, name, x, y, lean):
            run.append(x)
        elif run:
            break
    assert run, name + " has no point at height " + str(y)
    return (run[0] + run[-1]) / 2


def draw_bar(pen, font, left, right):
    """Draw a - stretched from upright x = left to x = right, keeping its end shapes."""
    lean = math.tan(math.radians(-font["post"].italicAngle))
    xs = [x - lean * y for x, y in font["glyf"]["hyphen"].coordinates]
    middle = (min(xs) + max(xs)) / 2

    def stretch(point):
        x, y = point
        shift = left - min(xs) if x - lean * y < middle else right - max(xs)
        return (x + shift, y)

    recording = RecordingPen()
    font.getGlyphSet()["hyphen"].draw(recording)
    replayRecording([(op, [stretch(p) for p in points]) for op, points in recording.value], pen)


def draw_arrow(pen, font, head, place, tail):
    """Draw the head (> or <) moved right by place, and the bar of - from upright
    x = tail into the tip of the head, which hides the end of the bar."""
    glyphs = font.getGlyphSet()
    lean = math.tan(math.radians(-font["post"].italicAngle))
    ys = [y for _, y in font["glyf"]["hyphen"].coordinates]
    middle = (min(ys) + max(ys)) / 2
    tip = place + tip_middle(font, head, middle, from_right=head == "greater")
    for y in (min(ys), max(ys)):
        assert covers(glyphs, head, tip - place, y, lean), head + " shows the end of the bar"

    glyphs[head].draw(TransformPen(pen, (1, 0, 0, 1, place, 0)))
    left, right = sorted((tail, tip))
    draw_bar(pen, font, left, right)


def draw_arrow_ligature(font, name, characters):
    """Draw an arrow ligature such as "->" from - and > or <, each in its own cell."""
    glyf = font["glyf"]
    lean = math.tan(math.radians(-font["post"].italicAngle))
    cell = font["hmtx"]["hyphen"][0]
    advance = font["hmtx"][name][0]
    assert advance == len(characters) * cell, name + " is not " + characters
    xs = [x - lean * y for x, y in glyf["hyphen"].coordinates]

    pen = TTGlyphPen(None)
    if characters.endswith(">"):
        draw_arrow(pen, font, "greater", advance - cell, min(xs))
    else:
        assert characters.startswith("<"), characters + " has no head"
        draw_arrow(pen, font, "less", 0, advance - cell + max(xs))
    glyph = pen.glyph()
    # Bar and head overlap. Some Apple renderers only fill overlaps correctly with this
    # flag, and the instancer sets it on Recursive's glyphs too.
    glyph.flags[0] |= flagOverlapSimple
    glyph.recalcBounds(glyf)
    glyf[name] = glyph
    font["hmtx"][name] = (advance, glyph.xMin)


def lower_arrow(font, name):
    """Move a ligature down until its bar, the flattest contour, is level with -."""
    glyph = font["glyf"][name]
    lean = math.tan(math.radians(-font["post"].italicAngle))
    contours, start = [], 0
    for end in glyph.endPtsOfContours:
        contours.append([y for _, y in glyph.coordinates[start : end + 1]])
        start = end + 1
    bar = min(contours, key=lambda ys: max(ys) - min(ys))
    hyphen = [y for _, y in font["glyf"]["hyphen"].coordinates]
    rise = round((min(hyphen) + max(hyphen) - min(bar) - max(bar)) / 2)
    # In the italics, moving a glyph down also means moving it along the italic angle.
    glyph.coordinates.translate((lean * rise, rise))
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = (font["hmtx"][name][0], glyph.xMin)


def pen_contours(glyph):
    """Return the contours of a glyph, each as the list of pen calls that draws it."""
    recording = RecordingPen()
    glyph.draw(recording)
    contours = [[]]
    for call in recording.value:
        contours[-1].append(call)
        if call[0] == "closePath":
            contours.append([])
    return contours[:-1]


def draw_comment_open(font, name):
    """Redraw <!-- with the arrow of <- and its line at the height of -; keep the !."""
    glyf = font["glyf"]
    glyphs = font.getGlyphSet()
    lean = math.tan(math.radians(-font["post"].italicAngle))

    def points(contour):
        return [point for _, call_points in contour for point in call_points]

    def upright_xs(contour):
        return [x - lean * y for x, y in points(contour)]

    # The ! is a shifted copy of the ! glyph, with the arrow before it and the line
    # after it. Rounding can move single points of the copy by one unit.
    def moved_copy(contour, other):
        ours, theirs = points(contour), points(other)
        dxs = [x - other_x for (x, _), (other_x, _) in zip(ours, theirs)]
        dys = [y - other_y for (_, y), (_, other_y) in zip(ours, theirs)]
        same_shape = max(dxs) - min(dxs) <= 1 and max(dys) - min(dys) <= 1
        return len(ours) == len(theirs) and same_shape

    contours = pen_contours(glyphs[name])
    exclam = pen_contours(glyphs["exclam"])
    bang = [c for c in contours if any(moved_copy(c, other) for other in exclam)]
    bang_xs = [x for contour in bang for x in upright_xs(contour)]
    arrow = [c for c in contours if max(upright_xs(c)) < min(bang_xs)]
    line = [c for c in contours if min(upright_xs(c)) > max(bang_xs)]
    assert bang and arrow and line, name + " is not an arrow, a ! and a line"
    assert len(bang) + len(arrow) + len(line) == len(contours), name + " has more parts"

    hyphen = [y for _, y in glyf["hyphen"].coordinates]
    line_ys = [y for contour in line for _, y in points(contour)]
    rise = round((min(hyphen) + max(hyphen) - min(line_ys) - max(line_ys)) / 2)
    pen = TTGlyphPen(None)
    draw_arrow(pen, font, "less", 0, max(x for contour in arrow for x in upright_xs(contour)))
    for contour in bang:
        replayRecording(contour, pen)
    # In the italics, moving the line down also means moving it along the italic angle.
    lowered = TransformPen(pen, (1, 0, 0, 1, lean * rise, rise))
    for contour in line:
        replayRecording(contour, lowered)
    glyph = pen.glyph()
    # Bar and head overlap, see draw_arrow_ligature.
    glyph.flags[0] |= flagOverlapSimple
    glyph.recalcBounds(glyf)
    glyf[name] = glyph
    font["hmtx"][name] = (font["hmtx"][name][0], glyph.xMin)


def draw_colon_equal(font, name):
    """Draw := as one glyph across two cells: a dot level with each bar of =, then =."""
    glyf = font["glyf"]
    equal, period = glyf["equal"], glyf["period"]
    assert equal.numberOfContours == 2, "= is not two bars"
    lean = math.tan(math.radians(-font["post"].italicAngle))
    cell = font["hmtx"]["equal"][0]
    advance = 2 * cell

    split = equal.endPtsOfContours[0] + 1
    ys = [y for _, y in equal.coordinates]
    bars = [ys[:split], ys[split:]]
    gap = max(bars[0]) - min(bars[0])

    def upright_xs(glyph):
        return [x - lean * y for x, y in glyph.coordinates]

    # Upright, the pair sits in the middle of its two cells, plus the offset the = has
    # in its own cell. In the italics, that offset puts := where Recursive puts its
    # other ligatures, such as == and ::.
    dot_xs, equal_xs = upright_xs(period), upright_xs(equal)
    dot_width = max(dot_xs) - min(dot_xs)
    width = dot_width + gap + max(equal_xs) - min(equal_xs)
    shift = (min(equal_xs) + max(equal_xs)) / 2 - cell / 2
    left = (advance - width) / 2 + shift

    pen = TTGlyphPen(font.getGlyphSet())
    dot_ys = [y for _, y in period.coordinates]
    for bar in bars:
        rise = round((min(bar) + max(bar) - min(dot_ys) - max(dot_ys)) / 2)
        # In the italics, moving a dot up also means moving it along the italic angle.
        pen.addComponent("period", (1, 0, 0, 1, left - min(dot_xs) + lean * rise, rise))
    pen.addComponent("equal", (1, 0, 0, 1, left + dot_width + gap - min(equal_xs), 0))
    glyph = pen.glyph()
    glyph.recalcBounds(glyf)

    font.setGlyphOrder(font.getGlyphOrder() + [name])
    glyf[name] = glyph
    font["hmtx"][name] = (advance, glyph.xMin)


def ligatures(font):
    """Yield every ligature in the GSUB as (component glyphs, ligature glyph)."""
    for lookup in font["GSUB"].table.LookupList.Lookup:
        if lookup.LookupType == 4:
            for subtable in lookup.SubTable:
                for first, entries in subtable.ligatures.items():
                    for entry in entries:
                        yield [first, *entry.Component], entry.LigGlyph


def add_ligature(font, glyphs, ligature, not_next_to):
    """Add the ligature to calt the way Recursive adds its code ligatures: a contextual
    lookup checks guards, then calls a ligature lookup. The guards block it next to a
    glyph from not_next_to, whether that glyph stands alone or at the edge of another
    ligature."""
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup

    # Other ligatures form first and hide their glyphs, like == in ==:=, so a ligature
    # that starts or ends with such a glyph is a guard too.
    joined = list(ligatures(font))
    before = not_next_to + [lig for parts, lig in joined if parts[-1] in not_next_to]
    after = not_next_to + [lig for parts, lig in joined if parts[0] in not_next_to]

    lookups.append(buildLookup([buildLigatureSubstSubtable({tuple(glyphs): ligature})]))
    call = otTables.SubstLookupRecord()
    call.SequenceIndex = 0
    call.LookupListIndex = len(lookups) - 1

    # The first matching rule wins. A guard is a rule that calls no lookup.
    def rule(back, ahead, calls):
        chain = otTables.ChainSubRule()
        chain.Backtrack, chain.Input, chain.LookAhead = back, glyphs[1:], ahead
        chain.SubstLookupRecord = calls
        return chain

    rules = otTables.ChainSubRuleSet()
    rules.ChainSubRule = (
        [rule([glyph], [], []) for glyph in before]
        + [rule([], [glyph], []) for glyph in after]
        + [rule([], [], [call])]
    )
    context = otTables.ChainContextSubst()
    context.Format = 1
    context.Coverage = otTables.Coverage()
    context.Coverage.glyphs = glyphs[:1]
    context.ChainSubRuleSet = [rules]
    lookups.append(buildLookup([context]))

    # Lookups run in the order of the lookup list. The new one runs last, so Recursive's
    # own ligatures keep their glyphs, like => in :=> and ?: in ?:=.
    for feature in gsub.FeatureList.FeatureRecord:
        if feature.FeatureTag == "calt":
            feature.Feature.LookupListIndex.append(len(lookups) - 1)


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


def draw_x_multiply(font, name):
    """Draw the multiplication sign raised to the middle of the digits."""
    glyf = font["glyf"]
    lean = math.tan(math.radians(-font["post"].italicAngle))
    digit, sign = glyf["zero"], glyf["multiply"]
    digit.recalcBounds(glyf)
    sign.recalcBounds(glyf)
    rise = round((digit.yMin + digit.yMax - sign.yMin - sign.yMax) / 2)

    pen = TTGlyphPen(font.getGlyphSet())
    # In the italics, moving the sign up also means moving it along the italic angle.
    pen.addComponent("multiply", (1, 0, 0, 1, lean * rise, rise))
    # The two strokes of the sign overlap. Some Apple renderers only fill such an
    # outline correctly with OVERLAP_COMPOUND, which the instancer sets elsewhere too.
    glyph = pen.glyph(componentFlags=ROUND_XY_TO_GRID | OVERLAP_COMPOUND)
    glyph.recalcBounds(glyf)

    font.setGlyphOrder(font.getGlyphOrder() + [name])
    glyf[name] = glyph
    font["hmtx"][name] = (font["hmtx"]["multiply"][0], glyph.xMin)


def add_x_multiply(font, glyph, lookback):
    """In calt, swap x for the glyph after a 0 and before a hex digit, or between two
    digits, unless the 1 to lookback digits before the x follow a letter or _."""
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup
    ids = font.getReverseGlyphMap()
    xs = glyphs_of(font, "x")
    zeros = glyphs_of(font, "0")
    digits = glyphs_of(font, string.digits)
    hex_digits = glyphs_of(font, string.hexdigits)
    letters = glyphs_of(font, string.ascii_letters + "_")
    # A ligature that forms before this lookup hides its glyphs from the guards. One
    # made only of name characters, like __, belongs to the name; the escape \n doesn't.
    letters |= {lig for parts, lig in ligatures(font) if set(parts) <= letters}

    lookups.append(buildLookup([buildSingleSubstSubtable({x: glyph for x in xs})]))
    call = otTables.SubstLookupRecord()
    call.SequenceIndex = 0
    call.LookupListIndex = len(lookups) - 1

    # One subtable per rule, and the first one that matches wins. A guard calls no
    # lookup. OpenType lists the backtrack glyphs from the nearest one outward.
    def rule(before, after, calls):
        chain = otTables.ChainContextSubst()
        chain.Format = 3
        chain.BacktrackCoverage = [buildCoverage(g, ids) for g in reversed(before)]
        chain.InputCoverage = [buildCoverage(xs, ids)]
        chain.LookAheadCoverage = [buildCoverage(g, ids) for g in after]
        chain.SubstLookupRecord = calls
        return chain

    guards = [rule([letters] + [digits] * n, [], []) for n in range(1, lookback + 1)]
    swaps = [rule([zeros], [hex_digits], [call]), rule([digits], [digits], [call])]
    lookups.append(buildLookup(guards + swaps))
    for feature in gsub.FeatureList.FeatureRecord:
        if feature.FeatureTag == "calt":
            feature.Feature.LookupListIndex.append(len(lookups) - 1)


def main(source):
    DIST.mkdir(exist_ok=True)
    build = build_id(source)
    print("build " + build)

    for style, axes, weight, bold, italic in CUTS:
        font = instancer.instantiateVariableFont(
            TTFont(source), axes, updateFontNames=False
        )
        set_names(font, style, build)
        set_flags(font, weight, bold, italic)

        assert enable_code_ligatures(font), "the font has no dlig feature"
        assert bake_ss12(font), "the font has no ss12 feature"

        for name, (height_from, gap_from) in SLANTED_BARS.items():
            slant = flatten_bar(font, name, height_from, gap_from)
            assert slant, name + " has no slant to remove"

        for opening, closing in PARENS:
            rebuild_parens(font, opening, closing)

        for name, characters in ARROWS.items():
            draw_arrow_ligature(font, name, characters)
        for name in LOWERED_ARROWS:
            lower_arrow(font, name)
        draw_comment_open(font, COMMENT_OPEN)

        draw_colon_equal(font, COLON_EQUAL)
        add_ligature(font, ["colon", "equal"], COLON_EQUAL, COLON_EQUAL_NOT_NEXT_TO)
        add_caret(font, COLON_EQUAL, font["hmtx"]["colon"][0])
        draw_x_multiply(font, X_MULTIPLY)
        add_x_multiply(font, X_MULTIPLY, X_MULTIPLY_LOOKBACK)
        # xAvgCharWidth averages over all glyphs, so the new glyphs change it.
        font["OS/2"].recalcAvgCharWidth(font)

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
