import json
import re
import urllib.request
from bs4 import BeautifulSoup

RIOT_BASE_URL = "https://leagueoflegends.com"
RIOT_CHAMPIONS_URL = f"{RIOT_BASE_URL}/es-mx/champions/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
}

def fetch_html(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8")

def normalize_id(slug: str) -> str:
    slug = slug.lower().strip()
    if slug in ("wukong", "monkey-king", "monkeyking"):
        return "monkeyking"
    if slug in ("nunu", "nunu-willump", "nunu-y-willump"):
        return "nunu"
    return re.sub(r"[^a-z0-9]", "", slug)

def extract_masthead_video(html_text: str) -> str:
    soup = BeautifulSoup(html_text, "html.parser")
    
    # 1. Extracción directa y limpia desde __NEXT_DATA__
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

    # 2. Respaldo directo sobre la etiqueta CharacterMasthead
    masthead = soup.find("section", attrs={"data-testid": "CharacterMasthead"})
    if masthead:
        source_tag = masthead.find("source", src=True)
        if source_tag:
            return source_tag["src"]

    return ""

def run_video_scraper():
    videos_db = {}

    print(f"Conectando con {RIOT_CHAMPIONS_URL}...")
    html_list = fetch_html(RIOT_CHAMPIONS_URL, timeout=20)

    soup = BeautifulSoup(html_list, "html.parser")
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
            c_html = fetch_html(url, timeout=15)
            video_url = extract_masthead_video(c_html)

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

    with open("videos_wr.json", "w", encoding="utf-8") as f:
        json.dump(videos_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(videos_db)} videos guardados en videos_wr.json.")

if __name__ == "__main__":
    run_video_scraper()
