# Write your GUI program here. Check out the readme to see how to view your gui after running.
# donut shop by troy brewer

from breezypythongui import EasyFrame


# main window
class Donut(EasyFrame):
    def __init__(self):
        EasyFrame.__init__(self,title="DoNut ShOp", width="300",
                 height="200", background="light blue")
        self.addLabel(text="Donut Shop", row=0, column=0, columnspan=2, sticky="NSEW",)

        self.Order=self.addButton(text= "Order Here", row=1, column=0, command=self.Order)
        self.Basket = self.addButton(text= "Basket", row=1, column=1, command=self.Basket)

    def Order(self):        
        self.Basket["state"] ="disable"

    def Basket(self):
        self.Order["state"]="normal"

    # main window image
# from breezypythongui import EasyFrame
# from tkinter import PhotoImage

# class donutImage(EasyFrame):
#     """Displays an image and a caption."""

#     def __init__(self):
#         """Sets up the window and widgets."""
#         EasyFrame.__init__(self)
#         self.setResizable(False)
#         imageLabel = self.addLabel(text = "",
#                                    row = 0, column = 0,
#                                    sticky = "NSEW")
#         # textLabel = self.addLabel(text = "",
#         #                           row = 1, column = 0,
#         #                           sticky = "NSEW")
        
#         # Load the image and associate it with the image label.
#         self.image = PhotoImage(file = "donutsfinal.jpg")
#         imageLabel["image"] = self.image


# if __name__ == "__main__":
#     donutImage().mainloop()


def main():
    Donut().mainloop()


if __name__ == "__main__":
    main()
