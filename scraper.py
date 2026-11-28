import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

def run_scraper():
    champions_list = []
    abilities_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        # 1. Obtenemos el roster oficial real de Wild Rift desde WildRiftFire (100% actualizado al parche actual)
        page.goto("https://wildriftfire.com", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2000)
        soup = BeautifulSoup(page.content(), "html.parser")

        seen = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/guide/" in href:
                slug = href.rstrip("/").split("/")[-1].lower()
                if not slug or slug in seen:
                    continue
                name = a.get_text(strip=True)
                img = a.find("img")
                img_url = (img.get("src") or img.get("data-src") or "") if img else ""
                if img_url.startswith("/"):
                    img_url = "https://wildriftfire.com" + img_url

                if name:
                    seen.add(slug)
                    champions_list.append({
                        "id": slug.replace("-", ""),
                        "slug": slug,
                        "name": name,
                        "imageUrl": img_url
                    })

        champions_list.sort(key=lambda x: x["name"])
        print(f"Roster WR encontrado: {len(champions_list)} campeones.")

        # 2. Extraemos las habilidades con todos los montos y porcentajes reales de Wild Rift
        slot_order = ["P", "Q", "W", "E", "R"]
        for champ in champions_list:
            slug = champ["slug"]
            cid = champ["id"]
            if cid == "wukong":
                cid = "monkeyking"

            try:
                page.goto(f"https://wildriftfire.comguide/{slug}", wait_until="domcontentloaded", timeout=20000)
                c_soup = BeautifulSoup(page.content(), "html.parser")

                # Buscamos los bloques de habilidades en la guía
                ability_cards = c_soup.select(".wf-champion__abilities__ability, .ability-box, [class*='ability']")
                parsed_spells = {}
                idx = 0

                for card in ability_cards:
                    text = re.sub(r"\s+", " ", card.get_text(" ", strip=True)).strip()
                    # Filtramos solo tarjetas que contengan descripciones reales con números o escalados
                    if len(text) > 45 and any(ch.isdigit() for ch in text) and idx < 5:
                        slot = slot_order[idx]
                        cd_m = re.search(r"(\d+(?:/\d+)+s|\d+s)", text)
                        parsed_spells[slot] = {
                            "description": text[:700],
                            "cooldown": cd_m.group(1).replace("s", "") if cd_m else "",
                            "cost": ""
                        }
                        idx += 1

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

    print(f"Guardado completo: {len(champions_list)} campeones y {len(abilities_db)} sets de habilidades.")

if __name__ == "__main__":
    run_scraper()
