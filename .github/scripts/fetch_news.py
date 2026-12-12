"""News/feeds.toml の RSS から新しい見出しを集め、News/yyyy-mm-dd.md に書き出す。

- 一度載せた URL は News/seen.json に覚えておき、次の日からは載せない
- 公開日が MAX_AGE_DAYS より古い記事は載せない（初回や取りこぼしで古い記事が大量に並ばないように）
- 新しい見出しが1件もなければ、ファイルを作らない
"""

import http.client
import json
import re
import socket
import sys
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser

JST = timezone(timedelta(hours=9))
MAX_AGE_DAYS = 3
SEEN_KEEP_DAYS = 60
DEFAULT_LIMIT = 10
TIMEOUT_SECONDS = 15  # 返事がこれ以上来ないサイトは飛ばす

ROOT = Path(__file__).resolve().parents[2]
NEWS_DIR = ROOT / "News"
FEEDS_FILE = NEWS_DIR / "feeds.toml"
SEEN_FILE = NEWS_DIR / "seen.json"


def entry_time(entry):
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return None
    return datetime(*parsed[:6], tzinfo=timezone.utc)


def matches(title, include):
    # 「M5StickS3」が S3 に当たらないよう、前後に英数字が続かないときだけ当たりとする
    if not include:
        return True
    return any(
        re.search(rf"(?<![A-Za-z0-9]){re.escape(word)}(?![A-Za-z0-9])", title, re.IGNORECASE)
        for word in include
    )


def collect(feed, seen, now):
    print(f"取得中: {feed['name']}", flush=True)
    try:
        parsed = feedparser.parse(feed["url"], agent="LlaMap-news/1.0")
    except (OSError, http.client.HTTPException) as error:
        print(f"取得に失敗: {feed['name']} ({error})", file=sys.stderr)
        return []
    status = parsed.get("status", 200)
    if status >= 400:
        print(f"取得に失敗: {feed['name']} (HTTP {status})", file=sys.stderr)
        return []
    if parsed.bozo and not parsed.entries:
        print(f"取得に失敗: {feed['name']} ({parsed.bozo_exception})", file=sys.stderr)
        return []

    items = []
    for entry in parsed.entries:
        url = entry.get("link")
        title = " ".join(entry.get("title", "").split())
        if not url or not title or url in seen:
            continue
        published = entry_time(entry)
        if published and now - published > timedelta(days=MAX_AGE_DAYS):
            continue
        if not matches(title, feed.get("include")):
            continue
        items.append({"title": title, "url": url})
        if len(items) >= feed.get("limit", DEFAULT_LIMIT):
            break
    return items


def render(today, sections):
    total = sum(len(items) for _, feeds in sections for _, items in feeds)
    counts = "、".join(
        f"{name} {sum(len(items) for _, items in feeds)} 件" for name, feeds in sections
    )
    lines = [f"# ITニュース({today})", "", f"**新しい見出し {total} 件（{counts}）**", "", "---"]
    for name, feeds in sections:
        lines += ["", f"## {name}"]
        for feed_name, items in feeds:
            lines += ["", f"### {feed_name}", ""]
            lines += [f"- [{item['title']}]({item['url']})" for item in items]
    return "\n".join(lines) + "\n", total


def main():
    socket.setdefaulttimeout(TIMEOUT_SECONDS)
    now = datetime.now(timezone.utc)
    today = now.astimezone(JST).strftime("%Y-%m-%d")
    config = tomllib.loads(FEEDS_FILE.read_text(encoding="utf-8"))
    seen = json.loads(SEEN_FILE.read_text(encoding="utf-8")) if SEEN_FILE.exists() else {}

    sections = []
    for category in config["category"]:
        feeds = []
        for feed in category["feed"]:
            items = collect(feed, seen, now)
            if items:
                feeds.append((feed["name"], items))
                for item in items:
                    seen[item["url"]] = today
        if feeds:
            sections.append((category["name"], feeds))

    if not sections:
        print("新しい見出しはありませんでした")
        return

    text, total = render(today, sections)
    out = NEWS_DIR / f"{today}.md"
    if out.exists():
        # 同じ日に2回動いたときは、後ろに足す
        text = out.read_text(encoding="utf-8") + "\n---\n" + text.split("---\n", 1)[1]
    out.write_text(text, encoding="utf-8")

    cutoff = (now.astimezone(JST) - timedelta(days=SEEN_KEEP_DAYS)).strftime("%Y-%m-%d")
    seen = {url: day for url, day in seen.items() if day >= cutoff}
    SEEN_FILE.write_text(json.dumps(seen, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{out.relative_to(ROOT)} に {total} 件書きました")


if __name__ == "__main__":
    main()
