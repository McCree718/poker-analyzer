from dataclasses import dataclass

from core.evaluator import SUITS


LANGUAGES = (("简体中文", "zh-CN"), ("English", "en"))
SUIT_NAMES = dict(SUITS)
ENGLISH = {
    "德州扑克分析器": "Texas Hold’em Analyzer",
    "撤销上一步": "Undo",
    "重新选牌": "Reset cards",
    "语言": "Language",
    "金色描边 · 最佳五张牌": "Gold outline · Best five cards",
    "手牌 1": "Hole card 1",
    "手牌 2": "Hole card 2",
    "翻牌 1": "Flop 1",
    "翻牌 2": "Flop 2",
    "翻牌 3": "Flop 3",
    "翻牌前": "Preflop",
    "翻牌": "Flop",
    "转牌": "Turn",
    "河牌": "River",
    "选择扑克牌": "Choose cards",
    "再次点击已选牌可移除": "Click a selected card again to remove it",
    "黑桃": "Spades",
    "红桃": "Hearts",
    "梅花": "Clubs",
    "方块": "Diamonds",
    "{suit} {rank}": "{rank} of {suit}",
    "分析结果": "Analysis",
    "独自最大算赢，并列最大算平局，有任何对手比你大就算输。":
        "You win with the sole best hand, tie if you share the best hand, and lose if an opponent beats you.",
    "当前阶段 · {stage}": "Current stage · {stage}",
    "选牌完成 · 还差 0 张牌": "All cards selected",
    "{stage} · 还需选择 {missing} 张手牌": "{stage} · Choose {missing} more hole {cards}",
    "{stage} · 还需选择 {missing} 张公共牌": "{stage} · Choose {missing} more community {cards}",
    "未选牌": "No card selected",
    "（最佳五张牌之一）": " (one of your best five cards)",
    "{slot}：{card}{hint}": "{slot}: {card}{hint}",
    "移除{card}": "Remove {card}",
    "选择{card}": "Select {card}",
    "当前牌力：{name}\n最佳五张牌　{cards}": "Current hand: {name}\nBest five cards: {cards}",
    "手牌已选齐。选齐三张翻牌后即可查看当前牌型。":
        "Hole cards selected. Choose all three flop cards to see your current hand.",
    "请选择两张手牌。": "Select two hole cards.",
    "目前能击败你的对手牌型：{names}": "Opponent hands that can beat you now: {names}",
    "到河牌时可能输给哪些牌型{qualifier}：{names}": "Hands that can beat you by the river{qualifier}: {names}",
    "（模拟）": " (simulation)",
    "正在计算…": "Calculating…",
    "本次模拟未出现": "None observed",
    "无": "None",
    "{stage} · 正在计算对阵 {opponents}时的胜、平、负概率…":
        "{stage} · Calculating win, tie, and loss odds against {opponents}…",
    "精确枚举 {total:,} 种情形": "Exact · {total:,} possible deals",
    "模拟估算 {total:,} 次": "Estimated · {total:,} simulations",
    "胜率 {win:.2%}　平局率 {tie:.2%}　败率 {loss:.2%}\n到摊牌时 · {opponents} · {method}":
        "Win {win:.2%}   Tie {tie:.2%}   Loss {loss:.2%}\nShowdown · {opponents} · {method}",
    "皇家同花顺": "Royal Flush",
    "同花顺": "Straight Flush",
    "四条": "Four of a Kind",
    "葫芦": "Full House",
    "同花": "Flush",
    "顺子": "Straight",
    "三条": "Three of a Kind",
    "两对": "Two Pair",
    "一对": "One Pair",
    "高牌": "High Card",
    "德州扑克牌型排行": "Hand Rankings",
    "从强到弱 · 每种牌型都由五张牌组成": "Strongest to weakest · Five-card hands",
    "对手人数": "Opponents",
    " 位": "",
    "你的牌型": "Your hand",
    "同一花色的 10、J、Q、K、A。": "10, J, Q, K and A of the same suit.",
    "五张牌花色相同，点数连续。": "Five consecutive cards of the same suit.",
    "四张牌点数相同，例如四张 A。": "Four cards of the same rank.",
    "三张同一点数，加上另一点数的一对。": "Three of one rank and two of another.",
    "五张牌花色相同，点数不连续。": "Five cards of one suit that do not form a straight.",
    "五张牌点数连续，花色不全相同。A 也可当 1。":
        "Five consecutive cards of mixed suits. An ace can count as 1.",
    "三张牌点数相同，例如三张 7。": "Three cards of the same rank.",
    "两组不同点数的对子，例如一对 K 加一对 7。": "Two pairs of different ranks.",
    "两张牌点数相同，例如两张 A。": "Two cards of the same rank.",
    "没有组成上面的牌型，从最大的一张牌开始比。":
        "With none of the hands above, compare the highest card first.",
    "对手牌型概率将在翻牌选齐后显示。": "Opponent hand odds appear after all three flop cards are selected.",
    "当前至少一位对手拥有该牌型": "At least one opponent has this hand",
    "{opponents} · 精确计算": "{opponents} · Exact",
    "正在模拟 {opponents}…": "Simulating {opponents}…",
    "{opponents} · 模拟 {total:,} 次": "{opponents} · {total:,} simulations",
    "至少一位对手拥有{name}的概率：{value}":
        "Chance at least one opponent has {name}: {value}",
    "Poker Analyzer · 德州扑克分析器": "Poker Analyzer · Texas Hold’em",
}


@dataclass(frozen=True)
class Text:
    language: str = "zh-CN"

    def __call__(self, source: str, **values: object) -> str:
        message = ENGLISH[source] if self.language == "en" else source
        return message.format(**values)

    def opponents(self, count: int) -> str:
        if self.language == "en":
            return f"{count} random opponent" + ("s" if count != 1 else "")
        return f"{count} 位随机对手"

    def hand_names(self, names: tuple[str, ...]) -> str:
        separator = ", " if self.language == "en" else "、"
        return separator.join(self(name) for name in names)

    def card_name(self, card: str) -> str:
        suit = self(SUIT_NAMES[card[-1]])
        if self.language == "en":
            suit = suit.lower()
        return self("{suit} {rank}", suit=suit, rank=card[:-1])
