"""One file behind a link that changes on every load is one notice."""
import base64

from examhub_pipeline.crawl.adapters import notice_id


def link(number, expiry, signature):
    token = base64.b64encode(f"{number}|{expiry}".encode()).decode().replace("=", "%3D")
    return f"https://x.in/view.php?token={token}.{signature * 64}"


def test_a_new_token_for_the_same_file_keeps_the_id():
    assert notice_id(link(29, 1792876008, "a")) == notice_id(link(29, 1793906542, "b"))


def test_two_files_stay_apart():
    assert notice_id(link(29, 1792876008, "a")) != notice_id(link(30, 1792876008, "a"))


def test_an_ordinary_token_is_identity():
    assert notice_id("https://x.in/v?token=abc") != notice_id("https://x.in/v?token=abd")
