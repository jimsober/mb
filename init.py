#!/usr/bin/env python3
"""Game and hand initialization for Mille Bornes."""

import random

_DECK_BASE_COUNTS = (
    ("ET", 1),
    ("PP", 1),
    ("DA", 1),
    ("RW", 1),
    ("G ", 6),
    ("ST", 6),
    ("RP", 6),
    ("EL", 6),
    ("R ", 14),
    ("2%", 4),
    ("1%", 12),
    ("75", 10),
    ("50", 10),
    ("25", 10),
)

_HAZARD_COUNTS_FULL = (
    ("OG", 3),
    ("FT", 3),
    ("A ", 3),
    ("SL", 4),
    ("S ", 5),
)

_HAZARD_COUNTS_REDUCED = (
    ("OG", 2),
    ("FT", 2),
    ("A ", 2),
    ("SL", 3),
    ("S ", 4),
)


def build_deck(num_players):
    """Build the standard 106-card (4/6p) or 101-card (2/3p) Mille Bornes deck."""
    hazard_counts = _HAZARD_COUNTS_FULL if num_players in (4, 6) else _HAZARD_COUNTS_REDUCED
    deck = {}
    idx = 0
    for card, count in _DECK_BASE_COUNTS + hazard_counts:
        for _ in range(count):
            deck[idx] = card
            idx += 1
    return deck


def initialize_game(num_players):
    """Initialize teams, scores, starting player, and deck for a new game."""
    hand_count = 0
    num_teams = 2 if num_players in (2, 4) else 3
    teams = [[] for _ in range(num_teams)]
    for plr in range(num_players):
        teams[plr % num_teams].append(plr)
    label = "Team" if len(teams[0]) > 1 else "Player"
    game_scores = [0] * num_teams
    player = -1
    goes_first = random.randint(0, num_players - 1)
    deck = build_deck(num_players)
    return hand_count, game_scores, teams, deck, label, player, goes_first


def initialize_hand(num_players, teams, deck, label, player, hand_count, goes_first):
    """Initialize piles, board state, and starting player for a new hand."""
    play_count = 0
    hand_count += 1
    draw_pile = list(deck.values()) if isinstance(deck, dict) else list(deck)
    random.shuffle(draw_pile)
    discard_pile = []
    num_teams = len(teams)
    hand_scores = [0] * num_teams
    board = [["", "", [], []] for _ in range(num_teams)]
    trip_completed = [False] * num_teams
    cf_count = [0] * num_teams
    trip_length = 1000 if num_players == 4 else 700
    extension = False
    delayed_action = False
    draw_again = False
    play_possible = True
    cf = False
    player = (goes_first + hand_count - 1) % num_players
    return (
        play_count,
        hand_count,
        hand_scores,
        board,
        draw_pile,
        discard_pile,
        trip_length,
        extension,
        delayed_action,
        trip_completed,
        player,
        draw_again,
        cf_count,
        cf,
        play_possible,
    )
