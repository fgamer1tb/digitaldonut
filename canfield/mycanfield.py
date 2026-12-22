# Author: Troy Brewer
# Date: 2/20/25

import copy
import random
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

class Card:
    def __init__(self, rank, suit):
        valid_suits = ['H', 'D', 'C', 'S']
        if suit not in valid_suits:
            raise ValueError(f"Invalid suit '{suit}'. Suit must be one of {valid_suits}.")
        self.rank = rank
        self.suit = suit

    def suit_index(self):
        """Returns the index of the suit based on a predefined order."""
        suits = ['H', 'D', 'C', 'S']  # Hearts, Diamonds, Clubs, Spades
        return suits.index(self.suit)

    def __str__(self):
        return f"{self.rank} of {self.suit}"

# game
class CanfieldSolitaire:
    rank_order = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10,
                  'Jack': 11, 'Queen': 12, 'King': 13, 'Ace': 1}

    # Define constants for score increments
    SCORE_INCREMENT_MOVE = 5
    SCORE_INCREMENT_FOUNDATION = 10
    SCORE_DECREMENT_DRAW = -1
    SCORE_DECREMENT_RESET = -3
    SCORE_COMPLETION_BONUS = 500
    AUTO_COMPLETE_WASTE_LIMIT = 10

    SCORE_CATEGORIES = (
        "Tableau moves",
        "Foundation moves",
        "Reserve refills",
        "Stock draws",
        "Stock resets",
        "Completion bonus",
    )
    DRAW_MODES = {"1 card": 1, "3 cards": 3}

    def __init__(self, draw_count=1):
        if draw_count not in (1, 3):
            raise ValueError("Draw count must be 1 or 3.")

        self.draw_count = draw_count
        self.deck = self.create_deck()
        random.shuffle(self.deck)
        self.foundation = [[] for _ in range(4)]
        self.tableau = [[] for _ in range(4)]
        self.reserve = []
        self.waste = []
        self.score = 0
        self.score_breakdown = dict.fromkeys(self.SCORE_CATEGORIES, 0)
        self.completion_bonus_awarded = False
        self.history = []
        self.foundation_base = None
        self.board_initialized = False
        self.setup_game()

    RANKS_WRAP = ['Ace','2','3','4','5','6','7','8','9','10','Jack','Queen','King']

    def can_fill_empty_tableau_with(self, card):
        # While reserve exists, only the reserve top can fill empty tableau.
        if self.reserve:
            return card is self.reserve[-1]
        # After reserve is exhausted, any card can fill empties.
        return True

    def fill_empty_tableau_from_reserve(self):
        filled_cards = []
        for index, column in enumerate(self.tableau):
            if not self.reserve:
                break
            if not column:
                card = self.reserve.pop()
                column.append(card)
                filled_cards.append(card)
                self.add_score("Reserve refills", self.SCORE_INCREMENT_MOVE)
                print(f"Automatically dealt {card} from reserve to tableau {index + 1}.")
        return filled_cards

    def auto_move_reserve_cards(self):
        """Moves playable reserve cards to tableau first, then foundation."""
        moved_cards = set()
        while self.reserve:
            card = self.reserve[-1]
            target_index = next(
                (
                    index for index, column in enumerate(self.tableau)
                    if self.can_move_to_tableau(card, column)
                ),
                None,
            )
            if target_index is not None:
                self.reserve.pop()
                target_column = self.tableau[target_index]
                target_column.append(card)
                moved_cards.add(card)
                self.add_score("Tableau moves", self.SCORE_INCREMENT_MOVE)
                print(f"Automatically moved {card} from reserve to tableau {target_index + 1}.")
                continue

            if not self.can_move_to_foundation(card):
                break

            self.reserve.pop()
            self.foundation[card.suit_index()].append(card)
            self.add_score("Foundation moves", self.SCORE_INCREMENT_FOUNDATION)
            self.award_completion_bonus()
            print(f"Automatically moved {card} from reserve to foundation.")

        return moved_cards

    def auto_move_to_foundation_when_tableau_full(self):
        if not self.reserve:
            return

        reserve_filled_cards = self.auto_move_reserve_cards()
        while all(self.tableau):
            moved = False
            for column in self.tableau:
                card = column[-1]
                if card not in reserve_filled_cards and self.can_move_to_foundation(card):
                    column.pop()
                    self.foundation[card.suit_index()].append(card)
                    self.add_score("Foundation moves", self.SCORE_INCREMENT_FOUNDATION)
                    self.award_completion_bonus()
                    print(f"Automatically moved {card} from tableau to foundation.")
                    if not column:
                        reserve_filled_cards.update(self.fill_empty_tableau_from_reserve())
                    reserve_filled_cards.update(self.auto_move_reserve_cards())
                    moved = True
                    break

            if moved:
                continue

            break

    def next_rank_after(self, rank):
        return self.RANKS_WRAP[(self.RANKS_WRAP.index(rank) + 1) % 13]

    def create_deck(self):
        """Creates a standard deck of 52 cards."""
        suits = ['H', 'D', 'C', 'S']
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'Jack', 'Queen', 'King', 'Ace']  # Ensure ranks are strings
        return [Card(rank, suit) for suit in suits for rank in ranks]

    def setup_game(self):
        """Deals only the reserve; the first stock click starts the play area."""
        self.deck = self.create_deck()
        random.shuffle(self.deck)
        self.reserve = [self.deck.pop() for _ in range(13)]
        self.foundation_base = None
        self.board_initialized = False

        self.display_game_table()

    def is_won(self):
        return self.board_initialized and all(len(pile) == 13 for pile in self.foundation)

    def award_completion_bonus(self):
        if self.is_won() and not self.completion_bonus_awarded:
            self.add_score("Completion bonus", self.SCORE_COMPLETION_BONUS)
            self.completion_bonus_awarded = True
            print(
                f"All foundations complete! "
                f"Bonus: +{self.SCORE_COMPLETION_BONUS} points."
            )

    def add_score(self, category, points):
        self.score += points
        self.score_breakdown[category] += points

    def initialize_play_area(self):
        """Deal the foundation base and tableau after the first stock click."""
        if self.board_initialized:
            return False

        self.save_state()
        self.foundation_base = self.deck.pop()
        base_i = self.foundation_base.suit_index()
        self.foundation[base_i].append(self.foundation_base)
        for i in range(4):
            self.tableau[i].append(self.deck.pop())
        self.board_initialized = True
        self.auto_move_reserve_cards()
        self.display_game_table()
        return True

    def display_game_table(self):
        """Displays the current game state in the terminal."""
        print(f"\n** Game State **\nScore: {self.score}\n\nFoundation:")
        for i, pile in enumerate(self.foundation):
            print(f"  {i + 1}: {pile[-1] if pile else 'Empty'}")
        print("\nTableau:")
        for i, column in enumerate(self.tableau):
            cards = ", ".join(map(str, column)) or "Empty"
            print(f"  {i + 1}: {cards}")
        print("\nReserve:")
        print(f"  Top card: {self.reserve[-1]} ({len(self.reserve)} cards remaining)" if self.reserve else "  Empty")
        print(f"\nDraw deck:\n  Top card: {self.deck[-1]}" if self.deck else "\nDraw deck:\n  Empty")

    @staticmethod
    def format_pile_order(pile):
        return " -> ".join(map(str, pile)) or "Empty"

    def print_waste_order(self, label="Waste order"):
        print(f"{label} (bottom -> top; top is rightmost): {self.format_pile_order(self.waste)}")

    def draw_card(self):
        if self.deck:
            self.save_state()
            for _ in range(min(self.draw_count, len(self.deck))):
                card = self.deck.pop()
                self.waste.append(card)
                print(f"Drew {card} from draw deck to waste.")
            self.add_score("Stock draws", self.SCORE_DECREMENT_DRAW)

        elif self.waste:
            waste_order = self.waste[:]
            self.print_waste_order("Waste order before restock")
            self.save_state()
            self.deck = waste_order[::-1]
            self.waste.clear()
            self.add_score("Stock resets", self.SCORE_DECREMENT_RESET)
            print(f"Recycled {len(waste_order)} card(s) from waste into draw deck.")
            print(
                "Restocked deck order (bottom -> top; next draw is rightmost): "
                f"{self.format_pile_order(self.deck)}"
            )
            print(f"Next card to draw: {self.deck[-1]}")

    def save_state(self):
        """Saves the current game state to the history stack."""
        state = {
            "stock": self.deck[:],
            "waste": self.waste[:],
            "reserve": self.reserve[:],
            "tableau": [col[:] for col in self.tableau],
            "foundation": [pile[:] for pile in self.foundation],
            "score": self.score,
            "score_breakdown": self.score_breakdown.copy(),
            "completion_bonus_awarded": self.completion_bonus_awarded,
            "foundation_base": self.foundation_base,
            "board_initialized": self.board_initialized,
        }
        self.history.append(state)

    def is_alternating_color(self, card1, card2):
        """
        Checks if two cards have alternating colors.
        """
        return (
            (card1.suit in {"H", "D"} and card2.suit in {"C", "S"}) or
            (card1.suit in {"C", "S"} and card2.suit in {"H", "D"})
        )
    def is_descending_rank(self, card1, card2):
        """
        Checks if two cards are in descending rank order.
        """
        return self.next_rank_after(card1.rank) == card2.rank

    def can_move_to_tableau(self, card, tableau_column):

        # Empty columns accept only the reserve top until the reserve is exhausted.
        if not tableau_column:
            return self.can_fill_empty_tableau_with(card)
        top_card = tableau_column[-1]

        return self.is_alternating_color(card, top_card) and self.is_descending_rank(card, top_card)

    def move_pile_to_tableau(self, source, source_name, tableau_index):
        if not self.is_valid_tableau_index(tableau_index):
            print(f"Invalid tableau index: {tableau_index}.")
            return False
        if not source:
            print(f"{source_name.capitalize()} pile is empty.")
            return False
        card = source[-1]
        target = self.tableau[tableau_index]
        if not self.can_move_to_tableau(card, target):
            print(f"Cannot move {card} to tableau {tableau_index + 1}.")
            return False
        self.save_state()
        source.pop()
        target.append(card)
        self.add_score("Tableau moves", self.SCORE_INCREMENT_MOVE)
        print(f"Moved {card} from {source_name} to tableau {tableau_index + 1}.")
        self.auto_move_to_foundation_when_tableau_full()
        return True

    def move_waste_to_tableau(self, tableau_index):
        return self.move_pile_to_tableau(self.waste, "waste", tableau_index)

    def move_pile_to_foundation(self, source, source_name, tableau_index=None):
        if not source:
            print(f"{source_name.capitalize()} pile is empty.")
            return False
        card = source[-1]
        if not self.can_move_to_foundation(card):
            print(f"Cannot move {card} to foundation.")
            return False
        self.save_state()
        source.pop()
        self.foundation[card.suit_index()].append(card)
        self.add_score("Foundation moves", self.SCORE_INCREMENT_FOUNDATION)
        self.award_completion_bonus()
        if tableau_index is not None and not source:
            self.fill_empty_tableau_from_reserve()
        print(f"Moved {card} from {source_name} to foundation.")
        self.auto_move_to_foundation_when_tableau_full()
        return True

    def move_waste_to_foundation(self):
        return self.move_pile_to_foundation(self.waste, "waste")

    def can_move_to_foundation(self, card):
        if self.foundation_base is None:
            return False

        suit_index = card.suit_index()
        foundation_pile = self.foundation[suit_index]

        if not foundation_pile:
            return card.rank == self.foundation_base.rank
        top_card = foundation_pile[-1]
        return (
            card.suit == top_card.suit and card.rank == self.next_rank_after(top_card.rank))

    def can_move_tableau_run_to_tableau(self, source_index, target_index, card_count):
        if (
            not self.is_valid_tableau_index(source_index)
            or not self.is_valid_tableau_index(target_index)
            or source_index == target_index
            or not isinstance(card_count, int)
            or card_count < 1
            or card_count > len(self.tableau[source_index])
        ):
            return False

        cards = self.tableau[source_index][-card_count:]
        if any(
            not self.can_move_to_tableau(cards[index + 1], [cards[index]])
            for index in range(len(cards) - 1)
        ):
            return False

        return self.can_move_to_tableau(cards[0], self.tableau[target_index])

    def move_tableau_to_tableau(self, source_index, target_index, card_count=1):
        if not (
            self.is_valid_tableau_index(source_index)
            and self.is_valid_tableau_index(target_index)
        ):
            return False
        if not self.tableau[source_index]:
            print(f"Source tableau {source_index} is empty.")
            return False

        target_col = self.tableau[target_index]
        if not self.can_move_tableau_run_to_tableau(source_index, target_index, card_count):
            print(f"Cannot move {card_count} card(s) to tableau {target_index + 1}.")
            return False

        self.save_state()
        cards = self.tableau[source_index][-card_count:]
        del self.tableau[source_index][-card_count:]
        target_col.extend(cards)
        self.add_score("Tableau moves", self.SCORE_INCREMENT_MOVE)
        if not self.tableau[source_index]:
            self.fill_empty_tableau_from_reserve()
        self.auto_move_to_foundation_when_tableau_full()
        print(
            f"Moved {card_count} card(s) from tableau "
            f"{source_index + 1} to tableau {target_index + 1}."
        )
        return True

    def is_valid_tableau_index(self, tableau_index):
        """Checks if the given tableau index is valid."""
        return 0 <= tableau_index < len(self.tableau)

    def move_tableau_to_foundation(self, tableau_index):
        """
        Moves the top card from the specified tableau column to the foundation if possible.
        """
        if not self.is_valid_tableau_index(tableau_index) or not self.tableau[tableau_index]:
            print(f"Invalid tableau index: {tableau_index} or empty tableau column.")
            return False
        card = self.tableau[tableau_index][-1]  # Get the top card of the tableau column

        if self.can_move_to_foundation(card):
            self.save_state()
            self.tableau[tableau_index].pop()  # Remove the card from the tableau column
            self.foundation[card.suit_index()].append(card)  # Add the card to the foundation
            self.add_score("Foundation moves", self.SCORE_INCREMENT_FOUNDATION)
            self.award_completion_bonus()
            if not self.tableau[tableau_index]:
                self.fill_empty_tableau_from_reserve()
            self.auto_move_to_foundation_when_tableau_full()
            print(f"Moved {card} from tableau {tableau_index + 1} to foundation.")
            return True
        else:
            print(f"Cannot move {card} from tableau {tableau_index + 1} to foundation.")
            return False

    def undo_move(self):
        """Reverts the game state to the last saved state."""
        if self.history:
            last_state = self.history.pop()
            self.deck = last_state["stock"]
            self.waste = last_state["waste"]
            self.reserve = last_state["reserve"]
            self.tableau = last_state["tableau"]
            self.foundation = last_state["foundation"]
            self.score = last_state["score"]
            self.score_breakdown = last_state["score_breakdown"]
            self.completion_bonus_awarded = last_state["completion_bonus_awarded"]
            self.foundation_base = last_state["foundation_base"]
            self.board_initialized = last_state["board_initialized"]
            print("Undo successful.")
        else:
            print("No moves to undo.")

    def move_reserve(self):
        if not self.reserve:
            print("Reserve pile is empty.")
            return False
        card = self.reserve[-1]
        target = next(
            (i for i, column in enumerate(self.tableau)
             if self.can_move_to_tableau(card, column)),
            None,
        )
        if target is not None:
            return self.move_pile_to_tableau(self.reserve, "reserve", target)
        print(f"No valid moves for {card} from reserve.")
        return False

    def find_hint(self):
        if not self.board_initialized:
            return ("start_game",)

        for source_index, column in enumerate(self.tableau):
            if column and self.can_move_to_foundation(column[-1]):
                return ("tableau_foundation", source_index)

        if self.waste and self.can_move_to_foundation(self.waste[-1]):
            return ("waste_foundation",)

        if self.waste:
            for target_index, column in enumerate(self.tableau):
                if self.can_move_to_tableau(self.waste[-1], column):
                    return ("waste_tableau", target_index)

        for source_index, column in enumerate(self.tableau):
            for card_count in range(1, len(column) + 1):
                for target_index in range(len(self.tableau)):
                    if self.can_move_tableau_run_to_tableau(
                        source_index, target_index, card_count
                    ):
                        return ("tableau_tableau", source_index, card_count, target_index)

        if self.deck or self.waste:
            return ("draw_stock",)

        return None

    def auto_complete_game(self):
        """Play exposed foundation and waste-to-tableau cards through stock cycles."""
        block_reason = self.auto_complete_block_reason()
        if block_reason:
            print(f"Auto Complete unavailable: {block_reason}")
            return 0

        moved_count = 0
        recycle_count = 0
        has_recycled = False
        moves_since_recycle = 0
        while True:
            moved = False
            sources = [
                (column, f"tableau {index + 1}", index)
                for index, column in enumerate(self.tableau) if column
            ]
            if self.reserve:
                sources.append((self.reserve, "reserve", None))
            if self.waste:
                sources.append((self.waste, "waste", None))

            for source, source_name, tableau_index in sources:
                card = source[-1]
                if not self.can_move_to_foundation(card):
                    continue
                self.save_state()
                source.pop()
                self.foundation[card.suit_index()].append(card)
                self.add_score("Foundation moves", self.SCORE_INCREMENT_FOUNDATION)
                self.award_completion_bonus()
                print(f"Auto-finished {card} from {source_name} to foundation.")
                if tableau_index is not None and not source:
                    self.fill_empty_tableau_from_reserve()
                moved_count += 1
                moves_since_recycle += 1
                moved = True
                break

            if not moved and self.waste:
                target_index = next(
                    (
                        index for index, column in enumerate(self.tableau)
                        if self.can_move_to_tableau(self.waste[-1], column)
                    ),
                    None,
                )
                if target_index is not None:
                    self.move_waste_to_tableau(target_index)
                    moved_count += 1
                    moves_since_recycle += 1
                    moved = True

            if moved:
                continue

            if not moved:
                if self.deck:
                    self.draw_card()
                    continue

                if self.waste and (
                    not has_recycled
                    or moves_since_recycle > 0
                ):
                    self.draw_card()
                    recycle_count += 1
                    has_recycled = True
                    moves_since_recycle = 0
                    continue

                if recycle_count:
                    print(
                        "Auto Finish stopped after cycling the stock; "
                        "no more tableau or foundation moves were available."
                    )
                return moved_count

    def auto_complete_block_reason(self):
        if not self.board_initialized:
            return "Start the game before using Auto Complete."
        if self.reserve:
            return "Use all reserve cards before using Auto Complete."
        if len(self.waste) > self.AUTO_COMPLETE_WASTE_LIMIT:
            return (
                f"The waste must have {self.AUTO_COMPLETE_WASTE_LIMIT} "
                "cards or fewer before using Auto Complete."
            )
        return None

    def can_auto_complete(self):
        if self.auto_complete_block_reason():
            return False

        simulation = copy.copy(self)
        simulation.deck = self.deck[:]
        simulation.waste = self.waste[:]
        simulation.reserve = self.reserve[:]
        simulation.tableau = [column[:] for column in self.tableau]
        simulation.foundation = [pile[:] for pile in self.foundation]
        simulation.score_breakdown = self.score_breakdown.copy()
        simulation.history = []

        with redirect_stdout(StringIO()):
            simulation.auto_complete_game()
        return simulation.is_won()

class CanfieldGUI:
    COLORS = {
        "felt": "#0B5D3B",
        "panel": "#14734A",
        "panel_active": "#1B8055",
        "text": "#F4F7F2",
        "muted": "#C6D9CD",
        "accent": "#F2C14E",
        "selection": "#56CFE1",
    }
    HELP_TEXT = (
        "OBJECTIVE\n"
        "Move all 52 cards onto the four foundation piles.\n\n"
        "STARTING THE GAME\n"
        "The first click on the stock starts the deal. It reveals the "
        "foundation's starting rank and deals the tableau.\n\n"
        "FOUNDATIONS\n"
        "Build each suit upward in rank, starting with the rank shown by "
        "the first foundation card. King wraps around to Ace.\n\n"
        "TABLEAU\n"
        "Build downward by one rank, alternating red and black suits. You "
        "can move a valid descending sequence together. While reserve cards "
        "remain, only the top reserve card can fill an empty tableau column; "
        "after the reserve is empty, any legal card can fill an empty column.\n\n"
        "STOCK AND WASTE\n"
        "Choose Draw 1 or Draw 3 when starting or restarting. Each stock "
        "click draws "
        "up to that many cards to the waste; only its top card can be played. "
        "When the stock is empty, click it to recycle the waste back into the "
        "stock.\n\n"
        "MOVING CARDS\n"
        "Click a waste card, then click a tableau column to move it there. "
        "Double-click the waste card to try moving it to a foundation. "
        "Click a movable tableau card or run, then click its destination.\n\n"
        "RESERVE AND AUTOMATIC MOVES\n"
        "Playable reserve cards move automatically. Empty tableau columns "
        "are refilled from the reserve when possible.\n\n"
        "CONTROLS\n"
        "Undo reverses the last move. Hint highlights a suggested move. "
        "Auto Finish plays available moves to the foundations until no "
        "progress can be made. Score Details shows how your score was earned. "
        "The selected difficulty is shown in the score header while playing."
    )

    def __init__(self, game):
        self.game = game
        self.selected_source = None
        self.hint_widgets = []
        self.tableau_column_frames = []
        self.tableau_selection_frames = []
        self.auto_complete_check_state = None
        self.auto_complete_check_result = False
        self.auto_complete_prompt_state = None
        self.stock_cycle_has_legal_move = False
        self.stock_cycle_start_position = None
        self.no_moves_prompt_state = None
        self.game_over = False
        self.start_cancelled = False
        self.root = tk.Tk()
        self.root.title("Canfield Solitaire")
        self.root.configure(bg=self.COLORS["felt"])
        self.deal_animation_active = False
        self.deal_visible_tableau = [0] * len(self.game.tableau)
        self.deal_foundation_visible = False
        self.deal_reserve_visible = False
        self.deal_stock_visible = False
        self.deal_steps = []
        self.deal_step_index = 0
        self.deal_after_id = None

        self.root.withdraw()
        self.show_help(wait_for_close=True)
        draw_count = self.ask_difficulty()
        if draw_count is None:
            self.start_cancelled = True
            self.root.destroy()
            return
        self.game.draw_count = draw_count
        self.root.deiconify()

        self.create_frames()
        self.win_label = tk.Label(
            self.root,
            text="YOU WIN!",
            font=("Segoe UI", 32, "bold"),
            bg=self.COLORS["panel"],
            fg=self.COLORS["accent"],
            padx=28,
            pady=16,
            relief="solid",
            bd=3,
        )
        self.card_images = self.load_card_images()
        self.start_deal_animation()

    def ask_difficulty(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Choose Difficulty")
        dialog.configure(bg=self.COLORS["felt"])
        dialog.resizable(False, False)
        if self.root.state() != "withdrawn":
            dialog.transient(self.root)

        result = {"draw_count": None}

        def choose_draw_count(draw_count):
            result["draw_count"] = draw_count
            dialog.destroy()

        tk.Label(
            dialog,
            text="Choose your stock draw difficulty",
            font=("Segoe UI", 13, "bold"),
            bg=self.COLORS["felt"],
            fg=self.COLORS["text"],
        ).pack(padx=22, pady=(20, 12))
        tk.Label(
            dialog,
            text="Draw one card for an easier game, or three for a challenge.",
            font=("Segoe UI", 9),
            bg=self.COLORS["felt"],
            fg=self.COLORS["muted"],
        ).pack(padx=22, pady=(0, 14))

        choices = tk.Frame(dialog, bg=self.COLORS["felt"])
        choices.pack(padx=16, pady=(0, 18))
        for label, draw_count in CanfieldSolitaire.DRAW_MODES.items():
            tk.Button(
                choices,
                text=f"Draw {label}",
                command=lambda count=draw_count: choose_draw_count(count),
                font=("Segoe UI", 10, "bold"),
                bg=self.COLORS["panel"],
                fg=self.COLORS["text"],
                activebackground=self.COLORS["panel_active"],
                activeforeground=self.COLORS["text"],
                relief="flat",
                padx=14,
                pady=8,
                cursor="hand2",
            ).pack(side="left", padx=6)
        tk.Button(
            choices,
            text="Cancel",
            command=dialog.destroy,
            font=("Segoe UI", 10, "bold"),
            bg=self.COLORS["panel"],
            fg=self.COLORS["text"],
            activebackground=self.COLORS["panel_active"],
            activeforeground=self.COLORS["text"],
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
        ).pack(side="left", padx=6)

        dialog.update_idletasks()
        width, height = dialog.winfo_reqwidth(), dialog.winfo_reqheight()
        x = (dialog.winfo_screenwidth() - width) // 2
        y = (dialog.winfo_screenheight() - height) // 2
        dialog.geometry(f"+{x}+{y}")
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.grab_set()
        dialog.focus_force()
        self.root.wait_window(dialog)
        return result["draw_count"]

    def start_deal_animation(self):
        """Reveals the initial cards one at a time."""
        if self.deal_after_id is not None:
            self.root.after_cancel(self.deal_after_id)
            self.deal_after_id = None

        self.deal_animation_active = True
        self.deal_visible_tableau = [0] * len(self.game.tableau)
        self.deal_foundation_visible = False
        self.deal_reserve_visible = False
        self.deal_stock_visible = False
        self.deal_steps = []

        if self.game.reserve:
            self.deal_steps.append(("reserve", 0))
        if any(self.game.foundation):
            self.deal_steps.append(("foundation", 0))
        for card_index in range(max(map(len, self.game.tableau), default=0)):
            for column_index, column in enumerate(self.game.tableau):
                if len(column) > card_index:
                    self.deal_steps.append(("tableau", column_index))
        if self.game.deck or self.game.waste:
            self.deal_steps.append(("draw_stock", 0))

        self.deal_step_index = 0
        self.update_gui()
        self.deal_after_id = self.root.after(140, self.deal_next_card)

    def deal_next_card(self):
        """Reveals the next card in the opening deal."""
        self.deal_after_id = None
        if self.deal_step_index >= len(self.deal_steps):
            self.deal_animation_active = False
            self.update_gui()
            return

        pile, index = self.deal_steps[self.deal_step_index]
        self.deal_step_index += 1
        if pile == "foundation":
            self.deal_foundation_visible = True
            changed = ["foundation"]
        elif pile == "reserve":
            self.deal_reserve_visible = True
            changed = ["reserve"]
        elif pile == "draw_stock":
            self.deal_stock_visible = True
            changed = ["draw_stock"]
        else:
            self.deal_visible_tableau[index] += 1
            changed = ["tableau"]

        self.update_gui(parts_to_update=changed)
        self.deal_after_id = self.root.after(140, self.deal_next_card)

    def create_frames(self):
        """
        Creates frames for different sections of the game.
        """
        self.score_label = tk.Label(
            self.root,
            text=self.score_header_text(),
            font=("Segoe UI", 17, "bold"), bg=self.COLORS["felt"],
            fg=self.COLORS["text"], pady=8,
        )
        for name in (
            "foundation_frame", "reserve_frame", "tableau_frame",
            "draw_deck_frame", "waste_frame", "controls_frame",
        ):
            setattr(self, name, tk.Frame(self.root, bg=self.COLORS["felt"]))

        self.score_label.grid(row=0, column=0, columnspan=5, padx=12, pady=(12, 4))
        layout = (
            ("foundation_frame", 1, 1, 4, 8, 8, ""),
            ("reserve_frame", 2, 0, 1, 10, 8, "n"),
            ("tableau_frame", 2, 1, 4, 8, 8, "n"),
            ("draw_deck_frame", 3, 0, 1, 10, 8, "n"),
            ("waste_frame", 3, 1, 2, 8, 8, "n"),
            ("controls_frame", 4, 0, 5, 8, (0, 10), "nsew"),
        )
        for name, row, column, span, padx, pady, sticky in layout:
            getattr(self, name).grid(
                row=row, column=column, columnspan=span,
                padx=padx, pady=pady, sticky=sticky,
            )

        for row, weight in enumerate((0, 0, 1, 0, 0)):
            self.root.grid_rowconfigure(row, weight=weight)
        for column in range(5):
            self.root.grid_columnconfigure(column, weight=1)

        self.controls_frame.grid_columnconfigure(0, weight=1)
        button_bar = tk.Frame(self.controls_frame, bg=self.COLORS["felt"])
        button_bar.grid(row=0, column=0, pady=6)
        style = dict(
            font=("Segoe UI", 10, "bold"), bg=self.COLORS["panel"],
            fg=self.COLORS["text"], activebackground=self.COLORS["panel_active"],
            activeforeground=self.COLORS["text"], relief="flat",
            padx=14, pady=9, cursor="hand2",
        )
        for text, command in (
            ("Help", self.show_help),
            ("Undo", self.undo_move_gui),
            ("Hint", self.show_hint),
            ("Auto Finish", self.auto_finish_gui),
            ("Score Details", self.show_score_breakdown),
            ("Restart", self.restart_game_gui),
        ):
            tk.Button(button_bar, text=text, command=command, **style).pack(
                side="left", padx=5
            )

    def load_card_images(self):
        """
        Loads card images into a dictionary.
        """
        suits = {'H': 'hearts', 'D': 'diamonds', 'C': 'clubs', 'S': 'spades'}
        ranks = {'2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9',
                 '10': '10', 'Jack': 'jack', 'Queen': 'queen', 'King': 'king', 'Ace': 'ace'}

        def load_image(file_path):
            try:
                return tk.PhotoImage(file=str(file_path))
            except Exception as e:
                print(f"Error loading image {file_path}: {e}")
                return None

        image_dir = Path(__file__).resolve().parent / "Large"
        images = {
            f"{rank}{suit}": load_image(image_dir / f"{rank_name}_of_{suit_name}.png")
            for suit, suit_name in suits.items()
            for rank, rank_name in ranks.items()
        }
        self.card_back_image = load_image(image_dir / "card_back.png")
        images["back"] = self.card_back_image
        return images

    def get_card_image(self, card):
        """
        Retrieves the image for a given card.
        If the card image is not found, returns the card back image.
        """
        return self.card_images.get(f"{card.rank}{card.suit}", self.card_back_image) if card else self.card_back_image

    def update_gui(self, parts_to_update=None):
        """
        Updates the GUI to reflect the current game state.
        :param parts_to_update: List of parts to update (e.g., ["score", "foundation"]). Updates all if None.
        """
        self.clear_hint()
        renderers = {
            "foundation": (self.foundation_frame, self.display_foundation),
            "tableau": (self.tableau_frame, self.display_tableau),
            "reserve": (self.reserve_frame, self.display_reserve),
            "draw_stock": (self.draw_deck_frame, self.display_draw_deck),
            "waste": (self.waste_frame, self.display_waste),
        }
        if parts_to_update is None:
            parts_to_update = ["score", *renderers]
        if "score" in parts_to_update:
            self.update_score()
        for part in parts_to_update:
            if part not in renderers:
                continue
            frame, render = renderers[part]
            for widget in frame.winfo_children():
                widget.destroy()
            render()
        if self.game.is_won():
            self.win_label.place(relx=0.5, rely=0.5, anchor="center")
            self.win_label.lift()
        else:
            self.win_label.place_forget()
        self.fit_window_to_content()
        self.maybe_prompt_auto_complete()
        self.maybe_prompt_no_moves()

    def maybe_prompt_auto_complete(self):
        if (
            self.deal_animation_active
            or not self.game.board_initialized
            or self.game.is_won()
            or self.game_over
        ):
            return

        position = tuple(
            tuple((card.rank, card.suit) for card in pile)
            for pile in (
                self.game.deck,
                self.game.waste,
                self.game.reserve,
                *self.game.tableau,
                *self.game.foundation,
            )
        )
        if position != self.auto_complete_check_state:
            self.auto_complete_check_state = position
            self.auto_complete_check_result = self.game.can_auto_complete()

        if (
            not self.auto_complete_check_result
            or position == self.auto_complete_prompt_state
        ):
            return

        self.auto_complete_prompt_state = position
        if messagebox.askyesno(
            "Auto Complete",
            "The remaining cards can be moved to the foundations automatically. "
            "Would you like to finish the game now?",
            parent=self.root,
        ):
            self.auto_finish_gui(ask_confirmation=False)

    def _game_position(self):
        return tuple(
            tuple((card.rank, card.suit) for card in pile)
            for pile in (
                self.game.deck,
                self.game.waste,
                self.game.reserve,
                *self.game.tableau,
                *self.game.foundation,
            )
        )

    def _board_position(self):
        return tuple(
            tuple((card.rank, card.suit) for card in pile)
            for pile in (
                self.game.reserve,
                *self.game.tableau,
                *self.game.foundation,
            )
        )

    def maybe_prompt_no_moves(self):
        if (
            self.deal_animation_active
            or not self.game.board_initialized
            or self.game.is_won()
            or self.game_over
        ):
            return

        hint = self.game.find_hint()
        if hint is not None and hint[0] != "draw_stock":
            self.stock_cycle_has_legal_move = True
            return
        if hint is None:
            self.show_no_moves_advice()

    def show_no_moves_advice(self, full_stock_cycle=False):
        if self.game.is_won():
            return
        position = self._game_position()
        if position == self.no_moves_prompt_state:
            return
        self.no_moves_prompt_state = position
        self.game_over = True
        message = (
            "No playable moves were found during a full stock cycle. "
            "Start a new game using Restart."
            if full_stock_cycle
            else "No legal moves remain. Start a new game using Restart."
        )
        messagebox.showinfo(
            "Game Over",
            message,
            parent=self.root,
        )

    def finish_stock_cycle(self):
        if self.game_over:
            return True
        board_position = self._board_position()
        if board_position != self.stock_cycle_start_position:
            print(
                "No game over: tableau, reserve, or foundations changed "
                "during this stock cycle."
            )
            self.stock_cycle_start_position = board_position
            self.stock_cycle_has_legal_move = False
            return False
        if self.stock_cycle_has_legal_move:
            print("No game over: a playable move was found during this stock cycle.")
        else:
            print("No playable moves found during a full stock cycle; ending game.")
            self.show_no_moves_advice(full_stock_cycle=True)
            return self.game_over
        self.stock_cycle_start_position = board_position
        self.stock_cycle_has_legal_move = False
        return False

    def clear_hint(self):
        for widget in self.hint_widgets:
            widget.config(highlightthickness=0)
        self.hint_widgets.clear()

    def show_hint(self):
        if self.deal_animation_active or self.game_over:
            return

        if self.selected_source is not None:
            self.selected_source = None
            self.update_gui(parts_to_update=["tableau", "waste"])
        else:
            self.clear_hint()
        hint = self.game.find_hint()
        if hint is None:
            return

        hint_type = hint[0]
        widgets = []
        if hint_type == "start_game":
            widgets = [self.stock_card_widget]
        elif hint_type == "tableau_foundation":
            source_index = hint[1]
            card = self.game.tableau[source_index][-1]
            foundation_index = card.suit_index()
            widgets = [
                self.tableau_card_widgets[source_index][-1],
                self.foundation_card_widgets[foundation_index]
                or self.foundation_empty_widgets[foundation_index],
            ]
        elif hint_type == "waste_foundation":
            card = self.game.waste[-1]
            foundation_index = card.suit_index()
            widgets = [
                self.waste_card_widget,
                self.foundation_card_widgets[foundation_index]
                or self.foundation_empty_widgets[foundation_index],
            ]
        elif hint_type == "waste_tableau":
            target_index = hint[1]
            widgets = [self.waste_card_widget]
            widgets.append(
                self.tableau_card_widgets[target_index][-1]
                if self.game.tableau[target_index]
                else self.tableau_empty_widgets[target_index]
            )
        elif hint_type == "tableau_tableau":
            source_index, card_count, target_index = hint[1:]
            widgets = self.tableau_card_widgets[source_index][-card_count:]
            widgets.append(
                self.tableau_card_widgets[target_index][-1]
                if self.game.tableau[target_index]
                else self.tableau_empty_widgets[target_index]
            )
        elif hint_type == "draw_stock":
            widgets = [self.stock_card_widget]

        self.hint_widgets = [widget for widget in widgets if widget is not None]
        for widget in self.hint_widgets:
            widget.config(
                highlightbackground=self.COLORS["accent"],
                highlightcolor=self.COLORS["accent"],
                highlightthickness=3,
            )

    def fit_window_to_content(self):
        self.root.update_idletasks()
        screen_width = max(1, self.root.winfo_screenwidth() - 40)
        screen_height = max(1, self.root.winfo_screenheight() - 80)
        size = (
            min(max(self.root.winfo_reqwidth(), self.root.winfo_width()), screen_width),
            min(max(self.root.winfo_reqheight(), self.root.winfo_height()), screen_height),
        )
        x = (self.root.winfo_screenwidth() - size[0]) // 2
        y = (self.root.winfo_screenheight() - size[1]) // 2
        self.root.geometry(f"{size[0]}x{size[1]}+{x}+{y}")

    def clear_frames(self):
        """Clears all widgets from the frames."""
        self.clear_hint()
        for frame in (
            self.foundation_frame, self.tableau_frame, self.reserve_frame,
            self.draw_deck_frame, self.waste_frame,
        ):
            for widget in frame.winfo_children():
                widget.destroy()

    def update_score(self):
        """Updates the score label."""
        self.score_label.config(text=self.score_header_text())

    def score_header_text(self):
        draw_mode = f"DRAW {self.game.draw_count}"
        return (
            f"CANFIELD SOLITAIRE     |     SCORE  {self.game.score}"
            f"     |     DIFFICULTY  {draw_mode}"
        )

    def section_heading(self, frame, text, columnspan=1, pady=(0, 6)):
        tk.Label(
            frame, text=text, font=("Segoe UI", 9, "bold"),
            bg=self.COLORS["felt"], fg=self.COLORS["muted"],
        ).grid(row=0, column=0, columnspan=columnspan, pady=pady)

    def empty_slot(self, frame, row=1, column=0, columnspan=1, padx=0):
        label = tk.Label(
            frame, text="EMPTY", font=("Segoe UI", 8, "bold"),
            bg=self.COLORS["panel"], fg=self.COLORS["muted"],
            width=12, height=7, relief="groove", bd=1,
        )
        label.grid(row=row, column=column, columnspan=columnspan, padx=padx, sticky="nsew")
        return label

    def display_card(self, frame, card, column=0, columnspan=1, padx=0):
        card_image = self.get_card_image(card)
        label = tk.Label(
            frame,
            image=card_image,
            bg=self.COLORS["felt"],
            highlightthickness=0,
            bd=0,
        )
        label.image = card_image
        label.grid(row=1, column=column, columnspan=columnspan, padx=padx)
        return label

    def display_foundation(self):
        """Displays the foundation piles."""
        self.section_heading(self.foundation_frame, "FOUNDATIONS", columnspan=4)
        self.foundation_card_widgets = [None] * len(self.game.foundation)
        self.foundation_empty_widgets = [None] * len(self.game.foundation)
        for i, pile in enumerate(self.game.foundation):
            if pile and (
                not self.deal_animation_active or self.deal_foundation_visible
            ):
                lbl = self.display_card(
                    self.foundation_frame, pile[-1], column=i, padx=5
                )
                self.foundation_card_widgets[i] = lbl
                lbl.grid_configure(sticky="nsew")
            else:
                self.foundation_empty_widgets[i] = self.empty_slot(
                    self.foundation_frame, column=i, padx=5
                )

    def display_tableau(self):
        """Displays the tableau piles in a grid layout."""
        self.section_heading(self.tableau_frame, "TABLEAU", columnspan=4, pady=(0, 4))
        self.tableau_card_widgets = [[] for _ in self.game.tableau]
        self.tableau_empty_widgets = [None] * len(self.game.tableau)
        self.tableau_column_frames = []
        self.tableau_selection_frames = []
        for col_index, column in enumerate(self.game.tableau):
            visible_count = (
                self.deal_visible_tableau[col_index]
                if self.deal_animation_active
                else len(column)
            )
            visible_column = column[:visible_count]
            column_frame = tk.Frame(self.tableau_frame, bg=self.COLORS["felt"])
            column_frame.grid(row=1, column=col_index, padx=6, pady=4, sticky="n")
            self.tableau_column_frames.append(column_frame)
            self.tableau_selection_frames.append(None)
            card_labels = []

            for row_index, card in enumerate(visible_column):
                card_label = self.display_card(column_frame, card)
                card_labels.append(card_label)
                self.tableau_card_widgets[col_index].append(card_label)
                card_label.bind("<Button-1>", lambda event, col=col_index, c=card, w=card_label:
                                self.handle_tableau_click(col, c, w))
                card_label.bind(
                    "<Double-1>",
                    lambda event, col=col_index: self.move_tableau_to_foundation_gui(col),
                )
                if len(visible_column) <= 1:
                    card_label.grid(row=row_index, column=0, pady=5, sticky="nsew")

            if len(visible_column) > 1:
                card_width = max(label.winfo_reqwidth() for label in card_labels)
                card_height = max(label.winfo_reqheight() for label in card_labels)
                margin = 3
                column_frame.configure(
                    width=card_width + margin * 2,
                    height=card_height + (len(visible_column) - 1) * 24 + margin * 2,
                )
                column_frame.grid_propagate(False)
                for row_index, card_label in enumerate(card_labels):
                    card_label.place(x=margin, y=margin + row_index * 24)

            if not visible_column:
                empty_label = self.empty_slot(column_frame, row=0)
                self.tableau_empty_widgets[col_index] = empty_label
                empty_label.bind("<Button-1>", lambda event, col=col_index: self.handle_tableau_click(col))

        self.update_tableau_selection_highlights()

    def update_tableau_selection_highlights(self):
        selected_column = None
        selected_count = 0
        if isinstance(self.selected_source, tuple):
            _, selected_column, selected_count = self.selected_source

        for frame in self.tableau_selection_frames:
            if frame is not None:
                frame.destroy()
        self.tableau_selection_frames = [None] * len(self.tableau_column_frames)

        for column_index, widgets in enumerate(self.tableau_card_widgets):
            column_selection_count = (
                min(selected_count, len(widgets))
                if column_index == selected_column
                else 0
            )
            selected_start = len(widgets) - column_selection_count
            for card_index, widget in enumerate(widgets):
                is_selected = (
                    column_selection_count == 1 and card_index >= selected_start
                )
                widget.config(
                    highlightbackground=self.COLORS["selection"],
                    highlightcolor=self.COLORS["selection"],
                    highlightthickness=3 if is_selected else 0,
                )

            if column_selection_count > 1:
                column_frame = self.tableau_column_frames[column_index]
                card_width = max(widget.winfo_reqwidth() for widget in widgets)
                card_height = max(widget.winfo_reqheight() for widget in widgets)
                margin = 3
                selection_frame = tk.Frame(
                    column_frame,
                    bg=self.COLORS["selection"],
                    bd=0,
                    highlightthickness=0,
                )
                selection_frame.place(
                    x=0,
                    y=selected_start * 24,
                    width=card_width + margin * 2,
                    height=card_height + (column_selection_count - 1) * 24 + margin * 2,
                )
                selection_frame.lower()
                self.tableau_selection_frames[column_index] = selection_frame

    def display_reserve(self):
        """Displays the reserve pile."""
        self.section_heading(
            self.reserve_frame, f"RESERVE  -  {len(self.game.reserve)}"
        )
        self.reserve_card_widget = None
        if self.game.reserve and (
            not self.deal_animation_active or self.deal_reserve_visible
        ):
            card = self.game.reserve[-1]  # Get the top card of the reserve pile
            card_label = self.display_card(self.reserve_frame, card)
            self.reserve_card_widget = card_label
            card_label.grid_configure(sticky="nsew")
        else:
            self.empty_slot(self.reserve_frame)

    def display_draw_deck(self):
        """Displays the draw stock."""
        self.section_heading(self.draw_deck_frame, f"STOCK  -  {len(self.game.deck)}")
        self.stock_card_widget = None
        if (not self.deal_animation_active or self.deal_stock_visible) and (
            self.game.deck or self.game.waste
        ):
            card_label = self.display_card(self.draw_deck_frame, None)
            self.stock_card_widget = card_label
            card_label.grid_configure(sticky="nsew")
            card_label.bind("<Button-1>", lambda event: self.drew_card())
        elif not self.game.deck and not self.game.waste:
            self.empty_slot(self.draw_deck_frame)

    def display_waste(self):
        """Displays the waste pile."""
        self.waste_frame.grid_propagate(True)
        self.waste_frame.configure(width=0, height=0)
        self.section_heading(self.waste_frame, f"WASTE  -  {len(self.game.waste)}")
        self.waste_card_widget = None

        visible_cards = self._visible_waste_cards()
        if not visible_cards:
            self.empty_slot(self.waste_frame)
            return

        card_labels = []
        for card in visible_cards:
            card_label = self.display_card(self.waste_frame, card)
            card_labels.append(card_label)

        self.waste_card_widget = card_labels[-1]
        self.waste_card_widget.bind(
            "<Button-1>",
            lambda event, c=visible_cards[-1], w=self.waste_card_widget:
                self.select_waste_card(c, w),
        )
        self.waste_card_widget.bind(
            "<Double-1>", lambda event: self.move_waste_gui()
        )

        if len(card_labels) == 1:
            self.waste_card_widget.grid_configure(pady=(0, 4))
            return

        self.waste_frame.update_idletasks()
        card_width = max(label.winfo_reqwidth() for label in card_labels)
        card_height = max(label.winfo_reqheight() for label in card_labels)
        offset = max(18, card_width // 4)
        heading_height = 24
        self.waste_frame.configure(
            width=card_width + offset * (len(card_labels) - 1),
            height=card_height + heading_height,
        )
        self.waste_frame.grid_propagate(False)
        for index, card_label in enumerate(card_labels):
            card_label.place(x=index * offset, y=heading_height)

    def _visible_waste_cards(self):
        return self.game.waste[-self.game.draw_count:]

    def drew_card(self):
        if self.deal_animation_active or self.game_over:
            return
        if not self.game.board_initialized:
            self.game.initialize_play_area()
            self.selected_source = None
            self.stock_cycle_has_legal_move = False
            self.stock_cycle_start_position = self._board_position()
            self.update_gui(parts_to_update=[
                "draw_stock", "waste", "foundation", "tableau",
                "reserve", "score",
            ])
            return
        recycling_stock = not self.game.deck and bool(self.game.waste)
        if recycling_stock and self.finish_stock_cycle():
            return
        self.game.draw_card()
        self.update_gui(parts_to_update=["draw_stock", "waste", "score"])

    def select_card(self, card, widget):
        """
        Highlights the selected card only if it is moveable.
        """
        can_move = isinstance(card, Card) and (
            any(
                self.game.can_move_to_tableau(card, tableau_column)
                for tableau_column in self.game.tableau
            )
            or self.game.can_move_to_foundation(card)
        )
        if can_move:
            widget.config(
                highlightbackground=self.COLORS["selection"],
                highlightcolor=self.COLORS["selection"],
                highlightthickness=3,
            )
            print(f"Selected card: {card}")
        else:
            print(f"Card {card} is not moveable.")

    def select_waste_card(self, card, widget):
        if self.deal_animation_active or self.game_over:
            return
        self.clear_hint()
        if self.selected_source == "waste":
            return
        self.selected_source = "waste"
        widget.config(
            highlightbackground=self.COLORS["selection"],
            highlightcolor=self.COLORS["selection"],
            highlightthickness=3,
        )

    def handle_tableau_click(self, tableau_index, card=None, widget=None):
        if self.deal_animation_active or self.game_over:
            return
        self.clear_hint()
        if self.selected_source == "waste":
            if self.move_waste_gui(tableau_index):
                return
        if isinstance(self.selected_source, tuple):
            source_index, card_count = self.selected_source[1:]
            self.selected_source = None
            if source_index != tableau_index:
                self.move_tableau_to_tableau_gui(source_index, tableau_index, card_count)
            else:
                self.update_tableau_selection_highlights()
            return
        if card is None or not self.game.tableau[tableau_index]:
            return
        card_count = len(self.game.tableau[tableau_index]) - self.game.tableau[tableau_index].index(card)
        if any(self.game.can_move_tableau_run_to_tableau(tableau_index, target, card_count)
               for target in range(len(self.game.tableau)) if target != tableau_index):
            self.selected_source = ("tableau", tableau_index, card_count)
            self.update_tableau_selection_highlights()
            print(f"Selected {card_count} card(s) from tableau {tableau_index + 1}.")
        else:
            print("The selected tableau cards cannot be moved as a valid run.")

    def move_waste_gui(self, tableau_index=None):
        if self.deal_animation_active or self.game_over:
            return
        self.clear_hint()
        moved = (
            self.game.move_waste_to_foundation()
            if tableau_index is None
            else self.game.move_waste_to_tableau(tableau_index)
        )
        if moved:
            self.selected_source = None
            self.update_gui(parts_to_update=["waste", "tableau", "foundation", "reserve", "score"])
        else:
            self.selected_source = None
            self.update_gui(parts_to_update=["waste"])
            if tableau_index is None:
                print("No valid moves for the waste card; selection canceled.")
            else:
                print("Invalid destination for the waste card; selection canceled.")
        return moved

    def undo_move_gui(self):
        """
        Handles the Undo button click.
        Reverts the game state to the last saved state and updates the GUI.
        """
        if self.deal_animation_active or self.game_over:
            return
        self.game.undo_move()
        self.update_gui()  # Refresh the entire GUI

    def show_score_breakdown(self):
        lines = [
            f"{category}: {points:+d}"
            for category, points in self.game.score_breakdown.items()
        ]
        lines.append(f"\nTotal score: {self.game.score}")
        messagebox.showinfo("Score Breakdown", "\n".join(lines), parent=self.root)

    def show_help(self, wait_for_close=False):
        help_window = tk.Toplevel(self.root)
        help_window.title("Canfield Solitaire Help")
        help_window.configure(bg=self.COLORS["felt"])
        if self.root.state() != "withdrawn":
            help_window.transient(self.root)
        help_window.resizable(False, False)

        content = tk.Frame(help_window, bg=self.COLORS["felt"], padx=16, pady=14)
        content.pack(fill="both", expand=True)
        tk.Label(
            content,
            text="How to Play Canfield",
            font=("Segoe UI", 16, "bold"),
            bg=self.COLORS["felt"],
            fg=self.COLORS["text"],
        ).pack(anchor="w", pady=(0, 10))

        text_frame = tk.Frame(content, bg=self.COLORS["felt"])
        text_frame.pack(fill="both", expand=True)
        rules = tk.Text(
            text_frame,
            width=72,
            height=25,
            wrap="word",
            font=("Segoe UI", 10),
            bg=self.COLORS["panel"],
            fg=self.COLORS["text"],
            relief="flat",
            padx=12,
            pady=10,
        )
        rules.insert("1.0", self.HELP_TEXT)
        rules.configure(state="disabled")
        rules.pack(side="left", fill="both", expand=True)
        scrollbar = tk.Scrollbar(text_frame, command=rules.yview)
        scrollbar.pack(side="right", fill="y")
        rules.configure(yscrollcommand=scrollbar.set)

        tk.Button(
            content,
            text="Close",
            command=help_window.destroy,
            font=("Segoe UI", 10, "bold"),
            bg=self.COLORS["panel"],
            fg=self.COLORS["text"],
            activebackground=self.COLORS["panel_active"],
            activeforeground=self.COLORS["text"],
            relief="flat",
            padx=16,
            pady=7,
            cursor="hand2",
        ).pack(anchor="e", pady=(10, 0))

        width, height = 650, 590
        x = (help_window.winfo_screenwidth() - width) // 2
        y = (help_window.winfo_screenheight() - height) // 2
        help_window.geometry(f"{width}x{height}+{max(0, x)}+{max(0, y)}")
        help_window.protocol("WM_DELETE_WINDOW", help_window.destroy)
        help_window.bind("<Escape>", lambda _event: help_window.destroy())
        help_window.grab_set()
        help_window.focus_set()
        if wait_for_close:
            self.root.wait_window(help_window)

    def auto_finish_gui(self, ask_confirmation=True):
        if self.deal_animation_active or self.game_over:
            return
        block_reason = self.game.auto_complete_block_reason()
        if block_reason:
            messagebox.showinfo(
                "Auto Finish",
                block_reason,
                parent=self.root,
            )
            return
        if ask_confirmation and not messagebox.askyesno(
            "Auto Finish",
            "Play legal foundation moves and move playable waste cards to "
            "the tableau, drawing and recycling the stock as needed? "
            "Auto Finish stops after a full stock cycle with no progress.",
            parent=self.root,
        ):
            return

        moved_count = self.game.auto_complete_game()
        self.selected_source = None
        self.update_gui()
        if moved_count:
            print(f"Auto Finish played {moved_count} card(s).")
        print(
            "Auto Finish stopped because no more tableau or foundation "
            "moves were available."
        )

    def restart_game_gui(self):
        """
        Handles the Restart button click.
        Resets the game state and updates the GUI.
        """
        draw_count = self.ask_difficulty()
        if draw_count is None:
            return
        self.game = CanfieldSolitaire(draw_count=draw_count)
        self.auto_complete_check_state = None
        self.auto_complete_check_result = False
        self.auto_complete_prompt_state = None
        self.stock_cycle_has_legal_move = False
        self.stock_cycle_start_position = None
        self.no_moves_prompt_state = None
        self.game_over = False
        self.clear_frames()  # Clear all frames
        self.selected_source = None
        self.start_deal_animation()
        print("Game restarted.")

    def move_tableau_to_foundation_gui(self, tableau_index):
        """
        Handles moving the top card from a tableau column to the foundation.
        """
        if self.deal_animation_active or self.game_over:
            return
        self.clear_hint()
        if self.game.move_tableau_to_foundation(tableau_index):
            self.update_gui(parts_to_update=["tableau", "foundation", "reserve", "score"])
        else:
            print(f"No valid moves for tableau column {tableau_index + 1} to foundation.")

    def move_tableau_to_tableau_gui(self, source_index, target_index, card_count=1):
        """
        Handles moving a valid run from one tableau column to another.
        """
        if self.deal_animation_active or self.game_over:
            return
        self.clear_hint()
        if self.game.move_tableau_to_tableau(source_index, target_index, card_count):
            self.update_gui(parts_to_update=["tableau", "reserve", "foundation", "score"])
        else:
            self.update_tableau_selection_highlights()
            print(f"No valid moves from tableau column {source_index + 1} to tableau column {target_index + 1}.")

    def run(self):
        """Runs the GUI main loop to start the Canfield Solitaire game."""
        if not self.start_cancelled:
            self.root.mainloop()


if __name__ == "__main__":
    game = CanfieldSolitaire()
    gui = CanfieldGUI(game)
    gui.run()
