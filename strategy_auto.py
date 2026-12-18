#!/usr/bin/env python3
"""Automated card selection wrapper (delegates to shared strategy module)."""

import strategy


def discard(board, trip_length, teams, hand_scores, label, player, hands, delayed_action, verbose=True):
    """Automatically select the recommended card without interactive prompts."""
    return strategy.discard(
        board,
        trip_length,
        teams,
        hand_scores,
        label,
        player,
        hands,
        delayed_action,
        auto=True,
        pause_on_auto=False,
        verbose=verbose,
    )
