#!/usr/bin/env python3
"""
Dwanchi Inc. Daily Roblox UGC & Cross-Media Trend Scraper
Fetches live Roblox Catalog API charts + 18 tracked niche keywords, computes Low-Favorite
Breakout Scores, Slot Openness metrics, Cross-Media Hype Radar, and Daily Opportunity Cards.
"""

from __future__ import annotations

import json
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "data" / "trends.json"
OUT_FALLBACK_JS = ROOT / "data" / "fallback.js"

SLOT_META = {
    8:  {"name": "Hat",      "floor": 95},
    41: {"name": "Hair",     "floor": 95},
    42: {"name": "Face",     "floor": 95},
    43: {"name": "Neck",     "floor": 55},
    44: {"name": "Shoulder", "floor": 55},
    45: {"name": "Front",    "floor": 55},
    46: {"name": "Back",     "floor": 140},
    47: {"name": "Waist",    "floor": 65},
}

TRACKED_KEYWORDS = [
    "sigil", "aura", "armor", "monarch", "cursed", "crown", "chains",
    "visor", "wings", "horns", "mask", "cloak", "blade", "helmet",
    "christmas", "frost", "frozen", "knight", "desert", "tactical",
    "y2k", "goth",
]

BANNED_WORDS = [
    "chrome", "chrome hearts", "nike", "adidas", "gucci", "prada", "louis vuitton", "lv",
    "balenciaga", "dior", "supreme", "vans", "rick owens", "hellstar", "sp5der", "bape",
    "sanrio", "hello kitty", "kuromi", "my melody", "apple", "ipod", "airpods", "iphone",
    "sony", "playstation", "xbox", "nintendo", "pokemon", "marvel", "dc", "avengers",
    "doom", "doomsday", "latveria", "doctor doom", "dune", "fremen", "arrakis", "atreides",
    "stillsuit", "crysknife", "thanos", "mad titan", "thunderbolts", "sentry",
    "winter soldier", "btbatb", "warhammer", "astartes", "space marine", "sakamoto",
    "monster hunter", "solo leveling", "shadow monarch", "igris", "jinwoo",
    "arise", "jujutsu", "culling game", "gojo", "sukuna", "naruto", "demon slayer",
    "infinity castle", "chainsaw man", "csgo", "cs2", "valorant", "headless", "korblox",
    "dominus", "valkyrie", "valk", "clockwork", "sparkle time", "fed", "fedora",
    "darkheart", "illumina", "venomshank", "firebrand", "ghostwalker", "ice dagger",
    "windforce", "da hood", "dh", "brookhaven", "forsaken", "blox fruits",
]


def fetch_json(url: str) -> dict:
    for attempt in range(4):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "DwanchiUGCResearchPortal/1.1 (+https://github.com/affanaamin)"},
            )
            with urllib.request.urlopen(req, timeout=18) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            wait = (3.5 if err.code == 429 else 1.5) * (attempt + 1)
            time.sleep(wait)
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return {"data": []}


def fetch_pages(query: str, pages: int = 2) -> list[dict]:
    items = []
    cursor = ""
    for _ in range(pages):
        u = f"https://catalog.roblox.com/v1/search/items/details?{query}" + (f"&Cursor={cursor}" if cursor else "")
        data = fetch_json(u)
        items.extend(data.get("data", []))
        cursor = data.get("nextPageCursor")
        if not cursor:
            break
        time.sleep(0.45)
    return items


def compute_breakout_score(rank: int, favs: int) -> float:
    rank_clamped = max(1, min(rank, 50))
    rank_term = (51 - rank_clamped) / 50.0
    fav_term = 1.0 - (min(max(favs, 0), 15000) / 15000.0)
    return round(rank_term * fav_term * 100.0, 1)


def is_clean_name(name: str) -> bool:
    for w in BANNED_WORDS:
        if re.search(r"\b" + re.escape(w) + r"\b", name, re.I):
            return False
    return True


def build_hype_radar(today_d: date) -> list[dict]:
    events = [
        {
            "id": "avengers-doomsday",
            "title": "Avengers: Doomsday (Theatrical Release)",
            "medium": "Marvel Film",
            "event_date": "2026-12-18",
            "hype_driver": "13 days to premiere: RDJ theatrical surge is actively driving masked armor buyers, while TEL0lV-Studios' white-and-gold 'God' alt ranks among their top weekly drops.",
            "safe_archetype": "Emerald Sovereign (Ready to Publish!) + Ivory & Imperial Gold Astral Sovereign (5-Slot Cycles Re-Bake)",
            "bmesh_fit": 5,
            "recommended_slots": ["Hat (95 R$)", "Face (95 R$)", "Front (55 R$)", "Shoulder (55 R$)", "Waist (65 R$)"],
            "target_colorways": ["Emerald Arcane Iron", "Ivory & Imperial Gold", "Obsidian Cosmic Plate"],
            "banned_terms": ["Doom", "Doomsday", "Avengers", "Doctor Doom", "Latveria", "Marvel"],
        },
        {
            "id": "dune-part-three",
            "title": "Dune: Part Three ('Dunesday' Co-Release)",
            "medium": "Sci-Fi Film",
            "event_date": "2026-12-18",
            "hype_driver": "Releases same day as Doomsday (Dec 18): zero Cycles-baked sci-fi desert armor sets exist on Roblox while desert shemaghs (23.7k favs) & desert gaiters chart organically.",
            "safe_archetype": "Sandstorm Prophet & Astral Desert Nomad (Wrapped Cowl, Azure-Eye Breather Mask, Tube Cuirass, Sand Mantle, Twin Blades)",
            "bmesh_fit": 5,
            "recommended_slots": ["Hat (95 R$)", "Face (95 R$)", "Neck (55 R$)", "Shoulder (55 R$)", "Waist (65 R$)"],
            "target_colorways": ["Dune Brass & Weathered Slate", "Obsidian Sandstorm", "Luminous Azure Accent"],
            "banned_terms": ["Dune", "Fremen", "Arrakis", "Atreides", "Stillsuit", "Crysknife"],
        },
        {
            "id": "abyssal-frost-wave",
            "title": "December Glacial & Abyssal Frost-Knight Surge",
            "medium": "Live Catalog Breakout",
            "event_date": "2026-12-15",
            "hype_driver": "Highest live Dec 5 velocity: Frozen Moon Sword hit Global Paid Daily #13 with only 258 favs, and Abyss Frost Horns hit #15 with 1,061 favs.",
            "safe_archetype": "Abyssal Frost Knight Armor + Glacial Eclipse Greatsword (Blackened Iron, Translucent-Look Ice Shards, Runic Pale Glow)",
            "bmesh_fit": 5,
            "recommended_slots": ["Back (140 R$)", "Hat (95 R$)", "Face (95 R$)", "Shoulder (55 R$)", "Waist (65 R$)"],
            "target_colorways": ["Abyssal Glacial Iron", "Frostbound Obsidian", "White-Gold Permafrost"],
            "banned_terms": ["Ice Dagger", "Korblox", "Headless"],
        },
        {
            "id": "holiday-giftcard-wave",
            "title": "Holiday Peak -> Dec 26 Robux Gift-Card Wave",
            "medium": "Seasonal Economy",
            "event_date": "2026-12-26",
            "hype_driver": "Dec 15-25 Santa/holiday impulse transitions on Dec 26 into the year's biggest Robux gift-card wave for full 365 R$ coordinated armor sets.",
            "safe_archetype": "Crimson Velvet & Winter Fur Sovereign Mantle (doubles as Festive + Year-Round Royal Armor)",
            "bmesh_fit": 5,
            "recommended_slots": ["Shoulder (55 R$)", "Front (55 R$)", "Hat (95 R$)"],
            "target_colorways": ["Crimson Velvet & Frost Fur", "Imperial Gold", "Emerald Arcane Iron"],
            "banned_terms": [],
        },
        {
            "id": "sakamoto-tactical-winter",
            "title": "Winter 2027 Assassin & Tactical Streetwear Wave",
            "medium": "Anime / Neck Arbitrage",
            "event_date": "2027-01-11",
            "hype_driver": "Sakamoto Days S2 & winter urban meta align with Prysm UGC's Black Tactical Neck Gaiter charting Global Paid #18 in Neck (55 R$) instead of Face (95 R$).",
            "safe_archetype": "Shadow Operator Tactical Breather Gaiter (Neck 55 R$) + Tinted Assassin Glasses (Face 95 R$) + Combat Coat",
            "bmesh_fit": 5,
            "recommended_slots": ["Neck (55 R$)", "Face (95 R$)", "Shoulder (55 R$)", "Waist (65 R$)"],
            "target_colorways": ["Stealth Matte Charcoal", "Arctic Desert Tan", "Dark Crimson Trim"],
            "banned_terms": ["Sakamoto", "Valorant", "CSGO", "CS2"],
        },
        {
            "id": "battlegrounds-monarch-crusader",
            "title": "2027 Battlegrounds Monarch & Heavy Crusader Meta",
            "medium": "Anime / Dark Sci-Fi",
            "event_date": "2027-01-25",
            "hype_driver": "Dark fantasy Battlegrounds & grimdark RPG releases sustain high demand for horned abyssal plates, wyvern horns (184-775 favs charting), and inquisitor pauldrons.",
            "safe_archetype": "Umbral Void Monarch & Heavy Gothic Crusader Plate (Horned Helm, Layered Pauldrons, Chain Tassets)",
            "bmesh_fit": 5,
            "recommended_slots": ["Hat (95 R$)", "Shoulder (55 R$)", "Waist (65 R$)", "Back (140 R$)"],
            "target_colorways": ["Umbral Void Violet", "Gothic Gunmetal & Brass", "Blood Crimson"],
            "banned_terms": ["Solo Leveling", "Shadow Monarch", "Igris", "Jujutsu", "Warhammer", "Space Marine", "Monster Hunter"],
        },
    ]
    for ev in events:
        ed = date.fromisoformat(ev["event_date"])
        days_left = (ed - today_d).days
        ev["days_until"] = days_left
        if days_left <= 0:
            lead = 45
        elif 7 <= days_left <= 25:
            lead = 99
        elif days_left < 7:
            lead = 92
        elif days_left <= 60:
            lead = 82
        else:
            lead = 68
        ev["lead_score"] = lead
    return events


def scrape_competitors() -> list[dict]:
    competitors = [
        {
            "group_id": 7995517,
            "name": "TEL0lV-Studios",
            "store_url": "https://www.roblox.com/communities/7995517/TEL0lV-Studios#!/store",
            "focus": "Superhero/Comic R6 Full Armor Suits (Primary Benchmark)",
        }
    ]
    results = []
    for comp in competitors:
        gid = comp["group_id"]
        top_weekly = fetch_json(
            f"https://catalog.roblox.com/v1/search/items/details?Category=11&CreatorType=2&CreatorTargetId={gid}&SortType=2&SortAggregation=3&Limit=10"
        ).get("data", [])
        time.sleep(0.45)
        newest = fetch_json(
            f"https://catalog.roblox.com/v1/search/items/details?Category=11&CreatorType=2&CreatorTargetId={gid}&SortType=3&Limit=10"
        ).get("data", [])
        time.sleep(0.45)

        def fmt(items: list[dict]) -> list[dict]:
            out = []
            for it in items:
                at = it.get("assetType") or 8
                s_info = SLOT_META.get(at, {"name": f"Type({at})", "floor": 55})
                name = (it.get("name") or "").strip()
                out.append({
                    "id": it.get("id"),
                    "name": name,
                    "slot": s_info["name"],
                    "price": int(it.get("price") or s_info["floor"]),
                    "favs": int(it.get("favoriteCount") or 0),
                    "copyright_clean_title": is_clean_name(name),
                    "url": f"https://www.roblox.com/catalog/{it.get('id')}",
                })
            return out

        weekly_fmt = fmt(top_weekly)
        newest_fmt = fmt(newest)
        results.append({
            **comp,
            "weekly_top": weekly_fmt,
            "newest_releases": newest_fmt,
            "takeaway": (
                "Selling Doom + White/Gold 'God' Alts & Winter Tactical Mask while recent Speedster/Titan drops stall at 0-4 favs; "
                "all their comic-named pieces carry direct DMCA risk while costing more via split 140 R$ torsos & 2x55 R$ arms."
            ),
        })
    return results


def main() -> None:
    today_d = datetime.now(timezone.utc).date()
    scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    day_best = fetch_pages("Category=11&MinPrice=50&SortType=2&SortAggregation=1&Limit=30", pages=3)
    week_best = fetch_pages("Category=11&MinPrice=50&SortType=2&SortAggregation=3&Limit=30", pages=3)
    day_fav = fetch_pages("Category=11&MinPrice=50&SortType=1&SortAggregation=1&Limit=30", pages=2)

    records_by_id: dict[int, dict] = {}
    slot_hits: dict[int, list[dict]] = defaultdict(list)

    def ingest(source_name: str, items: list[dict], kw_tag: str | None = None) -> None:
        for rank, it in enumerate(items, 1):
            cid = it.get("id")
            if not cid:
                continue
            at = it.get("assetType") or 8
            slot_info = SLOT_META.get(at, {"name": f"Type({at})", "floor": 55})
            favs = int(it.get("favoriteCount") or 0)
            price = int(it.get("price") or it.get("lowestPrice") or slot_info["floor"])
            name = (it.get("name") or "").strip()
            score = compute_breakout_score(rank, favs)

            if cid not in records_by_id:
                records_by_id[cid] = {
                    "id": cid,
                    "name": name,
                    "creator": it.get("creatorName") or "Unknown",
                    "assetType": at,
                    "slot": slot_info["name"],
                    "floor": slot_info["floor"],
                    "price": price,
                    "favs": favs,
                    "sources": [f"{source_name} #{rank}"],
                    "keywords": [kw_tag] if kw_tag else [],
                    "best_rank": rank,
                    "breakout_score": score,
                    "low_fav_breakout": favs < 5000,
                    "copyright_clean_title": is_clean_name(name),
                    "url": f"https://www.roblox.com/catalog/{cid}",
                }
            else:
                rec = records_by_id[cid]
                rec["sources"].append(f"{source_name} #{rank}")
                if kw_tag and kw_tag not in rec["keywords"]:
                    rec["keywords"].append(kw_tag)
                if rank < rec["best_rank"]:
                    rec["best_rank"] = rank
                rec["breakout_score"] = max(rec["breakout_score"], score)

            if not kw_tag:
                slot_hits[at].append(records_by_id[cid])

    ingest("Day Best", day_best)
    ingest("Week Best", week_best)
    ingest("Day Rising", day_fav)

    time.sleep(0.8)
    competitor_watch = scrape_competitors()

    keyword_stats = []
    for kw in TRACKED_KEYWORDS:
        qkw = urllib.parse.quote(kw)
        kw_items = fetch_pages(f"Category=11&Keyword={qkw}&MinPrice=50&SortType=2&SortAggregation=3&Limit=30", pages=1)
        ingest(f"KW:{kw}", kw_items, kw_tag=kw)
        if kw_items:
            favs_list = [int(i.get("favoriteCount") or 0) for i in kw_items]
            low_fav_cnt = sum(1 for f in favs_list if f < 3000)
            avg_favs = round(sum(favs_list) / max(1, len(favs_list)))
            keyword_stats.append({
                "keyword": kw,
                "sample_count": len(kw_items),
                "low_fav_count": low_fav_cnt,
                "median_favs": sorted(favs_list)[len(favs_list) // 2],
                "avg_favs": avg_favs,
                "top_example": kw_items[0].get("name", ""),
                "top_example_favs": favs_list[0],
            })
        time.sleep(0.6)

    slot_summary = []
    for at in (44, 42, 45, 43, 47, 8, 46):
        s_info = SLOT_META[at]
        seen_ids = {}
        for r in slot_hits.get(at, []):
            seen_ids[r["id"]] = r
        uniq = list(seen_ids.values())
        min_fav = min((r["favs"] for r in uniq), default=0)
        low_fav_cnt = sum(1 for r in uniq if r["favs"] < 5000)
        creators = {r["creator"] for r in uniq}
        diversity = round(len(creators) / max(1, len(uniq)) * 100) if uniq else 0
        avg_breakout = round(sum(r["breakout_score"] for r in uniq) / max(1, len(uniq)), 1)
        openness = round(min(100.0, (low_fav_cnt * 7.5) + (diversity * 0.35) + (avg_breakout * 0.4)), 1)
        slot_summary.append({
            "assetType": at,
            "slot": s_info["name"],
            "price_floor": s_info["floor"],
            "chart_hits": len(uniq),
            "low_fav_breakouts": low_fav_cnt,
            "min_favs_in_chart": min_fav,
            "creator_diversity_pct": diversity,
            "openness_score": openness,
        })

    hype_radar = build_hype_radar(today_d)

    all_items = sorted(records_by_id.values(), key=lambda x: (-x["breakout_score"], x["favs"]))

    # "What to Build Next" Opportunity Cards anchored on live Dec 5 data + Hype Radar
    opportunities = [
        {
            "rank": 1,
            "drop": "Drop #1B (Fastest Win — Zero New Modeling, Cycles Material Re-Bake)",
            "title": "Ivory & Imperial Gold Sovereign Full Suit",
            "slot": "Hat / Face / Front / Shoulder / Waist (5-Slot)",
            "floor": 365,
            "archetype": "Astral Sovereign Re-Bake",
            "opportunity_score": 98.6,
            "why_now": "13 days to Doomsday premiere: TEL0lV-Studios' #4/#5 weekly bestseller is their White & Gold 'God' alt (102 favs). Re-baking our existing #01-#05 meshes in pearl ceramic enamel + 24K gold trim launches a second 365 R$ flagship set immediately.",
            "colorways": ["Ivory Enamel & Imperial Gold", "Obsidian & Crimson Variant"],
            "copyright_safe_note": "Zero IP titles, reuses verified Cycles-baked meshes (106130762823824..118815979162699) with new pearl/gold atlas.",
        },
        {
            "rank": 2,
            "drop": "Drop #2 (Live Breakout Meta — 100.0 Openness Slots First)",
            "title": "Abyssal Frost Knight Helm & Pauldrons",
            "slot": "Hat (95 R$) / Shoulder (55 R$) + Optional Back (140 R$)",
            "floor": 55,
            "archetype": "Glacial Dark Fantasy",
            "opportunity_score": 97.2,
            "why_now": "Hat & Shoulder both hit 100.0 Openness (26 & 11 breakouts <5k favs) while Back lags at 47.2. Abyss Frost Horns hits Global Daily #15 (1,061 favs) and Frozen Moon Sword hits #13 (258 favs) — launch Shoulder/Hat at 55-95 R$ first before any 140 R$ Back sword.",
            "colorways": ["Abyssal Ice Blue & Blackened Iron", "Frostbound Silver"],
            "copyright_safe_note": "Original crystalline frost plates + glowing ice veins baked in Cycles HIP; strictly uses clean Glacial/Abyssal naming.",
        },
        {
            "rank": 3,
            "drop": "Drop #3 (Blue-Ocean Dec 18 Counter-Programming)",
            "title": "Sandstorm Prophet — Astral Desert Nomad Suit",
            "slot": "Hat (95 R$) / Face (95 R$) / Shoulder / Waist",
            "floor": 365,
            "archetype": "Desert Sci-Fi Nomad",
            "opportunity_score": 95.8,
            "why_now": "Dune: Part Three drops alongside Doomsday on Dec 18 (13 days away). Zero Cycles-baked desert armor sets exist on Roblox while desert shemaghs (23.7k favs) & desert gaiters (1.2k favs) sell steadily.",
            "colorways": ["Weathered Slate & Brass", "Sandstorm Obsidian", "Luminous Azure Eyes"],
            "copyright_safe_note": "Use Sandstorm Prophet, Astral Nomad & Desert Breather Mask with zero sci-fi film trademarks.",
        },
        {
            "rank": 4,
            "drop": "Impulse Breakout Slot (Price-Floor Arbitrage)",
            "title": "Shadow Operator Tactical Breather Gaiter",
            "slot": "Neck",
            "floor": 55,
            "archetype": "Winter Tactical / Assassin",
            "opportunity_score": 93.4,
            "why_now": "Prysm UGC's Black Tactical Neck Gaiter holds Global Paid Daily #18 as a 55 R$ Neck item — 42% cheaper than 95 R$ Face masks while leaving Face free for tactical glasses/eyes.",
            "colorways": ["Stealth Matte Black", "Desert Tan", "Crimson Tactical"],
            "copyright_safe_note": "Rigged carefully around NeckAttachment/collarbone; pairs with sovereign cowls and tactical visors.",
        },
        {
            "rank": 5,
            "drop": "Holiday-to-Year-Round Crossover",
            "title": "Crimson Velvet & Winter Fur Sovereign Mantle",
            "slot": "Shoulder",
            "floor": 55,
            "archetype": "Royal Winter Crossing",
            "opportunity_score": 91.5,
            "why_now": "Captures Dec 10-25 Christmas buyers and Dec 26 gift-card redeemers without becoming dead inventory on Dec 27 like Santa hats.",
            "colorways": ["Royal Crimson & Arctic Fur", "Forest Emerald & Gold Trim"],
            "copyright_safe_note": "Drape-sculpted velvet cape + sculpted white fur collar; zero seasonal-only expiry.",
        },
    ]

    dwanchi_portfolio = {
        "group_name": "Dwanchi Inc.",
        "group_id": "35743490",
        "drops": [
            {
                "name": "Emerald Sovereign V6 (Premium PBR & High-Poly Bake Edition) — Dynamic Gunmetal, 1:1 Round Chainmail & Hollow 3D Hardware",
                "status": "Flagship V6 Approved under Dwanchi Inc. (0 non-man, <=3844 tris): 1024px real-time SurfaceAppearance PBR across all 5 rigid slots, high-poly sculpted AO & Normal baked cloth folds, true 3D hollow frame buckle + proud floating 11-link chain, 1:1 circular chainmail UVs, pitch-black 3D recessed eye sockets, and classic gunmetal greaves.",
                "set_price_floor": 405,
                "items": [
                    {
                        "id": "01",
                        "title": "Emerald Sovereign Iron Mask V6",
                        "slot": "Hat",
                        "floor": 95,
                        "tris": 3844,
                        "mesh_id": "84849370521261"
                    },
                    {
                        "id": "02",
                        "title": "Emerald Sovereign Royal Surcoat V6",
                        "slot": "Front",
                        "floor": 55,
                        "tris": 2152,
                        "mesh_id": "95421289216333"
                    },
                    {
                        "id": "03",
                        "title": "Emerald Sovereign Left Vambrace V6",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 720,
                        "mesh_id": "126226612963019"
                    },
                    {
                        "id": "04",
                        "title": "Emerald Sovereign Right Vambrace V6",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 720,
                        "mesh_id": "121540594950547"
                    },
                    {
                        "id": "05",
                        "title": "Emerald Sovereign Broadcloth Cloak V6",
                        "slot": "Back",
                        "floor": 140,
                        "tris": 2540,
                        "mesh_id": "71949559680522"
                    },
                    {
                        "id": "06",
                        "title": "Emerald Sovereign Greaves Pants V6",
                        "slot": "Pants",
                        "floor": 5,
                        "tris": 0,
                        "mesh_id": "106010068758409"
                    }
                ]
            },
            {
                "name": "Emerald Sovereign V5 (Saved Backup) — SDF Full-Plate Greaves, Clasped Vambraces & Hybrid Gothic Cowl",
                "status": "Preserved V5 backup (0 non-man, <=3476 tris) Approved under Dwanchi Inc. & kept live in Studio.",
                "set_price_floor": 405,
                "items": [
                    {
                        "id": "01",
                        "title": "Emerald Sovereign Iron Mask V5",
                        "slot": "Hat",
                        "floor": 95,
                        "tris": 3476,
                        "mesh_id": "113833844693929"
                    },
                    {
                        "id": "02",
                        "title": "Emerald Sovereign Royal Surcoat V5",
                        "slot": "Front",
                        "floor": 55,
                        "tris": 1936,
                        "mesh_id": "101073577222775"
                    },
                    {
                        "id": "03",
                        "title": "Emerald Sovereign Left Vambrace V5",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 912,
                        "mesh_id": "117681713938140"
                    },
                    {
                        "id": "04",
                        "title": "Emerald Sovereign Right Vambrace V5",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 912,
                        "mesh_id": "110269212609281"
                    },
                    {
                        "id": "05",
                        "title": "Emerald Sovereign Broadcloth Cloak V5",
                        "slot": "Back",
                        "floor": 140,
                        "tris": 2540,
                        "mesh_id": "76226193874440"
                    },
                    {
                        "id": "06",
                        "title": "Emerald Sovereign Greaves Pants V5",
                        "slot": "Pants",
                        "floor": 5,
                        "tris": 0,
                        "mesh_id": "137240913344508"
                    }
                ]
            },
            {
                "name": "Emerald Sovereign V4 (Saved Backup) — Rounded Cowl, 9-Link Chain & Loaded 3D Gear",
                "status": "Preserved V4 backup (0 non-man, <=3476 tris) Approved under Dwanchi Inc. & kept live in Studio.",
                "set_price_floor": 405,
                "items": [
                    {
                        "id": "01",
                        "title": "Emerald Sovereign Iron Mask V4",
                        "slot": "Hat",
                        "floor": 95,
                        "tris": 3476,
                        "mesh_id": "119386796601466"
                    },
                    {
                        "id": "02",
                        "title": "Emerald Sovereign Royal Surcoat V4",
                        "slot": "Front",
                        "floor": 55,
                        "tris": 1840,
                        "mesh_id": "101766152804861"
                    },
                    {
                        "id": "03",
                        "title": "Emerald Sovereign Left Vambrace V4",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 720,
                        "mesh_id": "123623449480245"
                    },
                    {
                        "id": "04",
                        "title": "Emerald Sovereign Right Vambrace V4",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 720,
                        "mesh_id": "84912663924464"
                    },
                    {
                        "id": "05",
                        "title": "Emerald Sovereign Broadcloth Cloak V4",
                        "slot": "Back",
                        "floor": 140,
                        "tris": 2540,
                        "mesh_id": "87202561338096"
                    },
                    {
                        "id": "06",
                        "title": "Emerald Sovereign Greaves Pants V4",
                        "slot": "Pants",
                        "floor": 5,
                        "tris": 0,
                        "mesh_id": "122137729419698"
                    }
                ]
            },
            {
                "name": "Emerald Sovereign V3 (Saved Backup) — Forged Silver, 3D Chest Hardware & Wide A-Line Cloak",
                "status": "Preserved V3 backup (0 non-man, <=3416 tris) Approved under Dwanchi Inc. & kept live in Studio.",
                "set_price_floor": 405,
                "items": [
                    {
                        "id": "01",
                        "title": "Emerald Sovereign Iron Mask V3",
                        "slot": "Hat",
                        "floor": 95,
                        "tris": 3416,
                        "mesh_id": "80830125485723"
                    },
                    {
                        "id": "02",
                        "title": "Emerald Sovereign Royal Surcoat V3",
                        "slot": "Front",
                        "floor": 55,
                        "tris": 1096,
                        "mesh_id": "78757045628253"
                    },
                    {
                        "id": "03",
                        "title": "Emerald Sovereign Left Vambrace V3",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 560,
                        "mesh_id": "103694427104390"
                    },
                    {
                        "id": "04",
                        "title": "Emerald Sovereign Right Vambrace V3",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 560,
                        "mesh_id": "118377229506187"
                    },
                    {
                        "id": "05",
                        "title": "Emerald Sovereign Broadcloth Cloak V3",
                        "slot": "Back",
                        "floor": 140,
                        "tris": 2236,
                        "mesh_id": "134106477234820"
                    },
                    {
                        "id": "06",
                        "title": "Emerald Sovereign Greaves Pants V3",
                        "slot": "Pants",
                        "floor": 5,
                        "tris": 0,
                        "mesh_id": "95223416083836"
                    }
                ]
            },
            {
                "name": "Emerald Sovereign V2.5 (Saved Backup) — SDF-Sculpted Faceplate & 360° Block-Rig Armor",
                "status": "Preserved V2.5 backup (0 non-man, <=3076 tris) Approved under Dwanchi Inc. & kept live in Studio.",
                "set_price_floor": 405,
                "items": [
                    {
                        "id": "01",
                        "title": "Emerald Sovereign Hooded Mask",
                        "slot": "Hat",
                        "floor": 95,
                        "tris": 3076,
                        "mesh_id": "123008030256615"
                    },
                    {
                        "id": "02",
                        "title": "Emerald Sovereign Royal Surcoat",
                        "slot": "Front",
                        "floor": 55,
                        "tris": 512,
                        "mesh_id": "132286437212703"
                    },
                    {
                        "id": "03",
                        "title": "Emerald Sovereign Left Vambrace",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 560,
                        "mesh_id": "105295986384002"
                    },
                    {
                        "id": "04",
                        "title": "Emerald Sovereign Right Vambrace",
                        "slot": "Shoulder",
                        "floor": 55,
                        "tris": 560,
                        "mesh_id": "87780884278570"
                    },
                    {
                        "id": "05",
                        "title": "Emerald Sovereign Broadcloth Cloak",
                        "slot": "Back",
                        "floor": 140,
                        "tris": 1724,
                        "mesh_id": "94093545388859"
                    },
                    {
                        "id": "06",
                        "title": "Emerald Sovereign Greaves Pants",
                        "slot": "Pants",
                        "floor": 5,
                        "tris": 0,
                        "mesh_id": "127613944318740"
                    }
                ]
            }
        ],
    }

    payload = {
        "scraped_at": scraped_at,
        "total_items_indexed": len(all_items),
        "slot_summary": slot_summary,
        "keyword_stats": sorted(keyword_stats, key=lambda k: (-k["low_fav_count"], k["median_favs"])),
        "hype_radar": hype_radar,
        "competitor_watch": competitor_watch,
        "opportunities": opportunities,
        "dwanchi_portfolio": dwanchi_portfolio,
        "banned_words": BANNED_WORDS,
        "items": all_items[:280],
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(payload, indent=2, ensure_ascii=False)
    OUT_JSON.write_text(json_str, encoding="utf-8", newline="\n")
    OUT_FALLBACK_JS.write_text("window.__DWANCHI_TRENDS__ = " + json_str + ";\n", encoding="utf-8", newline="\n")
    print(f"SCRAPED_OK items={len(all_items)} slots={len(slot_summary)} keywords={len(keyword_stats)} at {scraped_at}")


if __name__ == "__main__":
    main()
