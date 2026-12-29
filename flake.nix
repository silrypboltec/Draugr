{
  description = "Draugr: a drop shelf for Wayland and NaitreHUD";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      forAllSystems = nixpkgs.lib.genAttrs [
        "x86_64-linux"
        "aarch64-linux"
      ];
    in
    {
      packages = forAllSystems (system: rec {
        draugr = nixpkgs.legacyPackages.${system}.callPackage ./default.nix { };
        default = draugr;
      });
    };
}
