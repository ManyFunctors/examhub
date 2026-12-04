"""Only the fee to apply is a fee; cases taken from real notices."""
import pytest

from examhub_pipeline.documents import application_fees


@pytest.mark.parametrize("amount, raw", [
    (1, "2 Payment of examination fee with a fine of ₹1 000/ , - 17 11 2026"),
    (1000, "WITH LATE FEE Rs .1000/ - 28 03 2026"),
    (7500, "Tuition Fee 7500/- Per semester"),
    (65000000, "MD General Medicine USD 6645000 INR 65000000"),
    (100, "Parent(s) on a ₹100 Non-Judicial Stamp Paper"),
    (335, "Candidates who wish to obtain a print out of their Answer sheets"),
    (50, "a rebate of Rs.50/- per each additional Post applied for")])
def test_other_charges_are_dropped(amount, raw):
    assert application_fees([{"amount": amount, "raw": raw}]) == []


@pytest.mark.parametrize("amount, raw", [
    (0, "SC/ST/PwBD NIL"), (300, "General/OBC/EWS Rs.300/-"),
    (2550, "Pay the SNAP registration fee of INR 2550 per test")])
def test_application_fees_are_kept(amount, raw):
    assert len(application_fees([{"amount": amount, "raw": raw}])) == 1
