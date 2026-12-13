"""
logic.py  -  LOGIC tier
Classes + business rules. Raises ValidationError when a rule is broken.
The UI catches ValidationError and shows it to the user.
"""
import csv
import sqlite3
from dataclasses import dataclass

from database import Database


# ------------------------------------------------------------
# Custom exception (requirement: validation with a custom exception)
# ------------------------------------------------------------
class ValidationError(Exception):
    """Raised when user input or a business rule is broken."""


# ------------------------------------------------------------
# OOP classes (requirement: 3+ classes)
# Each class validates itself when it is created.
# ------------------------------------------------------------
@dataclass
class Student:
    name: str
    class_name: str
    id: int = None

    def __post_init__(self):
        self.name = (self.name or "").strip()
        self.class_name = (self.class_name or "").strip()
        if not self.name:
            raise ValidationError("Student name is required")
        if not self.class_name:
            raise ValidationError("Class is required")


@dataclass
class Subject:
    name: str
    max_mark: int
    id: int = None

    def __post_init__(self):
        self.name = (self.name or "").strip()
        if not self.name:
            raise ValidationError("Subject name is required")
        if self.max_mark is None or self.max_mark <= 0:
            raise ValidationError("Maximum mark must be greater than 0")


@dataclass
class Mark:
    student_id: int
    subject: Subject
    term: str
    value: float

    def __post_init__(self):
        if self.value is None:
            raise ValidationError("Mark is required")
        # BUSINESS RULE 1: mark must be between 0 and the subject maximum
        if not 0 <= self.value <= self.subject.max_mark:
            raise ValidationError(
                f"Mark must be between 0 and {self.subject.max_mark} "
                f"for {self.subject.name}")

    @property
    def grade(self):
        # BUSINESS RULE 2: grade scale  A 90+, B 80+, C 70+, D 50+, else F
        percent = self.value / self.subject.max_mark * 100
        if percent >= 90:
            return "A"
        if percent >= 80:
            return "B"
        if percent >= 70:
            return "C"
        if percent >= 50:
            return "D"
        return "F"


# ------------------------------------------------------------
# Service: connects the classes, the rules and the database
# ------------------------------------------------------------
class GradeService:
    def __init__(self, db: Database):
        self.db = db

    # ---------- students ----------
    def add_student(self, name, class_name):
        student = Student(name, class_name)               # validates
        student.id = self.db.add_student(student.name, student.class_name)
        return student

    def update_student(self, student_id, name, class_name):
        self._require_student(student_id)
        student = Student(name, class_name, student_id)   # validates
        self.db.update_student(student_id, student.name, student.class_name)
        return student

    def delete_student(self, student_id):
        self._require_student(student_id)
        self.db.delete_student(student_id)

    def search_students(self, text):
        text = (text or "").strip()
        return self.db.search_students(text) if text else self.db.list_students()

    # ---------- subjects ----------
    def add_subject(self, name, max_mark):
        subject = Subject(name, max_mark)                 # validates
        try:
            subject.id = self.db.add_subject(subject.name, int(subject.max_mark))
        except sqlite3.IntegrityError:
            raise ValidationError(f"Subject '{subject.name}' already exists")
        return subject

    # ---------- marks ----------
    def save_mark(self, student_id, subject_id, term, value):
        """Validate and save one mark. Returns the Mark (it knows its grade)."""
        self._require_student(student_id)
        subject_row = self.db.get_subject(subject_id)
        if subject_row is None:
            raise ValidationError("Please choose a subject")
        if not term:
            raise ValidationError("Please choose a term")
        # BUSINESS RULE 3 (bonus R6): marks are locked after the term is closed
        if self.db.is_term_closed(term):
            raise ValidationError(f"{term} is closed - marks are locked")

        subject = Subject(subject_row["name"], subject_row["max_mark"], subject_id)
        mark = Mark(student_id, subject, term, value)     # validates the range
        self.db.save_mark(student_id, subject_id, term, mark.value)
        return mark

    def delete_mark(self, student_id, subject_id, term):
        if self.db.is_term_closed(term):
            raise ValidationError(f"{term} is closed - marks are locked")
        if self.db.delete_mark(student_id, subject_id, term) == 0:
            raise ValidationError("No such mark to delete")

    def close_term(self, term):
        if not term:
            raise ValidationError("Please choose a term")
        self.db.close_term(term)

    # ---------- reports ----------
    def ranking(self, term, class_name=None):
        """Rank by total. Students with the same total SHARE the same rank
        (1, 2, 2, 4 ...)."""
        rows = self.db.totals_by_class(term, class_name)
        result = []
        for row in rows:
            better = sum(1 for other in rows if other["total"] > row["total"])
            result.append({"rank": better + 1, "name": row["name"],
                           "class": row["class"], "total": row["total"]})
        return result

    def report_card(self, student_id, term):
        student = self._require_student(student_id)
        lines = []
        for row in self.db.marks_for(student_id, term):
            subject = Subject(row["subject"], row["max_mark"])
            grade = Mark(student_id, subject, term, row["mark"]).grade
            lines.append({"subject": row["subject"], "mark": row["mark"],
                          "max": row["max_mark"], "grade": grade})
        total = sum(line["mark"] for line in lines)
        rank = next((r["rank"] for r in self.ranking(term)
                     if r["name"] == student["name"]), None)
        return {"student": student, "lines": lines, "total": total, "rank": rank}

    def export_ranking_csv(self, term, path, class_name=None):
        """The CSV report required by the project."""
        rows = self.ranking(term, class_name)
        if not rows:
            raise ValidationError(f"No marks found for {term}")
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Rank", "Student", "Class", "Total"])
            for r in rows:
                writer.writerow([r["rank"], r["name"], r["class"], r["total"]])
        return path

    # ---------- helper ----------
    def _require_student(self, student_id):
        student = self.db.get_student(student_id) if student_id else None
        if student is None:
            raise ValidationError("Please choose a student")
        return student
