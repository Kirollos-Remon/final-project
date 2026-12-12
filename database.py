"""
database.py  -  DATA tier
Only talks to SQLite. No business rules here (those live in logic.py).
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(HERE, "schema.sql")


class Database:
    def __init__(self, path="markbook.db"):
        # path=":memory:" gives a temporary database (used by the tests)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row          # rows behave like dicts
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_tables()

    def _create_tables(self):
        with open(SCHEMA_FILE, encoding="utf-8") as f:
            self.conn.executescript(f.read())
        self.conn.commit()

    def _rows(self, sql, params=()):
        """Run a SELECT and return a list of dicts."""
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    # ---------------- terms ----------------
    def add_term(self, name):
        self.conn.execute("INSERT OR IGNORE INTO terms (name) VALUES (?)", (name,))
        self.conn.commit()

    def list_terms(self):
        return self._rows("SELECT name, closed FROM terms ORDER BY name")

    def is_term_closed(self, name):
        row = self.conn.execute(
            "SELECT closed FROM terms WHERE name = ?", (name,)).fetchone()
        return bool(row["closed"]) if row else False

    def close_term(self, name):
        self.conn.execute("UPDATE terms SET closed = 1 WHERE name = ?", (name,))
        self.conn.commit()

    # ---------------- students (CRUD) ----------------
    def add_student(self, name, class_name):
        cur = self.conn.execute(
            "INSERT INTO students (name, class) VALUES (?, ?)", (name, class_name))
        self.conn.commit()
        return cur.lastrowid

    def get_student(self, student_id):
        rows = self._rows("SELECT * FROM students WHERE id = ?", (student_id,))
        return rows[0] if rows else None

    def list_students(self):
        return self._rows("SELECT * FROM students ORDER BY name")

    def search_students(self, text):
        like = f"%{text}%"
        return self._rows(
            "SELECT * FROM students WHERE name LIKE ? OR class LIKE ? ORDER BY name",
            (like, like))

    def update_student(self, student_id, name, class_name):
        cur = self.conn.execute(
            "UPDATE students SET name = ?, class = ? WHERE id = ?",
            (name, class_name, student_id))
        self.conn.commit()
        return cur.rowcount

    def delete_student(self, student_id):
        cur = self.conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        self.conn.commit()
        return cur.rowcount

    # ---------------- subjects ----------------
    def add_subject(self, name, max_mark):
        cur = self.conn.execute(
            "INSERT INTO subjects (name, max_mark) VALUES (?, ?)", (name, max_mark))
        self.conn.commit()
        return cur.lastrowid

    def get_subject(self, subject_id):
        rows = self._rows("SELECT * FROM subjects WHERE id = ?", (subject_id,))
        return rows[0] if rows else None

    def list_subjects(self):
        return self._rows("SELECT * FROM subjects ORDER BY name")

    # ---------------- marks (CRUD) ----------------
    def save_mark(self, student_id, subject_id, term, mark):
        """Insert a mark, or update it if the student already has one."""
        self.conn.execute(
            """INSERT INTO marks (student_id, subject_id, term, mark)
               VALUES (?, ?, ?, ?)
               ON CONFLICT (student_id, subject_id, term)
               DO UPDATE SET mark = excluded.mark""",
            (student_id, subject_id, term, mark))
        self.conn.commit()

    def delete_mark(self, student_id, subject_id, term):
        cur = self.conn.execute(
            "DELETE FROM marks WHERE student_id = ? AND subject_id = ? AND term = ?",
            (student_id, subject_id, term))
        self.conn.commit()
        return cur.rowcount

    def marks_for(self, student_id, term):
        """All marks of one student in one term (with subject info)."""
        return self._rows(
            """SELECT sub.name AS subject, sub.max_mark, m.mark
               FROM marks m JOIN subjects sub ON sub.id = m.subject_id
               WHERE m.student_id = ? AND m.term = ?
               ORDER BY sub.name""",
            (student_id, term))

    def totals_by_class(self, term, class_name=None):
        """Total mark per student in a term (optionally for one class)."""
        sql = """SELECT s.id, s.name, s.class, SUM(m.mark) AS total
                 FROM students s JOIN marks m ON m.student_id = s.id
                 WHERE m.term = ?"""
        params = [term]
        if class_name:
            sql += " AND s.class = ?"
            params.append(class_name)
        sql += " GROUP BY s.id ORDER BY total DESC, s.name"
        return self._rows(sql, params)

    def subject_averages(self, term):
        return self._rows(
            """SELECT sub.name AS subject, ROUND(AVG(m.mark), 2) AS average,
                      sub.max_mark
               FROM marks m JOIN subjects sub ON sub.id = m.subject_id
               WHERE m.term = ?
               GROUP BY sub.id ORDER BY sub.name""",
            (term,))

    def list_classes(self):
        return [r["class"] for r in
                self._rows("SELECT DISTINCT class FROM students ORDER BY class")]

    # ---------------- sample data ----------------
    def seed_sample_data(self):
        """Step 1 sample data: 10 students, 4 subjects, 2 terms. Runs once."""
        if self.list_students():
            return
        for term in ("Term 1", "Term 2"):
            self.add_term(term)
        subjects = [("Math", 100), ("Science", 100), ("English", 100), ("Arabic", 50)]
        for name, mx in subjects:
            self.add_subject(name, mx)
        students = [
            ("Ali Hassan", "5A"), ("Mona Hassan", "5B"), ("Omar Khaled", "5A"),
            ("Salma Ahmed", "5B"), ("Youssef Adel", "5A"), ("Nour Samir", "5B"),
            ("Hana Tarek", "5A"), ("Karim Mostafa", "5B"), ("Laila Fathy", "5A"),
            ("Mazen Ibrahim", "5B"),
        ]
        for name, cls in students:
            self.add_student(name, cls)
        # marks per student: Math, Science, English, Arabic (Ali & Omar tie on total)
        table = [
            (92, 88, 95, 45), (78, 88, 95, 40), (45, 60, 55, 30),
            (98, 95, 97, 48), (70, 72, 68, 35), (85, 80, 90, 42),
            (80, 75, 85, 40), (55, 65, 50, 28), (88, 91, 84, 44),
            (60, 58, 62, 33),
        ]
        # make Omar tie with Ali on purpose (same total 320)
        table[2] = (90, 85, 100, 45)
        for student_id, row in enumerate(table, start=1):
            for subject_id, mark in enumerate(row, start=1):
                self.save_mark(student_id, subject_id, "Term 1", mark)
