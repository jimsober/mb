#!/usr/bin/env python3
"""Automated scoring with CSV export (delegates calculation/printing to score)."""

import csv
import score


def write_csv_rows(num_players, game_count, hand_count, teams, breakdown, game_scores):
    """Append per-team hand breakdown rows to the results CSV file."""
    row_label = "Team" if len(teams[0]) > 1 else "Player"
    with open(f"mb_{num_players}p_results.csv", "a", newline="") as csvfile:
        writer = csv.writer(csvfile)
        for i in range(len(teams)):
            writer.writerow(
                [
                    "",
                    "",
                    str(game_count),
                    str(hand_count),
                    f"{row_label} {i + 1}",
                    str(breakdown["milestones"][i]),
                    str(breakdown["safeties"][i]),
                    str(breakdown["all4_score"][i]),
                    str(breakdown["cf_score"][i]),
                    str(breakdown["tripc_score"][i]),
                    str(breakdown["delayeda_score"][i]),
                    str(breakdown["safet_score"][i]),
                    str(breakdown["ext_score"][i]),
                    str(breakdown["shuto_score"][i]),
                    str(breakdown["hand_total"][i]),
                    str(game_scores[i]),
                ]
            )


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
    num_players,
    clear=True,
    verbose=True,
    draw_pile=None,
    discard_pile=None,
):
    """Score a hand, optionally print breakdown, and append per-team results to CSV."""
    breakdown = score.calculate_hand_breakdown(
        teams,
        hand_scores,
        board,
        trip_completed,
        delayed_action,
        extension,
        cf_count,
    )
    if verbose:
        score.score_hand(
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
            clear=clear,
            draw_pile=draw_pile,
            discard_pile=discard_pile,
        )
    else:
        for i in range(len(game_scores)):
            game_scores[i] += breakdown["hand_total"][i]

    write_csv_rows(num_players, game_count, hand_count, teams, breakdown, game_scores)
    return game_scores
