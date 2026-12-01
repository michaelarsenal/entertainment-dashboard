"""Fetch or fall back to curated Amex Experiences, Mastercard Priceless, and Marriott Bonvoy Moments events."""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import re
from typing import Any

UK_KEYWORDS = (
    "united kingdom",
    "uk",
    "london",
    "manchester",
    "edinburgh",
    "birmingham",
    "liverpool",
    "glasgow",
    "bristol",
    "leeds",
    "brighton",
    "cardiff",
    "belfast",
    "wimbledon",
    "silverstone",
    "ascot",
    "o2",
    "royal albert hall",
    "bfi",
    "national theatre",
    "somerset house",
    "barbican",
    "hyde park",
    "wembley",
)


def is_uk_location(location: str, title: str = "", country: str = "") -> bool:
    """Return True if an experience is located in the UK."""
    hay = f"{location} {title} {country}".lower()
    return any(re.search(rf"\b{re.escape(kw)}\b", hay) for kw in UK_KEYWORDS)


def curated_experiences_fallback() -> list[dict[str, Any]]:
    """Baseline UK-highlighted experiences across Amex, Priceless, and Marriott Bonvoy."""
    items = [
        {
            "id": "amex-uk-wimbledon",
            "source": "Amex Experiences",
            "title": "The Championships, Wimbledon — Card Member Access & Hospitality",
            "category": "Sports",
            "location": "London, UK",
            "country": "GB",
            "date": "2027-06-28",
            "cost": "Amex Card / Presale",
            "url": "https://www.americanexpress.com/en-gb/benefits/entertainment/",
            "summary": "Official Amex Experiences partner access, ticket drops, and on-site Card Member Lounge.",
        },
        {
            "id": "amex-uk-nt",
            "source": "Amex Experiences",
            "title": "National Theatre — Amex Preferred & Presale Tickets",
            "category": "Theatre",
            "location": "South Bank, London, UK",
            "country": "GB",
            "date": "Ongoing",
            "cost": "Amex Card",
            "url": "https://www.americanexpress.com/en-gb/benefits/entertainment/",
            "summary": "Priority ticket allocations and presale windows for National Theatre productions.",
        },
        {
            "id": "amex-uk-bst",
            "source": "Amex Experiences",
            "title": "BST Hyde Park & O2 Arena — Amex Presale Tickets",
            "category": "Music",
            "location": "London, UK",
            "country": "GB",
            "date": "2027-06-01",
            "cost": "Amex Presale",
            "url": "https://www.americanexpress.com/en-gb/benefits/entertainment/",
            "summary": "48-hour Amex Presale windows for major UK arena and Hyde Park headline concerts.",
        },
        {
            "id": "priceless-uk-lff",
            "source": "Mastercard Priceless",
            "title": "BFI London Film Festival — Priceless Screenings & Gala Access",
            "category": "Film",
            "location": "London, UK",
            "country": "GB",
            "date": "Seasonal (Oct)",
            "cost": "Mastercard",
            "url": "https://www.priceless.com/",
            "summary": "Curated UK film festival screenings, director Q&As, and Priceless London dining pairings.",
        },
        {
            "id": "priceless-uk-dining",
            "source": "Mastercard Priceless",
            "title": "Priceless London — Chef's Table & West End Experiences",
            "category": "Dining & Culture",
            "location": "London, UK",
            "country": "GB",
            "date": "Ongoing",
            "cost": "Mastercard",
            "url": "https://www.priceless.com/",
            "summary": "Exclusive London restaurant tasting menus, museum after-hours, and theatre packages.",
        },
        {
            "id": "priceless-global-paris",
            "source": "Mastercard Priceless",
            "title": "Priceless Paris — Louvre Private After-Hours Tour",
            "category": "Arts & Culture",
            "location": "Paris, France",
            "country": "FR",
            "date": "Ongoing",
            "cost": "Mastercard",
            "url": "https://www.priceless.com/",
            "summary": "Private evening guided gallery access in Paris.",
        },
        {
            "id": "bonvoy-uk-o2",
            "source": "Marriott Bonvoy Moments",
            "title": "The O2 Arena — Marriott Bonvoy VIP Suite Tickets",
            "category": "Music & Sports",
            "location": "London, UK",
            "country": "GB",
            "date": "Ongoing",
            "cost": "Bonvoy Points",
            "url": "https://moments.marriottbonvoy.com/en-us/search?query=London",
            "summary": "Redeem Bonvoy points for private suite seats and hospitality at The O2 London.",
        },
        {
            "id": "bonvoy-uk-f1",
            "source": "Marriott Bonvoy Moments",
            "title": "British Grand Prix Silverstone — Mercedes-AMG Petronas Paddock",
            "category": "Sports",
            "location": "Silverstone, UK",
            "country": "GB",
            "date": "2027-07-04",
            "cost": "Bonvoy Points Auction",
            "url": "https://moments.marriottbonvoy.com/en-us/search?query=United%20Kingdom",
            "summary": "F1 paddock access, garage tours, and hospitality packages redeemable with Bonvoy points.",
        },
        {
            "id": "bonvoy-uk-manutd",
            "source": "Marriott Bonvoy Moments",
            "title": "Old Trafford — Manchester United Matchday Hospitality",
            "category": "Sports",
            "location": "Manchester, UK",
            "country": "GB",
            "date": "2026-12-15",
            "cost": "Bonvoy Points",
            "url": "https://moments.marriottbonvoy.com/en-us/search?query=Manchester",
            "summary": "VIP matchday seats and pre-match lounge dining at Old Trafford.",
        },
        {
            "id": "bonvoy-global-tokyo",
            "source": "Marriott Bonvoy Moments",
            "title": "Tokyo Michelin Omakase & Sake Pairing",
            "category": "Culinary",
            "location": "Tokyo, Japan",
            "country": "JP",
            "date": "Ongoing",
            "cost": "Bonvoy Points",
            "url": "https://moments.marriottbonvoy.com/en-us/search",
            "summary": "Intimate chef's counter dining experience in Tokyo.",
        },
    ]

    for item in items:
        item["isUK"] = is_uk_location(item.get("location", ""), item.get("title", ""), item.get("country", ""))
    items.sort(key=lambda x: (not x["isUK"], x["source"], x["title"]))
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Experiences & Points JSON feed.")
    parser.add_argument("--out", type=Path, default=Path("data/experiences.json"), help="Output JSON path.")
    args = parser.parse_args()

    events = curated_experiences_fallback()
    uk_count = sum(1 for e in events if e["isUK"])

    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generatedAt": date.today().isoformat(),
        "total": len(events),
        "ukCount": uk_count,
        "portals": {
            "Amex Experiences UK": "https://www.americanexpress.com/en-gb/benefits/entertainment/",
            "Mastercard Priceless": "https://www.priceless.com/",
            "Marriott Bonvoy Moments": "https://moments.marriottbonvoy.com/en-us/search",
        },
        "events": events,
    }
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {args.out} ({len(events)} experiences, {uk_count} in UK).")


if __name__ == "__main__":
    main()
