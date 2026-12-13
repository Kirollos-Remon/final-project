-- ============================================================
-- MarkBook - database schema (SQLite)
-- Step 2: Design DB  |  4 tables: terms, students, subjects, marks
-- ============================================================

-- Make SQLite enforce foreign keys (it is OFF by default)
PRAGMA foreign_keys = ON;

-- Terms: a term can be closed so its marks get locked (rule R6)
CREATE TABLE IF NOT EXISTS terms (
    name   TEXT PRIMARY KEY,
    closed INTEGER NOT NULL DEFAULT 0 CHECK (closed IN (0, 1))
);

CREATE TABLE IF NOT EXISTS students (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    class TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS subjects (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL UNIQUE,
    max_mark INTEGER NOT NULL CHECK (max_mark > 0)
);

-- Marks: one row per (student, subject, term)
CREATE TABLE IF NOT EXISTS marks (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    term       TEXT    NOT NULL,
    mark       REAL    NOT NULL CHECK (mark >= 0),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
    FOREIGN KEY (term)       REFERENCES terms(name),
    -- same student cannot have two marks for the same subject in the same term
    UNIQUE (student_id, subject_id, term)
);
