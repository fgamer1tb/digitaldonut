# Author: Troy Brewer
# Date: 2/20/25

import random
from pathlib import Path
import tkinter as tk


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

    def __init__(self):
        
        self.deck = self.create_deck()
        random.shuffle(self.deck)
        self.foundation = [[] for _ in range(4)]
        self.tableau = [[] for _ in range(4)]
        self.reserve = []
        self.waste = []
        self.score = 0
        self.history = []
        self.setup_game()
        
    RANKS_WRAP = ['Ace','2','3','4','5','6','7','8','9','10','Jack','Queen','King']

    def can_fill_empty_tableau_with(self, card):
        # While reserve exists, only the reserve top can fill empty tableau.
        if self.reserve:
            return card is self.reserve[-1]
        return True

    def next_rank_after(self, rank):
        i = self.RANKS_WRAP.index(rank)
        return self.RANKS_WRAP[(i + 1) % 13]

    def create_deck(self):
        """Creates a standard deck of 52 cards."""
        suits = ['H', 'D', 'C', 'S']
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'Jack', 'Queen', 'King', 'Ace']  # Ensure ranks are strings
        return [Card(rank, suit) for suit in suits for rank in ranks]

    def setup_game(self):
        """Sets up the initial game state."""
        self.deck = self.create_deck()
        random.shuffle(self.deck)
        self.reserve = [self.deck.pop() for _ in range(13)]
        self.foundation_base = self.deck.pop()
        base_i = self.foundation_base.suit_index()
        self.foundation[base_i].append(self.foundation_base)

        for i in range(4):
            self.tableau[i].append(self.deck.pop())
        self.display_game_table()
        

    def display_game_table(self):
        """Displays the current game state in the terminal."""

        print("\n** Game State **")
        print(f"Score: {self.score}")
        print("\nFoundation:")
        for i, pile in enumerate(self.foundation):
            print(f"  {i + 1}: {pile[-1] if pile else 'Empty'}")
        print("\nTableau:")
        for i, column in enumerate(self.tableau):
            print(f"  {i + 1}: " + ", ".join(str(card) for card in column) if column else f"  {i + 1}: Empty")
        print("\nReserve:")
        print(f"  Top card: {self.reserve[-1]} ({len(self.reserve)} cards remaining)" if self.reserve else "  Empty")
        print("\nDraw deck:")
        print(f"  Top card: {self.deck[-1]}" if self.deck else "  Empty")


    def draw_card(self):
        self.save_state()
        if self.deck:
            self.waste.append(self.deck.pop())
            self.score += self.SCORE_DECREMENT_DRAW
        elif self.waste:
            self.deck = self.waste[::-1]
            self.waste = []
            self.score += self.SCORE_DECREMENT_RESET
            print("Stock refilled from waste pile.")
        else:
            print("No cards to draw or reset.")

    def move_waste(self):
        if not self.waste:
            print("Empty waste.")
            return False
        self.save_state()
        card = self.waste[-1]

        # Try tableau first
        for i, col in enumerate(self.tableau):
            if self.can_move_to_tableau(card, col):
                self.waste.pop()
                col.append(card)
                self.score += self.SCORE_INCREMENT_MOVE
                print(f"Moved {card} from waste to tableau {i + 1}.")
                return True

        # Then foundation
        if self.can_move_to_foundation(card):
            self.waste.pop()
            self.foundation[card.suit_index()].append(card)
            self.score += self.SCORE_INCREMENT_FOUNDATION
            print(f"Moved {card} from waste to foundation.")
            return True

        print(f"No valid moves for {card} from waste.")
        return False


    def move_waste_to_tableau(self, tableau_index):
        if not self.is_valid_tableau_index(tableau_index):
            print(f"Invalid tableau index: {tableau_index}.")
            return False
        if not self.waste:
            print("Empty waste pile.")
            return False

        self.save_state()
        tableau_column = self.tableau[tableau_index]
        card = self.waste[-1]

        if self.can_move_to_tableau(card, tableau_column):
            self.waste.pop()
            tableau_column.append(card)
            self.score += self.SCORE_INCREMENT_MOVE
            print(f"Moved {card} from waste to tableau {tableau_index + 1}.")
            return True
        else:
            print(f"Cannot move {card} to tableau {tableau_index + 1}.")
            return False


    def move_waste_to_foundation(self):
        self.save_state()
        if not self.waste:
            print("Empty waste.")
            return False
        card = self.waste[-1]

        if self.can_move_to_foundation(card):
            self.waste.pop()
            self.foundation[card.suit_index()].append(card)
            self.score += self.SCORE_INCREMENT_FOUNDATION
            print(f"Moved {card} from waste to foundation.")
            return True
        else:
            print(f"Cannot move {card} to foundation.")
            return False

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
        return self.rank_order[card1.rank] == self.rank_order[card2.rank] - 1
    
 
    
    def can_move_to_tableau(self, card, tableau_column):
        if not tableau_column:
            return self.can_fill_empty_tableau_with(card)
        top_card = tableau_column[-1]
        return self.is_alternating_color(card, top_card) and self.is_descending_rank(card, top_card)

    
        
    def move_to_foundation(self, tableau_index):
        self.save_state()
        if not (0 <= tableau_index < len(self.tableau)) or not self.tableau[tableau_index]:
            print("Invalid tableau index or empty column.")
            return False

        card = self.tableau[tableau_index][-1]
        if self.can_move_to_foundation(card):
            self.tableau[tableau_index].pop()
            self.foundation[card.suit_index()].append(card)
            self.score += self.SCORE_INCREMENT_FOUNDATION
            print(f"Moved {card} from tableau {tableau_index + 1} to foundation.")
            return True
        else:
            print(f"Cannot move {card} to foundation. Move does not follow foundation rules.")
            return False

   
    
    

    def can_move_to_foundation(self, card):
        suit_index = card.suit_index()
        foundation_pile = self.foundation[suit_index]

        # empty pile: must match the base rank (any suit)
        if not foundation_pile:
            return card.rank == self.foundation_base.rank

        top_card = foundation_pile[-1]
        # same suit and next rank with wrap
        return (card.suit == top_card.suit and card.rank == self.next_rank_after(top_card.rank))

        
    
    def move_tableau_to_tableau(self, source_index, target_index):
        if not (self.is_valid_tableau_index(source_index) and self.is_valid_tableau_index(target_index)):
            print("Invalid tableau index.")
            return False
        if not self.tableau[source_index]:
            print("Source tableau is empty.")
            return False

        card = self.tableau[source_index][-1]
        target_col = self.tableau[target_index]

        if self.can_move_to_tableau(card, target_col):
            self.save_state()
            self.tableau[source_index].pop()
            target_col.append(card)
            self.score += self.SCORE_INCREMENT_MOVE
            print(f"Moved {card} from tableau {source_index + 1} to tableau {target_index + 1}.")
            return True
        else:
            print(f"Cannot move {card} to tableau {target_index + 1}.")
            return False


    def move_reserve_to_tableau(self, tableau_index):
        """Moves the top card from the reserve pile to the specified tableau pile."""
        if not self.reserve:
            print("Empty reserve.")
            return False
        if not (0 <= tableau_index < len(self.tableau)):
            print("Invalid tableau index.")
            return False

        self.save_state()
        tableau_column = self.tableau[tableau_index]
        card = self.reserve[-1]

        if self.can_move_to_tableau(card, tableau_column):
            self.reserve.pop()
            tableau_column.append(card)
            self.score += self.SCORE_INCREMENT_MOVE
            print(f"Moved {card} from reserve to tableau {tableau_index + 1}.")
            return True
        else:
            print(f"Cannot move {card} to tableau {tableau_index + 1}.")
            return False


    def is_valid_tableau_index(self, tableau_index):
        """Checks if the given tableau index is valid."""
        return 0 <= tableau_index < len(self.tableau)

    def move_tableau_to_foundation(self, tableau_index):
        """Moves the top card from the specified tableau column to the foundation if possible."""
        if not (0 <= tableau_index < len(self.tableau)) or not self.tableau[tableau_index]:
            print("Invalid tableau index or empty column.")
            return False

        self.save_state()
        card = self.tableau[tableau_index][-1]

        if self.can_move_to_foundation(card):
            self.tableau[tableau_index].pop()
            self.foundation[card.suit_index()].append(card)
            self.score += self.SCORE_INCREMENT_FOUNDATION
            print(f"Moved {card} from tableau {tableau_index + 1} to foundation.")
            return True
        else:
            print(f"Cannot move {card} from tableau {tableau_index + 1} to foundation.")
            return False


    def save_state(self):
        """Saves the current game state to the history stack."""
        state = {
            "stock": self.deck[:],
            "waste": self.waste[:],
            "reserve": self.reserve[:],
            "tableau": [col[:] for col in self.tableau],
            "foundation": [pile[:] for pile in self.foundation],
            "score": self.score,
        }
        self.history.append(state)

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
            print("Undo successful.")
        else:
            print("No moves to undo.")

    
    def move_reserve(self):
        if not self.reserve:
            print("Empty reserve.")
            return False
        self.save_state()
        card = self.reserve[-1]

        for i, col in enumerate(self.tableau):
            if self.can_move_to_tableau(card, col):
                self.reserve.pop()
                col.append(card)
                self.score += self.SCORE_INCREMENT_MOVE
                print(f"Moved {card} from reserve to tableau {i + 1}.")
                return True

        if self.can_move_to_foundation(card):
            self.reserve.pop()
            self.foundation[card.suit_index()].append(card)
            self.score += self.SCORE_INCREMENT_FOUNDATION
            print(f"Moved {card} from reserve to foundation.")
            return True

        print(f"No valid moves for {card} from reserve.")
        return False

    
class CanfieldGUI:
    def __init__(self, game):
        self.game = game
        self.root = tk.Tk()
        self.root.title("Canfield Solitaire")
        self.root.geometry("1024x720")
    
        
        self.create_frames()
        self.card_images = self.load_card_images()
        self.update_gui()
        
        
    def _clear(self, frame):
        for w in frame.winfo_children():
            w.destroy()

    def create_frames(self):
        """
        Creates frames for different sections of the game.
        """
        # Create a label for the score
        self.score_label = tk.Label(self.root, text=f"Score: {self.game.score}", font=("Arial", 14))

        # Create frames for different sections of the game
        self.foundation_frame = tk.Frame(self.root, borderwidth=2, relief="flat")
        self.reserve_frame = tk.Frame(self.root, borderwidth=2, relief="flat")
        self.tableau_frame = tk.Frame(self.root, borderwidth=2, relief="flat")
        self.draw_deck_frame = tk.Frame(self.root, borderwidth=2, relief="flat")
        self.waste_frame = tk.Frame(self.root, borderwidth=2, relief="flat")
        self.controls_frame = tk.Frame(self.root, borderwidth=2, relief="flat")

        # Place the frames in a grid layout
        self.score_label.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        self.foundation_frame.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")
        self.reserve_frame.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")
        self.tableau_frame.grid(row=2, column=1, padx=10, pady=10, sticky="nsew")
        self.draw_deck_frame.grid(row=3, column=0, padx=10, pady=10, sticky="nsew")
        self.waste_frame.grid(row=3, column=1, padx=10, pady=10, sticky="nsew")
        self.controls_frame.grid(row=4, column=0, columnspan=3, padx=10, pady=10, sticky="nsew")

        # Configure grid weights for resizing
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_rowconfigure(2, weight=1)
        self.root.grid_rowconfigure(3, weight=1)
        self.root.grid_rowconfigure(4, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_columnconfigure(2, weight=1)

        # Add Undo button to the controls frame
        undo_button = tk.Button(self.controls_frame, text="Undo", command=self.undo_move_gui)
        undo_button.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

        # Add Restart button to the controls frame
        restart_button = tk.Button(self.controls_frame, text="Restart", command=self.restart_game_gui)
        restart_button.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

    def load_card_images(self):
        """
        Loads card images into a dictionary.
        """
        images = {}
        suits = {'H': 'hearts', 'D': 'diamonds', 'C': 'clubs', 'S': 'spades'}
        ranks = {'2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9',
                 '10': '10', 'Jack': 'jack', 'Queen': 'queen', 'King': 'king', 'Ace': 'ace'}

        # Helper function to load an image
        def load_image(file_path):
            try:
                return tk.PhotoImage(file=str(file_path))
            except Exception as e:
                print(f"Error loading image {file_path}: {e}")
                return None

        # Load images for each card
        for suit, suit_name in suits.items():
            for rank, rank_name in ranks.items():
                card_name = f"{rank_name}_of_{suit_name}.png"
                file_path = Path(__file__).resolve().parent / "Large" / card_name
                images[f"{rank}{suit}"] = load_image(file_path)

        # Load card back image
        image_dir = Path(__file__).resolve().parent / "Large"
        self.card_back_image = load_image(image_dir / "card_back.png")
        images["back"] = self.card_back_image

        return images

    def get_card_image(self, card):
        """
        Retrieves the image for a given card.
        If the card image is not found, returns the card back image.
        """
        if card:
            card_key = f"{card.rank}{card.suit}"
            return self.card_images.get(card_key, self.card_back_image)
        return self.card_back_image

    def update_gui(self, parts_to_update=None):
        """
        Updates the GUI to reflect the current game state.
        :param parts_to_update: List of parts to update (e.g., ["score", "foundation"]). Updates all if None.
        """
        if parts_to_update is None:
            parts_to_update = ["score", "foundation", "tableau", "reserve", "draw_stock", "waste"]

        if "score" in parts_to_update:
            self.update_score()
        if "foundation" in parts_to_update:
            self.display_foundation()
        if "tableau" in parts_to_update:
            self.display_tableau()  # Highlight valid tableau moves
        if "reserve" in parts_to_update:
            self.display_reserve()
        if "draw_stock" in parts_to_update:
            self.display_draw_deck()
        if "waste" in parts_to_update:
            self.display_waste()

    def clear_frames(self):
        """Clears all widgets from the frames."""
        for frame in [self.foundation_frame, self.tableau_frame, self.reserve_frame,
                      self.draw_deck_frame, self.waste_frame]:
            for widget in frame.winfo_children():
                widget.destroy()

    def update_score(self):
        """Updates the score label."""
        self.score_label.config(text=f"Score: {self.game.score}")

    def display_foundation(self):
        self._clear(self.foundation_frame)            # <--- add this
        tk.Label(self.foundation_frame, text="Foundation:")\
            .grid(row=0, column=0, columnspan=4, sticky="nsew")
        for i, pile in enumerate(self.game.foundation):
            if pile:
                card_image = self.get_card_image(pile[-1])
                lbl = tk.Label(self.foundation_frame, image=card_image)
                lbl.image = card_image
                lbl.grid(row=1, column=i, padx=5, sticky="nsew")
            else:
                tk.Label(self.foundation_frame, text="Empty").grid(row=1, column=i, padx=5, sticky="nsew")

    def display_tableau(self):
        self._clear(self.tableau_frame)
        tk.Label(self.tableau_frame, text="Tableau:").grid(row=0, column=0, columnspan=4, sticky="nsew")

        for col_index, column in enumerate(self.game.tableau):
            column_frame = tk.Frame(self.tableau_frame, borderwidth=0, relief="flat", width=100, height=300)
            column_frame.grid(row=1, column=col_index, padx=5, pady=5, sticky="nsew")
            column_frame.grid_propagate(False)  # keep the frame size stable

            if not column:
                tk.Label(column_frame, text="Empty").place(x=0, y=0)
                continue

            stacked = len(column) > 1
            for row_index, card in enumerate(column):
                img = self.get_card_image(card)
                lbl = tk.Label(column_frame, image=img, highlightthickness=0)
                lbl.image = img

                # bind handlers
                lbl.bind("<Button-1>", lambda e, c=card, w=lbl: self.select_card(c, w))
                lbl.bind("<Double-1>", lambda e, col=col_index: self.move_tableau_to_foundation_gui(col))

                if stacked:
                    # cascade vertically with a fixed offset
                    lbl.place(x=0, y=row_index * 20)
                else:
                    # single card: grid is fine
                    lbl.grid(row=0, column=0, pady=5, sticky="nsew")
    def display_reserve(self):
        self._clear(self.reserve_frame)
        tk.Label(self.reserve_frame, text="Reserve:").grid(row=0, column=0, sticky="nsew")

        if self.game.reserve:
            card = self.game.reserve[-1]  # Get the top card of the reserve pile
            card_image = self.get_card_image(card)
            card_label = tk.Label(
                self.reserve_frame,
                image=card_image,
                highlightthickness=0  # No outline by default
            )
            card_label.image = card_image  # Keep a reference to avoid garbage collection
            card_label.grid(row=1, column=0, sticky="nsew")

            # Bind single-click to highlight the card
            card_label.bind("<Button-1>", lambda event, c=card, w=card_label: self.select_card(c, w))

            # Bind double-click to move the card to a valid tableau pile
            card_label.bind("<Double-1>", lambda event: self.move_reserve_gui())
        else:
            tk.Label(self.reserve_frame, text="Empty").grid(row=1, column=0, sticky="nsew")

    def display_draw_deck(self):
        self._clear(self.draw_deck_frame)
        tk.Label(self.draw_deck_frame, text="Draw Deck:").grid(row=0, column=0, sticky="nsew")

        if self.game.deck:
            card_image = self.card_back_image  # Always show the card back for the draw stock
            card_label = tk.Label(
                self.draw_deck_frame,
                image=card_image,
                highlightthickness=0  # No outline by default
            )
            card_label.image = card_image  # Keep a reference to avoid garbage collection
            card_label.grid(row=1, column=0, sticky="nsew")

            
            # Bind the click event to select the draw stock and trigger draw_card
            card_label.bind("<Button-1>", lambda event: self.draw_card())
        else:
            tk.Label(self.draw_deck_frame, text="Empty").grid(row=1, column=0, sticky="nsew")

    def display_waste(self):
        self._clear(self.waste_frame)
        tk.Label(self.waste_frame, text="Waste Pile:").grid(row=0, column=0, sticky="nsew")

        if self.game.waste:
            card = self.game.waste[-1]
            card_image = self.get_card_image(card)
            card_label = tk.Label(
                self.waste_frame,
                image=card_image,
                highlightthickness=0  # No outline by default
            )
            card_label.image = card_image  # Keep a reference to avoid garbage collection
            card_label.grid(row=1, column=0, sticky="nsew")

            # Bind single-click to highlight the card
            card_label.bind("<Button-1>", lambda event, c=card, w=card_label: self.select_card(c, w))

            # Bind double-click to attempt to move the card to a tableau column or foundation
            card_label.bind("<Double-1>", lambda event: self.move_waste_gui())
        else:
            tk.Label(self.waste_frame, text="Empty").grid(row=1, column=0, sticky="nsew")

    def display_pile(self, frame, pile, label_text, card_image_getter):
        """Displays a pile of cards in the given frame."""
        tk.Label(frame, text=label_text).grid(row=0, column=0, sticky="nsew")
        if pile:
            card_image = card_image_getter(pile[-1])
            tk.Label(frame, image=card_image).grid(row=1, column=0, sticky="nsew")
        else:
            tk.Label(frame, text="Empty").grid(row=1, column=0, sticky="nsew")

    def test_card_back(self):
        """Test to display the card back image."""
        test_window = tk.Toplevel(self.root)
        tk.Label(test_window, image=self.card_back_image).pack()
        test_window.mainloop()

    
    def draw_card(self):
        self.game.draw_card()
        self.update_gui(parts_to_update=["draw_stock","waste","score"])


    def select_card(self, card, widget):
        """
        Highlights the selected card only if it is moveable.
        """
        # Check if the card is moveable
        can_move = False
        if isinstance(card, Card):
            # Check if the card can be moved to a tableau or foundation
            can_move = (any(
                self.game.can_move_to_tableau(card, tableau_column)
                for tableau_column in self.game.tableau) or self.game.can_move_to_foundation(card)
            )
        # Highlight the card if it can be moved       

        if can_move:
            widget.config(highlightbackground="green", highlightcolor="green", highlightthickness=2)
            print(f"Selected card: {card}")
         # Check if the card can be moved to a tableau or foundation
        
        else:
            print(f"Card {card} is not moveable.")

    

    def move_waste_gui(self, tableau_index=None):
        """
        Handles moving the top card from the waste pile to a tableau column or foundation.
        If `tableau_index` is provided, attempts to move the card to the specified tableau column.
        """
        if tableau_index is not None:
            # Attempt to move the card to the specified tableau column
            if self.game.move_waste_to_tableau(tableau_index):
                self.update_gui(parts_to_update=["waste", "tableau","score"])
                return

        # If no tableau index is provided or the move to tableau fails, try moving to the foundation
        if self.game.move_waste_to_foundation():
            self.update_gui(parts_to_update=["waste", "foundation","score"])
        else:
            print("No valid moves for the waste card.")


    def undo_move_gui(self):
        """
        Handles the Undo button click.
        Reverts the game state to the last saved state and updates the GUI.
        """
        self.game.undo_move()
        self.update_gui()  # Refresh the entire GUI

    def restart_game_gui(self):
        """
        Handles the Restart button click.
        Resets the game state and updates the GUI.
        """
        self.game = CanfieldSolitaire()  # Create a new game instance
        self.clear_frames()  # Clear all frames
        self.update_gui()  # Refresh the entire GUI
        print("Game restarted.")

    def move_reserve_gui(self):
        """
        Handles moving the top card from the reserve pile to a tableau column or foundation.
        """
        if self.game.move_reserve():
            self.update_gui(parts_to_update=["reserve", "tableau", "foundation","score"])
        else:
            print("No valid moves for the reserve card.")
 
    def move_tableau_to_foundation_gui(self, tableau_index):
        """
        Handles moving the top card from a tableau column to the foundation.
        """
        if self.game.move_tableau_to_foundation(tableau_index):
            self.update_gui(parts_to_update=["tableau", "foundation","score"])
        else:
            print(f"No valid moves for tableau column {tableau_index + 1} to foundation.")

    def move_tableau_to_tableau_gui(self, source_index, target_index):
        """
        Handles moving a card from one tableau column to another.
        """
        if self.game.move_tableau_to_tableau(source_index, target_index):
            self.update_gui(parts_to_update=["tableau","score"])
        else:
            print(f"No valid moves from tableau column {source_index + 1} to tableau column {target_index + 1}.")

    def run(self):
        """Runs the GUI main loop to start the Canfield Solitaire game."""
        """Runs the GUI main loop."""
        self.root.mainloop()

 
 

if __name__ == "__main__":
    game = CanfieldSolitaire()
    gui = CanfieldGUI(game)
    gui.run()
