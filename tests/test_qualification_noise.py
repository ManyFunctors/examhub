"""Eligibility keeps what is required, not how to prove it."""
import pytest

from examhub_pipeline.documents import qualifications


@pytest.mark.parametrize("text", [
    "Candidates are required to upload all documents including educational qualification certificates",
    "The candidates must fulfil all the eligibility criteria before applying for this post",
    "Eligibility criteria and other details are available in the Prospectus of the examination",
    "Code Number Educational qualification",
])
def test_instructions_and_headings_are_dropped(text):
    assert qualifications([(1, text)]) == ([], [])


def test_a_requirement_is_kept():
    clauses, levels = qualifications([(1, "Essential qualification: Bachelor's degree with 60% marks")])
    assert len(clauses) == 1 and levels == ["Graduate"]
