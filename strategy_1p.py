#!/usr/bin/env python3
"""1-player card selection wrapper (delegates to shared strategy module)."""

import strategy


def discard(board, trip_length, teams, hand_scores, label, player, hands, delayed_action):
    """Prompt human player 0, or auto-select for AI players with a pause."""
    return strategy.discard(
        board,
        trip_length,
        teams,
        hand_scores,
        label,
        player,
        hands,
        delayed_action,
        auto=(player != 0),
        pause_on_auto=True,
        verbose=True,
    )
