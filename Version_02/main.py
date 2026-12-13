"""
main.py  -  entry point. The only file that knows all three tiers (like W10).
Run with:  python main.py
"""
import tkinter as tk

from database import Database
from service import GradeService
from gui import App


def main():
    db = Database("markbook.db")
    db.seed_sample_data()          # sample data is created only the first time
    service = GradeService(db)
    root = tk.Tk()
    App(root, service)
    root.mainloop()


if __name__ == "__main__":
    main()
