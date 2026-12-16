"""Rank the strongest five-card hand available in Texas Hold'em."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from enum import IntEnum
from itertools import combinations


RANKS = ("A", "K", "Q", "J", "10", "9", "8", "7", "6", "5", "4", "3", "2")
SUITS = (("♠", "黑桃"), ("♥", "红桃"), ("♣", "梅花"), ("♦", "方块"))
CARD_RANKS = {
    f"{rank}{suit}": value
    for value, rank in enumerate(reversed(RANKS), start=2)
    for suit, _ in SUITS
}


class Category(IntEnum):
    HIGH_CARD = 0
    ONE_PAIR = 1
    TWO_PAIR = 2
    THREE_OF_A_KIND = 3
    STRAIGHT = 4
    FLUSH = 5
    FULL_HOUSE = 6
    FOUR_OF_A_KIND = 7
    STRAIGHT_FLUSH = 8


CATEGORY_NAMES = {
    Category.HIGH_CARD: "高牌",
    Category.ONE_PAIR: "一对",
    Category.TWO_PAIR: "两对",
    Category.THREE_OF_A_KIND: "三条",
    Category.STRAIGHT: "顺子",
    Category.FLUSH: "同花",
    Category.FULL_HOUSE: "葫芦",
    Category.FOUR_OF_A_KIND: "四条",
    Category.STRAIGHT_FLUSH: "同花顺",
}


@dataclass(frozen=True, order=True)
class HandValue:
    """Values compare by category first, then by the relevant ranks."""

    category: Category
    tiebreakers: tuple[int, ...]

    @property
    def name(self) -> str:
        if self.category == Category.STRAIGHT_FLUSH and self.tiebreakers == (14,):
            return "皇家同花顺"
        return CATEGORY_NAMES[self.category]


@dataclass(frozen=True)
class EvaluatedHand:
    value: HandValue
    cards: tuple[str, ...]


def _value_of_five(cards: tuple[str, ...]) -> HandValue:
    ranks = tuple(CARD_RANKS[card] for card in cards)
    counts = Counter(ranks)
    groups = sorted(((count, rank) for rank, count in counts.items()), reverse=True)
    group_ranks = tuple(rank for _, rank in groups)
    flush = all(card[-1] == cards[0][-1] for card in cards)
    straight_high = None
    if ranks == (14, 5, 4, 3, 2):
        straight_high = 5
    elif len(counts) == 5 and ranks[0] - ranks[-1] == 4:
        straight_high = ranks[0]

    if flush and straight_high is not None:
        return HandValue(Category.STRAIGHT_FLUSH, (straight_high,))
    if groups[0][0] == 4:
        return HandValue(Category.FOUR_OF_A_KIND, group_ranks)
    if groups[0][0] == 3 and groups[1][0] == 2:
        return HandValue(Category.FULL_HOUSE, group_ranks)
    if flush:
        return HandValue(Category.FLUSH, ranks)
    if straight_high is not None:
        return HandValue(Category.STRAIGHT, (straight_high,))
    if groups[0][0] == 3:
        return HandValue(Category.THREE_OF_A_KIND, group_ranks)
    if groups[0][0] == 2:
        category = Category.TWO_PAIR if groups[1][0] == 2 else Category.ONE_PAIR
        return HandValue(category, group_ranks)
    return HandValue(Category.HIGH_CARD, ranks)


def evaluate_holdem(hole_cards: Iterable[str], board: Iterable[str]) -> EvaluatedHand:
    """Return the best five cards from two hole cards and a 3–5 card board."""
    hole_cards = tuple(hole_cards)
    board = tuple(board)
    if len(hole_cards) != 2 or not 3 <= len(board) <= 5:
        raise ValueError("需要两张手牌和三至五张公共牌。")

    cards = hole_cards + board
    if any(card not in CARD_RANKS for card in cards):
        raise ValueError("存在无效的扑克牌。")
    if len(set(cards)) != len(cards):
        raise ValueError("扑克牌不能重复。")

    ordered_cards = sorted(cards, key=CARD_RANKS.__getitem__, reverse=True)
    candidates = (
        EvaluatedHand(_value_of_five(combo), combo)
        for combo in combinations(ordered_cards, 5)
    )
    return max(candidates, key=lambda hand: hand.value)
