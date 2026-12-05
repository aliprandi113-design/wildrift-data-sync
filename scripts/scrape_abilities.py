import json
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

def extract_official_abilities(page) -> list:
    abilities = []
    slots = ["P", "Q", "W", "E", "R"]

    # 1. Intentar primero desde __NEXT_DATA__ buscando cualquier blade o lista de habilidades
    html_text = page.content()
    soup = BeautifulSoup(html_text, "html.parser")
    next_script = soup.find("script", id="__NEXT_DATA__")
    if next_script and next_script.string:
        try:
            data = json.loads(next_script.string)

            def find_abilities_groups(node):
                if isinstance(node, dict):
                    if node.get("type") in ("characterAbilities", "abilities") and isinstance(node.get("groups"), list):
                        return node["groups"]
                    for v in node.values():
                        res = find_abilities_groups(v)
                        if res:
                            return res
                elif isinstance(node, list):
                    for item in node:
                        res = find_abilities_groups(item)
                        if res:
                            return res
                return None

            groups = find_abilities_groups(data) or []
            for idx, grp in enumerate(groups[:5]):
                slot = slots[idx] if idx < len(slots) else str(idx)
                name = grp.get("label") or grp.get("title") or grp.get("name") or f"Habilidad {slot}"

                icon_url = ""
                thumb = grp.get("thumbnail") or grp.get("icon") or {}
                if isinstance(thumb, dict):
                    icon_url = thumb.get("url") or thumb.get("src") or ""
                elif isinstance(thumb, str):
                    icon_url = thumb

                video_url = ""
                content = grp.get("content") or grp
                if isinstance(content, dict):
                    media = content.get("media") or {}
                    sources = media.get("sources") or []
                    if sources and isinstance(sources[0], dict):
                        video_url = sources[0].get("src") or ""
                    elif isinstance(media.get("url"), str):
                        video_url = media["url"]

                desc_raw = ""
                if isinstance(content, dict):
                    desc_obj = content.get("description") or content.get("body") or ""
                    if isinstance(desc_obj, dict):
                        desc_raw = desc_obj.get("body") or desc_obj.get("html") or ""
                    elif isinstance(desc_obj, str):
                        desc_raw = desc_obj

                description = clean_html_text(desc_raw)
                if icon_url or description:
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
        except Exception:
            pass

    if len(abilities) >= 4:
        return abilities

    # 2. Respaldo interactivo: hacer clic en cada botón de habilidad renderizado en pantalla
    abilities = []
    try:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.45)")
        page.wait_for_timeout(1200)

        buttons = page.locator("section[data-testid*='Abilities'] button, [class*='abilities'] button")
        count = min(buttons.count(), 5)
        for idx in range(count):
            slot = slots[idx]
            btn = buttons.nth(idx)
            icon_url = btn.locator("img").first.get_attribute("src") or ""
            btn.click(force=True)
            page.wait_for_timeout(500)

            section = page.locator("section[data-testid*='Abilities'], [class*='abilities']").first
            video_url = ""
            if section.locator("video source").count() > 0:
                video_url = section.locator("video source").first.get_attribute("src") or ""
            elif section.locator("video").count() > 0:
                video_url = section.locator("video").first.get_attribute("src") or ""

            title_el = section.locator("h2, h3, [class*='title']").first
            name = title_el.inner_text().strip() if title_el.count() > 0 else f"Habilidad {slot}"

            desc_el = section.locator("p").first
            description = desc_el.inner_text().strip() if desc_el.count() > 0 else ""

            abilities.append({
                "slot": slot,
                "key": slot,
                "name": name,
                "iconUrl": icon_url,
                "iconFile": icon_url.split("/")[-1].split("?")[0] if icon_url else "",
                "videoUrl": video_url,
                "scaling": "",
                "description": description
            })
    except Exception:
        pass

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
                ab_list = extract_official_abilities(page)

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
