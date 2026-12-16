from PySide6.QtWidgets import QApplication

import ui.main_window as main_window
from core.probability import analyze_showdown
from ui.main_window import MainWindow


def test_best_five_card_outlines_follow_flop_turn_river_and_undo(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()

    def highlighted_cards():
        return {slot.card for slot in window.card_slots if slot.highlighted}

    try:
        flop = {"A♠", "K♠", "Q♠", "J♠", "10♥"}
        for card in ("A♠", "K♠", "Q♠", "J♠"):
            window.card_buttons[card].click()
        assert not highlighted_cards()
        assert not window.best_cards_key.isVisible()

        window.card_buttons["10♥"].click()
        assert highlighted_cards() == flop
        assert window.best_cards_key.isVisible()
        assert window.card_slots[0].grab().toImage().pixelColor(37, 1).name() == "#e9b644"

        window.card_buttons["2♠"].click()
        turn = flop - {"10♥"} | {"2♠"}
        assert highlighted_cards() == turn
        assert window.card_slots[4].card == "10♥"
        assert not window.card_slots[4].highlighted
        assert window.card_slots[4].grab().toImage().pixelColor(37, 1).name() != "#e9b644"

        window.card_buttons["10♠"].click()
        assert highlighted_cards() == flop - {"10♥"} | {"10♠"}
        assert window.card_slots[5].card == "2♠"
        assert not window.card_slots[5].highlighted
        window.undo_button.click()
        assert highlighted_cards() == turn
        window.reset_button.click()
        assert not highlighted_cards()
        assert not window.best_cards_key.isVisible()
    finally:
        window.close()


def test_rankings_highlight_current_hand_and_keep_opponent_percentage(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    try:
        rankings = window.hand_rankings
        for card in ("A♠", "K♠", "Q♠", "J♠"):
            window.card_buttons[card].click()
        assert not any(badge.isVisible() for badge in rankings.player_badges.values())

        window.card_buttons["10♥"].click()
        assert rankings.player_badges["顺子"].isVisible()
        assert rankings.ranking_rows["顺子"].styleSheet()
        assert rankings.probability_labels["顺子"].text() == "3.42%"

        window.card_buttons["10♠"].click()
        assert rankings.player_badges["皇家同花顺"].isVisible()
        assert not rankings.player_badges["顺子"].isVisible()
        assert not rankings.ranking_rows["顺子"].styleSheet()
        assert rankings.probability_labels["皇家同花顺"].text() == "0.00%"

        window.undo_button.click()
        assert rankings.player_badges["顺子"].isVisible()
        assert not rankings.player_badges["皇家同花顺"].isVisible()
        window.reset_button.click()
        assert not any(badge.isVisible() for badge in rankings.player_badges.values())
    finally:
        window.close()


def test_showdown_uses_selected_opponents_at_every_stage(monkeypatch):
    def small_simulation(hole_cards, board, *, opponents):
        return analyze_showdown(hole_cards, board, opponents=opponents, samples=100)

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr(main_window, "analyze_showdown", small_simulation)
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    try:
        window.analysis_timer.setInterval(0)
        opponents = window.hand_rankings.opponent_count
        opponents.setValue(3)
        for cards in [
            ("2♣", "3♦"),
            ("A♠", "K♠", "Q♠"),
            ("J♠",),
            ("10♠",),
        ]:
            for card in cards:
                window.card_buttons[card].click()
            for _ in range(10):
                app.processEvents()
                if not window.analysis_timer.isActive():
                    break
            summary = window.probability_label.text()
            assert "3 位随机对手 · 模拟估算 100 次" in summary
            assert all(text in summary for text in ("胜率", "平局率", "败率"))

        assert "平局率 100.00%" in summary
        opponents.setValue(5)
        assert "正在计算对阵 5 位随机对手" in window.probability_label.text()
        opponents.setValue(1)
        for _ in range(10):
            app.processEvents()
            if not window.analysis_timer.isActive():
                break
        assert "1 位随机对手 · 精确枚举 990 种情形" in window.probability_label.text()

        window.reset_button.click()
        assert not window.analysis_timer.isActive()
        assert not window.probability_label.isVisible()
    finally:
        window.close()


def test_rankings_recalculate_for_selected_opponents_and_cancel_outdated_results(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    try:
        rankings = window.hand_rankings
        rankings.probability_timer.setInterval(0)
        rankings.opponent_count.setValue(3)
        for card in ("Q♥", "J♥", "2♠", "2♥"):
            window.card_buttons[card].click()
        assert rankings.probability_labels["四条"].text() == "—"
        assert not rankings.probability_timer.isActive()

        window.card_buttons["2♦"].click()
        for _ in range(40):
            app.processEvents()
            if not rankings.probability_timer.isActive():
                break
        assert not rankings.probability_timer.isActive()
        assert "3 位随机对手 · 模拟 50,000 次" in rankings.probability_note.text()
        assert "当前至少一位对手拥有该牌型" in rankings.probability_note.text()
        assert 11 < float(rankings.probability_labels["四条"].text().removesuffix("%")) < 15

        window.card_buttons["2♣"].click()
        assert rankings.probability_timer.isActive()
        rankings.opponent_count.setValue(1)
        assert not rankings.probability_timer.isActive()
        assert rankings.probability_labels["四条"].text() == "100.00%"

        window.undo_button.click()
        assert rankings.probability_labels["四条"].text() == "4.26%"
        rankings.opponent_count.setValue(3)
        assert rankings.probability_timer.isActive()
        window.reset_button.click()
        assert not rankings.probability_timer.isActive()
        assert rankings.opponent_count.value() == 3
        assert rankings.probability_labels["四条"].text() == "—"
    finally:
        window.close()


def test_probability_and_beating_categories_update_by_stage(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    try:
        percentages = window.hand_rankings.probability_labels
        assert all(label.text() == "—" for label in percentages.values())
        window.analysis_timer.setInterval(0)
        stages = [
            (("Q♥", "J♥"), "模拟估算"),
            (("2♠", "2♥", "2♦"), "模拟估算"),
            (("2♣",), "45,540"),
            (("K♣",), "990"),
        ]
        for cards, method in stages:
            for card in cards:
                window.card_buttons[card].click()
            # Finish through the same timer callback the window uses in normal operation.
            for _ in range(200):
                app.processEvents()
                if not window.analysis_timer.isActive():
                    break
            assert not window.analysis_timer.isActive()
            summary = window.probability_label.text()
            assert all(text in summary for text in ("胜率", "平局率", "败率", method))
            if len(cards) == 2:
                assert all(label.text() == "—" for label in percentages.values())
                assert not window.threat_label.isVisible()
                assert not window.showdown_threat_label.isVisible()
            elif len(cards) == 3:
                assert "当前牌力：三条" in window.result_label.text()
                assert window.threat_label.text().endswith("四条、葫芦、三条")
                assert window.showdown_threat_label.isVisible()
                assert "到河牌时可能输给哪些牌型（模拟）：" in window.showdown_threat_label.text()
                assert percentages["三条"].text() == "89.64%"
                assert percentages["四条"].text() == "4.26%"
            elif method == "45,540":
                assert window.showdown_threat_label.isVisible()
                assert window.showdown_threat_label.text() == "到河牌时可能输给哪些牌型：四条"
                assert percentages["四条"].text() == "100.00%"
                assert percentages["三条"].text() == "0.00%"

        assert "平局率 82.83%" in summary
        assert "败率 17.17%" in summary
        assert "到摊牌时" in summary
        assert window.threat_label.isVisible()
        assert window.threat_label.text() == "目前能击败你的对手牌型：四条"
        assert not window.showdown_threat_label.isVisible()
        assert percentages["四条"].text() == "100.00%"

        window.undo_button.click()
        assert window.threat_label.text().endswith("四条")
        assert "转牌 · 正在计算" in window.probability_label.text()
        assert "正在计算" in window.showdown_threat_label.text()
        window.reset_button.click()
        assert not window.analysis_timer.isActive()
        assert not window.probability_label.isVisible()
        assert not window.threat_label.isVisible()
        assert not window.showdown_threat_label.isVisible()
        assert all(label.text() == "—" for label in percentages.values())
    finally:
        window.close()


def test_select_cards_through_river_and_edit_selection(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    app.processEvents()
    try:
        buttons = window.card_buttons
        assert len(buttons) == 52
        assert "还需选择 2 张手牌" in window.progress_label.text()
        assert not window.undo_button.isEnabled()

        buttons["A♠"].click()
        assert "还需选择 1 张手牌" in window.progress_label.text()
        buttons["A♠"].click()
        assert window.selected_cards == [None] * 7
        assert not buttons["A♠"].isChecked()

        for card in ("A♠", "K♥"):
            buttons[card].click()
        assert "手牌已选齐" in window.result_label.text()
        assert "翻牌 · 还需选择 3 张公共牌" in window.progress_label.text()

        for card in ("Q♦", "J♣"):
            buttons[card].click()
        assert "还需选择 1 张公共牌" in window.progress_label.text()
        buttons["10♥"].click()
        assert window.stage_label.text().endswith("翻牌")
        assert "当前牌力：顺子" in window.result_label.text()
        assert "转牌 · 还需选择 1 张公共牌" in window.progress_label.text()

        buttons["9♠"].click()
        assert window.stage_label.text().endswith("转牌")
        assert "河牌 · 还需选择 1 张公共牌" in window.progress_label.text()
        buttons["8♣"].click()
        assert window.stage_label.text().endswith("河牌")
        assert "还差 0 张牌" in window.progress_label.text()
        assert "当前牌力：顺子" in window.result_label.text()
        assert not buttons["7♦"].isEnabled()

        window.undo_button.click()
        assert window.stage_label.text().endswith("转牌")
        assert buttons["7♦"].isEnabled()
        buttons["7♦"].click()
        buttons["Q♦"].click()
        assert window.selected_cards == ["A♠", "K♥", None, "J♣", "10♥", "9♠", "7♦"]
        assert "翻牌 · 还需选择 1 张公共牌" in window.progress_label.text()
        assert "最佳五张牌" not in window.result_label.text()
        buttons["6♦"].click()
        assert window.stage_label.text().endswith("河牌")
        assert window.card_slots[2].card == "6♦"
        assert window.card_slots[2].accessibleName() == "翻牌 1：方块 6"

        window.reset_button.click()
        assert window.selected_cards == [None] * 7
        assert all(button.isEnabled() and not button.isChecked() for button in buttons.values())
        assert "还需选择 2 张手牌" in window.progress_label.text()
    finally:
        window.close()
