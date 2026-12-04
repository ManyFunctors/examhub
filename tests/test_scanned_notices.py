"""Scans get their turn, and raised ordinals do not hide dates."""
from examhub_pipeline.crawl import ingest
from examhub_pipeline.extract import fix_ordinals


def test_ocr_ordinals():
    assert fix_ordinals('up to 09™ November 2026') == 'up to 09 November 2026'
    assert fix_ordinals('on 19*, 22" and 27% December 2026').endswith('and 27 December 2026')
    assert fix_ordinals('minimum 55% marks') == 'minimum 55% marks'


def notice(i, title, day):
    return {"id": i, "exam": "x", "title": title, "url": f"https://nta.ac.in/{i}.pdf", "published": day,
            "doc_type": "notification"}


def test_a_scan_is_not_starved_by_newer_notices_on_its_host():
    new = [notice(f"n{i}", "Public notice", "2026-12-01") | {"exam": f"e{i}"} for i in range(9)]
    scan = notice("old", "Extension of last date", "2026-10-01")
    picked = ingest.select([*new, scan], {"old": {"status": "needs_ocr"}}, limit=30, recent_days=None)
    assert picked[0]["id"] == "old" and len(picked) == 4
