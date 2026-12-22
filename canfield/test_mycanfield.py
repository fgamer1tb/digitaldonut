import contextlib
import io
import unittest
from unittest.mock import Mock, patch

from canfield.mycanfield import CanfieldGUI, Card, CanfieldSolitaire


class FakeWidget:
    def __init__(self):
        self.options = {}

    def config(self, **options):
        self.options.update(options)

    def winfo_reqwidth(self):
        return 100

    def winfo_reqheight(self):
        return 140


class CanfieldRulesTests(unittest.TestCase):
    def make_game(self):
        game = CanfieldSolitaire.__new__(CanfieldSolitaire)
        game.draw_count = 1
        game.deck = []
        game.foundation = [[] for _ in range(4)]
        game.tableau = [[] for _ in range(4)]
        game.reserve = []
        game.waste = []
        game.score = 0
        game.score_breakdown = dict.fromkeys(game.SCORE_CATEGORIES, 0)
        game.completion_bonus_awarded = False
        game.history = []
        game.foundation_base = None
        game.board_initialized = True
        return game

    def run_quietly(self, callback, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return callback(*args)

    def blocked_auto_complete_game(self, waste):
        game = self.make_game()
        game.foundation_base = Card("5", "H")
        game.waste = waste[:]
        game.tableau = [
            [Card("King", "H")],
            [Card("Queen", "D")],
            [Card("Jack", "C")],
            [Card("10", "S")],
        ]
        return game

    def test_tableau_requires_descending_rank_and_alternating_color(self):
        game = self.make_game()
        jack_of_clubs = Card("Jack", "C")

        self.assertTrue(game.can_move_to_tableau(Card("10", "H"), [jack_of_clubs]))
        self.assertFalse(game.can_move_to_tableau(Card("10", "S"), [jack_of_clubs]))
        self.assertFalse(game.can_move_to_tableau(Card("9", "H"), [jack_of_clubs]))

    def test_tableau_rank_order_wraps_from_king_to_ace(self):
        game = self.make_game()

        self.assertTrue(game.can_move_to_tableau(Card("King", "H"), [Card("Ace", "C")]))

    def test_foundation_requires_next_rank_and_accepts_base_rank_for_empty_suit(self):
        game = self.make_game()
        game.foundation_base = Card("5", "H")
        game.foundation[0] = [Card("King", "H")]

        self.assertTrue(game.can_move_to_foundation(Card("Ace", "H")))
        self.assertFalse(game.can_move_to_foundation(Card("2", "H")))
        self.assertTrue(game.can_move_to_foundation(Card("5", "D")))
        self.assertFalse(game.can_move_to_foundation(Card("6", "D")))

    def test_tableau_foundation_move_scores_and_rejects_illegal_card(self):
        game = self.make_game()
        game.foundation_base = Card("5", "H")
        game.foundation[0] = [Card("9", "H")]
        game.tableau[0] = [Card("10", "H")]
        game.tableau[1] = [Card("Queen", "D")]

        self.assertTrue(self.run_quietly(game.move_tableau_to_foundation, 0))
        self.assertEqual(game.foundation[0][-1].rank, "10")
        self.assertEqual(game.score, game.SCORE_INCREMENT_FOUNDATION)
        self.assertFalse(self.run_quietly(game.move_tableau_to_foundation, 1))
        self.assertEqual(game.tableau[1][-1].rank, "Queen")

    def test_empty_tableau_refills_from_reserve_top(self):
        game = self.make_game()
        game.reserve = [Card("7", "H"), Card("8", "C")]

        filled = self.run_quietly(game.fill_empty_tableau_from_reserve)

        self.assertEqual(filled, [game.tableau[0][0], game.tableau[1][0]])
        self.assertEqual(game.tableau[0][0].rank, "8")
        self.assertEqual(game.tableau[1][0].rank, "7")
        self.assertEqual(game.reserve, [])
        self.assertEqual(game.score_breakdown["Reserve refills"], 2 * game.SCORE_INCREMENT_MOVE)

    def test_stock_draw_and_recycle_preserve_next_card_and_score(self):
        game = self.make_game()
        first = Card("4", "H")
        second = Card("8", "C")
        game.waste = [first, second]

        self.run_quietly(game.draw_card)
        self.assertEqual(game.deck[-1], first)
        self.assertEqual(game.waste, [])
        self.assertEqual(game.score_breakdown["Stock resets"], game.SCORE_DECREMENT_RESET)

        self.run_quietly(game.draw_card)
        self.assertEqual(game.waste, [first])
        self.assertEqual(game.score_breakdown["Stock draws"], game.SCORE_DECREMENT_DRAW)
        self.assertEqual(sum(game.score_breakdown.values()), game.score)

    def test_draw_mode_accepts_one_or_three_cards_only(self):
        with contextlib.redirect_stdout(io.StringIO()):
            game = CanfieldSolitaire(draw_count=3)

        self.assertEqual(game.draw_count, 3)
        with self.assertRaises(ValueError):
            CanfieldSolitaire(draw_count=2)

    def test_score_header_shows_the_selected_difficulty(self):
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = self.make_game()
        gui.game.draw_count = 3
        gui.score_label = FakeWidget()

        gui.update_score()

        self.assertIn("DIFFICULTY  DRAW 3", gui.score_label.options["text"])

    def test_no_moves_advice_is_shown_once_for_a_stuck_position(self):
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = self.make_game()
        gui.deal_animation_active = False
        gui.stock_cycle_has_legal_move = False
        gui.no_moves_prompt_state = None
        gui.game_over = False
        gui.root = object()

        with patch("canfield.mycanfield.messagebox.showinfo") as showinfo:
            gui.maybe_prompt_no_moves()
            gui.maybe_prompt_no_moves()

        showinfo.assert_called_once()
        self.assertIn("Start a new game", showinfo.call_args.args[1])

    def test_stock_cycle_advises_restart_only_when_no_playable_moves_were_found(self):
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = self.make_game()
        gui.game.waste = [Card("2", "H")]
        gui.stock_cycle_has_legal_move = False
        gui.stock_cycle_start_position = gui._board_position()
        gui.no_moves_prompt_state = None
        gui.game_over = False
        gui.root = object()

        with patch("canfield.mycanfield.messagebox.showinfo") as showinfo:
            gui.finish_stock_cycle()
            gui.finish_stock_cycle()

        showinfo.assert_called_once()
        self.assertIn(
            "full stock cycle",
            showinfo.call_args.args[1],
        )

        gui.stock_cycle_has_legal_move = True
        gui.no_moves_prompt_state = None
        gui.game_over = False
        with contextlib.redirect_stdout(io.StringIO()) as output:
            with patch("canfield.mycanfield.messagebox.showinfo") as showinfo:
                gui.finish_stock_cycle()
        showinfo.assert_not_called()
        self.assertFalse(gui.game_over)
        self.assertIn("playable move was found", output.getvalue())

    def test_no_moves_cycle_does_not_recycle_stock_and_ends_game(self):
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = self.make_game()
        gui.game.waste = [Card("2", "H"), Card("3", "D")]
        gui.deal_animation_active = False
        gui.stock_cycle_has_legal_move = False
        gui.stock_cycle_start_position = gui._board_position()
        gui.no_moves_prompt_state = None
        gui.game_over = False
        gui.root = object()
        gui.update_gui = Mock()

        with patch("canfield.mycanfield.messagebox.showinfo") as showinfo:
            gui.drew_card()
            gui.drew_card()

        self.assertEqual(gui.game.deck, [])
        self.assertEqual(
            [(card.rank, card.suit) for card in gui.game.waste],
            [("2", "H"), ("3", "D")],
        )
        self.assertTrue(gui.game_over)
        showinfo.assert_called_once()

    def test_board_change_during_stock_cycle_defers_no_moves_check(self):
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = self.make_game()
        gui.stock_cycle_start_position = gui._board_position()
        gui.game.tableau[0] = [Card("7", "D")]
        gui.stock_cycle_has_legal_move = False
        gui.game_over = False
        gui.no_moves_prompt_state = None
        gui.root = object()

        with contextlib.redirect_stdout(io.StringIO()) as output:
            with patch("canfield.mycanfield.messagebox.showinfo") as showinfo:
                should_end_game = gui.finish_stock_cycle()

        self.assertFalse(should_end_game)
        self.assertFalse(gui.game_over)
        self.assertEqual(gui.stock_cycle_start_position, gui._board_position())
        showinfo.assert_not_called()
        self.assertIn("changed during this stock cycle", output.getvalue())

    def test_playing_a_legal_move_preserves_stock_cycle_tracking(self):
        game = self.make_game()
        game.foundation_base = Card("5", "H")
        game.foundation[0] = [Card("5", "H")]
        game.tableau[0] = [Card("6", "H")]
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = game
        gui.deal_animation_active = False
        gui.stock_cycle_has_legal_move = True
        gui.stock_cycle_start_position = gui._board_position()
        gui.no_moves_prompt_state = None
        gui.game_over = False
        gui.clear_hint = Mock()
        gui.update_gui = Mock()
        gui.root = object()

        with patch("canfield.mycanfield.messagebox.showinfo") as showinfo:
            gui.move_tableau_to_foundation_gui(0)
            gui.finish_stock_cycle()

        showinfo.assert_not_called()

    def test_three_card_draw_moves_up_to_three_cards_and_scores_once(self):
        game = self.make_game()
        game.draw_count = 3
        game.deck = [
            Card("2", "H"),
            Card("3", "D"),
            Card("4", "C"),
            Card("5", "S"),
        ]

        self.run_quietly(game.draw_card)

        self.assertEqual([card.rank for card in game.deck], ["2"])
        self.assertEqual(
            [card.rank for card in game.waste],
            ["5", "4", "3"],
        )
        self.assertEqual(
            game.score_breakdown["Stock draws"],
            game.SCORE_DECREMENT_DRAW,
        )

        game.deck = [Card("6", "H"), Card("7", "D")]
        self.run_quietly(game.draw_card)

        self.assertEqual([card.rank for card in game.deck], [])
        self.assertEqual([card.rank for card in game.waste[-2:]], ["7", "6"])
        self.assertEqual(
            game.score_breakdown["Stock draws"],
            2 * game.SCORE_DECREMENT_DRAW,
        )

    def test_waste_display_shows_the_top_cards_for_the_selected_mode(self):
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = self.make_game()
        gui.game.waste = [
            Card("2", "H"),
            Card("3", "D"),
            Card("4", "C"),
            Card("5", "S"),
        ]

        gui.game.draw_count = 3
        self.assertEqual(gui._visible_waste_cards(), gui.game.waste[-3:])

        gui.game.draw_count = 1
        self.assertEqual(gui._visible_waste_cards(), gui.game.waste[-1:])

    def test_undo_restores_piles_and_score_breakdown(self):
        game = self.make_game()
        top_card = Card("2", "H")
        game.deck = [top_card]

        self.run_quietly(game.draw_card)
        self.assertEqual(game.waste, [top_card])
        self.assertEqual(game.score, game.SCORE_DECREMENT_DRAW)

        self.run_quietly(game.undo_move)
        self.assertEqual(game.deck, [top_card])
        self.assertEqual(game.waste, [])
        self.assertEqual(game.score, 0)
        self.assertEqual(sum(game.score_breakdown.values()), game.score)

    def test_completion_awards_bonus_once_and_undo_restores_it(self):
        game = self.make_game()
        game.waste = [Card("10", "S")]
        game.foundation = [
            [Card("9", suit) for _ in range(13)]
            for suit in ("H", "D", "C")
        ] + [[Card("9", "S") for _ in range(12)]]
        game.foundation_base = Card("5", "H")

        self.assertTrue(self.run_quietly(game.move_pile_to_foundation, game.waste, "waste"))
        self.assertTrue(game.is_won())
        self.assertEqual(
            game.score,
            game.SCORE_INCREMENT_FOUNDATION + game.SCORE_COMPLETION_BONUS,
        )
        self.assertEqual(
            game.score_breakdown["Completion bonus"],
            game.SCORE_COMPLETION_BONUS,
        )

        self.run_quietly(game.undo_move)
        self.assertFalse(game.is_won())
        self.assertFalse(game.completion_bonus_awarded)
        self.assertEqual(game.score, 0)
        self.assertEqual(sum(game.score_breakdown.values()), game.score)

    def test_auto_complete_moves_playable_waste_card_to_tableau(self):
        game = self.make_game()
        game.waste = [Card("10", "S")]
        game.tableau[0] = [Card("Jack", "H")]
        game.foundation[3] = [Card("8", "S")]

        moved_count = self.run_quietly(game.auto_complete_game)

        self.assertEqual(moved_count, 1)
        self.assertEqual(game.tableau[0][-1].rank, "10")
        self.assertEqual(game.tableau[0][-1].suit, "S")
        self.assertEqual(game.waste, [])
        self.assertEqual(game.score_breakdown["Tableau moves"], game.SCORE_INCREMENT_MOVE)

    def test_hint_suggests_tableau_foundation_move_first(self):
        game = self.make_game()
        game.foundation_base = Card("5", "H")
        game.foundation[0] = [Card("9", "H")]
        game.tableau[2] = [Card("10", "H")]
        game.deck = [Card("2", "C")]

        self.assertEqual(game.find_hint(), ("tableau_foundation", 2))

    def test_hint_suggests_waste_tableau_move(self):
        game = self.make_game()
        game.waste = [Card("10", "S")]
        game.tableau[0] = [Card("Queen", "C")]
        game.tableau[1] = [Card("Jack", "H")]
        game.tableau[2] = [Card("Ace", "D")]
        game.tableau[3] = [Card("4", "H")]

        self.assertEqual(game.find_hint(), ("waste_tableau", 1))

    def test_hint_suggests_legal_tableau_run_move(self):
        game = self.make_game()
        game.tableau[0] = [Card("Queen", "H"), Card("Jack", "C")]
        game.tableau[1] = [Card("King", "S")]
        game.tableau[2] = [Card("6", "C")]
        game.tableau[3] = [Card("4", "H")]

        self.assertEqual(game.find_hint(), ("tableau_tableau", 0, 2, 1))

    def test_hint_falls_back_to_stock_or_reports_no_moves(self):
        game = self.make_game()
        game.deck = [Card("2", "C")]
        self.assertEqual(game.find_hint(), ("draw_stock",))

        game.deck = []
        self.assertIsNone(game.find_hint())

        game.board_initialized = False
        self.assertEqual(game.find_hint(), ("start_game",))

    def test_hint_button_highlights_source_and_destination(self):
        game = self.make_game()
        game.foundation_base = Card("5", "H")
        game.foundation[0] = [Card("9", "H")]
        game.tableau[2] = [Card("10", "H")]
        source_widget = FakeWidget()
        target_widget = FakeWidget()

        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = game
        gui.root = object()
        gui.deal_animation_active = False
        gui.game_over = False
        gui.selected_source = None
        gui.hint_widgets = []
        gui.COLORS = {"accent": "gold"}
        gui.tableau_card_widgets = [[], [], [source_widget], []]
        gui.foundation_card_widgets = [target_widget, None, None, None]
        gui.foundation_empty_widgets = [None, None, None, None]

        with patch("canfield.mycanfield.messagebox.showinfo") as showinfo:
            gui.show_hint()

        self.assertEqual(gui.hint_widgets, [source_widget, target_widget])
        self.assertEqual(source_widget.options["highlightthickness"], 3)
        self.assertEqual(target_widget.options["highlightthickness"], 3)
        self.assertEqual(source_widget.options["highlightbackground"], "gold")
        showinfo.assert_not_called()

    def test_tableau_selection_uses_selection_color(self):
        selected_widget = FakeWidget()
        other_widget = FakeWidget()
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.selected_source = ("tableau", 0, 1)
        gui.tableau_card_widgets = [[other_widget, selected_widget]]
        gui.tableau_column_frames = [FakeWidget()]
        gui.tableau_selection_frames = [None]
        gui.COLORS = {"selection": "cyan"}

        gui.update_tableau_selection_highlights()

        self.assertEqual(selected_widget.options["highlightbackground"], "cyan")
        self.assertEqual(selected_widget.options["highlightthickness"], 3)
        self.assertEqual(other_widget.options["highlightthickness"], 0)

    def test_tableau_run_uses_one_outline_around_the_stack(self):
        widgets = [FakeWidget(), FakeWidget(), FakeWidget()]
        column_frame = FakeWidget()
        selection_frame = Mock()
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.selected_source = ("tableau", 0, 2)
        gui.tableau_card_widgets = [widgets]
        gui.tableau_column_frames = [column_frame]
        gui.tableau_selection_frames = [None]
        gui.COLORS = {"selection": "cyan"}

        with patch(
            "canfield.mycanfield.tk.Frame", return_value=selection_frame
        ) as create_frame:
            gui.update_tableau_selection_highlights()

        create_frame.assert_called_once_with(
            column_frame, bg="cyan", bd=0, highlightthickness=0
        )
        selection_frame.place.assert_called_once_with(
            x=0, y=24, width=106, height=170
        )
        selection_frame.lower.assert_called_once_with()
        self.assertTrue(all(widget.options["highlightthickness"] == 0 for widget in widgets))

    def test_auto_complete_check_detects_win_without_changing_live_game(self):
        game = self.make_game()
        game.waste = [Card("10", "S")]
        game.foundation = [
            [Card("9", suit) for _ in range(13)]
            for suit in ("H", "D", "C")
        ] + [[Card("9", "S") for _ in range(12)]]
        game.foundation_base = Card("5", "H")
        original_waste = game.waste[:]
        original_foundation = [pile[:] for pile in game.foundation]

        self.assertTrue(game.can_auto_complete())
        self.assertEqual(game.waste, original_waste)
        self.assertEqual(game.foundation, original_foundation)
        self.assertFalse(game.is_won())
        self.assertEqual(game.score, 0)

    def test_auto_complete_check_rejects_blocked_game(self):
        game = self.blocked_auto_complete_game([Card("2", "H")])

        self.assertFalse(game.can_auto_complete())

    def test_auto_complete_requires_empty_reserve(self):
        game = self.blocked_auto_complete_game([])
        reserve_card = Card("4", "D")
        game.reserve = [reserve_card]

        self.assertIn("reserve", game.auto_complete_block_reason().lower())
        self.assertFalse(game.can_auto_complete())
        self.assertEqual(self.run_quietly(game.auto_complete_game), 0)
        self.assertEqual(game.reserve, [reserve_card])

    def test_auto_complete_rejects_more_than_ten_waste_cards(self):
        game = self.blocked_auto_complete_game([Card("2", "H")] * 11)

        self.assertIn("10", game.auto_complete_block_reason())
        self.assertFalse(game.can_auto_complete())
        self.assertEqual(self.run_quietly(game.auto_complete_game), 0)
        self.assertEqual(len(game.waste), 11)
        self.assertEqual(game.score, 0)

    def test_auto_complete_allows_exactly_ten_waste_cards(self):
        game = self.blocked_auto_complete_game([Card("2", "H")] * 10)

        self.assertIsNone(game.auto_complete_block_reason())
        self.assertEqual(self.run_quietly(game.auto_complete_game), 0)
        self.assertEqual(
            game.score_breakdown["Stock draws"],
            10 * game.SCORE_DECREMENT_DRAW,
        )
        self.assertEqual(
            game.score_breakdown["Stock resets"],
            game.SCORE_DECREMENT_RESET,
        )

    def test_auto_complete_prompt_is_suppressed_when_reserve_not_empty(self):
        game = self.blocked_auto_complete_game([])
        game.reserve = [Card("4", "D")]
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = game
        gui.root = object()
        gui.deal_animation_active = False
        gui.game_over = False
        gui.auto_complete_check_state = None
        gui.auto_complete_check_result = False
        gui.auto_complete_prompt_state = None

        with patch("canfield.mycanfield.messagebox.askyesno") as ask:
            gui.maybe_prompt_auto_complete()

        ask.assert_not_called()

    def test_auto_complete_prompt_asks_once_for_same_board_and_respects_choice(self):
        game = self.make_game()
        game.can_auto_complete = Mock(return_value=True)
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = game
        gui.root = object()
        gui.deal_animation_active = False
        gui.game_over = False
        gui.auto_complete_check_state = None
        gui.auto_complete_check_result = False
        gui.auto_complete_prompt_state = None
        gui.auto_finish_gui = Mock()

        with patch("canfield.mycanfield.messagebox.askyesno", return_value=False) as ask:
            gui.maybe_prompt_auto_complete()
            gui.maybe_prompt_auto_complete()

        ask.assert_called_once()
        gui.auto_finish_gui.assert_not_called()

        gui.auto_complete_check_state = None
        gui.auto_complete_prompt_state = None
        with patch("canfield.mycanfield.messagebox.askyesno", return_value=True) as ask:
            gui.maybe_prompt_auto_complete()

        ask.assert_called_once()
        gui.auto_finish_gui.assert_called_once_with(ask_confirmation=False)

    def test_hint_without_legal_moves_is_silent(self):
        game = self.make_game()
        gui = CanfieldGUI.__new__(CanfieldGUI)
        gui.game = game
        gui.deal_animation_active = False
        gui.game_over = False
        gui.selected_source = None
        gui.hint_widgets = []

        with patch("canfield.mycanfield.messagebox.showinfo") as showinfo:
            gui.show_hint()

        self.assertEqual(gui.hint_widgets, [])
        showinfo.assert_not_called()


if __name__ == "__main__":
    unittest.main()
