{
  description = "Monochromator Mono";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = {
    self,
    nixpkgs,
  }: let
    systems = ["x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin"];
    forEachSystem = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});

    # Recursive's variable font, the source of all four styles
    recursive = pkgs:
      pkgs.fetchurl {
        url = "https://raw.githubusercontent.com/arrowtype/recursive/v1.085/fonts/ArrowType-Recursive-1.085/Recursive_Desktop/Recursive_VF_1.085.ttf";
        hash = "sha256-ZTIhykZ/RzL+aFasST9sQJ6fVqdnSr42sjZKzIl5b3w=";
      };

    python = pkgs: pkgs.python3.withPackages (p: [p.fonttools]);

    monochromator-mono = pkgs:
      pkgs.stdenvNoCC.mkDerivation {
        pname = "monochromator-mono";
        version = "1.005";
        src = ./.;

        nativeBuildInputs = [(python pkgs)];
        RECURSIVE_VF = recursive pkgs;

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
        packages = [(python pkgs)];
        RECURSIVE_VF = recursive pkgs;
      };
    });
  };
}
