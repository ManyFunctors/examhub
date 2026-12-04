"""Age limits as real notices word them."""
import pytest

from examhub_pipeline.documents import age_limits


@pytest.mark.parametrize("text, expected", [
    ("Age Limit: Not below 21 years and Not above 30 years as on 30.04.2025", (21, 30)),
    ("The candidate must not be below the age of 20 years and above 32 years as", (20, 32)),
    ("The age of the candidates shall not be below 17 years on the 31st December", (17, None)),
    ("Age: The applicant must have attained 21 years of age and should not be more than 32 years of age", (21, 32)),
    ("Candidates should have completed 17 years of age and the upper age limit is 22 years", (17, 22)),
    ("The age of the candidate should not exceed 56 years", (None, 56)),
    ("The candidates should be below 56 years of age", (None, 56)),
])
def test_reads_the_limit(text, expected):
    [limit] = age_limits([(1, text)])
    assert (limit["min"], limit["max"]) == expected


@pytest.mark.parametrize("text", [
    "Persons demobilized from the Army will be below 55 years of age",
    "Age: Upto 30 years 6 minutes, above 30 to 40 years 7 minutes",
    "Age 18-35 years b) Axial-length 21-26 mm",
])
def test_other_ages_are_not_the_limit(text):
    assert age_limits([(1, text)]) == []
