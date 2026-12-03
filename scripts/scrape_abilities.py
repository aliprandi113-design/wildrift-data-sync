import json
import os
import re
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup

WIKI_API_URL = "https://leagueoflegends.com"
WIKI_BASE_URL = "https://wiki.leagueoflegends.com"

HEADERS = {
    "User-Agent": "WildRiftBuilderBot/1.0 (https://github.com; contact@wildriftbuilder.app)"
}

# Mapeo de IDs internos de tu app -> Nombre exacto de la página WR:<Nombre> en la Wiki
WIKI_NAME_OVERRIDES = {
    "aurelionsol": "Aurelion Sol",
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
    "twistedfate": "Twisted Fate",
    "velkoz": "Vel'Koz",
    "xinzhao": "Xin Zhao"
}

def normalize_id(name: str) -> str:
    clean = name.lower().strip()
    if clean in ("wukong", "monkey king", "monkeyking"):
        return "monkeyking"
    if "nunu" in clean:
        return "nunu"
    return re.sub(r"[^a-z0-9]", "", clean)

def fetch_json(params: dict) -> dict:
    query = urllib.parse.urlencode(params)
    url = f"{WIKI_API_URL}?{query}"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_wr_champion_titles() -> list[str]:
    """Obtiene automáticamente todos los campeones de la categoría Wild Rift de la Wiki."""
    titles = []
    cmcontinue = None
    while True:
        params = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": "Category:WR_Champion_gameplay_article",
            "cmlimit": "500",
            "format": "json"
        }
        if cmcontinue:
            params["cmcontinue"] = cmcontinue
        data = fetch_json(params)
        for member in data.get("query", {}).get("categorymembers", []):
            title = member.get("title", "")
            if title.startswith("WR:"):
                titles.append(title.replace("WR:", "", 1))
        cmcontinue = data.get("continue", {}).get("cmcontinue")
        if not cmcontinue:
            break
    return sorted(set(titles))

def parse_champion_abilities(wiki_champ_name: str) -> list[dict]:
    """Extrae Pasiva (P), Q (1), W (2), E (3) y R (4) desde la API de MediaWiki."""
    params = {
        "action": "parse",
        "page": f"WR:{wiki_champ_name}",
        "prop": "text",
        "format": "json"
    }
    data = fetch_json(params)
    html_content = data.get("parse", {}).get("text", {}).get("*", "")
    if not html_content:
        return []

    soup = BeautifulSoup(html_content, "html.parser")
    abilities = []
    slots = ["P", "Q", "W", "E", "R"]

    # En la Wiki de LoL cada habilidad de Wild Rift vive dentro de bloques con clase 'skill'
    skill_blocks = soup.find_all("div", class_=re.compile(r"\bskill\b"))
    
    for idx, block in enumerate(skill_blocks[:5]):
        slot = slots[idx] if idx < len(slots) else str(idx)

        # 1. Nombre de la habilidad
        name_el = block.find(["span", "div"], class_=re.compile(r"skill_header|mw-headline"))
        if not name_el:
            # Buscar encabezado cercano
            header = block.find(["h3", "h4"])
            ability_name = header.get_text(" ", strip=True).replace("✎", "").strip() if header else f"Habilidad {slot}"
        else:
            # Tomar el texto principal del título sin el texto de cooldown
            raw_title = name_el.get_text(" ", strip=True)
            ability_name = re.split(r"COOLDOWN:|STATIC COOLDOWN:|COST:|RANGE:", raw_title)[0].replace("✎", "").strip()

        # 2. Icono de la habilidad en alta resolución
        icon_url = ""
        img_tag = block.find("img", alt=re.compile(r"_WR\.png|icon", re.I)) or block.find("img")
        if img_tag and img_tag.get("src"):
            src = img_tag["src"]
            # Convertir miniatura /thumb/.../64px-Nombre.png a imagen original limpia
            if "/thumb/" in src:
                src = re.sub(r"/thumb/([^/]+/[^/]+/[^/]+)/\d+px-[^/]+$", r"/\1", src)
            icon_url = src if src.startswith("http") else f"{WIKI_BASE_URL}{src}"

        # 3. Enfriamiento / Costo / Escalado
        block_text = block.get_text(" ", strip=True)
        cd_match = re.search(r"(?:STATIC )?COOLDOWN:\s*([0-9\s./–-]+(?:\([^)]+\))?)", block_text)
        cooldown = cd_match.group(1).strip() if cd_match else ""

        # Extraer ratios de escalado como (+ 75 / 80 / 85 / 90% AD) o (+ 60% AP)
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
    print("Obteniendo lista de campeones de Wild Rift desde la Wiki...")
    champ_names = get_wr_champion_titles()
    print(f"Campeones detectados en la Wiki: {len(champ_names)}")

    abilities_db = {}

    for wiki_name in champ_names:
        cid = normalize_id(wiki_name)
        try:
            abilities = parse_champion_abilities(wiki_name)
            if abilities:
                abilities_db[cid] = {
                    "id": cid,
                    "name": wiki_name,
                    "abilities": abilities
                }
                print(f"[OK] {wiki_name} ({cid}) -> {len(abilities)} habilidades")
            else:
                print(f"[!] Sin habilidades extraídas para {wiki_name} ({cid})")
        except Exception as e:
            print(f"[Error] {wiki_name} ({cid}): {e}")

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(abilities_db)} campeones guardados en abilities_wr.json.")

if __name__ == "__main__":
    run_abilities_scraper()
