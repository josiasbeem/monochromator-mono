# Our own glyphs

These are the glyphs that differ from Recursive, with one [UFO](https://unifiedfontobject.org) per style. Each glyph is a small text file, and font editors like [FontForge](https://fontforge.org) can open the whole folder. The build puts them into the font and takes everything else from the unchanged file in `recursive/`.

## Compared with Recursive

Recursive is on the left, and Monochromator Mono is on the right. Red parts are gone, and green parts are new. Both sides have the same weight and slant, and Recursive's code ligatures are turned on. Accented letters change along with their base letters, so they aren't shown.

![Regular, with Recursive on the left and Monochromator Mono on the right](Regular.png)

<details>
<summary>Bold</summary>

![Bold, with Recursive on the left and Monochromator Mono on the right](Bold.png)

</details>

<details>
<summary>Italic</summary>

![Italic, with Recursive on the left and Monochromator Mono on the right](Italic.png)

</details>

<details>
<summary>Bold Italic</summary>

![Bold Italic, with Recursive on the left and Monochromator Mono on the right](BoldItalic.png)

</details>

## What's different and why

| Glyphs | Change |
|--------|--------|
| `B` `D` `E` `F` `P` `R` | The top bar no longer sticks out on the left. The same goes for rarer characters like `Đ`, `ẞ` and `₿`. |
| `J` | It's as wide as `U`, with a long hook that turns up like the lower left corner of `U`. |
| `K` `R` `₹` | The leg runs straight down to the baseline. It ends no further right than `X`, because in Bold it would touch the next letter. |
| `L` | It has no hook and stands a little further right, which leaves less empty space before the next letter. The stem is where `F` has it, and the foot ends where `a` ends. |
| `Q` | The tail is straight. |
| `U` | It's made from its own stems and the lower half of `O`. Recursive's `U` is a large `u` with a spur at the lower right. |
| `Z` | It has no hook. This is Recursive's own shape from the stylistic set `ss08`. |
| `₭` `Ǆ` `Ǳ` `Ǉ` | They match `K`, `Z` and `L`. Recursive draws them separately. |
| `f` | In Regular, the crossbar is as low as in Bold. |
| `i` `l` | In the italics, they have the full foot of their upright forms. Without it, there's a hole in words like *main*. |
| `r` | In the italics, it stands on the stem of `n` and has a longer arm. The hook at the end stays, because `c`, `s` and `f` have one too. |
| `v` `w` | In the italics, the strokes are straight. The curved ones look like the Greek letters `υ` and `ω`. |
| `%` `‰` | In Bold, they are drawn at weight 800. At 850, their holes are almost closed in Recursive. |
| `(` `)` | They have a straight stem, curved corners and flat ends. |
| `<=` `>=` `≤` `≥` | They are the font's own `<` and `>` at full size above a flat bar. The ligatures sit around the middle of `=`, because on the baseline they would rise too high. |
| `->` `=>` `→` and other arrows | They all have straight bars and the same blunt head. `>-`, `-<`, `>>-` and `-<<` keep Recursive's shape and only move down to the height of `-`. |
| `:=` | This ligature is new. There's as much space between the dots as between the bars of `=`, so one straight gap runs through all of it. |
| `x.multiply` | This one is new too. It's the `×` for `0xFF` and `1920x1080`, raised to the middle of the digits. |

## Before you edit them

- After a change, `nix develop --command python3 compare.py` builds the fonts and draws the pictures above again. If you change a glyph that isn't in them yet, add it to `CHANGES` in `compare.py`.
- Then `nix develop --command python3 check.py` makes sure that every character still takes one cell and that the ligatures still work.
- Most accented letters are built from their base letter, so `Ĺ` changes along with `L`. Others, like `Ḷ`, are drawn as a whole and need the same change.
- Some shapes are stored twice. `L.sans` is the `L` for people who turn on `ss08`, and both should look the same.
- Anchors are the points where accents attach to a letter. Each one has the name of the first accent that attaches there.
- The accents, `multiply` and `l.mono` are unchanged copies from Recursive. They're only here because FontForge would otherwise lose them from glyphs like `Ĺ` when it saves.
