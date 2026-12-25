{
  description = "Monochromator Mono";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = {
    self,
    nixpkgs,
  }: let
    systems = ["x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin"];
    forEachSystem = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});

    monochromator-mono = pkgs:
      pkgs.stdenvNoCC.mkDerivation {
        pname = "monochromator-mono";
        version = "1.006";
        src = ./.;

        nativeBuildInputs = [(pkgs.python3.withPackages (p: [p.fonttools]))];

        buildPhase = "python3 build.py";
        installPhase = "install -Dm644 dist/*.ttf -t $out/share/fonts/truetype";

        meta = {
          description = "Code font for the Monochromator theme, a fork of Recursive";
          homepage = "https://github.com/josiasbeem/monochromator-mono";
          license = pkgs.lib.licenses.ofl;
        };
      };
  in {
    packages = forEachSystem (pkgs: {default = monochromator-mono pkgs;});

    overlays.default = final: prev: {monochromator-mono = monochromator-mono final;};

    devShells = forEachSystem (pkgs: {
      default = pkgs.mkShell {
        # The build only needs fonttools. compare.py draws with Pillow, and check.py uses
        # HarfBuzz and the OpenType Sanitizer.
        packages = [
          (pkgs.python3.withPackages (p: [p.fonttools p.pillow p.uharfbuzz]))
          pkgs.opentype-sanitizer
        ];
      };
    });
  };
}
