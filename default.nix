{
  pkgs ? import <nixpkgs> { },
}:

let
  inherit (pkgs) lib;
  pyproject = lib.importTOML ./pyproject.toml;
in
pkgs.python3Packages.buildPythonApplication {
  pname = pyproject.project.name;
  inherit (pyproject.project) version;
  pyproject = true;

  src = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.unions [
      ./LICENSE
      ./README.md
      ./pyproject.toml
      ./src
    ];
  };

  # nixpkgs may ship a different uv_build than the pinned range.
  postPatch = ''
    sed -i 's/"uv_build[^"]*"/"uv_build"/' pyproject.toml
  '';

  build-system = [ pkgs.python3Packages.uv-build ];

  nativeBuildInputs = [
    pkgs.gobject-introspection
    pkgs.wrapGAppsHook4
  ];

  buildInputs = [
    pkgs.gtk4
    pkgs.gtk4-layer-shell
  ];

  dependencies = with pkgs.python3Packages; [
    pycairo
    pygobject3
  ];

  # One wrapper instead of two. It preloads gtk4-layer-shell itself: draugr's own re-exec
  # cannot find the library on NixOS, and would run the shell wrapper with python.
  dontWrapGApps = true;
  preFixup = ''
    makeWrapperArgs+=(
      "''${gappsWrapperArgs[@]}"
      --prefix LD_PRELOAD : ${lib.getLib pkgs.gtk4-layer-shell}/lib/libgtk4-layer-shell.so
      --set DRAUGR_PRELOADED 1
    )
  '';

  pythonImportsCheck = [ "draugr" ];

  meta = {
    inherit (pyproject.project) description;
    homepage = pyproject.project.urls.Homepage;
    license = lib.licenses.mit;
    mainProgram = "draugr";
    platforms = lib.platforms.linux;
  };
}
