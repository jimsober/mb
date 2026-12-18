#!/usr/bin/env python3
"""Automated computer-vs-computer Mille Bornes runner with CSV logging."""

import csv
import os
import sys
import engine
import init
import utils

VALID_PLAYER_COUNTS = ("2", "3", "4", "6")
CSV_HEADER = [
    "Go First Player",
    "Game Winner",
    "Game",
    "Round",
    "Team or Player",
    "Milestones",
    "Safeties",
    "All 4 safeties played",
    "Coup-fourres",
    "Trip completed",
    "Delayed action",
    "Safe trip",
    "Extension",
    "Shut-out",
    "Total for deal",
    "Combined total",
]


def _parse_args(argv):
    quiet = False
    args = [arg for arg in argv[1:] if arg not in ("-q", "--quiet")]
    if len(args) != len(argv) - 1:
        quiet = True

    if len(args) not in (0, 3):
        print(
            "Invalid number of arguments. Script takes 0 or 3 arguments "
            "[number of players, number of games, pause between hands flag (Y/N)] (plus optional --quiet)."
        )
        print()
        sys.exit(1)

    if len(args) == 3:
        try:
            num_games = int(args[1])
        except ValueError:
            num_games = 0
        if args[0] in VALID_PLAYER_COUNTS and num_games > 0 and args[2].upper() in ("N", "Y"):
            return int(args[0]), num_games, args[2].upper(), quiet
        print("Invalid argument values. Correct syntax: python3 mb_auto.py [2, 3, 4, 6] [>0] [Y, N] [--quiet].")
        sys.exit(1)

    while True:
        raw_players = input("Enter number of players (2, 3, 4, or 6): ").strip()
        print()
        if raw_players in VALID_PLAYER_COUNTS:
            num_players = int(raw_players)
            break
        utils.sound_bell()

    while True:
        raw_games = input("Enter number of games: ").strip()
        print()
        try:
            num_games = int(raw_games)
            if num_games > 0:
                break
        except ValueError:
            pass
        utils.sound_bell()

    while True:
        pause_flag = input("Pause between hands? (Y/N): ").strip().upper()
        print()
        if pause_flag in ("N", "Y"):
            break
        utils.sound_bell()

    return num_players, num_games, pause_flag, quiet


def _ensure_csv_header(csv_path):
    needs_header = not os.path.exists(csv_path) or os.path.getsize(csv_path) == 0
    if needs_header:
        with open(csv_path, "w", newline="") as csvfile:
            csv.writer(csvfile).writerow(CSV_HEADER)


def run_simulation(num_players, num_games, pause_flag="N", quiet=False, csv_export=True):
    """Run `num_games` automated games and return win counts by team index."""
    pause = pause_flag.upper() == "Y"
    verbose = not quiet
    clear_each_turn = pause and verbose
    csv_path = f"mb_{num_players}p_results.csv"

    if csv_export:
        _ensure_csv_header(csv_path)

    win_counts = {}
    for game_count in range(1, num_games + 1):
        hand_count, game_scores, teams, deck, label, player, goes_first = init.initialize_game(num_players)
        if not win_counts:
            win_counts = {i: 0 for i in range(len(teams))}

        if csv_export:
            with open(csv_path, "a", newline="") as csvfile:
                csv.writer(csvfile).writerow([str(goes_first + 1), "", str(game_count)])

        if clear_each_turn:
            utils.clear_screen()

        while max(game_scores) < 5000:
            hand_count, player, game_scores = engine.play_hand(
                num_players,
                teams,
                deck,
                label,
                player,
                hand_count,
                goes_first,
                game_count,
                game_scores,
                human_players=set(),
                pause_prompts=pause,
                show_stats=True,
                clear=clear_each_turn,
                verbose=verbose,
                csv_export=csv_export,
            )
            if pause and max(game_scores) < 5000:
                input("Press Enter to continue. ")
            elif verbose and max(game_scores) >= 5000:
                print()

        high_teams, winner_msg = engine.format_winner_message(teams, label, game_scores)
        for idx in high_teams:
            win_counts[idx] += 1

        if csv_export:
            if len(high_teams) == 1:
                winner_cell = f"{label} {high_teams[0] + 1}"
            elif len(high_teams) == 2:
                winner_cell = f"{label}s {high_teams[0] + 1} and {high_teams[1] + 1}"
            else:
                joined = ", ".join(str(idx + 1) for idx in high_teams[:-1])
                winner_cell = f"{label}s {joined} and {high_teams[-1] + 1}"
            with open(csv_path, "a", newline="") as csvfile:
                csv.writer(csvfile).writerow(["", winner_cell, str(game_count)])

        if verbose:
            print(winner_msg)
            print()
            print("Game Over.")
            print()
        if pause and game_count < num_games:
            input("Press Enter to continue. ")

    return win_counts


def main():
    utils.clear_screen()
    print()
    print("Welcome to Mille Bornes!")
    print()
    num_players, num_games, pause_flag, quiet = _parse_args(sys.argv)
    win_counts = run_simulation(num_players, num_games, pause_flag=pause_flag, quiet=quiet, csv_export=True)
    if quiet or num_games > 1:
        label = "Team" if num_players in (4, 6) else "Player"
        summary = ", ".join(f"{label} {k + 1}: {v}" for k, v in sorted(win_counts.items()))
        print(f"Completed {num_games} games ({num_players} players). Wins: {summary}")


if __name__ == "__main__":
    main()
