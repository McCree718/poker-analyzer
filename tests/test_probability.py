from math import comb
from random import Random

import pytest

from core.probability import (
    analyze_current_table,
    analyze_heads_up,
    analyze_showdown,
    sample_table_categories,
)


def calculate(hole_cards, board, **options):
    results = [step for step in analyze_heads_up(hole_cards, board, **options) if step is not None]
    assert len(results) == 1
    return results[0]


def test_river_counts_against_four_aces_and_lists_all_beating_combinations():
    result = calculate(("Q♥", "J♥"), ("2♠", "2♥", "2♦", "2♣", "K♣"))
    assert result.exact
    assert (result.wins, result.ties, result.losses) == (0, 820, 170)
    assert result.total == 990
    hands = {frozenset(hand.cards) for hand in result.beating_hands}
    assert len(hands) == result.losses
    assert all(any(card.startswith("A") for card in hand) for hand in hands)
    assert all(hand.value.name == "四条" for hand in result.beating_hands)
    assert result.losing_categories == ("四条",)


def test_three_opponent_river_loss_matches_non_replacement_probability():
    result = next(
        step
        for step in analyze_showdown(
            ("Q♥", "J♥"), ("2♠", "2♥", "2♦", "2♣", "K♣"), opponents=3, rng=Random(27)
        )
        if step is not None
    )
    expected_loss = 1 - comb(41, 6) / comb(45, 6)
    assert not result.exact
    assert result.wins == 0
    assert result.losses / result.total == pytest.approx(expected_loss, abs=0.015)


def test_multiway_tie_requires_nobody_to_beat_the_player():
    class FixedDeals(Random):
        deals = iter(
            [
                ["3♠", "3♥", "4♠", "4♥", "5♠", "5♥"],
                ["K♠", "3♥", "4♠", "4♥", "5♠", "5♥"],
                ["K♠", "3♥", "A♠", "4♥", "5♠", "5♥"],
            ]
        )

        def sample(self, population, k):
            deal = next(self.deals)
            assert len(set(deal)) == k and set(deal) <= set(population)
            return deal

    result = next(
        step
        for step in analyze_showdown(
            ("K♥", "J♥"), ("2♠", "2♥", "2♦", "2♣", "9♣"),
            opponents=3, samples=3, rng=FixedDeals(),
        )
        if step is not None
    )
    assert (result.wins, result.ties, result.losses) == (1, 1, 1)


def test_royal_flush_on_board_ties_against_every_river_hand():
    result = calculate(("2♣", "3♦"), ("A♠", "K♠", "Q♠", "J♠", "10♠"))
    assert (result.wins, result.ties, result.losses) == (0, 990, 0)
    assert not result.beating_hands


def test_flop_threats_only_include_categories_that_are_already_possible():
    result = analyze_current_table(("A♠", "A♥"), ("K♣", "7♦", "2♠"))
    assert result.beating_categories == ("三条", "两对")
    assert result.total == 1081
    assert 0 < result.category_counts["一对"] < result.total
    assert result.category_counts["三条"] == 9
    assert result.category_counts["两对"] == 27
    assert sum(result.category_counts.values()) == result.total


def test_own_royal_flush_is_excluded_for_one_or_many_opponents():
    result = analyze_current_table(("A♥", "K♥"), ("Q♥", "J♥", "10♥"))
    assert not result.beating_categories
    assert result.player_hand.value.name == "皇家同花顺"
    assert "皇家同花顺" not in result.category_counts
    simulated = list(sample_table_categories(result, 3, samples=100, rng=Random(27)))
    assert len(simulated) == 1
    assert "皇家同花顺" not in simulated[0]


def test_shared_royal_flush_is_counted_once_per_deal():
    result = analyze_current_table(("2♣", "3♦"), ("A♠", "K♠", "Q♠", "J♠", "10♠"))
    assert result.total == 990
    assert result.category_counts == {"皇家同花顺": 990}
    simulated = list(sample_table_categories(result, 9, samples=10, rng=Random(27)))
    assert simulated == [{"皇家同花顺": 10}]


def test_three_opponents_increase_chance_someone_has_quads():
    table = analyze_current_table(("Q♥", "J♥"), ("2♠", "2♥", "2♦"))
    assert table.category_counts["四条"] / table.total == pytest.approx(2 / 47)
    counts = None
    for step in sample_table_categories(table, 3, samples=20_000, rng=Random(27)):
        if step is not None:
            counts = step
    assert counts is not None
    assert counts["四条"] / 20_000 == pytest.approx(6 / 47, abs=0.008)


def test_turn_enumerates_every_distinct_opponent_and_river_deal():
    result = calculate(("A♥", "K♥"), ("Q♥", "J♥", "10♥", "2♣"))
    assert result.exact
    assert (result.wins, result.ties, result.losses) == (45_540, 0, 0)
    assert not result.losing_categories


def test_flopped_broadway_can_lose_to_a_flush_at_showdown():
    hole_cards = ("A♠", "K♠")
    board = ("Q♣", "J♣", "10♥")
    table = analyze_current_table(hole_cards, board)
    assert not table.beating_categories
    assert table.category_counts["顺子"] == 37
    assert "同花" not in table.category_counts

    result = calculate(hole_cards, board, samples=2_000, rng=Random(27))
    assert result.losses > 0
    assert "同花" in result.losing_categories
    assert "顺子" not in result.losing_categories


@pytest.mark.parametrize("board", [(), ("Q♥", "J♥", "10♥")])
def test_early_stages_sample_legal_deals(board):
    result = calculate(("A♥", "K♥"), board, samples=500, rng=Random(27))
    assert not result.exact
    assert result.total == 500
    if board:
        assert result.wins == result.total
    else:
        assert result.wins > 0 and result.losses > 0


@pytest.mark.parametrize("board", [("2♣",), ("A♥", "Q♣", "2♠")])
def test_analysis_rejects_incomplete_stages_and_duplicate_cards(board):
    with pytest.raises(ValueError):
        calculate(("A♥", "K♥"), board)
