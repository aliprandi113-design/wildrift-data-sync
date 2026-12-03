import json
import os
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


def map_role(raw: str) -> str:
    r = raw.lower()
    if any(k in r for k in ("luchador", "fighter")):
        return "Luchador"
    if any(k in r for k in ("tanque", "tank")):
        return "Tanque"
    if any(k in r for k in ("asesino", "assassin")):
        return "Asesino"
    if any(k in r for k in ("mago", "mage")):
        return "Mago"
    if any(k in r for k in ("tirador", "marksman")):
        return "Tirador"
    if any(k in r for k in ("soporte", "support")):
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


def parse_champion_page(html_text: str):
    soup = BeautifulSoup(html_text, "html.parser")
    roles_found = []
    lanes_found = []

    # 1. Leer desde __NEXT_DATA__ de la página oficial de Wild Rift
    next_script = soup.find("script", id="__NEXT_DATA__")
    if next_script and next_script.string:
        try:
            data = json.loads(next_script.string)
            blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])
            for blade in blades:
                if blade.get("type") == "characterMasthead":
                    # Extraer roles y carriles oficiales del masthead
                    for key in ("roles", "role", "tags"):
                        val = blade.get(key)
                        items = val if isinstance(val, list) else [val]
                        for it in items:
                            txt = it.get("name", "") if isinstance(it, dict) else str(it or "")
                            mr = map_role(txt)
                            if mr and mr not in roles_found:
                                roles_found.append(mr)
                    for key in ("lanes", "lane", "positions", "position"):
                        val = blade.get(key)
                        items = val if isinstance(val, list) else [val]
                        for it in items:
                            txt = it.get("name", "") if isinstance(it, dict) else str(it or "")
                            ml = map_lane(txt)
                            if ml and ml not in lanes_found:
                                lanes_found.append(ml)
        except Exception:
            pass

    # 2. Respaldo directo sobre las etiquetas visibles en el CharacterMasthead
    masthead = soup.find("section", attrs={"data-testid": "CharacterMasthead"})
    if masthead:
        for el in masthead.find_all(["span", "div", "p", "li"]):
            txt = el.get_text(" ", strip=True)
            if len(txt) > 30:
                continue
            mr = map_role(txt)
            if mr and mr not in roles_found:
                roles_found.append(mr)
            ml = map_lane(txt)
            if ml and ml not in lanes_found:
                lanes_found.append(ml)

    return roles_found, lanes_found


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

        print(f"Campeones detectados en Wild Rift oficial: {len(champs)}")

        for slug in sorted(champs.keys()):
            cid = normalize_id(slug)
            name = champs[slug]
            url = f"{RIOT_CHAMPIONS_URL}{slug}/"
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1200)
                r_list, l_list = parse_champion_page(page.content())

                if r_list or l_list:
                    roles_db[cid] = {
                        "id": cid,
                        "slug": slug,
                        "name": name,
                        "roles": r_list,
                        "lanes": l_list
                    }
                    print(f"[OK] {name} ({cid}) -> Roles: {r_list} | Carriles: {l_list}")
                else:
                    print(f"[!] Sin datos de rol/carril para {name} ({cid})")
            except Exception as e:
                print(f"[Error] {name} ({cid}): {e}")

        browser.close()

    with open("roles_wr.json", "w", encoding="utf-8") as f:
        json.dump(roles_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(roles_db)} campeones guardados en roles_wr.json.")


if __name__ == "__main__":
    run_roles_scraper()
