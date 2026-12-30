"""Graphical interface for steam-launcher-sync."""

from __future__ import annotations

import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

from steam_launcher_sync.sync import sync_all
from steam_launcher_sync import systemd as systemd_units


class SyncWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app, title="Steam Launcher Sync")
        self.set_default_size(520, 560)
        self._busy = False

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        toolbar.add_top_bar(header)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        content.set_margin_top(18)
        content.set_margin_bottom(18)
        content.set_margin_start(18)
        content.set_margin_end(18)

        intro = Gtk.Label(
            label=(
                "Create launcher entries for installed Steam games and keep "
                "automatic syncing on or off."
            ),
            wrap=True,
            xalign=0,
        )
        content.append(intro)

        status_group = Adw.PreferencesGroup(title="Status")
        self.automatic_row = Adw.ActionRow(title="Automatic sync")
        self.watcher_row = Adw.ActionRow(title="Library watcher")
        self.timer_row = Adw.ActionRow(title="Timer")
        self.service_row = Adw.ActionRow(title="Last sync service")
        for row in (
            self.automatic_row,
            self.watcher_row,
            self.timer_row,
            self.service_row,
        ):
            status_group.add(row)
        content.append(status_group)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        buttons.set_homogeneous(True)
        self.sync_button = Gtk.Button(label="Sync now")
        self.sync_button.add_css_class("suggested-action")
        self.enable_button = Gtk.Button(label="Enable automatic sync")
        self.disable_button = Gtk.Button(label="Disable automatic sync")
        self.sync_button.connect("clicked", self.on_sync)
        self.enable_button.connect("clicked", self.on_enable)
        self.disable_button.connect("clicked", self.on_disable)
        buttons.append(self.sync_button)
        buttons.append(self.enable_button)
        buttons.append(self.disable_button)
        content.append(buttons)

        log_label = Gtk.Label(label="Activity", xalign=0)
        log_label.add_css_class("heading")
        content.append(log_label)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_min_content_height(160)
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_cursor_visible(False)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_view.set_monospace(True)
        scrolled.set_child(self.log_view)
        content.append(scrolled)

        toolbar.set_content(content)
        self.set_content(toolbar)
        self.refresh_status()
        self.append_log("Ready.")

    def append_log(self, message: str) -> None:
        buffer = self.log_view.get_buffer()
        end = buffer.get_end_iter()
        buffer.insert(end, message.rstrip() + "\n")
        mark = buffer.create_mark(None, buffer.get_end_iter(), False)
        self.log_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.sync_button.set_sensitive(not busy)
        self.enable_button.set_sensitive(not busy)
        self.disable_button.set_sensitive(not busy)

    def refresh_status(self) -> None:
        snapshot = systemd_units.status_snapshot()
        units = {unit["name"]: unit for unit in snapshot["units"]}
        automatic = bool(snapshot["automatic_enabled"])
        self.automatic_row.set_subtitle("Enabled" if automatic else "Disabled")
        self.watcher_row.set_subtitle(self._unit_text(units[systemd_units.PATH_NAME]))
        self.timer_row.set_subtitle(self._unit_text(units[systemd_units.TIMER_NAME]))
        self.service_row.set_subtitle(self._unit_text(units[systemd_units.SERVICE_NAME]))
        if not self._busy:
            self.enable_button.set_sensitive(not automatic)
            self.disable_button.set_sensitive(automatic)

    @staticmethod
    def _unit_text(unit: dict[str, str]) -> str:
        return f"{unit['enabled']}, {unit['active']}"

    def on_sync(self, _button: Gtk.Button) -> None:
        self.run_action("Syncing launcher entries...", self._sync_now)

    def on_enable(self, _button: Gtk.Button) -> None:
        self.run_action("Enabling automatic sync...", self._enable_now)

    def on_disable(self, _button: Gtk.Button) -> None:
        self.run_action("Disabling automatic sync...", self._disable_now)

    def run_action(self, start_message: str, action) -> None:
        if self._busy:
            return
        self.set_busy(True)
        self.append_log(start_message)

        def worker() -> None:
            try:
                message = action()
            except Exception as exc:  # noqa: BLE001
                GLib.idle_add(self.finish_action, f"Error: {exc}")
            else:
                GLib.idle_add(self.finish_action, message)

        threading.Thread(target=worker, daemon=True).start()

    def finish_action(self, message: str) -> bool:
        self.append_log(message)
        self.set_busy(False)
        self.refresh_status()
        return False

    @staticmethod
    def _sync_now() -> str:
        result = sync_all()
        systemd_units.refresh_watches_if_enabled()
        lines = []
        for name in result.created:
            lines.append(f"Created launcher entry for {name}")
        for name in result.icons:
            lines.append(f"Installed icon for {name}")
        for name in result.removed:
            lines.append(f"Removed stale entry {name}")
        lines.append(
            f"Sync complete: {len(result.created)} created, "
            f"{len(result.icons)} icons installed, {len(result.removed)} removed"
        )
        return "\n".join(lines)

    @staticmethod
    def _enable_now() -> str:
        systemd_units.enable()
        return "Automatic sync enabled.\n" + systemd_units.status()

    @staticmethod
    def _disable_now() -> str:
        systemd_units.disable()
        return "Automatic sync disabled."


class SyncApplication(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id="dev.livedierepeat.SteamLauncherSync")
        self.connect("activate", self.on_activate)

    def on_activate(self, _app: Adw.Application) -> None:
        window = self.props.active_window
        if window is None:
            window = SyncWindow(self)
        window.present()


def run_gui() -> int:
    app = SyncApplication()
    return app.run(None)
