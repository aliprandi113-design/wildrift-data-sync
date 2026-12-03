import json
import os
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

WIKI_HOST = ".".join(["wiki", "leagueoflegends", "com"])
WIKI_BASE = f"https://{WIKI_HOST}"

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
                            if cid in WIKI_NAME_OVERRIDES:
                                wiki_name = WIKI_NAME_OVERRIDES[cid]
                            else:
                                slug = item.get("slug") or cid
                                wiki_name = " ".join(w.capitalize() for w in slug.replace("-", " ").split())
                            champs[cid] = wiki_name
                if champs:
                    return champs
            except Exception as e:
                print(f"Aviso leyendo {filename}: {e}")
    return champs

def parse_abilities_from_html(html_text: str) -> list[dict]:
    soup = BeautifulSoup(html_text, "html.parser")
    abilities = []
    slots = ["P", "Q", "W", "E", "R"]

    skill_blocks = soup.find_all("div", class_=re.compile(r"\bskill\b"))

    for idx, block in enumerate(skill_blocks[:5]):
        slot = slots[idx] if idx < len(slots) else str(idx)

        # 1. Nombre limpio (extraído únicamente del encabezado principal)
        header_box = block.find("div", class_=re.compile(r"skill_header")) or block
        title_node = header_box.find(["span", "b", "h3", "h4"], class_=re.compile(r"mw-headline|skill_name")) or header_box.find(["b", "strong"])
        if title_node:
            ability_name = title_node.get_text(" ", strip=True).replace("✎", "").strip()
        else:
            raw_h = header_box.get_text(" ", strip=True)
            ability_name = re.split(r"COOLDOWN:|STATIC COOLDOWN:|COST:|RANGE:|Innate:|Active:|Passive:", raw_h)[0].replace("✎", "").strip()

        # 2. Icono real de la habilidad (buscando imagen >= 48px o que termine en _WR.png)
        icon_url = ""
        for img in block.find_all("img"):
            src = img.get("src", "")
            width = int(img.get("width", "0") or 0)
            if width >= 48 or "_WR.png" in src:
                if "/thumb/" in src:
                    src = re.sub(r"/thumb/([^/]+/[^/]+/[^/]+)/\d+px-[^/]+$", r"/\1", src)
                icon_url = src if src.startswith("http") else f"{WIKI_BASE}{src}"
                break

        # 3. Enfriamiento y escalado
        full_text = re.sub(r"\s+", " ", block.get_text(" ", strip=True))
        cd_match = re.search(r"(?:STATIC )?COOLDOWN:\s*([0-9\s./–-]+(?:\([^)]+\))?)", full_text)
        cooldown = cd_match.group(1).strip() if cd_match else ""

        scalings = re.findall(r"\(\+\s*[^)]*(?:AD|AP|HP|ARM|MR|bonus health|maximum health)[^)]*\)", full_text, re.I)
        scaling_str = " • ".join(dict.fromkeys(s.strip() for s in scalings[:2]))

        # 4. Descripción completa (tomando todos los párrafos y bloques de texto del cuerpo de la habilidad)
        body_lines = []
        for el in block.find_all(["p", "li", "div"], recursive=True):
            # Ignorar contenedores padre y metadatos técnicos
            if el.find(["p", "div"]):
                continue
            cls = " ".join(el.get("class", []))
            if any(skip in cls for skip in ("skill_header", "skill_info", "tabber", "navbox")):
                continue
            txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
            if (
                len(txt) > 15
                and txt != ability_name
                and not txt.startswith(("COOLDOWN:", "STATIC COOLDOWN:", "CAST TIME:", "RANGE:", "WIDTH:", "SPEED:", "EFFECT RADIUS:", "Targeting input", "NOTICE TO API USERS"))
            ):
                if txt not in body_lines:
                    body_lines.append(txt)

        description = "\n".join(body_lines)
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
            url = f"{WIKI_BASE}/en-us/WR:{wiki_name.replace(' ', '_')}"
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
            except Exception as e:
                print(f"[Error] {wiki_name} ({cid}): {e}")

        browser.close()

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)
    print(f"Finalizado: {len(abilities_db)} campeones guardados.")

if __name__ == "__main__":
    run_abilities_scraper()
