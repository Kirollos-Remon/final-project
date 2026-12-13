"""
app.py  -  PRESENTATION tier (Gradio, from the project catalog)
Plays the same role as gui.py in W10: it builds the screens and calls GradeService.
No SQL and no business rules here. Errors from the logic tier (ValidationError)
are shown to the user with gr.Error, success with gr.Info, warnings with gr.Warning.

Run with:  python app.py     then open http://127.0.0.1:7860
"""
import os
import tempfile

import gradio as gr

from database import Database
from service import GradeService
from models import ValidationError

# Same wiring as main.py in W10: Database -> Service -> UI
db = Database("markbook.db")
db.seed_sample_data()              # sample data is created only the first time
svc = GradeService(db)


# ------------------------------------------------------------
# Small helpers: rows for tables, choices for dropdowns
# ------------------------------------------------------------
def student_choices():
    return [(str(s), s.id) for s in svc.list_students()]      # (label, id)


def subject_choices():
    return [(str(s), s.id) for s in svc.list_subjects()]


def class_choices():
    return ["All"] + sorted(set(s.class_name for s in svc.list_students()))


def students_rows(students=None):
    students = svc.list_students() if students is None else students
    return [[s.id, s.name, s.class_name] for s in students]


def subjects_rows():
    return [[s.id, s.name, s.max_mark] for s in svc.list_subjects()]


def marks_rows(student_id, term):
    if not student_id or not term:
        return []
    marks = svc.marks_of(student_id, term)
    return [[m.subject.name, m.value, m.subject.max_mark, m.grade()] for m in marks]


def student_updates(clear=False):
    """Refresh the three student dropdowns after any change."""
    if clear:                                   # after delete: empty the selection
        update = gr.update(choices=student_choices(), value=None)
    else:
        update = gr.update(choices=student_choices())
    return update, update, update


# ------------------------------------------------------------
# Students tab
# ------------------------------------------------------------
def add_student(name, class_name):
    try:
        s = svc.add_student(name, class_name)
    except ValidationError as err:
        raise gr.Error(str(err))
    gr.Info(f"Student added: {s}")
    return (students_rows(),) + student_updates()


def update_student(sid, name, class_name):
    try:
        s = svc.update_student(sid, name, class_name)
    except ValidationError as err:
        raise gr.Error(str(err))
    gr.Info(f"Student updated: {s}")
    return (students_rows(),) + student_updates()


def delete_student(sid):
    try:
        svc.delete_student(sid)
    except ValidationError as err:
        raise gr.Error(str(err))
    gr.Info("Student deleted with all his/her marks")
    return (students_rows(),) + student_updates(clear=True)


def search_students(text):
    return students_rows(svc.search_students(text))


def fill_student_form(sid):
    """When a student is picked, copy his data into the two text boxes."""
    for s in svc.list_students():
        if s.id == sid:
            return s.name, s.class_name
    return "", ""


# ------------------------------------------------------------
# Subjects tab
# ------------------------------------------------------------
def add_subject(name, max_mark):
    if max_mark is None:
        raise gr.Error("Maximum mark is required")
    try:
        sub = svc.add_subject(name, int(max_mark))
    except ValidationError as err:
        raise gr.Error(str(err))
    gr.Info(f"Subject added: {sub}")
    return subjects_rows(), gr.update(choices=subject_choices())


# ------------------------------------------------------------
# Enter marks tab
# ------------------------------------------------------------
def save_mark(student_id, subject_id, term, value):
    if value is None:                      # the UI checks the typing, like W10
        raise gr.Error("Mark is required")
    try:
        mark = svc.save_mark(student_id, subject_id, term, value)
    except ValidationError as err:
        raise gr.Error(str(err))
    gr.Info(f"Saved. Grade: {mark.grade()}")
    if mark.grade() == "F":
        gr.Warning("This is a failing mark")
    return marks_rows(student_id, term)


def delete_mark(student_id, subject_id, term):
    try:
        svc.delete_mark(student_id, subject_id, term)
    except ValidationError as err:
        raise gr.Error(str(err))
    gr.Info("Mark deleted")
    return marks_rows(student_id, term)


def close_term(term):
    try:
        svc.close_term(term)
    except ValidationError as err:
        raise gr.Error(str(err))
    gr.Warning(f"{term} is closed. Its marks are locked.")


# ------------------------------------------------------------
# Report card tab
# ------------------------------------------------------------
def show_report(student_id, term):
    try:
        student, marks, total, rank = svc.report_card(student_id, term)
    except ValidationError as err:
        raise gr.Error(str(err))
    if not marks:
        raise gr.Error(f"No marks for this student in {term}")
    if len(svc.failed_subjects(marks)) >= 2:              # extra rule R7
        gr.Warning(f"Academic warning: {student.name} failed 2 or more subjects")
    summary = f"### {student}\n\n**Total:** {total}  |  **Rank:** {rank}"
    rows = [[m.subject.name, m.value, m.subject.max_mark, m.grade()] for m in marks]
    return summary, rows


# ------------------------------------------------------------
# Class ranking tab (+ CSV report)
# ------------------------------------------------------------
def chosen_class(class_name):
    return None if class_name in (None, "", "All") else class_name


def show_ranking(term, class_name):
    return [list(r) for r in svc.ranking(term, chosen_class(class_name))]


def export_csv(term, class_name):
    path = os.path.join(tempfile.gettempdir(), f"ranking_{term.replace(' ', '_')}.csv")
    try:
        svc.export_csv(path, term, chosen_class(class_name))
    except ValidationError as err:
        raise gr.Error(str(err))
    gr.Info("CSV report is ready. Click the file to download it.")
    return path


# ------------------------------------------------------------
# Screens
# ------------------------------------------------------------
with gr.Blocks(title="MarkBook") as demo:
    gr.Markdown("# MarkBook - School Gradebook")
    terms = svc.list_terms()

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
        st_table = gr.Dataframe(students_rows(), headers=["ID", "Name", "Class"],
                                interactive=False)

    with gr.Tab("Subjects"):
        with gr.Row():
            sub_name = gr.Textbox(label="Subject name")
            sub_max = gr.Number(label="Maximum mark", value=100)
            btn_sub = gr.Button("Add subject", variant="primary")
        sub_table = gr.Dataframe(subjects_rows(), headers=["ID", "Name", "Max mark"],
                                 interactive=False)

    with gr.Tab("Enter marks"):
        with gr.Row():
            m_student = gr.Dropdown(student_choices(), label="Student")
            m_subject = gr.Dropdown(subject_choices(), label="Subject")
            m_term = gr.Dropdown(terms, label="Term", value=terms[0] if terms else None)
            m_value = gr.Number(label="Mark")
        with gr.Row():
            btn_save = gr.Button("Save mark", variant="primary")
            btn_mdel = gr.Button("Delete mark")
            btn_close = gr.Button("Close term", variant="stop")
        m_table = gr.Dataframe(headers=["Subject", "Mark", "Max", "Grade"],
                               interactive=False)

    with gr.Tab("Report card"):
        with gr.Row():
            r_student = gr.Dropdown(student_choices(), label="Student")
            r_term = gr.Dropdown(terms, label="Term", value=terms[0] if terms else None)
            btn_report = gr.Button("Show report card", variant="primary")
        r_summary = gr.Markdown()
        r_table = gr.Dataframe(headers=["Subject", "Mark", "Max", "Grade"],
                               interactive=False)

    with gr.Tab("Class ranking"):
        with gr.Row():
            k_term = gr.Dropdown(terms, label="Term", value=terms[0] if terms else None)
            k_class = gr.Dropdown(class_choices(), label="Class", value="All")
            btn_rank = gr.Button("Show ranking", variant="primary")
            btn_csv = gr.Button("Export CSV")
        k_table = gr.Dataframe(headers=["Rank", "Student", "Class", "Total"],
                               interactive=False)
        k_file = gr.File(label="CSV report")

    # ---- wiring: which button calls which function ----
    student_boxes = [st_pick, m_student, r_student]
    btn_add.click(add_student, [st_name, st_class], [st_table] + student_boxes)
    btn_upd.click(update_student, [st_pick, st_name, st_class], [st_table] + student_boxes)
    btn_del.click(delete_student, [st_pick], [st_table] + student_boxes)
    btn_search.click(search_students, [st_search], [st_table])
    st_pick.change(fill_student_form, [st_pick], [st_name, st_class])

    btn_sub.click(add_subject, [sub_name, sub_max], [sub_table, m_subject])

    btn_save.click(save_mark, [m_student, m_subject, m_term, m_value], [m_table])
    btn_mdel.click(delete_mark, [m_student, m_subject, m_term], [m_table])
    btn_close.click(close_term, [m_term], None)
    m_student.change(marks_rows, [m_student, m_term], [m_table])
    m_term.change(marks_rows, [m_student, m_term], [m_table])

    btn_report.click(show_report, [r_student, r_term], [r_summary, r_table])
    btn_rank.click(show_ranking, [k_term, k_class], [k_table])
    btn_csv.click(export_csv, [k_term, k_class], [k_file])


if __name__ == "__main__":
    demo.launch()
