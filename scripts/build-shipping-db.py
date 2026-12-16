"""
Build shipping-items.json for the web app.

Generates a JSON list of all shippable items (with quality variants) from the
game's own inventory table. The browser loads this and merges it with the save
file's shipping data so that items the player hasn't shipped yet still appear
as "Not Shipped".

Icons, and the few names the game keeps in a separate string table, come from
the guide data.

Usage:
    python scripts/build-shipping-db.py
"""

from __future__ import annotations

import json
import os
import re
import sys

from game_data import INVENTORY_PATH, ROOT, load_inventory

DATA_DIR = os.path.join(ROOT, "data", "guide-items")
OUT_PATH = os.path.join(ROOT, "web", "public", "data", "shipping-items.json")

EXCLUDE_CATEGORIES = {
    "Quest", "Test", "TBD", "None", "ItemUpgrade",
    "Wallpapers", "Window", "Floors",
}

# Sellable, but not something you ship for completion. These are left out of
# the progress totals; the app only shows the ones the player has shipped.
OPTIONAL_CATEGORIES = {
    "Outfit",
    "Furniture",
    "Decor", "Decoration",
    "Tool", "Weapon", "Blueprint", "ArtisanEquipment", "ResourceEquipment",
}

QUALITY_BY_SUFFIX = {
    "-a": "bronze",
    "-b": "silver",
    "-c": "gold",
    "-d": "osmium",
}

# Some rows hold a localization key instead of a readable category.
UNRESOLVED_CATEGORY = re.compile(r"[0-9A-Fa-f]{32}|item_\w+_inventoryDisplayCategory")


def _category(item: dict) -> str:
    cat = item["category"]
    return item["displayKey"] if UNRESOLVED_CATEGORY.fullmatch(cat) else cat


def _same_name(a: str, b: str) -> bool:
    """Compare names ignoring case and spacing ("Padthai" / "Pad thai")."""
    return a.replace(" ", "").lower() == b.replace(" ", "").lower()


def main() -> int:
    names_path = os.path.join(DATA_DIR, "item_names_en.json")
    summary_path = os.path.join(DATA_DIR, "items_summary.json")

    for p, hint in (
        (INVENTORY_PATH, "See data/game-extract/README.md."),
        (names_path, "Run fetch_guide_items.py first."),
        (summary_path, "Run fetch_guide_items.py first."),
    ):
        if not os.path.exists(p):
            print(f"Missing: {p}\n{hint}", file=sys.stderr)
            return 1

    inventory = load_inventory()
    with open(names_path, "r", encoding="utf-8") as f:
        guide_names = json.load(f)
    with open(summary_path, "r", encoding="utf-8") as f:
        icons = {e["id"]: e.get("iconName", "") for e in json.load(f)
                 if isinstance(e, dict) and "id" in e}

    def display_name(iid: str) -> str:
        guide = guide_names.get(iid, {})
        return inventory[iid]["name"] or guide.get("name") or iid

    result: list[dict] = []
    variant_count = 0
    optional_count = 0

    for iid, item in inventory.items():
        cat = _category(item)
        if cat in EXCLUDE_CATEGORIES or item["sellPrice"] <= 0:
            continue

        quality = QUALITY_BY_SUFFIX.get(iid[-2:])
        base_id = iid[:-2] if quality else iid
        name = item["name"] or display_name(base_id)

        rec: dict = {
            "id": iid,
            "name": name,
            "category": cat,
            "iconName": icons.get(iid) or icons.get(base_id, ""),
            "sellPrice": item["sellPrice"],
        }
        if quality:
            variant_count += 1
            # "Bronze sculpture" already says it; don't label it "(Bronze)" too.
            if _same_name(name, display_name(base_id)):
                rec["quality"] = quality
        if cat in OPTIONAL_CATEGORIES:
            optional_count += 1
            rec["optional"] = True
        result.append(rec)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))

    size_kb = os.path.getsize(OUT_PATH) / 1024
    print(f"Wrote {OUT_PATH}")
    print(f"  {len(result) - variant_count} base items + {variant_count} quality variants = {len(result)} total")
    print(f"  {len(result) - optional_count} count toward completion, {optional_count} optional")
    print(f"  {size_kb:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
