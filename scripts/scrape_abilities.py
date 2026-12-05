import json
import re
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
RIOT_BASE = f"https://{RIOT_HOST}"
RIOT_CHAMPIONS_URL = f"{RIOT_BASE}/es-mx/champions/"
RIOT_API_BASE = "https://riotgames.com"

def normalize_id(slug: str) -> str:
    clean = slug.lower().strip()
    if clean in ("wukong", "monkey-king", "monkeyking"):
        return "monkeyking"
    if "nunu" in clean:
        return "nunu"
    return re.sub(r"[^a-z0-9]", "", clean)

def clean_html_text(raw_html: str) -> str:
    if not raw_html:
        return ""
    text = BeautifulSoup(raw_html, "html.parser").get_text(" ", strip=True)
    text = re.sub(r"\s+([,.])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()

def parse_abilities_from_riot_json(data: dict) -> list:
    slots = ["P", "Q", "W", "E", "R"]
    abilities = []

    # Buscar cualquier arreglo de 5 elementos (groups / tabs / items) que contenga videos .mp4
    candidate_lists = []

    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if isinstance(v, list) and 4 <= len(v) <= 6:
                    dump = json.dumps(v)
                    if ".mp4" in dump:
                        candidate_lists.append(v)
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(data)

    for grp_list in candidate_lists:
        temp = []
        for idx, grp in enumerate(grp_list[:5]):
            if not isinstance(grp, dict):
                continue
            slot = slots[idx]
            name = grp.get("label") or grp.get("title") or grp.get("name") or f"Habilidad {slot}"

            dump_item = json.dumps(grp)
            mp4s = re.findall(r'https://[^"]+\.mp4[^"]*', dump_item)
            imgs = re.findall(r'https://[^"]+\.(?:png|jpg|jpeg|webp)[^"]*', dump_item)

            video_url = mp4s[0] if mp4s else ""
            icon_url = imgs[0] if imgs else ""

            desc_raw = ""
            content = grp.get("content") if isinstance(grp.get("content"), dict) else grp
            for field in ("description", "body", "subtitle", "text"):
                val = content.get(field)
                if isinstance(val, dict):
                    desc_raw = val.get("body") or val.get("html") or val.get("text") or ""
                elif isinstance(val, str) and len(val) > 10:
                    desc_raw = val
                if desc_raw:
                    break

            description = clean_html_text(desc_raw)
            if video_url or icon_url or description:
                temp.append({
                    "slot": slot,
                    "key": slot,
                    "name": name.strip(),
                    "iconUrl": icon_url,
                    "iconFile": icon_url.split("/")[-1].split("?")[0] if icon_url else "",
                    "videoUrl": video_url,
                    "scaling": "",
                    "description": description
                })

        if len(temp) >= 4:
            return temp

    return abilities

def fetch_champion_api_json(slug: str) -> dict:
    encoded_path = urllib.parse.quote(f"/champions/{slug}/", safe="")
    api_url = f"{RIOT_API_BASE}/{encoded_path}?locale=es-mx"
    req = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

def run_abilities_scraper():
    abilities_db = {}

    # 1. Obtener lista oficial de los 144 slugs desde la API de Riot
    print("Obteniendo lista oficial de campeones desde Riot Publishing API...")
    champs = {}
    try:
        index_encoded = urllib.parse.quote("/champions/", safe="")
        index_url = f"{RIOT_API_BASE}/{index_encoded}?locale=es-mx"
        req = urllib.request.Request(index_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            index_data = json.loads(resp.read().decode("utf-8"))

        def find_slugs(node):
            if isinstance(node, dict):
                payload = node.get("action", {}).get("payload", {}) if isinstance(node.get("action"), dict) else {}
                url_val = str(payload.get("url") or node.get("url") or "")
                m = re.search(r"/champions/([^/]+)/?$", url_val)
                if m:
                    s = m.group(1).lower()
                    if s not in champs:
                        champs[s] = node.get("title") or s.capitalize()
                for v in node.values():
                    find_slugs(v)
            elif isinstance(node, list):
                for it in node:
                    find_slugs(it)

        find_slugs(index_data)
    except Exception as e:
        print(f"Aviso leyendo índice API: {e}")

    print(f"Campeones detectados: {len(champs)}")

    # 2. Consultar JSON oficial de cada campeón
    for slug in sorted(champs.keys()):
        cid = normalize_id(slug)
        name = champs[slug]
        try:
            champ_json = fetch_champion_api_json(slug)
            ab_list = parse_abilities_from_riot_json(champ_json)
            if ab_list:
                abilities_db[cid] = {
                    "id": cid,
                    "slug": slug,
                    "name": name,
                    "abilities": ab_list
                }
                vids = sum(1 for a in ab_list if a.get("videoUrl"))
                print(f"[OK] {name} ({cid}) -> {len(ab_list)} habilidades | {vids} videos")
            else:
                print(f"[!] Sin habilidades en JSON para {slug}")
        except Exception as e:
            print(f"[Error] {name} ({cid}): {e}")

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(abilities_db)} campeones guardados en abilities_wr.json.")

if __name__ == "__main__":
    run_abilities_scraper()
