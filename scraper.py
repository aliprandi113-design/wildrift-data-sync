import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_BASE_URL = "https://wildrift.leagueoflegends.com"
RIOT_CHAMPIONS_URL = f"{RIOT_BASE_URL}/es-mx/champions/"

def normalize_id(slug: str) -> str:
    slug = slug.lower().strip()
    if slug in ("wukong", "monkey-king", "monkeyking"):
        return "monkeyking"
    if slug in ("nunu", "nunu-willump", "nunu-y-willump"):
        return "nunu"
    return re.sub(r"[^a-z0-9]", "", slug)

def run_scraper():
    champions_list = []
    videos_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            locale="es-MX"
        )
        page = context.new_page()

        print(f"Conectando con {RIOT_CHAMPIONS_URL}...")
        page.goto(RIOT_CHAMPIONS_URL, wait_until="domcontentloaded", timeout=40000)
        page.wait_for_timeout(3000)  # Esperamos a que renderice toda la grilla de campeones

        soup = BeautifulSoup(page.content(), "html.parser")
        seen = set()

        for a in soup.find_all("a", href=True):
            href = a["href"]
            match = re.match(r"^(?:https://wildrift\.leagueoflegends\.com)?/es-mx/champions/([^/]+)/?$", href)
            if not match:
                continue

            slug = match.group(1).lower()
            if slug in seen:
                continue
            seen.add(slug)

            name = a.get_text(strip=True) or slug.capitalize()
            cid = normalize_id(slug)
            full_url = f"{RIOT_CHAMPIONS_URL}{slug}/"

            champions_list.append({
                "id": cid,
                "slug": slug,
                "name": name,
                "officialUrl": full_url,
                "video3dUrl": ""
            })

        champions_list.sort(key=lambda x: x["name"])
        print(f"Campeones detectados en la web oficial: {len(champions_list)}")

        for champ in champions_list:
            cid = champ["id"]
            slug = champ["slug"]
            try:
                page.goto(champ["officialUrl"], wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1500)
                html = page.content()

                # Extraemos cualquier enlace .mp4 de la página del campeón
                mp4s = re.findall(r'https://[^"\'\\\s>]+\.mp4', html, re.IGNORECASE)
                video_url = ""
                if mp4s:
                    # Priorizamos el video turntable/presentación de modelo 3D
                    turntable = [v for v in mp4s if "turntable" in v.lower() or "champ" in v.lower()]
                    video_url = turntable if turntable else mp4s

                champ["video3dUrl"] = video_url
                if video_url:
                    videos_db[cid] = {
                        "id": cid,
                        "slug": slug,
                        "name": champ["name"],
                        "video3dUrl": video_url
                    }
                    print(f"[OK] {champ['name']} ({cid}) -> {video_url}")
                else:
                    print(f"[!] Sin video encontrado para {champ['name']} ({cid})")

            except Exception as e:
                print(f"[Error] Saltando {cid}: {e}")
                continue

        browser.close()

    # Guardamos el JSON dedicado de videos y el JSON general de campeones
    with open("videos_wr.json", "w", encoding="utf-8") as f:
        json.dump(videos_db, f, ensure_ascii=False, indent=2)

    with open("champions.json", "w", encoding="utf-8") as f:
        json.dump(champions_list, f, ensure_ascii=False, indent=2)

    print(f"Proceso finalizado: {len(videos_db)} videos guardados de {len(champions_list)} campeones.")

if __name__ == "__main__":
    run_scraper()
