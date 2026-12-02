import json
import os
import re
import requests
from lupa import LuaRuntime

WIKI_API = "https://leagueoflegends.com"
OUTPUT_FILE = "data/wr_items.json"

def fetch_wr_lua_table():
    params = {
        "action": "query",
        "prop": "revisions",
        "titles": "Module:WRItemData/data",
        "rvprop": "content",
        "rvslots": "main",
        "format": "json"
    }
    headers = {"User-Agent": "WildRiftBuilderAndroidBot/1.0"}
    res = requests.get(WIKI_API, params=params, headers=headers).json()
    pages = res["query"]["pages"]
    page_id = next(iter(pages))
    return pages[page_id]["revisions"][0]["slots"]["main"]["*"]

def clean_wikitext(text):
    if not text:
        return ""
    # Limpia plantillas de la wiki como {{as|50% AD}} o [[Slow]] dejando texto limpio del juego
    text = re.sub(r'\{\{as\|([^|}]+)(?:\|[^}]*)?\}\}', r'\1', text)
    text = re.sub(r'\{\{tt\|([^|}]+)\|[^}]*\}\}', r'\1', text)
    text = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]+)\]\]', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    return text.strip()

def map_category(lua_item, stats):
    name = lua_item.get("name", "")
    tier = lua_item.get("tier", 0)
    menus = [str(m).lower() for m in lua_item.get("menu", {}).values()] if lua_item.get("menu") else []
    
    if "enchant" in name.lower() or "enchantment" in menus:
        return "Encantamientos"
    if "boots" in name.lower() or "greaves" in name.lower() or "steelcaps" in name.lower() or "boots" in menus:
        return "Botas"
    if "support" in menus:
        return "Soporte"
    if "defense" in menus or (stats["armor"] > 0 or stats["mr"] > 0) and stats["ad"] == 0 and stats["ap"] == 0:
        return "Defensa"
    if "magic" in menus or stats["ap"] > 0:
        return "Magia"
    if "marksman" in menus or "attack speed" in menus:
        return "Tirador"
    if "assassin" in menus or "lethality" in menus:
        return "Asesino"
    return "Peleador"

def build_description(data):
    parts = []
    effects = dict(data["effects"]) if data["effects"] else {}
    for key, eff in effects.items():
        if isinstance(eff, str):
            parts.append(clean_wikitext(eff))
        else:
            eff_dict = dict(eff)
            eff_name = eff_dict.get("name", "")
            eff_desc = clean_wikitext(eff_dict.get("desc", ""))
            if eff_name and eff_desc:
                parts.append(f"{eff_name}: {eff_desc}")
            elif eff_desc:
                parts.append(eff_desc)
    return " ".join(parts)

def main():
    lua_raw = fetch_wr_lua_table()
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua_table = lua.execute(lua_raw)

    items_list = []

    for item_name, data in lua_table.items():
        # Solo ítems terminados (tier 3), botas mejoradas o encantamientos activos
        tier = data["tier"] if "tier" in data else 0
        removed = data["removed"] if "removed" in data else False
        if removed or tier < 2:
            continue

        raw_stats = dict(data["stats"]) if data["stats"] else {}
        stats = {
            "hp": float(raw_stats.get("hp", 0.0)),
            "ad": float(raw_stats.get("ad", 0.0)),
            "ap": float(raw_stats.get("ap", 0.0)),
            "armor": float(raw_stats.get("armor", 0.0)),
            "mr": float(raw_stats.get("mr", 0.0)),
            "abilityHaste": int(raw_stats.get("ah", 0))
        }

        icon_filename = data["icon"] if "icon" in data else f"{item_name} item WR.png"
        safe_icon = icon_filename.replace(" ", "_")
        icon_url = f"https://leagueoflegends.com{safe_icon}"

        item_id = re.sub(r'[^a-z0-9_]', '', item_name.lower().replace(" ", "_"))
        ap_mult = 0.30 if "rabadon" in item_id else 0.0

        items_list.append({
            "id": item_id,
            "name": item_name,
            "category": map_category({"name": item_name, "tier": tier, "menu": data["menu"]}, stats),
            "cost": int(data["buy"]) if "buy" in data and data["buy"] else 0,
            "iconId": icon_url,
            "stats": stats,
            "description": build_description(data),
            "apMultiplier": ap_mult
        })

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(items_list, f, ensure_ascii=False, indent=2)

    print(f"JSON generado con {len(items_list)} ítems de Wild Rift.")

if __name__ == "__main__":
    main()
