"""A date that contradicts the record's others is not written."""
import datetime as dt

from examhub_pipeline import record


def rec():
    return {"dates": {"application": {"from": dt.date(2026, 8, 12), "to": "unknown", "status": "confirmed",
                                      "change": "none", "changed_from": "none"},
                      "stages": [{"stage_number": 1, "stage_format": "written"}]}}


def test_a_deadline_before_the_opening_is_refused():
    r = rec()
    assert record.set_value(r, "registration_deadline", "2026-07-01") is None
    assert r == rec()


def test_an_exam_before_applications_open_is_refused():
    assert record.set_value(rec(), "exam_date", "2026-07-01") is None


def test_dates_in_order_are_written():
    r = rec()
    assert record.set_value(r, "registration_deadline", "2026-09-06")
    assert record.set_value(r, "exam_date", "2026-11-01")
    assert record.date_conflicts(r) == set()
