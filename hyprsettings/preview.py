"""Live, code-drawn previews: a mock desktop and an animation stage."""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QElapsedTimer, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from . import theme
from .state import AppState


def _rounded_path(rect: QRectF, radius: float) -> QPainterPath:
    path = QPainterPath()
    r = max(0.0, min(radius, rect.width() / 2, rect.height() / 2))
    path.addRoundedRect(rect, r, r)
    return path


class DesktopPreview(QWidget):
    """A mock desktop drawn from the pending values.

    It reacts to gaps, rounding, border, opacity, blur, shadow, dim and layout,
    so sliders have a visible consequence before Apply is pressed.
    """

    def __init__(self, state: AppState, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.state = state
        self.setMinimumHeight(250)
        self.setFixedHeight(250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.state.valueChanged.connect(lambda _key, _value: self.update())
        self.state.resetRequested.connect(self.update)

    # --------------------------------------------------------------- primitives

    def _draw_wallpaper(self, painter: QPainter, w: float, h: float) -> None:
        painter.fillRect(QRectF(0, 0, w, h), theme.qcolor("#0f0f17"))
        # Quiet geometric wallpaper: two rings and a diagonal seam in the desktop palette.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        ring_pen = QPen(theme.qcolor(theme.ACCENT, 0.10), max(18.0, h * 0.10))
        painter.setPen(ring_pen)
        cx, cy = w * 0.78, h * 0.34
        r = h * 0.68
        painter.drawEllipse(QRectF(cx - r, cy - r, 2 * r, 2 * r))
        painter.setPen(QPen(theme.qcolor(theme.ACCENT, 0.14), 1.5))
        r2 = h * 0.94
        painter.drawEllipse(QRectF(cx - r2, cy - r2, 2 * r2, 2 * r2))
        painter.setPen(QPen(QColor(255, 255, 255, 9), 1.0))
        for i in range(-2, 8):
            x = i * w * 0.14
            painter.drawLine(int(x), int(h), int(x + h * 0.7), 0)

    def _window_fill(self, active: bool, values: dict[str, Any]) -> QColor:
        base = QColor("#1d1d2a" if active else "#181822")
        if not active and values.get("decoration.dim_inactive"):
            strength = float(values.get("decoration.dim_strength", 0.5)) * 0.72
            base = QColor(
                int(base.red() * (1 - strength)),
                int(base.green() * (1 - strength)),
                int(base.blue() * (1 - strength)),
            )
        opacity = float(
            values.get("decoration.active_opacity" if active else "decoration.inactive_opacity", 1.0)
        )
        if values.get("decoration.blur.enabled"):
            blur_size = float(values.get("decoration.blur.size", 8))
            glass = 0.78 + min(0.12, blur_size * 0.008)
            opacity *= glass
        else:
            opacity *= 0.97
        base.setAlphaF(max(0.05, min(1.0, opacity)))
        return base

    def _draw_shadow(self, painter: QPainter, rect: QRectF, radius: float,
                     values: dict[str, Any]) -> None:
        if not values.get("decoration.shadow.enabled"):
            return
        spread = float(values.get("decoration.shadow.range", 4)) * 0.28 * float(
            values.get("decoration.shadow.scale", 1.0)
        )
        spread = max(0.0, min(18.0, spread))
        if spread < 0.5:
            return
        offset_y = 2.0 + spread * 0.35
        painter.setPen(Qt.PenStyle.NoPen)
        for layer in range(4, 0, -1):
            grow = spread * layer / 4.0
            alpha = int(26 - layer * 4)
            painter.setBrush(QColor(0, 0, 0, max(4, alpha)))
            r = QRectF(
                rect.x() - grow,
                rect.y() - grow + offset_y,
                rect.width() + 2 * grow,
                rect.height() + 2 * grow,
            )
            painter.drawRoundedRect(r, radius + grow, radius + grow)

    def _draw_window(self, painter: QPainter, rect: QRectF, radius: float, active: bool,
                     title: str, kind: str, values: dict[str, Any]) -> None:
        fill = self._window_fill(active, values)
        border = float(values.get("general.border_size", 0))

        self._draw_shadow(painter, rect, radius, values)

        path = _rounded_path(rect, radius)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        painter.drawPath(path)

        # Hairline so a dark window still separates from the wallpaper.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 20), 1.0))
        painter.drawPath(path)

        if active and border > 0:
            b = max(1.0, min(7.0, border * 0.85))
            inner = rect.adjusted(b / 2, b / 2, -b / 2, -b / 2)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(theme.qcolor(theme.ACCENT), b))
            painter.drawPath(_rounded_path(inner, max(1.0, radius - b / 2)))

        # Content clipped to the window shape.
        painter.save()
        painter.setClipPath(path)

        title_h = 26.0 if rect.height() >= 80 else 20.0
        bar_rect = QRectF(rect.x(), rect.y(), rect.width(), title_h)
        painter.fillRect(bar_rect, QColor(255, 255, 255, 8))
        painter.setPen(QPen(QColor(255, 255, 255, 10), 1.0))
        painter.drawLine(int(rect.x()), int(rect.y() + title_h), int(rect.right()), int(rect.y() + title_h))

        dot_y = rect.y() + title_h / 2
        dot_colors = [theme.qcolor(theme.ACCENT if active else "#54546a"), theme.qcolor("#454559"), theme.qcolor("#454559")]
        for i, color in enumerate(dot_colors):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(QRectF(rect.x() + 10 + i * 9, dot_y - 2.4, 4.8, 4.8))

        title_font = theme.mono_font(9)
        painter.setFont(title_font)
        painter.setPen(QColor("#9a9ab2"))
        title_x = rect.x() + 42
        title_w = max(10.0, rect.width() - 52)
        elided = painter.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, int(title_w))
        painter.drawText(QRectF(title_x, rect.y(), title_w, title_h), Qt.AlignmentFlag.AlignVCenter, elided)

        content = QRectF(
            rect.x() + 10,
            rect.y() + title_h + 9,
            max(4.0, rect.width() - 20),
            max(4.0, rect.height() - title_h - 18),
        )
        if content.width() >= 70 and content.height() >= 28:
            self._draw_content(painter, content, kind, active)
        painter.restore()

    def _draw_content(self, painter: QPainter, area: QRectF, kind: str, active: bool) -> None:
        if kind == "terminal":
            font = theme.mono_font(9)
            painter.setFont(font)
            lines = [
                ("$ hyprctl reload", "#8f8fa8"),
                ("config loaded", theme.SUCCESS),
                ("$ gaps_in = 4", "#8f8fa8"),
                ("$ rounding = 12", "#8f8fa8"),
            ]
            line_h = 15.0
            max_lines = max(1, int(area.height() // line_h))
            for i, (text, color) in enumerate(lines[:max_lines]):
                painter.setPen(QColor(color))
                painter.drawText(
                    QRectF(area.x(), area.y() + i * line_h, area.width(), line_h),
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                    text,
                )
            if max_lines > len(lines):
                # Blinking-block cursor stand-in.
                y = area.y() + len(lines) * line_h + 3
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(theme.qcolor(theme.ACCENT))
                painter.drawRoundedRect(QRectF(area.x(), y, 6, 10), 1.5, 1.5)
            return

        if kind == "settings":
            # Miniature of this app: sidebar, page title, cards.
            side_w = min(48.0, area.width() * 0.24)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 9))
            painter.drawRoundedRect(QRectF(area.x(), area.y(), side_w, area.height()), 5, 5)
            for i in range(4):
                row_y = area.y() + 8 + i * 13
                color = theme.qcolor(theme.ACCENT, 0.85) if i == 1 else QColor(255, 255, 255, 26)
                painter.setBrush(color)
                painter.drawRoundedRect(QRectF(area.x() + 6, row_y, side_w - 12, 5), 2.5, 2.5)

            x = area.x() + side_w + 10
            w = area.width() - side_w - 10
            if w < 24:
                return
            painter.setBrush(QColor(255, 255, 255, 34))
            painter.drawRoundedRect(QRectF(x, area.y() + 2, min(w * 0.48, 80), 7), 3.5, 3.5)
            painter.setBrush(QColor(255, 255, 255, 16))
            painter.drawRoundedRect(QRectF(x, area.y() + 14, min(w * 0.68, 120), 4), 2, 2)

            card_y = area.y() + 28
            card_h = max(20.0, area.height() - 28)
            if card_h < 20:
                return
            painter.setBrush(QColor(255, 255, 255, 10))
            painter.setPen(QPen(QColor(255, 255, 255, 16), 1.0))
            painter.drawRoundedRect(QRectF(x, card_y, w, card_h), 5, 5)
            painter.setPen(Qt.PenStyle.NoPen)
            # A preview strip and three slider rows.
            preview_h = min(22.0, card_h * 0.36)
            painter.setBrush(QColor(255, 255, 255, 12))
            painter.drawRoundedRect(QRectF(x + 7, card_y + 7, w - 14, preview_h), 3, 3)
            painter.setBrush(theme.qcolor(theme.ACCENT, 0.7))
            painter.drawRoundedRect(QRectF(x + 11, card_y + 11, max(8.0, (w - 22) * 0.38), max(4.0, preview_h - 8)), 2, 2)
            row_y = card_y + 7 + preview_h + 8
            while row_y + 5 < card_y + card_h - 4:
                painter.setBrush(QColor(255, 255, 255, 26))
                painter.drawRoundedRect(QRectF(x + 7, row_y, min(46.0, w * 0.32), 4), 2, 2)
                painter.setBrush(QColor(255, 255, 255, 16))
                painter.drawRoundedRect(QRectF(x + w - 48, row_y + 1, 40, 3), 1.5, 1.5)
                row_y += 10
            return

        # music player
        art = min(area.height(), area.width() * 0.38, 64.0)
        art_rect = QRectF(area.x(), area.y(), art, art)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.qcolor(theme.ACCENT, 0.30))
        painter.drawRoundedRect(art_rect, 8, 8)
        painter.setBrush(theme.qcolor(theme.ACCENT, 0.85))
        painter.drawEllipse(QRectF(art_rect.center().x() - art * 0.14, art_rect.center().y() - art * 0.14, art * 0.28, art * 0.28))
        x = art_rect.right() + 12
        w = area.right() - x
        if w < 30:
            return
        painter.setBrush(QColor(255, 255, 255, 46))
        painter.drawRoundedRect(QRectF(x, area.y() + 6, min(w * 0.72, 90), 6), 3, 3)
        painter.setBrush(QColor(255, 255, 255, 22))
        painter.drawRoundedRect(QRectF(x, area.y() + 18, min(w * 0.48, 62), 4), 2, 2)
        # progress bar
        bar_y = area.y() + min(art - 8, 46)
        if bar_y > area.y() + 26:
            painter.setBrush(QColor(255, 255, 255, 16))
            painter.drawRoundedRect(QRectF(x, bar_y, w, 3), 1.5, 1.5)
            painter.setBrush(theme.qcolor(theme.ACCENT))
            painter.drawRoundedRect(QRectF(x, bar_y, w * 0.42, 3), 1.5, 1.5)
            # transport ticks
            cy = bar_y + 13
            for i, dx in enumerate((-16, 0, 16)):
                if x + w / 2 + dx - 3 < area.right() and cy + 3 < area.bottom():
                    painter.setBrush(theme.qcolor(theme.TEXT if i == 1 else theme.TEXT_MUTED, 0.9 if i == 1 else 0.5))
                    painter.drawEllipse(QRectF(x + w / 2 + dx - 3, cy - 3, 6, 6))

    # -------------------------------------------------------------------- paint

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        stage = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
        clip = _rounded_path(stage, 10)
        painter.setClipPath(clip)

        self._draw_wallpaper(painter, w, h)

        values = self.state.preview_values()
        gaps_out = float(values.get("general.gaps_out", 6))
        gaps_in = float(values.get("general.gaps_in", 4))
        rounding = float(values.get("decoration.rounding", 12)) * 0.58
        layout = str(values.get("general.layout", "dwindle"))

        outer_margin = min(h * 0.14, 10.0 + gaps_out * 0.34)
        gap = min(14.0, gaps_in * 0.45)
        avail = QRectF(
            outer_margin,
            outer_margin,
            max(20.0, w - 2 * outer_margin),
            max(20.0, h - 2 * outer_margin),
        )
        content_w = max(20.0, avail.width() - gap)
        master = layout == "master"
        left_w = content_w * (0.58 if master else 0.42)
        left = QRectF(avail.x(), avail.y(), left_w, avail.height())
        right_x = avail.x() + left_w + gap
        right_w = max(10.0, avail.width() - left_w - gap)
        top_h = (avail.height() - gap) * 0.57
        right_top = QRectF(right_x, avail.y(), right_w, max(10.0, top_h))
        right_bottom = QRectF(right_x, avail.y() + top_h + gap, right_w, max(10.0, avail.height() - top_h - gap))

        left_active = master
        self._draw_window(painter, left, rounding, left_active, "kitty — fish", "terminal", values)
        self._draw_window(painter, right_top, rounding, not left_active, "Hyprland Settings", "settings", values)
        self._draw_window(painter, right_bottom, rounding, False, "now playing — serpantinum", "music", values)

        # Hairline around the stage.
        painter.setClipping(False)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(theme.qcolor(theme.BORDER_SOLID), 1.0))
        painter.drawPath(clip)
        painter.end()


class MotionPreview(QWidget):
    """Replays the Windows animation leaf so timing changes are visible."""

    def __init__(self, state: AppState, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.state = state
        self.setFixedHeight(132)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._progress = 1.0
        self._playing = False
        self._elapsed = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.state.animationChanged.connect(self._on_animation_changed)
        self.state.valueChanged.connect(self._on_value_changed)
        self.state.resetRequested.connect(self._on_reset)

    def _windows(self) -> dict[str, Any]:
        return self.state.animation("windows")

    def _duration(self) -> int:
        speed = float(self._windows().get("speed", 5.0))
        return int(max(90, min(1300, speed * 85)))

    def _on_animation_changed(self, leaf: str, prop: str, value: Any) -> None:
        if leaf == "windows" and prop in ("speed", "style", "bezier", "enabled"):
            self.play()

    def _on_value_changed(self, key: str, value: Any) -> None:
        if key == "animations.enabled":
            self.play()

    def _on_reset(self) -> None:
        self.update()

    def play(self) -> None:
        if not bool(self.state.value("animations.enabled")):
            self._playing = False
            self._timer.stop()
            self._progress = 1.0
            self.update()
            return
        self._playing = True
        self._progress = 0.0
        self._elapsed.restart()
        self._timer.start()
        self.update()

    def _tick(self) -> None:
        duration = self._duration()
        if self._elapsed.elapsed() >= duration:
            self._timer.stop()
            self._playing = False
            self._progress = 1.0
            self.update()
            return
        self._progress = max(0.0, min(1.0, self._elapsed.elapsed() / duration))
        self.update()

    @staticmethod
    def _ease(t: float, bezier: str) -> float:
        t = max(0.0, min(1.0, t))
        if bezier == "default":
            return 1.0 - (1.0 - t) ** 3
        # myBezier in the user's config is a fast ease-out with a small overshoot.
        c1 = 1.35
        c3 = c1 + 1.0
        u = t - 1.0
        return 1.0 + c3 * u * u * u + c1 * u * u

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        stage = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
        clip = _rounded_path(stage, 10)
        painter.setClipPath(clip)
        painter.fillRect(stage, theme.qcolor("#0f0f17"))

        # Faint guide grid so motion has a reference.
        painter.setPen(QPen(QColor(255, 255, 255, 7), 1.0))
        for i in range(1, 8):
            x = w * i / 8.0
            painter.drawLine(int(x), 0, int(x), int(h))
        painter.setPen(QPen(QColor(255, 255, 255, 9), 1.0))
        painter.drawLine(0, int(h / 2), int(w), int(h / 2))

        leaf = self._windows()
        animations_on = bool(self.state.value("animations.enabled"))
        enabled = bool(leaf.get("enabled", True)) and animations_on
        style = str(leaf.get("style", "popin 80%") or "popin 80%")
        bezier = str(leaf.get("bezier", "default") or "default")
        speed = float(leaf.get("speed", 5.0))

        # Meta strip
        painter.setFont(theme.mono_font(10))
        painter.setPen(theme.qcolor(theme.TEXT_MUTED))
        meta = f"windows  ·  {style}  ·  {bezier}  ·  {speed:g}"
        if not animations_on:
            meta = "animations are off  ·  enable them in Master"
        painter.drawText(QRectF(14, 9, w - 28, 16), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, meta)
        painter.setFont(theme.ui_font(11))
        painter.setPen(theme.qcolor(theme.TEXT_FAINT))
        painter.drawText(QRectF(14, 9, w - 28, 16), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                         "final position")

        # Target ghost
        cw, ch = 176.0, 88.0
        cx, cy = w / 2.0, h / 2.0 + 8.0
        final_rect = QRectF(cx - cw / 2, cy - ch / 2, cw, ch)
        ghost_pen = QPen(QColor(255, 255, 255, 26), 1.0, Qt.PenStyle.DashLine)
        painter.setPen(ghost_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(final_rect, 11, 11)

        # Animated window
        t = 1.0 if (not self._playing or not enabled) else self._progress
        eased = self._ease(t, bezier)
        style_name = style.split()[0] if style else "popin"
        percent = 80.0
        if style_name == "popin":
            parts = style.split()
            if len(parts) > 1:
                try:
                    percent = float(parts[1].rstrip("%"))
                except ValueError:
                    percent = 80.0
            start_scale = max(0.2, min(1.0, percent / 100.0))
            scale = start_scale + (1.0 - start_scale) * eased
            dx, dy, opacity = 0.0, 0.0, max(0.0, min(1.0, t * 1.4))
        elif style_name in ("slide", "slidefade"):
            slide_dir = style.split()[1] if len(style.split()) > 1 else "left"
            offset = (1.0 - eased) * 96.0
            dx = offset if slide_dir in ("left", "l") else -offset if slide_dir in ("right", "r") else 0.0
            dy = offset if slide_dir in ("top", "up", "u") else -offset if slide_dir in ("bottom", "down", "d") else 0.0
            scale = 1.0
            opacity = max(0.0, min(1.0, t * 1.5)) if style_name == "slidefade" else 1.0
        else:
            scale = 1.0
            dx = dy = 0.0
            opacity = max(0.0, min(1.0, eased))

        painter.save()
        painter.setOpacity(max(0.0, min(1.0, opacity)))
        painter.translate(cx + dx, cy + dy)
        painter.scale(scale, scale)
        painter.translate(-cx, -cy)
        win = final_rect
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.qcolor("#1e1e2b"))
        painter.drawRoundedRect(win, 11, 11)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(theme.qcolor(theme.ACCENT), 2.0))
        painter.drawRoundedRect(win.adjusted(1, 1, -1, -1), 10, 10)
        # title bar
        painter.setPen(QPen(QColor(255, 255, 255, 16), 1.0))
        painter.drawLine(int(win.left() + 1), int(win.top() + 24), int(win.right() - 1), int(win.top() + 24))
        for i, col in enumerate((theme.qcolor(theme.ACCENT), theme.qcolor("#4a4a60"), theme.qcolor("#4a4a60"))):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(col)
            painter.drawEllipse(QRectF(win.left() + 12 + i * 9, win.top() + 10.5, 5, 5))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 30))
        painter.drawRoundedRect(QRectF(win.left() + 14, win.top() + 38, win.width() * 0.46, 7), 3.5, 3.5)
        painter.setBrush(QColor(255, 255, 255, 16))
        painter.drawRoundedRect(QRectF(win.left() + 14, win.top() + 53, win.width() * 0.66, 5), 2.5, 2.5)
        painter.setBrush(theme.qcolor(theme.ACCENT, 0.7))
        painter.drawRoundedRect(QRectF(win.left() + 14, win.top() + 67, win.width() * 0.28, 5), 2.5, 2.5)
        painter.restore()

        painter.setClipping(False)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(theme.qcolor(theme.BORDER_SOLID), 1.0))
        painter.drawPath(clip)
        painter.end()
