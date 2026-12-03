import json
import os
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
RIOT_CHAMPIONS_URL = f"https://{RIOT_HOST}/es-mx/champions/"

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

def map_role(raw: str) -> str:
    r = raw.lower()
    if any(k in r for k in ("luchador", "fighter", "juggernaut", "diver", "skirmisher")):
        return "Luchador"
    if any(k in r for k in ("tanque", "tank", "vanguard", "warden")):
        return "Tanque"
    if any(k in r for k in ("asesino", "assassin")):
        return "Asesino"
    if any(k in r for k in ("mago", "mage", "battlemage", "burst", "artillery")):
        return "Mago"
    if any(k in r for k in ("tirador", "marksman")):
        return "Tirador"
    if any(k in r for k in ("soporte", "support", "enchanter", "catcher")):
        return "Soporte"
    return ""

def map_lane(raw: str) -> str:
    l = raw.lower()
    if any(k in l for k in ("baron", "barón", "solo", "top")):
        return "Carril Barón"
    if any(k in l for k in ("jungl", "jungle")):
        return "Jungla"
    if any(k in l for k in ("mid", "centr", "medi")):
        return "Carril Central"
    if any(k in l for k in ("duo", "dúo", "drag", "bot")):
        return "Carril Dúo"
    if any(k in l for k in ("soport", "support")):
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

def parse_wiki_infobox(html_text: str) -> tuple[list[str], list[str]]:
    soup = BeautifulSoup(html_text, "html.parser")
    roles_found = []
    lanes_found = []

    # Buscar en toda tabla o bloque lateral de datos donde aparezca Position o Class
    for row in soup.find_all(["tr", "div"]):
        cells = row.find_all(["th", "td", "div"], recursive=False)
        if len(cells) < 2:
            continue
        label = cells[0].get_text(" ", strip=True).lower()
        val_cell = cells[1]

        if "position" in label or "lane" in label:
            # Revisar texto y atributos title/alt de enlaces e iconos de posición
            candidates = [el.get_text(" ", strip=True) for el in val_cell.find_all(["a", "span"])]
            candidates += [el.get("title", "") for el in val_cell.find_all(["a", "img"])]
            candidates += [val_cell.get_text(" ", strip=True)]
            for cand in candidates:
                for part in re.split(r"[,/•|\n]", cand):
                    ml = map_lane(part)
                    if ml and ml not in lanes_found:
                        lanes_found.append(ml)

        elif "class" in label or "role" in label:
            candidates = [el.get_text(" ", strip=True) for el in val_cell.find_all(["a", "span"])]
            candidates += [el.get("title", "") for el in val_cell.find_all(["a", "img"])]
            candidates += [val_cell.get_text(" ", strip=True)]
            for cand in candidates:
                for part in re.split(r"[,/•|\n]", cand):
                    mr = map_role(part)
                    if mr and mr not in roles_found:
                        roles_found.append(mr)

    return roles_found, lanes_found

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

        # 1. Intentar extraer primero desde __NEXT_DATA__ de la web oficial de Wild Rift (es-mx)
        try:
            print(f"Consultando datos oficiales en {RIOT_CHAMPIONS_URL}...")
            page.goto(RIOT_CHAMPIONS_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)
            soup_riot = BeautifulSoup(page.content(), "html.parser")
            next_script = soup_riot.find("script", id="__NEXT_DATA__")
            if next_script and next_script.string:
                raw_str = next_script.string
                # Buscar objetos de campeones en el JSON de Riot
                data = json.loads(raw_str)
                def walk_json(obj):
                    if isinstance(obj, dict):
                        slug = obj.get("slug") or obj.get("url", "")
                        if isinstance(slug, str) and "/champions/" in slug:
                            slug = slug.rstrip("/").split("/")[-1]
                        if slug and normalize_id(slug) in champs:
                            cid = normalize_id(slug)
                            r_list = []
                            l_list = []
                            for key in ("roles", "role", "tags", "classes"):
                                val = obj.get(key)
                                items = val if isinstance(val, list) else [val]
                                for it in items:
                                    txt = it.get("name", "") if isinstance(it, dict) else str(it or "")
                                    mr = map_role(txt)
                                    if mr and mr not in r_list:
                                        r_list.append(mr)
                            for key in ("lanes", "lane", "positions", "position"):
                                val = obj.get(key)
                                items = val if isinstance(val, list) else [val]
                                for it in items:
                                    txt = it.get("name", "") if isinstance(it, dict) else str(it or "")
                                    ml = map_lane(txt)
                                    if ml and ml not in l_list:
                                        l_list.append(ml)
                            if r_list or l_list:
                                entry = roles_db.setdefault(cid, {"id": cid, "name": champs[cid], "roles": [], "lanes": []})
                                for r in r_list:
                                    if r not in entry["roles"]: entry["roles"].append(r)
                                for l in l_list:
                                    if l not in entry["lanes"]: entry["lanes"].append(l)
                        for v in obj.values():
                            walk_json(v)
                    elif isinstance(obj, list):
                        for v in obj:
                            walk_json(v)
                walk_json(data)
        except Exception as e:
            print(f"Aviso leyendo web oficial: {e}")

        # 2. Completar cualquier campeón faltante desde la Wiki oficial de Wild Rift
        for cid in sorted(champs.keys()):
            if cid in roles_db and roles_db[cid]["roles"] and roles_db[cid]["lanes"]:
                print(f"[OK - Oficial] {champs[cid]} ({cid}) -> Roles: {roles_db[cid]['roles']} | Carriles: {roles_db[cid]['lanes']}")
                continue

            wiki_name = champs[cid]
            url = f"{WIKI_BASE}/en-us/WR:{wiki_name.replace(' ', '_')}"
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1000)
                r_wiki, l_wiki = parse_wiki_infobox(page.content())
                entry = roles_db.setdefault(cid, {"id": cid, "name": wiki_name, "roles": [], "lanes": []})
                for r in r_wiki:
                    if r not in entry["roles"]: entry["roles"].append(r)
                for l in l_wiki:
                    if l not in entry["lanes"]: entry["lanes"].append(l)

                 if entry["roles"] or entry["lanes"]:
                    print(f"[OK - Wiki] {wiki_name} ({cid}) -> Roles: {entry['roles']} | Carriles: {entry['lanes']}")
                else:
                    print(f"[!] Sin datos para {wiki_name} ({cid})")
            except Exception as e:
                print(f"[Error] {wiki_name} ({cid}): {e}")

        browser.close()

    with open("roles_wr.json", "w", encoding="utf-8") as f:
        json.dump(roles_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(roles_db)} campeones guardados en roles_wr.json.")

if __name__ == "__main__":
    run_roles_scraper()

