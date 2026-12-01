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

def pick_hero_video(page, html: str) -> str:
    # 1. Buscar el <video> ubicado en la cabecera superior (Y < 750px) que no sea de habilidades
    hero_src = page.evaluate("""() => {
        const videos = Array.from(document.querySelectorAll('video'));
        for (const v of videos) {
            const rect = v.getBoundingClientRect();
            const src = v.currentSrc || v.src || (v.querySelector('source') ? v.querySelector('source').src : '');
            if (src && src.includes('.mp4') && !src.includes('champion-abilities') && rect.top < 750) {
                return src;
            }
        }
        return '';
    }""")
    if hero_src:
        return hero_src

    # 2. Extraer todos los enlaces .mp4 del HTML / __NEXT_DATA__
    mp4s = re.findall(r'https://[^"\'\\\s>]+\.mp4', html, re.IGNORECASE)
    unique_mp4s = list(dict.fromkeys(mp4s))

    # 3. Filtrar estrictamente los videos de habilidades (champion-abilities, _P1, _Q1, etc.)
    non_ability_mp4s = [
        u for u in unique_mp4s
        if "champion-abilities" not in u.lower()
        and not re.search(r'(ability|skill|passive|[_-][pqwer]\d?\.mp4)', u, re.IGNORECASE)
    ]

    # 4. Priorizar palabras clave típicas de presentación / modelo 3D
    for kw in ("turntable", "intro", "hero", "header", "showcase", "reveal", "idle"):
        for url in non_ability_mp4s:
            if kw in url.lower():
                return url

    if non_ability_mp4s:
        return non_ability_mp4s[0]

    return ""

def run_video_scraper():
    videos_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            locale="es-MX",
            viewport={"width": 1440, "height": 900}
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
                page.goto(url, wait_until="networkidle", timeout=25000)
                page.wait_for_timeout(1200)
                html = page.content()

                video_url = pick_hero_video(page, html)

                if video_url:
                    videos_db[cid] = {
                        "id": cid,
                        "slug": slug,
                        "name": name,
                        "video3dUrl": video_url
                    }
                    print(f"[OK] {name} ({cid}) -> {video_url}")
                else:
                    print(f"[!] Sin video 3D para {name} ({cid})")
            except Exception as e:
                print(f"[Error] {cid}: {e}")

        browser.close()

    with open("videos_wr.json", "w", encoding="utf-8") as f:
        json.dump(videos_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(videos_db)} videos guardados en videos_wr.json.")

if __name__ == "__main__":
    run_video_scraper()
