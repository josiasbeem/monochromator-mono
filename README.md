<h1 align="center">Monochromator Mono</h1>

<p align="center">
  <a href="https://github.com/josiasbeem/monochromator-mono/releases/latest"><img src="https://img.shields.io/badge/Version-1.005-%23e7e7e7?style=flat-square&labelColor=%23393941" alt="Version" /></a>
  <a href="https://raw.githubusercontent.com/josiasbeem/monochromator-mono/master/OFL.txt"><img src="https://img.shields.io/badge/License-OFL--1.1-%23e7e7e7?style=flat-square&labelColor=%23393941&logo=opensourceinitiative&logoColor=%23e7e7e7" alt="License" /></a>
</p>

<p align="center">
  The <b>code font</b> for the <a href="https://github.com/josiasbeem/monochromator">Monochromator</a> theme
</p>

## Changes

The font is a fork of [Recursive](https://github.com/arrowtype/recursive) with these changes:

- Heavier bold cuts.
- Italic cuts with the casual axis, so they stand out from upright text.
- Code ligatures and the stylistic set `ss12` (simplified `@`) on by default.
- `<=` and `>=` with a flat bar on the baseline, as tall as `<` and `>`.
- Round brackets `(` and `)` with a straight stem and flat ends.
- A new `:=` ligature with the colon dots at the height of the `=` bars.
- `×` for the `x` in hex numbers like `0xFF` and sizes like `1920x1080`. Names like `mat2x3` keep the `x`.
- Arrows `->`, `<-` and `-->` built from `-` and `>` or `<`, at the height of `-`.

[CHANGELOG.md](CHANGELOG.md) lists the changes per version.

The build makes four static cuts from the variable font:

| Cut         | Weight | Slant | Casual | Cursive |
|-------------|--------|-------|--------|---------|
| Regular     | 400    | 0     | 0      | 0       |
| Bold        | 850    | 0     | 0      | 0       |
| Italic      | 400    | -15   | 0.5    | 1       |
| Bold Italic | 850    | -15   | 0.5    | 1       |

## Installation

Download [monochromator-mono.zip](https://github.com/josiasbeem/monochromator-mono/releases/latest/download/monochromator-mono.zip) from the latest release. Then install the fonts with the font manager of your system.

<details>
<summary><picture><img src="https://img.shields.io/badge/NixOS-5277C3?logo=nixos&logoColor=white&style=flat-square" alt="NixOS" /></picture></summary>

<br>

1. Add the flake as an input:

```nix
monochromator-mono = {
  url = "github:josiasbeem/monochromator-mono";
  inputs.nixpkgs.follows = "nixpkgs";
};
```

2. Add the overlay. The overlay adds `pkgs.monochromator-mono`:

```nix
nixpkgs.overlays = [monochromator-mono.overlays.default];
```

3. Add the package to the font list:

```nix
fonts.packages = with pkgs; [monochromator-mono];
```

The flake also has a `packages.default` output. Use it if your setup has no overlays.

</details>

## Build

```sh
nix build
```

The fonts land in `result/share/fonts/truetype`. For development, `nix develop --command python3 build.py` writes them to `dist/`.

## License

Copyright © 2020 The Recursive Project Authors<br>
Copyright © 2026 Josias Beem

This project is licensed under the **SIL Open Font License 1.1**.<br>
Read [OFL.txt](./OFL.txt).
