import json
import os
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

RIOT_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
RIOT_BASE = f"https://{RIOT_HOST}"
RIOT_CHAMPIONS_URL = f"{RIOT_BASE}/es-mx/champions/"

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

def extract_official_abilities(html_text: str) -> list:
    soup = BeautifulSoup(html_text, "html.parser")
    abilities = []
    slots = ["P", "Q", "W", "E", "R"]

    next_script = soup.find("script", id="__NEXT_DATA__")
    if not next_script or not next_script.string:
        return abilities

    try:
        data = json.loads(next_script.string)
        blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])

        for blade in blades:
            if blade.get("type") == "characterAbilities":
                groups = blade.get("groups") or []
                for idx, grp in enumerate(groups[:5]):
                    slot = slots[idx] if idx < len(slots) else str(idx)
                    name = grp.get("label") or grp.get("title") or f"Habilidad {slot}"

                    # Icono oficial
                    icon_url = ""
                    thumb = grp.get("thumbnail") or {}
                    if isinstance(thumb, dict):
                        icon_url = thumb.get("url") or thumb.get("src") or ""

                    # Video demostrativo .mp4 oficial de la habilidad
                    video_url = ""
                    content = grp.get("content") or {}
                    if isinstance(content, dict):
                        media = content.get("media") or {}
                        sources = media.get("sources") or []
                        if sources and isinstance(sources[0], dict):
                            video_url = sources[0].get("src") or ""

                    # Descripción oficial del juego (corta y directa)
                    desc_raw = ""
                    if isinstance(content, dict):
                        desc_obj = content.get("description") or {}
                        if isinstance(desc_obj, dict):
                            desc_raw = desc_obj.get("body") or desc_obj.get("html") or ""
                        elif isinstance(desc_obj, str):
                            desc_raw = desc_obj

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
    except Exception as e:
        print(f"Error parseando __NEXT_DATA__: {e}")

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
        page.wait_for_timeout(3000)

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
            url = f"{RIOT_CHAMPIONS_URL}{slug}/"
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1200)
                ab_list = extract_official_abilities(page.content())

                if ab_list:
                    abilities_db[cid] = {
                        "id": cid,
                        "slug": slug,
                        "name": name,
                        "abilities": ab_list
                    }
                    print(f"[OK] {name} ({cid}) -> {len(ab_list)} habilidades + videos")
                else:
                    print(f"[!] Sin habilidades en {url}")
            except Exception as e:
                print(f"[Error] {name} ({cid}): {e}")

        browser.close()

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)

    print(f"Finalizado: {len(abilities_db)} campeones guardados en abilities_wr.json.")

if __name__ == "__main__":
    run_abilities_scraper()
