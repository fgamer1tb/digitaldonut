import os
import tkinter as tk
from tkinter import PhotoImage, messagebox

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BUTTON_COLORS = {
    "bg": "#F2C14E",
    "fg": "#21131B",
    "activebackground": "#FFD66B",
    "activeforeground": "#21131B",
}


def center_window(window, width=None, height=None):
    """Centers a Tk window on the screen."""
    window.update_idletasks()
    if width is None:
        width = window.winfo_width()
    if height is None:
        height = window.winfo_height()
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")


class WelcomeScreen(tk.Frame):
    """Intro welcome screen for the shop."""

    def __init__(self, parent, on_enter):
        super().__init__(parent, bg="light blue")
        self.parent = parent
        self.on_enter = on_enter
        self.parent.title("Welcome")
        self.parent.configure(bg="light blue")
        self.parent.resizable(False, False)
        self.parent.attributes("-topmost", True)
        self.donut_image = PhotoImage(
            file=os.path.join(BASE_DIR, "donutsfinal.gif")
        ).zoom(3, 3).subsample(4, 4)

        tk.Label(self, image=self.donut_image, bg="light blue").grid(
            row=0, column=0, padx=12, pady=(12, 4)
        )
        content = tk.Frame(self, bg="light blue")
        content.grid(row=1, column=0, padx=20, sticky="nsew")
        tk.Label(
            content,
            text="Welcome to DoNuts R' U Shop!",
            bg="light blue",
            fg="#B51F57",
            font=("Arial", 18, "bold"),
            wraplength=460,
            padx=8,
            justify="center",
        ).pack(pady=(14, 8))
        tk.Label(
            content,
            text="Fresh donuts, tasty toppings, and a sweet experience.",
            bg="light blue",
            fg="#B51F57",
            font=("Arial", 11),
            wraplength=460,
            pady=5,
            justify="center",
        ).pack()
        enter_button = tk.Button(
            content,
            text="Enter Shop",
            command=self.enter_shop,
            width=16,
            font=("Arial", 10, "bold"),
            **BUTTON_COLORS,
        )
        enter_button.pack(pady=(12, 14))

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.pack(fill="both", expand=True)
        self.parent.after_idle(self.show_welcome)
        self.parent.after(1500, lambda: self.parent.attributes("-topmost", False))

    def show_welcome(self):
        self.parent.deiconify()
        center_window(self.parent, 520, 420)
        self.parent.lift()
        self.parent.focus_force()

    def enter_shop(self):
        self.parent.attributes("-topmost", False)
        self.destroy()
        self.on_enter()


class DonutShop(tk.Toplevel):
    """Main window for the Donut Shop application."""

    def __init__(self, controller):
        super().__init__(controller)
        self.controller = controller
        self.window = self
        self.configure(bg="light blue")
        self.window.title("DoNuts R' U Shop")
        self.window.configure(bg="light blue")
        self.window.geometry("500x360")
        self.window.resizable(False, False)

        self.image_label = tk.Label(self, bg="light blue")
        self.image_label.grid(row=0, column=0, columnspan=3, sticky="NSEW", padx=10, pady=10)

        image_path = os.path.join(BASE_DIR, "donutsfinal.gif")
        self.image = PhotoImage(file=image_path)
        self.image_label.configure(image=self.image)

        order_btn = tk.Button(
            self, text="Order", command=self.openOrder, width=12,
            font=("Arial", 10, "bold"), **BUTTON_COLORS,
        )
        login_btn = tk.Button(
            self, text="Login", command=self.getUserName, width=12,
            font=("Arial", 10, "bold"), **BUTTON_COLORS,
        )
        close_btn = tk.Button(
            self, text="Close", command=self.closeApp, width=12,
            font=("Arial", 10, "bold"), **BUTTON_COLORS,
        )

        order_btn.grid(row=2, column=0, padx=5, pady=10)
        login_btn.grid(row=2, column=1, padx=5, pady=10)
        close_btn.grid(row=2, column=2, padx=5, pady=10)

        self.userLabel = tk.Label(self, text="", bg="light blue", font=("Arial", 10), wraplength=450)
        self.userLabel.grid(row=1, column=0, columnspan=3, sticky="NSEW", padx=10, pady=(0, 10))

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=1)
        self.window.protocol("WM_DELETE_WINDOW", self.closeApp)
        self.window.lift()
        self.window.focus_force()
        self.controller.withdraw()
        center_window(self.window, 500, 360)

    def getUserName(self):
        """Prompts the user for their username."""
        username = simple_input(self.window, "Your username:")
        if username:
            self.userLabel["text"] = f"Hi {username}!"

    def openOrder(self):
        """Opens the second window for selecting flavors and toppings."""
        self.window.destroy()
        Order(self.controller)

    def closeApp(self):
        """Closes the main application."""
        self.controller.destroy()


class Order(tk.Toplevel):
    """Second window for selecting flavors and toppings."""

    def __init__(self, controller):
        super().__init__(controller)
        self.controller = controller
        self.title("Order Panel")
        self.configure(background="light blue")
        self.geometry("680x800")
        self.minsize(580, 480)
        self.protocol("WM_DELETE_WINDOW", self.closePanel)
        self.bind("<MouseWheel>", self._scrollWithMouseWheel)

        self.content_canvas = tk.Canvas(self, bg="light blue", highlightthickness=0)
        self.content_canvas.grid(row=0, column=0, sticky="nsew")
        self.content_scrollbar = tk.Scrollbar(
            self,
            orient="vertical",
            command=self.content_canvas.yview,
        )
        self.content_scrollbar.grid(row=0, column=1, sticky="ns")
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)
        self.content_frame = tk.Frame(self.content_canvas, bg="light blue")
        self.content_window = self.content_canvas.create_window(
            (0, 0), window=self.content_frame, anchor="nw"
        )
        self.content_frame.bind("<Configure>", self._updateScrollRegion)
        self.content_canvas.bind("<Configure>", self._resizeContentFrame)

        self.flavors = {
            "Plain": 1.00,
            "Chocolate": 1.50,
            "Strawberry": 1.75,
            "Pumpkin": 2.00,
            "Maple": 2.25,
            "Blueberry": 2.00,
            "Cinnamon Sugar": 1.75,
            "Cookies & Cream": 2.50,
        }
        self.toppings = {
            "Glazed": 0.50,
            "White Chocolate": 0.75,
            "Cherry": 0.50,
            "Peanut Butter": 1.00,
            "Sprinkles": 0.35,
            "Coconut": 0.50,
            "Caramel Drizzle": 0.75,
            "Oreo Crumbs": 0.75,
        }
        self.cart = []
        self.cart_window = None
        self.cart_listbox = None
        self.cart_total_label = None

        image_path = os.path.join(BASE_DIR, "donutsfinal3.gif")
        self.original_image = PhotoImage(file=image_path)
        self.image = self.original_image.zoom(2, 2).subsample(3, 3)
        header_frame = tk.Frame(self.content_frame, bg="light blue")
        header_frame.grid(row=0, column=0, columnspan=4, sticky="ew", padx=5, pady=3)
        self.image_label = tk.Label(header_frame, image=self.image, bg="light blue")
        self.image_label.pack(anchor="center")
        tk.Label(self.content_frame, text="Select Flavors and Toppings", bg="light blue",
                 font=("Arial", 11, "bold")).grid(
            row=1, column=0, columnspan=4, sticky="W", padx=10, pady=(2, 5)
        )
        tk.Label(
            self.content_frame,
            text="For each topping, select every flavor it goes on. The topping is charged for each donut of those flavors.",
            bg="light blue",
            font=("Arial", 9),
            wraplength=650,
            justify="left",
        ).grid(row=2, column=0, columnspan=4, sticky="w", padx=10, pady=(0, 4))

        self.flavor_vars = {}
        self.flavor_quantity_vars = {}
        tk.Label(self.content_frame, text="Flavors", bg="light blue", font=("Arial", 10, "bold")).grid(
            row=3, column=0, sticky="W", padx=10
        )
        tk.Label(self.content_frame, text="Qty", bg="light blue", font=("Arial", 9, "bold")).grid(
            row=3, column=1, sticky="W", padx=5
        )
        for index, flavor in enumerate(self.flavors):
            var = tk.IntVar()
            tk.Checkbutton(
                self.content_frame,
                text=f"{flavor} (${self.flavors[flavor]:.2f})",
                variable=var,
                bg="light blue",
            ).grid(
                row=index + 4, column=0, sticky="W", padx=10, pady=0
            )
            self.flavor_vars[flavor] = var
            quantity_var = tk.StringVar(value="1")
            tk.Spinbox(self.content_frame, from_=1, to=20, textvariable=quantity_var, width=4).grid(
                row=index + 4, column=1, sticky="W", padx=5
            )
            self.flavor_quantity_vars[flavor] = quantity_var

        self.topping_vars = {}
        self.topping_target_vars = {}
        self.topping_target_labels = {}
        tk.Label(self.content_frame, text="Toppings", bg="light blue", font=("Arial", 10, "bold")).grid(
            row=3, column=2, sticky="W", padx=10
        )
        tk.Label(self.content_frame, text="Apply to flavors", bg="light blue", font=("Arial", 9, "bold")).grid(
            row=3, column=3, sticky="W", padx=5
        )
        for index, topping in enumerate(self.toppings):
            var = tk.IntVar()
            tk.Checkbutton(
                self.content_frame,
                text=f"{topping} (${self.toppings[topping]:.2f})",
                variable=var,
                bg="light blue",
            ).grid(
                row=index + 4, column=2, sticky="W", padx=10, pady=0
            )
            self.topping_vars[topping] = var
            target_vars = {flavor: tk.IntVar() for flavor in self.flavors}
            target_label = tk.StringVar(value="Select flavors")
            target_menu_button = tk.Menubutton(
                self.content_frame,
                textvariable=target_label,
                width=16,
                relief="raised",
                anchor="w",
            )
            target_menu = tk.Menu(target_menu_button, tearoff=False)
            for flavor, target_var in target_vars.items():
                target_menu.add_checkbutton(label=flavor, variable=target_var)
            target_menu_button.configure(menu=target_menu)
            target_menu_button.grid(
                row=index + 4, column=3, sticky="ew", padx=5, pady=0
            )
            self.topping_target_vars[topping] = target_vars
            self.topping_target_labels[topping] = target_label

        preview_frame = tk.LabelFrame(
            self.content_frame,
            text="Selection Preview",
            bg="light blue",
            font=("Arial", 10, "bold"),
        )
        preview_row = max(len(self.flavors), len(self.toppings)) + 4
        preview_frame.grid(
            row=preview_row,
            column=0,
            columnspan=4,
            sticky="ew",
            padx=10,
            pady=4,
        )
        self.selection_preview = tk.Listbox(
            preview_frame,
            height=3,
            width=70,
            bg="white",
            font=("Arial", 9),
            relief="solid",
            bd=1,
        )
        self.selection_preview.grid(row=0, column=0, padx=(6, 0), pady=4, sticky="nsew")
        preview_scrollbar = tk.Scrollbar(
            preview_frame,
            command=self.selection_preview.yview,
        )
        preview_scrollbar.grid(row=0, column=1, padx=(0, 6), pady=4, sticky="ns")
        self.selection_preview.configure(yscrollcommand=preview_scrollbar.set)
        self.preview_total_label = tk.Label(
            preview_frame,
            text="Estimated subtotal: $0.00",
            bg="light blue",
            font=("Arial", 10, "bold"),
        )
        self.preview_total_label.grid(
            row=1, column=0, columnspan=2, sticky="e", padx=8, pady=(0, 4)
        )
        preview_frame.grid_columnconfigure(0, weight=1)

        for variable in (
            *self.flavor_vars.values(),
            *self.flavor_quantity_vars.values(),
            *self.topping_vars.values(),
        ):
            variable.trace_add("write", self.updateSelectionPreview)
        for topping, target_vars in self.topping_target_vars.items():
            for variable in target_vars.values():
                variable.trace_add(
                    "write",
                    lambda *_args, selected_topping=topping: self.updateToppingTargets(
                        selected_topping
                    ),
                )
        self.updateSelectionPreview()

        controls_frame = tk.Frame(self, bg="light blue")
        controls_frame.grid(
            row=1,
            column=0,
            columnspan=2,
            pady=5,
        )
        self.cart_button = tk.Button(
            controls_frame,
            text="🛒 Cart (0)",
            command=self.addSelectionsToCart,
            width=16,
            font=("Segoe UI Emoji", 10, "bold"),
            **BUTTON_COLORS,
        )
        submit_btn = tk.Button(
            controls_frame, text="Submit Order", command=self.submitOrder, width=16,
            font=("Arial", 10, "bold"), **BUTTON_COLORS,
        )
        back_btn = tk.Button(
            controls_frame, text="Back", command=self.closePanel, width=16,
            font=("Arial", 10, "bold"), **BUTTON_COLORS,
        )
        for button in (self.cart_button, submit_btn, back_btn):
            button.pack(side="left", padx=5)
        for column in range(4):
            self.content_frame.grid_columnconfigure(column, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.lift()
        self.focus_force()
        center_window(self, 680, 800)

    def _updateScrollRegion(self, _event=None):
        self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))

    def _resizeContentFrame(self, event):
        self.content_canvas.itemconfigure(self.content_window, width=event.width)

    def _scrollWithMouseWheel(self, event):
        direction = -1 if event.delta > 0 else 1
        self.content_canvas.yview_scroll(direction, "units")

    def addSelectionsToCart(self):
        """Adds completed flavor and topping selections when Cart is clicked."""
        selected_flavors = [flavor for flavor, var in self.flavor_vars.items() if var.get()]
        selected_toppings = [topping for topping, var in self.topping_vars.items() if var.get()]

        if not selected_flavors and not selected_toppings:
            self.openCartWindow()
            return

        quantities = {}
        for flavor in selected_flavors:
            try:
                quantity = int(self.flavor_quantity_vars[flavor].get())
            except ValueError:
                messagebox.showerror(title="Invalid Quantity", message=f"Enter a whole number for {flavor}.")
                return
            if not 1 <= quantity <= 20:
                messagebox.showerror(title="Invalid Quantity", message=f"{flavor} quantity must be between 1 and 20.")
                return
            quantities[flavor] = quantity

        topping_assignments = {}
        for topping in selected_toppings:
            target_flavors = [
                flavor
                for flavor, var in self.topping_target_vars[topping].items()
                if var.get()
            ]
            if not target_flavors or any(flavor not in quantities for flavor in target_flavors):
                messagebox.showerror(
                    title="Choose a Donut",
                    message=f"Choose one or more flavors in the order for {topping}.",
                )
                return
            topping_assignments[topping] = target_flavors

        for flavor in selected_flavors:
            self.cart.append({
                "name": flavor,
                "price": self.flavors[flavor],
                "quantity": quantities[flavor],
                "category": "Flavor",
            })

        for topping in selected_toppings:
            for target_flavor in topping_assignments[topping]:
                self.cart.append({
                    "name": topping,
                    "price": self.toppings[topping],
                    "quantity": quantities[target_flavor],
                    "category": f"Topping for {target_flavor}",
                })

        self.clearSelections()
        self.updateCartSummary()
        self.openCartWindow()

    def clearSelections(self):
        """Clears the completed order selections."""
        for var in self.flavor_vars.values():
            var.set(0)
        for var in self.topping_vars.values():
            var.set(0)
        for quantity_var in self.flavor_quantity_vars.values():
            quantity_var.set("1")
        for topping, target_vars in self.topping_target_vars.items():
            for target_var in target_vars.values():
                target_var.set(0)
            self.topping_target_labels[topping].set("Select flavors")

    def updateToppingTargets(self, topping):
        selected_flavors = [
            flavor
            for flavor, var in self.topping_target_vars[topping].items()
            if var.get()
        ]
        label = f"{len(selected_flavors)} selected" if selected_flavors else "Select flavors"
        self.topping_target_labels[topping].set(label)
        self.updateSelectionPreview()

    def updateSelectionPreview(self, *_args):
        """Refreshes the staged order preview and its estimated subtotal."""
        selected_flavors = [flavor for flavor, var in self.flavor_vars.items() if var.get()]
        selected_toppings = [topping for topping, var in self.topping_vars.items() if var.get()]
        self.selection_preview.delete(0, tk.END)

        if not selected_flavors and not selected_toppings:
            self.selection_preview.insert(tk.END, "Select flavors and toppings to preview your order.")
            self.preview_total_label.configure(text="Estimated subtotal: $0.00")
            return

        quantities = {}
        subtotal = 0.0
        has_invalid_selection = False

        for flavor in selected_flavors:
            try:
                quantity = int(self.flavor_quantity_vars[flavor].get())
            except ValueError:
                self.selection_preview.insert(tk.END, f"{flavor}: enter a whole-number quantity from 1 to 20.")
                has_invalid_selection = True
                continue
            if not 1 <= quantity <= 20:
                self.selection_preview.insert(tk.END, f"{flavor}: quantity must be from 1 to 20.")
                has_invalid_selection = True
                continue

            quantities[flavor] = quantity
            line_total = self.flavors[flavor] * quantity
            subtotal += line_total
            self.selection_preview.insert(
                tk.END,
                f"{flavor} x{quantity} (${self.flavors[flavor]:.2f} each): ${line_total:.2f}",
            )

        for topping in selected_toppings:
            target_flavors = [
                flavor
                for flavor, var in self.topping_target_vars[topping].items()
                if var.get()
            ]
            if not target_flavors:
                self.selection_preview.insert(
                    tk.END,
                    f"{topping}: select one or more flavors.",
                )
                has_invalid_selection = True
                continue

            for target_flavor in target_flavors:
                if target_flavor not in quantities:
                    self.selection_preview.insert(
                        tk.END,
                        f"{topping} for {target_flavor}: include this flavor in the order.",
                    )
                    has_invalid_selection = True
                    continue
                quantity = quantities[target_flavor]
                line_total = self.toppings[topping] * quantity
                subtotal += line_total
                self.selection_preview.insert(
                    tk.END,
                    f"{topping} for {target_flavor} x{quantity} "
                    f"(${self.toppings[topping]:.2f} each): ${line_total:.2f}",
                )

        if has_invalid_selection:
            self.preview_total_label.configure(text="Estimated subtotal: complete selections to calculate")
        else:
            self.preview_total_label.configure(text=f"Estimated subtotal: ${subtotal:.2f}")

    def updateCartSummary(self):
        """Refreshes the cart button and any open cart window."""
        item_count = sum(
            item["quantity"] for item in self.cart if item["category"] == "Flavor"
        )
        self.cart_button.configure(text=f"🛒 Cart ({item_count})")

        if self.cart_window is None or not self.cart_window.winfo_exists():
            return

        self.cart_listbox.delete(0, tk.END)
        total_cost = 0.0
        if self.cart:
            for item in self.cart:
                line_cost = item["price"] * item["quantity"]
                total_cost += line_cost
                self.cart_listbox.insert(
                    tk.END,
                    f"{item['category']}: {item['name']} x{item['quantity']} - ${line_cost:.2f}",
                )
        else:
            self.cart_listbox.insert(tk.END, "Your cart is empty.")
        self.cart_total_label.configure(text=f"Total: ${total_cost:.2f}")

    def openCartWindow(self):
        """Opens the cart in its own window."""
        if self.cart_window is not None and self.cart_window.winfo_exists():
            self.cart_window.lift()
            return

        self.cart_window = tk.Toplevel(self)
        self.cart_window.title("Your Cart")
        self.cart_window.configure(bg="light blue")
        self.cart_window.transient(self)
        self.cart_window.protocol("WM_DELETE_WINDOW", self.closeCartWindow)

        tk.Label(
            self.cart_window,
            text="Your Cart",
            bg="light blue",
            fg="#B51F57",
            font=("Arial", 16, "bold"),
        ).grid(row=0, column=0, columnspan=2, pady=(12, 4))

        self.cart_listbox = tk.Listbox(
            self.cart_window,
            bg="white",
            font=("Arial", 10),
            relief="solid",
            bd=1,
        )
        self.cart_listbox.grid(row=1, column=0, padx=(12, 0), pady=8, sticky="nsew")
        scrollbar = tk.Scrollbar(self.cart_window, command=self.cart_listbox.yview)
        scrollbar.grid(row=1, column=1, padx=(0, 12), pady=8, sticky="ns")
        self.cart_listbox.configure(yscrollcommand=scrollbar.set)

        self.cart_total_label = tk.Label(
            self.cart_window,
            bg="light blue",
            font=("Arial", 11, "bold"),
        )
        self.cart_total_label.grid(row=2, column=0, sticky="w", padx=12, pady=6)
        tk.Button(
            self.cart_window,
            text="Close",
            command=self.closeCartWindow,
            width=12,
            font=("Arial", 10, "bold"),
            **BUTTON_COLORS,
        ).grid(row=2, column=1, padx=12, pady=6, sticky="e")

        self.cart_window.grid_columnconfigure(0, weight=1)
        self.cart_window.grid_rowconfigure(1, weight=1)
        center_window(self.cart_window, 460, 360)
        self.updateCartSummary()

    def closeCartWindow(self):
        if self.cart_window is not None:
            self.cart_window.destroy()
        self.cart_window = None
        self.cart_listbox = None
        self.cart_total_label = None

    def submitOrder(self):
        """Handles the submission of the order and calculates the total price."""
        if not self.cart:
            messagebox.showinfo(title="Order Summary", message="Your cart is empty. Please add items before submitting.")
            return

        order_summary = "You ordered:\n"
        total_cost = 0.0

        for item in self.cart:
            item_total = item["price"] * item["quantity"]
            order_summary += f"- {item['name']} ({item['category']}) x{item['quantity']} - ${item_total:.2f}\n"
            total_cost += item_total

        order_summary += f"\nTotal Cost: ${total_cost:.2f}"
        order_summary += "\n\nThank you for your order, we will now enjoy eating your donuts."
        messagebox.showinfo(title="Donut Order", message=order_summary, parent=self)
        self.destroy()
        self.controller.destroy()

    def closePanel(self):
        """Closes the order panel window and returns to the main window."""
        self.destroy()
        DonutShop(self.controller)


def simple_input(parent, prompt):
    dialog = tk.Toplevel(parent)
    dialog.title("Login")
    dialog.transient(parent)
    dialog.grab_set()
    dialog.geometry("260x120")

    tk.Label(dialog, text=prompt).pack(padx=10, pady=(12, 5))
    entry = tk.Entry(dialog, width=25)
    entry.pack(padx=10, pady=5)
    result = {"value": ""}

    def submit():
        result["value"] = entry.get().strip()
        dialog.destroy()

    tk.Button(dialog, text="OK", command=submit).pack(pady=(5, 10))
    center_window(dialog, 260, 120)
    dialog.wait_window()
    return result["value"]


if __name__ == "__main__":
    root = tk.Tk()
    root.protocol("WM_DELETE_WINDOW", root.destroy)

    def show_main_window():
        DonutShop(root)

    WelcomeScreen(root, show_main_window)
    root.update_idletasks()
    root.lift()
    root.mainloop()
