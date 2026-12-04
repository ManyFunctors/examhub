"""Merging one exam's two files: what merges, what is kept, what stops a merge."""

import datetime as dt

import pytest

from examhub_pipeline import dedupe


def rec(slug, **kw):
    r = {"title": "CAT 2026", "title_official": "Common Admission Test, 2026", "slug": slug,
         "title_aliases": ["CAT"], "exam_id": "in-cat", "cycle": "2026",
         "dates": {"application": {"from": dt.date(2026, 8, 3), "to": "not_announced", "status": "confirmed"}},
         "fee": {"rows": [{"fee_category": "all", "fee_rupees": "not_announced"}]},
         "links": {"link_apply": "https://iimcat.ac.in/", "documents": []},
         "provenance": {"evidence": []}}
    r.update(kw)
    return r


def test_the_merge_keeps_every_fact_of_both():
    a = rec("mgt-cat-2026")
    b = rec("d5-cat-2026", title="Common Admission Test (CAT) 2026",
            dates={"application": {"from": dt.date(2026, 8, 3), "to": dt.date(2026, 9, 22), "status": "confirmed"}},
            fee={"rows": [{"fee_category": "General", "fee_rupees": 2700}]},
            links={"link_apply": "https://iimcat.ac.in/register", "documents": [{"document_url": "https://iimcat.ac.in/n.pdf"}]},
            provenance={"evidence": [{"evidence_words": "registration 2026-08-03 to 2026-09-22"}]})
    m = dedupe.merge(a, b)
    assert m["dates"]["application"]["to"] == dt.date(2026, 9, 22)
    assert m["fee"]["rows"] == [{"fee_category": "General", "fee_rupees": 2700}]
    assert m["links"]["link_apply"] == "https://iimcat.ac.in/register"
    assert m["title_aliases"] == ["CAT", "Common Admission Test (CAT) 2026"]
    assert m["aliases"] == ["/exams/d5-cat-2026/"]
    assert m["slug"] == "mgt-cat-2026"
    assert not dedupe.lost(m, a) and not dedupe.lost(m, b)


def test_two_different_facts_stop_the_merge():
    a = rec("a", dates={"application": {"from": dt.date(2026, 1, 11), "to": dt.date(2026, 1, 31), "status": "confirmed"}})
    b = rec("b", dates={"application": {"from": dt.date(2026, 1, 11), "to": dt.date(2026, 3, 19), "status": "confirmed"}})
    with pytest.raises(dedupe.Conflict):
        dedupe.merge(a, b)


def test_links_on_two_sites_stop_the_merge():
    with pytest.raises(dedupe.Conflict):
        dedupe.merge(rec("a"), rec("b", links={"link_apply": "https://xatonline.in/registration", "documents": []}))


def test_omr_is_the_narrower_pen_and_paper():
    assert dedupe._merge("pen_paper", "omr", "dates.stages.stage_mode") == "omr"


def test_subject_papers_belong_to_the_exams_one_record():
    def named(slug, official):
        return rec(slug, title_official=official, bodies=[{"body": "in-nta", "body_role": "conducts"}])

    recs = {
        "tch.md": named("tch", "UGC National Eligibility Test, December 2026 cycle"),
        "eng.md": named("eng", "UGC National Eligibility Test, December 2026 cycle: English paper"),
        "lib.md": named("lib", "UGC National Eligibility Test, December 2026 cycle: Library and Information Science paper"),
    }
    assert dedupe.papers(recs) == [("tch.md", ["eng.md", "lib.md"])]
    assert dedupe.families(recs) == []  # not an exam of its own, so not a family of parts


def test_a_different_exam_with_a_longer_name_is_not_a_paper():
    recs = {"a.md": rec("a", title_official="Combined Test, 2026"),
            "b.md": rec("b", title_official="Combined Test, 2026: English", exam_id="in-other")}
    assert dedupe.papers(recs) == []


def test_a_kept_record_with_aliases_still_gets_the_removed_pages_url():
    keep = rec("tch", aliases=["/exams/old-name/"])
    other = rec("eng")
    merged = dedupe.merge(keep, other)
    assert merged["aliases"] == ["/exams/old-name/", "/exams/eng/"]


def test_a_document_heading_page_redirects_to_the_exam_holding_its_document():
    docs = {"documents": [{"document_url": "https://x.in/b.pdf"}]}
    real = rec("ceed", links=docs)
    junk = rec("brochure", title_official="Information Brochure", exam_id="unknown", links=docs)
    orphan = rec("scribe", title_official="services of a scribe", exam_id="unknown",
                 links={"documents": [{"document_url": "https://x.in/other.pdf"}]})
    recs = {"ceed.md": real, "brochure.md": junk, "scribe.md": orphan}
    assert dedupe.headings(recs) == [("brochure.md", "ceed.md")]


@pytest.mark.parametrize("title, heading", [
    ("Information Brochure", True), ("services of a scribe", True),
    ("CLAT 2027 Press Release — Click to read", True),
    ("CEED 2027", False), ("Scribe Recruitment 2027", False)])
def test_document_headings_are_told_from_exam_names(title, heading):
    assert bool(dedupe.DOCUMENT_HEADING.search(title)) is heading
