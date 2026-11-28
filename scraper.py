import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

BASE_URL = "https://wildrift.leagueoflegends.com/es-mx/champions/"

def run_scraper():
    champions_list = []
    abilities_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            locale="es-MX"
        )
        page = context.new_page()

        # 1. Abrimos el listado oficial de campeones de Wild Rift
        page.goto(BASE_URL, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(2500)
        soup = BeautifulSoup(page.content(), "html.parser")

        seen = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/champions/" in href and href.rstrip("/") != "/es-mx/champions":
                slug = href.rstrip("/").split("/")[-1].lower()
                if not slug or slug in seen:
                    continue

                name = a.get_text(strip=True)
                img = a.find("img")
                img_url = ""
                if img:
                    src = img.get("src") or img.get("data-src") or ""
                    if src and not src.startswith("data:"):
                        img_url = src

                if name:
                    seen.add(slug)
                    cid = "monkeyking" if slug == "wukong" else slug.replace("-", "")
                    champions_list.append({
                        "id": cid,
                        "slug": slug,
                        "name": name,
                        "imageUrl": img_url
                    })

        champions_list.sort(key=lambda x: x["name"])
        print(f"Roster oficial WR encontrado: {len(champions_list)} campeones.")

        # 2. Entramos a cada página oficial de campeón en wildrift.leagueoflegends.com/es-mx/champions/<slug>/
        slot_order = ["P", "Q", "W", "E", "R"]
        for champ in champions_list:
            slug = champ["slug"]
            cid = champ["id"]
            champ_url = f"{BASE_URL}{slug}/"

            try:
                page.goto(champ_url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1200)
                c_soup = BeautifulSoup(page.content(), "html.parser")

                # Buscamos la sección de habilidades oficial en el HTML de Riot
                parsed_spells = {}
                # En la web de Wild Rift las habilidades están en listas o bloques tras "HABILIDADES"
                ability_items = c_soup.select("[data-testid*='ability'], [class*='ability'], [class*='Ability']")
                texts = []
                for item in ability_items:
                    t = re.sub(r"\s+", " ", item.get_text(" ", strip=True)).strip()
                    if 30 < len(t) < 900 and t not in texts:
                        texts.append(t)

                for idx, txt in enumerate(texts[:5]):
                    slot = slot_order[idx]
                    parsed_spells[slot] = {
                        "description": txt,
                        "cooldown": "",
                        "cost": ""
                    }

                if parsed_spells:
                    abilities_db[cid] = parsed_spells
            except Exception as e:
                print(f"Saltando {slug}: {e}")
                continue

        browser.close()

    with open("champions.json", "w", encoding="utf-8") as f:
        json.dump(champions_list, f, ensure_ascii=False, indent=2)

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)

    print(f"Listo: {len(champions_list)} campeones y {len(abilities_db)} sets de habilidades.")

if __name__ == "__main__":
    run_scraper()
