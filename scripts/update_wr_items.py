import json
import re
import time
import requests
from bs4 import BeautifulSoup

WIKI_API = "https://leagueoflegends.com"
HEADERS = {"User-Agent": "WildRiftBuilderBot/1.0"}

# Traducciones de nombres y categorías principales al español
CATEGORY_MAP = {
    "Peleador": ["trinity", "sundered", "divine", "cleaver", "sterak", "death", "titanic", "shojin", "maw", "hullbreaker", "wit", "chempunk", "guardian", "eclipse", "stridebreaker", "spear", "overlord", "experimental", "goredrinker"],
    "Asesino": ["youmuu", "duskblade", "edge_of_night", "serpent", "serylda", "collector", "axiom", "hubris", "profane", "opportunity"],
    "Tirador": ["infinity_edge", "bloodthirster", "magnetic", "mortal", "ruined_king", "terminus", "essence", "navori", "phantom", "runaan", "shieldbow", "manamune", "muramana", "rapid", "statikk", "stormrazor", "guinsoo", "lord_dominik", "yun_tal", "fiendhunter", "galeforce", "kraken"],
    "Magia": ["rabadon", "infinity_orb", "riftmaker", "crown", "psychic", "liandry", "luden", "morello", "lich", "nashor", "cosmic", "horizon", "rylai", "rod_of_ages", "seraph", "archangel", "banshee", "void_staff", "cryptbloom", "malignance", "blackfire", "stormsurge", "bloodletter"],
    "Defensa": ["heartsteel", "twinguard", "sunfire", "thornmail", "force_of_nature", "frozen_heart", "dead_man", "randuin", "spirit_visage", "warmog", "iceborn", "abyssal", "dawnshroud", "mantle", "kaenic", "hollow", "unending", "radiant"],
    "Soporte": ["harmonic", "ardent", "flowing_waters", "protector", "zeke", "imperial", "yordle_trap", "ixtal", "redemption", "mikael", "helia", "shurelya", "knight", "diadem", "whispering"],
}

def normalize_id(name: str) -> str:
    return re.sub(r"[^a-z0-9_]", "", name.lower().replace(" ", "_").replace("-", "_"))

def infer_category(item_id: str, section: str, stats: dict) -> str:
    if section == "Boots":
        return "Botas"
    if "enchant" in item_id:
        return "Encantamientos"
    for cat, keywords in CATEGORY_MAP.items():
        if any(k in item_id for k in keywords):
            return cat
    # Inferencia por estadísticas si es un ítem nuevo
    if stats["ap"] > 0 and stats["hp"] < 350:
        return "Magia"
    if stats["armor"] > 0 or stats["mr"] > 0 or stats["hp"] >= 350:
        return "Defensa"
    if stats["ad"] > 0:
        return "Peleador"
    return "Peleador"

def parse_item_page(title: str, icon_url: str, section: str) -> dict | None:
    params = {
        "action": "parse",
        "page": title,
        "prop": "text",
        "format": "json"
    }
    try:
        res = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=15).json()
        html = res.get("parse", {}).get("text", {}).get("*", "")
        if not html:
            return None

        soup = BeautifulSoup(html, "html.parser")
        infobox = soup.find("aside", class_="portable-infobox") or soup.find("table", class_="infobox")
        if not infobox:
            return None

        text = infobox.get_text(" ", strip=True)

        # Extraer costo en oro
        cost = 0
        cost_match = re.search(r"(?:Cost|Buy|Gold)[^\d]*(\d{3,4})", text, re.IGNORECASE)
        if not cost_match:
            # Buscar números típicos de costo en WR (500 a 3600)
            nums = [int(n) for n in re.findall(r"\b(\d{3,4})\b", text) if 400 <= int(n) <= 3800]
            if nums:
                cost = nums[0]
        else:
            cost = int(cost_match.group(1))

        if cost == 0:
            return None

        # Extraer estadísticas principales
        def find_stat(patterns):
            for pat in patterns:
                m = re.search(pat, text, re.IGNORECASE)
                if m:
                    return float(m.group(1))
            return 0.0

        stats = {
            "hp": find_stat([r"\+(\d+)\s*(?:Max\s*)?Health", r"\+(\d+)\s*HP"]),
            "ad": find_stat([r"\+(\d+)\s*Attack\s*Damage", r"\+(\d+)\s*AD"]),
            "ap": find_stat([r"\+(\d+)\s*Ability\s*Power", r"\+(\d+)\s*AP"]),
            "armor": find_stat([r"\+(\d+)\s*Armor"]),
            "mr": find_stat([r"\+(\d+)\s*Magic\s*Resist"]),
            "abilityHaste": int(find_stat([r"\+(\d+)\s*Ability\s*Haste"]))
        }

        # Extraer pasiva / activa
        desc_parts = []
        for p in infobox.find_all(["div", "p", "li"]):
            t = p.get_text(" ", strip=True)
            if any(k in t for k in ["Passive", "Active", "UNIQUE", "Pasiva", "Activa"]) and len(t) > 15:
                if t not in desc_parts:
                    desc_parts.append(t)

        description = " | ".join(desc_parts[:2]) if desc_parts else text[:220]
        clean_name = title.replace("WR:", "").strip()
        item_id = normalize_id(clean_name)
        category = infer_category(item_id, section, stats)
        ap_mult = 0.30 if "rabadon" in item_id else 0.0

        return {
            "id": item_id,
            "name": clean_name,
            "category": category,
            "cost": cost,
            "iconId": icon_url,
            "stats": stats,
            "description": description,
            "apMultiplier": ap_mult
        }
    except Exception as e:
        print(f"[Error] {title}: {e}")
        return None

def main():
    print("Obteniendo lista maestra de ítems desde League of Legends Wiki (WR:Item)...")
    params = {
        "action": "parse",
        "page": "WR:Item",
        "prop": "text",
        "format": "json"
    }
    res = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=20).json()
    html = res["parse"]["text"]["*"]
    soup = BeautifulSoup(html, "html.parser")

    # Solo procesamos ítems actuales (Upgraded, Boots) e ignoramos Removed / Special Game Mode
    valid_sections = {"Upgraded items", "Boots"}
    current_section = ""
    targets = []
    seen_titles = set()

    for el in soup.find_all(["h2", "h3", "dt", "p", "a"]):
        if el.name in ("h2", "h3", "dt", "p"):
            txt = el.get_text(strip=True)
            if txt in ("Basic items", "Mid tier items", "Upgraded items", "Trinkets", "Boots", "Special Game Mode Items", "Removed items"):
                current_section = txt
        elif el.name == "a" and current_section in valid_sections:
            href = el.get("href", "")
            title = el.get("title", "")
            img = el.find("img")
            if href.startswith("/en-us/WR:") and title and img and title not in seen_titles:
                if "Boots_of_Speed" in href:
                    continue
                seen_titles.add(title)
                icon_src = img.get("data-src") or img.get("src") or ""
                if icon_src.startswith("/"):
                    icon_src = "https://leagueoflegends.com" + icon_src
                # Obtener imagen en resolución limpia (sin /thumb/ si es posible o 80px)
                icon_src = re.sub(r"/\d+px-", "/80px-", icon_src)
                targets.append((title, icon_src, current_section))

    print(f"Ítems válidos detectados para procesar: {len(targets)}")
    items_output = []

    for title, icon_url, section in targets:
        item_data = parse_item_page(title, icon_url, section)
        if item_data:
            items_output.append(item_data)
            print(f"[OK] {item_data['name']} ({item_data['category']}) - {item_data['cost']} oro")
        time.sleep(0.15)  # Pausa cortesía para no saturar la Wiki

    with open("items_wr.json", "w", encoding="utf-8") as f:
        json.dump(items_output, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(items_output)} ítems guardados en items_wr.json")

if __name__ == "__main__":
    main()
