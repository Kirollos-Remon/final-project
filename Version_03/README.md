# MarkBook - School Gradebook Information System

A 3-tier information system (Python + SQLite + Gradio web UI).
Teachers enter student marks; the system converts them to grades, builds report cards,
ranks the class and exports a CSV report.

The data and logic tiers follow the Week 10 capstone structure
(`database.py`, `models.py`, `service.py`). The UI tier uses Gradio, as in the project catalog.

## Architecture

| File | Tier | Contains |
|------|------|----------|
| `schema.sql` | Data | The 4 tables, keys and constraints |
| `database.py` | Data | `class Database`: SQL only, `?` parameters |
| `models.py` | Logic | `Student`, `Subject`, `Mark`, `ValidationError` |
| `service.py` | Logic | `GradeService`: use cases and business rules |
| `app.py` | Presentation | Gradio screens (same role as `gui.py` in W10) and entry point |
| `test_console.py` | Test | Console tests (no UI needed) |
| `markbook.db` | Data | Created automatically on first run |

Rules between tiers: the UI never writes SQL, the logic tier never imports Gradio or Tkinter,
the data tier has no business rules, and errors travel upward as `ValidationError`.

## Database (SQLite)

4 related tables: `terms`, `students`, `subjects`, `marks`.
`marks` has two foreign keys (student, subject), `CHECK (mark >= 0)` and
`UNIQUE (student_id, subject_id, term)`. `subjects.max_mark` has `CHECK (max_mark > 0)`.

## Business rules (logic tier)

1. A mark must be between 0 and the subject maximum.
2. Grade scale: A 90%+, B 80%+, C 70%+, D 50%+, otherwise F.
3. Ranking by total; equal totals share the same rank (1, 2, 2, 4).
4. Extra R6: marks are locked after a term is closed.
5. Extra R7: academic warning when a student fails 2 or more subjects.

## Features

- CRUD: add / view / update / delete / search students; add subjects; save / delete marks
- Report card per student, class ranking per term and class
- CSV report: class ranking (Export CSV button)
- Errors: `try/except` with the custom `ValidationError`, shown with `gr.Error`; success with `gr.Info`; warnings with `gr.Warning`

## How to run

```
pip install -r requirements.txt
python app.py              # then open http://127.0.0.1:7860
python test_console.py     # console tests
```

Sample data (10 students, 4 subjects, 2 terms) is created the first time.

## Console tests

1. Mark 105 is rejected (bad input)
2. Mark 90 gives grade A
3. Tied totals share the same rank
4. (Bonus) a closed term locks its marks

## Diagrams

Use Case, Activity, Sequence and Data Flow diagrams are in the `diagrams/` folder.

## Team

- Kirollos Remon: database, logic, tests
- (friend name): UI, diagrams, demo
