from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def test_switching_language_preserves_cards_and_reuses_completed_analysis(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    path = str(tmp_path / "settings.ini")
    settings = QSettings(path, QSettings.Format.IniFormat)
    window = MainWindow(settings)
    window.show()
    try:
        assert window.title.text() == "德州扑克分析器"
        for card in ("A♠", "K♠", "Q♣", "J♣", "10♥", "8♣", "7♣"):
            window.card_buttons[card].click()
        while window.analysis_steps is not None:
            window._advance_analysis()
        numbers = window.showdown_result
        selected = tuple(window.selected_cards)

        window.language_selector.setCurrentIndex(window.language_selector.findData("en"))
        app.processEvents()
        assert window.stage_label.text() == "Current stage · River"
        assert "Current hand: Straight" in window.result_label.text()
        assert "Flush" in window.threat_label.text()
        assert "Win " in window.probability_label.text()
        assert "1 random opponent" in window.probability_label.text()
        assert window.hand_rankings.hand_names["顺子"].text() == "Straight"
        assert window.hand_rankings.player_badges["顺子"].text() == "Your hand"
        assert window.card_slots[0].accessibleName() == "Hole card 1: A of spades (one of your best five cards)"
        assert tuple(window.selected_cards) == selected
        assert window.showdown_result is numbers
        assert not window.analysis_timer.isActive()

        settings.sync()
        reopened = MainWindow(QSettings(path, QSettings.Format.IniFormat))
        assert reopened.language_selector.currentData() == "en"
        assert reopened.progress_label.text() == "Preflop · Choose 2 more hole cards"
        reopened.close()

        window.language_selector.setCurrentIndex(window.language_selector.findData("zh-CN"))
        assert window.stage_label.text() == "当前阶段 · 河牌"
        assert "当前牌力：顺子" in window.result_label.text()
        assert "胜率 " in window.probability_label.text()
        assert window.showdown_result is numbers
    finally:
        window.close()
