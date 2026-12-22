import unittest
from types import SimpleNamespace
from unittest.mock import patch

if __package__:
    from . import digitaldount
else:
    import digitaldount

Order = digitaldount.Order


class _Variable:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value

    def configure(self, **kwargs):
        self.value = kwargs["text"]


class _Listbox:
    def __init__(self):
        self.items = []

    def delete(self, *_args):
        self.items.clear()

    def insert(self, _index, item):
        self.items.append(item)


class DonutBatchTests(unittest.TestCase):
    def setUp(self):
        self.order = SimpleNamespace(
            cart=[],
            returned_selections=[],
            flavors={"Plain": 1.00, "Chocolate": 1.50},
            toppings={"Glazed": 0.50, "Cherry": 0.50},
            flavor_vars={
                "Plain": _Variable(1),
                "Chocolate": _Variable(0),
            },
            flavor_quantity_vars={
                "Plain": _Variable("1"),
                "Chocolate": _Variable("1"),
            },
            topping_vars={
                "Glazed": _Variable(1),
                "Cherry": _Variable(0),
            },
            topping_quantity_vars={
                "Glazed": _Variable("1"),
                "Cherry": _Variable("1"),
            },
            topping_flavor_vars={
                "Glazed": _Variable("Plain"),
                "Cherry": _Variable("Plain"),
            },
            selection_preview=_Listbox(),
            preview_total_label=_Variable(""),
            cart_button=_Variable(""),
            cart_window=None,
            openCartWindow=lambda: None,
        )
        self.order._format_donut_count = Order._format_donut_count
        self.order._cart_donut_count = lambda: Order._cart_donut_count(
            self.order
        )
        self.order._read_topping_quantities = (
            lambda flavor, selected_toppings, flavor_quantity:
            Order._read_topping_quantities(
                self.order,
                flavor,
                selected_toppings,
                flavor_quantity,
            )
        )
        self.order._get_toppings_by_flavor = (
            lambda selected_flavors:
            Order._get_toppings_by_flavor(
                self.order,
                selected_flavors,
            )
        )
        self.order._assign_toppings_to_donuts = (
            lambda donut_count, topping_quantities:
            Order._assign_toppings_to_donuts(
                self.order,
                donut_count,
                topping_quantities,
            )
        )
        self.order.clearSelections = lambda: Order.clearSelections(self.order)
        self.order.updateCartSummary = lambda: Order.updateCartSummary(self.order)
        self.order.updateSelectionPreview = (
            lambda: Order.updateSelectionPreview(self.order)
        )

    def add_batch(self, toppings, quantity="1", flavor="Plain"):
        for selected_flavor, variable in self.order.flavor_vars.items():
            variable.set(int(selected_flavor == flavor))
        self.order.flavor_quantity_vars[flavor].set(quantity)
        for name, variable in self.order.topping_vars.items():
            variable.set(int(name in toppings))
            self.order.topping_flavor_vars[name].set(flavor)
        Order.addSelectionsToCart(self.order)

    def test_topping_quantities_split_two_donuts_into_different_toppings(self):
        self.add_batch(["Glazed", "Cherry"], quantity="2")

        self.assertEqual(
            self.order.cart,
            [
                {
                    "flavor": "Plain",
                    "price": 1.00,
                    "quantity": 2,
                    "donuts": [
                        {"toppings": [{"name": "Glazed", "price": 0.50}]},
                        {"toppings": [{"name": "Cherry", "price": 0.50}]},
                    ],
                },
            ],
        )
        self.assertEqual(Order._cart_donut_count(self.order), 2)
        self.assertEqual(self.order.cart_button.value, "🛒 Cart (2 donuts)")

    def test_multiple_toppings_can_be_added_to_one_batch(self):
        self.order.topping_vars["Cherry"].set(1)

        Order.addSelectionsToCart(self.order)

        self.assertEqual(len(self.order.cart), 1)
        self.assertEqual(
            [
                topping["name"]
                for topping in self.order.cart[0]["donuts"][0]["toppings"]
            ],
            ["Glazed", "Cherry"],
        )
        self.assertEqual(Order._cart_donut_count(self.order), 1)

    def test_preview_prices_only_the_current_batch_and_its_toppings(self):
        self.order.flavor_quantity_vars["Plain"].set("2")
        self.order.topping_vars["Cherry"].set(1)

        Order.updateSelectionPreview(self.order)

        self.assertEqual(
            self.order.selection_preview.items,
            [
                "Plain x2 donuts: $2.00",
                "  Plain donut 1: Glazed - $0.50",
                "  Plain donut 2: Cherry - $0.50",
            ],
        )
        self.assertEqual(
            self.order.preview_total_label.value,
            "Order: 2 donuts | Estimated subtotal: $3.00",
        )

    def test_cart_and_checkout_keep_batch_toppings_together(self):
        self.add_batch(["Glazed", "Cherry"], quantity="2")
        self.order.cart_window = SimpleNamespace(
            winfo_exists=lambda: True,
            title=lambda value: setattr(self, "cart_title", value),
        )
        self.order.cart_listbox = _Listbox()
        self.order.cart_total_label = _Variable("")
        Order.updateCartSummary(self.order)

        self.assertEqual(self.cart_title, "Your Cart - 2 donuts")
        self.assertEqual(
            self.order.cart_listbox.items,
            [
                "Plain x2 donuts - $2.00",
                "  Plain donut 1: Glazed - $0.50",
                "  Plain donut 2: Cherry - $0.50",
            ],
        )
        self.assertEqual(self.order.cart_total_label.value, "Total: $3.00")

        self.order.destroy = lambda: None
        self.order.controller = SimpleNamespace(destroy=lambda: None)
        confirmations = []
        self.order.showOrderConfirmation = confirmations.append
        Order.submitOrder(self.order)

        summary = confirmations[0]
        self.assertIn("You ordered 2 donuts:", summary)
        self.assertIn("Plain donut 1: Glazed", summary)
        self.assertIn("Plain donut 2: Cherry", summary)
        self.assertIn("Total Cost: $3.00", summary)

    def test_closing_cart_restores_items_to_order_preview(self):
        self.add_batch(["Glazed", "Cherry"], quantity="2")
        restored = list(self.order.cart)
        self.order.cart_window = SimpleNamespace(
            destroy=lambda: None,
            winfo_exists=lambda: True,
            title=lambda _value: None,
        )
        self.order.cart_listbox = _Listbox()
        self.order.cart_total_label = _Variable("")

        Order.closeCartWindow(self.order)

        self.assertEqual(self.order.cart, [])
        self.assertEqual(self.order.returned_selections, restored)
        self.assertEqual(self.order.cart_button.value, "🛒 Cart (2 donuts)")
        self.assertIn(
            "Saved 1: Plain x2 donuts - $2.00",
            self.order.selection_preview.items,
        )
        self.assertIn(
            "  Plain donut 1: Glazed - $0.50",
            self.order.selection_preview.items,
        )
        self.assertIn(
            "  Plain donut 2: Cherry - $0.50",
            self.order.selection_preview.items,
        )
        self.assertEqual(
            self.order.preview_total_label.value,
            "Order: 2 donuts | Estimated subtotal: $3.00",
        )

        Order.addSelectionsToCart(self.order)

        self.assertEqual(self.order.returned_selections, [])
        self.assertEqual(self.order.cart, restored)
        self.assertEqual(Order._cart_donut_count(self.order), 2)

    def test_toppings_are_configured_separately_for_each_flavor(self):
        self.order.flavor_vars["Chocolate"].set(1)
        self.order.flavor_quantity_vars["Plain"].set("2")
        self.order.flavor_quantity_vars["Chocolate"].set("2")
        self.order.topping_vars["Glazed"].set(1)
        self.order.topping_vars["Cherry"].set(1)
        self.order.topping_flavor_vars["Glazed"].set("Chocolate")
        self.order.topping_flavor_vars["Cherry"].set("Plain")
        self.order.topping_quantity_vars["Glazed"].set("2")
        self.order.topping_quantity_vars["Cherry"].set("1")

        Order.addSelectionsToCart(self.order)

        self.assertEqual(
            self.order.cart,
            [
                {
                    "flavor": "Plain",
                    "price": 1.00,
                    "quantity": 2,
                    "donuts": [
                        {"toppings": [{"name": "Cherry", "price": 0.50}]},
                        {"toppings": []},
                    ],
                },
                {
                    "flavor": "Chocolate",
                    "price": 1.50,
                    "quantity": 2,
                    "donuts": [
                        {"toppings": [{"name": "Glazed", "price": 0.50}]},
                        {"toppings": [{"name": "Glazed", "price": 0.50}]},
                    ],
                },
            ],
        )

    def test_each_topping_can_target_its_own_flavor(self):
        self.order.topping_vars["Glazed"].set(1)
        self.order.topping_flavor_vars["Glazed"].set("Chocolate")
        self.order.topping_vars["Cherry"].set(1)
        self.order.topping_flavor_vars["Cherry"].set("Plain")

        selected_toppings = Order._get_toppings_by_flavor(
            self.order,
            ["Plain", "Chocolate"],
        )

        self.assertEqual(selected_toppings["Plain"], ["Cherry"])
        self.assertEqual(selected_toppings["Chocolate"], ["Glazed"])

    def test_topping_target_must_be_selected_as_a_flavor(self):
        self.order.topping_vars["Glazed"].set(1)
        self.order.topping_flavor_vars["Glazed"].set("Chocolate")

        with patch.object(digitaldount.messagebox, "showerror") as showerror:
            Order.addSelectionsToCart(self.order)

        self.assertEqual(self.order.cart, [])
        self.assertIn(
            "Select Chocolate in the flavor list for Glazed.",
            showerror.call_args.kwargs["message"],
        )

    def test_topping_quantity_cannot_exceed_flavor_quantity(self):
        saved_selection = {
            "flavor": "Plain",
            "price": 1.00,
            "quantity": 1,
            "donuts": [{"toppings": []}],
        }
        self.order.returned_selections.append(saved_selection)
        self.order.topping_quantity_vars["Glazed"].set("2")

        with patch.object(digitaldount.messagebox, "showerror") as showerror:
            Order.addSelectionsToCart(self.order)

        self.assertEqual(self.order.cart, [])
        self.assertEqual(self.order.returned_selections, [saved_selection])
        self.assertIn(
            "Glazed quantity for Plain donuts cannot exceed 1.",
            showerror.call_args.kwargs["message"],
        )


if __name__ == "__main__":
    unittest.main()
