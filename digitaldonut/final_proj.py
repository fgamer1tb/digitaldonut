# Write your GUI program here. Check out the readme to see how to view your gui after running.
#author: troy brewer
#final project

import sys
from pathlib import Path

#importers
from tkinter import PhotoImage

repo_root = Path(__file__).resolve().parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from breezypythongui import EasyFrame

# Main window 
class donutshop(EasyFrame):
    """Displays an image and a caption."""
    
        # Event handling method. 
    def getUserName(self):
        text = self.prompterBox(title = "Input Dialog", promptString = "Your username:")
        self.userLabel["text"] = "Hi " + text + "!"

    #Main window
    def __init__(self,):
        """Sets up the window and widgets."""
        EasyFrame.__init__(self, title="DoNuts R' U Shop",background="light blue")
        self.image_label = self.addLabel(text="", row = 0, column = 0, columnspan=3
                           , sticky = "NSEW")

        #Load the image and associate it with the image label.
        self.image = PhotoImage(file=Path(__file__).resolve().parent / "donutsfinal.gif")
        self.image_label["image"] = self.image
        self.Orderbtn=self.addButton(text="Place Order",row=2, column=1, rowspan=1,command=self.Orderbtn)
        self.closebtn =self.addButton(text="Close",row=2,column=2,command=self.closebtn)
        self.loginbtn=self.addButton(text="login",row=2, column=0,command=self.loginbtn)
        self.userLabel = self.addLabel(text="", row=1, column=0, columnspan=3, background="light blue")



        #First three buttons are for main window
        #Opens an order list and give buttons a command
    def Orderbtn(self):
        self.Orderbtn.destroy()        
        self.closebtn["state"] = "disabled"
        self.loginbtn.destroy()
        self.image_label.destroy()
        
        #self.exitbtn= self.addButton("Exit", row=2,column=1,command=self.exitbtn)
        self.Checkout = self.addButton("Checkout", row=2,column=0,command=self.checkout)
        self.closebtn =self.addButton("Back", row=2, column=0, command=self.back)
    
    def loginbtn(self):
        self.getUserName()

    #could not use exit twice 
    #Exits current window
    def closebtn(self):
        self.winfo_toplevel().destroy()

class donut2(EasyFrame):

        # second window
    def __init__(self, title="", background="white"):
        super().__init__(title="", background="white")

        self.panel = self.addPanel(row=0,column=0,columnspan=2, background="light blue")
        self.panel_label = self.panel.addLabel(text="",row=0,column=0,columnspan=3)
        self.image = PhotoImage(file=Path(__file__).resolve().parent / "donutsfinal3.gif")
        self.panel_label["image"]=self.image        
        self.panel.addLabel(text="Flavors", row=1, column=0, sticky="SW",background="light blue")
        self.panel.addLabel(text="Topping", row=1, column=1,sticky="SW",background="light blue")
        self.plain =self.panel.addCheckbutton(text="plain",row=2, column=0,sticky="W")
        self.chocolate =self.panel.addCheckbutton(text="chocolate",row=3, column=0,sticky="W")
        self.straw =self.panel.addCheckbutton(text="strawberry",row=4, column=0,columnspan=1,sticky="W")
        self.pumpk =self.panel.addCheckbutton(text="pumpkin",row=5, column=0,columnspan=1,sticky="W")
        self.glazed =self.panel.addCheckbutton(text="glazed",row=2, column=1,columnspan=1,sticky="W")
        self.whitechocolate =self.panel.addCheckbutton(text="white chocolate",row=3, column=1,columnspan=1,sticky="W")
        self.cherry =self.panel.addCheckbutton(text= "cherry",row=4, column=1,columnspan=1,sticky="W")
        self.peanutbtr =self.panel.addCheckbutton(text="peanut butter",row=5, column=1,columnspan=1,sticky="W")

    #Second set of buttons if you place order
    def checkout(self):
        self.messageBox(title="donut order",message="Thank you for your order, we will now enjoy eating your donuts")
        self.closebtn["state"] = "normal"


        
    #Exits current window
    def exitbtn(self):
        self.winfo_toplevel().destroy()

    


#main program
if __name__ == "__main__":
    donutshop().mainloop()
    
    