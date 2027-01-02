import json
import os
import re
import time
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from playwright.sync_api import sync_playwright

WIKI_HOST = ".".join(["wiki", "leagueoflegends", "com"])
WIKI_BASE = f"https://{WIKI_HOST}"
WIKI_RUNE_INDEX = f"{WIKI_BASE}/en-us/WR:Rune"

BRANCH_MAP = {
    "Domination": ("Dominación", "Daño súbito inmediato"),
    "Precision": ("Precisión", "Vigorización al estar en combate continuo"),
    "Resolve": ("Valor", "Aumenta la supervivencia"),
    "Sorcery": ("Brujería", "Habilidades potenciadas y manipulación de recursos"),
    "Inspiration": ("Brujería", "Habilidades potenciadas y manipulación de recursos"),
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
    return re.sub(r"[^a-zA-Z0-9]+", "_", name.strip().lower()).strip("_")


def clean_icon_url(src: str) -> str:
    if not src:
        return ""
    if src.startswith("//"):
        src = "https:" + src
    elif src.startswith("/"):
        src = WIKI_BASE + src
    # Convertir miniatura /thumb/.../52px-Name_WR_rune.png a imagen limpia 120px
    src = re.sub(r"/\d+px-([^/?]+)", r"/120px-\1", src)
    return src


def extract_index_roster(soup: BeautifulSoup) -> list:
    """Extrae el roster exacto (Keystones + Paths Slot 1/2/3) desde WR:Rune."""
    roster = []
    seen = set()

    # 1. Extraer Keystones (aparecen antes de la tabla Paths)
    content = soup.select_one(".mw-parser-output")
    if not content:
        return roster

    # Buscar bloques/tablas de Keystones
    for a in content.select("a[href^='/en-us/WR:']"):
        href = a.get("href", "")
        title = a.get("title", "") or a.get_text(" ", strip=True)
        if not title or any(skip in href for skip in ["WR:Rune", "WR:Patch", "WR:Item", "WR:Champion", "#"]):
            continue

        # Verificar si está dentro de una tabla de Paths (tiene fila <tr> con 4 celdas: Path, Slot1, Slot2, Slot3)
        parent_tr = a.find_parent("tr")
        if parent_tr:
            cells = parent_tr.find_all(["td", "th"], recursive=False)
            if len(cells) >= 4:
                path_text = cells[0].get_text(" ", strip=True)
                matched_branch = None
                for en_b in BRANCH_MAP:
                    if en_b.lower() in path_text.lower():
                        matched_branch = en_b
                        break
                if matched_branch:
                    cell_idx = None
                    for idx_c, cell in enumerate(cells[1:4], start=1):
                        if a in cell.find_all("a"):
                            cell_idx = idx_c
                            break
                    if cell_idx is not None:
                        en_clean = re.sub(r"^WR:", "", title).replace("(Rune)", "").strip()
                        r_id = slugify(en_clean)
                        if r_id not in seen:
                            seen.add(r_id)
                            img = a.find("img") or (a.find_previous("img") if a.find_previous("a") == a else None)
                            icon = clean_icon_url(img.get("src") or img.get("data-src") or "") if img else ""
                            roster.append({
                                "id": r_id,
                                "enName": en_clean,
                                "href": WIKI_BASE + href,
                                "enBranch": matched_branch,
                                "slotType": "Primaria",
                                "tier": cell_idx,
                                "iconUrl": icon,
                            })
                        continue

        # Si no está en la tabla de 4 columnas, verificar si pertenece al bloque Keystones
        prev_heading = a.find_previous(["h2", "h3", "b", "strong"])
        heading_txt = prev_heading.get_text(" ", strip=True) if prev_heading else ""
        if "Keystone" in heading_txt:
            en_clean = re.sub(r"^WR:", "", title).replace("(Rune)", "").strip()
            r_id = slugify(en_clean)
            if r_id not in seen:
                seen.add(r_id)
                img = a.find("img")
                icon = clean_icon_url(img.get("src") or img.get("data-src") or "") if img else ""
                roster.append({
                    "id": r_id,
                    "enName": en_clean,
                    "href": WIKI_BASE + href,
                    "enBranch": "Keystone",
                    "slotType": "Clave",
                    "tier": 0,
                    "iconUrl": icon,
                })

    return roster


def fetch_rune_details(page, item: dict) -> dict:
    """Visita la página individual WR:<Runa> para obtener descripción y confirmar rama/ícono."""
    es_branch, default_sub = BRANCH_MAP.get(item["enBranch"], ("Dominación", "Runa de Wild Rift"))
    en_desc = ""
    icon_url = item["iconUrl"]

    try:
        page.goto(item["href"], wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(700)
        soup = BeautifulSoup(page.content(), "html.parser")
        page_text = soup.get_text(" ", strip=True)

        # Si es Keystone, detectar a qué rama pertenece por el texto de su ficha
        if item["slotType"] == "Clave":
            for en_b, (es_b, sub_b) in BRANCH_MAP.items():
                if re.search(rf"\b{en_b}\b", page_text, re.IGNORECASE):
                    es_branch = es_b
                    default_sub = sub_b
                    break

        # Confirmar ícono *_WR_rune.png en alta calidad
        for img in soup.select("img"):
            src = img.get("src") or img.get("data-src") or ""
            if "_WR_rune.png" in src:
                icon_url = clean_icon_url(src)
                break

        # Extraer descripción desde la tabla de datos o párrafos principales
        for td in soup.select(".mw-parser-output table td, .mw-parser-output > p"):
            txt = re.sub(r"\s+", " ", td.get_text(" ", strip=True))
            if len(txt) > 35 and not txt.startswith("Patch") and "Navigation" not in txt:
                # Limpiar referencias tipo [1]
                txt = re.sub(r"\[\d+\]", "", txt).strip()
                en_desc = txt
                break
    except Exception as e:
        print(f"  [WARN] No se pudo leer detalle de {item['enName']}: {e}")

    es_name = translate_es(item["enName"])
    es_desc = translate_es(en_desc) if en_desc else f"Runa {es_name} ({es_branch})"

    return {
        "id": item["id"],
        "name": es_name,
        "enName": item["enName"],
        "subtitle": default_sub,
        "description": es_desc,
        "iconUrl": icon_url,
        "branch": es_branch,
        "slotType": item["slotType"],
        "tier": item["tier"],
    }


def main():
    results = []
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
        roster = extract_index_roster(soup)
        print(f"[INFO] Runas vigentes detectadas en la tabla oficial: {len(roster)}")

        for idx, item in enumerate(roster, start=1):
            rune_obj = fetch_rune_details(page, item)
            results.append(rune_obj)
            print(f"  [{idx}/{len(roster)}] {rune_obj['name']} -> {rune_obj['branch']} | {rune_obj['slotType']} T{rune_obj['tier']}")
            time.sleep(0.25)

        browser.close()

    out_path = os.path.join(os.path.dirname(__file__), "..", "runes_wr.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"[OK] runes_wr.json guardado con {len(results)} runas activas.")


if __name__ == "__main__":
    main()
