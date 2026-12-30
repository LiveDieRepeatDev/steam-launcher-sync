from __future__ import annotations

import unittest

from steam_launcher_sync.cli import build_parser


class CliTests(unittest.TestCase):
    def test_no_arguments_selects_gui(self) -> None:
        parser = build_parser()
        args = parser.parse_args([])
        self.assertIsNone(args.command)

    def test_sync_remains_an_explicit_command(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["sync"])
        self.assertEqual(args.command, "sync")

    def test_gui_command_is_available(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["gui"])
        self.assertEqual(args.command, "gui")


if __name__ == "__main__":
    unittest.main()
