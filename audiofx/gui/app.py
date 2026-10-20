import tkinter as tk


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Efekty dźwiękowe")


def run() -> None:
    App().mainloop()
