import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
RIOT_BASE = f"https://{RIOT_HOST}"
RIOT_CHAMPIONS_URL = f"{RIOT_BASE}/es-mx/champions/"


def normalize_id(slug: str) -> str:
    clean = slug.lower().strip()
    if clean in ("wukong", "monkey-king", "monkeyking"):
        return "monkeyking"
    if "nunu" in clean:
        return "nunu"
    return re.sub(r"[^a-z0-9]", "", clean)


VALID_ROLES = {
    "peleador": "Peleador",
    "luchador": "Peleador",
    "fighter": "Peleador",
    "tanque": "Tanque",
    "tank": "Tanque",
    "mago": "Mago",
    "mage": "Mago",
    "asesino": "Asesino",
    "assassin": "Asesino",
    "tirador": "Tirador",
    "marksman": "Tirador",
    "soporte": "Soporte",
    "support": "Soporte",
}

def parse_official_roles(html_text: str) -> list:
    soup = BeautifulSoup(html_text, "html.parser")
    roles_found = []

    # 1. Buscar en __NEXT_DATA__ dentro de characterMasthead
    next_script = soup.find("script", id="__NEXT_DATA__")
    if next_script and next_script.string:
        try:
            data = json.loads(next_script.string)
            blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])
            for blade in blades:
                if blade.get("type") == "characterMasthead":
                    # Revisar arreglo roles y también texto/subtítulos del masthead
                    def scan_obj(obj):
                        if isinstance(obj, dict):
                            for k, v in obj.items():
                                if k in ("roles", "role", "tags", "name", "title", "subtitle"):
                                    scan_obj(v)
                        elif isinstance(obj, list):
                            for item in obj:
                                scan_obj(item)
                        elif isinstance(obj, str):
                            for token in re.split(r"[/,•|\n]", obj.lower()):
                                clean = token.strip()
                                if clean in VALID_ROLES:
                                    mapped = VALID_ROLES[clean]
                                    if mapped not in roles_found:
                                        roles_found.append(mapped)
                    scan_obj(blade.get("roles") or blade)
        except Exception:
            pass

    # 2. Respaldo: leer las etiquetas cortas visibles dentro del masthead
    masthead = soup.find("section", attrs={"data-testid": "CharacterMasthead"})
    if masthead:
        for el in masthead.find_all(["span", "div", "li", "p"]):
            txt = el.get_text(" ", strip=True).lower()
            if txt in VALID_ROLES:
                mapped = VALID_ROLES[txt]
                if mapped not in roles_found:
                    roles_found.append(mapped)

    return roles_found

def run_roles_scraper():
    roles_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            locale="es-MX",
            viewport={"width": 1920, "height": 1080}
        )
        page = context.new_page()

        print(f"Conectando con {RIOT_CHAMPIONS_URL}...")
        page.goto(RIOT_CHAMPIONS_URL, wait_until="domcontentloaded", timeout=40000)
        page.wait_for_timeout(3000)

        soup = BeautifulSoup(page.content(), "html.parser")
        champs = {}

        for a in soup.find_all("a", href=True):
            href = a["href"]
            match = re.match(r"^(?:https://wildrift\.leagueoflegends\.com)?/es-mx/champions/([^/]+)/?$", href)
            if match:
                slug = match.group(1).lower()
                if slug not in champs:
                    champs[slug] = a.get_text(strip=True) or slug.capitalize()

        print(f"Campeones detectados: {len(champs)}")

        for slug in sorted(champs.keys()):
            cid = normalize_id(slug)
            name = champs[slug]
            url = f"{RIOT_CHAMPIONS_URL}{slug}/"
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1200)
                r_list = parse_official_roles(page.content())

                roles_db[cid] = {
                    "id": cid,
                    "slug": slug,
                    "name": name,
                    "roles": r_list
                }
                print(f"[OK] {name} ({cid}) -> Roles: {r_list}")
            except Exception as e:
                print(f"[Error] {name} ({cid}): {e}")

        browser.close()

    with open("roles_wr.json", "w", encoding="utf-8") as f:
        json.dump(roles_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(roles_db)} campeones guardados en roles_wr.json.")


if __name__ == "__main__":
    run_roles_scraper()
