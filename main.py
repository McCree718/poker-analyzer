import sys
from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    icon_path = Path(__file__).resolve().parent / "assets" / "icons" / "poker.ico"
    app.setWindowIcon(QIcon(str(icon_path)))
    window = MainWindow(QSettings("PokerAnalyzer", "PokerAnalyzer"))
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
