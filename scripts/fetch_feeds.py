"""NYT·Economist 공식 RSS에서 최근 N시간 AI 관련 기사 후보를 모아 JSON으로 저장한다.

사용: python scripts/fetch_feeds.py [출력경로] [시간창(시간)]
표준 라이브러리만 쓴다(GitHub Actions·로컬 공용).
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

KST = timezone(timedelta(hours=9))
UA = "Mozilla/5.0 (compatible; daily-news-rss-reader/1.0)"

FEEDS = {
    "The New York Times": [
        f"https://rss.nytimes.com/services/xml/rss/nyt/{s}.xml"
        for s in ["Technology", "Business", "DealBook", "Economy", "HomePage",
                  "World", "US", "Politics", "Opinion", "MediaandAdvertising"]
    ],
    "The Economist": [
        f"https://www.economist.com/{s}/rss.xml"
        for s in ["science-and-technology", "business", "finance-and-economics",
                  "leaders", "briefing", "international", "united-states", "china",
                  "europe", "asia", "britain", "graphic-detail", "the-world-this-week"]
    ],
}

AI_RE = re.compile(
    r"A\.I\.|\bAI\b|artificial intelligence|Nvidia|OpenAI|Anthropic|chatbot|"
    r"data cent(er|re)|semiconductor|\bchips?\b|machine learning|LLM|Gemini|Copilot",
    re.I,
)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml,application/xml"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def main() -> int:
    out_path = sys.argv[1] if len(sys.argv) > 1 else "feeds.json"
    hours = float(sys.argv[2]) if len(sys.argv) > 2 else 36
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=hours)

    items, errors, ok_feeds, seen = [], [], 0, set()
    for source, urls in FEEDS.items():
        for url in urls:
            try:
                root = ET.fromstring(fetch(url))
                ok_feeds += 1
            except Exception as e:  # noqa: BLE001 - 피드 하나가 실패해도 계속
                errors.append({"source": source, "url": url, "error": f"{type(e).__name__}: {e}"[:200]})
                continue
            for it in root.iter("item"):
                title = (it.findtext("title") or "").strip()
                link = (it.findtext("link") or "").strip()
                desc = re.sub(r"<[^>]+>", "", (it.findtext("description") or "")).strip()
                pub = it.findtext("pubDate")
                if not (title and link and pub) or link in seen:
                    continue
                try:
                    dt = parsedate_to_datetime(pub).astimezone(timezone.utc)
                except Exception:  # noqa: BLE001
                    continue
                if dt < since or not AI_RE.search(f"{title} {desc}"):
                    continue
                # pubDate가 '수정 시각'인 경우가 있어 URL의 최초 게재일로 한 번 더 거른다.
                m = re.search(r"/(20\d\d)/(\d\d)/(\d\d)/", link)
                url_date = f"{m[1]}-{m[2]}-{m[3]}" if m else None
                if url_date and url_date < (since - timedelta(days=1)).strftime("%Y-%m-%d"):
                    continue
                seen.add(link)
                items.append({
                    "source": source,
                    "feed": url,
                    "title": title,
                    "description": desc[:400],
                    "link": link,
                    "url_date": url_date,
                    "published_utc": dt.isoformat(),
                    "published_kst": dt.astimezone(KST).strftime("%m-%d %H:%M KST"),
                })

    items.sort(key=lambda x: x["published_utc"], reverse=True)
    result = {
        "generated_kst": now.astimezone(KST).strftime("%Y-%m-%d %H:%M KST"),
        "window_kst": f"{since.astimezone(KST):%m-%d %H:%M} ~ {now.astimezone(KST):%m-%d %H:%M} KST",
        "window_hours": hours,
        "feeds_ok": ok_feeds,
        "counts": {s: sum(1 for i in items if i["source"] == s) for s in FEEDS},
        "errors": errors,
        "items": items,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    print(f"feeds ok={ok_feeds} failed={len(errors)} candidates={len(items)} {result['counts']}")
    for e in errors:
        print("  FAIL", e["url"], e["error"])
    # 피드를 하나도 못 받았으면 실패 처리해서 Actions에서 바로 보이게 한다.
    return 0 if ok_feeds else 1


if __name__ == "__main__":
    sys.exit(main())
