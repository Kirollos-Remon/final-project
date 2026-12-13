# MarkBook - School Gradebook Information System

A small 3-tier information system: teachers enter student marks, and the system
converts them to grades, builds report cards, ranks the class and exports a CSV report.

## Architecture (3 tiers, separate files)

| Tier | File | Job |
|------|------|-----|
| UI (Gradio) | `app.py` | Screens, buttons, `gr.Info` / `gr.Warning` / `gr.Error` messages |
| Logic | `logic.py` | Classes `Student`, `Subject`, `Mark`, `GradeService`, `ValidationError`, business rules |
| Data | `database.py` + `schema.sql` | SQLite tables and all SQL queries |

## Database (SQLite)

4 related tables: `terms`, `students`, `subjects`, `marks`.
`marks` has two foreign keys (student, subject), `CHECK (mark >= 0)` and
`UNIQUE (student_id, subject_id, term)`. `subjects.max_mark` has `CHECK (max_mark > 0)`.

## Business rules (in `logic.py`)

1. A mark must be between 0 and the subject maximum.
2. Grade scale: A 90%+, B 80%+, C 70%+, D 50%+, otherwise F.
3. Ranking by total; students with the same total share the same rank (1, 2, 2, 4).
4. Bonus: marks are locked after a term is closed.
5. Bonus: academic warning when a student fails 2 or more subjects.

## Features

- CRUD: add / view / update / delete / search students, add subjects, save / delete marks
- Report card per student, class ranking, subject averages
- CSV report: class ranking (`Export CSV` button)
- Error handling: `try/except` + `ValidationError`, shown with `gr.Error`; success with `gr.Info`

## How to run

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
pip install -r requirements.txt
python app.py                        # open http://127.0.0.1:7860
```

Sample data (10 students, 4 subjects, 2 terms) is created automatically the first time.

## Console tests

```bash
python test_console.py
```

1. Mark 105 is rejected (bad input)
2. Mark 90 gives grade A
3. Tied totals share the same rank
4. (Bonus) closed term locks marks

## Diagrams

Use Case, Activity, Sequence and Data Flow diagrams are in the `diagrams/` folder.

## Team

- Kirollos Remon - database, data tier, logic tier, tests
- (friend name) - UI, diagrams, README, demo
