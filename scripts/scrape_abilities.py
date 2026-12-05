import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_WEB_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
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

def parse_abilities_from_riot_json(data: dict, champ_name: str) -> list:
    slots = ["P", "Q", "W", "E", "R"]
    blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])

    # 1. Buscar directamente el blade oficial de habilidades (ignorando characterMasthead)
    target_groups = []
    for blade in blades:
        b_type = str(blade.get("type", "")).lower()
        if b_type in ("charactermasthead", "relatedcontent", "charactercardgrid"):
            continue
        if "abilit" in b_type or "tab" in b_type:
            for key in ("groups", "tabs", "items"):
                if isinstance(blade.get(key), list) and len(blade[key]) >= 5:
                    target_groups = blade[key]
                    break
        if target_groups:
            break

    # 2. Respaldo: buscar lista de >= 5 elementos que NO contenga el nombre del campeón como título
    if not target_groups:
        def walk(node):
            nonlocal target_groups
            if target_groups:
                return
            if isinstance(node, dict):
                if node.get("type") == "characterMasthead":
                    return
                for k, v in node.items():
                    if isinstance(v, list) and len(v) >= 5:
                        dump = json.dumps(v)
                        # Debe tener videos mp4 y al menos 4 thumbnails/iconos distintos
                        mp4s = re.findall(r'https://[^"]+\.mp4[^"]*', dump)
                        imgs = re.findall(r'https://[^"]+\.(?:png|jpg|jpeg|webp)[^"]*', dump)
                        if len(mp4s) >= 4 and len(imgs) >= 4:
                            target_groups = v
                            return
                    walk(v)
            elif isinstance(node, list):
                for item in node:
                    walk(item)
        walk(data)

    abilities = []
    for idx, grp in enumerate(target_groups[:5]):
        if not isinstance(grp, dict):
            continue
        slot = slots[idx]
        name = grp.get("label") or grp.get("title") or grp.get("name") or f"Habilidad {slot}"

        # Extraer icono (thumbnail)
        icon_url = ""
        thumb = grp.get("thumbnail") or grp.get("icon") or {}
        if isinstance(thumb, dict):
            icon_url = thumb.get("url") or thumb.get("src") or ""
        if not icon_url:
            imgs = re.findall(r'https://[^"]+\.(?:png|jpg|jpeg|webp)[^"]*', json.dumps(grp))
            if imgs:
                icon_url = imgs[0]

        # Extraer video .mp4 y descripción dentro de content
        content = grp.get("content") if isinstance(grp.get("content"), dict) else grp
        mp4s = re.findall(r'https://[^"]+\.mp4[^"]*', json.dumps(content))
        video_url = mp4s[0] if mp4s else ""

        desc_raw = ""
        for field in ("description", "body", "text", "subtitle"):
            val = content.get(field)
            if isinstance(val, dict):
                desc_raw = val.get("body") or val.get("html") or val.get("text") or ""
            elif isinstance(val, str) and len(val) > 5:
                desc_raw = val
            if desc_raw:
                break

        description = clean_html_text(desc_raw)

        abilities.append({
            "slot": slot,
            "key": slot,
            "name": name.strip(),
            "iconUrl": icon_url,
            "iconFile": icon_url.split("/")[-1].split("?")[0] if icon_url else "",
            "videoUrl": video_url,
            "scaling": "",
            "description": description
        })

    return abilities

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
            champ_url = f"{RIOT_CHAMPIONS_URL}{slug}/"

            try:
                page.goto(champ_url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(900)

                page_soup = BeautifulSoup(page.content(), "html.parser")
                next_script = page_soup.find("script", id="__NEXT_DATA__")
                ab_list = []
                if next_script and next_script.string:
                    champ_json = json.loads(next_script.string)
                    ab_list = parse_abilities_from_riot_json(champ_json, name)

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
                    print(f"[!] Sin habilidades en __NEXT_DATA__ para {slug}")
            except Exception as e:
                print(f"[Error] {name} ({cid}): {e}")

        browser.close()

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(abilities_db)} campeones guardados en abilities_wr.json.")

if __name__ == "__main__":
    run_abilities_scraper()
