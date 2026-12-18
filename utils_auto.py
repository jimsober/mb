#!/usr/bin/env python3
"""Automated game display helper (delegates to shared utils module)."""

import utils


def show_board(
    player,
    teams,
    game_count,
    play_count,
    hand_count,
    hand_scores,
    game_scores,
    board,
    trip_length,
    extension,
    delayed_action,
    cf_count,
    draw_pile,
    discard_pile,
    clear=True,
):
    """Render the automated-game board with game/round/pile statistics."""
    utils.show_board(
        player,
        teams,
        game_count,
        play_count,
        hand_count,
        hand_scores,
        game_scores,
        board,
        trip_length,
        extension,
        delayed_action,
        cf_count,
        draw_pile=draw_pile,
        discard_pile=discard_pile,
        show_stats=True,
        clear=clear,
    )
