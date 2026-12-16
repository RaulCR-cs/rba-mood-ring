"""Download every RBA monetary policy decision statement as plain text.

Reads the RBA's yearly decision pages, follows each media release link, and
saves the text to data/statements/ plus an index in data/statements.csv.
Files already saved are skipped, so it can be run again safely.
"""
import csv
import html
import re
import sys
import time
from datetime import datetime
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "statements"
BASE = "https://www.rba.gov.au"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) rba-mood-ring student project"}


def get(url: str) -> str:
    time.sleep(1)  # be polite to the RBA site
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def text_of(fragment: str) -> str:
    fragment = re.sub(r"<(script|style).*?</\1>", "", fragment, flags=re.S)
    fragment = re.sub(r"</p>|<br\s*/?>|</li>|</h\d>", "\n", fragment)
    t = html.unescape(re.sub(r"<[^>]+>", " ", fragment)).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines()]
    return "\n".join(l for l in lines if l)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    first, last = int(sys.argv[1]) if len(sys.argv) > 1 else 1990, int(sys.argv[2]) if len(sys.argv) > 2 else 2026
    rows = []
    for year in range(first, last + 1):
        page = get(f"{BASE}/monetary-policy/int-rate-decisions/{year}/")
        links = sorted(set(re.findall(r'href="(/media-releases/\d{4}/mr-[^"]+\.html)"', page)))
        print(year, len(links), "statements", flush=True)
        for link in links:
            mr_id = link.rsplit("/", 1)[1].removesuffix(".html")
            done = list(OUT.glob(f"*_{mr_id}.txt"))
            if done:
                header, body_t = done[0].read_text(encoding="utf-8").split("\n\n", 1)
                meta = dict(l.split(": ", 1) for l in header.splitlines())
                rows.append({"date": meta["Date"], "id": mr_id, "title": meta["Title"], "url": BASE + link,
                             "words": len(body_t.split()), "file": done[0].name})
                continue
            s = get(BASE + link)
            title = re.search(r'class="rss-mr-title"[^>]*>(.*?)</', s, re.S)
            date = re.search(r'<time[^>]*datetime="(\d{4}-\d{2}-\d{2})', s)
            if not date:  # a few 2008-09 pages only have the date as text
                shown = re.search(r'Date</span>\s*<span class="value">\s*(\d{1,2} \w+ \d{4})', s)
                if shown:
                    iso = datetime.strptime(shown.group(1), "%d %B %Y").strftime("%Y-%m-%d")
                    date = re.match(r"(.*)", iso)
            body = re.search(r'itemprop="text"[^>]*>(.*?)(?:<aside|<div class="(?:box-|rss-mr-links|page-footer)|<footer)', s, re.S)
            if not (title and date and body):
                print("  could not read", link)
                continue
            title_t = " ".join(text_of(title.group(1)).split())  # some titles wrap over lines
            date_t, body_t = date.group(1), text_of(body.group(1))
            name = f"{date_t}_{mr_id}.txt"
            (OUT / name).write_text(f"Title: {title_t}\nDate: {date_t}\nURL: {BASE + link}\n\n{body_t}\n", encoding="utf-8")
            rows.append({"date": date_t, "id": mr_id, "title": title_t, "url": BASE + link,
                         "words": len(body_t.split()), "file": name})
    rows.sort(key=lambda r: r["date"])
    with open(ROOT / "data" / "statements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["date", "id", "title", "url", "words", "file"])
        w.writeheader()
        w.writerows(rows)
    print("saved", len(rows), "statements")


if __name__ == "__main__":
    main()
