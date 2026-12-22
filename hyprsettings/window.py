"""Frameless main window, custom chrome and background workers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QPoint, QRectF, QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import backend, icons, theme
from .pages import (
    AnimationsPage,
    AppearancePage,
    ConfigPage,
    InputPage,
    KeybindsPage,
    LayoutPage,
    MonitorsPage,
)
from .schema import PAGES, Page, default_animations, default_values
from .state import AppState
from .widgets import Toast, make_button, make_icon_button

ASSET_DIR = Path(__file__).resolve().parent.parent / "assets"
APP_ICON = ASSET_DIR / "hyprland-settings.svg"


def fallback_snapshot(message: str) -> dict[str, Any]:
    return {
        "values": default_values(),
        "animations": default_animations(),
        "curves": ["default"],
        "monitors": [],
        "workspaces": [],
        "binds": [],
        "version": "Hyprland",
        "errors": f"Could not reach Hyprland: {message}",
        "files": [],
    }


def _brand_pixmap(size: int = 22) -> QPixmap:
    ratio = 2.0
    pm = QPixmap(int(size * ratio), int(size * ratio))
    pm.fill(Qt.GlobalColor.transparent)
    if APP_ICON.is_file():
        renderer = QSvgRenderer(str(APP_ICON))
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        renderer.render(painter, QRectF(0, 0, size * ratio, size * ratio))
        painter.end()
    pm.setDevicePixelRatio(ratio)
    return pm


# --------------------------------------------------------------------------- workers


class SnapshotWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, mode: str, values: dict[str, Any] | None = None,
                 animations: dict[str, dict[str, Any]] | None = None) -> None:
        super().__init__()
        self.mode = mode
        self.values = values
        self.animations = animations

    def run(self) -> None:
        try:
            if self.mode == "apply":
                backend.apply_gui_lua(self.values or {}, self.animations or {})
            elif self.mode == "reload":
                backend.reload_hyprland()
            elif self.mode == "reset":
                backend.reset_gui_lua()
            snapshot = backend.read_snapshot()
            self.succeeded.emit(snapshot)
        except Exception as exc:  # noqa: BLE001 - shown to the user verbatim
            self.failed.emit(str(exc))


# --------------------------------------------------------------------------- title bar


class TitleBar(QWidget):
    def __init__(self, window: "MainWindow") -> None:
        super().__init__(window)
        self._window = window
        self.setObjectName("titleBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(44)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 8, 0)
        layout.setSpacing(8)

        logo = QLabel()
        logo.setFixedSize(22, 22)
        logo.setPixmap(_brand_pixmap(22))
        layout.addWidget(logo)
        title = QLabel("Hyprland")
        title.setObjectName("brandTitle")
        title.setFont(theme.ui_font(13, 500))
        muted = QLabel("Settings")
        muted.setObjectName("brandMuted")
        muted.setFont(theme.ui_font(13))
        layout.addWidget(title)
        layout.addWidget(muted)
        layout.addStretch(1)

        self.min_button = make_icon_button("minimize", "Minimize", theme.TEXT_SECONDARY, "windowButton", 16, (32, 28))
        self.max_button = make_icon_button("maximize", "Maximize", theme.TEXT_SECONDARY, "windowButton", 15, (32, 28))
        self.close_button = make_icon_button("x", "Close", theme.TEXT_SECONDARY, "windowCloseButton", 16, (32, 28))
        self.min_button.clicked.connect(window.showMinimized)
        self.max_button.clicked.connect(window.toggle_maximized)
        self.close_button.clicked.connect(window.close)
        layout.addWidget(self.min_button)
        layout.addWidget(self.max_button)
        layout.addWidget(self.close_button)

    def update_maximize_icon(self, maximized: bool) -> None:
        name = "restore" if maximized else "maximize"
        self.max_button.setIcon(icons.icon(name, theme.TEXT_SECONDARY, 15))
        self.max_button.setToolTip("Restore" if maximized else "Maximize")

    def mousePressEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self._window.windowHandle()
            if handle is not None:
                handle.startSystemMove()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._window.toggle_maximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


# --------------------------------------------------------------------------- sidebar


class NavButton(QPushButton):
    def __init__(self, page: Page, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.page_id = page.id
        self._label = page.title
        self._icon_name = page.icon
        self._active = False
        self.setFixedHeight(40)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFlat(True)
        self.setStyleSheet("background: transparent; border: none;")

    def set_active(self, active: bool) -> None:
        if self._active != active:
            self._active = active
            self.update()

    def enterEvent(self, event: Any) -> None:
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        rect = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
        hover = self.underMouse()
        if self._active:
            painter.setBrush(theme.qcolor("#1c1c27"))
            painter.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
            painter.drawRoundedRect(rect, 10, 10)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(theme.qcolor(theme.ACCENT))
            painter.drawRoundedRect(QRectF(4, 11, 3, 18), 1.5, 1.5)
        elif hover:
            painter.setBrush(QColor(255, 255, 255, 9))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect, 10, 10)

        icon_color = theme.ACCENT if self._active else theme.TEXT if hover else theme.TEXT_MUTED
        pm = icons.pixmap(self._icon_name, icon_color, 18)
        painter.drawPixmap(16, int((h - 18) / 2), pm)

        painter.setFont(theme.ui_font(13, 500 if self._active else 400))
        painter.setPen(theme.qcolor(theme.TEXT if self._active else theme.TEXT if hover else theme.TEXT_SECONDARY))
        painter.drawText(
            QRectF(44, 0, w - 54, h),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            self._label,
        )
        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(theme.qcolor(theme.ACCENT, 0.65), 1.4))
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 9, 9)
        painter.end()


class StatusCard(QFrame):
    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebarStatus")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Open config health")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 10, 10)
        layout.setSpacing(9)

        self.dot = QLabel()
        self.dot.setFixedSize(8, 8)
        layout.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignTop)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)
        self.status_text = QLabel("Config loaded cleanly")
        self.status_text.setObjectName("statusText")
        self.version_text = QLabel("Hyprland")
        self.version_text.setObjectName("statusVersion")
        text_col.addWidget(self.status_text)
        text_col.addWidget(self.version_text)
        layout.addLayout(text_col, 1)

        chevron = QLabel()
        chevron.setFixedSize(14, 14)
        chevron.setPixmap(icons.pixmap("chevron", theme.TEXT_FAINT, 14))
        layout.addWidget(chevron, 0, Qt.AlignmentFlag.AlignVCenter)

    def set_status(self, healthy: bool, version: str) -> None:
        self.dot.setStyleSheet(
            f"background: {theme.SUCCESS if healthy else theme.DANGER}; border-radius: 4px;"
        )
        self.status_text.setText("Config loaded cleanly" if healthy else "Config has errors")
        self.version_text.setText(version)

    def mouseReleaseEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class Sidebar(QWidget):
    pageSelected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(244)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(4)

        section = QLabel("Configure")
        section.setFont(theme.ui_font(11))
        section.setStyleSheet(f"color: {theme.TEXT_MUTED}; padding-left: 10px;")
        layout.addWidget(section)
        layout.addSpacing(4)

        self.buttons: dict[str, NavButton] = {}
        for page in PAGES:
            button = NavButton(page)
            button.clicked.connect(lambda checked=False, pid=page.id: self.pageSelected.emit(pid))
            layout.addWidget(button)
            self.buttons[page.id] = button

        layout.addStretch(1)
        self.status_card = StatusCard()
        self.status_card.clicked.connect(lambda: self.pageSelected.emit("config"))
        layout.addWidget(self.status_card)

    def set_active(self, page_id: str) -> None:
        for pid, button in self.buttons.items():
            button.set_active(pid == page_id)

    def set_status(self, healthy: bool, version: str) -> None:
        self.status_card.set_status(healthy, version)


# --------------------------------------------------------------------------- dialog


class CenteredScrollArea(QScrollArea):
    """Scroll area whose content is capped at 1000px and centered when wider."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._wrapper: QWidget | None = None
        self._container: QWidget | None = None

    def center_wrapper(self, wrapper: QWidget) -> None:
        self._wrapper = wrapper
        self._container = self.widget()
        self._update_margins()

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        self._update_margins()

    def _update_margins(self) -> None:
        if self._wrapper is None or self._container is None:
            return
        layout = self._container.layout()
        if layout is None:
            return
        extra = max(0, (self.viewport().width() - 1000) // 2)
        margins = layout.contentsMargins()
        if margins.left() != extra:
            layout.setContentsMargins(extra, 0, extra, 0)


class ConfirmDialog(QDialog):
    def __init__(self, parent: QWidget, title: str, text: str, confirm_label: str, danger: bool = True) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setModal(True)
        self.setFixedWidth(420)
        self.setStyleSheet(
            f"QDialog {{ background: {theme.SURFACE}; border: 1px solid {theme.BORDER_STRONG}; border-radius: 14px; }}"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        title_label = QLabel(title)
        title_label.setFont(theme.ui_font(16, 500))
        body = QLabel(text)
        body.setFont(theme.ui_font(13))
        body.setWordWrap(True)
        body.setStyleSheet(f"color: {theme.TEXT_SECONDARY};")
        layout.addWidget(title_label)
        layout.addWidget(body)
        layout.addSpacing(8)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(8)
        buttons.addStretch(1)
        cancel = make_button("Cancel", "secondaryButton")
        confirm = make_button(confirm_label, "dangerButton" if danger else "primaryButton")
        cancel.clicked.connect(self.reject)
        confirm.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        layout.addLayout(buttons)

    @staticmethod
    def ask(parent: QWidget, title: str, text: str, confirm_label: str, danger: bool = True) -> bool:
        dialog = ConfirmDialog(parent, title, text, confirm_label, danger)
        return dialog.exec() == QDialog.DialogCode.Accepted


# --------------------------------------------------------------------------- main window


class MainWindow(QMainWindow):
    def __init__(self, snapshot: dict[str, Any], start_page: str = "appearance") -> None:
        super().__init__()
        self.setWindowTitle("Hyprland Settings")
        if APP_ICON.is_file():
            self.setWindowIcon(QIcon(str(APP_ICON)))
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.resize(1200, 800)
        self.setMinimumSize(1000, 680)

        self.state = AppState(snapshot)
        self._busy = False
        self._worker: SnapshotWorker | None = None
        self._current_page = ""

        root = QWidget()
        root.setObjectName("root")
        root.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.title_bar = TitleBar(self)
        root_layout.addWidget(self.title_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.sidebar = Sidebar()
        self.sidebar.pageSelected.connect(self.show_page)
        body.addWidget(self.sidebar)

        self.main_area = QWidget()
        self.main_area.setObjectName("mainArea")
        self.main_area.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        main_layout = QVBoxLayout(self.main_area)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        main_layout.addLayout(self._build_header())

        self.stack = QStackedWidget()
        self.stack.setObjectName("stack")
        main_layout.addWidget(self.stack, 1)

        self.pages: dict[str, QWidget] = {}
        self.scrolls: dict[str, QScrollArea] = {}
        self._build_pages()

        self.toast = Toast(self.main_area)
        body.addWidget(self.main_area, 1)
        root_layout.addLayout(body, 1)
        self.setCentralWidget(root)

        self.state.dirtyChanged.connect(self._on_dirty_changed)
        self._on_dirty_changed(self.state.dirty, self.state.dirty_count)
        self._update_sidebar_status()

        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self._apply)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self._reload_hyprland)

        self.show_page(start_page)

    # ----------------------------------------------------------------- chrome

    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setContentsMargins(32, 22, 32, 16)
        header.setSpacing(12)

        titles = QVBoxLayout()
        titles.setContentsMargins(0, 0, 0, 0)
        titles.setSpacing(4)
        self.page_title = QLabel("Appearance")
        self.page_title.setObjectName("pageTitle")
        self.page_title.setFont(theme.ui_font(24, 500))
        self.page_subtitle = QLabel("")
        self.page_subtitle.setObjectName("pageSubtitle")
        self.page_subtitle.setFont(theme.ui_font(13))
        titles.addWidget(self.page_title)
        titles.addWidget(self.page_subtitle)
        header.addLayout(titles, 1)

        self.dirty_widget = QWidget()
        dirty_layout = QHBoxLayout(self.dirty_widget)
        dirty_layout.setContentsMargins(0, 0, 6, 0)
        dirty_layout.setSpacing(7)
        dot = QLabel()
        dot.setFixedSize(6, 6)
        dot.setStyleSheet(f"background: {theme.ACCENT}; border-radius: 3px;")
        self.dirty_label = QLabel("")
        self.dirty_label.setObjectName("dirtyLabel")
        self.dirty_label.setFont(theme.ui_font(12))
        dirty_layout.addWidget(dot)
        dirty_layout.addWidget(self.dirty_label)
        header.addWidget(self.dirty_widget, 0, Qt.AlignmentFlag.AlignVCenter)

        self.revert_button = make_button("Revert", "secondaryButton", "revert", theme.TEXT_SECONDARY)
        self.revert_button.setToolTip("Discard unsaved changes")
        self.revert_button.clicked.connect(self._revert)
        self.apply_button = make_button("Apply", "primaryButton")
        self.apply_button.setToolTip("Write gui.lua and reload Hyprland (Ctrl+Enter)")
        self.apply_button.setMinimumWidth(92)
        self.apply_button.clicked.connect(self._apply)
        header.addWidget(self.revert_button, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(self.apply_button, 0, Qt.AlignmentFlag.AlignVCenter)
        return header

    def _build_pages(self) -> None:
        page_widgets: list[QWidget] = [
            AppearancePage(self.state),
            LayoutPage(self.state),
            InputPage(self.state),
            AnimationsPage(self.state),
            MonitorsPage(self.state),
            KeybindsPage(self.state),
            ConfigPage(self.state),
        ]
        for page in page_widgets:
            page_id = page.page_id
            scroll = CenteredScrollArea()

            container = QWidget()
            container.setObjectName("scrollContent")
            container_layout = QVBoxLayout(container)
            container_layout.setContentsMargins(0, 0, 0, 0)
            container_layout.setSpacing(0)

            wrapper = QWidget()
            wrapper.setObjectName("pageWrap")
            wrapper.setMaximumWidth(1000)
            wrapper.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            wrap_layout = QVBoxLayout(wrapper)
            wrap_layout.setContentsMargins(32, 4, 32, 32)
            wrap_layout.setSpacing(0)
            wrap_layout.addWidget(page)

            container_layout.addWidget(wrapper)
            scroll.setWidget(container)
            scroll.center_wrapper(wrapper)
            self.stack.addWidget(scroll)
            self.pages[page_id] = page
            self.scrolls[page_id] = scroll

            if isinstance(page, ConfigPage):
                page.reloadRequested.connect(self._reload_hyprland)
                page.resetOverridesRequested.connect(self._reset_overrides)

    def show_page(self, page_id: str) -> None:
        if page_id not in self.pages:
            page_id = "appearance"
        page_meta = next((p for p in PAGES if p.id == page_id), PAGES[0])
        self._current_page = page_id
        self.page_title.setText(page_meta.title)
        self.page_subtitle.setText(page_meta.subtitle)
        self.stack.setCurrentWidget(self.scrolls[page_id])
        self.sidebar.set_active(page_id)
        self.scrolls[page_id].verticalScrollBar().setValue(0)
        if isinstance(self.pages[page_id], AnimationsPage) and self.isVisible():
            QTimer.singleShot(260, self.pages[page_id].motion.play)

    # ------------------------------------------------------------------ state

    def _on_dirty_changed(self, dirty: bool, count: int) -> None:
        self.dirty_widget.setVisible(dirty)
        self.dirty_label.setText(f"{count} unsaved change{'s' if count != 1 else ''}")
        enabled = dirty and not self._busy
        self.apply_button.setEnabled(enabled)
        self.revert_button.setEnabled(enabled)

    def _set_busy(self, busy: bool, label: str = "Apply") -> None:
        self._busy = busy
        self.apply_button.setText(label)
        self.apply_button.setEnabled(self.state.dirty and not busy)
        self.revert_button.setEnabled(self.state.dirty and not busy)
        self.title_bar.setEnabled(not busy)
        self.sidebar.setEnabled(not busy)

    def _update_sidebar_status(self) -> None:
        errors = str(self.state.snapshot.get("errors") or "").strip()
        version = str(self.state.snapshot.get("version") or "Hyprland")
        self.sidebar.set_status(not errors, version)

    def _revert(self) -> None:
        if self._busy:
            return
        self.state.revert()
        self.toast.show_message("Reverted unsaved changes", "info", 2200)

    # ----------------------------------------------------------------- actions

    def _apply(self) -> None:
        if self._busy or not self.state.dirty:
            return
        values, animations = self.state.export()
        self._set_busy(True, "Applying…")
        worker = SnapshotWorker("apply", values, animations)
        worker.succeeded.connect(self._on_worker_success)
        worker.failed.connect(self._on_apply_failed)
        self._worker = worker
        worker.start()

    def _on_apply_failed(self, message: str) -> None:
        self._set_busy(False, "Apply")
        self.state.snapshot["errors"] = message
        self.state.dataChanged.emit()
        self._update_sidebar_status()
        first_line = message.strip().splitlines()[0] if message.strip() else "Unknown error"
        if len(first_line) > 90:
            first_line = first_line[:87] + "…"
        self.toast.show_message(f"Apply failed and was rolled back: {first_line}", "error", 4600)

    def _reload_hyprland(self) -> None:
        if self._busy:
            return
        if self.state.dirty:
            self.toast.show_message("Apply or revert unsaved changes before reloading", "info", 3000)
            return
        self._set_busy(True, "Applying…")
        worker = SnapshotWorker("reload")
        worker.succeeded.connect(self._on_worker_success)
        worker.failed.connect(self._on_generic_failed)
        self._worker = worker
        worker.start()

    def _reset_overrides(self) -> None:
        if self._busy:
            return
        confirmed = ConfirmDialog.ask(
            self,
            "Reset all GUI overrides?",
            "This rewrites config/gui.lua to an empty config and reloads Hyprland. "
            "Every value from settings.lua takes effect again, including any unsaved edits here.",
            "Reset overrides",
            danger=True,
        )
        if not confirmed:
            return
        self._set_busy(True, "Applying…")
        worker = SnapshotWorker("reset")
        worker.succeeded.connect(self._on_worker_success)
        worker.failed.connect(self._on_generic_failed)
        self._worker = worker
        worker.start()

    def _on_worker_success(self, snapshot: dict[str, Any]) -> None:
        mode = self._worker.mode if self._worker is not None else "reload"
        self._set_busy(False, "Apply")
        self.state.load(snapshot)
        self._update_sidebar_status()
        messages = {
            "apply": ("Applied — config loaded cleanly", "success"),
            "reload": ("Hyprland reloaded", "success"),
            "reset": ("GUI overrides cleared", "success"),
        }
        text, kind = messages.get(mode, ("Done", "success"))
        self.toast.show_message(text, kind, 2800)

    def _on_generic_failed(self, message: str) -> None:
        self._set_busy(False, "Apply")
        self.state.snapshot["errors"] = message
        self.state.dataChanged.emit()
        self._update_sidebar_status()
        first_line = message.strip().splitlines()[0] if message.strip() else "Unknown error"
        if len(first_line) > 90:
            first_line = first_line[:87] + "…"
        self.toast.show_message(f"Failed: {first_line}", "error", 4200)

    # ----------------------------------------------------------------- window

    def toggle_maximized(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, event: Any) -> None:
        if event.type() == QEvent.Type.WindowStateChange:
            self.title_bar.update_maximize_icon(self.isMaximized())
        super().changeEvent(event)
