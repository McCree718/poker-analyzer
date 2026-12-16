"""Poker probabilities against uniformly random opponents."""

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from itertools import combinations
from random import Random

from core.evaluator import CARD_RANKS, EvaluatedHand, HandValue, evaluate_holdem


TABLE_SIMULATIONS = 50_000


@dataclass(frozen=True)
class BeatingHand:
    cards: tuple[str, str]
    value: HandValue


@dataclass(frozen=True)
class ShowdownResult:
    wins: int
    ties: int
    losses: int
    exact: bool
    beating_hands: tuple[BeatingHand, ...] = ()
    losing_categories: tuple[str, ...] = ()

    @property
    def total(self) -> int:
        return self.wins + self.ties + self.losses


@dataclass(frozen=True)
class CurrentTableResult:
    player_hand: EvaluatedHand
    category_counts: dict[str, int]
    total: int
    beating_categories: tuple[str, ...]
    available_cards: tuple[str, ...]
    opponent_categories: dict[tuple[str, str], str]


def _deals(remaining, board, opponents, exact, samples, rng):
    missing = 5 - len(board)
    if exact:
        for runout in combinations(remaining, missing):
            opponent_cards = (card for card in remaining if card not in runout)
            for opponent in combinations(opponent_cards, 2):
                yield board + runout, (opponent,)
    else:
        opponent_card_count = opponents * 2
        for _ in range(samples):
            dealt = rng.sample(remaining, opponent_card_count + missing)
            hands = tuple(
                (dealt[index], dealt[index + 1])
                for index in range(0, opponent_card_count, 2)
            )
            yield board + tuple(dealt[opponent_card_count:]), hands


def beating_category_names(values: Iterable[HandValue]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(value.name for value in sorted(set(values), reverse=True)))


def analyze_current_table(
    hole_cards: tuple[str, ...], board: tuple[str, ...]
) -> CurrentTableResult:
    """Count the possible categories of one opponent on the current board."""
    player_hand = evaluate_holdem(hole_cards, board)
    known = set(hole_cards + board)
    remaining = tuple(card for card in CARD_RANKS if card not in known)
    counts: Counter[str] = Counter()
    beating_values: set[HandValue] = set()
    opponent_categories = {}
    for first, second in combinations(remaining, 2):
        value = evaluate_holdem((first, second), board).value
        name = value.name
        counts[name] += 1
        opponent_categories[first, second] = name
        opponent_categories[second, first] = name
        if value > player_hand.value:
            beating_values.add(value)

    total = counts.total()
    return CurrentTableResult(
        player_hand,
        dict(counts),
        total,
        beating_category_names(beating_values),
        remaining,
        opponent_categories,
    )


def sample_table_categories(
    table: CurrentTableResult,
    opponents: int,
    *,
    samples: int = TABLE_SIMULATIONS,
    rng: Random | None = None,
) -> Iterator[dict[str, int] | None]:
    """Count each category held by any opponent once per deal."""
    cards_needed = 2 * opponents
    if opponents < 1 or cards_needed > len(table.available_cards):
        raise ValueError("剩余牌数不足以给这些对手发牌。")
    if samples < 1:
        raise ValueError("模拟次数必须大于零。")

    sampler = rng if rng is not None else Random()
    counts: Counter[str] = Counter()
    for trial in range(1, samples + 1):
        dealt = sampler.sample(table.available_cards, cards_needed)
        categories = {
            table.opponent_categories[dealt[index], dealt[index + 1]]
            for index in range(0, cards_needed, 2)
        }
        counts.update(categories)
        if trial % 2_000 == 0:
            yield None
    yield dict(counts)


def analyze_showdown(
    hole_cards: tuple[str, ...],
    board: tuple[str, ...],
    *,
    opponents: int = 1,
    samples: int = 10_000,
    rng: Random | None = None,
) -> Iterator[ShowdownResult | None]:
    """Yield control periodically, then yield the completed showdown result."""
    if len(hole_cards) != 2 or len(board) not in (0, 3, 4, 5):
        raise ValueError("需要两张手牌和零、三、四或五张公共牌。")
    known = hole_cards + board
    if any(card not in CARD_RANKS for card in known) or len(set(known)) != len(known):
        raise ValueError("已知牌必须是不同的有效扑克牌。")
    if samples < 1:
        raise ValueError("模拟次数必须大于零。")

    remaining = tuple(card for card in CARD_RANKS if card not in known)
    if opponents < 1 or opponents * 2 + (5 - len(board)) > len(remaining):
        raise ValueError("剩余牌数不足以给这些对手发牌并补齐公共牌。")
    exact = opponents == 1 and len(board) >= 4
    river = len(board) == 5
    river_cache: dict[tuple[str, ...], HandValue] | None = {} if river and not exact else None
    batch_size = max(1, 256 // opponents)
    wins = ties = losses = 0
    beating_hands = []
    losing_values: set[HandValue] = set()
    previous_board = None
    for count, (final_board, hands) in enumerate(
        _deals(remaining, board, opponents, exact, samples, rng or Random()), start=1
    ):
        if final_board != previous_board:
            player_value = evaluate_holdem(hole_cards, final_board).value
            previous_board = final_board
        beaten = tied = False
        for opponent in hands:
            if river_cache is None:
                opponent_value = evaluate_holdem(opponent, final_board).value
            else:
                key = tuple(sorted(opponent))
                opponent_value = river_cache.get(key)
                if opponent_value is None:
                    opponent_value = evaluate_holdem(opponent, final_board).value
                    river_cache[key] = opponent_value
            if opponent_value > player_value:
                beaten = True
                losing_values.add(opponent_value)
                if river and exact:
                    beating_hands.append(BeatingHand(opponent, opponent_value))
            elif opponent_value == player_value:
                tied = True

        if beaten:
            losses += 1
        elif tied:
            ties += 1
        else:
            wins += 1

        if count % batch_size == 0:
            yield None

    yield ShowdownResult(
        wins,
        ties,
        losses,
        exact,
        beating_hands=tuple(beating_hands),
        losing_categories=beating_category_names(losing_values),
    )


def analyze_heads_up(
    hole_cards: tuple[str, ...],
    board: tuple[str, ...],
    *,
    samples: int = 10_000,
    rng: Random | None = None,
) -> Iterator[ShowdownResult | None]:
    return analyze_showdown(hole_cards, board, samples=samples, rng=rng)
