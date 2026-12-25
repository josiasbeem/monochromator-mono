"""Check the built fonts in dist/, or in the folder given as an argument."""

import subprocess
import sys
import unicodedata
from pathlib import Path

import uharfbuzz
from fontTools.ttLib import TTFont

import build

# A release needs the same version in all of these files.
VERSION_PLACES = {
    "README.md": f"Version-{build.VERSION}-",
    "flake.nix": f'version = "{build.VERSION}"',
    "CHANGELOG.md": f"## [{build.VERSION}]",
}

# Every character takes one cell of this width, also inside a ligature. The only
# exceptions come from Recursive.
CELL = 600
OFF_THE_GRID = ["ʼ", "ﬃ", "- [ ]", "- [x]"]

# What has to work without turning any feature on: a glyph, texts that need it, and texts
# that must do without it.
EXPECTED = [
    ("at.alt", ["@"], []),
    ("hyphen_greater.code", ["->"], []),
    ("colon_equal.code", [":=", "a:=b"], ["::=", ":==", "=:=", "==:=", ":=>", "?:="]),
    ("x.multiply", ["0xFF", "1920x1080"], ["x0", "0xyz", "mat2x3", "uint8x16", "__1x2"]),
]


def shape(font, text):
    """Return the glyphs that the font shows for the text, and their width in cells."""
    buffer = uharfbuzz.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    uharfbuzz.shape(font, buffer)
    glyphs = [font.glyph_to_string(info.codepoint) for info in buffer.glyph_infos]
    return glyphs, sum(position.x_advance for position in buffer.glyph_positions) / CELL


def count_cells(text):
    """Return how many cells the text should take. Accents sit on top of the letter before
    them, and format characters like the zero-width space are invisible."""
    return sum(unicodedata.category(character) not in ("Mn", "Cf") for character in text)


def ligature_texts(font):
    """Return the text behind every ligature that consists of plain characters."""
    characters = {glyph: chr(code) for code, glyph in font.getBestCmap().items()}
    return {
        "".join(characters[glyph] for glyph in parts)
        for parts, _ in build.ligatures(font)
        if all(glyph in characters for glyph in parts)
    }


def check_font(path):
    """Yield everything that's wrong with the font."""
    # Browsers refuse fonts that don't pass the OpenType Sanitizer.
    sanitizer = subprocess.run(["ots-sanitize", path], capture_output=True, text=True)
    if sanitizer.returncode != 0:
        yield "is not a valid font: " + sanitizer.stderr.strip()
        return

    font = TTFont(path)
    if not font["name"].getDebugName(5).endswith(build.build_id()):
        yield "is out of date, run build.py again"

    shaper = uharfbuzz.Font(uharfbuzz.Face(uharfbuzz.Blob.from_file_path(path)))
    texts = {chr(code) for code in font.getBestCmap()} | ligature_texts(font)
    for _, needed, unwanted in EXPECTED:
        texts.update(needed + unwanted)
    for text in sorted(texts.difference(OFF_THE_GRID)):
        _, width = shape(shaper, text)
        if width != count_cells(text):
            yield f"{text!r} is {width:g} cells wide instead of {count_cells(text)}"

    for glyph, needed, unwanted in EXPECTED:
        for text in needed:
            if glyph not in shape(shaper, text)[0]:
                yield f"{text!r} doesn't show {glyph}"
        for text in unwanted:
            if glyph in shape(shaper, text)[0]:
                yield f"{text!r} must not show {glyph}"


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else build.DIST
    problems = [
        f"{name} doesn't have the version {build.VERSION}"
        for name, text in VERSION_PLACES.items()
        if text not in (build.ROOT / name).read_text()
    ]

    paths = sorted(folder.glob("*.ttf"))
    if len(paths) != len(build.CUTS):
        problems.append(f"{folder} has {len(paths)} fonts instead of {len(build.CUTS)}")
    for path in paths:
        problems += [f"{path.name}: {problem}" for problem in check_font(path)]

    if problems:
        sys.exit("\n".join(problems))
    print(f"{len(paths)} fonts are fine")


if __name__ == "__main__":
    main()
