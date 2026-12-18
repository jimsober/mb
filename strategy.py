#!/usr/bin/env python3
"""AI heuristics, default-move suggestions, and human card selection."""

import cards
import score
import utils


def offense(trip_length, hand_scores, teams, board, player, unique_cards, default_card, default_option):
    """Choose the best offensive play (Roll, Distance, Remedy, or Safety)."""
    my_team = utils.team(player, teams)
    my_board = board[my_team]
    my_score = hand_scores[my_team]

    # Roll
    if (
        "R " in unique_cards
        and my_board[0] not in ("R ", "OG", "FT", "A ")
        and "RW" not in my_board[3]
    ):
        return "R ", "Battle Pile"

    # Distance Piles (when driving unrestricted or protected by Right of Way)
    if cards.can_drive(my_board) and (my_board[1] != "SL" or "RW" in my_board[3]):
        for dist_card in utils.DISTANCE_CARDS:
            if dist_card in unique_cards and cards.can_play_distance(
                my_board, my_score, trip_length, dist_card
            ):
                return dist_card, "Distance Piles"

    # Under Speed Limit while driving: clear limit if holding >50 distance card, else play 50/25
    if my_board[0] == "R " and my_board[1] == "SL" and "RW" not in my_board[3]:
        has_big_distance = any(
            dist_card in unique_cards
            and cards.can_play_distance(
                [my_board[0], "EL", my_board[2], my_board[3]], my_score, trip_length, dist_card
            )
            for dist_card in ("2%", "1%", "75")
        )
        if "EL" in unique_cards and has_big_distance:
            return "EL", "Speed Pile"
        for small_card in ("50", "25"):
            if small_card in unique_cards and cards.can_play_distance(
                my_board, my_score, trip_length, small_card
            ):
                return small_card, "Distance Piles"

    # Remedies
    if my_board[0] == "OG" and "G " in unique_cards and "ET" not in my_board[3]:
        return "G ", "Battle Pile"
    if my_board[0] == "FT" and "ST" in unique_cards and "PP" not in my_board[3]:
        return "ST", "Battle Pile"
    if my_board[0] == "A " and "RP" in unique_cards and "DA" not in my_board[3]:
        return "RP", "Battle Pile"
    if my_board[1] == "SL" and "EL" in unique_cards and "RW" not in my_board[3]:
        return "EL", "Speed Pile"

    # Safeties (played proactively when fixing an active hazard or limit)
    if my_board[0] == "OG" and "ET" in unique_cards:
        return "ET", "Safety Area"
    if my_board[0] == "FT" and "PP" in unique_cards:
        return "PP", "Safety Area"
    if my_board[0] == "A " and "DA" in unique_cards:
        return "DA", "Safety Area"
    if (my_board[0].strip() in ("", "S", "G", "ST", "RP") or my_board[1] == "SL") and "RW" in unique_cards:
        return "RW", "Safety Area"

    return default_card, default_option


def select_hazard(hazard, player, unique_cards, teams, label, board, hand_scores, default_card, default_option):
    """Choose the highest-scoring valid opponent target for `hazard`."""
    if hazard not in unique_cards:
        return default_card, default_option

    my_team = utils.team(player, teams)
    pile_name = "Speed Pile" if hazard == "SL" else "Battle Pile"
    opp_scores = {}

    for i in range(len(teams)):
        if i == my_team:
            continue
        if hazard == "SL":
            valid = board[i][1] != "SL" and "RW" not in board[i][3]
        elif hazard == "S ":
            valid = board[i][0] == "R " and "RW" not in board[i][3]
        else:
            req_safety = cards.SAFETY_FOR_HAZARD[hazard]
            valid = req_safety not in board[i][3] and cards.can_drive(board[i])
        if valid:
            opp_scores[i] = hand_scores[i]

    if not opp_scores:
        return default_card, default_option

    if len(opp_scores) == 1:
        target_team = next(iter(opp_scores))
    elif len(set(opp_scores.values())) == 1:
        next_team = (my_team + 1) % len(teams)
        target_team = next_team if next_team in opp_scores else next(iter(opp_scores))
    else:
        target_team = max(opp_scores, key=opp_scores.get)

    return hazard, f"{label} {target_team + 1} {pile_name}"


def OG_hazard(player, unique_cards, teams, label, board, hand_scores, default_card, default_option):
    return select_hazard("OG", player, unique_cards, teams, label, board, hand_scores, default_card, default_option)


def FT_hazard(player, unique_cards, teams, label, board, hand_scores, default_card, default_option):
    return select_hazard("FT", player, unique_cards, teams, label, board, hand_scores, default_card, default_option)


def A_hazard(player, unique_cards, teams, label, board, hand_scores, default_card, default_option):
    return select_hazard("A ", player, unique_cards, teams, label, board, hand_scores, default_card, default_option)


def S_hazard(player, unique_cards, teams, label, board, hand_scores, default_card, default_option):
    return select_hazard("S ", player, unique_cards, teams, label, board, hand_scores, default_card, default_option)


def SL_hazard(player, unique_cards, teams, label, board, hand_scores, default_card, default_option):
    return select_hazard("SL", player, unique_cards, teams, label, board, hand_scores, default_card, default_option)


def defense(hand_scores, label, teams, board, player, unique_cards, default_card, default_option):
    """Choose a hazard play, preferring hazards whose safety cannot be Coup-Fourred."""
    if default_option != "":
        return default_card, default_option

    known_safeties = []
    preferred_hazards = []
    remaining_hazards = ["A ", "OG", "FT", "S ", "SL"]

    for team_board in board:
        known_safeties.extend(team_board[3])
    for card in unique_cards:
        if card in utils.SAFETIES:
            known_safeties.append(card)

    for safety in known_safeties:
        if safety == "RW":
            for h in ("S ", "SL"):
                if h in remaining_hazards:
                    preferred_hazards.append(h)
                    remaining_hazards.remove(h)
        elif safety == "DA" and "A " in remaining_hazards:
            preferred_hazards.append("A ")
            remaining_hazards.remove("A ")
        elif safety == "ET" and "OG" in remaining_hazards:
            preferred_hazards.append("OG")
            remaining_hazards.remove("OG")
        elif safety == "PP" and "FT" in remaining_hazards:
            preferred_hazards.append("FT")
            remaining_hazards.remove("FT")

    for hazard in preferred_hazards + remaining_hazards:
        default_card, default_option = select_hazard(
            hazard, player, unique_cards, teams, label, board, hand_scores, default_card, default_option
        )
        if default_option != "":
            break

    return default_card, default_option


def _choose_discard(hands, board, trip_length, teams, hand_scores, player, unique_cards):
    """Pick the least useful card in `hands[player]` to discard."""
    my_team = utils.team(player, teams)
    my_hand = hands[player]
    my_safeties = set(board[my_team][3]) | set(my_hand)

    # Hazards neutralized because all opponents already have the matching safety
    opp_teams = [i for i in range(len(teams)) if i != my_team]
    hazard_to_safety = (("S ", "RW"), ("SL", "RW"), ("OG", "ET"), ("FT", "PP"), ("A ", "DA"))
    for hazard, safety in hazard_to_safety:
        if hazard in unique_cards and all(safety in board[opp][3] for opp in opp_teams):
            return hazard

    # Remedies made redundant by own safeties
    if "RW" in my_safeties:
        if "R " in unique_cards:
            return "R "
        if "EL" in unique_cards:
            return "EL"
    if "ET" in my_safeties and "G " in unique_cards:
        return "G "
    if "PP" in my_safeties and "ST" in unique_cards:
        return "ST"
    if "DA" in my_safeties and "RP" in unique_cards:
        return "RP"

    # Unplayable excess 200-mile cards or distance cards exceeding remaining trip distance
    if board[my_team][2].count("2%") + my_hand.count("2%") > 2:
        return "2%"
    remaining = trip_length - hand_scores[my_team]
    for dist_card in utils.DISTANCE_CARDS:
        if dist_card in unique_cards and score.score_card(dist_card) > remaining:
            return dist_card

    # Duplicate hazards, then duplicate remedies
    for group in (utils.HAZARDS, utils.REMEDIES):
        dupes = {card: my_hand.count(card) for card in unique_cards if card in group}
        if dupes:
            max_count = max(dupes.values())
            if max_count > 1:
                for card in unique_cards:
                    if dupes.get(card) == max_count:
                        return card

    # Smallest distance card
    for dist_card in reversed(utils.DISTANCE_CARDS):
        if dist_card in unique_cards:
            return dist_card

    return my_hand[-1]


def defaults(hands, board, trip_length, teams, hand_scores, label, player, unique_cards, delayed_action):
    """Recommend `(default_card, default_option)` for `player`."""
    default_card = ""
    default_option = ""
    my_team = utils.team(player, teams)
    end_is_near = delayed_action
    walk_off = False

    for i in range(len(hand_scores)):
        remaining = trip_length - hand_scores[i]
        if i == my_team:
            usable_values = {
                score.score_card(card)
                for card in hands[player]
                if card in utils.DISTANCE_CARDS and not (card == "2%" and board[i][2].count("2%") >= 2)
            }
            if remaining in usable_values:
                end_is_near = True
                walk_off = True
        else:
            possible_opp = (100, 75, 50, 25) if board[i][2].count("2%") >= 2 else (200, 100, 75, 50, 25)
            if remaining in possible_opp:
                end_is_near = True

    if end_is_near:
        for safety in ("RW", "DA", "ET", "PP"):
            if safety in unique_cards:
                default_card = safety
                default_option = "Safety Area"
                break

    if default_card == "" and walk_off:
        default_card, default_option = offense(
            trip_length, hand_scores, teams, board, player, unique_cards, default_card, default_option
        )

    if default_card == "":
        default_card, default_option = defense(
            hand_scores, label, teams, board, player, unique_cards, default_card, default_option
        )

    if default_card == "":
        default_card, default_option = offense(
            trip_length, hand_scores, teams, board, player, unique_cards, default_card, default_option
        )

    if default_card == "":
        default_option = "Discard Pile"
        default_card = _choose_discard(hands, board, trip_length, teams, hand_scores, player, unique_cards)

    return default_card, default_option


def _normalize_card_input(raw_card, default_card):
    """Normalize user card entry, supporting 1-char codes and '100'/'200' aliases."""
    token = raw_card.strip()
    if token == "":
        return default_card
    if token == "200":
        return "2%"
    if token == "100":
        return "1%"
    token = token.upper()
    if len(token) == 1:
        token = token + " "
    return token


def _unique_in_order(hand):
    unique = []
    for card in hand:
        if card not in unique:
            unique.append(card)
    return unique


def discard(
    board,
    trip_length,
    teams,
    hand_scores,
    label,
    player,
    hands,
    delayed_action,
    auto=False,
    pause_on_auto=False,
    verbose=True,
):
    """Select a card from `hands[player]` (interactively or via defaults)."""
    unique_cards = _unique_in_order(hands[player])
    default_card, default_option = defaults(
        hands, board, trip_length, teams, hand_scores, label, player, unique_cards, delayed_action
    )

    if len(unique_cards) == 1:
        play_card = unique_cards[0]
        hands[player].remove(play_card)
        if not auto:
            input(f"Player {player + 1}, your selection is {utils.colorize(play_card)}. Press Enter to continue. ")
            print()
        elif pause_on_auto and verbose:
            print(
                f"Player {player + 1} has selected to play {utils.colorize(play_card)} to {default_option}."
            )
            print()
            input("Press Enter to continue. ")
            print()
    elif auto:
        play_card = default_card
        hands[player].remove(play_card)
        if verbose:
            if pause_on_auto:
                print(
                    f"Player {player + 1} has selected to play {utils.colorize(play_card)} to {default_option}."
                )
                print()
                input("Press Enter to continue. ")
                print()
            else:
                print(f"Player {player + 1}, you have selected: {utils.colorize(play_card)}")
                print()
    else:
        while True:
            choices_str = " ".join(utils.colorize(card) for card in unique_cards)
            prompt = f"Player {player + 1}, select a card from [ {choices_str} ] [{utils.colorize(default_card)}]: "
            play_card = _normalize_card_input(input(prompt), default_card)
            if play_card in hands[player]:
                hands[player].remove(play_card)
                if play_card != default_card:
                    default_option = ""
                break
            utils.sound_bell()
            print()
        print()
        print(f"Player {player + 1}, you have selected: {utils.colorize(play_card)}")
        print()

    return hands, play_card, default_option
