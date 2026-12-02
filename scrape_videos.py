import json
import os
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

def extract_masthead_video(html_text: str) -> str:
    soup = BeautifulSoup(html_text, "html.parser")
    
    # 1. Extracción exacta desde __NEXT_DATA__ (solo presentación principal)
    next_data_script = soup.find("script", id="__NEXT_DATA__")
    if next_data_script and next_data_script.string:
        try:
            data = json.loads(next_data_script.string)
            blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])
            for blade in blades:
                if blade.get("type") == "characterMasthead":
                    sources = blade.get("backdrop", {}).get("background", {}).get("sources", [])
                    if sources and sources[0].get("src"):
                        return sources[0]["src"]
        except json.JSONDecodeError:
            pass

    # 2. Respaldo directo sobre CharacterMasthead
    masthead = soup.find("section", attrs={"data-testid": "CharacterMasthead"})
    if masthead:
        source_tag = masthead.find("source", src=True)
        if source_tag:
            return source_tag["src"]

    return ""

def load_champions_from_local() -> dict:
    """Intenta cargar los slugs desde champions.json si existe en el repo."""
    champs = {}
    if os.path.exists("champions.json"):
        try:
            with open("champions.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                items = data.values() if isinstance(data, dict) else data
                for item in items:
                    if isinstance(item, dict):
                        slug = item.get("slug") or item.get("id") or item.get("name", "")
                        name = item.get("name") or slug.capitalize()
                        if slug:
                            clean_slug = slug.lower().strip().replace(" ", "-").replace("'", "")
                            if clean_slug == "monkeyking":
                                clean_slug = "wukong"
                            elif clean_slug == "nunu":
                                clean_slug = "nunu-willump"
                            champs[clean_slug] = name
        except Exception as e:
            print(f"Aviso leyendo champions.json: {e}")
    return champs

def run_video_scraper():
    videos_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            locale="es-MX",
            viewport={"width": 1920, "height": 1080}
        )
        page = context.new_page()

        champs = {}
        print(f"Conectando con {RIOT_CHAMPIONS_URL}...")
        try:
            page.goto(RIOT_CHAMPIONS_URL, wait_until="domcontentloaded", timeout=40000)
            page.wait_for_timeout(3000)
            soup = BeautifulSoup(page.content(), "html.parser")

            for a in soup.find_all("a", href=True):
                href = a["href"]
                match = re.match(r"^(?:https://wildrift\.leagueoflegends\.com)?/es-mx/champions/([^/]+)/?$", href)
                if match:
                    slug = match.group(1).lower()
                    if slug not in champs:
                        champs[slug] = a.get_text(strip=True) or slug.capitalize()
        except Exception as e:
            print(f"Error cargando índice web: {e}")

        if not champs:
            print("Usando respaldo local desde champions.json...")
            champs = load_champions_from_local()

        print(f"Campeones a procesar: {len(champs)}")

        for slug in sorted(champs.keys()):
            cid = normalize_id(slug)
            name = champs[slug]
            url_es = f"{RIOT_BASE_URL}/es-mx/champions/{slug}/"
            url_en = f"{RIOT_BASE_URL}/en-us/champions/{slug}/"
            
            try:
                # 1. Intentar primero en español (es-mx)
                page.goto(url_es, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1500)
                video_url = extract_masthead_video(page.content())
                lang_used = "es-mx"

                # 2. Respaldo automático en inglés (en-us) si es-mx no tiene video
                if not video_url:
                    page.goto(url_en, wait_until="domcontentloaded", timeout=25000)
                    page.wait_for_timeout(1500)
                    video_url = extract_masthead_video(page.content())
                    lang_used = "en-us"

                if video_url:
                    videos_db[cid] = {
                        "id": cid,
                        "slug": slug,
                        "name": name,
                        "video3dUrl": video_url
                    }
                    print(f"[OK - {lang_used}] {name} ({cid}) -> {video_url}")
                else:
                    print(f"[!] Sin video de presentación en es-mx ni en-us para {name} ({cid})")
            except Exception as e:
                print(f"[Error] {cid}: {e}")

        browser.close()

    with open("videos_wr.json", "w", encoding="utf-8") as f:
        json.dump(videos_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(videos_db)} videos guardados en videos_wr.json.")

if __name__ == "__main__":
    run_video_scraper()
vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv
