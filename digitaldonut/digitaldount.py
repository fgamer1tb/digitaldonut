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
        column_count = 5
        self.cart = []
        self.returned_selections = []
        self.cart_window = None
        self.cart_listbox = None
        self.cart_total_label = None

        image_path = os.path.join(BASE_DIR, "donutsfinal3.gif")
        self.original_image = PhotoImage(file=image_path)
        self.image = self.original_image.zoom(2, 2).subsample(3, 3)
        header_frame = tk.Frame(self.content_frame, bg="light blue")
        header_frame.grid(
            row=0,
            column=0,
            columnspan=column_count,
            sticky="ew",
            padx=5,
            pady=3,
        )
        self.image_label = tk.Label(header_frame, image=self.image, bg="light blue")
        self.image_label.pack(anchor="center")
        tk.Label(
            self.content_frame,
            text="Select Donuts",
            bg="light blue",
            font=("Arial", 11, "bold"),
        ).grid(
            row=1,
            column=0,
            columnspan=column_count,
            sticky="W",
            padx=10,
            pady=(2, 5),
        )
        tk.Label(
            self.content_frame,
            text=(
                "Select flavors and quantities, then choose which flavor "
                "each selected topping is for. "
                "Toppings are spread across the selected donuts when possible; "
                "a donut can still receive multiple toppings."
            ),
            bg="light blue",
            font=("Arial", 9),
            wraplength=620,
            justify="left",
        ).grid(
            row=2,
            column=0,
            columnspan=column_count,
            sticky="w",
            padx=10,
            pady=(0, 4),
        )

        tk.Label(self.content_frame, text="Flavors", bg="light blue", font=("Arial", 10, "bold")).grid(
            row=3, column=0, sticky="W", padx=10
        )
        tk.Label(self.content_frame, text="Qty", bg="light blue", font=("Arial", 9, "bold")).grid(
            row=3, column=1, sticky="W", padx=5
        )
        tk.Label(
            self.content_frame,
            text="Toppings",
            bg="light blue",
            font=("Arial", 10, "bold"),
        ).grid(row=3, column=2, sticky="w", padx=10)
        tk.Label(
            self.content_frame,
            text="Qty",
            bg="light blue",
            font=("Arial", 9, "bold"),
        ).grid(row=3, column=3, sticky="w", padx=5)
        tk.Label(
            self.content_frame,
            text="Flavor",
            bg="light blue",
            font=("Arial", 9, "bold"),
        ).grid(row=3, column=4, sticky="w", padx=5)
        self.flavor_vars = {}
        self.flavor_quantity_vars = {}
        for index, flavor in enumerate(self.flavors):
            flavor_var = tk.IntVar()
            tk.Checkbutton(
                self.content_frame,
                text=f"{flavor} (${self.flavors[flavor]:.2f})",
                variable=flavor_var,
                bg="light blue",
            ).grid(
                row=index + 4,
                column=0,
                sticky="w",
                padx=10,
                pady=0,
            )
            self.flavor_vars[flavor] = flavor_var
            quantity_var = tk.StringVar(value="1")
            tk.Spinbox(
                self.content_frame,
                from_=1,
                to=20,
                textvariable=quantity_var,
                width=4,
            ).grid(row=index + 4, column=1, sticky="w", padx=5)
            self.flavor_quantity_vars[flavor] = quantity_var

        self.topping_vars = {}
        self.topping_quantity_vars = {}
        self.topping_flavor_vars = {}
        for index, topping in enumerate(self.toppings):
            row = index + 4
            var = tk.IntVar()
            checkbutton = tk.Checkbutton(
                self.content_frame,
                text=f"{topping} (${self.toppings[topping]:.2f})",
                variable=var,
                bg="light blue",
            )
            checkbutton.grid(row=row, column=2, sticky="w", padx=10)
            self.topping_vars[topping] = var
            quantity_var = tk.StringVar(value="1")
            tk.Spinbox(
                self.content_frame,
                from_=1,
                to=20,
                textvariable=quantity_var,
                width=4,
            ).grid(row=row, column=3, sticky="w", padx=5)
            self.topping_quantity_vars[topping] = quantity_var
            flavor_var = tk.StringVar(value=next(iter(self.flavors)))
            flavor_menu = tk.OptionMenu(
                self.content_frame,
                flavor_var,
                *self.flavors,
            )
            flavor_menu.configure(width=14, anchor="w")
            flavor_menu.grid(row=row, column=4, sticky="w", padx=5)
            self.topping_flavor_vars[topping] = flavor_var

        preview_frame = tk.LabelFrame(
            self.content_frame,
            text="Order Preview",
            bg="light blue",
            font=("Arial", 10, "bold"),
        )
        preview_row = max(len(self.flavors), len(self.toppings)) + 4
        preview_frame.grid(
            row=preview_row,
            column=0,
            columnspan=column_count,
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
            *self.topping_quantity_vars.values(),
            *self.topping_flavor_vars.values(),
        ):
            variable.trace_add("write", self.updateSelectionPreview)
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
            text="🛒 Cart (0 donuts)",
            command=self.addSelectionsToCart,
            width=22,
            font=("Segoe UI Emoji", 10, "bold"),
            **BUTTON_COLORS,
        )
        back_btn = tk.Button(
            controls_frame, text="Back", command=self.closePanel, width=16,
            font=("Arial", 10, "bold"), **BUTTON_COLORS,
        )
        for button in (self.cart_button, back_btn):
            button.pack(side="left", padx=5)
        for column in range(column_count):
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

    def _get_toppings_by_flavor(self, selected_flavors):
        toppings_by_flavor = {
            flavor: [] for flavor in selected_flavors
        }
        for topping, var in self.topping_vars.items():
            if not var.get():
                continue
            flavor = self.topping_flavor_vars[topping].get()
            if flavor not in toppings_by_flavor:
                raise ValueError(
                    f"Select {flavor} in the flavor list for {topping}."
                )
            toppings_by_flavor[flavor].append(topping)
        return toppings_by_flavor

    def addSelectionsToCart(self):
        """Adds the selected flavors and toppings to the cart."""
        selected_flavors = [
            flavor for flavor, var in self.flavor_vars.items() if var.get()
        ]
        if not selected_flavors:
            if not any(var.get() for var in self.topping_vars.values()):
                self.cart.extend(self.returned_selections)
                self.returned_selections.clear()
                self.updateCartSummary()
                self.openCartWindow()
                return
            messagebox.showerror(
                title="Choose a Donut",
                message="Select at least one flavor before adding toppings.",
                parent=self,
            )
            return

        try:
            selected_toppings = self._get_toppings_by_flavor(
                selected_flavors
            )
        except ValueError as error:
            messagebox.showerror(
                title="Choose a Donut",
                message=str(error),
                parent=self,
            )
            return

        quantities = {}
        for flavor in selected_flavors:
            try:
                quantity = int(self.flavor_quantity_vars[flavor].get())
            except ValueError:
                messagebox.showerror(
                    title="Invalid Quantity",
                    message=f"Enter a whole-number quantity for {flavor}.",
                    parent=self,
                )
                return
            if not 1 <= quantity <= 20:
                messagebox.showerror(
                    title="Invalid Quantity",
                    message=f"{flavor} quantity must be between 1 and 20.",
                    parent=self,
                )
                return
            quantities[flavor] = quantity

        topping_quantities = {}
        try:
            for flavor in selected_flavors:
                topping_quantities[flavor] = self._read_topping_quantities(
                    flavor,
                    selected_toppings[flavor],
                    quantities[flavor],
                )
        except ValueError as error:
            messagebox.showerror(
                title="Invalid Topping Quantity",
                message=str(error),
                parent=self,
            )
            return

        self.cart.extend(self.returned_selections)
        self.returned_selections.clear()
        for flavor in selected_flavors:
            self.cart.append(
                {
                    "flavor": flavor,
                    "price": self.flavors[flavor],
                    "quantity": quantities[flavor],
                    "donuts": self._assign_toppings_to_donuts(
                        quantities[flavor],
                        topping_quantities[flavor],
                    ),
                }
            )

        self.clearSelections()
        self.updateCartSummary()
        self.updateSelectionPreview()
        self.openCartWindow()

    def clearSelections(self):
        """Clears the completed order selections."""
        for var in self.flavor_vars.values():
            var.set(0)
        for quantity_var in self.flavor_quantity_vars.values():
            quantity_var.set("1")
        for var in self.topping_vars.values():
            var.set(0)
        for quantity_var in self.topping_quantity_vars.values():
            quantity_var.set("1")
        for flavor_var in self.topping_flavor_vars.values():
            flavor_var.set(next(iter(self.flavors)))

    def _read_topping_quantities(
        self,
        flavor,
        selected_toppings,
        flavor_quantity,
    ):
        topping_quantities = {}
        for topping in selected_toppings:
            try:
                quantity = int(self.topping_quantity_vars[topping].get())
            except ValueError as error:
                raise ValueError(
                    f"Enter a whole-number quantity for {topping} "
                    f"on {flavor} donuts."
                ) from error
            if not 1 <= quantity <= 20:
                raise ValueError(
                    f"{topping} quantity for {flavor} must be between 1 and 20."
                )
            if quantity > flavor_quantity:
                raise ValueError(
                    f"{topping} quantity for {flavor} donuts cannot exceed "
                    f"{flavor_quantity}."
                )
            topping_quantities[topping] = quantity
        return topping_quantities

    def _assign_toppings_to_donuts(self, donut_count, topping_quantities):
        donuts = [{"toppings": []} for _ in range(donut_count)]
        for topping, topping_quantity in topping_quantities.items():
            for _ in range(topping_quantity):
                donut_index = min(
                    range(donut_count),
                    key=lambda index: (len(donuts[index]["toppings"]), index),
                )
                donuts[donut_index]["toppings"].append(
                    {"name": topping, "price": self.toppings[topping]}
                )
        return donuts

    def updateSelectionPreview(self, *_args):
        """Refreshes returned cart items and the current order selection."""
        selected_flavors = [
            flavor for flavor, var in self.flavor_vars.items() if var.get()
        ]
        self.selection_preview.delete(0, tk.END)

        donut_count = 0
        subtotal = 0.0
        for selection_index, batch in enumerate(
            self.returned_selections, start=1
        ):
            quantity = batch["quantity"]
            donut_count += quantity
            flavor_total = batch["price"] * quantity
            subtotal += flavor_total
            self.selection_preview.insert(
                tk.END,
                f"Saved {selection_index}: {batch['flavor']} x{quantity} "
                f"{'donut' if quantity == 1 else 'donuts'} "
                f"- ${flavor_total:.2f}",
            )
            for donut_index, donut in enumerate(
                batch["donuts"], start=1
            ):
                if not donut["toppings"]:
                    continue
                topping_total = sum(
                    topping["price"] for topping in donut["toppings"]
                )
                subtotal += topping_total
                topping_names = ", ".join(
                    topping["name"] for topping in donut["toppings"]
                )
                self.selection_preview.insert(
                    tk.END,
                    f"  {batch['flavor']} donut {donut_index}: "
                    f"{topping_names} - ${topping_total:.2f}",
                )

        if not selected_flavors:
            if not self.returned_selections:
                if any(var.get() for var in self.topping_vars.values()):
                    self.selection_preview.insert(
                        tk.END,
                        "Select the assigned flavors for checked toppings.",
                    )
                else:
                    self.selection_preview.insert(
                        tk.END,
                        "Select one or more flavors to preview your order.",
                    )
            else:
                self.selection_preview.insert(
                    tk.END, "Select more flavors or click Cart to continue."
                )
            self.preview_total_label.configure(
                text=(
                    f"Order: {self._format_donut_count(donut_count)} | "
                    f"Estimated subtotal: ${subtotal:.2f}"
                )
            )
            return

        try:
            selected_toppings = self._get_toppings_by_flavor(
                selected_flavors
            )
        except ValueError as error:
            self.selection_preview.insert(
                tk.END, f"Invalid topping flavor: {error}"
            )
            self.preview_total_label.configure(
                text="Fix topping flavor choices to calculate the full subtotal"
            )
            return

        quantities = {}
        for flavor in selected_flavors:
            try:
                quantity = int(self.flavor_quantity_vars[flavor].get())
            except ValueError:
                self.selection_preview.insert(
                    tk.END,
                    f"{flavor}: enter a whole-number quantity from 1 to 20.",
                )
                continue
            if not 1 <= quantity <= 20:
                self.selection_preview.insert(
                    tk.END, f"{flavor}: quantity must be from 1 to 20."
                )
                continue
            quantities[flavor] = quantity

        if len(quantities) != len(selected_flavors):
            self.preview_total_label.configure(
                text="Fix quantities to calculate the full order subtotal"
            )
            return

        topping_quantities = {}
        try:
            for flavor in selected_flavors:
                topping_quantities[flavor] = self._read_topping_quantities(
                    flavor,
                    selected_toppings[flavor],
                    quantities[flavor],
                )
        except ValueError as error:
            self.selection_preview.insert(
                tk.END, f"Invalid topping quantity: {error}"
            )
            self.preview_total_label.configure(
                text="Fix topping quantities to calculate the full subtotal"
            )
            return

        for flavor in selected_flavors:
            quantity = quantities[flavor]
            donut_count += quantity
            flavor_total = self.flavors[flavor] * quantity
            subtotal += flavor_total
            self.selection_preview.insert(
                tk.END,
                f"{flavor} x{quantity} "
                f"{'donut' if quantity == 1 else 'donuts'}: "
                f"${flavor_total:.2f}",
            )
            donuts = self._assign_toppings_to_donuts(
                quantity,
                topping_quantities[flavor],
            )
            for donut_index, donut in enumerate(donuts, start=1):
                if not donut["toppings"]:
                    continue
                topping_total = sum(
                    topping["price"] for topping in donut["toppings"]
                )
                subtotal += topping_total
                topping_names = ", ".join(
                    topping["name"] for topping in donut["toppings"]
                )
                self.selection_preview.insert(
                    tk.END,
                    f"  {flavor} donut {donut_index}: {topping_names} "
                    f"- ${topping_total:.2f}",
                )

        self.preview_total_label.configure(
            text=(
                f"Order: {self._format_donut_count(donut_count)} | "
                f"Estimated subtotal: ${subtotal:.2f}"
            )
        )

    @staticmethod
    def _format_donut_count(count):
        return f"{count} donut" if count == 1 else f"{count} donuts"

    def _cart_donut_count(self):
        return sum(
            batch["quantity"]
            for batch in (*self.returned_selections, *self.cart)
        )

    def updateCartSummary(self):
        """Refreshes the cart button and any open cart window."""
        donut_count = self._cart_donut_count()
        self.cart_button.configure(
            text=f"🛒 Cart ({self._format_donut_count(donut_count)})"
        )

        if self.cart_window is None or not self.cart_window.winfo_exists():
            return

        self.cart_window.title(
            f"Your Cart - {self._format_donut_count(donut_count)}"
        )
        self.cart_listbox.delete(0, tk.END)
        total_cost = 0.0
        if self.cart:
            for batch in self.cart:
                quantity = batch["quantity"]
                flavor_total = batch["price"] * quantity
                total_cost += flavor_total
                self.cart_listbox.insert(
                    tk.END,
                    f"{batch['flavor']} x{quantity} "
                    f"{'donut' if quantity == 1 else 'donuts'} "
                    f"- ${flavor_total:.2f}",
                )
                for donut_index, donut in enumerate(
                    batch["donuts"], start=1
                ):
                    if not donut["toppings"]:
                        continue
                    topping_total = sum(
                        topping["price"] for topping in donut["toppings"]
                    )
                    total_cost += topping_total
                    topping_names = ", ".join(
                        topping["name"] for topping in donut["toppings"]
                    )
                    self.cart_listbox.insert(
                        tk.END,
                        f"  {batch['flavor']} donut {donut_index}: "
                        f"{topping_names} - ${topping_total:.2f}",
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
        cart_actions = tk.Frame(self.cart_window, bg="light blue")
        cart_actions.grid(row=2, column=1, padx=12, pady=6, sticky="e")
        tk.Button(
            cart_actions,
            text="Submit Order",
            command=self.submitOrder,
            width=12,
            font=("Arial", 10, "bold"),
            **BUTTON_COLORS,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            cart_actions,
            text="Close",
            command=self.closeCartWindow,
            width=12,
            font=("Arial", 10, "bold"),
            **BUTTON_COLORS,
        ).pack(side="left")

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
        if self.cart:
            self.returned_selections.extend(self.cart)
            self.cart.clear()
            self.updateCartSummary()
            self.updateSelectionPreview()

    def showOrderConfirmation(self, order_summary):
        dialog = tk.Toplevel(self)
        dialog.title("Donut Order")
        dialog.configure(bg="light blue")
        dialog.transient(self)
        dialog.resizable(False, False)
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

        content = tk.Frame(dialog, bg="light blue", padx=18, pady=16)
        content.pack(fill="both", expand=True)
        header = tk.Frame(content, bg="light blue")
        header.pack(fill="x", pady=(0, 12))

        dialog.donut_image = PhotoImage(
            file=os.path.join(BASE_DIR, "donutsfinal.gif")
        ).subsample(3, 3)
        tk.Label(
            header,
            image=dialog.donut_image,
            bg="light blue",
        ).pack(side="left", padx=(0, 16))

        title_frame = tk.Frame(header, bg="light blue")
        title_frame.pack(side="left", fill="both", expand=True)
        tk.Label(
            title_frame,
            text="Thanks for your order!",
            bg="light blue",
            fg="#B51F57",
            font=("Arial", 16, "bold"),
            anchor="w",
        ).pack(anchor="w", pady=(12, 4))
        tk.Label(
            title_frame,
            text="Your donuts are ready to enjoy.",
            bg="light blue",
            fg="#21131B",
            font=("Arial", 10),
            anchor="w",
        ).pack(anchor="w")

        details_frame = tk.Frame(content, bg="light blue")
        details_frame.pack(fill="both", expand=True)
        details = tk.Text(
            details_frame,
            height=11,
            width=62,
            wrap="word",
            bg="white",
            font=("Arial", 10),
            relief="solid",
            bd=1,
            padx=8,
            pady=6,
        )
        details.insert("1.0", order_summary)
        details.configure(state="disabled")
        details.pack(side="left", fill="both", expand=True)
        scrollbar = tk.Scrollbar(details_frame, command=details.yview)
        scrollbar.pack(side="right", fill="y")
        details.configure(yscrollcommand=scrollbar.set)

        tk.Button(
            content,
            text="OK",
            command=dialog.destroy,
            width=12,
            font=("Arial", 10, "bold"),
            **BUTTON_COLORS,
        ).pack(pady=(12, 0), anchor="e")

        center_window(dialog, 600, 420)
        dialog.grab_set()
        dialog.wait_window()

    def submitOrder(self):
        """Handles the submission of the order and calculates the total price."""
        if not self.cart:
            messagebox.showinfo(title="Order Summary", message="Your cart is empty. Please add items before submitting.")
            return

        donut_count = self._cart_donut_count()
        order_summary = f"You ordered {self._format_donut_count(donut_count)}:\n"
        total_cost = 0.0

        for batch in self.cart:
            quantity = batch["quantity"]
            flavor_total = batch["price"] * quantity
            order_summary += (
                f"- {batch['flavor']} x{quantity} "
                f"{'donut' if quantity == 1 else 'donuts'} "
                f"- ${flavor_total:.2f}\n"
            )
            total_cost += flavor_total
            for donut_index, donut in enumerate(
                batch["donuts"], start=1
            ):
                if not donut["toppings"]:
                    continue
                topping_total = sum(
                    topping["price"] for topping in donut["toppings"]
                )
                topping_names = ", ".join(
                    topping["name"] for topping in donut["toppings"]
                )
                order_summary += (
                    f"  - {batch['flavor']} donut {donut_index}: "
                    f"{topping_names} - ${topping_total:.2f}\n"
                )
                total_cost += topping_total

        order_summary += f"\nTotal Cost: ${total_cost:.2f}"
        order_summary += "\n\nThank you for your order, we will now enjoy eating your donuts."
        self.showOrderConfirmation(order_summary)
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
