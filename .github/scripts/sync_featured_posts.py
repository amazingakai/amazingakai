# SPDX-FileCopyrightText: 2026 Azhar Momin
# SPDX-License-Identifier: MIT

import os
import re
import urllib.request
from html.parser import HTMLParser

SITE_URL = "https://azharmomin.dev"
README_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "README.md",
)
START_MARKER = "<!-- FEATURED_POSTS:START -->"
END_MARKER = "<!-- FEATURED_POSTS:END -->"


class FeaturedPostsParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.posts = []
        self._in_title = False
        self._in_date = False
        self._current_href = ""
        self._current_title = []
        self._current_date = []

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        classes = attr_map.get("class", "").split()
        if tag == "a" and "writing-title" in classes:
            self._in_title = True
            self._current_href = attr_map.get("href", "")
            self._current_title = []
        elif tag == "time" and "writing-date" in classes:
            self._in_date = True
            self._current_date = []

    def handle_data(self, data):
        if self._in_title:
            self._current_title.append(data)
        elif self._in_date:
            self._current_date.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._in_title:
            self._in_title = False
            title = " ".join("".join(self._current_title).split())
            href = self._current_href.strip()
            if href.startswith("/"):
                href = f"{SITE_URL}{href}"
            if href and not href.endswith("/"):
                href = f"{href}/"
            self.posts.append({"title": title, "url": href, "date": ""})
        elif tag == "time" and self._in_date:
            self._in_date = False
            if self.posts:
                self.posts[-1]["date"] = "".join(self._current_date).strip()


def fetch_featured_posts():
    req = urllib.request.Request(
        f"{SITE_URL}/",
        headers={"User-Agent": "amazingakai-profile-sync/1.0"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8")

    parser = FeaturedPostsParser()
    parser.feed(html)
    return parser.posts


def main():
    posts = fetch_featured_posts()
    if not posts:
        raise RuntimeError("No featured posts found on homepage.")

    lines = [
        f"- [{p['title']}]({p['url']}) (`{p['date']}`)"
        if p["date"]
        else f"- [{p['title']}]({p['url']})"
        for p in posts
    ]
    replacement = f"{START_MARKER}\n" + "\n".join(lines) + f"\n{END_MARKER}"

    with open(README_PATH, "r", encoding="utf-8") as f:
        readme = f.read()

    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if not pattern.search(readme):
        raise RuntimeError("Featured posts markers not found in README.md.")

    updated = pattern.sub(replacement, readme, count=1)
    if updated == readme:
        print("Featured writing section is already up to date.")
        return

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)
    print(f"Updated README.md with {len(posts)} featured posts.")


if __name__ == "__main__":
    main()
