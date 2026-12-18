#!/usr/bin/env python3
"""Unit and simulation tests for Mille Bornes."""

import io
import os
import random
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import cards
import engine
import init
import init_1p
import mb_auto
import score
import strategy
import utils


class InitAndUtilsTests(unittest.TestCase):
    def test_deck_counts(self):
        self.assertEqual(len(init.build_deck(2)), 101)
        self.assertEqual(len(init.build_deck(3)), 101)
        self.assertEqual(len(init.build_deck(4)), 106)
        self.assertEqual(len(init.build_deck(6)), 106)

    def test_initialize_game_teams_and_1p_parity(self):
        for n, expected_teams, expected_label in [
            (2, [[0], [1]], "Player"),
            (3, [[0], [1], [2]], "Player"),
            (4, [[0, 2], [1, 3]], "Team"),
            (6, [[0, 3], [1, 4], [2, 5]], "Team"),
        ]:
            _, scores, teams, deck, label, player, goes_first = init.initialize_game(n)
            self.assertEqual(teams, expected_teams)
            self.assertEqual(label, expected_label)
            self.assertEqual(scores, [0] * len(expected_teams))
            self.assertEqual(player, -1)
            self.assertIn(goes_first, range(n))
            for plr in range(n):
                self.assertEqual(utils.team(plr, teams), plr % len(expected_teams))

            # init_1p should support the exact same player counts
            _, _, teams_1p, deck_1p, label_1p, _, _ = init_1p.initialize_game(n)
            self.assertEqual(teams_1p, expected_teams)
            self.assertEqual(label_1p, expected_label)
            self.assertEqual(len(deck_1p), len(deck))

    def test_initialize_hand_rotates_starting_player(self):
        _, _, teams, deck, label, player, _ = init.initialize_game(4)
        goes_first = 2
        hand_count = 0
        seen = []
        for _ in range(5):
            res = init.initialize_hand(4, teams, deck, label, player, hand_count, goes_first)
            hand_count = res[1]
            player = res[10]
            seen.append(player)
        self.assertEqual(seen, [2, 3, 0, 1, 2])

    def test_format_piles_displays_deck_count_and_top_discard(self):
        lines_empty = "\n".join(utils.format_piles(["25"] * 89, []))
        self.assertIn("Deck (89)", lines_empty)
        self.assertIn("Discard (0)", lines_empty)
        self.assertIn("###", lines_empty)

        lines_with_discard = "\n".join(utils.format_piles([], ["25", "OG"]))
        self.assertIn("Deck (0)", lines_with_discard)
        self.assertIn("Discard (2)", lines_with_discard)
        self.assertIn("OG", lines_with_discard)
        self.assertNotIn("25", lines_with_discard)


class ValidPlaysTests(unittest.TestCase):
    def setUp(self):
        self.teams = [[0], [1]]
        self.label = "Player"

    def test_hazard_requires_rolling_or_right_of_way(self):
        # Empty battle pile without RW cannot be hit by S or OG/FT/A
        board = [["", "", [], []], ["", "", [], []]]
        self.assertEqual(cards.valid_plays(self.teams, self.label, 0, "S ", board, 700, [0, 0]), ["Undo", "Discard Pile"])
        self.assertEqual(cards.valid_plays(self.teams, self.label, 0, "OG", board, 700, [0, 0]), ["Undo", "Discard Pile"])

        # Opponent has OG already: cannot stack S or FT on top of OG
        board = [["R ", "", [], []], ["OG", "", [], []]]
        self.assertEqual(cards.valid_plays(self.teams, self.label, 0, "S ", board, 700, [0, 0]), ["Undo", "Discard Pile"])
        self.assertEqual(cards.valid_plays(self.teams, self.label, 0, "FT", board, 700, [0, 0]), ["Undo", "Discard Pile"])

        # Opponent rolling: valid targets
        board = [["", "", [], []], ["R ", "", [], []]]
        self.assertIn("Player 2 Battle Pile", cards.valid_plays(self.teams, self.label, 0, "S ", board, 700, [0, 0]))
        self.assertIn("Player 2 Battle Pile", cards.valid_plays(self.teams, self.label, 0, "OG", board, 700, [0, 0]))

        # Opponent with RW and empty/remedy battle pile: vulnerable to OG/FT/A, immune to S and SL
        board = [["", "", [], []], ["G ", "", [], ["RW"]]]
        self.assertIn("Player 2 Battle Pile", cards.valid_plays(self.teams, self.label, 0, "OG", board, 700, [0, 0]))
        self.assertEqual(cards.valid_plays(self.teams, self.label, 0, "S ", board, 700, [0, 0]), ["Undo", "Discard Pile"])
        self.assertEqual(cards.valid_plays(self.teams, self.label, 0, "SL", board, 700, [0, 0]), ["Undo", "Discard Pile"])

    def test_distance_rules_and_limits(self):
        board = [["R ", "", ["2%", "2%"], []], ["", "", [], []]]
        # Third 200 is disallowed
        self.assertNotIn("Distance Piles", cards.valid_plays(self.teams, self.label, 0, "2%", board, 1000, [400, 0]))
        # 100 is allowed
        self.assertIn("Distance Piles", cards.valid_plays(self.teams, self.label, 0, "1%", board, 1000, [400, 0]))
        # Exact finish only
        self.assertNotIn("Distance Piles", cards.valid_plays(self.teams, self.label, 0, "1%", board, 700, [650, 0]))
        self.assertIn("Distance Piles", cards.valid_plays(self.teams, self.label, 0, "50", board, 700, [650, 0]))

        # Under Speed Limit without RW: max 50
        board = [["R ", "SL", [], []], ["", "", [], []]]
        self.assertNotIn("Distance Piles", cards.valid_plays(self.teams, self.label, 0, "75", board, 700, [0, 0]))
        self.assertIn("Distance Piles", cards.valid_plays(self.teams, self.label, 0, "50", board, 700, [0, 0]))

        # Under Speed Limit WITH RW: all distances allowed
        board = [["", "SL", [], ["RW"]], ["", "", [], []]]
        self.assertIn("Distance Piles", cards.valid_plays(self.teams, self.label, 0, "2%", board, 700, [0, 0]))


class DelayedActionTests(unittest.TestCase):
    def test_check_play_possible_edge_cases(self):
        teams = [[0], [1]]
        # Stopped with Roll + 25 in hand -> CAN score
        board = [["S ", "", [], []], ["S ", "", [], []]]
        hands = [["R ", "25"], ["OG"]]
        self.assertTrue(cards.check_play_possible([0, 0], board, hands, teams, 700))

        # Rolling under Speed Limit with EL + 100 in hand -> CAN score
        board = [["R ", "SL", [], []], ["S ", "", [], []]]
        hands = [["EL", "1%"], ["OG"]]
        self.assertTrue(cards.check_play_possible([0, 0], board, hands, teams, 700))

        # Safety card in hand -> CAN play safety
        board = [["S ", "", [], []], ["S ", "", [], []]]
        hands = [["ET"], ["OG"]]
        self.assertTrue(cards.check_play_possible([0, 0], board, hands, teams, 700))

        # Already two 200s played, only 200 left -> CANNOT score
        board = [["R ", "", ["2%", "2%"], []], ["S ", "", [], []]]
        hands = [["2%"], ["OG"]]
        self.assertFalse(cards.check_play_possible([400, 0], board, hands, teams, 1000))

        # At 650/700 with only 100 -> CANNOT score
        board = [["R ", "", [], []], ["S ", "", [], []]]
        hands = [["1%"], ["OG"]]
        self.assertFalse(cards.check_play_possible([650, 0], board, hands, teams, 700))


class ScoringTests(unittest.TestCase):
    def test_all_bonuses_breakdown(self):
        teams = [[0], [1]]
        board = [
            ["R ", "", ["1%", "1%", "1%", "1%", "1%", "1%", "1%", "1%", "1%", "1%"], ["ET", "PP", "DA", "RW"]],
            ["S ", "", [], []],
        ]
        breakdown = score.calculate_hand_breakdown(
            teams=teams,
            hand_scores=[1000, 0],
            board=board,
            trip_completed=[True, False],
            delayed_action=True,
            extension=True,
            cf_count=[1, 0],
        )
        # 1000 + 400 (safeties) + 300 (all 4) + 300 (CF) + 400 (trip) + 300 (delayed) + 300 (safe) + 200 (ext) + 500 (shut-out)
        self.assertEqual(breakdown["hand_total"][0], 3700)
        self.assertEqual(breakdown["hand_total"][1], 0)


class StrategyTests(unittest.TestCase):
    def test_defaults_4_player_walk_off_uses_active_player_hand(self):
        teams = [[0, 2], [1, 3]]
        board = [["R ", "", [], []], ["", "", [], []]]
        # Player 2 (on Team 0) has 100 to win at 900/1000; Player 0 does not
        hands = [["25"], ["OG"], ["1%", "50"], ["S "]]
        card, option = strategy.defaults(
            hands=hands,
            board=board,
            trip_length=1000,
            teams=teams,
            hand_scores=[900, 0],
            label="Team",
            player=2,
            unique_cards=["1%", "50"],
            delayed_action=False,
        )
        self.assertEqual((card, option), ("1%", "Distance Piles"))

    def test_defaults_always_produces_valid_play(self):
        teams = [[0], [1], [2]]
        board = [["OG", "", [], []], ["", "", [], ["RW"]], ["R ", "", [], []]]
        hands = [["S ", "1%", "2%"], ["50"], ["25"]]
        card, option = strategy.defaults(
            hands=hands,
            board=board,
            trip_length=700,
            teams=teams,
            hand_scores=[650, 200, 300],
            label="Player",
            player=0,
            unique_cards=["S ", "1%", "2%"],
            delayed_action=False,
        )
        plays = cards.valid_plays(teams, "Player", 0, card, board, 700, [650, 200, 300])
        self.assertIn(option, plays)

    def test_input_aliases(self):
        self.assertEqual(strategy._normalize_card_input("200", "25"), "2%")
        self.assertEqual(strategy._normalize_card_input("100", "25"), "1%")
        self.assertEqual(strategy._normalize_card_input("r", "25"), "R ")
        self.assertEqual(strategy._normalize_card_input("", "RW"), "RW")


class SimulationTests(unittest.TestCase):
    def test_automated_games_complete_for_all_player_counts(self):
        random.seed(42)
        orig_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmpdir:
            os.chdir(tmpdir)
            try:
                for n in (2, 3, 4, 6):
                    wins = mb_auto.run_simulation(n, 3, pause_flag="N", quiet=True, csv_export=True)
                    expected_teams = 2 if n in (2, 4) else 3
                    self.assertEqual(len(wins), expected_teams)
                    self.assertGreaterEqual(sum(wins.values()), 3)
                    csv_path = os.path.join(tmpdir, f"mb_{n}p_results.csv")
                    self.assertTrue(os.path.exists(csv_path))
                    with open(csv_path) as f:
                        header = f.readline().strip().split(",")
                    self.assertEqual(header[0], "Go First Player")
            finally:
                os.chdir(orig_cwd)

    def test_winner_message_ties(self):
        teams = [[0], [1], [2]]
        _, msg2 = engine.format_winner_message(teams, "Player", [5100, 5100, 4000])
        self.assertEqual(msg2, "The winners are Players 1 and 2 with 5100 miles!")
        _, msg3 = engine.format_winner_message(teams, "Player", [5000, 5000, 5000])
        self.assertEqual(msg3, "The winners are Players 1, 2 and 3 with 5000 miles!")

    def test_interactive_1p_and_hotseat_hand_with_default_inputs(self):
        def smart_default_input(prompt=""):
            if "(Y/N)" in prompt:
                return "N" if "extend" in prompt else "Y"
            return ""

        random.seed(7)
        _, game_scores, teams, deck, label, player, goes_first = init_1p.initialize_game(4)
        with patch("builtins.input", side_effect=smart_default_input), redirect_stdout(io.StringIO()):
            hand_count, player, game_scores = engine.play_hand(
                4,
                teams,
                deck,
                label,
                player,
                0,
                goes_first,
                1,
                game_scores,
                human_players={0},
                pause_prompts=True,
                show_stats=False,
                clear=False,
                verbose=True,
                csv_export=False,
            )
        self.assertEqual(hand_count, 1)
        self.assertGreater(max(game_scores), 0)

        random.seed(11)
        _, game_scores2, teams2, deck2, label2, player2, goes_first2 = init.initialize_game(2)
        with patch("builtins.input", side_effect=smart_default_input), redirect_stdout(io.StringIO()):
            hand_count2, _, game_scores2 = engine.play_hand(
                2,
                teams2,
                deck2,
                label2,
                player2,
                0,
                goes_first2,
                1,
                game_scores2,
                human_players={0, 1},
                pause_prompts=True,
                show_stats=False,
                clear=False,
                verbose=True,
                csv_export=False,
            )
        self.assertEqual(hand_count2, 1)
        self.assertGreater(max(game_scores2), 0)

    def test_1p_does_not_reveal_opponent_drawn_cards(self):
        def smart_default_input(prompt=""):
            if "(Y/N)" in prompt:
                return "N" if "extend" in prompt else "Y"
            return ""

        random.seed(7)
        _, game_scores, teams, deck, label, player, goes_first = init_1p.initialize_game(2)
        buf = io.StringIO()
        with patch("builtins.input", side_effect=smart_default_input), redirect_stdout(buf):
            engine.play_hand(
                2,
                teams,
                deck,
                label,
                player,
                0,
                goes_first,
                1,
                game_scores,
                human_players={0},
                pause_prompts=True,
                show_stats=False,
                clear=False,
                verbose=True,
                csv_export=False,
            )
        output = buf.getvalue()
        self.assertNotIn("Player 2, you have drawn:", output)
        self.assertNotIn("Player 2 cards:", output)
        self.assertIn("Player 1, you have drawn:", output)
        self.assertIn("Player 2 has selected to play", output)
        self.assertIn("Deck (", output)
        self.assertIn("Discard (", output)


if __name__ == "__main__":
    unittest.main()
