{
  description = "Keep installed Steam games visible in XDG application launchers";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems = nixpkgs.lib.genAttrs systems;
    in
    {
      packages = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
        in
        {
          default = pkgs.python3Packages.buildPythonApplication {
            pname = "steam-launcher-sync";
            version = "1.1.0";
            pyproject = true;
            src = ./.;

            build-system = [ pkgs.python3Packages.setuptools ];

            dependencies = with pkgs.python3Packages; [
              vdf
              pillow
              pygobject3
            ];

            nativeBuildInputs = [
              pkgs.gobject-introspection
              pkgs.wrapGAppsHook4
            ];

            buildInputs = [
              pkgs.gtk4
              pkgs.libadwaita
            ];

            # wrapGAppsHook4 and the Python wrapper both wrap the launcher.
            # Keep the GTK wrapper, then add the Python paths and systemctl.
            dontWrapGApps = true;
            preFixup = ''
              makeWrapperArgs+=("''${gappsWrapperArgs[@]}")
              makeWrapperArgs+=(--prefix PATH : ${pkgs.lib.makeBinPath [ pkgs.systemd ]})
            '';

            postInstall = ''
              install -Dm644 packaging/steam-launcher-sync.desktop \
                $out/share/applications/steam-launcher-sync.desktop
            '';

            pythonImportsCheck = [ "steam_launcher_sync" ];

            meta = {
              description = "Keep installed Steam games visible in XDG application launchers";
              homepage = "https://github.com/LiveDieRepeatDev/steam-launcher-sync";
              license = pkgs.lib.licenses.mit;
              mainProgram = "steam-launcher-sync";
              platforms = pkgs.lib.platforms.linux;
            };
          };
        }
      );

      apps = forAllSystems (system: {
        default = {
          type = "app";
          program = "${self.packages.${system}.default}/bin/steam-launcher-sync";
        };
      });

      nixosModules.default =
        {
          config,
          lib,
          pkgs,
          ...
        }:
        let
          cfg = config.programs.steam-launcher-sync;
        in
        {
          options.programs.steam-launcher-sync.enable =
            lib.mkEnableOption "steam-launcher-sync";

          config = lib.mkIf cfg.enable {
            environment.systemPackages = [
              self.packages.${pkgs.stdenv.hostPlatform.system}.default
            ];
          };
        };
    };
}
