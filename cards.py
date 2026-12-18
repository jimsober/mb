#!/usr/bin/env python3
"""Card dealing, validation, play execution, and delayed-action checks."""

import score
import utils

SAFETY_FOR_HAZARD = {
    "S ": "RW",
    "SL": "RW",
    "A ": "DA",
    "OG": "ET",
    "FT": "PP",
}

REMEDY_TO_HAZARD = {
    "G ": ("OG", "ET"),
    "ST": ("FT", "PP"),
    "RP": ("A ", "DA"),
}


def deal(num_players, draw_pile):
    """Deal 6 cards to each player from the top of draw_pile."""
    hands = [[] for _ in range(num_players)]
    for _ in range(6):
        for player in range(num_players):
            hands[player].append(draw_pile.pop(0))
    return hands


def draw_card(player, hands, draw_pile, quiet=False):
    """Draw one card from draw_pile into player's hand."""
    card = draw_pile.pop(0)
    hands[player].append(card)
    if not quiet:
        print(f"Player {player + 1}, you have drawn: {utils.colorize(card)}")
        print()
    return hands


def can_drive(team_board):
    """Return True if the team's battle pile / Right of Way allows driving."""
    return team_board[0] == "R " or (
        "RW" in team_board[3] and team_board[0] not in ("OG", "FT", "A ", "S ")
    )


def can_play_distance(team_board, team_score, trip_length, card):
    """Return True if `card` is a legal distance play for the team right now."""
    miles = score.score_card(card)
    if miles == 0 or team_score + miles > trip_length:
        return False
    if card == "2%" and team_board[2].count("2%") >= 2:
        return False
    if miles > 50 and team_board[1] == "SL" and "RW" not in team_board[3]:
        return False
    return can_drive(team_board)


def apply_safety_effects(team_board, safety_card):
    """Place a safety card in the team's safety area and clear matching hazards."""
    team_board[3].append(safety_card)
    if safety_card == "RW":
        if team_board[0] == "S ":
            team_board[0] = "R "
        if team_board[1] == "SL":
            team_board[1] = "EL"
    elif safety_card == "DA":
        if team_board[0] == "A ":
            team_board[0] = "RP"
    elif safety_card == "ET":
        if team_board[0] == "OG":
            team_board[0] = "G "
    elif safety_card == "PP":
        if team_board[0] == "FT":
            team_board[0] = "ST"


def valid_plays(teams, label, player, play_card, board, trip_length, hand_scores):
    """Return the list of valid play targets for `play_card` by `player`."""
    plays = ["Undo", "Discard Pile"]
    team_idx = utils.team(player, teams)
    my_board = board[team_idx]

    if play_card in utils.SAFETIES:
        plays.append("Safety Area")
    elif play_card == "R ":
        if my_board[0] not in ("R ", "OG", "FT", "A ") and "RW" not in my_board[3]:
            plays.append("Battle Pile")
    elif play_card in REMEDY_TO_HAZARD:
        req_hazard, blocking_safety = REMEDY_TO_HAZARD[play_card]
        if my_board[0] == req_hazard and blocking_safety not in my_board[3]:
            plays.append("Battle Pile")
    elif play_card == "EL":
        if my_board[1] == "SL" and "RW" not in my_board[3]:
            plays.append("Speed Pile")
    elif play_card == "SL":
        for i in range(len(teams)):
            if i != team_idx and board[i][1] != "SL" and "RW" not in board[i][3]:
                plays.append(f"{label} {i + 1} Speed Pile")
    elif play_card == "S ":
        for i in range(len(teams)):
            if i != team_idx and board[i][0] == "R " and "RW" not in board[i][3]:
                plays.append(f"{label} {i + 1} Battle Pile")
    elif play_card in ("OG", "FT", "A "):
        req_safety = SAFETY_FOR_HAZARD[play_card]
        for i in range(len(teams)):
            if i != team_idx and req_safety not in board[i][3] and can_drive(board[i]):
                plays.append(f"{label} {i + 1} Battle Pile")
    elif play_card in utils.DISTANCE_CARDS:
        if can_play_distance(my_board, hand_scores[team_idx], trip_length, play_card):
            plays.append("Distance Piles")

    return plays


def check_play_possible(hand_scores, board, hands, teams, trip_length):
    """Return True if any team can still play a safety or score miles in delayed action."""
    for team_idx, members in enumerate(teams):
        team_cards = {card for plr in members for card in hands[plr]}
        if not team_cards:
            continue
        if any(safety in team_cards for safety in utils.SAFETIES):
            return True

        eff_battle = board[team_idx][0]
        if eff_battle == "OG" and "G " in team_cards:
            eff_battle = "G "
        elif eff_battle == "FT" and "ST" in team_cards:
            eff_battle = "ST"
        elif eff_battle == "A " and "RP" in team_cards:
            eff_battle = "RP"

        if eff_battle not in ("R ", "OG", "FT", "A ") and "R " in team_cards and "RW" not in board[team_idx][3]:
            eff_battle = "R "

        eff_speed = board[team_idx][1]
        if eff_speed == "SL" and "EL" in team_cards:
            eff_speed = "EL"

        eff_board = [eff_battle, eff_speed, board[team_idx][2], board[team_idx][3]]
        for dist_card in utils.DISTANCE_CARDS:
            if dist_card in team_cards and can_play_distance(
                eff_board, hand_scores[team_idx], trip_length, dist_card
            ):
                return True
    return False


def _infer_default_option(plays, play_card, default_option):
    """Determine a sensible default option that exists in `plays`."""
    if len(plays) == 2:
        return "Discard Pile"
    if default_option in plays:
        return default_option
    if play_card in utils.DISTANCE_CARDS and "Distance Piles" in plays:
        return "Distance Piles"
    if play_card in utils.SAFETIES and "Safety Area" in plays:
        return "Safety Area"
    return ""


def _prompt_play_choice(plays, play_card, default_option):
    """Prompt an interactive player to pick one of `plays`."""
    print("These are the valid options:")
    for idx, option in enumerate(plays):
        print(f"{idx} - {option}")
    print()

    resolved_default = _infer_default_option(plays, play_card, default_option)
    while True:
        if resolved_default == "":
            raw_choice = input("Select one of the options above by number: ").strip()
        else:
            default_idx = plays.index(resolved_default)
            raw_choice = input(f"Select one of the options above by number [{default_idx}]: ").strip()
        print()
        if raw_choice == "":
            if resolved_default != "":
                return plays.index(resolved_default)
            utils.sound_bell()
            continue
        try:
            chosen = int(raw_choice)
            if 0 <= chosen < len(plays):
                return chosen
        except ValueError:
            pass
        utils.sound_bell()


def execute_play(
    teams,
    label,
    player,
    play_card,
    board,
    plays,
    play_num,
    hand_scores,
    hands,
    play_count,
    discard_pile,
):
    """Apply the chosen play action and return updated game state."""
    choice = plays[play_num]
    victim = -1
    undo = False
    draw_again = False
    team_idx = utils.team(player, teams)

    if choice == "Undo":
        hands[player].append(play_card)
        undo = True
    elif choice == "Discard Pile":
        discard_pile.append(play_card)
        play_count += 1
    elif choice == "Battle Pile":
        board[team_idx][0] = play_card
        play_count += 1
    elif choice == "Speed Pile":
        board[team_idx][1] = play_card
        play_count += 1
    elif choice == "Distance Piles":
        board[team_idx][2].append(play_card)
        play_count += 1
        hand_scores[team_idx] += score.score_card(play_card)
    elif choice == "Safety Area":
        apply_safety_effects(board[team_idx], play_card)
        play_count += 1
        draw_again = True
    else:
        for i in range(len(hand_scores)):
            if choice == f"{label} {i + 1} Battle Pile":
                board[i][0] = play_card
                victim = i
                play_count += 1
                break
            if choice == f"{label} {i + 1} Speed Pile":
                board[i][1] = play_card
                victim = i
                play_count += 1
                break

    return board, hand_scores, undo, draw_again, hands, victim, play_count, discard_pile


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
    auto=False,
    verbose=True,
):
    """Select (interactively or automatically) and apply a play."""
    if auto:
        resolved_default = _infer_default_option(plays, play_card, default_option)
        if resolved_default == "":
            resolved_default = "Discard Pile"
        if verbose:
            print("These are the valid options:")
            for idx, option in enumerate(plays):
                print(f"{idx} - {option}")
            print()
        play_num = plays.index(resolved_default)
    else:
        play_num = _prompt_play_choice(plays, play_card, default_option)

    return execute_play(
        teams,
        label,
        player,
        play_card,
        board,
        plays,
        play_num,
        hand_scores,
        hands,
        play_count,
        discard_pile,
    )
