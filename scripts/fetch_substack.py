"""Read the Substack RSS feed and write posts.json for the page.

Run by .github/workflows/substack.yml. Uses only the standard library.
Keeps the old posts.json if the feed can't be read, so a Substack
outage never blanks the page.
"""
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://shaikheamin.substack.com/feed"
OUT = "posts.json"
LIMIT = 6


def clean(text, limit=220):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def main():
    req = urllib.request.Request(FEED, headers={"User-Agent": "link-in-bio-feed/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            root = ET.fromstring(r.read())
    except Exception as e:  # keep the last good file
        print(f"feed not read: {e}", file=sys.stderr)
        return

    posts = []
    for item in root.iter("item"):
        link = (item.findtext("link") or "").strip()
        if not link.startswith("https://"):
            continue
        date = item.findtext("pubDate") or ""
        try:
            date = parsedate_to_datetime(date).date().isoformat()
        except Exception:
            date = ""
        enc = item.find("enclosure")
        image = enc.get("url", "") if enc is not None else ""
        posts.append({
            "title": clean(item.findtext("title"), 140),
            "summary": clean(item.findtext("description")),
            "date": date,
            "url": link,
            "image": image if image.startswith("https://") else "",
        })
        if len(posts) == LIMIT:
            break

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"wrote {len(posts)} posts")


if __name__ == "__main__":
    main()
