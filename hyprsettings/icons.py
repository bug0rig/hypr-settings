"""Small line-icon set rendered from inline SVG, one stroke weight throughout."""

from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from . import theme

_PATHS: dict[str, str] = {
    "appearance": (
        '<path d="M4 6h8"/><circle cx="15" cy="6" r="2.2"/>'
        '<path d="M18 6h2"/><path d="M4 12h2"/><circle cx="9" cy="12" r="2.2"/>'
        '<path d="M12 12h8"/><path d="M4 18h8"/><circle cx="15" cy="18" r="2.2"/>'
        '<path d="M18 18h2"/>'
    ),
    "layout": (
        '<rect x="3" y="3" width="18" height="18" rx="2.5"/>'
        '<path d="M3 9h18"/><path d="M9 21V9"/>'
    ),
    "keyboard": (
        '<rect x="2" y="5" width="20" height="14" rx="2.5"/>'
        '<path d="M6 9h.01"/><path d="M10 9h.01"/><path d="M14 9h.01"/>'
        '<path d="M18 9h.01"/><path d="M6 13h.01"/><path d="M18 13h.01"/>'
        '<path d="M8 16h8"/>'
    ),
    "motion": '<path d="M22 12h-4l-3 8.5L9 3.5 6 12H2"/>',
    "monitor": (
        '<rect x="2" y="3" width="20" height="14" rx="2.5"/>'
        '<path d="M8 21h8"/><path d="M12 17v4"/>'
    ),
    "command": '<path d="M4 17l6-5-6-5"/><path d="M12 19h8"/>',
    "file": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<path d="M14 2v6h6"/><path d="M8 13h8"/><path d="M8 17h5"/>'
    ),
    "revert": (
        '<path d="M3 12a9 9 0 1 0 2.6-6.3L3 8"/><path d="M3 3v5h5"/>'
    ),
    "check": '<path d="M20 6L9 17l-5-5"/>',
    "alert": (
        '<path d="M12 9v4"/><path d="M12 17h.01"/>'
        '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>'
    ),
    "x": '<path d="M18 6L6 18"/><path d="M6 6l12 12"/>',
    "minimize": '<path d="M5 12h14"/>',
    "maximize": '<rect x="5" y="5" width="14" height="14" rx="1.5"/>',
    "restore": (
        '<rect x="4" y="8" width="12" height="12" rx="1.5"/>'
        '<path d="M8 8V6a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2"/>'
    ),
    "chevron": '<path d="M6 9l6 6 6-6"/>',
    "external": (
        '<path d="M15 3h6v6"/><path d="M10 14L21 3"/>'
        '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>'
    ),
    "refresh": (
        '<path d="M21 12a9 9 0 0 1-15 6.7L3 16"/><path d="M3 21v-5h5"/>'
        '<path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M21 3v5h-5"/>'
    ),
    "search": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/>',
    "play": '<path d="M7 4.5l12 7.5-12 7.5z"/>',
    "folder": (
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'
    ),
    "copy": (
        '<rect x="9" y="9" width="12" height="12" rx="2"/>'
        '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>'
    ),
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
    "window": (
        '<rect x="3" y="4" width="18" height="16" rx="2.5"/>'
        '<path d="M3 9h18"/><path d="M7 6.5h.01"/><path d="M10 6.5h.01"/>'
    ),
}


@lru_cache(maxsize=256)
def pixmap(name: str, color: str = theme.TEXT_SECONDARY, size: int = 18, stroke: float = 1.6) -> QPixmap:
    paths = _PATHS.get(name, _PATHS["info"])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
        f'stroke-linejoin="round">{paths}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    ratio = 2.0
    pm = QPixmap(int(size * ratio), int(size * ratio))
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, size * ratio, size * ratio))
    painter.end()
    pm.setDevicePixelRatio(ratio)
    return pm


def icon(name: str, color: str = theme.TEXT_SECONDARY, size: int = 18, stroke: float = 1.6) -> QIcon:
    return QIcon(pixmap(name, color, size, stroke))
