"""Load the raw DataTable exports in data/game-extract (see its README)."""

from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INVENTORY_PATH = os.path.join(ROOT, "data", "game-extract", "DT_InventoryItems.json")


def _text(prop: dict | None) -> str:
    """Inline English text, or "" when the text lives in a separate string table."""
    return ((prop or {}).get("CultureInvariantString") or "").strip()


def load_inventory() -> dict[str, dict]:
    """Return {item_id: {name, description, sellPrice, category, displayKey}}."""
    with open(INVENTORY_PATH, "r", encoding="utf-8-sig") as f:
        rows = json.load(f)["Exports"][0]["Table"]["Data"]

    items: dict[str, dict] = {}
    for row in rows:
        props = {p["Name"]: p for p in row["Value"]}
        items[row["Name"]] = {
            "name": _text(props.get("name")),
            "description": _text(props.get("description")),
            "sellPrice": props["sellPrice"]["Value"],
            "category": props["inventoryDisplayCategory"]["Value"] or "",
            "displayKey": props["displayKey"]["Value"] or "",
        }
    return items
