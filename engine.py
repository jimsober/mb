#!/usr/bin/env python3
"""Shared Mille Bornes game loop used by mb.py, mb1p.py, and mb_auto.py."""

import cards
import init
import score
import score_auto
import strategy
import utils
import utils_auto


def _prompt_yes_no(prompt):
    """Prompt until user enters Y or N (case-insensitive) and return True for Y."""
    while True:
        answer = input(prompt).strip().upper()
        if answer == "Y":
            return True
        if answer == "N":
            return False
        utils.sound_bell()
        print()


def _should_ai_extend(player, teams, hands, hand_scores, game_scores):
    """Decide whether an AI player should extend a 700-mile hand to 1000 miles."""
    my_team = utils.team(player, teams)
    miles_in_hand = sum(score.score_card(c) for c in hands[player])
    close_hand = any(hand_scores[i] >= 500 for i in range(len(teams)) if i != my_team)
    close_game = any(game_scores[i] >= 4000 for i in range(len(teams)) if i != my_team)
    return (miles_in_hand >= 200 and not close_hand) or close_game


def _render_board(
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
    show_stats,
    clear,
):
    if show_stats:
        utils_auto.show_board(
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
            clear=clear,
        )
    else:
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


def _handle_coup_fourre(
    player,
    victim,
    play_card,
    teams,
    hands,
    board,
    cf_count,
    play_count,
    draw_pile,
    human_players,
    game_count,
    hand_count,
    hand_scores,
    game_scores,
    trip_length,
    extension,
    delayed_action,
    discard_pile,
    show_stats,
    clear,
    pause_prompts,
    verbose,
):
    """Check and optionally execute a Coup Fourre response by the victim's team."""
    req_safety = cards.SAFETY_FOR_HAZARD.get(play_card)
    if req_safety is None:
        return False, player, play_count

    responder = None
    for plr in teams[victim]:
        if req_safety in hands[plr]:
            responder = plr
            break
    if responder is None:
        return False, player, play_count

    responder_is_human = responder in human_players
    if responder_is_human:
        utils.sound_bell()
        if verbose:
            _render_board(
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
                show_stats,
                clear,
            )
        hazard_name = utils.CARD_NAMES.get(play_card, play_card.strip())
        safety_name = utils.CARD_NAMES.get(req_safety, req_safety)
        respond = _prompt_yes_no(
            f"Player {responder + 1}, Player {player + 1} played {hazard_name}! "
            f"Respond with Coup Fourre ({safety_name})? (Y/N): "
        )
        print()
        if not respond:
            return False, player, play_count

    if verbose or human_players:
        utils.sound_bell()
    player = responder
    cf_count[victim] += 1
    play_count += 1
    hands[player].remove(req_safety)
    cards.apply_safety_effects(board[victim], req_safety)

    if verbose or human_players:
        _render_board(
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
            show_stats,
            clear,
        )
    if pause_prompts:
        input(f"Player {player + 1} scores a Coup Fourre!!! Press Enter to continue. ")
        print()
    elif verbose:
        print(f"Player {player + 1} scores a Coup Fourre!!!")
        print()

    if draw_pile:
        hands = cards.draw_card(
            player,
            hands,
            draw_pile,
            quiet=not (responder_is_human or (not human_players and verbose)),
        )

    return True, player, play_count


def play_hand(
    num_players,
    teams,
    deck,
    label,
    player,
    hand_count,
    goes_first,
    game_count,
    game_scores,
    human_players=None,
    pause_prompts=True,
    show_stats=False,
    clear=True,
    verbose=True,
    csv_export=False,
):
    """Play one complete hand and return `(hand_count, player, game_scores)`."""
    if human_players is None:
        human_players = set(range(num_players))

    (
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
    ) = init.initialize_hand(num_players, teams, deck, label, player, hand_count, goes_first)

    hands = cards.deal(num_players, draw_pile)
    has_human = bool(human_players)
    pause_on_ai = has_human and pause_prompts

    continue_turn = True
    while continue_turn:
        if all(len(h) == 0 for h in hands):
            if verbose or has_human:
                utils.sound_bell()
            if pause_prompts:
                input("All players are out of cards so the hand is over. Press Enter to continue. ")
                print()
            elif verbose:
                print("All players are out of cards so the hand is over.")
                print()
            break

        if delayed_action:
            play_possible = cards.check_play_possible(hand_scores, board, hands, teams, trip_length)
            if not play_possible:
                if verbose or has_human:
                    utils.sound_bell()
                if pause_prompts:
                    input(
                        f"Player {player + 1}, there are no remaining plays by any player so the hand is over. "
                        "Press Enter to continue. "
                    )
                    print()
                elif verbose:
                    print("There are no remaining plays by any player so the hand is over.")
                    print()
                break

        if len(hands[player]) == 0:
            player = (player + 1) % num_players
            continue

        is_human = player in human_players
        show_active_hand = is_human or (not has_human and verbose)
        team_idx = utils.team(player, teams)

        if verbose or is_human:
            _render_board(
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
                show_stats,
                clear,
            )
            if show_active_hand:
                utils.show_hand(player, hands)
            if (draw_again or cf) and not trip_completed[team_idx]:
                utils.sound_bell()
                msg = f"Player {player + 1}, draw again!" if draw_pile else f"Player {player + 1}, play again!"
                print(msg)
                print()

        draw_again = False
        cf = False

        if draw_pile:
            if is_human and pause_prompts:
                input(f"Player {player + 1}, press Enter to draw a card. ")
                print()
            hands = cards.draw_card(player, hands, draw_pile, quiet=not show_active_hand)
        elif not delayed_action:
            delayed_action = True
            if verbose or has_human:
                utils.sound_bell()
            if verbose or has_human:
                print("There are no more cards in the draw pile. Delayed action!")
                print()
            if pause_prompts:
                input("Press Enter to continue. ")
                print()
            play_possible = cards.check_play_possible(hand_scores, board, hands, teams, trip_length)
            if not play_possible:
                if pause_prompts:
                    input("There are no remaining plays by any player so the hand is over. Press Enter to continue. ")
                    print()
                elif verbose:
                    print("There are no remaining plays by any player so the hand is over.")
                    print()
                break
            if verbose or is_human:
                _render_board(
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
                    show_stats,
                    clear,
                )
                if show_active_hand:
                    utils.show_hand(player, hands)

        victim = -1
        play_card = ""
        undo = True
        while undo:
            hands, play_card, default_option = strategy.discard(
                board,
                trip_length,
                teams,
                hand_scores,
                label,
                player,
                hands,
                delayed_action,
                auto=not is_human,
                pause_on_auto=pause_on_ai,
                verbose=(verbose or has_human),
            )
            plays = cards.valid_plays(teams, label, player, play_card, board, trip_length, hand_scores)
            board, hand_scores, undo, draw_again, hands, victim, play_count, discard_pile = cards.play(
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
                auto=not is_human,
                verbose=(not has_human and verbose),
            )
            if undo and (verbose or is_human):
                _render_board(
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
                    show_stats,
                    clear,
                )
                if show_active_hand:
                    utils.show_hand(player, hands)

        if victim != -1:
            cf, player, play_count = _handle_coup_fourre(
                player,
                victim,
                play_card,
                teams,
                hands,
                board,
                cf_count,
                play_count,
                draw_pile,
                human_players,
                game_count,
                hand_count,
                hand_scores,
                game_scores,
                trip_length,
                extension,
                delayed_action,
                discard_pile,
                show_stats,
                clear,
                pause_prompts,
                verbose,
            )
        else:
            if hand_scores[team_idx] == trip_length and trip_length == 1000:
                trip_completed[team_idx] = True
                continue_turn = False
                if verbose or has_human:
                    utils.sound_bell()
                if verbose or has_human:
                    _render_board(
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
                        show_stats,
                        clear,
                    )
                    if is_human or not has_human:
                        print(f"{label} {team_idx + 1}, you have completed 1000 miles!")
                    else:
                        print(f"{label} {team_idx + 1} has completed 1000 miles!")
                    print()
                if pause_prompts:
                    input("Press Enter to continue. ")
                    print()
                break

            if hand_scores[team_idx] == trip_length and trip_length == 700 and not extension:
                if verbose or has_human:
                    utils.sound_bell()
                if verbose or has_human:
                    _render_board(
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
                        show_stats,
                        clear,
                    )
                    if is_human or (not has_human and verbose):
                        utils.show_hand(player, hands)
                    if is_human or not has_human:
                        print(f"{label} {team_idx + 1}, you have completed 700 miles!")
                    else:
                        print(f"{label} {team_idx + 1} has completed 700 miles!")
                    print()

                if is_human:
                    extend = _prompt_yes_no(
                        f"Player {player + 1}, would you like to extend the trip to 1000 miles (Y/N)? "
                    )
                    print()
                else:
                    if pause_prompts:
                        input("Press Enter to continue. ")
                        print()
                    extend = _should_ai_extend(player, teams, hands, hand_scores, game_scores)

                if extend:
                    trip_length = 1000
                    extension = True
                    if verbose or has_human:
                        utils.sound_bell()
                    if verbose or has_human:
                        _render_board(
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
                            show_stats,
                            clear,
                        )
                        if show_active_hand:
                            utils.show_hand(player, hands)
                        if is_human or not has_human:
                            print("The trip has been extended to 1000 miles.")
                        else:
                            print(f"Player {player + 1} has extended the trip to 1000 miles.")
                        print()
                    if pause_prompts:
                        input("Press Enter to continue. ")
                        print()
                else:
                    trip_completed[team_idx] = True
                    continue_turn = False
                    break

        if continue_turn and not (cf or draw_again):
            player = (player + 1) % num_players
            if verbose or has_human:
                print()

    if csv_export:
        game_scores = score_auto.score_hand(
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
            clear=clear,
            verbose=verbose,
            draw_pile=draw_pile,
            discard_pile=discard_pile,
        )
    else:
        game_scores = score.score_hand(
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

    return hand_count, player, game_scores


def format_winner_message(teams, label, game_scores):
    """Return `(high_teams, message)` for the end-of-game winner announcement."""
    high_score = max(game_scores)
    high_teams = [i for i in range(len(teams)) if game_scores[i] == high_score]
    if len(high_teams) == 1:
        msg = f"The winner is {label} {high_teams[0] + 1} with {high_score} miles!"
    elif len(high_teams) == 2:
        msg = f"The winners are {label}s {high_teams[0] + 1} and {high_teams[1] + 1} with {high_score} miles!"
    else:
        joined = ", ".join(str(idx + 1) for idx in high_teams[:-1])
        msg = f"The winners are {label}s {joined} and {high_teams[-1] + 1} with {high_score} miles!"
    return high_teams, msg
