#!/usr/bin/env python3
"""Interactive multiplayer hotseat Mille Bornes (2, 3, 4, or 6 players)."""

import sys
import engine
import init
import utils

VALID_PLAYER_COUNTS = ("2", "3", "4", "6")


def _parse_num_players(argv):
    if len(argv) not in (1, 2):
        print("Invalid number of arguments. Script takes 0 or 1 arguments [number of players].")
        print()
        sys.exit(1)
    if len(argv) == 2:
        if argv[1] in VALID_PLAYER_COUNTS:
            return int(argv[1])
        print("Invalid argument values. Correct syntax: python3 mb.py [2, 3, 4, 6].")
        sys.exit(1)
    while True:
        raw = input("Enter number of players (2, 3, 4, or 6): ").strip()
        print()
        if raw in VALID_PLAYER_COUNTS:
            return int(raw)
        utils.sound_bell()


def main():
    game_count = 0
    play_again = True
    initial_argv = list(sys.argv)

    while play_again:
        game_count += 1
        utils.clear_screen()
        print()
        print("Welcome to Mille Bornes!")
        print()
        num_players = _parse_num_players(initial_argv)
        initial_argv = [initial_argv[0]]  # Prompt on replay if user wants a different player count? Or reuse?

        hand_count, game_scores, teams, deck, label, player, goes_first = init.initialize_game(num_players)
        input(f"Player {goes_first + 1} goes first! Press Enter to continue. ")
        print()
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
                human_players=set(range(num_players)),
                pause_prompts=True,
                show_stats=False,
                clear=True,
                verbose=True,
                csv_export=False,
            )
            if max(game_scores) < 5000:
                input("Press Enter to continue. ")
            else:
                print()

        utils.sound_bell()
        _, winner_msg = engine.format_winner_message(teams, label, game_scores)
        print(winner_msg)
        print()
        print("Game Over.")
        print()

        play_again = engine._prompt_yes_no("Would you like to play again? (Y/N) ")
        print()
        if not play_again:
            print("Thank you for playing!")
            print()


if __name__ == "__main__":
    main()
