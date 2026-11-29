import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

BASE_URL = "https://bestbuildwr.com"

def run_scraper():
    champions_list = []
    abilities_db = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            locale="es-ES"
        )
        page = context.new_page()

        # 1. Abrimos el listado completo de BestBuildWR
        page.goto(f"{BASE_URL}/champions", wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(2000)
        soup = BeautifulSoup(page.content(), "html.parser")

        seen = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/champions/" in href and href.rstrip("/") != "/champions":
                full_url = href if href.startswith("http") else f"{BASE_URL}{href}"
                slug = href.rstrip("/").split("/")[-1].lower()
                if not slug or slug in seen:
                    continue

                h2 = a.find("h2")
                name = h2.get_text(strip=True) if h2 else a.get_text(strip=True)
                if not name:
                    continue

                # Extraemos las líneas reales desde los iconos /media/roles/<rol>.png
                lanes = []
                for img in a.find_all("img"):
                    src = img.get("src", "")
                    if "/media/roles/" in src:
                        role_key = src.split("/")[-1].replace(".png", "").upper()
                        if role_key not in lanes:
                            lanes.append(role_key)

                seen.add(slug)
                cid = "monkeyking" if slug == "wukong" else re.sub(r"[^a-z0-9]", "", slug)
                champions_list.append({
                    "id": cid,
                    "slug": slug,
                    "name": name,
                    "lanes": lanes,
                    "guideUrl": full_url,
                    "video3dUrl": ""
                })

        champions_list.sort(key=lambda x: x["name"])
        print(f"Campeones encontrados en BestBuildWR: {len(champions_list)}")

        # 2. Entramos a cada campeón para extraer su video 3D y habilidades en español
        slot_order = ["P", "Q", "W", "E", "R"]
        for champ in champions_list:
            cid = champ["id"]
            try:
                page.goto(champ["guideUrl"], wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1200)
                html = page.content()
                c_soup = BeautifulSoup(html, "html.parser")

                # Buscamos etiqueta <video> o <source> o URL .mp4 / .webm en el HTML
                video_url = ""
                vid_tag = c_soup.find("video")
                if vid_tag:
                    video_url = vid_tag.get("src") or ""
                    if not video_url:
                        src_tag = vid_tag.find("source")
                        if src_tag:
                            video_url = src_tag.get("src") or ""

                if not video_url:
                    m = re.search(r'https?://[^"\'\s>]+\.(?:mp4|webm)', html, re.IGNORECASE)
                    if m:
                        video_url = m.group(0)
                    else:
                        m_rel = re.search(r'(/media/[^"\'\s>]+\.(?:mp4|webm))', html, re.IGNORECASE)
                        if m_rel:
                            video_url = f"{BASE_URL}{m_rel.group(1)}"

                if video_url and video_url.startswith("/"):
                    video_url = f"{BASE_URL}{video_url}"

                champ["video3dUrl"] = video_url

                # Extraemos las habilidades de la página de detalle
                parsed_spells = {}
                skill_blocks = c_soup.select("[class*='habilidad'], [class*='skill'], [class*='ability']")
                texts = []
                for blk in skill_blocks:
                    t = re.sub(r"\s+", " ", blk.get_text(" ", strip=True)).strip()
                    if 25 < len(t) < 850 and t not in texts:
                        texts.append(t)

                for idx, txt in enumerate(texts[:5]):
                    parsed_spells[slot_order[idx]] = {
                        "description": txt,
                        "cooldown": "",
                        "cost": ""
                    }

                if parsed_spells:
                    abilities_db[cid] = parsed_spells
            except Exception as e:
                print(f"Error en {cid}: {e}")
                continue

        browser.close()

    with open("champions.json", "w", encoding="utf-8") as f:
        json.dump(champions_list, f, ensure_ascii=False, indent=2)

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)

    videos_count = sum(1 for c in champions_list if c["video3dUrl"])
    print(f"Listo: {len(champions_list)} campeones, {videos_count} videos 3D y {len(abilities_db)} sets de habilidades.")

if __name__ == "__main__":
    run_scraper()
