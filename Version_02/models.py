"""
models.py  -  LOGIC tier (the classes)
Student, Subject, Mark + our custom exception ValidationError.
Every class validates itself when it is created (like Student in W10).
No tkinter and no SQL in this file.
"""


class ValidationError(Exception):
    """Raised when the input or a business rule is wrong (W6: custom exception)."""
    pass


class Student:
    def __init__(self, name, class_name, sid=None):
        self.id = sid
        self.name = name.strip()
        self.class_name = class_name.strip()
        self.validate()

    def validate(self):
        if not self.name:
            raise ValidationError("Name is required")
        if not self.class_name:
            raise ValidationError("Class is required")

    def __str__(self):
        return f"{self.name} ({self.class_name})"


class Subject:
    def __init__(self, name, max_mark, sid=None):
        self.id = sid
        self.name = name.strip()
        self.max_mark = max_mark
        self.validate()

    def validate(self):
        if not self.name:
            raise ValidationError("Subject name is required")
        if self.max_mark <= 0:
            raise ValidationError("Maximum mark must be greater than 0")

    def __str__(self):
        return f"{self.name} (max {self.max_mark})"


class Mark:
    def __init__(self, student_id, subject, term, value):
        self.student_id = student_id
        self.subject = subject          # a Subject object
        self.term = term
        self.value = value
        self.validate()

    def validate(self):
        # BUSINESS RULE 1: mark must be between 0 and the subject maximum
        if not 0 <= self.value <= self.subject.max_mark:
            raise ValidationError(
                f"Mark must be 0-{self.subject.max_mark} for {self.subject.name}")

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

    def __str__(self):
        return f"{self.subject.name}: {self.value} ({self.grade()})"
