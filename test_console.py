"""
test_console.py  -  run with:  python test_console.py
3 required console tests (one is a bad input) + 1 bonus test.
Uses a temporary in-memory database, so your real data is never touched.
"""
from database import Database
from logic import GradeService, ValidationError


def make_service():
    db = Database(":memory:")
    db.add_term("Term 1")
    db.add_subject("Math", 100)
    service = GradeService(db)
    return db, service


def test_mark_105_rejected():
    """BAD INPUT: a mark above the subject maximum must be rejected."""
    db, service = make_service()
    student = service.add_student("Ali", "5A")
    try:
        service.save_mark(student.id, 1, "Term 1", 105)
    except ValidationError as e:
        print("   error message:", e)
        return True
    return False


def test_90_gives_A():
    """A mark of 90 out of 100 must give grade A."""
    db, service = make_service()
    student = service.add_student("Mona", "5A")
    mark = service.save_mark(student.id, 1, "Term 1", 90)
    return mark.grade == "A"


def test_tied_totals_share_rank_2():
    """Two students with the same total share rank 2 (ranks: 1, 2, 2, 4)."""
    db, service = make_service()
    totals = {"Salma": 95, "Ali": 80, "Omar": 80, "Nour": 60}
    for name, total in totals.items():
        student = service.add_student(name, "5A")
        service.save_mark(student.id, 1, "Term 1", total)
    ranks = {r["name"]: r["rank"] for r in service.ranking("Term 1")}
    print("   ranks:", ranks)
    return ranks == {"Salma": 1, "Ali": 2, "Omar": 2, "Nour": 4}


def test_bonus_closed_term_locks_marks():
    """BONUS: after the term is closed, saving a mark is rejected."""
    db, service = make_service()
    student = service.add_student("Hana", "5A")
    service.close_term("Term 1")
    try:
        service.save_mark(student.id, 1, "Term 1", 70)
    except ValidationError as e:
        print("   error message:", e)
        return True
    return False


if __name__ == "__main__":
    tests = [test_mark_105_rejected, test_90_gives_A,
             test_tied_totals_share_rank_2, test_bonus_closed_term_locks_marks]
    passed = 0
    for test in tests:
        print(f"Running {test.__name__}: {test.__doc__}")
        ok = test()
        print("   ->", "PASS" if ok else "FAIL")
        passed += ok
    print(f"\n{passed}/{len(tests)} tests passed")
    raise SystemExit(0 if passed == len(tests) else 1)
