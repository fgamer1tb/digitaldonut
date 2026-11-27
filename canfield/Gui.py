import sys
from pathlib import Path
from tkinter import Label, PhotoImage

repo_root = Path(__file__).resolve().parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from breezypythongui import EasyFrame


class Game_Gui(EasyFrame):
    """Main window for the Game application."""
    
    def __init__(self):
        """Sets up the main window and widgets."""
        EasyFrame.__init__(self, title="Game Gui", width=300, height=400, resizable=True)

        self.rowconfigure(0, weight=1)  # Make row 0 expandable
        self.columnconfigure(0, weight=1)  # Make column 0 expandable

        self.card_frame = self.addPanel(row=0, column=0, columnspan=4)

        # List of card image file paths
        self.card_image_paths = [
            Path(__file__).resolve().parent / "Large" / "card_back.png",
            Path(__file__).resolve().parent / "Large" / "Back_Red.png",
            Path(__file__).resolve().parent / "Large" / "Back_B_2.png",
            Path(__file__).resolve().parent / "Large" / "Back_R_2.png",
        ]

        # Create a row of card images
        self.card_labels = []  # Store labels to avoid garbage collection
        
        # Buttons
        self.addButton(text="Add Card", row=1, column=0, command=self.add_card)
        self.addButton(text="Quit", row=1, column=1, command=self.quit)
        
        self.display_cards()

    def display_cards(self):
        """Displays card images in the GUI."""
        for label in self.card_labels:
            label.destroy()  # Remove existing labels

        self.card_labels = []  # Reset the list
        for col_index, image_path in enumerate(self.card_image_paths):
            image = PhotoImage(file=str(image_path))

            label = Label(self.card_frame, image=image)
            label.image = image  # Keep reference to avoid garbage collection

            label.grid(row=0, column=col_index, padx=5, pady=5)  # Add padding between images
            self.card_labels.append(label)  # Store label for later reference

        self.update_window_size()

    def add_card(self):
        """Adds a new card image to the GUI."""
        new_card_path = "large" + str(len(self.card_labels)) + ".png"  # Example path for new card

        self.card_image_paths.append(new_card_path)  # Add new card path to the list
        self.display_cards()  # Refresh the display

    def update_window_size(self):
        """Updates the window size based on the number of cards."""
        new_width = 300 + (len(self.card_labels) * 50)  # Example width calculation
        new_height = 400  # Fixed height for simplicity
        self.setSize(new_width,new_height)  # Update window size
        self.update_idletasks()  # Update the window to reflect changes

    def quit(self):
        """Closes the application."""
        self.quit()
        
if __name__ == "__main__":
    Game_Gui().mainloop()