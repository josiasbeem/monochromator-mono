"""Draw how our glyphs differ from Recursive, as one picture per style in glyphs/."""

from io import BytesIO

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageChops, ImageDraw, ImageFont

import build

# One entry per kind of change, with a description and lines of samples. Each picture
# leaves out the samples that look the same in its style.
CHANGES = [
    ("No spurs at the upper left, straight leg on R", ["B D E F P R"]),
    ("J with a longer hook, L and Z without one, straight K and Q, plain U", ["J K L Q U Z"]),
    ("Rare characters to match", ["Đ Ł ẞ ฿ ₿ ₹ ₭ Ǆ Ǳ Ǉ"]),
    ("Crossbar as low as in Bold", ["f"]),
    ("Full feet on i and l, plainer r, straight v and w", ["i l r v w"]),
    ("Open holes", ["% ‰"]),
    ("Straight stems and flat ends", ["( )"]),
    ("Full-size signs above a flat bar", ["<= >= ≤ ≥"]),
    (
        "Straight bars and matching heads on all arrows",
        ["-> --> <- <!--", "=> >- -< >>- -<<", "→ ← ↑ ↓ ↔ ↕ ↖ ↗ ↘ ↙"],
    ),
    ("New ligature for :=, raised × in numbers, simpler @ by default", [":= 0x40 @"]),
]

# Recursive only shows its code ligatures when they're turned on.
FEATURES = ["dlig"]

# The colors come from the Monochromator theme.
CARD = "#0e0e11"
RULE = "#2b2b2f"
TITLE = "#f4f4f5"
DESCRIPTION = "#808087"
SAME = "#cbccd0"
REMOVED = "#ff4a4b"
ADDED = "#30df81"

# in pixels, at twice the size GitHub shows them, so that they're sharp on any screen
HALF = 1000  # Recursive gets the left half of the picture, our font the right one
MARGIN = 64
SAMPLE_SIZE = 110
SAMPLE_GAP = 20
SAMPLE_LINE = 132
TITLE_SIZE = 34
TITLE_LINE = 112
DESCRIPTION_SIZE = 28
DESCRIPTION_LINE = 84


def load(font):
    """Return the font for drawing, with its outlines exactly as they are."""
    # FreeType moves the edges of unhinted outlines to whole pixels, a little differently
    # in each font. It leaves them alone if the font brings a hinting program of its own,
    # so give it one that does nothing.
    font["prep"].program.fromAssembly(["PUSHB[ ] 0", "POP[ ]"] * 3)
    data = BytesIO()
    font.save(data)
    data.seek(0)
    return ImageFont.truetype(data, SAMPLE_SIZE)


def draw_samples(font, samples):
    """Draw a line of samples, white on black, so that it can serve as a mask."""
    line = Image.new("L", (HALF, SAMPLE_LINE))
    x = MARGIN
    for sample in samples:
        position = (x, SAMPLE_LINE * 3 // 4)
        ImageDraw.Draw(line).text(position, sample, 255, font, "ls", features=FEATURES)
        x += len(sample) * font.getlength("0") + SAMPLE_GAP
    return line


def look_different(sample, recursive, ours):
    old, new = draw_samples(recursive, [sample]), draw_samples(ours, [sample])
    return ImageChops.difference(old, new).getbbox() is not None


def draw_picture(style, recursive, ours):
    changes = []
    for description, lines in CHANGES:
        lines = [[s for s in line.split() if look_different(s, recursive, ours)] for line in lines]
        lines = [samples for samples in lines if samples]
        if lines:
            changes.append((description, lines))

    sample_lines = sum(len(lines) for _, lines in changes)
    height = TITLE_LINE + len(changes) * DESCRIPTION_LINE + sample_lines * SAMPLE_LINE + MARGIN
    picture = Image.new("RGB", (2 * HALF, height), CARD)
    draw = ImageDraw.Draw(picture)

    title_font = ours.font_variant(size=TITLE_SIZE)
    draw.text((MARGIN, MARGIN), "Recursive", TITLE, title_font, "lm")
    draw.text((HALF + MARGIN, MARGIN), "Monochromator Mono " + style, TITLE, title_font, "lm")

    small_font = ours.font_variant(size=DESCRIPTION_SIZE)
    y = TITLE_LINE
    for description, lines in changes:
        draw.line((MARGIN, y, 2 * HALF - MARGIN, y), RULE, 2)
        draw.text((MARGIN, y + DESCRIPTION_LINE // 2), description, DESCRIPTION, small_font, "lm")
        y += DESCRIPTION_LINE
        for samples in lines:
            old, new = draw_samples(recursive, samples), draw_samples(ours, samples)
            picture.paste(SAME, (0, y), old)
            picture.paste(REMOVED, (0, y), ImageChops.subtract(old, new))
            picture.paste(SAME, (HALF, y), new)
            picture.paste(ADDED, (HALF, y), ImageChops.subtract(new, old))
            y += SAMPLE_LINE
    return picture


def main():
    build.main()

    for style, axes in build.CUTS:
        file_name = style.replace(" ", "")
        recursive = load(instancer.instantiateVariableFont(TTFont(build.RECURSIVE), axes))
        ours = load(TTFont(build.DIST / f"MonochromatorMono-{file_name}.ttf"))

        target = build.GLYPHS / (file_name + ".png")
        # A palette of 256 colors cuts the file to about a third.
        draw_picture(style, recursive, ours).quantize().save(target, optimize=True)
        print("  " + str(target.relative_to(build.ROOT)))


if __name__ == "__main__":
    main()
