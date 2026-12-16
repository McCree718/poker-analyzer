from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QLabel

from ui.hand_rankings import HandRankings
from ui.main_window import MainWindow


def test_window_starts_and_closes(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()

    assert window.isVisible()
    QTimer.singleShot(0, window.close)
    assert app.exec() == 0
    assert not window.isVisible()


def test_hand_rankings_are_visible_to_the_right_of_the_analysis(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    app.processEvents()
    try:
        guide = window.findChild(HandRankings)
        assert guide.isVisible()
        result = window.result_label.parentWidget()
        assert guide.x() > result.mapTo(guide.parentWidget(), result.rect().topRight()).x()
        names = [label.text() for label in guide.findChildren(QLabel, "rankingName")]
        assert names == [
            "皇家同花顺", "同花顺", "四条", "葫芦", "同花",
            "顺子", "三条", "两对", "一对", "高牌",
        ]
        descriptions = guide.findChildren(QLabel, "rankingDescription")[1:]
        assert len(descriptions) == len(names)
        assert all(label.text() for label in descriptions)
    finally:
        window.close()
