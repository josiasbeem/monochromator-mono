# Monochromator Mono

The code font for the [Monochromator](https://codeberg.org/beem/monochromator) theme.

The font is a fork of [Recursive](https://github.com/arrowtype/recursive) with these changes:

- Four static cuts: Regular, Bold, Italic, Bold Italic.
- The code ligatures are on by default.
- The stylistic set `ss12` (simplified `@`) is the default.

## Install on NixOS

Add the flake as an input and add the package to the font list:

```nix
inputs.monochromator-mono.url = "git+https://codeberg.org/beem/monochromator-mono";

fonts.packages = [inputs.monochromator-mono.packages.${pkgs.system}.default];
```

The flake also has an overlay. The overlay adds `pkgs.monochromator-mono`.

## Build

Run this command in the repository:

```sh
nix build
```

The fonts are in `result/share/fonts/truetype`. For a local development loop, use
`nix develop --command python3 build.py`. The fonts are then in `dist/`.

The Codeberg workflow builds the fonts on each push. Get the fonts from the workflow artifact.

## License

Copyright © 2020 The Recursive Project Authors<br>
Copyright © 2026 Josias Beem

This project is licensed under the SIL Open Font License 1.1.<br>
Read [OFL.txt](./OFL.txt).
