#!/usr/bin/env python3
"""BioFigure Studio — Fast native PyQt6 launcher."""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from biofigure_studio import __version__
from biofigure_studio.main_window import APP_STYLESHEET, MainWindow


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("BioFigure Studio")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("AlanChang-2002")
    app.setStyleSheet(APP_STYLESHEET)

    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    icon_path = base / "icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    win = MainWindow(icon_path=icon_path)
    win.show_fitted()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
