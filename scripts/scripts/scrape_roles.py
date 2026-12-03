import json
import os
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_CHAMPIONS_URL = "https://leagueoflegends.com"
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

def translate_wiki_role(raw_role: str) -> str:
    r = raw_role.lower()
    if "juggernaut" in r or "diver" in r or "fighter" in r or "skirmisher" in r:
        return "Luchador"
    if "tank" in r or "vanguard" in r or "warden" in r:
        return "Tanque"
    if "assassin" in r:
        return "Asesino"
    if "mage" in r or "battlemage" in r or "burst" in r or "artillery" in r:
        return "Mago"
    if "marksman" in r:
        return "Tirador"
    if "support" in r or "enchanter" in r or "catcher" in r:
        return "Soporte"
    return raw_role

def translate_wiki_lane(raw_lane: str) -> str:
    l = raw_lane.lower()
    if "baron" in l or "solo" in l or "top" in l:
        return "Carril Barón"
    if "jungle" in l:
        return "Jungla"
    if "mid" in l:
        return "Carril Central"
    if "dragon" in l or "duo" in l or "bot" in l:
        return "Carril Dúo"
    if "support" in l:
        return "Soporte"
    return ""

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
            except Exception:
                pass
    return champs

def run_roles_scraper():
    champs = load_champions_list()
    if not champs:
        print("No se encontró lista base de campeones.")
        return

    roles_db = {}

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
                page.wait_for_timeout(1000)
                soup = BeautifulSoup(page.content(), "html.parser")

                roles_found = []
                lanes_found = []

                # Extraer Class(es) y Position(s) de la ficha oficial de Wild Rift en la Wiki
                for row in soup.find_all(["div", "tr"], class_=re.compile(r"pi-item|infobox")):
                    label_el = row.find(["h3", "th", "div"], class_=re.compile(r"pi-data-label"))
                    val_el = row.find(["div", "td"], class_=re.compile(r"pi-data-value"))
                    if not label_el or not val_el:
                        continue
                    label = label_el.get_text(" ", strip=True).lower()

                    if "class" in label:
                        for a in val_el.find_all("a"):
                            txt = a.get_text(strip=True)
                            if txt:
                                tr = translate_wiki_role(txt)
                                if tr and tr not in roles_found:
                                    roles_found.append(tr)

                    elif "position" in label:
                        for a in val_el.find_all("a"):
                            txt = a.get_text(strip=True)
                            if txt:
                                tl = translate_wiki_lane(txt)
                                if tl and tl not in lanes_found:
                                    lanes_found.append(tl)

                if roles_found or lanes_found:
                    roles_db[cid] = {
                        "id": cid,
                        "name": wiki_name,
                        "roles": roles_found,
                        "lanes": lanes_found
                    }
                    print(f"[OK] {wiki_name} ({cid}) -> Roles: {roles_found} | Carriles: {lanes_found}")
                else:
                    print(f"[!] Sin datos de rol/carril para {wiki_name} ({cid})")
            except Exception as e:
                print(f"[Error] {wiki_name} ({cid}): {e}")

        browser.close()

    with open("roles_wr.json", "w", encoding="utf-8") as f:
        json.dump(roles_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(roles_db)} campeones guardados en roles_wr.json.")

if __name__ == "__main__":
    run_roles_scraper()
