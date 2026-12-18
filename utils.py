#!/usr/bin/env python3
"""Display, team lookup, and terminal utilities for Mille Bornes."""

import os
import sys

SAFETIES = ("ET", "DA", "PP", "RW")
HAZARDS = ("S ", "OG", "FT", "A ", "SL")
REMEDIES = ("R ", "G ", "ST", "RP", "EL")
DISTANCE_CARDS = ("2%", "1%", "75", "50", "25")

CARD_NAMES = {
    "ET": "Extra Tank",
    "PP": "Puncture-Proof",
    "DA": "Driving Ace",
    "RW": "Right of Way",
    "G ": "Gasoline",
    "ST": "Spare Tire",
    "RP": "Repairs",
    "EL": "End of Limit",
    "R ": "Roll",
    "OG": "Out of Gas",
    "FT": "Flat Tire",
    "A ": "Accident",
    "SL": "Speed Limit",
    "S ": "Stop",
    "2%": "200 miles",
    "1%": "100 miles",
    "75": "75 miles",
    "50": "50 miles",
    "25": "25 miles",
}


def clear_screen():
    """Clear the terminal screen when running in an interactive TTY."""
    if sys.stdout.isatty() and os.environ.get("TERM"):
        sys.stdout.write("\033[H\033[2J")
        sys.stdout.flush()


def show_hand(player, hands):
    """Print the cards currently in the given player's hand."""
    cards_str = " ".join(colorize(card) for card in hands[player])
    print(f"Player {player + 1} cards: {cards_str}")
    print()


def colorize(val):
    """Apply ANSI color codes to card tokens for terminal display."""
    if val in SAFETIES:
        return "\u001b[34m" + val + "\u001b[0m"
    if val in HAZARDS:
        return "\u001b[31m" + val.strip() + "\u001b[0m"
    if val in REMEDIES:
        return "\u001b[32m" + val.strip() + "\u001b[0m"
    return val


def format_piles(draw_pile, discard_pile):
    """Format an ASCII representation of the draw deck and discard pile."""
    deck_count = len(draw_pile) if draw_pile is not None else 0
    discard_count = len(discard_pile) if discard_pile is not None else 0

    deck_inner = " ### " if deck_count > 0 else "  -  "
    if discard_count > 0:
        top_card = discard_pile[-1]
        vis_len = len(top_card.strip())
        left_pad = (5 - vis_len) // 2
        right_pad = 5 - vis_len - left_pad
        discard_inner = (" " * left_pad) + colorize(top_card) + (" " * right_pad)
    else:
        discard_inner = "  -  "

    header = f" Deck ({deck_count})".ljust(15) + f"Discard ({discard_count})"
    top = " ┌─────┐       ┌─────┐"
    mid = f" │{deck_inner}│       │{discard_inner}│"
    bot = " └─────┘       └─────┘"
    return [header, top, mid, bot]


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
    draw_pile=None,
    discard_pile=None,
    show_stats=False,
    clear=True,
):
    """Render the current board state for all players/teams."""
    if clear:
        clear_screen()
    if show_stats:
        width = len(str(trip_length))
        print(f"         Games: {str(game_count).rjust(width)}")
        print(f"        Rounds: {str(hand_count).rjust(width)}")
        print(f"         Plays: {str(play_count).rjust(width)}")
    if draw_pile is not None or discard_pile is not None:
        for line in format_piles(draw_pile, discard_pile):
            print(line)
        print()
    print(f" Trip distance: {trip_length}")
    if extension:
        print("     Extension: \u001b[38;5;208mON\u001b[0m")
    if delayed_action:
        print("Delayed Action: \u001b[38;5;208mON\u001b[0m")

    if len(teams[0]) > 1:
        print(" " * 15, end=" ")
        print(" ".join(f"   Team {i + 1}" for i in range(len(teams))))
        for i in range(len(teams[0])):
            row = []
            for j in range(len(teams)):
                plr_num = teams[j][i]
                text = f" Player {plr_num + 1}"
                if plr_num == player:
                    text = "\u001b[38;5;208m" + text + "\u001b[0m"
                row.append(text)
            print(" " * 15, " ".join(row))
    else:
        row = []
        for i in range(len(hand_scores)):
            text = f" Player {i + 1}"
            if i == player:
                text = "\u001b[38;5;208m" + text + "\u001b[0m"
            row.append(text)
        print(" " * 15, " ".join(row))

    print(" Current score:", " ".join(f"{game_scores[i]:>8}" for i in range(len(hand_scores))))

    dist_cols = []
    for i in range(len(hand_scores)):
        two_huns = board[i][2].count("2%")
        prefix = "*" * two_huns
        cell = f"{prefix}{hand_scores[i]}"
        dist_cols.append(f"{cell:>8}")
    print("Distance Piles:", " ".join(dist_cols))

    battle_cols = []
    for i in range(len(hand_scores)):
        token = str(board[i][0])
        vis_len = len(token.strip())
        pad = " " * max(0, 8 - vis_len)
        battle_cols.append(f"{pad}{colorize(token)}")
    print("   Battle Pile:", " ".join(battle_cols))

    speed_cols = []
    for i in range(len(hand_scores)):
        token = str(board[i][1])
        vis_len = len(token.strip())
        pad = " " * max(0, 8 - vis_len)
        speed_cols.append(f"{pad}{colorize(token)}")
    print("    Speed Pile:", " ".join(speed_cols))

    safety_cols = []
    for i in range(len(hand_scores)):
        safeties = board[i][3]
        cf_stars = "*" * cf_count[i]
        vis_len = len(cf_stars) + (3 * len(safeties) - 1 if safeties else 0)
        pad = " " * max(0, 8 - vis_len)
        rendered = " ".join(colorize(str(s)) for s in safeties)
        if cf_stars and rendered:
            safety_cols.append(f"{pad}{cf_stars} {rendered}")
        elif cf_stars:
            safety_cols.append(f"{pad}{cf_stars}")
        else:
            safety_cols.append(f"{pad}{rendered}")
    print("   Safety Area:", " ".join(safety_cols))
    print()


def team(player, teams):
    """Return the team index containing `player`."""
    for idx, members in enumerate(teams):
        if player in members:
            return idx
    raise ValueError(f"Player {player} not found in teams {teams}")


def sound_bell():
    """Ring the terminal bell on interactive terminals."""
    if sys.stdout.isatty():
        sys.stdout.write("\a")
        sys.stdout.flush()
