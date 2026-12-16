import pytest

from core.evaluator import Category, evaluate_holdem


def evaluate(cards: str):
    cards = cards.split()
    return evaluate_holdem(cards[:2], cards[2:])


@pytest.mark.parametrize(
    ("cards", "category", "ranks", "name"),
    [
        ("A♠ K♥ Q♦ 8♣ 5♠", Category.HIGH_CARD, (14, 13, 12, 8, 5), "高牌"),
        ("A♠ A♥ Q♦ 8♣ 5♠", Category.ONE_PAIR, (14, 12, 8, 5), "一对"),
        ("A♠ A♥ Q♦ Q♣ 5♠", Category.TWO_PAIR, (14, 12, 5), "两对"),
        ("A♠ A♥ A♦ 8♣ 5♠", Category.THREE_OF_A_KIND, (14, 8, 5), "三条"),
        ("A♠ 2♥ 3♦ 4♣ 5♠", Category.STRAIGHT, (5,), "顺子"),
        ("A♠ J♠ 8♠ 5♠ 2♠", Category.FLUSH, (14, 11, 8, 5, 2), "同花"),
        ("A♠ A♥ A♦ 8♣ 8♠", Category.FULL_HOUSE, (14, 8), "葫芦"),
        ("A♠ A♥ A♦ A♣ 5♠", Category.FOUR_OF_A_KIND, (14, 5), "四条"),
        ("A♠ 2♠ 3♠ 4♠ 5♠", Category.STRAIGHT_FLUSH, (5,), "同花顺"),
        ("A♠ K♠ Q♠ J♠ 10♠", Category.STRAIGHT_FLUSH, (14,), "皇家同花顺"),
    ],
)
def test_five_card_categories(cards, category, ranks, name):
    hand = evaluate(cards)
    assert hand.value.category == category
    assert hand.value.tiebreakers == ranks
    assert hand.value.name == name


def test_selects_best_five_from_six_or_seven_cards():
    turn = evaluate("A♠ K♥ A♥ A♦ K♦ K♣")
    assert turn.value.category == Category.FULL_HOUSE
    assert turn.value.tiebreakers == (14, 13)

    river = evaluate("A♠ K♥ A♥ A♦ K♦ K♣ A♣")
    assert river.value.category == Category.FOUR_OF_A_KIND
    assert set(river.cards) >= {"A♠", "A♥", "A♦", "A♣"}
    assert len(river.cards) == 5


def test_kickers_and_straight_high_card_break_ties():
    board = "A♦ 8♣ 7♠ 4♥ 2♣"
    assert evaluate(f"A♥ K♣ {board}").value > evaluate(f"A♠ 9♦ {board}").value
    assert evaluate("2♠ 3♥ 4♦ 5♣ 6♠").value > evaluate("A♠ 2♥ 3♦ 4♣ 5♠").value
    assert evaluate("A♠ J♠ 8♠ 5♠ 3♠").value > evaluate("A♥ J♥ 8♥ 5♥ 2♥").value


def test_players_can_tie_using_only_the_board():
    board = "A♠ K♠ Q♠ J♠ 10♠"
    first = evaluate(f"2♥ 3♣ {board}")
    second = evaluate(f"4♦ 5♥ {board}")
    assert first.value == second.value
    assert set(first.cards) == set(second.cards) == set(board.split())


@pytest.mark.parametrize("cards", ["A♠ K♥", "A♠ K♥ A♠ 7♦ 8♣", "A♠ K♥ Z♠ 7♦ 8♣"])
def test_rejects_missing_duplicate_or_invalid_cards(cards):
    with pytest.raises(ValueError):
        evaluate(cards)
