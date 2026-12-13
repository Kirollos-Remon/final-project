"""
service.py  -  LOGIC tier (the use cases)
GradeService coordinates the model classes and the Database.
It receives the Database in __init__ (like StudentService in W10).
Database errors become ValidationError. No tkinter and no SQL here.
"""
import csv
import sqlite3

from database import Database
from models import Student, Subject, Mark, ValidationError


class GradeService:
    def __init__(self, db):
        self.db = db

    # ---------- students ----------
    def add_student(self, name, class_name):
        s = Student(name, class_name)                 # validates first
        self.db.add_student(s.name, s.class_name)
        s.id = self.db.last_id
        return s

    def update_student(self, sid, name, class_name):
        self._need_student(sid)
        s = Student(name, class_name, sid)            # validates first
        self.db.update_student(sid, s.name, s.class_name)
        return s

    def delete_student(self, sid):
        self._need_student(sid)
        self.db.delete_student(sid)

    def list_students(self):
        return [Student(r[1], r[2], r[0]) for r in self.db.all_students()]

    def search_students(self, text):
        rows = self.db.find_students(text.strip())
        return [Student(r[1], r[2], r[0]) for r in rows]

    # ---------- subjects ----------
    def add_subject(self, name, max_mark):
        sub = Subject(name, max_mark)                 # validates first
        try:
            self.db.add_subject(sub.name, sub.max_mark)
        except sqlite3.IntegrityError:
            raise ValidationError("Subject already exists")
        sub.id = self.db.last_id
        return sub

    def list_subjects(self):
        return [Subject(r[1], r[2], r[0]) for r in self.db.all_subjects()]

    # ---------- marks ----------
    def save_mark(self, student_id, subject_id, term, value):
        self._need_student(student_id)
        row = self.db.get_subject(subject_id)
        if row is None:
            raise ValidationError("Please choose a subject")
        if not term:
            raise ValidationError("Please choose a term")
        # BUSINESS RULE 3 (extra rule R6): marks are locked after the term is closed
        if self.db.is_term_closed(term):
            raise ValidationError(f"{term} is closed. Marks are locked")
        subject = Subject(row[1], row[2], row[0])
        mark = Mark(student_id, subject, term, value)  # validates the range
        self.db.save_mark(student_id, subject_id, term, mark.value)
        return mark

    def delete_mark(self, student_id, subject_id, term):
        if self.db.is_term_closed(term):
            raise ValidationError(f"{term} is closed. Marks are locked")
        self.db.delete_mark(student_id, subject_id, term)

    def marks_of(self, student_id, term):
        """List of Mark objects of one student in one term."""
        marks = []
        for r in self.db.marks_for(student_id, term):
            subject = Subject(r[1], r[2], r[0])
            marks.append(Mark(student_id, subject, term, r[3]))
        return marks

    # ---------- terms ----------
    def list_terms(self):
        return [r[0] for r in self.db.all_terms()]

    def close_term(self, term):
        if not term:
            raise ValidationError("Please choose a term")
        self.db.close_term(term)

    # ---------- reports ----------
    def ranking(self, term, class_name=None):
        """Rank by total. Equal totals SHARE the rank: 1, 2, 2, 4 ...
        Returns a list of (rank, name, class, total)."""
        rows = self.db.totals_by_class(term, class_name)
        result = []
        for r in rows:
            better = list(filter(lambda other: other[3] > r[3], rows))
            result.append((len(better) + 1, r[1], r[2], r[3]))
        return result

    def report_card(self, student_id, term):
        """Returns (student, marks, total, rank)."""
        row = self._need_student(student_id)
        student = Student(row[1], row[2], row[0])
        marks = self.marks_of(student_id, term)
        total = sum(map(lambda m: m.value, marks))          # W6: map + lambda
        rank = None
        for r in self.ranking(term):
            if r[1] == student.name:
                rank = r[0]
        return student, marks, total, rank

    def failed_subjects(self, marks):
        """EXTRA RULE R7: failing 2+ subjects triggers an academic warning."""
        return list(filter(lambda m: m.grade() == "F", marks))   # W6: filter

    def export_csv(self, path, term, class_name=None):
        """The CSV report (W6 skill: csv.writer)."""
        rows = self.ranking(term, class_name)
        if not rows:
            raise ValidationError(f"No marks found for {term}")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["rank", "student", "class", "total"])
            for r in rows:
                w.writerow(r)

    # ---------- helper ----------
    def _need_student(self, sid):
        row = self.db.get_student(sid) if sid else None
        if row is None:
            raise ValidationError("Please choose a student")
        return row
