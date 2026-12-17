"""Bounded best-first crawl of public company pages."""

import re, time
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup
import httpx

PRIORITY = {
    "about": 10,
    "company": 9,
    "team": 9,
    "leadership": 9,
    "founders": 8,
    "contact": 7,
    "support": 5,
    "pricing": 4,
    "press": 3,
    "careers": 2,
}
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", re.I)
PROFILE = re.compile(r"https://(?:www\.)?linkedin\.com/in/[\w%-]+/?", re.I)


def rank(url, domain):
    p = urlsplit(url)
    if p.scheme != "https" or p.netloc not in (domain, "www." + domain):
        return 0
    parts = p.path.strip("/").split("/")
    return (
        max((PRIORITY.get(x, 0) for x in re.split("[-/]", p.path)), default=0)
        - len(parts)
        + 1
    )


def clean(html, url):
    soup = BeautifulSoup(html, "html.parser")
    links = [
        urljoin(url, a["href"]).split("#")[0].split("?")[0].rstrip("/")
        for a in soup.select("a[href]")
    ]
    for el in soup.select("script,style,svg,noscript,iframe,template"):
        el.decompose()
    emails = sorted(
        set(
            EMAIL.findall(
                soup.get_text(" ")
                + " "
                + " ".join(x for x in links if x.startswith("mailto:"))
            )
        )
    )
    profiles = [x for x in links if PROFILE.fullmatch(x)]
    for el in soup.select("nav,footer,[role=navigation],button,form"):
        el.decompose()
    lines = list(
        dict.fromkeys(" ".join(t.split()) for t in soup.stripped_strings if len(t) > 1)
    )
    highlights = [
        " ".join(lines[max(0, i - 2) : i + 2])
        for i, t in enumerate(lines)
        if re.search(r"\b(founders?|CEO|CTO|chief executive)\b", t, re.I)
    ]
    return dict(
        url=url,
        text=" ".join(lines)[:1350],
        leadership=" | ".join(highlights)[:900],
        emails=emails[:15],
        profiles=list(dict.fromkeys(profiles))[:20],
    ), links


def fetch(page, url):
    if page:
        r = page.goto(url, timeout=18000, wait_until="domcontentloaded")
        if r.status in (403, 404, 429):
            raise ValueError(f"HTTP {r.status}")
        if r.status >= 400:
            raise RuntimeError(str(r.status))
        page.wait_for_timeout(1400)
        return page.content(), page.url
    r = httpx.get(url, follow_redirects=True, timeout=12)
    r.raise_for_status()
    return r.text, str(r.url)


def crawl(domain, page, limit=5):
    root = "https://" + domain
    queue = {root: 100}
    seen = set()
    pages = []
    errors = []
    while queue and len(seen) < limit + 2 and len(pages) < limit:
        url = max(queue, key=queue.get)
        del queue[url]
        seen.add(url)
        print("  GET", url, flush=True)
        for attempt in range(2):
            try:
                html, final = fetch(page, url)
                if urlsplit(final).hostname not in (domain, "www." + domain):
                    raise ValueError("offsite redirect")
                data, links = clean(html, final)
                if re.search(
                    "just a moment|verify you are human|access denied",
                    data["text"][:150],
                    re.I,
                ):
                    raise ValueError("challenge")
                if len(data["text"]) < 90:
                    raise RuntimeError("empty")
                if not any(p["text"] == data["text"] for p in pages):
                    pages.append(data)
                for link in links:
                    score = rank(link, domain)
                    if score > 0 and link not in seen:
                        queue[link] = score
                break
            except Exception as e:
                if attempt or isinstance(e, (ValueError, httpx.HTTPStatusError)):
                    errors.append(f"{url} {str(e)[:95]}")
                    break
                time.sleep(1)
        if len(seen) == 1 and not queue:
            queue.update({root + "/" + k: v for k, v in PRIORITY.items()})
    return pages, errors
