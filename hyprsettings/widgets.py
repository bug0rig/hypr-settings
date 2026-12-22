"""Reusable controls and surfaces for Hyprland Settings."""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QEvent,
    QPoint,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from . import icons, theme
from .schema import Field


# --------------------------------------------------------------------------- buttons


def make_button(text: str, object_name: str = "secondaryButton", icon_name: str | None = None,
                icon_color: str | None = None) -> QPushButton:
    button = QPushButton(text)
    button.setObjectName(object_name)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    if icon_name:
        if object_name == "primaryButton":
            color = icon_color or theme.BG
        else:
            color = icon_color or theme.TEXT_SECONDARY
        button.setIcon(icons.icon(icon_name, color, 15))
        button.setIconSize(QSize(15, 15))
    return button


def make_icon_button(icon_name: str, tooltip: str, color: str = theme.TEXT_SECONDARY,
                     object_name: str = "ghostButton", size: int = 17,
                     fixed: tuple[int, int] = (34, 34)) -> QPushButton:
    button = QPushButton()
    button.setObjectName(object_name)
    button.setIcon(icons.icon(icon_name, color, size))
    button.setIconSize(QSize(size, size))
    button.setToolTip(tooltip)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setFixedSize(*fixed)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    return button


# --------------------------------------------------------------------------- toggle


class ToggleSwitch(QAbstractButton):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(44, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._offset = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self.toggled.connect(self._animate)

    def _animate(self, checked: bool) -> None:
        target = 1.0 if checked else 0.0
        self._anim.stop()
        self._anim.setStartValue(self._offset)
        self._anim.setEndValue(target)
        self._anim.start()

    def _on_anim(self, value: Any) -> None:
        self._offset = float(value)
        self.update()

    def sync(self, checked: bool) -> None:
        """Set state without animation (used when loading from the model)."""
        self._anim.stop()
        self.blockSignals(True)
        self.setChecked(bool(checked))
        self.blockSignals(False)
        self._offset = 1.0 if checked else 0.0
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(44, 24)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        enabled = self.isEnabled()
        painter.setOpacity(1.0 if enabled else 0.45)
        checked = self.isChecked()

        track = QRectF(2, 4, 40, 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.qcolor(theme.ACCENT if checked else "#2b2b3a"))
        painter.drawRoundedRect(track, 8, 8)

        cx = 10 + 24 * self._offset
        painter.setBrush(theme.qcolor("#f7f7fb" if checked else "#9b9bb0"))
        painter.drawEllipse(QRectF(cx - 6, 6, 12, 12))

        if self.hasFocus():
            pen = QPen(theme.qcolor(theme.ACCENT, 0.75), 1.5)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(0.75, 0.75, 42.5, 22.5), 11, 11)
        painter.end()


# --------------------------------------------------------------------------- slider


class AccentSlider(QSlider):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setFixedHeight(24)
        self.setMinimumWidth(120)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self._margin = 8.0

    def _ratio(self) -> float:
        span = self.maximum() - self.minimum()
        if span <= 0:
            return 0.0
        return max(0.0, min(1.0, (self.value() - self.minimum()) / span))

    def _value_at(self, x: float) -> int:
        usable = max(1.0, self.width() - 2 * self._margin)
        ratio = max(0.0, min(1.0, (x - self._margin) / usable))
        return int(round(self.minimum() + ratio * (self.maximum() - self.minimum())))

    def mousePressEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self.setSliderDown(True)
            self.setValue(self._value_at(event.position().x()))
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: Any) -> None:
        if self.isSliderDown() and self.isEnabled():
            self.setValue(self._value_at(event.position().x()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setSliderDown(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event: Any) -> None:
        # Let the page scroll instead of changing values by accident.
        event.ignore()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        enabled = self.isEnabled()
        painter.setOpacity(1.0 if enabled else 0.4)
        w = float(self.width())
        cy = self.height() / 2.0
        margin = self._margin
        usable = max(1.0, w - 2 * margin)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.qcolor("#2a2a38"))
        painter.drawRoundedRect(QRectF(margin, cy - 2, usable, 4), 2, 2)

        ratio = self._ratio()
        cx = margin + usable * ratio
        if ratio > 0:
            fill = QRectF(margin, cy - 2, max(4.0, usable * ratio), 4)
            painter.setBrush(theme.qcolor(theme.ACCENT))
            painter.drawRoundedRect(fill, 2, 2)

        if self.hasFocus():
            painter.setPen(QPen(theme.qcolor(theme.ACCENT, 0.6), 1.4))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QRectF(cx - 10, cy - 10, 20, 20))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.qcolor("#f7f7fb"))
        painter.drawEllipse(QRectF(cx - 6, cy - 6, 12, 12))
        painter.end()


# --------------------------------------------------------------------------- select


class SelectBox(QPushButton):
    valueChanged = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[tuple[Any, str]] = []
        self._index = -1
        self._menu = QMenu(self)
        self._menu.setMinimumWidth(160)
        self.setFixedHeight(34)
        self.setMinimumWidth(120)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.clicked.connect(self._open_menu)

    def set_items(self, items: list[tuple[Any, str]], value: Any = None) -> None:
        self._items = list(items)
        if value is None:
            self._index = 0 if self._items else -1
        else:
            self._index = self._index_for(value)
            if self._index < 0:
                self._items.append((value, str(value) or "None"))
                self._index = len(self._items) - 1
        self._rebuild_menu()
        self.update()

    def _index_for(self, value: Any) -> int:
        for i, (item_value, _label) in enumerate(self._items):
            if item_value == value:
                return i
        return -1

    def value(self) -> Any:
        if 0 <= self._index < len(self._items):
            return self._items[self._index][0]
        return None

    def label(self) -> str:
        if 0 <= self._index < len(self._items):
            return self._items[self._index][1]
        return ""

    def set_value(self, value: Any, emit: bool = False) -> None:
        index = self._index_for(value)
        if index < 0:
            return
        if index == self._index:
            return
        self._index = index
        self._rebuild_menu()
        self.update()
        if emit:
            self.valueChanged.emit(self.value())

    def _rebuild_menu(self) -> None:
        self._menu.clear()
        for i, (value, label) in enumerate(self._items):
            action = self._menu.addAction(label)
            if i == self._index:
                action.setIcon(icons.icon("check", theme.ACCENT, 14))
            action.triggered.connect(lambda checked=False, idx=i: self._choose(idx))

    def _choose(self, index: int) -> None:
        if index == self._index:
            return
        self._index = index
        self._rebuild_menu()
        self.update()
        self.valueChanged.emit(self.value())

    def _open_menu(self) -> None:
        if not self._items or not self.isEnabled():
            return
        self._menu.setMinimumWidth(max(self.width(), 160))
        self._menu.exec(self.mapToGlobal(QPoint(0, self.height() + 4)))

    def keyPressEvent(self, event: Any) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self._open_menu()
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up) and self._items:
            delta = 1 if event.key() == Qt.Key.Key_Down else -1
            self._choose((self._index + delta) % len(self._items))
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        enabled = self.isEnabled()
        painter.setOpacity(1.0 if enabled else 0.45)
        active = self.underMouse() or self.isDown()
        if active:
            bg = theme.qcolor(theme.SURFACE_HOVER)
        else:
            bg = theme.qcolor(theme.INPUT)
        border = theme.qcolor(theme.ACCENT if self.hasFocus() else theme.BORDER_SOLID)
        painter.setBrush(bg)
        painter.setPen(QPen(border, 1.0))
        painter.drawRoundedRect(rect, 8, 8)

        painter.setPen(theme.qcolor(theme.TEXT if enabled else theme.TEXT_FAINT))
        painter.setFont(theme.ui_font(13))
        text_rect = QRectF(12, 0, self.width() - 40, self.height())
        elided = painter.fontMetrics().elidedText(self.label(), Qt.TextElideMode.ElideRight, int(text_rect.width()))
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elided)

        pm = icons.pixmap("chevron", theme.TEXT_MUTED, 14)
        painter.drawPixmap(int(self.width() - 28), int((self.height() - 14) / 2), pm)
        painter.end()


# --------------------------------------------------------------------------- controls


class BoolControl(QWidget):
    valueChanged = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.toggle = ToggleSwitch()
        layout.addWidget(self.toggle)
        self.setFixedWidth(252)
        self.toggle.toggled.connect(lambda checked: self.valueChanged.emit(bool(checked)))

    def set_value(self, value: Any) -> None:
        self.toggle.sync(bool(value))

    def value(self) -> Any:
        return self.toggle.isChecked()


class NumberControl(QWidget):
    valueChanged = Signal(object)

    def __init__(self, field: Field, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.field = field
        self._is_float = field.kind == "float"
        self._min = float(field.minimum if field.minimum is not None else 0)
        self._max = float(field.maximum if field.maximum is not None else 100)
        self._step = float(field.step if field.step is not None else (0.01 if self._is_float else 1))
        self._steps = max(1, int(round((self._max - self._min) / self._step)))
        self._updating = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.slider = AccentSlider()
        self.slider.setRange(0, self._steps)
        self.slider.setSingleStep(1)
        self.slider.setPageStep(max(1, self._steps // 10))
        self.slider.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.value_label = QLabel("")
        self.value_label.setObjectName("valuePill")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_label.setFixedWidth(58)
        self.value_label.setFont(theme.mono_font(11))
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.value_label, 0)
        self.setFixedWidth(252)
        self.slider.valueChanged.connect(self._on_slider)

    def _to_value(self, steps: int) -> Any:
        raw = self._min + steps * self._step
        if self._is_float:
            return round(raw, 4)
        return int(round(raw))

    def _to_steps(self, value: Any) -> int:
        try:
            ratio = (float(value) - self._min) / self._step
        except (TypeError, ValueError):
            ratio = 0
        return max(0, min(self._steps, int(round(ratio))))

    def _format(self, value: Any) -> str:
        display = self.field.display
        if display == "percent":
            return f"{round(float(value) * 100)}%"
        if display == "signed":
            if abs(float(value)) < 1e-9:
                return "0.00"
            return f"{float(value):+.2f}"
        if display == "x":
            return f"{float(value):.2f}×"
        if self._is_float:
            return f"{float(value):.2f}"
        return f"{int(round(float(value)))}{self.field.suffix}"

    def _on_slider(self, steps: int) -> None:
        if self._updating:
            return
        value = self._to_value(steps)
        self.value_label.setText(self._format(value))
        self.valueChanged.emit(value)

    def set_value(self, value: Any) -> None:
        self._updating = True
        self.slider.setValue(self._to_steps(value))
        self.value_label.setText(self._format(self._to_value(self._to_steps(value))))
        self._updating = False

    def value(self) -> Any:
        return self._to_value(self.slider.value())


class TextControl(QWidget):
    valueChanged = Signal(object)

    def __init__(self, field: Field, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(field.placeholder)
        self.edit.setFixedWidth(252)
        self.edit.setFont(theme.ui_font(13))
        layout.addWidget(self.edit)
        self.setFixedWidth(252)
        self.edit.textEdited.connect(lambda text: self.valueChanged.emit(str(text)))

    def set_value(self, value: Any) -> None:
        text = "" if value is None else str(value)
        if self.edit.text() != text:
            self.edit.setText(text)

    def value(self) -> Any:
        return self.edit.text()


class ChoiceControl(QWidget):
    valueChanged = Signal(object)

    def __init__(self, field: Field, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.select = SelectBox()
        self.select.set_items(list(field.choices), field.default)
        self.select.setFixedWidth(252)
        layout.addWidget(self.select)
        self.setFixedWidth(252)
        self.select.valueChanged.connect(self.valueChanged.emit)

    def set_value(self, value: Any) -> None:
        self.select.set_value(value)

    def value(self) -> Any:
        return self.select.value()


def make_field_control(field: Field) -> QWidget:
    if field.kind == "bool":
        return BoolControl()
    if field.kind in ("int", "float"):
        return NumberControl(field)
    if field.kind == "choice":
        return ChoiceControl(field)
    return TextControl(field)


# --------------------------------------------------------------------------- layout pieces


class SettingRow(QWidget):
    def __init__(self, label: str, description: str, control: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(24)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)
        title = QLabel(label)
        title.setObjectName("rowLabel")
        title.setFont(theme.ui_font(13, 500))
        desc = QLabel(description)
        desc.setObjectName("rowDescription")
        desc.setFont(theme.ui_font(12))
        desc.setWordWrap(True)
        text_col.addWidget(title)
        text_col.addWidget(desc)

        layout.addLayout(text_col, 1)
        layout.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)


class Card(QFrame):
    def __init__(
        self,
        title: str | None = None,
        description: str | None = None,
        parent: QWidget | None = None,
        on_reset: Callable[[], None] | None = None,
        reset_text: str = "Reset",
        reset_tooltip: str = "Restore defaults for this section",
        body_margins: tuple[int, int, int, int] = (20, 16, 20, 20),
        header_action: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        if title is not None:
            header = QHBoxLayout()
            header.setContentsMargins(20, 16, 14, 0)
            header.setSpacing(12)
            titles = QVBoxLayout()
            titles.setContentsMargins(0, 0, 0, 0)
            titles.setSpacing(2)
            title_label = QLabel(title)
            title_label.setObjectName("cardTitle")
            title_label.setFont(theme.ui_font(14, 500))
            titles.addWidget(title_label)
            if description:
                desc_label = QLabel(description)
                desc_label.setObjectName("cardDescription")
                desc_label.setFont(theme.ui_font(12))
                desc_label.setWordWrap(True)
                titles.addWidget(desc_label)
            header.addLayout(titles, 1)
            if header_action is not None:
                header.addWidget(header_action, 0, Qt.AlignmentFlag.AlignVCenter)
            if on_reset is not None:
                reset_btn = make_button(reset_text, "ghostButton", "revert", theme.TEXT_MUTED)
                reset_btn.setToolTip(reset_tooltip)
                reset_btn.clicked.connect(on_reset)
                header.addWidget(reset_btn, 0, Qt.AlignmentFlag.AlignVCenter)
            outer.addLayout(header)

        self.body = QVBoxLayout()
        self.body.setContentsMargins(*body_margins)
        self.body.setSpacing(16)
        outer.addLayout(self.body)

    def add_row(self, widget: QWidget) -> None:
        self.body.addWidget(widget)

    def add_widget(self, widget: QWidget) -> None:
        self.body.addWidget(widget)


class InsetPanel(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("insetPanel")


# --------------------------------------------------------------------------- toast


class Toast(QFrame):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setVisible(False)
        self._parent = parent
        parent.installEventFilter(self)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 16, 0)
        layout.setSpacing(9)
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(16, 16)
        self.text_label = QLabel("")
        self.text_label.setFont(theme.ui_font(12, 500))
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label)

        self.setStyleSheet(
            f"Toast {{ background: #1b1b25; border: 1px solid {theme.BORDER_STRONG}; border-radius: 10px; }}"
        )
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 120))
        self.setGraphicsEffect(shadow)

        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0.0)
        self._fade = QVariantAnimation(self)
        self._fade.setDuration(160)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade.valueChanged.connect(self._on_fade)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._hide)

    def _on_fade(self, value: Any) -> None:
        self._opacity.setOpacity(float(value))

    def show_message(self, text: str, kind: str = "success", duration: int = 3200) -> None:
        # The drop shadow owns the widget's graphics effect, so the toast
        # appears directly and simply times out.
        color = theme.SUCCESS if kind == "success" else theme.DANGER if kind == "error" else theme.TEXT_SECONDARY
        icon_name = "check" if kind == "success" else "alert" if kind == "error" else "info"
        self.icon_label.setPixmap(icons.pixmap(icon_name, color, 16, 1.8))
        self.text_label.setText(text)
        self.text_label.setStyleSheet(f"color: {theme.TEXT};")
        self.adjustSize()
        self.reposition()
        self.show()
        self.raise_()
        self._timer.start(duration)

    def _hide(self) -> None:
        self.hide()

    def reposition(self) -> None:
        self.adjustSize()
        parent = self._parent
        x = max(16, (parent.width() - self.width()) // 2)
        y = max(16, parent.height() - self.height() - 24)
        self.move(x, y)

    def eventFilter(self, watched: Any, event: QEvent) -> bool:
        if watched is self._parent and event.type() == QEvent.Type.Resize and self.isVisible():
            self.reposition()
        return super().eventFilter(watched, event)
