# steam-launcher-sync

`steam-launcher-sync` keeps installed Steam games visible in application launchers such as Noctalia.

Steam only writes a `.desktop` file when a shortcut is created. Launchers that read XDG application entries, including Noctalia on Super+Space, therefore miss games that were installed without a shortcut. This program finds those games, creates the missing launcher entries and icons, and keeps them updated.

## What it does

- Scans every Steam library listed in `libraryfolders.vdf`, including extra libraries on other drives.
- Creates a launcher entry for each installed game, demo, or Steam application that does not already have one.
- Leaves shortcuts you or Steam already created unchanged.
- Installs the game icon into the user icon theme when Steam has not already done so.
- Removes only the entries it created after a game is uninstalled.
- Skips Proton, Steam Linux Runtime, and redistributable packages.
- Watches Steam library folders and also resyncs on a timer, so newly installed games appear without a manual shortcut.

Native Steam and Flatpak Steam are both detected.

## Requirements

- Python 3.11 or newer
- `python-vdf`
- `python-pillow`
- `python-gobject`, GTK 4, and libadwaita for the graphical interface
- A systemd user session for automatic sync

On Arch or CachyOS:

```sh
sudo pacman -S python python-vdf python-pillow python-gobject gtk4 libadwaita
```

## Install

### Arch Linux and CachyOS

Add the pacman repository and install the package:

```sh
sudo tee -a /etc/pacman.conf >/dev/null <<'EOF'

[steam-launcher-sync]
SigLevel = Optional TrustAll
Server = https://livedierepeatdev.github.io/steam-launcher-sync/$arch
EOF
sudo pacman -Sy
sudo pacman -S steam-launcher-sync
steam-launcher-sync enable
```

The repository packages are unsigned. `SigLevel = Optional TrustAll` lets pacman install them over HTTPS and still check the SHA-256 sums in the repository database.

### Fedora

Add the DNF repository and install the package:

```sh
sudo curl -fsSL -o /etc/yum.repos.d/steam-launcher-sync.repo \
  https://livedierepeatdev.github.io/steam-launcher-sync/fedora/steam-launcher-sync.repo
sudo dnf install steam-launcher-sync
steam-launcher-sync enable
```

The Fedora repository is unsigned. The repo file sets `gpgcheck=0`, and DNF still checks the package checksums in the repository metadata. Packages are published for Fedora 43, 44, and 45.

### NixOS

Install the package from this GitHub repository:

```sh
nix profile install github:LiveDieRepeatDev/steam-launcher-sync
steam-launcher-sync enable
```

On NixOS, add the flake and enable the package:

```nix
{
  inputs.steam-launcher-sync.url = "github:LiveDieRepeatDev/steam-launcher-sync";

  outputs = { nixpkgs, steam-launcher-sync, ... }: {
    nixosConfigurations.hostname = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [
        steam-launcher-sync.nixosModules.default
        { programs.steam-launcher-sync.enable = true; }
      ];
    };
  };
}
```

From a clone of this repository:

```sh
./install.sh
```

That installs `steam-launcher-sync` to `~/.local/bin`, runs an immediate sync, and enables automatic sync.

To build the Arch package instead:

```sh
makepkg -si
steam-launcher-sync enable
```

## Commands

```sh
steam-launcher-sync
steam-launcher-sync gui
steam-launcher-sync sync
steam-launcher-sync sync --dry-run
steam-launcher-sync enable
steam-launcher-sync disable
steam-launcher-sync status
```

Running `steam-launcher-sync` with no arguments opens the graphical interface. From there you can start a sync, read the current status, and enable or disable automatic syncing. `enable` writes user systemd units that:

- run a sync shortly after login
- run a sync when a Steam library changes
- run a sync every 10 minutes as a fallback

## Files

- Launcher entries: `~/.local/share/applications/`
- Icons: `~/.local/share/icons/hicolor/*/apps/steam_icon_<appid>.png`
- Automatic sync units: `~/.config/systemd/user/steam-launcher-sync.*`
- Graphical launcher entry: `~/.local/share/applications/steam-launcher-sync.desktop`

Generated entries include `X-Steam-Launcher-Sync=true` so the program can tell them apart from shortcuts you created yourself.

## License

MIT
