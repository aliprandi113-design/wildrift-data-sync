import json
import re
import urllib.parse
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_WEB_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
RIOT_PUB_HOST = ".".join(["content", "publishing", "riotgames", "com"])
RIOT_CHAMPIONS_URL = f"https://{RIOT_WEB_HOST}/es-mx/champions/"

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

    return []

def run_abilities_scraper():
    abilities_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            locale="es-MX",
            viewport={"width": 1920, "height": 1080}
        )
        page = context.new_page()

        print(f"Conectando con {RIOT_CHAMPIONS_URL}...")
        page.goto(RIOT_CHAMPIONS_URL, wait_until="domcontentloaded", timeout=40000)
        page.wait_for_timeout(2500)

        soup = BeautifulSoup(page.content(), "html.parser")
        champs = {}
        for a in soup.find_all("a", href=True):
            match = re.match(r"^(?:https://wildrift\.leagueoflegends\.com)?/es-mx/champions/([^/]+)/?$", a["href"])
            if match:
                slug = match.group(1).lower()
                if slug not in champs:
                    champs[slug] = a.get_text(strip=True) or slug.capitalize()

        print(f"Campeones detectados: {len(champs)}")

        for slug in sorted(champs.keys()):
            cid = normalize_id(slug)
            name = champs[slug]
            encoded_path = urllib.parse.quote(f"/champions/{slug}/", safe="")
            api_url = f"https://{RIOT_PUB_HOST}/publishing-content/v2.0/build/channel/wildrift_website/page/{encoded_path}?locale=es-mx"

            try:
                resp = context.request.get(api_url, timeout=15000)
                if resp.ok:
                    champ_json = resp.json()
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
                else:
                    print(f"[!] HTTP {resp.status} para {slug}")
            except Exception as e:
                print(f"[Error] {name} ({cid}): {e}")

        browser.close()

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(abilities_db)} campeones guardados en abilities_wr.json.")

if __name__ == "__main__":
    run_abilities_scraper()
