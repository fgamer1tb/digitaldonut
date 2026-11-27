# Description: A simple card game GUI using Tkinter.
import random


def create_deck():
    suits = ['H', 'D', 'C', 'S']
    ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
    return [rank + suit for suit in suits for rank in ranks]

def deal_cards(deck):
    """
    Deals cards into tableau, reserve, foundation, and waste piles.
    """
    tableau = [[deck.pop(0)] for _ in range(4)]  # Deal 1 unique card to each of the 4 tableau piles
    reserve = deck[:13]  # 13 cards for the reserve
    deck = deck[13:]  # Remove the reserve cards from the deck

    waste = []  # Start the waste pile empty

    foundation = {suit: [] for suit in ['H', 'C', 'D', 'S']}  # Empty foundation piles

    # Place a random card in the first foundation pile ('H') that matches the suit
    for i, card in enumerate(deck):
        if card[-1] == 'H':  # Check if the card's suit is 'H'
            foundation['H'].append(deck.pop(i))  # Add it to the 'H' foundation pile
            break

    return deck, tableau, reserve, foundation, waste


class CardGame:
    def __init__(self):
        # Initialize game state
        self.deck = create_deck()
        random.shuffle(self.deck)
        self.deck, self.tableau, self.reserve, self.foundation, self.waste = deal_cards(self.deck)

        # History stack for undo functionality
        self.history = []

        # Initialize score
        self.score = 0

        # Initialize draw mode (default to None until the user selects a mode)
        self.draw_mode = None

    def save_state(self):
        """
        Saves the current game state to the history stack for undo functionality.
        """
        state = {
            "deck": self.deck[:],
            "tableau": [pile[:] for pile in self.tableau],
            "reserve": self.reserve[:],
            "foundation": {suit: pile[:] for suit, pile in self.foundation.items()},
            "waste": self.waste[:]
        }
        self.history.append(state)

    def undo(self):
        """
        Restores the last saved game state from the history stack.
        """
        if not self.history:
            print("No moves to undo.")
            return

        # Restore the last state
        last_state = self.history.pop()
        self.deck = last_state["deck"]
        self.tableau = last_state["tableau"]
        self.reserve = last_state["reserve"]
        self.foundation = last_state["foundation"]
        self.waste = last_state["waste"]

        self.score -= 1  # Deduct points for undoing a move
        print("Undo successful.")

    def move_card_to_tableau(self, source, tableau_index):
        """
        Moves a card or a stack of cards to a tableau pile.
        """
        # Save the current state before making changes
        self.save_state()

        if source == "1" and self.reserve:
            # Move a single card from the reserve to the tableau
            card = self.reserve[-1]
            if not self.tableau[tableau_index] or self.is_valid_tableau_move(card, self.tableau[tableau_index][-1]):
                self.tableau[tableau_index].append(self.reserve.pop())
                print(f"Moved {card} from Reserve to Tableau {tableau_index + 1}.")
            else:
                print(f"Cannot move {card} to Tableau {tableau_index + 1}.")
        elif source == "2" and self.waste:
            # Move a single card from the waste to the tableau
            card = self.waste[-1]
            if not self.tableau[tableau_index] or self.is_valid_tableau_move(card, self.tableau[tableau_index][-1]):
                self.tableau[tableau_index].append(self.waste.pop())
                print(f"Moved {card} from Waste to Tableau {tableau_index + 1}.")
            else:
                print(f"Cannot move {card} to Tableau {tableau_index + 1}.")
        elif source == "3" and self.tableau:
            # Move a card or a stack of cards from one tableau column to another
            source_index = int(input("Enter source tableau index (1-4): ")) - 1
            if not self.tableau[source_index]:
                print(f"Tableau {source_index + 1} is empty. No cards to move.")
                return

            # Ask the user whether to move a single card or a stack
            move_type = input("Move a single card or a stack? 1. single, 2. stack: ").strip().lower()

            if move_type == "1":
                # Move a single card
                card = self.tableau[source_index][-1]
                if not self.tableau[tableau_index] or self.is_valid_tableau_move(card, self.tableau[tableau_index][-1]):
                    self.tableau[tableau_index].append(self.tableau[source_index].pop())
                    print(f"Moved {card} from Tableau {source_index + 1} to Tableau {tableau_index + 1}.")
                else:
                    print(f"Cannot move {card} to Tableau {tableau_index + 1}.")
            elif move_type == "2":
                # Move a stack of cards
                for i, card in enumerate(self.tableau[source_index]):
                    if self.is_valid_tableau_move(card, self.tableau[tableau_index][-1] if self.tableau[tableau_index] else None):
                        stack_to_move = self.tableau[source_index][i:]
                        break
                else:
                    print(f"No valid stack to move from Tableau {source_index + 1} to Tableau {tableau_index + 1}.")
                    return

                # Check if the stack can be moved to the destination tableau
                if not self.tableau[tableau_index] or self.is_valid_tableau_move(stack_to_move[0], self.tableau[tableau_index][-1]):
                    self.tableau[tableau_index].extend(stack_to_move)
                    del self.tableau[source_index][i:]
                    print(f"Moved stack {stack_to_move} from Tableau {source_index + 1} to Tableau {tableau_index + 1}.")
                else:
                    print(f"Cannot move stack {stack_to_move} to Tableau {tableau_index + 1}.")
            else:
                print("Invalid move type. Please enter 'single' or 'stack'.")

        # Automatically place a reserve card if possible
        self.auto_place_reserve_card()

    def move_card_to_foundation(self, source, suit, tableau_index=None):
        """
        Moves a card to a foundation pile.
        """
        # Save the current state before making changes
        self.save_state()

        if source == "1" and self.reserve:
            card = self.reserve[-1]
            if not self.foundation[suit] and card[:-1]:
                self.foundation[suit].append(self.reserve.pop())
                print(f"Moved {card} from Reserve to Foundation {suit}.")
            elif self.foundation[suit] and self.get_card_rank(card[:-1]) == self.get_card_rank(self.foundation[suit][-1][:-1]) + 1:
                self.foundation[suit].append(self.reserve.pop())
                print(f"Moved {card} from Reserve to Foundation {suit}.")

        elif source == "2" and self.waste:
            card = self.waste[-1]
            if not self.foundation[suit] and card[:-1]:
                self.foundation[suit].append(self.waste.pop())
                print(f"Moved {card} from Waste to Foundation {suit}.")
            elif self.foundation[suit] and self.get_card_rank(card[:-1]) == self.get_card_rank(self.foundation[suit][-1][:-1]) + 1:
                self.foundation[suit].append(self.waste.pop())
                print(f"Moved {card} from Waste to Foundation {suit}.")

        elif source == "3" and self.tableau:
            card = self.tableau[tableau_index][-1]
            if not self.foundation[suit] and card[:-1]:
                self.foundation[suit].append(self.tableau[tableau_index].pop())
                print(f"Moved {card} from Tableau {tableau_index + 1} to Foundation {suit}.")
            elif self.foundation[suit] and self.get_card_rank(card[:-1]) == self.get_card_rank(self.foundation[suit][-1][:-1]) + 1:
                self.foundation[suit].append(self.tableau[tableau_index].pop())
                print(f"Moved {card} from Tableau {tableau_index + 1} to Foundation {suit}.")
        
        # Automatically place a reserve card if possible
        self.auto_place_reserve_card()
    
    def check_win(self):
        """
        Checks if all foundation piles are complete (13 cards each).
        """
        if all(len(pile) == 13 for pile in self.foundation.values()):
            print("Congratulations! You Win!")

    def is_valid_tableau_move(self, card, top_card):
        """
        Checks if a card can be moved to a tableau pile.
        """
        return self.is_alternating_color(card[-1], top_card[-1]) and self.get_card_rank(card[:-1]) == self.get_card_rank(top_card[:-1]) - 1

    def is_alternating_color(self, suit1, suit2):
        """
        Checks if two suits are alternating colors.
        """
        red_suits = {'H', 'D'}
        black_suits = {'C', 'S'}
        return (suit1 in red_suits and suit2 in black_suits) or (suit1 in black_suits and suit2 in red_suits)

    def get_card_rank(self, rank):
        """
        Converts a card rank to a numerical value.
        """
        ranks = {'A': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10, 'J': 11, 'Q': 12, 'K': 13}
        return ranks[rank]

    def draw_card(self):
        """
        Draws cards from the stock to the waste pile based on the selected mode.
        If no mode is set, prompts the user to select a mode.
        Modes:
            - Classic: Draws 1 card at a time, unlimited stock resets.
            - Advanced: Draws 3 cards at a time, unlimited stock resets.
            - Pro: Draws 3 cards at a time, stock can only be reset 3 times.
        """
        # If no draw mode is set, prompt the user to select one
        if not self.draw_mode:
            mode = input("Choose mode: 1. Classic (draw 1 card), 2. Advanced (draw 3 cards), 3. Pro (draw 3 cards, limited resets): ").strip()
            if mode == "1":
                self.draw_mode = "classic"
                print("Draw mode set to Classic.")
            elif mode == "2":
                self.draw_mode = "advanced"
                print("Draw mode set to Advanced.")
            elif mode == "3":
                self.draw_mode = "pro"
                print("Draw mode set to Pro.")
            else:
                print("Invalid mode. Please enter 1, 2, or 3.")
                return

        # Save the current state before making changes
        self.save_state()

        # Determine the number of cards to draw based on the mode
        if self.draw_mode == "classic":
            num_cards = 1
        elif self.draw_mode in ["advanced", "pro"]:
            num_cards = 3
        else:
            print("Invalid draw mode. Please set a valid draw mode.")
            return

        if self.deck:
            # Draw cards from the stock
            cards_to_draw = min(num_cards, len(self.deck))  # Ensure we don't draw more cards than available
            drawn_cards = [self.deck.pop(0) for _ in range(cards_to_draw)]
            self.waste.extend(drawn_cards)
            self.score -= len(drawn_cards)  # Deduct points for each card drawn
            
        elif self.waste:
            # Reset the stock from the waste pile
            self.reset_stock(self.draw_mode)
        
        # Check if no more moves are possible
        if self.no_more_moves():
            print("No more moves possible. Game over!")
            
    def reset_stock(self, mode):
        """
        Resets the stock from the waste pile based on the selected mode.
        """
        if mode == "pro" and hasattr(self, "stock_resets") and self.stock_resets >= 3:
            print("No more stock resets allowed in Pro Mode. Game over!")
            exit()
        self.deck = self.waste[::-1]  # Reverse the waste pile to form the new stock
        self.waste = []
        if mode == "pro":
            if not hasattr(self, "stock_resets"):
                self.stock_resets = 0
            self.stock_resets += 1
        self.score -= 3  # Deduct points for resetting the stock
        print(f"Stock refilled from waste pile. Resets left: {3 - self.stock_resets}" if mode == "pro" else "Stock refilled from waste pile.")

    def no_more_moves(self):
        """
        Checks if there are no more valid moves in the game.
        """
        # Check if any card in the waste can be moved to the foundation
        if self.waste and any(self.move_card_to_foundation(card, suit) for suit, pile in self.foundation.items() for card in self.waste):
            return False

        # Check if any card in the tableau can be moved to the foundation or another tableau
        for tableau_index, pile in enumerate(self.tableau):
            if pile:
                card = pile[-1]
                if any(self.move_card_to_foundation(card, suit) for suit in self.foundation.keys()):
                    return False
                for target_index, target_pile in enumerate(self.tableau):
                    if tableau_index != target_index and (not target_pile or self.is_valid_tableau_move(card, target_pile[-1])):
                        return False

        # Check if any card in the reserve can be moved to the foundation or tableau
        if self.reserve:
            card = self.reserve[-1]
            if any(self.move_card_to_foundation(card, suit) for suit in self.foundation.keys()):
                return False
            for target_pile in self.tableau:
                if not target_pile or self.is_valid_tableau_move(card, target_pile[-1]):
                    return False

        return True

    def display_game_state(self):
        """
        Displays the current game state in the terminal.
        """
        print("\n--- Game State ---")
        print(f"Score: {self.score}")
        print(f"Deck: {len(self.deck)} cards")
        print(f"cards in play: {len(self.reserve) + len(self.waste) + sum(len(pile) for pile in self.tableau) + sum(len(pile) for pile in self.foundation.values())} cards")
        
        print("Foundation:")
        for suit, pile in self.foundation.items():
            print(f"  {suit}: {pile}")
        
        print("Tableau:")
        for i, pile in enumerate(self.tableau):
            print(f"  {i + 1}: {pile}")
         # Show only the top card of the reserve
        if self.reserve:
            print(f"Reserve: [{self.reserve[-1]}]")  # Show the top card
        else:
            print("Reserve: []")  # Empty reserve
        print(f"Waste: {self.waste}")
        
       
        
        print("------------------\n")
        
    def auto_place_reserve_card(self):
        """
        Automatically places the top card from the reserve onto the first empty tableau pile.
        """
        if not self.reserve:
            # No cards in the reserve to place
            return

        for i, pile in enumerate(self.tableau):
            if not pile:  # Check if the tableau pile is empty
                card = self.reserve.pop()  # Remove the top card from the reserve
                self.tableau[i].append(card)  # Place it on the empty tableau pile
                print(f"Automatically placed {card} from Reserve to Tableau {i + 1}.")
                return  # Only place one card at a time

# Main function to run the game
# This is a simple command-line interface for the card game.
if __name__ == "__main__":
    game = CardGame()
    while True:
        game.display_game_state()
        print("Options: 1. move_to_tableau, 2. move_to_foundation, 3. undo, 4. draw card, 5. quit")
        action = input("Enter your action: ").strip().lower()

        if action == "1":
            source = input("Enter source: 1. reserve, 2. waste, 3. tableau: ").strip().lower()
            while True:
                try:
                    if source == "1" or source == "2":
                        tableau_index = int(input("Enter tableau index (1-4): ")) - 1
                    elif source == "3":
                        tableau_index = int(input("Enter tableau index (1-4): ")) - 1
                    if 0 <= tableau_index <= 3:
                        break
                    else:
                        print("Invalid input. Please enter a number between 1 and 4.")
                except ValueError:
                    print("Invalid input. Please enter a valid integer.")
            game.move_card_to_tableau(source, tableau_index)
        elif action == "2":
            source = input("Enter source: 1. reserve, 2. waste, 3. tableau: ").strip().lower()
            suit = input("Enter foundation suit (H, D, C, S): ").strip().upper()

            tableau_index = None
            if source == "3":
                while True:
                    try:
                        tableau_index = int(input("Enter tableau index (1-4): ")) - 1
                        if 0 <= tableau_index <= 3:
                            break
                        else:
                            print("Invalid input. Please enter a number between 1 and 4.")
                    except ValueError:
                        print("Invalid input. Please enter a valid integer.")

            game.move_card_to_foundation(source, suit, tableau_index)
        elif action == "3":
            game.undo()
        elif action == "4":
            game.draw_card()
        elif action == "5":
            print("Thanks for playing!")
            break
        else:
            print("Invalid action. Please try again.")


