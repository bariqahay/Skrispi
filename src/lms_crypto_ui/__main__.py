"""Run the D10A desktop interface from a CPython Qt environment."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .controllers import MainController
from .views import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("LMS Crypto Research")
    window = MainWindow()
    window.controller = MainController(window)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
