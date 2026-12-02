"""News via RSS: per-holding Google News queries + market-wide feeds. Free, no keys."""
from __future__ import annotations

import datetime as dt
import hashlib
import urllib.parse

import feedparser
import requests

from common import UA, cached

MARKET_FEEDS = {
    "ET Markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "Livemint Markets": "https://www.livemint.com/rss/markets",
}


def _parse(url: str, max_age_hours: float = 2) -> list[dict]:
    def _f():
        txt = requests.get(url, headers=UA, timeout=20).text
        items = []
        for e in feedparser.parse(txt).entries:
            ts = e.get("published_parsed") or e.get("updated_parsed")
            items.append({
                "title": e.get("title", "").strip(),
                "source": (e.get("source") or {}).get("title") if isinstance(e.get("source"), dict) else None,
                "published": dt.datetime(*ts[:6], tzinfo=dt.timezone.utc).isoformat() if ts else None,
                "link": e.get("link"),
            })
        return items

    return cached("rss_" + hashlib.md5(url.encode()).hexdigest()[:16], max_age_hours, _f) or []


def _recent(items: list[dict], hours: int) -> list[dict]:
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)
    return [i for i in items if i["published"] and dt.datetime.fromisoformat(i["published"]) >= cutoff]


def google_news(query: str, region: str = "IN", hours: int = 48, limit: int = 6,
                must: list[str] | None = None) -> list[dict]:
    q = urllib.parse.quote(f"{query} when:2d")
    hl = "en-IN" if region == "IN" else "en-US"
    url = f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={region}&ceid={region}:en"
    items = sorted(_recent(_parse(url), hours), key=lambda x: x["published"], reverse=True)
    if must:  # Google often pads results with unrelated market stories; keep only on-topic headlines
        items = [i for i in items if any(m.lower() in i["title"].lower() for m in must)]
    seen, out = set(), []
    for i in items:  # de-dup near-identical headlines
        key = i["title"][:60].lower()
        if key not in seen:
            seen.add(key); out.append(i)
    return out[:limit]


def for_holding(h: dict) -> list[dict]:
    if h.get("asset_class") not in ("in_equity", "us_equity", "crypto", "etf"):
        return []
    name = h.get("news_query") or h.get("name") or h["symbol"]
    region = "US" if h.get("asset_class") == "us_equity" else "IN"
    suffix = "" if h.get("asset_class") == "crypto" else " stock"
    must = h.get("news_must") or [name.split()[0], h["symbol"]]
    return google_news(f'"{name}"{suffix}', region, must=must)


def market() -> dict:
    out = {k: _recent(_parse(u), 24)[:12] for k, u in MARKET_FEEDS.items()}
    out["India macro (RBI/inflation/FII)"] = google_news("RBI OR FII OR Sensex OR Nifty outlook", "IN", 24, 8)
    out["US markets"] = google_news("Wall Street stocks close", "US", 24, 8)
    out["US macro (Fed/CPI/jobs)"] = google_news("Federal Reserve OR CPI OR treasury yields stocks", "US", 24, 8)
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(google_news('"Infosys" stock'), indent=1))
