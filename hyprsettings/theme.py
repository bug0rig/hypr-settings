"""Design tokens for Hyprland Settings.

One quiet graphite ramp, three text roles, one crimson accent taken from the
serpantinum desktop. Surfaces carry no gradients; color lives in selection,
the live desktop preview and the motion stage.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase

# Surfaces
BG = "#0b0b0f"
SIDEBAR = "#0e0e13"
SURFACE = "#14141b"
SURFACE_ALT = "#181821"
SURFACE_HOVER = "#1c1c27"
INPUT = "#101017"
BORDER = "rgba(255, 255, 255, 0.07)"
BORDER_SOLID = "#24242f"
BORDER_STRONG = "#2d2d3b"

# Text
TEXT = "#f3f3f7"
TEXT_SECONDARY = "#b9b9c9"
TEXT_MUTED = "#7c7c91"
TEXT_FAINT = "#5b5b6e"

# Accent and semantics
ACCENT = "#ff2e5b"
ACCENT_HOVER = "#ff4a70"
ACCENT_PRESSED = "#e6214d"
ACCENT_SOFT = "rgba(255, 46, 91, 0.13)"
ACCENT_BORDER = "rgba(255, 46, 91, 0.45)"
SUCCESS = "#62d08e"
SUCCESS_SOFT = "rgba(98, 208, 142, 0.13)"
DANGER = "#ff5d6c"
DANGER_SOFT = "rgba(255, 93, 108, 0.12)"
WARNING = "#e9b45f"

UI_FONT = "Noto Sans"
MONO_FONT = "JetBrains Mono"

RADIUS_CARD = 14
RADIUS_CONTROL = 8


def qcolor(hex_or_rgba: str, alpha: float | None = None) -> QColor:
    c = QColor(hex_or_rgba)
    if alpha is not None:
        c.setAlphaF(alpha)
    return c


def ui_font(size: int = 13, weight: int = 400, family: str = UI_FONT) -> QFont:
    font = QFont(family)
    font.setPixelSize(size)
    font.setWeight(QFont.Weight(weight))
    # Keep metrics stable when a family is missing.
    if family not in QFontDatabase.families():
        font = QFont("Noto Sans" if family != MONO_FONT else "DejaVu Sans Mono")
        font.setPixelSize(size)
        font.setWeight(QFont.Weight(weight))
    return font


def mono_font(size: int = 12, weight: int = 400) -> QFont:
    font = QFont(MONO_FONT)
    font.setPixelSize(size)
    font.setWeight(QFont.Weight(weight))
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


def build_stylesheet() -> str:
    return f"""
    * {{
        font-family: "{UI_FONT}";
        outline: none;
    }}

    QWidget {{
        color: {TEXT};
        font-size: 13px;
    }}

    QWidget#root, QWidget#mainArea, QWidget#pageInner, QWidget#scrollContent {{
        background: {BG};
    }}

    QWidget#sidebar {{
        background: {SIDEBAR};
        border-right: 1px solid {BORDER};
    }}

    QWidget#titleBar {{
        background: {BG};
        border-bottom: 1px solid {BORDER};
    }}

    QLabel#brandTitle {{
        color: {TEXT};
        font-size: 13px;
        font-weight: 500;
    }}

    QLabel#brandMuted {{
        color: {TEXT_MUTED};
        font-size: 13px;
    }}

    QLabel#pageTitle {{
        color: {TEXT};
        font-size: 24px;
        font-weight: 500;
    }}

    QLabel#pageSubtitle {{
        color: {TEXT_MUTED};
        font-size: 13px;
    }}

    QLabel#dirtyLabel {{
        color: {TEXT_SECONDARY};
        font-size: 12px;
    }}

    QLabel#cardTitle {{
        color: {TEXT};
        font-size: 14px;
        font-weight: 500;
    }}

    QLabel#cardDescription {{
        color: {TEXT_MUTED};
        font-size: 12px;
    }}

    QLabel#rowLabel {{
        color: {TEXT};
        font-size: 13px;
    }}

    QLabel#rowDescription {{
        color: {TEXT_MUTED};
        font-size: 12px;
    }}

    QLabel#sectionHint {{
        color: {TEXT_FAINT};
        font-size: 11px;
    }}

    QLabel#valuePill {{
        color: {TEXT_SECONDARY};
        background: {INPUT};
        border: 1px solid {BORDER};
        border-radius: 6px;
        padding: 3px 7px;
        font-family: "{MONO_FONT}";
        font-size: 11px;
    }}

    QLabel#metaMono {{
        color: {TEXT_MUTED};
        font-family: "{MONO_FONT}";
        font-size: 11px;
    }}

    QLabel#bodyMuted {{
        color: {TEXT_MUTED};
        font-size: 12px;
    }}

    QFrame#card {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: {RADIUS_CARD}px;
    }}

    QFrame#insetPanel {{
        background: {SURFACE_ALT};
        border: 1px solid {BORDER};
        border-radius: 10px;
    }}

    QFrame#hairline {{
        background: rgba(255, 255, 255, 0.055);
        border: none;
        min-height: 1px;
        max-height: 1px;
    }}

    QFrame#bindRow {{
        background: transparent;
        border: none;
        border-radius: 6px;
    }}
    QFrame#bindRow:hover {{
        background: rgba(255, 255, 255, 0.028);
    }}

    QFrame#sidebarStatus {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 10px;
    }}
    QFrame#sidebarStatus:hover {{
        background: {SURFACE_ALT};
        border-color: {BORDER_STRONG};
    }}

    QLabel#statusText {{
        color: {TEXT_SECONDARY};
        font-size: 12px;
    }}
    QLabel#statusVersion {{
        color: {TEXT_MUTED};
        font-family: "{MONO_FONT}";
        font-size: 10px;
    }}

    QPushButton#primaryButton {{
        background: {TEXT};
        color: {BG};
        border: none;
        border-radius: {RADIUS_CONTROL}px;
        padding: 0 16px;
        min-height: 34px;
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton#primaryButton:hover {{
        background: #ffffff;
    }}
    QPushButton#primaryButton:pressed {{
        background: #dedee8;
    }}
    QPushButton#primaryButton:disabled {{
        background: #20202a;
        color: {TEXT_FAINT};
    }}

    QPushButton#secondaryButton {{
        background: {SURFACE};
        color: {TEXT_SECONDARY};
        border: 1px solid {BORDER_STRONG};
        border-radius: {RADIUS_CONTROL}px;
        padding: 0 14px;
        min-height: 34px;
        font-size: 13px;
    }}
    QPushButton#secondaryButton:hover {{
        background: {SURFACE_HOVER};
        color: {TEXT};
    }}
    QPushButton#secondaryButton:pressed {{
        background: #232330;
    }}
    QPushButton#secondaryButton:disabled {{
        color: {TEXT_FAINT};
        border-color: {BORDER};
        background: transparent;
    }}

    QPushButton#ghostButton {{
        background: transparent;
        color: {TEXT_SECONDARY};
        border: 1px solid transparent;
        border-radius: {RADIUS_CONTROL}px;
        padding: 0 12px;
        min-height: 32px;
        font-size: 12px;
    }}
    QPushButton#ghostButton:hover {{
        background: {SURFACE_ALT};
        color: {TEXT};
    }}
    QPushButton#ghostButton:pressed {{
        background: {SURFACE_HOVER};
    }}
    QPushButton#ghostButton:disabled {{
        color: {TEXT_FAINT};
    }}

    QPushButton#dangerButton {{
        background: transparent;
        color: {DANGER};
        border: 1px solid rgba(255, 93, 108, 0.32);
        border-radius: {RADIUS_CONTROL}px;
        padding: 0 14px;
        min-height: 34px;
        font-size: 13px;
    }}
    QPushButton#dangerButton:hover {{
        background: {DANGER_SOFT};
        border-color: rgba(255, 93, 108, 0.55);
    }}

    QPushButton#windowButton {{
        background: transparent;
        border: none;
        border-radius: 6px;
        min-width: 32px;
        max-width: 32px;
        min-height: 28px;
        max-height: 28px;
    }}
    QPushButton#windowButton:hover {{
        background: {SURFACE_HOVER};
    }}
    QPushButton#windowCloseButton {{
        background: transparent;
        border: none;
        border-radius: 6px;
        min-width: 32px;
        max-width: 32px;
        min-height: 28px;
        max-height: 28px;
    }}
    QPushButton#windowCloseButton:hover {{
        background: #c8283f;
    }}

    QLineEdit {{
        background: {INPUT};
        color: {TEXT};
        border: 1px solid {BORDER_SOLID};
        border-radius: {RADIUS_CONTROL}px;
        padding: 0 11px;
        min-height: 34px;
        max-height: 34px;
        selection-background-color: {ACCENT};
        selection-color: #ffffff;
        font-size: 13px;
    }}
    QLineEdit:hover {{
        border-color: {BORDER_STRONG};
    }}
    QLineEdit:focus {{
        border-color: {ACCENT};
    }}
    QLineEdit:disabled {{
        color: {TEXT_FAINT};
    }}

    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 4px 2px 4px 0;
    }}
    QScrollBar::handle:vertical {{
        background: #2b2b3a;
        border-radius: 3px;
        min-height: 32px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: #3a3a4d;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}

    QMenu {{
        background: {SURFACE_ALT};
        border: 1px solid {BORDER_STRONG};
        border-radius: 10px;
        padding: 6px;
    }}
    QMenu::item {{
        color: {TEXT_SECONDARY};
        padding: 7px 26px 7px 10px;
        border-radius: 6px;
        font-size: 12px;
    }}
    QMenu::item:selected {{
        background: {SURFACE_HOVER};
        color: {TEXT};
    }}
    QMenu::item:disabled {{
        color: {TEXT_FAINT};
    }}
    QMenu::icon {{
        padding-left: 8px;
    }}

    QToolTip {{
        background: {SURFACE_ALT};
        color: {TEXT};
        border: 1px solid {BORDER_STRONG};
        padding: 5px 8px;
        font-size: 12px;
    }}
    """
