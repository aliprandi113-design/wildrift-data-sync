import sys

RAW_SCRIPT = r"""
import json
import os
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
RIOT_BASE_URL = f"https://{RIOT_HOST}"
RIOT_CHAMPIONS_URL = f"{RIOT_BASE_URL}/es-mx/champions/"

WIKI_HOST = ".".join(["wiki", "leagueoflegends", "com"])
WIKI_BASE_URL = f"https://{WIKI_HOST}"

WIKI_NAME_OVERRIDES = {
...."aurelionsol": "Aurelion Sol",
...."bard": "Bard",
...."belveth": "Bel'Veth",
...."chogath": "Cho'Gath",
...."drmundo": "Dr. Mundo",
...."jarvaniv": "Jarvan IV",
...."kaisa": "Kai'Sa",
...."khazix": "Kha'Zix",
...."kogmaw": "Kog'Maw",
...."ksante": "K'Sante",
...."leesin": "Lee Sin",
...."masteryi": "Master Yi",
...."missfortune": "Miss Fortune",
...."monkeyking": "Wukong",
...."nunu": "Nunu & Willump",
...."reksai": "Rek'Sai",
...."renata": "Renata Glasc",
...."tahmkench": "Tahm Kench",
...."twistedfate": "Twisted Fate",
...."velkoz": "Vel'Koz",
...."xinzhao": "Xin Zhao"
}

def normalize_id(slug: str) -> str:
....slug = slug.lower().strip()
....if slug in ("wukong", "monkey-king", "monkeyking"):
........return "monkeyking"
....if slug in ("nunu", "nunu-willump", "nunu-y-willump"):
........return "nunu"
....return re.sub(r"[^a-z0-9]", "", slug)

def clean_mediawiki_full_res(url: str) -> str:
....if not url:
........return ""
....if url.startswith("//"):
........url = "https:" + url
....elif url.startswith("/"):
........url = WIKI_BASE_URL + url
....if "/images/thumb/" in url:
........parts = url.split("/images/thumb/")
........sub = parts[1].split("/")
........if len(sub) >= 3:
............url = f"{parts[0]}/images/{sub[0]}/{sub[1]}/{sub[2]}"
....return url.split("?")[0]

def extract_masthead_video(html_text: str) -> str:
....soup = BeautifulSoup(html_text, "html.parser")

....# 1. Extracción exacta desde __NEXT_DATA__ (solo presentación principal)
....next_data_script = soup.find("script", id="__NEXT_DATA__")
....if next_data_script and next_data_script.string:
........try:
............data = json.loads(next_data_script.string)
............blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])
............for blade in blades:
................if blade.get("type") == "characterMasthead":
....................sources = blade.get("backdrop", {}).get("background", {}).get("sources", [])
....................if sources and sources[0].get("src"):
........................return sources[0]["src"]
........except json.JSONDecodeError:
............pass

....# 2. Respaldo directo sobre CharacterMasthead
....masthead = soup.find("section", attrs={"data-testid": "CharacterMasthead"})
....if masthead:
........source_tag = masthead.find("source", src=True)
........if source_tag:
............return source_tag["src"]

....return ""

def extract_animated_2d_from_wiki(html_text: str) -> str:
....soup = BeautifulSoup(html_text, "html.parser")
....# 1. Buscar en el infobox principal del campeón
....for img in soup.select(".portable-infobox img, .infobox img, figure img"):
........src = img.get("data-src") or img.get("src") or ""
........if any(ext in src.lower() for ext in (".webp", ".gif")):
............if "animated" in src.lower() or ".gif" in src.lower():
................return clean_mediawiki_full_res(src)
....# 2. Respaldo: cualquier imagen con 'Animated' en toda la página
....for img in soup.find_all("img"):
........src = img.get("data-src") or img.get("src") or ""
........if "animated" in src.lower() and any(ext in src.lower() for ext in (".webp", ".gif")):
............return clean_mediawiki_full_res(src)
....return ""

def load_champions_from_local() -> dict:
....champs = {}
....if os.path.exists("champions.json"):
........try:
............with open("champions.json", "r", encoding="utf-8") as f:
................data = json.load(f)
................items = data.values() if isinstance(data, dict) else data
................for item in items:
....................if isinstance(item, dict):
........................slug = item.get("slug") or item.get("id") or item.get("name", "")
........................name = item.get("name") or slug.capitalize()
........................if slug:
............................clean_slug = slug.lower().strip().replace(" ", "-").replace("'", "")
............................if clean_slug == "monkeyking":
................................clean_slug = "wukong"
............................elif clean_slug == "nunu":
................................clean_slug = "nunu-willump"
............................champs[clean_slug] = name
........except Exception as e:
............print(f"Aviso leyendo champions.json: {e}", flush=True)
....return champs

def run_video_scraper():
....videos_db = {}

....with sync_playwright() as p:
........browser = p.chromium.launch(headless=True)
........context = browser.new_context(
............user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
............locale="es-MX",
............viewport={"width": 1920, "height": 1080}
........)
........page = context.new_page()

........champs = {}
........print(f"Conectando con {RIOT_CHAMPIONS_URL}...", flush=True)
........try:
............page.goto(RIOT_CHAMPIONS_URL, wait_until="domcontentloaded", timeout=40000)
............page.wait_for_timeout(3000)
............soup = BeautifulSoup(page.content(), "html.parser")

............for a in soup.find_all("a", href=True):
................href = a["href"]
................match = re.match(r"^(?:https://wildrift\.leagueoflegends\.com)?/es-mx/champions/([^/]+)/?$", href)
................if match:
....................slug = match.group(1).lower()
....................if slug not in champs:
........................champs[slug] = a.get_text(strip=True) or slug.capitalize()
........except Exception as e:
............print(f"Error cargando índice web: {e}", flush=True)

........if not champs:
............print("Usando respaldo local desde champions.json...", flush=True)
............champs = load_champions_from_local()

........print(f"Campeones a procesar: {len(champs)}", flush=True)

........for slug in sorted(champs.keys()):
............cid = normalize_id(slug)
............name = champs[slug]
............url_es = f"{RIOT_BASE_URL}/es-mx/champions/{slug}/"
............url_en = f"{RIOT_BASE_URL}/en-us/champions/{slug}/"
............wiki_name = WIKI_NAME_OVERRIDES.get(cid) or " ".join(w.capitalize() for w in slug.replace("-", " ").split())
............wiki_url = f"{WIKI_BASE_URL}/en-us/WR:{wiki_name.replace(' ', '_')}"

............try:
................# 1. Intentar primero en español (es-mx)
................page.goto(url_es, wait_until="domcontentloaded", timeout=25000)
................page.wait_for_timeout(1200)
................video_url = extract_masthead_video(page.content())
................lang_used = "es-mx"

................# 2. Respaldo automático en inglés (en-us) si es-mx no tiene video
................if not video_url:
....................page.goto(url_en, wait_until="domcontentloaded", timeout=25000)
....................page.wait_for_timeout(1200)
....................video_url = extract_masthead_video(page.content())
....................lang_used = "en-us"

................# 3. Extraer Splash Art 2D animado en calidad original desde la Wiki
................anim_2d_url = ""
................try:
....................page.goto(wiki_url, wait_until="domcontentloaded", timeout=25000)
....................page.wait_for_timeout(800)
....................anim_2d_url = extract_animated_2d_from_wiki(page.content())
................except Exception as we:
....................print(f"[Aviso Wiki 2D] {wiki_name}: {we}", flush=True)

................if video_url or anim_2d_url:
....................videos_db[cid] = {
........................"id": cid,
........................"slug": slug,
........................"name": name,
........................"video3dUrl": video_url,
........................"animated2dUrl": anim_2d_url
....................}
....................print(f"[OK - {lang_used}] {name} ({cid}) -> 3D: {'Sí' if video_url else 'No'} | 2D Animado: {'Sí' if anim_2d_url else 'No'}", flush=True)
................else:
....................print(f"[!] Sin video ni splash animado para {name} ({cid})", flush=True)
............except Exception as e:
................print(f"[Error] {cid}: {e}", flush=True)

........browser.close()

    with open("videos_wr.json", "w", encoding="utf-8") as f:
........json.dump(videos_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(videos_db)} registros guardados en videos_wr.json.", flush=True)

if __name__ == "__main__":
....run_video_scraper()
"""

clean_lines = []
for line in RAW_SCRIPT.splitlines():
    dots = len(line) - len(line.lstrip("."))
    clean_lines.append((" " * dots) + line[dots:])

exec("\n".join(clean_lines))
