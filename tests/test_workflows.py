"""A crawl that fails must fail its run, or nobody hears of it."""
from pathlib import Path

WORKFLOWS = Path(__file__).parents[1] / ".github" / "workflows"


def test_no_crawl_swallows_its_exit_code():
    for path in WORKFLOWS.glob("*.yml"):
        if path.name == "probe-feeds.yml":  # a manual diagnostic, read by eye
            continue
        text = path.read_text().replace("\\\n", " ")
        bad = [line for line in text.splitlines() if "scrapy crawl" in line and "|| true" in line]
        assert not bad, f"{path.name}: {bad}"
