"""Fetch London restaurant deals from Travelzoo UK and check TimeOut London Deals status."""

from __future__ import annotations

import argparse
from datetime import date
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
        # Strip tracking searchGuid query param for cleaner links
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
    parser = argparse.ArgumentParser(description="Fetch London dining deals.")
    parser.add_argument("--out", type=Path, default=Path("data/dining.json"), help="Output JSON path.")
    args = parser.parse_args()

    sess = requests.Session()
    deals: list[dict[str, Any]] = []
    tz_status = "ok"
    try:
        deals = fetch_travelzoo_london_deals(sess)
    except requests.RequestException as exc:
        tz_status = f"error: {exc}"

    timeout_status = check_timeout_deals_status(sess)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generatedAt": date.today().isoformat(),
        "count": len(deals),
        "sources": {
            "travelzoo": {"status": tz_status, "url": TRAVELZOO_URL, "count": len(deals)},
            "timeout": {"status": timeout_status, "url": TIMEOUT_DEALS_URL, "count": 0},
        },
        "deals": deals,
    }
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {args.out} ({len(deals)} Travelzoo London deals; TimeOut status={timeout_status}).")


if __name__ == "__main__":
    main()
