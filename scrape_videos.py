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

def extract_intro_video(page, html: str, net_urls: list) -> str:
    # 1. Buscar en __NEXT_DATA__ cualquier URL que NO sea de champion-abilities
    soup = BeautifulSoup(html, "html.parser")
    next_script = soup.find("script", id="__NEXT_DATA__")
    next_text = next_script.string if (next_script and next_script.string) else html

    # Buscar URLs de video o assets multimedia de Riot (riotcdn, rgpub, contentstack, etc.)
    all_media = re.findall(
        r'https://[^"\'\\\s>]+(?:\.mp4|\.webm|\.m3u8|/videos?/[^"\'\\\s>]+)',
        next_text + "\n" + "\n".join(net_urls),
        re.IGNORECASE
    )
    unique_media = list(dict.fromkeys(all_media))

    # Excluir explícitamente videos de habilidades (champion-abilities)
    intro_candidates = [
        u for u in unique_media
        if "champion-abilities" not in u.lower()
        and not re.search(r'ability_\d+_[pqwer]', u, re.IGNORECASE)
    ]

    if intro_candidates:
        return intro_candidates[0]

    # Fallback: si no hay intro, usar la Definitiva (_R1.mp4) en vez de la Pasiva
    r_videos = [u for u in unique_media if "_r1.mp4" in u.lower()]
    if r_videos:
        return r_videos[0]

    return unique_media[0] if unique_media else ""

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
            net_urls = []

            def on_response(response):
                r_url = response.url
                ctype = response.headers.get("content-type", "").lower()
                if (
                    "video" in ctype
                    or any(k in r_url.lower() for k in (".mp4", ".webm", ".m3u8", "riotcdn", "rgpub", "contentstack"))
                ):
                    if r_url.startswith("http") and r_url not in net_urls:
                        net_urls.append(r_url)

            page.on("response", on_response)

            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(3000)
                html = page.content()

                if slug == "aatrox":
                    print("=== DIAGNOSTICO AATROX ===")
                    for u in net_urls:
                        if any(x in u.lower() for x in ("mp4", "webm", "m3u8", "video", "turntable", "intro", "aatrox")):
                            print("  NET:", u)
                    soup_dbg = BeautifulSoup(html, "html.parser")
                    nd = soup_dbg.find("script", id="__NEXT_DATA__")
                    if nd and nd.string:
                        found_in_nd = re.findall(r'https://[^"\'\\]+', nd.string)
                        for u in list(dict.fromkeys(found_in_nd)):
                            if any(x in u.lower() for x in ("mp4", "webm", "m3u8", "video", "aatrox")):
                                print("  NEXT_DATA:", u)
                    print("==========================")

                video_url = extract_intro_video(page, html, net_urls)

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
                page.remove_listener("response", on_response)

        browser.close()

    with open("videos_wr.json", "w", encoding="utf-8") as f:
        json.dump(videos_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(videos_db)} videos guardados en videos_wr.json.")

if __name__ == "__main__":
    run_video_scraper()
