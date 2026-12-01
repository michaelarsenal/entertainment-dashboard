"""Fetch London dining deals & roundups from Travelzoo UK, Hot Dinners, First Table, and TimeOut London."""

from __future__ import annotations

import argparse
from datetime import date
import html as html_lib
import json
from pathlib import Path
import re
from typing import Any

import requests

TRAVELZOO_URL = (
    "https://www.travelzoo.com/uk/deals/restaurants-london/"
    "?ctfId=54&locationId=1719&when=Anytime&pageType=Homepage"
    "&ga_s=Restaurants%3B%20London&search_type=destination"
)
HOT_DINNERS_OFFERS_URL = "https://www.hot-dinners.com/Offers"
FIRST_TABLE_LONDON_URL = "https://www.firsttable.co.uk/london"
TIMEOUT_RESTAURANTS_URL = "https://www.timeout.com/london/restaurants"
TIMEOUT_DEALS_URL = "https://checkout.timeout.com/deals/london/restaurants-food"

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)


def parse_travelzoo_deals(dls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filter and normalize active London restaurant deals from Travelzoo searchResponse.dls."""
    deals: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for d in dls:
        if d.get("exp"):
            continue
        raw_url = str(d.get("url") or "")
        loc = str(d.get("whe") or "London")
        if "/local-deals/" not in raw_url.lower() or "/restaurant/" not in raw_url.lower():
            continue
        if "london" not in raw_url.lower() and "london" not in loc.lower():
            continue

        deal_id = str(d.get("id") or raw_url)
        if deal_id in seen_ids:
            continue
        seen_ids.add(deal_id)

        full_url = raw_url if raw_url.startswith("http") else f"https://www.travelzoo.com{raw_url}"
        clean_url = full_url.split("?")[0]
        deals.append(
            {
                "id": f"tz-{deal_id}",
                "source": "Travelzoo UK",
                "title": (d.get("hdl") or "London Restaurant Deal").strip(),
                "price": (d.get("prc") or "").strip(),
                "location": loc.strip(),
                "when": (d.get("whn") or "See deal").strip(),
                "url": clean_url,
            }
        )
    return deals


def parse_hot_dinners_offers(html_text: str) -> list[dict[str, Any]]:
    """Extract London restaurant offers from Hot Dinners /Offers HTML."""
    deals: list[dict[str, Any]] = []
    seen: set[str] = set()
    for m in re.finditer(r'href="(/Offers/Hot-Dinners-Restaurant-Offers/[a-z0-9-]+)"[^>]*>([^<]{10,160})<', html_text, re.I):
        path, raw_title = m.group(1), m.group(2)
        title = html_lib.unescape(" ".join(raw_title.split())).strip()
        if not title or title.lower().startswith("see all") or path in seen:
            continue
        seen.add(path)
        price_m = re.search(r"(\d+%\s*off|under\s*£\d+|free\s+[a-z ]+)", title, re.I)
        deals.append(
            {
                "id": f"hd-{path.rsplit('/', 1)[-1]}",
                "source": "Hot Dinners",
                "title": title,
                "price": price_m.group(1).strip() if price_m else "Reader Offer",
                "location": "London",
                "when": "Current Offer",
                "url": f"https://www.hot-dinners.com{path}",
            }
        )
    return deals[:20]


def parse_first_table_london(html_text: str) -> list[dict[str, Any]]:
    """Extract 50%-off London restaurant listings from First Table HTML."""
    deals: list[dict[str, Any]] = []
    seen: set[str] = set()
    pattern = re.compile(r'href="(/london/(?!cuisine/|suburbs/|offers/)([a-z0-9-]+)/([a-z0-9-]+)/([a-z0-9-]+))"')
    for m in pattern.finditer(html_text):
        path, _region, area, slug = m.group(1), m.group(2), m.group(3), m.group(4)
        if path in seen:
            continue
        seen.add(path)
        name = slug.replace("-", " ").title()
        area_label = area.replace("-", " ").title()
        deals.append(
            {
                "id": f"ft-{slug}",
                "source": "First Table",
                "title": f"{name} — 50% off food bill",
                "price": "50% off food",
                "location": f"{area_label}, London",
                "when": "Early/Late sittings",
                "url": f"https://www.firsttable.co.uk{path}",
            }
        )
    return deals[:20]


def parse_timeout_restaurants(html_text: str) -> list[dict[str, Any]]:
    """Extract latest London restaurant roundups and openings from TimeOut editorial page."""
    deals: list[dict[str, Any]] = []
    seen: set[str] = set()
    for m in re.finditer(r'href="(/london/restaurants/[^"]+)"[^>]*>.*?<h[23][^>]*>([^<]{12,140})</h[23]>', html_text, re.S):
        path, raw_title = m.group(1), m.group(2)
        if path in seen:
            continue
        title = html_lib.unescape(" ".join(raw_title.split())).strip()
        if not title:
            continue
        seen.add(path)
        deals.append(
            {
                "id": f"to-{path.rsplit('/', 1)[-1]}",
                "source": "TimeOut London",
                "title": title,
                "price": "Roundup / Guide",
                "location": "London",
                "when": "Editorial Pick",
                "url": f"https://www.timeout.com{path}",
            }
        )
    return deals[:15]


def fetch_travelzoo_london_deals(session: requests.Session | None = None) -> list[dict[str, Any]]:
    """Fetch live London restaurant deals via Travelzoo UK search endpoint."""
    sess = session or requests.Session()
    headers = {"User-Agent": USER_AGENT}
    r1 = sess.get(TRAVELZOO_URL, headers=headers, timeout=20)
    r1.raise_for_status()

    match = re.search(r"GetSearchResult/\?siteSearchId=([a-z0-9-]+)", r1.text, re.I)
    if not match:
        return []

    site_search_id = match.group(1)
    r2 = sess.get(
        f"https://www.travelzoo.com/uk/search/GetSearchResult/?siteSearchId={site_search_id}&includeStories=true",
        headers={**headers, "X-Requested-With": "XMLHttpRequest", "Referer": r1.url},
        timeout=25,
    )
    r2.raise_for_status()
    dls = (r2.json().get("searchResponse") or {}).get("dls") or []
    return parse_travelzoo_deals(dls)


def check_timeout_deals_status(session: requests.Session | None = None) -> str:
    """Check if TimeOut Checkout is accessible or gated behind Cloudflare challenge."""
    sess = session or requests.Session()
    try:
        resp = sess.get(TIMEOUT_DEALS_URL, headers={"User-Agent": USER_AGENT}, timeout=12)
        if resp.status_code == 200:
            return "ok"
        if resp.headers.get("cf-mitigated") == "challenge" or resp.status_code == 403:
            return "cloudflare_challenge"
        return f"http_{resp.status_code}"
    except requests.RequestException:
        return "unreachable"


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch London dining deals & roundups.")
    parser.add_argument("--out", type=Path, default=Path("data/dining.json"), help="Output JSON path.")
    args = parser.parse_args()

    sess = requests.Session()
    headers = {"User-Agent": USER_AGENT}
    all_deals: list[dict[str, Any]] = []
    sources_meta: dict[str, Any] = {}

    # 1. Travelzoo UK
    try:
        tz = fetch_travelzoo_london_deals(sess)
        all_deals.extend(tz)
        sources_meta["travelzoo"] = {"status": "ok", "url": TRAVELZOO_URL, "count": len(tz)}
    except requests.RequestException as exc:
        sources_meta["travelzoo"] = {"status": f"error: {exc}", "url": TRAVELZOO_URL, "count": 0}

    # 2. Hot Dinners Offers
    try:
        hd_resp = sess.get(HOT_DINNERS_OFFERS_URL, headers=headers, timeout=15)
        hd_resp.raise_for_status()
        hd = parse_hot_dinners_offers(hd_resp.text)
        all_deals.extend(hd)
        sources_meta["hotDinners"] = {"status": "ok", "url": HOT_DINNERS_OFFERS_URL, "count": len(hd)}
    except requests.RequestException as exc:
        sources_meta["hotDinners"] = {"status": f"error: {exc}", "url": HOT_DINNERS_OFFERS_URL, "count": 0}

    # 3. First Table London
    try:
        ft_resp = sess.get(FIRST_TABLE_LONDON_URL, headers=headers, timeout=15)
        ft_resp.raise_for_status()
        ft = parse_first_table_london(ft_resp.text)
        all_deals.extend(ft)
        sources_meta["firstTable"] = {"status": "ok", "url": FIRST_TABLE_LONDON_URL, "count": len(ft)}
    except requests.RequestException as exc:
        sources_meta["firstTable"] = {"status": f"error: {exc}", "url": FIRST_TABLE_LONDON_URL, "count": 0}

    # 4. TimeOut London Editorial Restaurants
    try:
        to_resp = sess.get(TIMEOUT_RESTAURANTS_URL, headers=headers, timeout=15)
        to_resp.raise_for_status()
        to_items = parse_timeout_restaurants(to_resp.text)
        all_deals.extend(to_items)
        sources_meta["timeoutEditorial"] = {"status": "ok", "url": TIMEOUT_RESTAURANTS_URL, "count": len(to_items)}
    except requests.RequestException as exc:
        sources_meta["timeoutEditorial"] = {"status": f"error: {exc}", "url": TIMEOUT_RESTAURANTS_URL, "count": 0}

    # 5. TimeOut Checkout Deals status
    sources_meta["timeout"] = {"status": check_timeout_deals_status(sess), "url": TIMEOUT_DEALS_URL, "count": 0}

    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generatedAt": date.today().isoformat(),
        "count": len(all_deals),
        "sources": sources_meta,
        "deals": all_deals,
    }
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {args.out} ({len(all_deals)} total London dining items).")


if __name__ == "__main__":
    main()
