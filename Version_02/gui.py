"""
gui.py  -  PRESENTATION tier (Tkinter, W7 + W8)
Builds the screens and calls GradeService. No SQL and no business rules here.
The GUI converts text to numbers, and shows errors with messagebox (like W10).
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from models import ValidationError


class App:
    def __init__(self, root, service):
        self.root = root
        self.svc = service
        root.title("MarkBook - School Gradebook")

        # label -> id maps for the Comboboxes (the user sees names, we need ids)
        self.student_map = {}
        self.subject_map = {}

        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=8, pady=8)
        self.build_students_tab(tabs)
        self.build_subjects_tab(tabs)
        self.build_marks_tab(tabs)
        self.build_report_tab(tabs)
        self.build_ranking_tab(tabs)

        self.refresh_all()

    # ------------------------------------------------------------
    # Small helpers
    # ------------------------------------------------------------
    def make_table(self, parent, columns, widths, height=8):
        """A Treeview table (W8)."""
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=height)
        for c, w in zip(columns, widths):
            tree.heading(c, text=c.title())
            tree.column(c, width=w)
        return tree

    def fill_table(self, tree, rows):
        tree.delete(*tree.get_children())
        for r in rows:
            tree.insert("", tk.END, values=r)

    def selected_values(self, tree):
        sel = tree.selection()
        return tree.item(sel[0])["values"] if sel else None

    def show_error(self, err):
        """ValidationError -> rule message. ValueError -> typed text is not a number."""
        if isinstance(err, ValidationError):
            messagebox.showerror("Invalid", str(err))
        else:
            messagebox.showerror("Error", "Please type numbers only")

    def student_id(self, box):
        return self.student_map.get(box.get())

    def subject_id(self, box):
        return self.subject_map.get(box.get())

    # ------------------------------------------------------------
    # TAB 1: Students  (add / update / delete / search)
    # ------------------------------------------------------------
    def build_students_tab(self, tabs):
        f = tk.Frame(tabs)
        tabs.add(f, text="Students")

        tk.Label(f, text="Name").grid(row=0, column=0, sticky="e")
        self.st_name = tk.Entry(f, width=25)
        self.st_name.grid(row=0, column=1, padx=5, pady=3)
        tk.Label(f, text="Class").grid(row=0, column=2, sticky="e")
        self.st_class = tk.Entry(f, width=10)
        self.st_class.grid(row=0, column=3, padx=5)

        bar = tk.Frame(f)
        bar.grid(row=1, column=0, columnspan=4, pady=3)
        for text, cmd in (("Add", self.add_student), ("Update", self.update_student),
                          ("Delete", self.delete_student)):
            tk.Button(bar, text=text, width=8, command=cmd).pack(side="left", padx=4)

        tk.Label(f, text="Search").grid(row=2, column=0, sticky="e")
        self.st_search = tk.Entry(f, width=25)
        self.st_search.grid(row=2, column=1, padx=5, pady=3)
        tk.Button(f, text="Search", command=self.search_students).grid(row=2, column=2)
        tk.Button(f, text="Show all", command=self.refresh_students).grid(row=2, column=3)

        self.st_tree = self.make_table(f, ("id", "name", "class"), (50, 220, 80))
        self.st_tree.grid(row=3, column=0, columnspan=4, pady=5)
        self.st_tree.bind("<<TreeviewSelect>>", self.on_student_select)

    def on_student_select(self, event=None):
        values = self.selected_values(self.st_tree)
        if values:
            self.st_name.delete(0, tk.END)
            self.st_name.insert(0, values[1])
            self.st_class.delete(0, tk.END)
            self.st_class.insert(0, values[2])

    def add_student(self):
        try:
            s = self.svc.add_student(self.st_name.get(), self.st_class.get())
            self.refresh_all()
            messagebox.showinfo("Added", f"Student added: {s}")
        except ValidationError as err:
            self.show_error(err)

    def update_student(self):
        values = self.selected_values(self.st_tree)
        try:
            sid = values[0] if values else None
            s = self.svc.update_student(sid, self.st_name.get(), self.st_class.get())
            self.refresh_all()
            messagebox.showinfo("Updated", f"Student updated: {s}")
        except ValidationError as err:
            self.show_error(err)

    def delete_student(self):
        values = self.selected_values(self.st_tree)
        try:
            sid = values[0] if values else None
            if sid and not messagebox.askyesno(
                    "Delete", "Delete this student and all his/her marks?"):
                return
            self.svc.delete_student(sid)
            self.refresh_all()
        except ValidationError as err:
            self.show_error(err)

    def search_students(self):
        students = self.svc.search_students(self.st_search.get())
        self.fill_table(self.st_tree, [(s.id, s.name, s.class_name) for s in students])

    # ------------------------------------------------------------
    # TAB 2: Subjects
    # ------------------------------------------------------------
    def build_subjects_tab(self, tabs):
        f = tk.Frame(tabs)
        tabs.add(f, text="Subjects")
        tk.Label(f, text="Subject").grid(row=0, column=0, sticky="e")
        self.sub_name = tk.Entry(f, width=20)
        self.sub_name.grid(row=0, column=1, padx=5, pady=3)
        tk.Label(f, text="Max mark").grid(row=0, column=2, sticky="e")
        self.sub_max = tk.Entry(f, width=8)
        self.sub_max.insert(0, "100")
        self.sub_max.grid(row=0, column=3, padx=5)
        tk.Button(f, text="Add subject", command=self.add_subject).grid(row=0, column=4)
        self.sub_tree = self.make_table(f, ("id", "name", "max"), (50, 200, 80))
        self.sub_tree.grid(row=1, column=0, columnspan=5, pady=5)

    def add_subject(self):
        try:
            sub = self.svc.add_subject(self.sub_name.get(), int(self.sub_max.get()))
            self.refresh_all()
            messagebox.showinfo("Added", f"Subject added: {sub}")
        except (ValueError, ValidationError) as err:
            self.show_error(err)

    # ------------------------------------------------------------
    # TAB 3: Enter marks
    # ------------------------------------------------------------
    def build_marks_tab(self, tabs):
        f = tk.Frame(tabs)
        tabs.add(f, text="Enter marks")

        tk.Label(f, text="Student").grid(row=0, column=0, sticky="e")
        self.m_student = ttk.Combobox(f, state="readonly", width=25)
        self.m_student.grid(row=0, column=1, padx=5, pady=3)
        tk.Label(f, text="Subject").grid(row=1, column=0, sticky="e")
        self.m_subject = ttk.Combobox(f, state="readonly", width=25)
        self.m_subject.grid(row=1, column=1, padx=5, pady=3)
        tk.Label(f, text="Term").grid(row=0, column=2, sticky="e")
        self.m_term = ttk.Combobox(f, state="readonly", width=10)
        self.m_term.grid(row=0, column=3, padx=5)
        tk.Label(f, text="Mark").grid(row=1, column=2, sticky="e")
        self.m_value = tk.Entry(f, width=10)
        self.m_value.grid(row=1, column=3, padx=5)

        bar = tk.Frame(f)
        bar.grid(row=2, column=0, columnspan=4, pady=3)
        for text, cmd in (("Save mark", self.save_mark),
                          ("Delete mark", self.delete_mark),
                          ("Close term", self.close_term)):
            tk.Button(bar, text=text, command=cmd).pack(side="left", padx=4)

        self.m_tree = self.make_table(f, ("subject", "mark", "max", "grade"),
                                      (150, 80, 80, 80), height=6)
        self.m_tree.grid(row=3, column=0, columnspan=4, pady=5)
        self.m_student.bind("<<ComboboxSelected>>", self.refresh_marks)
        self.m_term.bind("<<ComboboxSelected>>", self.refresh_marks)

    def refresh_marks(self, event=None):
        sid = self.student_id(self.m_student)
        if sid and self.m_term.get():
            marks = self.svc.marks_of(sid, self.m_term.get())
            self.fill_table(self.m_tree, [(m.subject.name, m.value, m.subject.max_mark,
                                           m.grade()) for m in marks])

    def save_mark(self):
        try:
            mark = self.svc.save_mark(self.student_id(self.m_student),
                                      self.subject_id(self.m_subject),
                                      self.m_term.get(),
                                      float(self.m_value.get()))
            self.refresh_marks()
            messagebox.showinfo("Saved", f"Saved. Grade: {mark.grade()}")
            if mark.grade() == "F":
                messagebox.showwarning("Warning", "This is a failing mark")
        except (ValueError, ValidationError) as err:
            self.show_error(err)

    def delete_mark(self):
        try:
            self.svc.delete_mark(self.student_id(self.m_student),
                                 self.subject_id(self.m_subject), self.m_term.get())
            self.refresh_marks()
        except ValidationError as err:
            self.show_error(err)

    def close_term(self):
        term = self.m_term.get()
        try:
            if term and not messagebox.askyesno(
                    "Close term", f"Close {term}? Its marks will be locked."):
                return
            self.svc.close_term(term)          # raises ValidationError if no term
            messagebox.showinfo("Closed", f"{term} is closed")
        except ValidationError as err:
            self.show_error(err)

    # ------------------------------------------------------------
    # TAB 4: Report card
    # ------------------------------------------------------------
    def build_report_tab(self, tabs):
        f = tk.Frame(tabs)
        tabs.add(f, text="Report card")
        tk.Label(f, text="Student").grid(row=0, column=0, sticky="e")
        self.r_student = ttk.Combobox(f, state="readonly", width=25)
        self.r_student.grid(row=0, column=1, padx=5, pady=3)
        tk.Label(f, text="Term").grid(row=0, column=2, sticky="e")
        self.r_term = ttk.Combobox(f, state="readonly", width=10)
        self.r_term.grid(row=0, column=3, padx=5)
        tk.Button(f, text="Show", command=self.show_report).grid(row=0, column=4)
        self.r_tree = self.make_table(f, ("subject", "mark", "max", "grade"),
                                      (150, 80, 80, 80), height=6)
        self.r_tree.grid(row=1, column=0, columnspan=5, pady=5)
        self.r_summary = tk.Label(f, text="")
        self.r_summary.grid(row=2, column=0, columnspan=5)

    def show_report(self):
        try:
            student, marks, total, rank = self.svc.report_card(
                self.student_id(self.r_student), self.r_term.get())
            self.fill_table(self.r_tree, [(m.subject.name, m.value, m.subject.max_mark,
                                           m.grade()) for m in marks])
            self.r_summary.config(
                text=f"{student}   Total: {total}   Rank: {rank}")
            if len(self.svc.failed_subjects(marks)) >= 2:
                messagebox.showwarning("Academic warning",
                                       f"{student.name} failed 2 or more subjects")
        except ValidationError as err:
            self.show_error(err)

    # ------------------------------------------------------------
    # TAB 5: Class ranking + CSV export
    # ------------------------------------------------------------
    def build_ranking_tab(self, tabs):
        f = tk.Frame(tabs)
        tabs.add(f, text="Class ranking")
        tk.Label(f, text="Term").grid(row=0, column=0, sticky="e")
        self.k_term = ttk.Combobox(f, state="readonly", width=10)
        self.k_term.grid(row=0, column=1, padx=5, pady=3)
        tk.Label(f, text="Class").grid(row=0, column=2, sticky="e")
        self.k_class = ttk.Combobox(f, state="readonly", width=8)
        self.k_class.grid(row=0, column=3, padx=5)
        tk.Button(f, text="Show", command=self.show_ranking).grid(row=0, column=4, padx=3)
        tk.Button(f, text="Export CSV", command=self.export_csv).grid(row=0, column=5)
        self.k_tree = self.make_table(f, ("rank", "student", "class", "total"),
                                      (60, 220, 80, 80), height=10)
        self.k_tree.grid(row=1, column=0, columnspan=6, pady=5)

    def chosen_class(self):
        return None if self.k_class.get() in ("", "All") else self.k_class.get()

    def show_ranking(self):
        rows = self.svc.ranking(self.k_term.get(), self.chosen_class())
        self.fill_table(self.k_tree, rows)

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            filetypes=[("CSV file", "*.csv")])
        if not path:                       # user pressed Cancel
            return
        try:
            self.svc.export_csv(path, self.k_term.get(), self.chosen_class())
            messagebox.showinfo("Exported", f"Saved to {path}")
        except ValidationError as err:
            self.show_error(err)
        except OSError as err:
            messagebox.showerror("File error", str(err))

    # ------------------------------------------------------------
    # Refresh: called at start-up and after every change (W10)
    # ------------------------------------------------------------
    def refresh_students(self):
        students = self.svc.list_students()
        self.fill_table(self.st_tree, [(s.id, s.name, s.class_name) for s in students])

    def refresh_all(self):
        self.refresh_students()
        subjects = self.svc.list_subjects()
        self.fill_table(self.sub_tree, [(s.id, s.name, s.max_mark) for s in subjects])

        students = self.svc.list_students()
        self.student_map = {str(s): s.id for s in students}
        self.subject_map = {str(s): s.id for s in subjects}
        terms = self.svc.list_terms()
        classes = ["All"] + sorted(set(s.class_name for s in students))

        for box in (self.m_student, self.r_student):
            box["values"] = list(self.student_map)
        self.m_subject["values"] = list(self.subject_map)
        for box in (self.m_term, self.r_term, self.k_term):
            box["values"] = terms
            if not box.get() and terms:
                box.current(0)
        self.k_class["values"] = classes
        if not self.k_class.get():
            self.k_class.current(0)
