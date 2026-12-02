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
            captured_net_videos = []

            def handle_response(response):
                r_url = response.url
                ctype = response.headers.get("content-type", "")
                if any(ext in r_url.lower() for ext in (".mp4", ".webm", ".m3u8")) or "video" in ctype.lower():
                    if r_url.startswith("http") and r_url not in captured_net_videos:
                        captured_net_videos.append(r_url)

            page.on("response", handle_response)

            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(2500)
                html = page.content()

                # Sumar también las URLs presentes en el HTML
                html_videos = re.findall(r'https://[^"\'\\\s>]+\.(?:mp4|webm|m3u8)', html, re.IGNORECASE)
                all_urls = list(dict.fromkeys(captured_net_videos + html_videos))

                # Filtrar las de habilidades
                hero_urls = [
                    u for u in all_urls
                    if "champion-abilities" not in u.lower()
                    and not re.search(r'(ability|skill|passive|[_-][pqwer]\d?\.(?:mp4|webm))', u, re.IGNORECASE)
                ]

                if slug == "aatrox":
                    print(f"[DEBUG AATROX] Red: {captured_net_videos}")
                    print(f"[DEBUG AATROX] HTML: {html_videos}")

                video_url = hero_urls[0] if hero_urls else (all_urls[0] if all_urls else "")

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
            finally:
                page.remove_listener("response", handle_response)

        browser.close()

    with open("videos_wr.json", "w", encoding="utf-8") as f:
        json.dump(videos_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(videos_db)} videos guardados en videos_wr.json.")

if __name__ == "__main__":
    run_video_scraper()
