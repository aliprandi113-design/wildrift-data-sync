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
                # 1. El primer <video> del DOM es siempre el Hero/Presentación 3D de arriba
                first_video = c_soup.find("video")
                if first_video:
                    video_url = first_video.get("src") or ""
                    if not video_url:
                        source_tag = first_video.find("source")
                        if source_tag:
                            video_url = source_tag.get("src") or ""

                # 2. Fallback: buscar el primer .mp4 en el HTML descartando videos de habilidades
                if not video_url:
                    mp4s = re.findall(r'https://[^"\'\\\s>]+\.mp4', page.content(), re.IGNORECASE)
                    non_ability = [v for v in mp4s if not any(k in v.lower() for k in ("ability", "skill", "passive", "_q", "_w", "_e", "_r"))]
                    if non_ability:
                        video_url = non_ability[0]
                    elif mp4s:
                        video_url = mp4s[0]

                if video_url:
                    videos_db[cid] = {
                        "id": cid,
                        "slug": slug,
                        "name": name,
                        "video3dUrl": video_url
                    }
                    print(f"[OK] {name} ({cid}) -> {video_url}")
                else:
                    print(f"[!] Sin video para {name} ({cid})")
            except Exception as e:
                print(f"[Error] {cid}: {e}")

        browser.close()

    with open("videos_wr.json", "w", encoding="utf-8") as f:
        json.dump(videos_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(videos_db)} videos guardados en videos_wr.json.")

if __name__ == "__main__":
    run_video_scraper()
