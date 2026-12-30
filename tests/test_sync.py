from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from steam_launcher_sync import sync as sync_module
from steam_launcher_sync.desktop import appids_with_desktop_files
from steam_launcher_sync.steam import installed_apps, library_paths
from steam_launcher_sync.sync import remove_stale_entries, sync_steam_root


def write_manifest(steamapps: Path, appid: str, name: str, installdir: str) -> None:
    install_path = steamapps / "common" / installdir
    install_path.mkdir(parents=True, exist_ok=True)
    (steamapps / f"appmanifest_{appid}.acf").write_text(
        "\n".join(
            [
                '"AppState"',
                "{",
                f'\t"appid"\t\t"{appid}"',
                f'\t"name"\t\t"{name}"',
                '\t"StateFlags"\t\t"4"',
                f'\t"installdir"\t\t"{installdir}"',
                "}",
                "",
            ]
        ),
        encoding="utf-8",
    )


class SyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.steam = self.root / "Steam"
        self.steamapps = self.steam / "steamapps"
        self.steamapps.mkdir(parents=True)
        self.applications = self.root / "applications"
        self.icons = self.root / "icons"
        self._icon_source = sync_module.icon_source_bytes
        sync_module.icon_source_bytes = lambda *args, **kwargs: None
        (self.steamapps / "libraryfolders.vdf").write_text(
            '"libraryfolders"\n{\n\t"0"\n\t{\n\t\t"path"\t\t"%s"\n\t}\n}\n'
            % self.steam,
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        sync_module.icon_source_bytes = self._icon_source
        self.tmp.cleanup()

    def test_creates_missing_game_and_skips_proton(self) -> None:
        write_manifest(self.steamapps, "2767030", "Marvel Rivals", "MarvelRivals")
        write_manifest(self.steamapps, "1493710", "Proton Experimental", "Proton - Experimental")

        result = sync_steam_root(self.steam, self.applications, self.icons)

        self.assertEqual(result.created, ["Marvel Rivals"])
        created = self.applications / "Marvel Rivals.desktop"
        self.assertTrue(created.is_file())
        text = created.read_text(encoding="utf-8")
        self.assertIn("steam://rungameid/2767030", text)
        self.assertIn("X-Steam-Launcher-Sync=true", text)
        self.assertFalse((self.applications / "Proton Experimental.desktop").exists())

    def test_leaves_existing_shortcut_alone(self) -> None:
        write_manifest(self.steamapps, "2694490", "Path of Exile 2", "Path of Exile 2")
        self.applications.mkdir()
        existing = self.applications / "Path of Exile 2.desktop"
        existing.write_text(
            "\n".join(
                [
                    "[Desktop Entry]",
                    "Name=Path of Exile 2",
                    "Exec=steam steam://rungameid/2694490",
                    "Type=Application",
                    "",
                ]
            ),
            encoding="utf-8",
        )

        result = sync_steam_root(self.steam, self.applications, self.icons)

        self.assertEqual(result.created, [])
        self.assertNotIn("X-Steam-Launcher-Sync=true", existing.read_text(encoding="utf-8"))

    def test_removes_generated_entry_after_uninstall(self) -> None:
        write_manifest(self.steamapps, "2767030", "Marvel Rivals", "MarvelRivals")
        sync_steam_root(self.steam, self.applications, self.icons)
        (self.steamapps / "appmanifest_2767030.acf").unlink()

        removed = remove_stale_entries(self.applications, set())

        self.assertEqual(removed, ["Marvel Rivals.desktop"])
        self.assertFalse((self.applications / "Marvel Rivals.desktop").exists())

    def test_discovers_second_library(self) -> None:
        second = self.root / "OtherLibrary"
        second_apps = second / "steamapps"
        second_apps.mkdir(parents=True)
        write_manifest(second_apps, "632360", "Risk of Rain 2", "Risk of Rain 2")
        (self.steamapps / "libraryfolders.vdf").write_text(
            "\n".join(
                [
                    '"libraryfolders"',
                    "{",
                    '\t"0"',
                    "\t{",
                    f'\t\t"path"\t\t"{self.steam}"',
                    "\t}",
                    '\t"1"',
                    "\t{",
                    f'\t\t"path"\t\t"{second}"',
                    "\t}",
                    "}",
                    "",
                ]
            ),
            encoding="utf-8",
        )

        libraries = library_paths(self.steam)
        apps = installed_apps(self.steam)

        self.assertIn(second.resolve(), libraries)
        self.assertIn("632360", apps)
        self.assertEqual(apps["632360"]["name"], "Risk of Rain 2")

        result = sync_steam_root(self.steam, self.applications, self.icons)
        self.assertEqual(result.created, ["Risk of Rain 2"])
        self.assertIn("632360", appids_with_desktop_files(self.applications))


if __name__ == "__main__":
    unittest.main()
