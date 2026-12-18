#!/usr/bin/env python3
"""Automated play helper (delegates to shared cards module)."""

import cards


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
    verbose=True,
):
    """Automatically select and apply the strategy's default play."""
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
        auto=True,
        verbose=verbose,
    )
