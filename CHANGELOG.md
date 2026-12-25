# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.006] - 2026-12-25

### Changed

- Remove Recursive's casual style from Italic and Bold Italic, so strokes end flat, as in Regular and Bold.
- Remove the spurs from `B`, `D`, `E`, `F`, `P`, `R` and `U`, and the hooks from `L` and `Z`.
- Straighten the legs of `K` and `R` and the tail of `Q`.
- Give `J` a longer and rounder hook.
- Give `i` and `l` a full foot in Italic and Bold Italic, and draw `r`, `v` and `w` plainer.
- Lower the crossbar of `f` in Regular to the height it has in Bold.
- Draw `<=` and `>=` as a full-size `<` or `>` above a flat bar, and `≤` and `≥` to match.
- Give all arrows, from `->` and `=>` to `→`, straight bars and matching, steeper heads.
- Move the dots of `:=` further apart, and in Regular and Italic also further away from the bars.
- Move underlines closer to the text in editors like VS Code.

### Fixed

- Open the nearly closed holes of `%` and `‰` in Bold and Bold Italic.
- Mark the fonts as monospaced, so programs like Windows Terminal list them with the other code fonts.
- Remove leftover axis names of Recursive, which could keep Windows from linking Bold and Italic to Regular.

## [1.005] - 2026-10-18

### Changed

- Make round brackets `(` and `)` rounder in Regular and Italic.

## [1.004] - 2026-10-17

### Changed

- Draw the arrows `->`, `<-` and `-->` from the `-`, `>` and `<` glyphs.
- Lower all arrow ligatures, including `<!--`, to the height of `-` and `=>`.
- Center the `<=` and `>=` ligatures in their two cells.
- Narrow `<=` and `>=` back to Recursive's width.

## [1.003] - 2026-10-17

### Added

- `:=` ligature, with the colon dots level with the bars of `=`.
- Multiplication sign `×` for the `x` in hex numbers like `0xFF` and sizes like `1920x1080`.

### Changed

- Draw round brackets `(` and `)` with a straight stem and flat ends.
- Make the `<=` and `>=` ligatures 15% wider.

## [1.002] - 2026-10-17

### Changed

- Lower the `<=` and `>=` ligatures to the height of `<` and `>`.

## [1.001] - 2026-10-17

### Changed

- Give `<=` and `>=` a flat bar on the baseline.

## [1.000] - 2026-09-18

### Added

- Regular, Bold, Italic and Bold Italic styles, built from Recursive's variable font.
- Heavier bold and casual italics.
- Code ligatures on by default.
- Simpler `@` (stylistic set `ss12`) on by default.

[1.006]: https://github.com/josiasbeem/monochromator-mono/compare/v1.005...v1.006
[1.005]: https://github.com/josiasbeem/monochromator-mono/compare/v1.004...v1.005
[1.004]: https://github.com/josiasbeem/monochromator-mono/compare/v1.003...v1.004
[1.003]: https://github.com/josiasbeem/monochromator-mono/compare/v1.002...v1.003
[1.002]: https://github.com/josiasbeem/monochromator-mono/compare/v1.001...v1.002
[1.001]: https://github.com/josiasbeem/monochromator-mono/compare/v1.000...v1.001
[1.000]: https://github.com/josiasbeem/monochromator-mono/tree/v1.000
