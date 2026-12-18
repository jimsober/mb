#!/usr/bin/env python3
"""Scoring rules and round-end scoreboard for Mille Bornes."""

import utils

CARD_MILES = {
    "2%": 200,
    "1%": 100,
    "75": 75,
    "50": 50,
    "25": 25,
}


def score_card(play_card):
    """Return the mileage value of a card (0 for non-distance cards)."""
    return CARD_MILES.get(play_card, 0)


def calculate_hand_breakdown(
    teams,
    hand_scores,
    board,
    trip_completed,
    delayed_action,
    extension,
    cf_count,
):
    """Compute per-team score categories and hand totals without side effects."""
    n = len(teams)
    milestones = list(hand_scores)
    shut_out = [m == 0 for m in milestones]
    safeties = [len(board[i][3]) * 100 for i in range(n)]
    all4 = [300 if len(board[i][3]) == 4 else 0 for i in range(n)]
    coup_fourres = [cf_count[i] * 300 for i in range(n)]
    tripc = [400 if trip_completed[i] else 0 for i in range(n)]
    delayeda = [300 if (delayed_action and trip_completed[i]) else 0 for i in range(n)]
    safet = [300 if ("2%" not in board[i][2] and trip_completed[i]) else 0 for i in range(n)]
    ext = [200 if (extension and trip_completed[i]) else 0 for i in range(n)]
    single_scorer = shut_out.count(False) == 1
    shuto = [
        500 if (single_scorer and not shut_out[i] and trip_completed[i]) else 0
        for i in range(n)
    ]
    hand_total = [
        milestones[i]
        + safeties[i]
        + all4[i]
        + coup_fourres[i]
        + tripc[i]
        + delayeda[i]
        + safet[i]
        + ext[i]
        + shuto[i]
        for i in range(n)
    ]
    return {
        "milestones": milestones,
        "safeties": safeties,
        "all4_score": all4,
        "cf_score": coup_fourres,
        "tripc_score": tripc,
        "delayeda_score": delayeda,
        "safet_score": safet,
        "ext_score": ext,
        "shuto_score": shuto,
        "hand_total": hand_total,
    }


def print_score_table(teams, hand_scores, prev_game_scores, new_game_scores, breakdown):
    """Print the formatted end-of-hand score summary."""
    n = len(new_game_scores)
    if len(teams[0]) > 1:
        print(" " * 28, " ".join(f"   Team {i + 1}" for i in range(n)))
        for i in range(len(teams[0])):
            print(" " * 28, " ".join(f" Player {teams[j][i] + 1}" for j in range(n)))
    else:
        print(" " * 28, " ".join(f" Player {i + 1}" for i in range(n)))

    rows = [
        ("Brought forward:", prev_game_scores),
        ("Milestones:", breakdown["milestones"]),
        ("Safeties (@100):", breakdown["safeties"]),
        ("All 4 safeties played (300):", breakdown["all4_score"]),
        ("Coup-fourres (@300):", breakdown["cf_score"]),
        ("Trip completed (400):", breakdown["tripc_score"]),
        ("Delayed action (300):", breakdown["delayeda_score"]),
        ("Safe trip (300):", breakdown["safet_score"]),
        ("Extension (200):", breakdown["ext_score"]),
        ("Shut-out (500):", breakdown["shuto_score"]),
        ("Total for deal:", breakdown["hand_total"]),
        ("Combined total:", new_game_scores),
    ]
    for label, values in rows:
        print(f"{label:>28}", " ".join(f"{val:>8}" for val in values))
    print()


def score_hand(
    player,
    teams,
    hand_scores,
    game_scores,
    board,
    trip_length,
    trip_completed,
    delayed_action,
    extension,
    cf_count,
    game_count,
    hand_count,
    play_count,
    clear=True,
    draw_pile=None,
    discard_pile=None,
):
    """Score a completed hand, print the scoreboard, and return updated game_scores."""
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
        clear=clear,
    )
    prev_scores = list(game_scores)
    breakdown = calculate_hand_breakdown(
        teams,
        hand_scores,
        board,
        trip_completed,
        delayed_action,
        extension,
        cf_count,
    )
    for i in range(len(game_scores)):
        game_scores[i] += breakdown["hand_total"][i]
    print_score_table(teams, hand_scores, prev_scores, game_scores, breakdown)
    return game_scores
