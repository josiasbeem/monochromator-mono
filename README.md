<h1 align="center">Monochromator Mono</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Version-1.002-%23e7e7e7?style=flat-square&labelColor=%23393941" alt="Version" />
  <a href="https://codeberg.org/beem/monochromator-mono/raw/branch/master/OFL.txt"><img src="https://img.shields.io/badge/License-OFL--1.1-%23e7e7e7?style=flat-square&labelColor=%23393941&logo=opensourceinitiative&logoColor=%23e7e7e7" alt="License" /></a>
</p>

<p align="center">
  The <b>code font</b> for the <a href="https://codeberg.org/beem/monochromator">Monochromator</a> theme
</p>

## Changes

The font is a fork of [Recursive](https://github.com/arrowtype/recursive) with these changes:

- The bold cuts are heavier than the Recursive bold.
- The italic cuts use the casual axis. The casual forms separate them from the upright text.
- The code ligatures are on by default.
- The stylistic set `ss12` (simplified `@`) is the default.
- The `<=` and `>=` ligatures get a flat bar on the baseline, the height of `<` and `>` and 15 % more width. Recursive draws the bar at an angle and the ligatures taller and narrower.
- The round brackets `(` and `)` get a straight stem and flat ends. Recursive draws them as one long arc.
- A new `:=` ligature puts the two dots of the colon at the height of the `=` bars, near the `=`. Recursive has no `:=` ligature.
- The `x` in hexadecimal numbers such as `0xFF` and in sizes such as `1920x1080` becomes a multiplication sign `×` at the middle of the digits. Names such as `mat2x3` keep the letter.

The build makes four static cuts from the variable font:

| Cut         | Weight | Slant | Casual | Cursive |
|-------------|--------|-------|--------|---------|
| Regular     | 400    | 0     | 0      | 0       |
| Bold        | 850    | 0     | 0      | 0       |
| Italic      | 400    | -15   | 0.5    | 1       |
| Bold Italic | 850    | -15   | 0.5    | 1       |

## Installation

Get the fonts from the [build workflow](https://codeberg.org/beem/monochromator-mono/actions) artifact. Then install them with the font manager of your system.

<details>
<summary><img src="https://img.shields.io/badge/NixOS-5277C3?logo=nixos&logoColor=white&style=flat-square" alt="NixOS" /></summary>

<br>

1. Add the flake as an input:

```nix
monochromator-mono = {
  url = "git+https://codeberg.org/beem/monochromator-mono";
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

Run this command in the repository:

```sh
nix build
```

The fonts are in `result/share/fonts/truetype`.

For a local development loop, run `nix develop --command python3 build.py`. The fonts are then in `dist/`.

## License

Copyright © 2020 The Recursive Project Authors<br>
Copyright © 2026 Josias Beem

This project is licensed under the **SIL Open Font License 1.1**.<br>
Read [OFL.txt](./OFL.txt).
