"""A year beside the word "vacancies" is not a number of posts."""
import pytest

from examhub_pipeline import candidates


def counts(text):
    return [c.value for c in candidates.find_candidates(text, source_url="https://x.in/a.pdf")
            if c.field == "vacancies"]


@pytest.mark.parametrize("text", [
    "RECRUITMENT OF CLERKS IN PARTICIPATING BANKS (Vacancies of 2027-28)",
    "A considerable number of vacancies 2026:CGHC:44352 were considered.",
    "Provisional allotment for the vacancies 2025-26 is complete."])
def test_years_are_not_counts(text):
    assert counts(text) == []


@pytest.mark.parametrize("text, number", [("Total number of vacancies: 2027", "2027"), ("DISTRIBUTION OF VACANCIES:425", "425")])
def test_real_counts_are_kept(text, number):
    assert number in counts(text)
