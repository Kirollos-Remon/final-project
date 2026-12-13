"""
database.py  -  DATA tier
SQL only. No business rules and no tkinter here.
Same style as W10: one connection + one helper (_run) that runs every statement.
Rows come back as plain tuples, e.g. a student row = (id, name, class).
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(HERE, "schema.sql")


class Database:
    def __init__(self, path="markbook.db"):
        # one connection, kept open. check_same_thread=False because Gradio
        # runs each button click in a different thread (Tkinter does not need it)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("PRAGMA foreign_keys = ON")
        with open(SCHEMA_FILE, encoding="utf-8") as f:
            self.conn.executescript(f.read())      # creates the tables (schema.sql)
        self.last_id = None                        # id of the last inserted row
        self.changed = 0                           # rows changed by the last statement

    def _run(self, sql, params=()):
        """The ONLY place that runs SQL. 'with self.conn' commits or rolls back."""
        with self.conn:
            cur = self.conn.execute(sql, params)
            self.last_id = cur.lastrowid
            self.changed = cur.rowcount
            return cur.fetchall()

    # ---------------- terms ----------------
    def add_term(self, name):
        self._run("INSERT OR IGNORE INTO terms (name) VALUES (?)", (name,))

    def all_terms(self):
        return self._run("SELECT name, closed FROM terms ORDER BY name")

    def is_term_closed(self, name):
        rows = self._run("SELECT closed FROM terms WHERE name = ?", (name,))
        return bool(rows) and rows[0][0] == 1

    def close_term(self, name):
        self._run("UPDATE terms SET closed = 1 WHERE name = ?", (name,))

    # ---------------- students ----------------
    def add_student(self, name, class_name):
        self._run("INSERT INTO students (name, class) VALUES (?, ?)",
                  (name, class_name))

    def get_student(self, sid):
        rows = self._run("SELECT * FROM students WHERE id = ?", (sid,))
        return rows[0] if rows else None

    def all_students(self):
        return self._run("SELECT * FROM students ORDER BY name")

    def find_students(self, text):
        sql = "SELECT * FROM students WHERE name LIKE ? OR class LIKE ? ORDER BY name"
        return self._run(sql, (f"%{text}%", f"%{text}%"))

    def update_student(self, sid, name, class_name):
        self._run("UPDATE students SET name = ?, class = ? WHERE id = ?",
                  (name, class_name, sid))

    def delete_student(self, sid):
        self._run("DELETE FROM students WHERE id = ?", (sid,))

    def all_classes(self):
        return [r[0] for r in
                self._run("SELECT DISTINCT class FROM students ORDER BY class")]

    # ---------------- subjects ----------------
    def add_subject(self, name, max_mark):
        self._run("INSERT INTO subjects (name, max_mark) VALUES (?, ?)",
                  (name, max_mark))

    def get_subject(self, sub_id):
        rows = self._run("SELECT * FROM subjects WHERE id = ?", (sub_id,))
        return rows[0] if rows else None

    def all_subjects(self):
        return self._run("SELECT * FROM subjects ORDER BY name")

    # ---------------- marks ----------------
    def save_mark(self, student_id, subject_id, term, mark):
        """Update the mark if it exists, otherwise insert it."""
        self._run("UPDATE marks SET mark = ? "
                  "WHERE student_id = ? AND subject_id = ? AND term = ?",
                  (mark, student_id, subject_id, term))
        if self.changed == 0:                      # nothing updated -> new mark
            self._run("INSERT INTO marks (student_id, subject_id, term, mark) "
                      "VALUES (?, ?, ?, ?)", (student_id, subject_id, term, mark))

    def delete_mark(self, student_id, subject_id, term):
        self._run("DELETE FROM marks "
                  "WHERE student_id = ? AND subject_id = ? AND term = ?",
                  (student_id, subject_id, term))

    def marks_for(self, student_id, term):
        """Rows: (subject_id, subject_name, max_mark, mark)"""
        sql = ("SELECT sub.id, sub.name, sub.max_mark, m.mark "
               "FROM marks m JOIN subjects sub ON sub.id = m.subject_id "
               "WHERE m.student_id = ? AND m.term = ? ORDER BY sub.name")
        return self._run(sql, (student_id, term))

    def totals_by_class(self, term, class_name=None):
        """Rows: (student_id, name, class, total) - highest total first."""
        sql = ("SELECT s.id, s.name, s.class, SUM(m.mark) AS total "
               "FROM students s JOIN marks m ON m.student_id = s.id "
               "WHERE m.term = ?")
        params = [term]
        if class_name:
            sql += " AND s.class = ?"
            params.append(class_name)
        sql += " GROUP BY s.id ORDER BY total DESC, s.name"
        return self._run(sql, params)

    # ---------------- sample data (Step 1) ----------------
    def seed_sample_data(self):
        """10 students, 4 subjects, 2 terms. Runs only when the DB is empty."""
        if self.all_students():
            return
        for term in ("Term 1", "Term 2"):
            self.add_term(term)
        for name, mx in (("Math", 100), ("Science", 100),
                         ("English", 100), ("Arabic", 50)):
            self.add_subject(name, mx)
        students = [("Ali Hassan", "5A"), ("Mona Hassan", "5B"),
                    ("Omar Khaled", "5A"), ("Salma Ahmed", "5B"),
                    ("Youssef Adel", "5A"), ("Nour Samir", "5B"),
                    ("Hana Tarek", "5A"), ("Karim Mostafa", "5B"),
                    ("Laila Fathy", "5A"), ("Mazen Ibrahim", "5B")]
        for name, cls in students:
            self.add_student(name, cls)
        # Marks: Math, Science, English, Arabic.  Ali and Omar tie on 320.
        table = [(92, 88, 95, 45), (78, 88, 95, 40), (90, 85, 100, 45),
                 (98, 95, 97, 48), (70, 72, 68, 35), (85, 80, 90, 42),
                 (80, 75, 85, 40), (55, 65, 50, 28), (88, 91, 84, 44),
                 (60, 58, 62, 33)]
        for student_id, row in enumerate(table, start=1):
            for subject_id, mark in enumerate(row, start=1):
                self.save_mark(student_id, subject_id, "Term 1", mark)
