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


def parse_official_roles(html_text: str) -> list:
    soup = BeautifulSoup(html_text, "html.parser")
    roles_found = []

    next_script = soup.find("script", id="__NEXT_DATA__")
    if next_script and next_script.string:
        try:
            data = json.loads(next_script.string)
            blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])
            for blade in blades:
                if blade.get("type") == "characterMasthead":
                    # En Wild Rift oficial, los roles vienen en blade["roles"]
                    raw_roles = blade.get("roles") or []
                    for r in raw_roles:
                        name = r.get("name", "").strip() if isinstance(r, dict) else str(r).strip()
                        if name:
                            formatted = name.capitalize()
                            if formatted not in roles_found:
                                roles_found.append(formatted)
        except Exception:
            pass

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
