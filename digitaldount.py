from tkinter import PhotoImage
from breezypythongui import EasyFrame

class DonutShop(EasyFrame):
    """Main window for the Donut Shop application."""

    def __init__(self):
        """Sets up the main window and widgets."""
        EasyFrame.__init__(self, title="DoNuts R' U Shop", background="light blue")

        # Image setup
        self.image_label = self.addLabel(text="", row=0, column=0, columnspan=3, sticky="NSEW")
        self.image = PhotoImage(file="donutsfinal.gif")
        self.image_label["image"] = self.image

        # Buttons
        self.addButton(text="Order", row=2, column=0, command=self.openOrder)
        self.addButton(text="Login", row=2, column=1, command=self.getUserName)
        self.addButton(text="Close", row=2, column=2, command=self.closeApp)

        # Label for username
        self.userLabel = self.addLabel(text="", row=1, column=0, columnspan=3, background="light blue")

    def getUserName(self):
        """Prompts the user for their username."""
        username = self.prompterBox(title="Login", promptString="Your username:")
        if username:
            self.userLabel["text"] = f"Hi {username}!"

    def openOrder(self):
        """Opens the second window for selecting flavors and toppings."""
        Order(self)
                

    def closeApp(self):
        """Closes the main application."""
        self.quit()


class Order(EasyFrame):
    """Second window for selecting flavors and toppings."""

    def __init__(self, parent):
        """Sets up the order window."""
        EasyFrame.__init__(self, title="Order Panel", background="light yellow")

        # Prices for flavors and toppings
        self.flavors = {"Plain": 1.00, "Chocolate": 1.50, "Strawberry": 1.75, "Pumpkin": 2.00}
        self.toppings = {"Glazed": 0.50, "White Chocolate": 0.75, "Cherry": 0.50, "Peanut Butter": 1.00}
        
        # Image setup
        self.image_label = self.addLabel(text="", row=0, column=0, columnspan=3, sticky="NSEW")
        self.image = PhotoImage(file="donutsfinal3.gif")
        self.image_label["image"] = self.image

        # Instructions
        self.addLabel(text="Select Flavors and Toppings for Your Donuts", row=1, column=0, columnspan=2, background="light yellow")

        # Flavors
        self.addLabel(text="Flavors", row=2, column=0, sticky="W", background="light yellow")
        self.flavor_vars = {}
        row = 2
        for flavor in self.flavors:
            var = self.addCheckbutton(text=flavor, row=row, column=0, sticky="W")
            self.flavor_vars[flavor] = var
            row += 1

        # Toppings
        self.addLabel(text="Toppings", row=2, column=1, sticky="W", background="light yellow")
        self.topping_vars = {}
        row = 2
        for topping in self.toppings:
            var = self.addCheckbutton(text=topping, row=row, column=1, sticky="W")
            self.topping_vars[topping] = var
            row += 1

        # Buttons
        self.addButton(text="Submit Order", row=6, column=0, command=self.submitOrder)
        self.addButton(text="Close", row=6, column=1, command=self.closePanel)

    def submitOrder(self):
        """Handles the submission of the order and calculates the total price."""
        selected_flavors = [flavor for flavor, var in self.flavor_vars.items() if var.get() == 1]
        selected_toppings = [topping for topping, var in self.topping_vars.items() if var.get() == 1]

        if not selected_flavors and not selected_toppings:
            self.messageBox(title="Order Summary", message="You didn't select anything!")
        else:
            order_summary = "You ordered:\n"
            total_cost = 0

            if selected_flavors:
                order_summary += "Flavors:\n"
                for flavor in selected_flavors:
                    order_summary += f"- {flavor} (${self.flavors[flavor]:.2f})\n"
                    total_cost += self.flavors[flavor]

            if selected_toppings:
                order_summary += "Toppings:\n"
                for topping in selected_toppings:
                    order_summary += f"- {topping} (${self.toppings[topping]:.2f})\n"
                    total_cost += self.toppings[topping]

            order_summary += f"\nTotal Cost: ${total_cost:.2f}"
            self.messageBox(title="Order Summary", message=order_summary)

        # Close the OrderPanel after submission
        self.closePanel()

    def closePanel(self):
        """Closes the order panel window and returns to the main window."""
        self.destroy()


# Main program
if __name__ == "__main__":
    DonutShop().mainloop()
