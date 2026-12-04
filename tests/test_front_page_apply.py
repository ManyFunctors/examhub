"""A body's front page must not hand one recruitment's form to another exam."""
from examhub_pipeline import links

FRONT, FORM = "https://www.ibps.in/", "https://ibpsreg.ibps.in/other26/"


class Cat:
    exams: dict = {}
    bodies: dict = {}


def run(form_text, apply="unknown"):
    rec = {"title": "IBPS PO 2026", "links": {"link_official_page": FRONT, "link_apply": apply, "documents": []}}
    checks = {FRONT: {"state": "ok", "kind": "page", "apply_links": [FORM]},
              FORM: {"state": "ok", "kind": "portal", "title": "", "text": form_text}}
    links.fix(rec, Cat(), checks)
    return rec["links"]["link_apply"]


def test_another_recruitments_form_is_not_taken_or_kept():
    text = "Recruitment of Officers in Grade A: 2026"
    assert run(text) == "unknown"
    assert run(text, apply=FORM) == "unknown"


def test_a_general_login_and_the_exams_own_form_are_taken():
    assert run("Candidate login. Register here") == FORM
    assert run("IBPS PO: recruitment of Probationary Officers") == FORM
