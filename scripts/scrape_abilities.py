import json
import re
import subprocess
import sys
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

try:
    from deep_translator import GoogleTranslator
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "deep-translator"])
    from deep_translator import GoogleTranslator

RIOT_WEB_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
RIOT_CHAMPIONS_URL = f"https://{RIOT_WEB_HOST}/es-mx/champions/"

WIKI_HOST = ".".join(["wiki", "leagueoflegends", "com"])
WIKI_BASE = f"https://{WIKI_HOST}"

WIKI_NAME_OVERRIDES = {
    "aurelionsol": "Aurelion Sol",
    "bard": "Bard",
    "belveth": "Bel'Veth",
    "chogath": "Cho'Gath",
    "drmundo": "Dr. Mundo",
    "jarvaniv": "Jarvan IV",
    "kaisa": "Kai'Sa",
    "khazix": "Kha'Zix",
    "kogmaw": "Kog'Maw",
    "ksante": "K'Sante",
    "leesin": "Lee Sin",
    "masteryi": "Master Yi",
    "missfortune": "Miss Fortune",
    "monkeyking": "Wukong",
    "nunu": "Nunu & Willump",
    "reksai": "Rek'Sai",
    "renata": "Renata Glasc",
    "tahmkench": "Tahm Kench",
    "twistedfate": "Twisted Fate",
    "velkoz": "Vel'Koz",
    "xinzhao": "Xin Zhao"
}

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

def translate_stats_text(en_text: str, translator: GoogleTranslator) -> str:
    if not en_text.strip():
        return ""
    try:
        protected = en_text
        protected = re.sub(r"\bAD\b", "__AD__", protected)
        protected = re.sub(r"\bAP\b", "__AP__", protected)
        protected = re.sub(r"\bHP\b", "__HP__", protected)
        protected = re.sub(r"\bMR\b", "__MR__", protected)
        protected = re.sub(r"\bAR\b", "__ARM__", protected)

        lines = [ln.strip() for ln in protected.split("\n") if ln.strip()]
        translated_lines = []
        for ln in lines:
            tr = translator.translate(ln) or ln
            tr = (tr.replace("__AD__", "AD")
                    .replace("__AP__", "AP")
                    .replace("__HP__", "HP")
                    .replace("__MR__", "RM")
                    .replace("__ARM__", "ARM"))
            tr = re.sub(r"STATIC COOLDOWN\s*:", "ENFRIAMIENTO ESTÁTICO:", tr, flags=re.I)
            tr = re.sub(r"COOLDOWN\s*:", "ENFRIAMIENTO:", tr, flags=re.I)
            tr = re.sub(r"COST\s*:", "COSTO:", tr, flags=re.I)
            tr = re.sub(r"CAST TIME\s*:", "LANZAMIENTO:", tr, flags=re.I)
            tr = re.sub(r"RANGE\s*:", "ALCANCE:", tr, flags=re.I)
            translated_lines.append(tr)
        return "\n".join(translated_lines)
    except Exception:
        return en_text

def parse_abilities_from_riot_json(data: dict) -> list:
    slots = ["P", "Q", "W", "E", "R"]
    blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])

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
        name = (grp.get("label") or grp.get("title") or grp.get("name") or f"Habilidad {slot}").strip()

        icon_url = ""
        thumb = grp.get("thumbnail") or grp.get("icon") or {}
        if isinstance(thumb, dict):
            icon_url = thumb.get("url") or thumb.get("src") or ""
        if not icon_url:
            imgs = re.findall(r'https://[^"]+\.(?:png|jpg|jpeg|webp)[^"]*', json.dumps(grp))
            if imgs:
                icon_url = imgs[0]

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
            "name": name,
            "iconUrl": icon_url,
            "iconFile": icon_url.split("/")[-1].split("?")[0] if icon_url else "",
            "videoUrl": video_url,
            "scaling": "",
            "description": description
        })

    return abilities

def scrape_wiki_abilities_with_stats(html_text: str, translator: GoogleTranslator) -> list:
    soup = BeautifulSoup(html_text, "html.parser")
    skill_boxes = soup.select("div.skill")

    extracted = []
    for box in skill_boxes[:5]:
        lines = []

        meta_parts = []
        for stat in box.select(".ability-info-stats__stat"):
            lbl_el = stat.select_one(".ability-info-stats__stat-label")
            val_el = stat.select_one(".ability-info-stats__stat-value")
            if lbl_el and val_el:
                lbl = re.sub(r"\s+", " ", lbl_el.get_text(" ", strip=True)).rstrip(":")
                val = re.sub(r"\s+", " ", val_el.get_text(" ", strip=True))
                if lbl.upper() in ("STATIC COOLDOWN", "COOLDOWN", "COST", "RANGE"):
                    meta_parts.append(f"{lbl.upper()}: {val}")
        if meta_parts:
            lines.append(" • ".join(meta_parts))

        for row in box.select(".ability-info-row"):
            desc_el = row.select_one(".ability-info-description")
            if desc_el:
                for sm in desc_el.find_all("small"):
                    sm.replace_with(sm.get_text(strip=True))
                desc_txt = re.sub(r"\s+", " ", desc_el.get_text(" ", strip=True))
                desc_txt = re.sub(r"\s+([,.;:)])", r"\1", desc_txt)
                desc_txt = re.sub(r"(\()\s+", r"\1", desc_txt)
                if desc_txt:
                    lines.append(desc_txt)

            stats_el = row.select_one(".ability-info-stats")
            if stats_el:
                for sm in stats_el.find_all("small"):
                    sm.replace_with(sm.get_text(strip=True))
                dts = stats_el.find_all("dt")
                dds = stats_el.find_all("dd")
                for dt, dd in zip(dts, dds):
                    k = re.sub(r"\s+", " ", dt.get_text(" ", strip=True)).rstrip(":")
                    v = re.sub(r"\s+", " ", dd.get_text(" ", strip=True))
                    if k and v:
                        lines.append(f"• {k}: {v}")

        if lines:
            raw_block = "\n".join(lines)
            translated = translate_stats_text(raw_block, translator)
            extracted.append(translated)
        else:
            extracted.append("")

    return extracted
def run_abilities_scraper():
    abilities_db = {}
    translator = GoogleTranslator(source="en", target="es")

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
            riot_url = f"{RIOT_CHAMPIONS_URL}{slug}/"
            wiki_name = WIKI_NAME_OVERRIDES.get(cid) or " ".join(w.capitalize() for w in slug.replace("-", " ").split())
            wiki_url = f"{WIKI_BASE}/en-us/WR:{wiki_name.replace(' ', '_')}"

            try:
                page.goto(riot_url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(800)

                page_soup = BeautifulSoup(page.content(), "html.parser")
                next_script = page_soup.find("script", id="__NEXT_DATA__")
                ab_list = []
                if next_script and next_script.string:
                    champ_json = json.loads(next_script.string)
                    ab_list = parse_abilities_from_riot_json(champ_json)

                if ab_list:
                    try:
                        page.goto(wiki_url, wait_until="domcontentloaded", timeout=25000)
                        page.wait_for_timeout(800)
                        wiki_descs = scrape_wiki_abilities_with_stats(page.content(), translator)
                        for i in range(min(len(ab_list), len(wiki_descs))):
                            if wiki_descs[i].strip():
                                ab_list[i]["description"] = wiki_descs[i].strip()
                    except Exception as we:
                        print(f"[Aviso Wiki] {wiki_name}: {we}")

                    abilities_db[cid] = {
                        "id": cid,
                        "slug": slug,
                        "name": name,
                        "abilities": ab_list
                    }
                    vids = sum(1 for a in ab_list if a.get("videoUrl"))
                    print(f"[OK] {name} ({cid}) -> {len(ab_list)} habilidades con stats Wiki | {vids} videos")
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
