import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_BASE_URL = "https://leagueoflegends.com"
RIOT_CHAMPIONS_URL = f"{RIOT_BASE_URL}/es-mx/champions/"

def normalize_id(slug: str) -> str:
    slug = slug.lower().strip()
    if slug in ("wukong", "monkey-king", "monkeyking"):
        return "monkeyking"
    if slug in ("nunu", "nunu-willump", "nunu-y-willump"):
        return "nunu"
    return re.sub(r"[^a-z0-9]", "", slug)

def run_video_scraper():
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
                page.wait_for_timeout(1800)
                c_soup = BeautifulSoup(page.content(), "html.parser")

                video_url = ""
                # 1. Selector exacto de la presentación principal (CharacterMasthead)
                masthead = c_soup.find("section", attrs={"data-testid": "CharacterMasthead"})
                if masthead:
                    source_tag = masthead.find("source")
                    if source_tag and source_tag.get("src"):
                        video_url = source_tag["src"]
                    else:
                        video_tag = masthead.find("video")
                        if video_tag and video_tag.get("src"):
                            video_url = video_tag["src"]

                # 2. Fallback al primer <video data-testid="mediaHtml5Video">
                if not video_url:
                    hero_vid = c_soup.find("video", attrs={"data-testid": "mediaHtml5Video"})
                    if hero_vid:
                        src_el = hero_vid.find("source")
                        video_url = (src_el.get("src") if src_el else hero_vid.get("src")) or ""

                if video_url:
                    videos_db[cid] = {
                        "id": cid,
                        "slug": slug,
                        "name": name,
                        "video3dUrl": video_url
                    }
                    print(f"[OK] {name} ({cid}) -> {video_url}")
                else:
                    print(f"[!] Sin video de presentación para {name} ({cid})")
            except Exception as e:
                print(f"[Error] {cid}: {e}")

        browser.close()

    with open("videos_wr.json", "w", encoding="utf-8") as f:
        json.dump(videos_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(videos_db)} videos guardados en videos_wr.json.")

if __name__ == "__main__":
    run_video_scraper()
