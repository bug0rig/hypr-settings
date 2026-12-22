"""Settings pages. Each page is a scrollable column of quiet cards."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import backend, icons, theme
from .preview import DesktopPreview, MotionPreview
from .schema import FIELDS_BY_KEY, LEAVES, Field, fields_for_section
from .state import AppState
from .widgets import (
    AccentSlider,
    Card,
    SelectBox,
    SettingRow,
    ToggleSwitch,
    make_button,
    make_field_control,
)


def _open_path(path: Path) -> None:
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def _hairline() -> QFrame:
    line = QFrame()
    line.setObjectName("hairline")
    line.setFixedHeight(1)
    return line


def _meta_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("metaMono")
    return label


# --------------------------------------------------------------------------- base


class BasePage(QWidget):
    page_id = ""

    def __init__(self, state: AppState, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.state = state
        self.setObjectName("pageInner")
        self._syncers: list[Callable[[], None]] = []
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(20)
        self.state.resetRequested.connect(self.sync_all)
        self.build()

    def build(self) -> None:  # pragma: no cover - overridden
        pass

    def sync_all(self) -> None:
        for fn in self._syncers:
            fn()

    def add_field_row(self, card: Card, field: Field) -> QWidget:
        control = make_field_control(field)
        row = SettingRow(field.label, field.description, control)
        card.add_row(row)
        control.valueChanged.connect(lambda value, key=field.key: self.state.set_value(key, value))
        self._syncers.append(lambda c=control, k=field.key: c.set_value(self.state.value(k)))
        control.set_value(self.state.value(field.key))
        return control

    def add_section(self, page: str, section: str) -> Card:
        keys = [f.key for f in fields_for_section(page, section)]
        card = Card(section, on_reset=lambda k=keys: self.state.reset_keys(k))
        for field in fields_for_section(page, section):
            self.add_field_row(card, field)
        self.root.addWidget(card)
        return card


def _monitor_meta(state: AppState) -> str:
    monitors = state.snapshot.get("monitors") or []
    if not monitors:
        return ""
    monitor = next((m for m in monitors if m.get("focused")), monitors[0])
    return f"{monitor['name']}  ·  {monitor['width']}×{monitor['height']}"


# ---------------------------------------------------------------------- appearance


class AppearancePage(BasePage):
    page_id = "appearance"

    def build(self) -> None:
        meta = _meta_label(_monitor_meta(self.state))
        card = Card(
            "Desktop preview",
            "A live mock of the desktop drawn from pending values. Nothing changes until you press Apply.",
            header_action=meta,
        )
        self.preview = DesktopPreview(self.state)
        card.add_widget(self.preview)
        self.root.addWidget(card)
        self.add_section("appearance", "Window shape")
        self.add_section("appearance", "Effects")
        self.root.addStretch(1)
        self.state.dataChanged.connect(lambda: meta.setText(_monitor_meta(self.state)))


# -------------------------------------------------------------------------- layout


class LayoutPage(BasePage):
    page_id = "layout"

    def build(self) -> None:
        meta = _meta_label(_monitor_meta(self.state))
        card = Card(
            "Gap preview",
            "Outer gaps, inner gaps and the tiling layout respond as you drag.",
            header_action=meta,
        )
        self.preview = DesktopPreview(self.state)
        card.add_widget(self.preview)
        self.root.addWidget(card)
        self.add_section("layout", "Gaps")
        self.add_section("layout", "Window behaviour")
        self.add_section("layout", "Compositor details")
        self.root.addStretch(1)
        self.state.dataChanged.connect(lambda: meta.setText(_monitor_meta(self.state)))


# --------------------------------------------------------------------------- input


class InputPage(BasePage):
    page_id = "input"

    def build(self) -> None:
        self.add_section("input", "Keyboard")
        self.add_section("input", "Pointer and touchpad")
        self.root.addStretch(1)


# ---------------------------------------------------------------------- animations


class AnimationsPage(BasePage):
    page_id = "animations"

    def __init__(self, state: AppState, parent: QWidget | None = None) -> None:
        self._auto_played = False
        super().__init__(state, parent)

    def build(self) -> None:
        play_button = make_button("Play", "secondaryButton", "play", theme.TEXT_SECONDARY)
        play_button.setToolTip("Replay the Windows animation")
        preview_card = Card(
            "Motion preview",
            "Replays the Windows animation with the timing and curve selected below.",
            header_action=play_button,
        )
        self.motion = MotionPreview(self.state)
        play_button.clicked.connect(self.motion.play)
        preview_card.add_widget(self.motion)
        self.root.addWidget(preview_card)

        self.add_section("animations", "Master")
        self._build_leaves()
        self.root.addStretch(1)

    def showEvent(self, event: Any) -> None:
        super().showEvent(event)
        if not self._auto_played:
            self._auto_played = True
            QTimer.singleShot(280, self.motion.play)

    def _build_leaves(self) -> None:
        card = Card(
            "Animation leaves",
            "Per-leaf timing. Speed is relative: a higher number makes the animation slower.",
            on_reset=lambda: self.state.reset_animations(False),
        )
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(0, 1)
        grid.setColumnMinimumWidth(0, 150)

        headers = ("Leaf", "On", "Speed", "Style", "Curve")
        for col, text in enumerate(headers):
            label = QLabel(text)
            label.setFont(theme.ui_font(11))
            label.setStyleSheet(f"color: {theme.TEXT_MUTED};")
            if col == 1:
                grid.addWidget(label, 0, col, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
            else:
                grid.addWidget(label, 0, col, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        for row_index, leaf in enumerate(LEAVES, start=1):
            text_widget = QWidget()
            text_layout = QVBoxLayout(text_widget)
            text_layout.setContentsMargins(0, 0, 0, 0)
            text_layout.setSpacing(1)
            name = QLabel(leaf.label)
            name.setFont(theme.ui_font(13, 500))
            desc = QLabel(leaf.description)
            desc.setFont(theme.ui_font(11))
            desc.setStyleSheet(f"color: {theme.TEXT_MUTED};")
            text_layout.addWidget(name)
            text_layout.addWidget(desc)
            grid.addWidget(text_widget, row_index, 0)

            toggle = ToggleSwitch()
            toggle.toggled.connect(
                lambda checked, n=leaf.name: self.state.set_animation(n, "enabled", bool(checked))
            )
            grid.addWidget(toggle, row_index, 1, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)

            speed_widget = QWidget()
            speed_layout = QHBoxLayout(speed_widget)
            speed_layout.setContentsMargins(0, 0, 0, 0)
            speed_layout.setSpacing(8)
            slider = AccentSlider()
            slider.setRange(1, 15)
            slider.setFixedWidth(116)
            value_label = QLabel("5")
            value_label.setObjectName("valuePill")
            value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            value_label.setFixedWidth(34)
            speed_layout.addWidget(slider)
            speed_layout.addWidget(value_label)
            speed_widget.setFixedWidth(166)

            def on_speed(value: int, leaf_name: str = leaf.name, lbl: QLabel = value_label) -> None:
                lbl.setText(f"{value:g}")
                self.state.set_animation(leaf_name, "speed", float(value))

            slider.valueChanged.connect(on_speed)
            grid.addWidget(speed_widget, row_index, 2)

            style_select = SelectBox()
            style_select.setFixedWidth(156)
            if leaf.styles:
                style_select.set_items([(s, s) for s in leaf.styles], leaf.default_style)
                style_select.valueChanged.connect(
                    lambda value, n=leaf.name: self.state.set_animation(n, "style", str(value))
                )
            else:
                style_select.set_items([("", "No style")], "")
                style_select.setEnabled(False)
            grid.addWidget(style_select, row_index, 3)

            curve_select = SelectBox()
            curve_select.setFixedWidth(128)
            curve_select.valueChanged.connect(
                lambda value, n=leaf.name: self.state.set_animation(n, "bezier", str(value))
            )
            grid.addWidget(curve_select, row_index, 4)

            def sync(
                leaf_name: str = leaf.name,
                leaf_styles: tuple[str, ...] = leaf.styles,
                leaf_default_style: str = leaf.default_style,
                tgl: ToggleSwitch = toggle,
                sld: AccentSlider = slider,
                lbl: QLabel = value_label,
                sty: SelectBox = style_select,
                crv: SelectBox = curve_select,
            ) -> None:
                state = self.state.animation(leaf_name)
                tgl.sync(bool(state.get("enabled", True)))
                speed = max(1, min(15, int(round(float(state.get("speed", 5))))))
                sld.blockSignals(True)
                sld.setValue(speed)
                sld.blockSignals(False)
                lbl.setText(f"{speed:g}")
                if leaf_styles:
                    sty.set_items([(s, s) for s in leaf_styles], state.get("style", leaf_default_style))
                crv.set_items([(c, c) for c in self.state.curves], state.get("bezier", "default"))

            self._syncers.append(sync)
            sync()

        card.body.addLayout(grid)
        self.root.addWidget(card)


# ------------------------------------------------------------------------ monitors


class MonitorsPage(BasePage):
    page_id = "monitors"

    def build(self) -> None:
        self.state.dataChanged.connect(self.refresh)
        self.refresh()

    def _clear(self) -> None:
        while self.root.count():
            item = self.root.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def refresh(self) -> None:
        self._clear()
        monitors = self.state.snapshot.get("monitors") or []
        workspaces = self.state.snapshot.get("workspaces") or []
        if not monitors:
            card = Card("No displays reported", "Hyprland did not return any monitor information.")
            card.add_widget(QLabel("Make sure the compositor is running, then press Reload in Config."))
            self.root.addWidget(card)
        else:
            for monitor in monitors:
                self.root.addWidget(self._monitor_card(monitor))
        self.root.addWidget(self._workspaces_card(workspaces))
        self.root.addStretch(1)

    def _monitor_card(self, monitor: dict[str, Any]) -> Card:
        title = str(monitor.get("name", "Monitor"))
        desc_parts = [p for p in (monitor.get("make"), monitor.get("model")) if p]
        description = " ".join(desc_parts) if desc_parts else "Display output"

        badge = QWidget()
        badge_layout = QHBoxLayout(badge)
        badge_layout.setContentsMargins(0, 0, 4, 0)
        badge_layout.setSpacing(6)
        focused = bool(monitor.get("focused"))
        dot = QLabel()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(
            f"background: {theme.ACCENT if focused else theme.TEXT_FAINT}; border-radius: 4px;"
        )
        badge_text = QLabel("Focused" if focused else "Idle")
        badge_text.setFont(theme.ui_font(12))
        badge_text.setStyleSheet(f"color: {theme.TEXT_SECONDARY if focused else theme.TEXT_MUTED};")
        badge_layout.addWidget(dot)
        badge_layout.addWidget(badge_text)

        card = Card(title, description, header_action=badge)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(16)

        refresh = float(monitor.get("refresh", 0.0))
        stats: list[tuple[str, str]] = [
            ("Resolution", f"{monitor.get('width', 0)} × {monitor.get('height', 0)}"),
            ("Refresh rate", f"{refresh:.2f} Hz" if abs(refresh - round(refresh)) > 0.005 else f"{refresh:g} Hz"),
            ("Scale", f"{float(monitor.get('scale', 1.0)):g}×"),
            ("Rotation", str(monitor.get("transform_name", "Normal"))),
            ("Position", f"{monitor.get('x', 0)}, {monitor.get('y', 0)}"),
            ("Active workspace", str(monitor.get("active_workspace", "—"))),
            ("Special workspace", str(monitor.get("special_workspace") or "None")),
            ("Variable refresh", "On" if monitor.get("vrr") else "Off"),
            ("Display power", "On" if monitor.get("dpms", True) else "Off"),
        ]
        for index, (label, value) in enumerate(stats):
            cell = QWidget()
            cell_layout = QVBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(3)
            key_label = QLabel(label)
            key_label.setFont(theme.ui_font(11))
            key_label.setStyleSheet(f"color: {theme.TEXT_MUTED};")
            value_label = QLabel(value)
            value_label.setFont(theme.mono_font(12))
            value_label.setStyleSheet(f"color: {theme.TEXT};")
            cell_layout.addWidget(key_label)
            cell_layout.addWidget(value_label)
            grid.addWidget(cell, index // 4, index % 4)

        card.body.addLayout(grid)
        button_row = QHBoxLayout()
        button_row.setContentsMargins(0, 0, 0, 0)
        open_button = make_button("Open monitors.lua", "secondaryButton", "external", theme.TEXT_SECONDARY)
        open_button.clicked.connect(lambda: self._open_monitors())
        button_row.addWidget(open_button)
        button_row.addStretch(1)
        card.body.addLayout(button_row)
        return card

    def _open_monitors(self) -> None:
        path = backend.CONFIG_DIR / "monitors.lua"
        for info in self.state.snapshot.get("files") or []:
            if info.get("name") == "monitors.lua":
                path = Path(info["path"])
                break
        _open_path(path)

    def _workspaces_card(self, workspaces: list[dict[str, Any]]) -> Card:
        card = Card("Workspaces", "Active workspaces in the running compositor.")
        if not workspaces:
            empty = QLabel("No active workspaces reported.")
            empty.setObjectName("bodyMuted")
            card.add_widget(empty)
            return card
        for index, workspace in enumerate(workspaces):
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(12)
            name = str(workspace.get("name", "?"))
            title = f"Workspace {name}" if name.isdigit() else name
            left = QLabel(title)
            left.setFont(theme.ui_font(13, 500))
            count = int(workspace.get("windows", 0) or 0)
            right = _meta_label(
                f"{count} {'window' if count == 1 else 'windows'}  ·  {workspace.get('monitor', '—')}"
            )
            layout.addWidget(left)
            layout.addStretch(1)
            layout.addWidget(right)
            card.body.addWidget(row)
            if index < len(workspaces) - 1:
                card.body.addWidget(_hairline())
        return card


# ------------------------------------------------------------------------ keybinds


class KeybindsPage(BasePage):
    page_id = "keybinds"

    def build(self) -> None:
        self._rows: list[tuple[QWidget, str]] = []

        filter_card = Card(body_margins=(20, 16, 20, 16))
        filter_row = QHBoxLayout()
        filter_row.setContentsMargins(0, 0, 0, 0)
        filter_row.setSpacing(12)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter by key or action")
        self.search.addAction(icons.icon("search", theme.TEXT_MUTED, 16), QLineEdit.ActionPosition.LeadingPosition)
        self.search.textChanged.connect(self._apply_filter)
        self.count_label = _meta_label("")
        filter_row.addWidget(self.search, 1)
        filter_row.addWidget(self.count_label)
        filter_card.body.addLayout(filter_row)
        self.root.addWidget(filter_card)

        self.list_card = Card(
            "Active keybinds",
            "Read from the running compositor. Binds declared in keybinds.lua are described from that file.",
        )
        self.rows_host = QWidget()
        self.rows_layout = QVBoxLayout(self.rows_host)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(0)
        self.empty_label = QLabel("No keybinds match this filter.")
        self.empty_label.setObjectName("bodyMuted")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setContentsMargins(0, 20, 0, 20)
        self.list_card.body.addWidget(self.rows_host)
        self.root.addWidget(self.list_card)
        self.root.addStretch(1)

        self.state.dataChanged.connect(self.refresh)
        self.refresh()

    def _clear_rows(self) -> None:
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None and widget is not self.empty_label:
                widget.deleteLater()
        self._rows = []

    def refresh(self) -> None:
        self._clear_rows()
        binds = self.state.snapshot.get("binds") or []
        for index, bind in enumerate(binds):
            row = self._make_row(bind)
            self.rows_layout.addWidget(row)
            search_text = " ".join([*bind.get("keys", []), bind.get("action", "")]).lower()
            self._rows.append((row, search_text))
            if index < len(binds) - 1:
                self.rows_layout.addWidget(_hairline())
        self.rows_layout.addWidget(self.empty_label)
        self._apply_filter()

    def _make_row(self, bind: dict[str, Any]) -> QWidget:
        row = QFrame()
        row.setObjectName("bindRow")
        row.setFixedHeight(42)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(12)

        keys_host = QWidget()
        keys_layout = QHBoxLayout(keys_host)
        keys_layout.setContentsMargins(0, 0, 0, 0)
        keys_layout.setSpacing(4)
        for key in bind.get("keys", []):
            chip = QLabel(key)
            chip.setStyleSheet(
                f"background: #1b1b25; color: #d8d8e4; border: 1px solid {theme.BORDER_SOLID};"
                f"border-radius: 5px; padding: 3px 7px; font-family: '{theme.MONO_FONT}'; font-size: 10px;"
            )
            keys_layout.addWidget(chip)
        keys_layout.addStretch(1)
        keys_host.setFixedWidth(304)
        layout.addWidget(keys_host)

        action = QLabel(str(bind.get("action", "Action")))
        action.setFont(theme.ui_font(13))
        action.setStyleSheet(
            f"color: {theme.TEXT if bind.get('has_description') else theme.TEXT_MUTED}; background: transparent;"
        )
        action.setToolTip(str(bind.get("action", "")))
        layout.addWidget(action, 1)
        return row

    def _apply_filter(self) -> None:
        query = self.search.text().strip().lower()
        visible = 0
        for row, text in self._rows:
            match = not query or query in text
            row.setVisible(match)
            visible += int(match)
        total = len(self._rows)
        self.count_label.setText(f"{visible} of {total} bindings" if query else f"{total} bindings")
        self.empty_label.setVisible(visible == 0)


# -------------------------------------------------------------------------- config


class ConfigPage(BasePage):
    page_id = "config"
    reloadRequested = Signal()
    resetOverridesRequested = Signal()

    def build(self) -> None:
        # ------------------------------------------------------------ health
        health_card = Card(
            "Config health",
            "Hyprland validates the generated file after every Apply and rolls back if anything is wrong.",
        )
        self.health_row = QHBoxLayout()
        self.health_row.setContentsMargins(0, 0, 0, 0)
        self.health_row.setSpacing(9)
        self.health_dot = QLabel()
        self.health_dot.setFixedSize(9, 9)
        self.health_text = QLabel("")
        self.health_text.setFont(theme.ui_font(13, 500))
        self.health_row.addWidget(self.health_dot)
        self.health_row.addWidget(self.health_text)
        self.health_row.addStretch(1)
        health_card.body.addLayout(self.health_row)

        self.errors_box = QLabel("")
        self.errors_box.setWordWrap(True)
        self.errors_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.errors_box.setFont(theme.mono_font(11))
        self.errors_box.setStyleSheet(
            f"background: rgba(255, 93, 108, 0.08); color: #ffb4bc; border: 1px solid rgba(255, 93, 108, 0.28);"
            "border-radius: 8px; padding: 10px 12px;"
        )
        health_card.body.addWidget(self.errors_box)

        health_buttons = QHBoxLayout()
        health_buttons.setContentsMargins(0, 0, 0, 0)
        health_buttons.setSpacing(8)
        reload_button = make_button("Reload Hyprland", "secondaryButton", "refresh", theme.TEXT_SECONDARY)
        reload_button.clicked.connect(self.reloadRequested.emit)
        folder_button = make_button("Open config folder", "secondaryButton", "folder", theme.TEXT_SECONDARY)
        folder_button.clicked.connect(lambda: _open_path(backend.HYPR_DIR))
        self.copy_button = make_button("Copy errors", "ghostButton", "copy", theme.TEXT_MUTED)
        self.copy_button.clicked.connect(self._copy_errors)
        health_buttons.addWidget(reload_button)
        health_buttons.addWidget(folder_button)
        health_buttons.addWidget(self.copy_button)
        health_buttons.addStretch(1)
        health_card.body.addLayout(health_buttons)
        self.root.addWidget(health_card)

        # ------------------------------------------------------------- files
        files_card = Card(
            "Configuration files",
            "Files in ~/.config/hypr. gui.lua is generated by this app and loaded last.",
        )
        self.files_host = QWidget()
        self.files_layout = QVBoxLayout(self.files_host)
        self.files_layout.setContentsMargins(0, 0, 0, 0)
        self.files_layout.setSpacing(0)
        files_card.body.addWidget(self.files_host)
        self.root.addWidget(files_card)

        # --------------------------------------------------------- overrides
        overrides_card = Card(
            "GUI overrides",
            "Apply writes a full snapshot of the settings above to config/gui.lua. Resetting removes every override and returns to settings.lua.",
        )
        override_buttons = QHBoxLayout()
        override_buttons.setContentsMargins(0, 0, 0, 0)
        override_buttons.setSpacing(8)
        open_gui = make_button("Open gui.lua", "secondaryButton", "file", theme.TEXT_SECONDARY)
        open_gui.clicked.connect(lambda: _open_path(backend.GUI_LUA))
        reset_button = make_button("Reset all overrides", "dangerButton", "revert", theme.DANGER)
        reset_button.clicked.connect(self.resetOverridesRequested.emit)
        override_buttons.addWidget(open_gui)
        override_buttons.addWidget(reset_button)
        override_buttons.addStretch(1)
        overrides_card.body.addLayout(override_buttons)
        self.root.addWidget(overrides_card)

        self.about_label = _meta_label("")
        self.root.addWidget(self.about_label)
        self.root.addStretch(1)

        self.state.dataChanged.connect(self.refresh)
        self.refresh()

    def _copy_errors(self) -> None:
        errors = str(self.state.snapshot.get("errors") or "")
        if errors:
            QGuiApplication.clipboard().setText(errors)

    def _clear_files(self) -> None:
        while self.files_layout.count():
            item = self.files_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def refresh(self) -> None:
        errors = str(self.state.snapshot.get("errors") or "").strip()
        healthy = not errors
        self.health_dot.setStyleSheet(
            f"background: {theme.SUCCESS if healthy else theme.DANGER}; border-radius: 4px;"
        )
        self.health_text.setText("Config loaded cleanly" if healthy else "Config has errors")
        self.errors_box.setText(errors)
        self.errors_box.setVisible(not healthy)
        self.copy_button.setEnabled(not healthy)

        self._clear_files()
        files = self.state.snapshot.get("files") or []
        if not files:
            empty = QLabel("No Lua config files found in ~/.config/hypr.")
            empty.setObjectName("bodyMuted")
            self.files_layout.addWidget(empty)
        else:
            for index, info in enumerate(files):
                self.files_layout.addWidget(self._file_row(info))
                if index < len(files) - 1:
                    self.files_layout.addWidget(_hairline())

        version = str(self.state.snapshot.get("version") or "Hyprland")
        self.about_label.setText(f"Hyprland Settings 1.0  ·  {version}")

    def _file_row(self, info: dict[str, Any]) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(10)

        icon_label = QLabel()
        icon_label.setFixedSize(18, 18)
        icon_label.setPixmap(icons.pixmap("file", theme.TEXT_MUTED, 16))
        layout.addWidget(icon_label)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)
        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(8)
        name = QLabel(str(info.get("name", "")))
        name.setFont(theme.mono_font(12, 500))
        name.setStyleSheet(f"color: {theme.TEXT};")
        name_row.addWidget(name)
        if info.get("generated"):
            generated = QLabel("generated")
            generated.setFont(theme.ui_font(11))
            generated.setStyleSheet(f"color: {theme.TEXT_FAINT};")
            name_row.addWidget(generated)
        name_row.addStretch(1)
        text_col.addLayout(name_row)
        size = int(info.get("size", 0) or 0)
        size_text = f"{size / 1024:.1f} KB" if size >= 1024 else f"{size} B"
        try:
            stamp = datetime.fromtimestamp(float(info.get("mtime", 0)))
            months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
            mtime = f"{stamp.day:02d} {months[stamp.month - 1]} {stamp.year}, {stamp:%H:%M}"
        except (ValueError, OSError):
            mtime = "—"
        meta = _meta_label(f"{info.get('relative', '')}  ·  {size_text}  ·  {mtime}")
        text_col.addWidget(meta)
        layout.addLayout(text_col, 1)

        open_button = make_button("Open", "ghostButton", "external", theme.TEXT_MUTED)
        open_button.setToolTip(f"Open {info.get('name', 'file')}")
        open_button.clicked.connect(lambda checked=False, p=str(info.get("path", "")): _open_path(Path(p)))
        layout.addWidget(open_button)
        return row
