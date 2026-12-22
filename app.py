#!/usr/bin/env python3
"""Hyprland Settings — launch the app."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

from hyprsettings import backend, theme
from hyprsettings.schema import PAGES
from hyprsettings.window import MainWindow, fallback_snapshot


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Configure Hyprland from a native Qt app")
    parser.add_argument(
        "--page",
        choices=[p.id for p in PAGES],
        default="appearance",
        help="page to open on launch",
    )
    parser.add_argument(
        "--screenshot",
        metavar="PATH",
        help="render the window to PATH and exit (useful with QT_QPA_PLATFORM=offscreen)",
    )
    parser.add_argument("--size", default="1200x800", help="initial window size, WIDTHxHEIGHT")
    return parser.parse_args(argv)


def build_palette() -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(theme.BG))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(theme.TEXT))
    palette.setColor(QPalette.ColorRole.Base, QColor(theme.INPUT))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(theme.SURFACE))
    palette.setColor(QPalette.ColorRole.Text, QColor(theme.TEXT))
    palette.setColor(QPalette.ColorRole.Button, QColor(theme.SURFACE))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(theme.TEXT))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(theme.ACCENT))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(theme.SURFACE_ALT))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(theme.TEXT))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(theme.TEXT_MUTED))
    return palette


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])

    QGuiApplication.setDesktopFileName("hyprland-settings")
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Hyprland Settings")
    app.setApplicationDisplayName("Hyprland Settings")
    app.setOrganizationName("hyprland-settings")
    app.setStyle("Fusion")
    app.setPalette(build_palette())
    app.setFont(theme.ui_font(13))
    app.setStyleSheet(theme.build_stylesheet())

    try:
        snapshot = backend.read_snapshot()
    except Exception as exc:  # noqa: BLE001 - show the problem inside the app
        snapshot = fallback_snapshot(str(exc))

    window = MainWindow(snapshot, start_page=args.page)
    try:
        width, height = (int(v) for v in args.size.lower().split("x", 1))
        if width >= 800 and height >= 600:
            window.resize(width, height)
    except (ValueError, TypeError):
        pass

    if args.screenshot:
        out = Path(args.screenshot).expanduser()

        def capture() -> None:
            pixmap = window.grab()
            out.parent.mkdir(parents=True, exist_ok=True)
            if pixmap.save(str(out)):
                print(f"saved {out} ({pixmap.width()}x{pixmap.height()})")
            else:
                print(f"failed to save {out}", file=sys.stderr)
            app.quit()

        window.show()
        QTimer.singleShot(650, capture)
    else:
        window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
