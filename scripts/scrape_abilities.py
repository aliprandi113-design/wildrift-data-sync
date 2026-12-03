import json
import os
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

WIKI_BASE_URL = "https://leagueoflegends.com"

# Mapeo de ID normalizado -> Nombre exacto en la Wiki (WR:<Nombre>)
WIKI_NAME_OVERRIDES = {
    "aurelionsol": "Aurelion Sol",
    "bard": "Bard",
    "belveth": "Bel'Veth",
    "chogath": "Cho'Gath",
    "drmundo": "Dr. Mundo",
    "jarvaniv": "Jarvan IV",
    "kaisa": "Kai'Sa",
    "khazix": "Kha'Zix",
    "kogmaw": "Kog'Maw",
    "ksante": "K'Sante",
    "leesin": "Lee Sin",
    "masteryi": "Master Yi",
    "missfortune": "Miss Fortune",
    "monkeyking": "Wukong",
    "nunu": "Nunu & Willump",
    "reksai": "Rek'Sai",
    "renata": "Renata Glasc",
    "tahmkench": "Tahm Kench",
    "twistedfate": "Twisted Fate",
    "velkoz": "Vel'Koz",
    "xinzhao": "Xin Zhao"
}

def normalize_id(slug: str) -> str:
    clean = slug.lower().strip()
    if clean in ("wukong", "monkey-king", "monkeyking"):
        return "monkeyking"
    if "nunu" in clean:
        return "nunu"
    return re.sub(r"[^a-z0-9]", "", clean)

def load_champions_list() -> dict[str, str]:
    """Lee los campeones desde videos_wr.json o champions.json en la raíz del repo."""
    champs = {}
    for filename in ("videos_wr.json", "champions.json"):
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    items = data.values() if isinstance(data, dict) else data
                    for item in items:
                        if isinstance(item, dict):
                            raw_id = item.get("id") or item.get("slug") or item.get("name", "")
                            cid = normalize_id(raw_id)
                            if not cid:
                                continue
                            # Resolver nombre exacto en inglés para la Wiki
                            if cid in WIKI_NAME_OVERRIDES:
                                wiki_name = WIKI_NAME_OVERRIDES[cid]
                            else:
                                slug = item.get("slug") or cid
                                wiki_name = " ".join(w.capitalize() for w in slug.replace("-", " ").split())
                            champs[cid] = wiki_name
                if champs:
                    print(f"Lista cargada desde {filename}: {len(champs)} campeones.")
                    return champs
            except Exception as e:
                print(f"Aviso leyendo {filename}: {e}")
    return champs

def parse_abilities_from_html(html_text: str) -> list[dict]:
    soup = BeautifulSoup(html_text, "html.parser")
    abilities = []
    slots = ["P", "Q", "W", "E", "R"]

    # En la Wiki de LoL cada habilidad de Wild Rift vive en div.skill
    skill_blocks = soup.find_all("div", class_=re.compile(r"\bskill\b"))

    for idx, block in enumerate(skill_blocks[:5]):
        slot = slots[idx] if idx < len(slots) else str(idx)

        # 1. Nombre de la habilidad
        header_el = block.find(["span", "div"], class_=re.compile(r"skill_header|mw-headline"))
        if header_el:
            raw_title = header_el.get_text(" ", strip=True)
            ability_name = re.split(r"COOLDOWN:|STATIC COOLDOWN:|COST:|RANGE:", raw_title)[0].replace("✎", "").strip()
        else:
            h_tag = block.find(["h3", "h4"])
            ability_name = h_tag.get_text(" ", strip=True).replace("✎", "").strip() if h_tag else f"Ability {slot}"

        # 2. Icono de la habilidad en alta resolución
        icon_url = ""
        img_tag = block.find("img", alt=re.compile(r"_WR\.png|icon", re.I)) or block.find("img")
        if img_tag and img_tag.get("src"):
            src = img_tag["src"]
            if "/thumb/" in src:
                src = re.sub(r"/thumb/([^/]+/[^/]+/[^/]+)/\d+px-[^/]+$", r"/\1", src)
            icon_url = src if src.startswith("http") else f"{WIKI_BASE_URL}{src}"

        # 3. Enfriamiento y escalado
        block_text = block.get_text(" ", strip=True)
        cd_match = re.search(r"(?:STATIC )?COOLDOWN:\s*([0-9\s./–-]+(?:\([^)]+\))?)", block_text)
        cooldown = cd_match.group(1).strip() if cd_match else ""

        scalings = re.findall(r"\(\+\s*[^)]*(?:AD|AP|HP|ARM|MR|bonus health|maximum health)[^)]*\)", block_text, re.I)
        scaling_str = " • ".join(dict.fromkeys(s.strip() for s in scalings[:2]))

        # 4. Descripción limpia
        paragraphs = []
        for p in block.find_all("p"):
            txt = re.sub(r"\s+", " ", p.get_text(" ", strip=True)).strip()
            if txt and not txt.startswith("NOTICE TO API USERS"):
                paragraphs.append(txt)
        description = "\n".join(paragraphs)

        if cooldown:
            description = f"Enfriamiento: {cooldown}s\n{description}".strip()

        abilities.append({
            "slot": slot,
            "key": slot,
            "name": ability_name,
            "iconUrl": icon_url,
            "iconFile": icon_url.split("/")[-1] if icon_url else "",
            "cooldown": cooldown,
            "scaling": scaling_str,
            "description": description
        })

    return abilities

def run_abilities_scraper():
    champs = load_champions_list()
    if not champs:
        print("Error: No se encontró videos_wr.json ni champions.json.")
        return

    abilities_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        page = context.new_page()

        for cid in sorted(champs.keys()):
            wiki_name = champs[cid]
            wiki_slug = wiki_name.replace(" ", "_")
            url = f"{WIKI_BASE_URL}/en-us/WR:{wiki_slug}"

            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1200)

                abilities = parse_abilities_from_html(page.content())
                if abilities:
                    abilities_db[cid] = {
                        "id": cid,
                        "name": wiki_name,
                        "abilities": abilities
                    }
                    print(f"[OK] {wiki_name} ({cid}) -> {len(abilities)} habilidades")
                else:
                    print(f"[!] Sin habilidades en {url}")
            except Exception as e:
                print(f"[Error] {wiki_name} ({cid}): {e}")

        browser.close()

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(abilities_db)} campeones guardados en abilities_wr.json.")

if __name__ == "__main__":
    run_abilities_scraper()
