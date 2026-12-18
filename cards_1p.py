#!/usr/bin/env python3
"""1-player card draw and play helpers (delegates to shared cards module)."""

import cards
import utils


def draw_card(player, hands, draw_pile):
    """Draw a card, revealing it only to the human player (player 0)."""
    return cards.draw_card(player, hands, draw_pile, quiet=(player != 0))


def play(
    teams,
    label,
    player,
    play_card,
    board,
    plays,
    hand_scores,
    hands,
    default_option,
    play_count,
    discard_pile,
):
    """Prompt human player 0 or auto-execute AI player's selected play."""
    return cards.play(
        teams,
        label,
        player,
        play_card,
        board,
        plays,
        hand_scores,
        hands,
        default_option,
        play_count,
        discard_pile,
        auto=(player != 0),
        verbose=False,
    )
