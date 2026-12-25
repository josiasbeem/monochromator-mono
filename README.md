<h1 align="center">Monochromator Mono</h1>

<p align="center">
  <a href="https://github.com/josiasbeem/monochromator-mono/releases/latest"><img src="https://img.shields.io/badge/Version-1.006-%23e7e7e7?style=flat-square&labelColor=%23393941" alt="Version" /></a>
  <a href="https://raw.githubusercontent.com/josiasbeem/monochromator-mono/master/OFL.txt"><img src="https://img.shields.io/badge/License-OFL--1.1-%23e7e7e7?style=flat-square&labelColor=%23393941&logo=opensourceinitiative&logoColor=%23e7e7e7" alt="License" /></a>
</p>

<p align="center">
  The <b>code font</b> for the <a href="https://github.com/josiasbeem/monochromator">Monochromator</a> theme
</p>

## Installation

Download [monochromator-mono.zip](https://github.com/josiasbeem/monochromator-mono/releases/latest/download/monochromator-mono.zip) from the latest release, unzip it and install the fonts with your system's font manager.

<details>
<summary><picture><img src="https://img.shields.io/badge/NixOS-5277C3?logo=nixos&logoColor=white&style=flat-square" alt="NixOS" /></picture></summary>

<br>

1. Add the flake to your inputs:

```nix
monochromator-mono = {
  url = "github:josiasbeem/monochromator-mono";
  inputs.nixpkgs.follows = "nixpkgs";
};
```

2. Add its overlay, which provides `pkgs.monochromator-mono`:

```nix
nixpkgs.overlays = [monochromator-mono.overlays.default];
```

3. Add the font to `fonts.packages`:

```nix
fonts.packages = with pkgs; [monochromator-mono];
```

Without overlays, use the flake's `packages.default` output instead.

</details>

Code ligatures are off by default in VS Code. Turn them on in your `settings.json`:

```json
"editor.fontFamily": "Monochromator Mono",
"editor.fontLigatures": true
```

## What's different

Monochromator Mono is a fork of [Recursive](https://github.com/arrowtype/recursive) with a few changes:

- Bold is heavier.
- Capitals are plainer: no spurs on `B D E F P R U`, no hooks on `L Z`, and no bends in the legs and tails of `K R Q`. Only the hook of `J` is longer.
- In the italics, `i` and `l` have a full foot, and `r`, `v` and `w` are plainer.
- Code ligatures and the simpler `@` (stylistic set `ss12`) are on by default.
- `<=` and `>=` are a full-size `<` or `>` above a flat bar, and `≤` and `≥` match them.
- Round brackets `(` and `)` have a straight stem and flat ends.
- There's a new `:=` ligature, with as much space between the dots as between the bars of `=`.
- The `x` in hex numbers like `0xFF` and sizes like `1920x1080` turns into `×`, while names like `mat2x3` keep their `x`.
- All arrows, from `->` and `=>` to `→`, have straight bars and matching heads.
- In editors like VS Code, underlines sit closer to the text.

This is Regular next to Recursive. Red parts are gone, and green parts are new:

![Regular, with Recursive on the left and Monochromator Mono on the right](glyphs/Regular.png)

The [full comparison](glyphs/README.md) also shows the other styles and explains the changes. [CHANGELOG.md](CHANGELOG.md) lists what changed in each version.

The build turns Recursive's variable font into four static styles:

| Style       | Weight | Slant | Cursive |
|-------------|--------|-------|---------|
| Regular     | 400    | 0     | 0       |
| Bold        | 850    | 0     | 0       |
| Italic      | 400    | -15   | 1       |
| Bold Italic | 850    | -15   | 1       |

## Building from source

```sh
nix build
```

The fonts end up in `result/share/fonts/truetype`.

While working on the font, open a shell with `nix develop`. There, `python3 build.py` writes the fonts to `dist/`, and `python3 check.py` checks them.

The build combines two folders: Recursive's original font in `recursive/` and our own glyphs in `glyphs/`.

## License

Copyright © 2020 The Recursive Project Authors<br>
Copyright © 2026 Josias Beem

This project is licensed under the **SIL Open Font License 1.1**.<br>
See [OFL.txt](./OFL.txt) for the full text.
