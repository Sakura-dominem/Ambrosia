{
  description = "Development environment for Ambrosia";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs {
        inherit system;
      };

      python = pkgs.python312;
    in
    {
      devShells.${system}.default = pkgs.mkShell {
        packages = [
          python
          python.pkgs.pip
          python.pkgs.virtualenv
        ];

        shellHook = ''
          export LD_LIBRARY_PATH="${pkgs.lib.makeLibraryPath [
            pkgs.zlib
            pkgs.glib
            pkgs.stdenv.cc.cc.lib
            pkgs.libpulseaudio
            pkgs.wayland
            pkgs.libx11
            pkgs.libxcursor
            pkgs.libxrandr
            pkgs.libxinerama
            pkgs.libxi
          ]}:$LD_LIBRARY_PATH"
          echo "🍇 Ambrosia development environment"
          echo "Python: $(python --version)"
        '';
      };
    };
}
