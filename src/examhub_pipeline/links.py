"""The official page is the exam's page, the apply link is where candidates apply, and
the documents are its files: each link placed by what it is, not by what its address looks like.

What each link is comes from ``scrapy crawl links`` (``data/harvest/link-check.jsonl``,
see crawl/linkcheck.py): a file, a portal (a login or application form), or a page,
with the page's title and text and its own "Apply Online" links. Then, per record:

* a file is a document, never the official page or the apply link;
* the apply link is a portal: one of the record's links, or one its pages link to
  for applying. With none, a page that offers an apply link may stand in; with no
  such page either, it is ``unknown`` (no link beats a wrong one);
* the official page is the page that names the exam (its title, short name or other
  names), preferring a specific page to the site's front page; with none, the page
  already there if it works, else the conducting body's website;
* every other link is kept as a document. Nothing is dropped except a repeat.

A link not checked yet is judged only by one fact of its address: a ``.pdf`` is a file.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

from . import catalogue as catalogue_mod
from . import record as record_mod
from .crawl.adapters import classify_doc_type
from .crawl.harvest import HARVEST_DIR, read_jsonl

#: the one fact an address gives away: a file extension
FILE = re.compile(r"\.(pdf|docx?|xlsx?|zip|jpe?g|png)(?:$|[?#&])", re.I)
#: an address that works once: a login session or a one-time code in it
VOLATILE = re.compile(r"session_?code|sessionid|jsessionid|execution=|[?&](token|sid|otp)=|login-actions", re.I)
#: portals for something other than applying (scribe, grievance, admit card, result, status...)
ANCILLARY = re.compile(r"scribe|grievance|helpdesk|forgot|reset|admit|call.?letter|result|status|print|"
                       r"payment|challan|correction|withdraw|feedback", re.I)
#: job-alert and coaching sites: never an official application portal
THIRD_PARTY = re.compile(r"freejobalert|sarkari|jagran|careers360|shiksha\.com|adda247|testbook|oliveboard|"
                         r"naukri|linkedin|indeed\.|facebook|twitter|youtube|whatsapp|telegram", re.I)
_YEAR = re.compile(r"(?<!\d)(19|20)\d{2}(-\d{2,4})?(?!\d)")


#: Hosts that run application forms for many bodies, so a portal there says nothing by its address.
SHARED_PLATFORMS = {"examinationservices.nic.in", "digialm.com", "onlinereg.in", "sso.rajasthan.gov.in",
                    "recruitmentrrb.in", "rrbapply.gov.in"}
_SECOND_LEVEL = {"gov", "nic", "ac", "co", "org", "edu", "res", "bank", "net"}
_APPLY_PATH = re.compile(r"/apply\b|/apply[-_/]|registration|/register\b", re.I)
_SESSION_URL = re.compile(r"session_code|execution=|jsessionid|[?&]sid=", re.I)


def domain_of(url: str) -> str:
    """The registrable-ish domain: 'a.b.gov.in' -> 'b.gov.in', 'x.example.org' -> 'example.org'."""
    labels = (urlsplit(url).hostname or "").lower().split(".")
    keep = 3 if len(labels) > 2 and labels[-2] in _SECOND_LEVEL else 2
    return ".".join(labels[-keep:])


#: a portal saying it is one particular recruitment's form
_ONE_RECRUITMENT = re.compile(r"recruitment\s+(?:of|to)\b|for\s+the\s+post\s+of\b", re.I)
#: Logins of civic services a jobs page happens to link to; none is an application form.
_CIVIC_SERVICE = re.compile(r"admin|domicile|certificate|civil\s*registration|digilocker|aadhaar|ration\s*card|pension|property\s*tax|rti\b|citizens?\b|help\s*hub|grievance", re.I)


def related(url: str, anchors: list[str], info: dict | None, called: list[str]) -> bool:
    """Whether a portal found on a page can be this exam's. One on a shared application platform
    or naming the exam can; any other must not look like a civic service's login, whatever
    site it is on (a civil-registration admin login on a municipal jobs page, a domicile
    portal on a state's own domain)."""
    if domain_of(url) in SHARED_PLATFORMS:
        return True
    if info and called and names_exam(info, called):
        return True
    return not _CIVIC_SERVICE.search(f"{url} {(info or {}).get('title', '')}")


def load_checks(directory: Path = HARVEST_DIR) -> dict[str, dict]:
    return {r["id"]: r for r in read_jsonl(directory / "link-check.jsonl")}


def official_page(rec: dict, cat) -> str | None:
    """The catalogue's page for this exam, else the conducting body's website."""
    exam = cat.exams.get(rec.get("exam_id") or "") or {}
    if exam.get("official_url"):
        return exam["official_url"]
    for b in rec.get("bodies") or []:
        if isinstance(b, dict) and b.get("body_role") == "conducts":
            site = (cat.bodies.get(b.get("body")) or {}).get("website")
            if site:
                return site
    return None


def names(rec: dict, cat) -> list[str]:
    """What the exam is called: its short name, other names and official name, without the year."""
    exam = cat.exams.get(rec.get("exam_id") or "") or {}
    raw = [rec.get("title"), rec.get("title_official"), exam.get("short_name"), exam.get("name"),
           *(rec.get("title_aliases") if isinstance(rec.get("title_aliases"), list) else [])]
    out: list[str] = []
    for n in raw:
        n = " ".join(_YEAR.sub(" ", re.sub(r"[(),:—–-]", " ", str(n or ""))).split())
        if len(n) >= 3 and n.lower() not in (x.lower() for x in out):
            out.append(n)
    return out


def _words(text: str) -> set[str]:
    return {w for w in re.split(r"[^a-z0-9]+", text.lower()) if len(w) >= 4}


def names_exam(info: dict, called: list[str]) -> bool:
    """A page names the exam when it has one of its names as a phrase, or most (two
    thirds) of the words of its longest name, however they are ordered."""
    hay = " ".join(f"{info.get('title', '')} {info.get('text', '')}".lower().split())
    if any(re.search(r"(?<![a-z0-9])" + re.escape(n.lower()) + r"(?![a-z0-9])", hay) for n in called):
        return True
    longest = _words(max(called, key=len)) if called else set()
    return len(longest) >= 3 and len(longest & _words(hay)) >= 2 * len(longest) / 3


def kind(url: str, checks: dict[str, dict]) -> str:
    """file · portal · page · broken (gone) · unknown (not checked, or no answer)."""
    info = checks.get(url)
    if FILE.search(url) and (not info or info.get("state") != "ok"):
        return "file"
    if not info:
        return "unknown"
    if info.get("state") in ("not_found", "soft_404"):
        return "broken"
    if info.get("state") != "ok":
        return "unknown"  # blocked, timed out, server error: can't tell, so no change
    return info.get("kind", "unknown")


def fix(rec: dict, cat, checks: dict[str, dict] | None = None) -> list[str]:
    """Place the record's links; returns what changed (empty when nothing did)."""
    checks = checks or {}
    links = rec.setdefault("links", {})
    docs = links.setdefault("documents", [])
    official, apply = links.get("link_official_page"), links.get("link_apply")
    official = official if isinstance(official, str) and official.startswith("http") else None
    apply = apply if isinstance(apply, str) and apply.startswith("http") else None
    urls = [u for u in [official, apply, *(d.get("document_url") for d in docs)]
            if isinstance(u, str) and u.startswith("http")]
    urls = list(dict.fromkeys(urls))
    called = names(rec, cat)
    notes: list[str] = []

    # the apply link: a portal among the links, or one a page links to for applying
    offered = [t for u in urls for t in (checks.get(u) or {}).get("apply_links") or []]
    anchors = [u for u in urls if u != apply]
    for b in rec.get("bodies") or []:
        body = cat.bodies.get((b or {}).get("body")) or {}
        anchors += [h if h.startswith("http") else f"https://{h}/" for h in body.get("hosts") or []]
        if body.get("website"):
            anchors.append(body["website"])

    def fits(u: str) -> bool:
        return related(u, anchors, checks.get(u), called)

    # a page on the record's own site whose address says "apply" is as good a candidate as a
    # checked portal: a form can be script-rendered or down for maintenance when it is read
    def apply_like(u: str) -> bool:
        return (kind(u, checks) == "page" and bool(_APPLY_PATH.search(urlsplit(u).path)) and not _SESSION_URL.search(u)
                and domain_of(u) in {domain_of(a) for a in anchors})

    # a front page lists whatever its body is running, so a form found only there that says
    # it is one recruitment's must name this exam (IBPS's offered another employer's)
    listed = [u for u in urls if u != apply]

    def front_only(u: str) -> bool:
        by = [p for p, c in checks.items() if u in (c.get("apply_links") or [])
              or f"apply-link:{p}" in (checks.get(u) or {}).get("refs", [])]
        info = checks.get(u) or {}
        return (bool(by) and u not in listed and all(not urlsplit(p).path.strip("/") for p in by)
                and bool(_ONE_RECRUITMENT.search(f"{info.get('title', '')} {info.get('text', '')}"))
                and not names_exam(info, called))

    portals = list(dict.fromkeys(
        u for u in [*urls, *offered] if not front_only(u) and not _SESSION_URL.search(u) and not VOLATILE.search(u) and not THIRD_PARTY.search(u)
        # the record's own other links were put there for a reason; the current apply link and
        # anything a page offers must prove they are this exam's
        if (kind(u, checks) == "portal" and (fits(u) or (u in urls and u != apply))) or (u in urls and apply_like(u))))
    # a portal for scribes, results and the like is not where one applies; keep one only if it is the link already there
    portals = [u for u in portals if not ANCILLARY.search(u)] or [u for u in portals if u == apply]
    portals.sort(key=lambda u: u not in urls)  # the record's own link before one a page offers
    new_apply = apply
    if portals:
        new_apply = apply if apply in portals else portals[0]
    elif apply and kind(apply, checks) == "portal" and (not fits(apply) or front_only(apply)):
        new_apply = None  # a login that is not this exam's: no link beats a wrong one
    elif apply and (VOLATILE.search(apply) or kind(apply, checks) in ("file", "broken")):
        new_apply = None
    elif apply and kind(apply, checks) == "page" and not checks[apply].get("apply_links"):
        new_apply = None  # a page with no way to apply on it

    # the official page: a page that names the exam, a specific one before the front page
    named = [u for u in urls if kind(u, checks) == "page" and not THIRD_PARTY.search(u)
             and names_exam(checks[u], called)]
    named.sort(key=lambda u: (bool(checks[u].get("home")), u != official))
    if named:
        new_official = named[0]
    elif official and not THIRD_PARTY.search(official) and kind(official, checks) in ("page", "unknown"):
        new_official = official
    elif checks or (official and kind(official, checks) == "file"):
        # A file as the official page is always wrong, so it is replaced even unchecked.
        new_official = official_page(rec, cat) or official
    else:
        # No link checks and the page is not a file: the catalogue's page is a guess, so keep it.
        new_official = official

    # every link not placed stays, as a document
    unrelated = apply if new_apply is None and apply and kind(apply, checks) == "portal" and (not fits(apply) or front_only(apply)) else None
    for u in urls:
        if u in (new_official, new_apply, unrelated) or any(d.get("document_url") == u for d in docs):
            continue
        if _SESSION_URL.search(u):
            continue  # a login session's address is good for one visit, not a link to keep
        dtype = classify_doc_type((checks.get(u) or {}).get("title", ""), u)
        if dtype == "other" and kind(u, checks) == "file":
            dtype = "notification"  # ExamHub's own source for the cycle, which was its notification
        docs.append({"document_type": dtype, "document_stage": "all", "document_published": "unknown",
                     "document_url": u, "document_archive": "not_archived"})
        notes.append(f"{u} kept as a document")
    before = len(docs)
    docs[:] = [d for d in docs if d.get("document_url") not in (new_official, new_apply)]
    if len(docs) < before:
        notes.append("a link no longer repeated as a document")
    if new_official and new_official != links.get("link_official_page"):
        notes.append(f"official page {links.get('link_official_page')} -> {new_official}")
        links["link_official_page"] = new_official
    # a sentinel already there ('none': no online application) says more than 'unknown'
    notes += _tidy_documents(docs, checks)
    if not new_apply and not apply:
        new_apply = links.get("link_apply")
    if (new_apply or "unknown") != links.get("link_apply"):
        notes.append(f"apply link {links.get('link_apply')} -> {new_apply or 'unknown'}")
        links["link_apply"] = new_apply or "unknown"
    return notes


def _same_file(url: str) -> str:
    """A key that two addresses of one file share: scheme, a leading www. and a trailing slash ignored."""
    rest = re.sub(r"^https?://(www\.)?", "", url.strip().split("#")[0], flags=re.I)
    return rest.rstrip("/").lower()


def _tidy_documents(docs: list[dict], checks: dict[str, dict]) -> list[str]:
    """One row per file, and a type for each: a document typed 'other' is typed by what it is
    called (an Examcalendar.pdf is a calendar), the way a harvested notice is."""
    notes: list[str] = []
    seen: dict[str, dict] = {}
    for d in list(docs):
        url = d.get("document_url")
        if not isinstance(url, str):
            continue
        key = _same_file(url)
        if key in seen:
            keep = seen[key]
            if url.startswith("https") and not keep["document_url"].startswith("https"):
                keep["document_url"] = url
            docs.remove(d)
            notes.append(f"{url} was a second row for a file already listed")
            continue
        seen[key] = d
        if d.get("document_type") == "other":
            kind_now = classify_doc_type((checks.get(url) or {}).get("title", ""), url)
            if kind_now != "other":
                d["document_type"] = kind_now
                notes.append(f"{url} typed as {kind_now}")
    return notes


def fill(exams_dir: Path, *, apply: bool = False, directory: Path = HARVEST_DIR,
         log: Callable[[str], None] = print) -> int:
    """Place the links of every record. Returns how many changed."""
    cat = catalogue_mod.load()
    checks = load_checks(directory)
    log(f"links: {len(checks)} checked links known")
    changed = 0
    for path in sorted(exams_dir.glob("*.md")):
        try:
            rec, body = record_mod.load(path)
        except (OSError, ValueError) as exc:
            log(f"links: {path.name}: skipped, unreadable ({exc})")
            continue
        notes = fix(rec, cat, checks)
        if notes:
            changed += 1
            log(f"links: {path.name}: {'; '.join(notes)}")
            if apply:
                path.write_text(record_mod.dumps(rec, body), encoding="utf-8")
    log(f"links: {changed} record(s) {'fixed' if apply else 'to fix (dry run)'}")
    return changed
