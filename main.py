# main.py - 主程序入口
import tkinter as tk
from gui.main_window import CharacterGUI


def main():
    """程序主入口"""
    root = tk.Tk()
    app = CharacterGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()