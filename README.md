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
- A systemd user session for automatic sync

On Arch or CachyOS:

```sh
sudo pacman -S python python-vdf python-pillow
```

## Install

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
steam-launcher-sync sync
steam-launcher-sync sync --dry-run
steam-launcher-sync enable
steam-launcher-sync disable
steam-launcher-sync status
```

`sync` is the default command. `enable` writes user systemd units that:

- run a sync shortly after login
- run a sync when a Steam library changes
- run a sync every 10 minutes as a fallback

## Files

- Launcher entries: `~/.local/share/applications/`
- Icons: `~/.local/share/icons/hicolor/*/apps/steam_icon_<appid>.png`
- Automatic sync units: `~/.config/systemd/user/steam-launcher-sync.*`

Generated entries include `X-Steam-Launcher-Sync=true` so the program can tell them apart from shortcuts you created yourself.

## License

MIT
