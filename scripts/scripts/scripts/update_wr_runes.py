import json
import os
import re
import time
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from playwright.sync_api import sync_playwright

WIKI_RUNE_INDEX = "https://leagueoflegends.com"
WIKI_BASE = "https://leagueoflegends.com"

BRANCH_TRANSLATIONS = {
    "Domination": "Dominación",
    "Precision": "Precisión",
    "Resolve": "Valor",
    "Inspiration": "Brujería",
    "Sorcery": "Brujería",
}

translator = GoogleTranslator(source="en", target="es")


def translate_es(text: str) -> str:
    clean = re.sub(r"\s+", " ", text or "").strip()
    if not clean:
        return ""
    try:
        return translator.translate(clean)
    except Exception:
        return clean


def slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip().lower()).strip("_")
    return s


def parse_rune_page(page, url: str) -> dict | None:
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(800)
        soup = BeautifulSoup(page.content(), "html.parser")

        # Descartar runas marcadas como eliminadas o históricas
        page_text = soup.get_text(" ", strip=True)
        if "removed from Wild Rift" in page_text or "historical" in url.lower():
            return None

        title_el = soup.select_one("h1#firstHeading, h1.page-header__title")
        en_name = title_el.get_text(strip=True) if title_el else ""
        en_name = re.sub(r"^WR:", "", en_name).strip()
        if not en_name:
            return None

        # Detectar rama (Domination, Precision, Resolve, Inspiration) y slot (Keystone vs Minor)
        branch = "Dominación"
        for en_b, es_b in BRANCH_TRANSLATIONS.items():
            if re.search(rf"\b{en_b}\b", page_text, re.IGNORECASE):
                branch = es_b
                break

        is_keystone = bool(re.search(r"\bKeystone\b", page_text, re.IGNORECASE))
        slot_type = "Clave" if is_keystone else "Primaria"

        # Detectar Tier (0 para Clave; 1, 2 o 3 para menores)
        tier = 0
        if not is_keystone:
            m_tier = re.search(r"Slot\s*([123])|Tier\s*([123])|Row\s*([123])", page_text, re.IGNORECASE)
            if m_tier:
                tier = int(m_tier.group(1) or m_tier.group(2) or m_tier.group(3))
            else:
                tier = 1

        # Extraer URL oficial del ícono PNG transparente de Wild Rift (*_WR_rune.png)
        icon_url = ""
        for img in soup.select("img"):
            src = img.get("src") or img.get("data-src") or ""
            if "_WR_rune" in src or "rune" in src.lower():
                if src.startswith("//"):
                    src = "https:" + src
                elif src.startswith("/"):
                    src = WIKI_BASE + src
                # Preferir resolución limpia (ej. 120px o original)
                src = re.sub(r"/thumb/(.+?)/\d+px-[^?]+", r"/\1", src)
                icon_url = src
                break

        # Extraer descripción del efecto de la runa
        desc_parts = []
        for p in soup.select(".mw-parser-output > p, .mw-parser-output table td"):
            txt = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
            if len(txt) > 35 and en_name.lower() in txt.lower() and "Wild Rift" not in txt[:30]:
                desc_parts.append(txt)
                if len(desc_parts) >= 2:
                    break

        en_desc = " ".join(desc_parts).strip()
        if not en_desc:
            for p in soup.select(".mw-parser-output > p"):
                txt = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
                if len(txt) > 40:
                    en_desc = txt
                    break

        es_name = translate_es(en_name)
        es_desc = translate_es(en_desc)
        subtitle = f"Runa Clave de {branch}" if is_keystone else f"Runa de {branch} (Nivel {tier})"

        return {
            "id": slugify(en_name),
            "name": es_name,
            "enName": en_name,
            "subtitle": subtitle,
            "description": es_desc,
            "iconUrl": icon_url,
            "branch": branch,
            "slotType": slot_type,
            "tier": tier,
        }
    except Exception as e:
        print(f"[WARN] Error procesando {url}: {e}")
        return None


def main():
    runes = []
    seen_ids = set()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = context.new_page()

        print(f"[INFO] Abriendo índice de runas: {WIKI_RUNE_INDEX}")
        page.goto(WIKI_RUNE_INDEX, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(1500)

        soup = BeautifulSoup(page.content(), "html.parser")
        candidate_links = []
        for a in soup.select(".mw-parser-output a[href]"):
            href = a.get("href", "")
            if href.startswith("/en-us/WR:") and not any(
                skip in href for skip in ["WR:Rune", "WR:Patch", "WR:Item", "WR:Champion", "#"]
            ):
                full_url = WIKI_BASE + href
                if full_url not in candidate_links:
                    candidate_links.append(full_url)

        print(f"[INFO] Enlaces de runas encontrados: {len(candidate_links)}")

        for url in candidate_links:
            data = parse_rune_page(page, url)
            if data and data["id"] not in seen_ids:
                seen_ids.add(data["id"])
                runes.append(data)
                print(f"  + {data['name']} ({data['branch']} | {data['slotType']} T{data['tier']})")
            time.sleep(0.3)

        browser.close()

    # Ordenar: Claves primero, luego por rama y tier
    runes.sort(key=lambda r: (0 if r["slotType"] == "Clave" else 1, r["branch"], r["tier"], r["name"]))

    out_path = os.path.join(os.path.dirname(__file__), "..", "runes_wr.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(runes, f, ensure_ascii=False, indent=2)

    print(f"[OK] runes_wr.json guardado con {len(runes)} runas activas.")


if __name__ == "__main__":
    main()
