"""
app.py  -  UI tier (Gradio)
Only builds screens and calls GradeService. No SQL and no rules here.
Run with:  python app.py   then open http://127.0.0.1:7860
"""
import functools
import os
import sqlite3
import tempfile

import gradio as gr

from database import Database
from logic import GradeService, ValidationError

db = Database("markbook.db")
db.seed_sample_data()            # fills sample data only the first time
service = GradeService(db)


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------
def handle_errors(func):
    """Turn ValidationError / database errors into a red gr.Error popup."""
    @functools.wraps(func)          # keep the original function name
    def wrapper(*args):
        try:
            return func(*args)
        except ValidationError as e:
            raise gr.Error(str(e))
        except sqlite3.Error as e:
            raise gr.Error(f"Database error: {e}")
    return wrapper


def student_choices():
    return [(f"{s['name']} ({s['class']})", s["id"]) for s in db.list_students()]


def subject_choices():
    return [(f"{s['name']} (max {s['max_mark']})", s["id"]) for s in db.list_subjects()]


def term_choices():
    return [t["name"] for t in db.list_terms()]


def students_table(rows=None):
    rows = db.list_students() if rows is None else rows
    return [[r["id"], r["name"], r["class"]] for r in rows]


def subjects_table():
    return [[r["id"], r["name"], r["max_mark"]] for r in db.list_subjects()]


def marks_table(student_id, term):
    """Rows (subject, mark, max, grade) shown under the mark-entry form."""
    if not student_id or not term:
        return []
    card = service.report_card(student_id, term)
    return [[l["subject"], l["mark"], l["max"], l["grade"]] for l in card["lines"]]


# ------------------------------------------------------------
# Students tab handlers
# ------------------------------------------------------------
@handle_errors
def add_student(name, class_name):
    student = service.add_student(name, class_name)
    gr.Info(f"Student '{student.name}' added")
    return students_table(), gr.update(choices=student_choices()), \
        gr.update(choices=student_choices()), gr.update(choices=student_choices())


@handle_errors
def update_student(student_id, name, class_name):
    student = service.update_student(student_id, name, class_name)
    gr.Info(f"Student '{student.name}' updated")
    return students_table(), gr.update(choices=student_choices()), \
        gr.update(choices=student_choices()), gr.update(choices=student_choices())


@handle_errors
def delete_student(student_id):
    service.delete_student(student_id)
    gr.Info("Student deleted (and all his/her marks)")
    return students_table(), gr.update(choices=student_choices(), value=None), \
        gr.update(choices=student_choices(), value=None), \
        gr.update(choices=student_choices(), value=None)


@handle_errors
def search_students(text):
    return students_table(service.search_students(text))


def fill_student_form(student_id):
    """When a student is picked, copy his data into the text boxes."""
    student = db.get_student(student_id) if student_id else None
    return (student["name"], student["class"]) if student else ("", "")


# ------------------------------------------------------------
# Subjects tab handlers
# ------------------------------------------------------------
@handle_errors
def add_subject(name, max_mark):
    subject = service.add_subject(name, max_mark)
    gr.Info(f"Subject '{subject.name}' added")
    return subjects_table(), gr.update(choices=subject_choices())


# ------------------------------------------------------------
# Marks tab handlers
# ------------------------------------------------------------
@handle_errors
def save_mark(student_id, subject_id, term, value):
    mark = service.save_mark(student_id, subject_id, term, value)
    gr.Info(f"Saved. Grade: {mark.grade}")
    if mark.grade == "F":
        gr.Warning(f"{mark.subject.name}: this is a failing mark")
    return marks_table(student_id, term)


@handle_errors
def delete_mark(student_id, subject_id, term):
    service.delete_mark(student_id, subject_id, term)
    gr.Info("Mark deleted")
    return marks_table(student_id, term)


@handle_errors
def show_marks(student_id, term):
    return marks_table(student_id, term)


# ------------------------------------------------------------
# Report card tab handler
# ------------------------------------------------------------
@handle_errors
def show_report_card(student_id, term):
    card = service.report_card(student_id, term)
    if not card["lines"]:
        raise ValidationError(f"No marks for this student in {term}")
    s = card["student"]
    header = (f"### {s['name']} - Class {s['class']}\n\n"
              f"**Total:** {card['total']}  |  **Rank:** {card['rank']}")
    rows = [[l["subject"], l["mark"], l["max"], l["grade"]] for l in card["lines"]]
    # academic warning: failing two or more subjects (extra rule R7)
    fails = sum(1 for l in card["lines"] if l["grade"] == "F")
    if fails >= 2:
        gr.Warning(f"Academic warning: {s['name']} failed {fails} subjects")
    return header, rows


# ------------------------------------------------------------
# Ranking tab handlers
# ------------------------------------------------------------
@handle_errors
def show_ranking(term, class_name):
    class_name = None if class_name in (None, "", "All") else class_name
    rows = service.ranking(term, class_name)
    table = [[r["rank"], r["name"], r["class"], r["total"]] for r in rows]
    averages = [[a["subject"], a["average"], a["max_mark"]]
                for a in db.subject_averages(term)]
    return table, averages


@handle_errors
def export_csv(term, class_name):
    class_name = None if class_name in (None, "", "All") else class_name
    path = os.path.join(tempfile.gettempdir(), f"ranking_{term.replace(' ', '_')}.csv")
    service.export_ranking_csv(term, path, class_name)
    gr.Info("CSV report is ready - click the file to download")
    return path


# ------------------------------------------------------------
# Terms tab handler
# ------------------------------------------------------------
@handle_errors
def close_term(term):
    service.close_term(term)
    gr.Warning(f"{term} is now closed. Its marks are locked.")
    return [[t["name"], "Closed" if t["closed"] else "Open"] for t in db.list_terms()]


def terms_table():
    return [[t["name"], "Closed" if t["closed"] else "Open"] for t in db.list_terms()]


# ------------------------------------------------------------
# Screens
# ------------------------------------------------------------
with gr.Blocks(title="MarkBook") as demo:
    gr.Markdown("# MarkBook - School Gradebook")

    with gr.Tab("Students"):
        with gr.Row():
            st_pick = gr.Dropdown(student_choices(), label="Pick a student (to update / delete)")
            st_name = gr.Textbox(label="Name")
            st_class = gr.Textbox(label="Class")
        with gr.Row():
            btn_add = gr.Button("Add", variant="primary")
            btn_upd = gr.Button("Update")
            btn_del = gr.Button("Delete", variant="stop")
        with gr.Row():
            st_search = gr.Textbox(label="Search by name or class")
            btn_search = gr.Button("Search")
        st_table = gr.Dataframe(students_table(), headers=["ID", "Name", "Class"],
                                interactive=False)

    with gr.Tab("Subjects"):
        with gr.Row():
            sub_name = gr.Textbox(label="Subject name")
            sub_max = gr.Number(label="Maximum mark", value=100)
            btn_sub = gr.Button("Add subject", variant="primary")
        sub_table = gr.Dataframe(subjects_table(), headers=["ID", "Name", "Max mark"],
                                 interactive=False)

    with gr.Tab("Enter marks"):
        with gr.Row():
            m_student = gr.Dropdown(student_choices(), label="Student")
            m_subject = gr.Dropdown(subject_choices(), label="Subject")
            m_term = gr.Dropdown(term_choices(), label="Term", value="Term 1")
            m_value = gr.Number(label="Mark")
        with gr.Row():
            btn_save = gr.Button("Save mark", variant="primary")
            btn_mdel = gr.Button("Delete mark", variant="stop")
        m_table = gr.Dataframe(headers=["Subject", "Mark", "Max", "Grade"],
                               interactive=False, label="Marks of this student in this term")

    with gr.Tab("Report card"):
        with gr.Row():
            r_student = gr.Dropdown(student_choices(), label="Student")
            r_term = gr.Dropdown(term_choices(), label="Term", value="Term 1")
            btn_report = gr.Button("Show report card", variant="primary")
        r_header = gr.Markdown()
        r_table = gr.Dataframe(headers=["Subject", "Mark", "Max", "Grade"], interactive=False)

    with gr.Tab("Class ranking"):
        with gr.Row():
            k_term = gr.Dropdown(term_choices(), label="Term", value="Term 1")
            k_class = gr.Dropdown(["All"] + db.list_classes(), label="Class", value="All")
            btn_rank = gr.Button("Show ranking", variant="primary")
            btn_csv = gr.Button("Export CSV")
        k_table = gr.Dataframe(headers=["Rank", "Student", "Class", "Total"], interactive=False)
        k_file = gr.File(label="CSV report")
        gr.Markdown("**Subject averages**")
        k_avg = gr.Dataframe(headers=["Subject", "Average", "Max"], interactive=False)

    with gr.Tab("Terms"):
        t_term = gr.Dropdown(term_choices(), label="Term to close", value="Term 1")
        btn_close = gr.Button("Close term (locks its marks)", variant="stop")
        t_table = gr.Dataframe(terms_table(), headers=["Term", "Status"], interactive=False)

    # ---- wiring: which button calls which function ----
    student_dropdowns = [st_pick, m_student, r_student]
    st_outputs = [st_table] + student_dropdowns
    btn_add.click(add_student, [st_name, st_class], st_outputs)
    btn_upd.click(update_student, [st_pick, st_name, st_class], st_outputs)
    btn_del.click(delete_student, [st_pick], st_outputs)
    btn_search.click(search_students, [st_search], [st_table])
    st_pick.change(fill_student_form, [st_pick], [st_name, st_class])

    btn_sub.click(add_subject, [sub_name, sub_max], [sub_table, m_subject])

    btn_save.click(save_mark, [m_student, m_subject, m_term, m_value], [m_table])
    btn_mdel.click(delete_mark, [m_student, m_subject, m_term], [m_table])
    m_student.change(show_marks, [m_student, m_term], [m_table])
    m_term.change(show_marks, [m_student, m_term], [m_table])

    btn_report.click(show_report_card, [r_student, r_term], [r_header, r_table])
    btn_rank.click(show_ranking, [k_term, k_class], [k_table, k_avg])
    btn_csv.click(export_csv, [k_term, k_class], [k_file])
    btn_close.click(close_term, [t_term], [t_table])


if __name__ == "__main__":
    demo.launch()
