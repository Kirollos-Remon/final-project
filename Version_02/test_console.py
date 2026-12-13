"""
test_console.py  -  tests the Logic + Data tiers WITHOUT any window (like W10).
Run with:  python test_console.py
Uses ":memory:" so your real markbook.db is never touched.
"""
from database import Database
from service import GradeService
from models import ValidationError


def make_service():
    db = Database(":memory:")
    db.add_term("Term 1")
    db.add_subject("Math", 100)
    return GradeService(db)


# ---- Test 1: BAD INPUT - mark above the subject maximum ----
def test_mark_105_rejected():
    svc = make_service()
    s = svc.add_student("Ali", "5A")
    try:
        svc.save_mark(s.id, 1, "Term 1", 105)
    except ValidationError as e:
        print("   Error:", e)
        return True
    return False


# ---- Test 2: 90 out of 100 must give grade A ----
def test_90_gives_A():
    svc = make_service()
    s = svc.add_student("Mona", "5A")
    mark = svc.save_mark(s.id, 1, "Term 1", 90)
    return mark.grade() == "A"


# ---- Test 3: tied totals share the same rank (1, 2, 2, 4) ----
def test_tied_totals_share_rank():
    svc = make_service()
    for name, total in (("Salma", 95), ("Ali", 80), ("Omar", 80), ("Nour", 60)):
        s = svc.add_student(name, "5A")
        svc.save_mark(s.id, 1, "Term 1", total)
    ranks = {r[1]: r[0] for r in svc.ranking("Term 1")}
    print("   ranks:", ranks)
    return ranks == {"Salma": 1, "Ali": 2, "Omar": 2, "Nour": 4}


# ---- Bonus test: a closed term locks its marks ----
def test_bonus_closed_term_locks_marks():
    svc = make_service()
    s = svc.add_student("Hana", "5A")
    svc.close_term("Term 1")
    try:
        svc.save_mark(s.id, 1, "Term 1", 70)
    except ValidationError as e:
        print("   Error:", e)
        return True
    return False


if __name__ == "__main__":
    tests = [test_mark_105_rejected, test_90_gives_A,
             test_tied_totals_share_rank, test_bonus_closed_term_locks_marks]
    passed = 0
    for t in tests:
        ok = t()
        print(("PASS" if ok else "FAIL"), "-", t.__name__)
        passed += ok
    print(f"\n{passed}/{len(tests)} tests passed")
