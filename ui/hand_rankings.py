from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSpinBox, QVBoxLayout

from core.evaluator import CATEGORY_NAMES, Category, HandValue
from core.probability import TABLE_SIMULATIONS, CurrentTableResult, sample_table_categories
from ui.localization import Text


DEFINITIONS = {
    Category.STRAIGHT_FLUSH: "五张牌花色相同，点数连续。",
    Category.FOUR_OF_A_KIND: "四张牌点数相同，例如四张 A。",
    Category.FULL_HOUSE: "三张同一点数，加上另一点数的一对。",
    Category.FLUSH: "五张牌花色相同，点数不连续。",
    Category.STRAIGHT: "五张牌点数连续，花色不全相同。A 也可当 1。",
    Category.THREE_OF_A_KIND: "三张牌点数相同，例如三张 7。",
    Category.TWO_PAIR: "两组不同点数的对子，例如一对 K 加一对 7。",
    Category.ONE_PAIR: "两张牌点数相同，例如两张 A。",
    Category.HIGH_CARD: "没有组成上面的牌型，从最大的一张牌开始比。",
}

CURRENT_HAND_STYLE = """
QFrame#rankingRow { background: #174237; border-radius: 7px; }
QLabel { color: #ffffff; }
QLabel#rankingDescription { color: #d3ebe1; }
QLabel#rankingNumber, QLabel#playerHandBadge {
    background: #356657;
    color: #ffffff;
    border-radius: 4px;
    padding: 1px 4px;
}
QLabel#playerHandBadge { font-size: 11px; }
"""


class HandRankings(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("handRankings")
        self.setFixedWidth(272)
        self.text = Text()
        self.probability_labels: dict[str, QLabel] = {}
        self.hand_names: dict[str, QLabel] = {}
        self.hand_definitions: dict[str, tuple[QLabel, str]] = {}
        self.ranking_rows: dict[str, QFrame] = {}
        self.player_badges: dict[str, QLabel] = {}
        self.highlighted_name: str | None = None
        self.table: CurrentTableResult | None = None
        self.simulation_steps = None
        self.probability_timer = QTimer(self)
        self.probability_timer.setInterval(1)
        self.probability_timer.timeout.connect(self._advance_simulation)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 13, 15, 14)
        layout.setSpacing(7)

        self.title = QLabel()
        self.title.setObjectName("rankingTitle")
        layout.addWidget(self.title)
        self.intro = QLabel()
        self.intro.setObjectName("rankingDescription")
        self.intro.setWordWrap(True)
        controls = QHBoxLayout()
        self.opponent_label = QLabel()
        self.opponent_count = QSpinBox()
        self.opponent_count.setRange(1, 9)
        self.opponent_count.setKeyboardTracking(False)
        self.opponent_label.setBuddy(self.opponent_count)
        controls.addWidget(self.opponent_label)
        controls.addStretch()
        controls.addWidget(self.opponent_count)
        self.probability_note = QLabel()
        self.probability_note.setObjectName("rankingProbabilityNote")
        self.probability_note.setWordWrap(True)
        info = QVBoxLayout()
        info.setSpacing(2)
        layout.addWidget(self.intro)
        layout.addLayout(controls)
        layout.addWidget(self.probability_note)
        layout.addLayout(info)

        royal_name = HandValue(Category.STRAIGHT_FLUSH, (14,)).name
        rankings = [(royal_name, "同一花色的 10、J、Q、K、A。")]
        rankings.extend(
            (CATEGORY_NAMES[category], DEFINITIONS[category])
            for category in sorted(Category, reverse=True)
        )
        for rank, (name, definition) in enumerate(rankings, start=1):
            row = QFrame()
            row.setObjectName("rankingRow")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(5, 3, 5, 3)
            row_layout.setSpacing(7)
            self.ranking_rows[name] = row
            info.addWidget(row)

            number = QLabel(str(rank))
            number.setObjectName("rankingNumber")
            number.setFixedWidth(26)
            number.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(number, alignment=Qt.AlignmentFlag.AlignTop)

            entry = QVBoxLayout()
            entry.setSpacing(1)
            heading_row = QHBoxLayout()
            heading_row.setSpacing(4)
            heading = QLabel()
            heading.setObjectName("rankingName")
            self.hand_names[name] = heading
            heading_row.addWidget(heading)
            badge = QLabel()
            badge.setObjectName("playerHandBadge")
            badge.hide()
            self.player_badges[name] = badge
            heading_row.addStretch()
            probability = QLabel()
            probability.setObjectName("rankingProbability")
            probability.setAlignment(Qt.AlignmentFlag.AlignRight)
            self.probability_labels[name] = probability
            heading_row.addWidget(probability)
            entry.addLayout(heading_row)
            entry.addWidget(badge, alignment=Qt.AlignmentFlag.AlignLeft)
            description = QLabel()
            description.setObjectName("rankingDescription")
            description.setWordWrap(True)
            self.hand_definitions[name] = description, definition
            entry.addWidget(description)
            row_layout.addLayout(entry, 1)

        self.opponent_count.valueChanged.connect(self._update_probabilities)
        self.set_language(self.text)
        self._update_probabilities()

    def set_language(self, text: Text) -> None:
        self.text = text
        self.title.setText(text("德州扑克牌型排行"))
        self.intro.setText(text("从强到弱 · 每种牌型都由五张牌组成"))
        self.opponent_label.setText(text("对手人数"))
        self.opponent_count.setSuffix(text(" 位"))
        self.opponent_count.setAccessibleName(text("对手人数"))
        for name, heading in self.hand_names.items():
            heading.setText(text(name))
            description, definition = self.hand_definitions[name]
            description.setText(text(definition))
            self.player_badges[name].setText(text("你的牌型"))
        self._render_note()
        self._describe_probabilities()

    def set_probabilities(self, result: CurrentTableResult | None) -> None:
        self.table = result
        self._highlight_player_hand(result.player_hand.value.name if result else None)
        self._update_probabilities()

    def _highlight_player_hand(self, name: str | None) -> None:
        if name == self.highlighted_name:
            return
        if self.highlighted_name is not None:
            self.player_badges[self.highlighted_name].hide()
            self.ranking_rows[self.highlighted_name].setStyleSheet("")
        if name is not None:
            self.ranking_rows[name].setStyleSheet(CURRENT_HAND_STYLE)
            self.player_badges[name].show()
        self.highlighted_name = name

    def _update_probabilities(self) -> None:
        self.probability_timer.stop()
        self.simulation_steps = None
        table = self.table
        opponents = self.opponent_count.value()
        if table is None:
            self._display_counts({}, 0)
        elif opponents == 1:
            self._display_counts(table.category_counts, table.total)
        else:
            self._display_counts({}, 0)
            self.simulation_steps = sample_table_categories(table, opponents)
            self.probability_timer.start()
        self._render_note()

    def _advance_simulation(self) -> None:
        if self.simulation_steps is None:
            return
        counts = next(self.simulation_steps)
        if counts is None:
            return
        self.probability_timer.stop()
        self.simulation_steps = None
        self._display_counts(counts, TABLE_SIMULATIONS)
        self._render_note()

    def _render_note(self) -> None:
        t = self.text
        if self.table is None:
            self.probability_note.setText(t("对手牌型概率将在翻牌选齐后显示。"))
            return

        count = self.opponent_count.value()
        opponents = t.opponents(count)
        if count == 1:
            method = t("{opponents} · 精确计算", opponents=opponents)
        elif self.probability_timer.isActive():
            method = t("正在模拟 {opponents}…", opponents=opponents)
        else:
            method = t("{opponents} · 模拟 {total:,} 次", opponents=opponents, total=TABLE_SIMULATIONS)
        self.probability_note.setText(f'{t("当前至少一位对手拥有该牌型")}\n{method}')

    def _display_counts(self, counts: dict[str, int], total: int) -> None:
        for name, label in self.probability_labels.items():
            text = f"{counts.get(name, 0) / total:.2%}" if total else "—"
            label.setText(text)
        self._describe_probabilities()

    def _describe_probabilities(self) -> None:
        t = self.text
        for name, label in self.probability_labels.items():
            label.setAccessibleName(t("至少一位对手拥有{name}的概率：{value}", name=t(name), value=label.text()))
