from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


from core.evaluator import RANKS, SUITS
from core.probability import CurrentTableResult, ShowdownResult, analyze_current_table, analyze_showdown
from ui.hand_rankings import HandRankings
from ui.localization import LANGUAGES, Text
from ui.playing_card import PlayingCard


STAGES = (("翻牌前", 0, 2), ("翻牌", 2, 5), ("转牌", 5, 6), ("河牌", 6, 7))
SLOT_NAMES = ("手牌 1", "手牌 2", "翻牌 1", "翻牌 2", "翻牌 3", "转牌", "河牌")


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings | None = None) -> None:
        super().__init__()
        self.settings = settings
        self.text = Text()
        self.resize(1190, 740)
        self.setMinimumSize(780, 620)
        self.selected_cards: list[str | None] = [None] * len(SLOT_NAMES)
        self.selection_history: list[int] = []
        self.card_buttons: dict[str, QPushButton] = {}
        self.slot_captions: list[QLabel] = []
        self.suit_labels: list[QLabel] = []
        self.card_slots: list[PlayingCard] = []
        self.best_cards: frozenset[str] = frozenset()
        self.analysis_cards: tuple[str, ...] = ()
        self.analysis_stage: str | None = None
        self.analysis_steps = None
        self.current_table: CurrentTableResult | None = None
        self.showdown_result: ShowdownResult | None = None
        self.analysis_timer = QTimer(self)
        self.analysis_timer.setInterval(1)
        self.analysis_timer.timeout.connect(self._advance_analysis)

        page = QWidget()
        page.setObjectName("page")
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(page)
        self.setCentralWidget(scroll)
        columns = QHBoxLayout(page)
        columns.setContentsMargins(28, 22, 28, 22)
        columns.setSpacing(18)
        layout = QVBoxLayout()
        layout.setSpacing(14)
        columns.addLayout(layout, 1)
        self.hand_rankings = HandRankings()
        columns.addWidget(self.hand_rankings, alignment=Qt.AlignmentFlag.AlignTop)

        header = QHBoxLayout()
        self.title = QLabel()
        self.title.setObjectName("title")
        header.addWidget(self.title)
        header.addStretch()
        self.language_selector = QComboBox()
        for label, code in LANGUAGES:
            self.language_selector.addItem(label, code)
        header.addWidget(self.language_selector)
        self.undo_button = QPushButton()
        self.undo_button.clicked.connect(self._undo)
        self.reset_button = QPushButton()
        self.reset_button.clicked.connect(self._reset)
        header.addWidget(self.undo_button)
        header.addWidget(self.reset_button)
        layout.addLayout(header)

        table = QFrame()
        table.setObjectName("table")
        table_layout = QVBoxLayout(table)
        table_layout.setContentsMargins(18, 12, 18, 14)
        self.stage_label = QLabel()
        self.stage_label.setObjectName("stage")
        self.best_cards_key = QLabel()
        self.best_cards_key.setObjectName("bestCardsKey")
        self.best_cards_key.hide()
        stage_header = QHBoxLayout()
        stage_header.addWidget(self.stage_label)
        stage_header.addStretch()
        stage_header.addWidget(self.best_cards_key)
        self.progress_label = QLabel()
        self.progress_label.setObjectName("progress")
        table_layout.addLayout(stage_header)
        table_layout.addWidget(self.progress_label)
        slots = QHBoxLayout()
        slots.setSpacing(10)
        for index in range(len(SLOT_NAMES)):
            column = QVBoxLayout()
            column.setSpacing(5)
            caption = QLabel()
            caption.setObjectName("slotCaption")
            caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
            column.addWidget(caption)
            self.slot_captions.append(caption)
            card = PlayingCard()
            column.addWidget(card, alignment=Qt.AlignmentFlag.AlignHCenter)
            self.card_slots.append(card)
            if index == 2:
                slots.addSpacing(14)
            slots.addLayout(column, 1)
        table_layout.addLayout(slots)
        layout.addWidget(table)

        deck_header = QHBoxLayout()
        self.deck_title = QLabel()
        deck_header.addWidget(self.deck_title)
        deck_header.addStretch()
        self.deck_hint = QLabel()
        deck_header.addWidget(self.deck_hint)
        layout.addLayout(deck_header)
        deck = QGridLayout()
        deck.setSpacing(6)
        for row, (suit, _) in enumerate(SUITS):
            suit_label = QLabel()
            self.suit_labels.append(suit_label)
            deck.addWidget(suit_label, row, 0)
            for column, rank in enumerate(RANKS, start=1):
                card = f"{rank}{suit}"
                button = QPushButton(card)
                button.setObjectName("card")
                button.setProperty("red", suit in ("♥", "♦"))
                button.setCheckable(True)
                button.setMinimumSize(42, 42)
                button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                button.clicked.connect(lambda _checked, value=card: self._toggle_card(value))
                self.card_buttons[card] = button
                deck.addWidget(button, row, column)
                deck.setColumnStretch(column, 1)
        layout.addLayout(deck)

        result = QFrame()
        result.setObjectName("result")
        result_layout = QVBoxLayout(result)
        self.analysis_title = QLabel()
        result_layout.addWidget(self.analysis_title)
        self.result_label = QLabel()
        self.result_label.setWordWrap(True)
        result_layout.addWidget(self.result_label)
        self.threat_label = QLabel()
        self.threat_label.setWordWrap(True)
        self.threat_label.hide()
        result_layout.addWidget(self.threat_label)
        self.showdown_threat_label = QLabel()
        self.showdown_threat_label.setWordWrap(True)
        self.showdown_threat_label.hide()
        result_layout.addWidget(self.showdown_threat_label)
        self.probability_label = QLabel()
        self.probability_label.setWordWrap(True)
        self.probability_label.hide()
        result_layout.addWidget(self.probability_label)
        layout.addWidget(result)
        layout.addStretch()

        self.setStyleSheet(STYLE)
        self.hand_rankings.opponent_count.valueChanged.connect(self._restart_showdown)
        if self.settings is not None:
            saved = self.settings.value("language", "zh-CN", type=str)
            self.language_selector.setCurrentIndex(max(0, self.language_selector.findData(saved)))
        self.language_selector.currentIndexChanged.connect(self._apply_language)
        self._apply_language()

    def _apply_language(self) -> None:
        self.text = Text(self.language_selector.currentData())
        t = self.text
        if self.settings is not None:
            self.settings.setValue("language", t.language)

        self.setWindowTitle(t("Poker Analyzer · 德州扑克分析器"))
        self.language_selector.setAccessibleName(t("语言"))
        self.language_selector.setToolTip("语言 / Language")
        self.title.setText(t("德州扑克分析器"))
        self.undo_button.setText(t("撤销上一步"))
        self.reset_button.setText(t("重新选牌"))
        self.best_cards_key.setText(t("金色描边 · 最佳五张牌"))
        self.deck_title.setText(t("选择扑克牌"))
        self.deck_hint.setText(t("再次点击已选牌可移除"))
        self.analysis_title.setText(t("分析结果"))
        self.probability_label.setToolTip(t("独自最大算赢，并列最大算平局，有任何对手比你大就算输。"))
        for caption, name in zip(self.slot_captions, SLOT_NAMES):
            caption.setText(t(name))
        for label, (_, name) in zip(self.suit_labels, SUITS):
            label.setText(t(name))
        self.hand_rankings.set_language(t)
        self._render_current_hand()
        self._render_showdown()
        self._refresh()

    def _toggle_card(self, card: str) -> None:
        if card in self.selected_cards:
            index = self.selected_cards.index(card)
            self.selected_cards[index] = None
            self.selection_history.remove(index)
        elif None in self.selected_cards:
            index = self.selected_cards.index(None)
            self.selected_cards[index] = card
            self.selection_history.append(index)
        self._refresh()

    def _undo(self) -> None:
        if self.selection_history:
            self.selected_cards[self.selection_history.pop()] = None
            self._refresh()

    def _reset(self) -> None:
        self.selected_cards = [None] * len(SLOT_NAMES)
        self.selection_history.clear()
        self._refresh()

    def _refresh(self) -> None:
        next_stage = None
        completed_stage = None
        completed_count = 0
        for stage, start, end in STAGES:
            missing = self.selected_cards[start:end].count(None)
            if missing:
                next_stage = stage, start, missing
                break
            completed_stage = stage
            completed_count = end

        t = self.text
        self.stage_label.setText(t("当前阶段 · {stage}", stage=t(completed_stage or "翻牌前")))
        if next_stage is None:
            self.progress_label.setText(t("选牌完成 · 还差 0 张牌"))
        else:
            stage, start, missing = next_stage
            prompt = (
                "{stage} · 还需选择 {missing} 张手牌" if start == 0
                else "{stage} · 还需选择 {missing} 张公共牌"
            )
            self.progress_label.setText(
                t(prompt, stage=t(stage), missing=missing, cards="card" if missing == 1 else "cards")
            )

        cards = tuple(card for card in self.selected_cards[:completed_count] if card is not None)
        self._start_analysis(cards, completed_stage)

        for slot, slot_name, card in zip(self.card_slots, SLOT_NAMES, self.selected_cards):
            highlighted = card in self.best_cards
            slot.set_card(card, highlighted=highlighted)
            slot.setAccessibleName(
                t(
                    "{slot}：{card}{hint}",
                    slot=t(slot_name),
                    card=t.card_name(card) if card else t("未选牌"),
                    hint=t("（最佳五张牌之一）") if highlighted else "",
                )
            )

        for card, button in self.card_buttons.items():
            selected = card in self.selected_cards
            button.setChecked(selected)
            button.setEnabled(selected or next_stage is not None)
            action = "移除{card}" if selected else "选择{card}"
            button.setAccessibleName(t(action, card=t.card_name(card)))
        self.undo_button.setEnabled(bool(self.selection_history))
        self.reset_button.setEnabled(bool(self.selection_history))

    def _start_analysis(self, cards: tuple[str, ...], stage: str | None) -> None:
        if cards == self.analysis_cards:
            return
        self.analysis_cards = cards
        self.analysis_stage = stage
        self.current_table = analyze_current_table(cards[:2], cards[2:]) if len(cards) >= 5 else None
        self.hand_rankings.set_probabilities(self.current_table)
        self._render_current_hand()
        self._restart_showdown()

    def _render_current_hand(self) -> None:
        t = self.text
        table = self.current_table
        self.threat_label.setVisible(table is not None)
        if table is not None:
            hand = table.player_hand
            self.best_cards = frozenset(hand.cards)
            self.result_label.setText(
                t("当前牌力：{name}\n最佳五张牌　{cards}", name=t(hand.value.name), cards="  ".join(hand.cards))
            )
            self.threat_label.setText(
                t("目前能击败你的对手牌型：{names}", names=t.hand_names(table.beating_categories) or t("无"))
            )
        else:
            self.best_cards = frozenset()
            message = (
                "手牌已选齐。选齐三张翻牌后即可查看当前牌型。"
                if self.analysis_cards else "请选择两张手牌。"
            )
            self.result_label.setText(t(message))
        self.best_cards_key.setVisible(bool(self.best_cards))

    def _restart_showdown(self) -> None:
        self.analysis_timer.stop()
        self.analysis_steps = None
        self.showdown_result = None
        cards = self.analysis_cards
        if cards:
            self.analysis_steps = analyze_showdown(
                cards[:2], cards[2:], opponents=self.hand_rankings.opponent_count.value()
            )
            self.analysis_timer.start()
        self._render_showdown()

    def _advance_analysis(self) -> None:
        if self.analysis_steps is None:
            return
        result = next(self.analysis_steps)
        if result is None:
            return
        self.analysis_timer.stop()
        self.analysis_steps = None
        self.showdown_result = result
        self._render_showdown()

    def _render_showdown(self) -> None:
        t = self.text
        has_cards = bool(self.analysis_cards)
        show_threats = len(self.analysis_cards) in (5, 6)
        self.probability_label.setVisible(has_cards)
        self.showdown_threat_label.setVisible(show_threats)
        if not has_cards:
            return

        opponents = t.opponents(self.hand_rankings.opponent_count.value())
        result = self.showdown_result
        if result is None:
            self.probability_label.setText(
                t(
                    "{stage} · 正在计算对阵 {opponents}时的胜、平、负概率…",
                    stage=t(self.analysis_stage or "翻牌前"), opponents=opponents,
                )
            )
            if show_threats:
                self.showdown_threat_label.setText(
                    t("到河牌时可能输给哪些牌型{qualifier}：{names}", qualifier="", names=t("正在计算…"))
                )
            return

        total = result.total
        method = t("精确枚举 {total:,} 种情形" if result.exact else "模拟估算 {total:,} 次", total=total)
        self.probability_label.setText(
            t(
                "胜率 {win:.2%}　平局率 {tie:.2%}　败率 {loss:.2%}\n到摊牌时 · {opponents} · {method}",
                win=result.wins / total, tie=result.ties / total, loss=result.losses / total,
                opponents=opponents, method=method,
            )
        )
        if show_threats:
            names = t.hand_names(result.losing_categories) or t("无" if result.exact else "本次模拟未出现")
            self.showdown_threat_label.setText(
                t("到河牌时可能输给哪些牌型{qualifier}：{names}", qualifier="" if result.exact else t("（模拟）"), names=names)
            )


STYLE = """
QWidget#page { background: #edf2ef; }
QWidget { color: #172f29; font-size: 14px; }
QLabel#title { font-size: 27px; font-weight: bold; }
QFrame#table { background: #174237; border-radius: 12px; }
QLabel#stage { color: #ffffff; font-size: 20px; font-weight: bold; }
QLabel#bestCardsKey { color: #f8d67c; font-weight: bold; }
QLabel#progress, QLabel#slotCaption { color: #c3ded3; }
QFrame#result, QFrame#handRankings {
    background: #ffffff; border: 1px solid #cad9d2; border-radius: 8px;
}
QLabel#rankingTitle { font-size: 19px; font-weight: bold; }
QLabel#rankingName { font-weight: bold; }
QLabel#rankingProbability { color: #174237; font-weight: bold; }
QLabel#rankingProbabilityNote { color: #405d52; font-size: 13px; }
QLabel#rankingDescription, QLabel#rankingNumber { color: #405d52; font-size: 13px; }
QLabel#rankingNumber { background: #e6f0eb; border-radius: 4px; padding: 1px 5px; }
QPushButton { background: #ffffff; border: 1px solid #bacbc3;
              border-radius: 6px; padding: 6px; }
QPushButton:hover { background: #e0f0e9; }
QPushButton:focus { border: 2px solid #306e5a; }
QPushButton:disabled { background: #e0e7e3; color: #62706b; }
QPushButton#card { font-family: "Segoe UI Symbol"; font-size: 16px; }
QPushButton#card[red="true"]:enabled { color: #a3222b; }
QPushButton#card:checked { background: #174237; border-color: #174237; color: #ffffff; }
QPushButton#card[red="true"]:checked { color: #ffc2be; }
QPushButton#card:checked:focus { border: 2px solid #85bbb0; }
"""
