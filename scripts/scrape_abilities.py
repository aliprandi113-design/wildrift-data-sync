import json
import os
import re
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from playwright.sync_api import sync_playwright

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

translator = GoogleTranslator(source="en", target="es")

def translate_to_es(text: str) -> str:
    if not text or not text.strip():
        return ""
    try:
        translated = translator.translate(text)
        # Normalizar términos clave para que coincidan con el resaltado de colores de la app
        replacements = [
            (r"\bdaño físico\b", "daño físico (AD)"),
            (r"\bdaño mágico\b", "daño mágico (AP)"),
            (r"\bdaño verdadero\b", "daño verdadero"),
            (r"\bvida máxima\b", "vida máxima (HP)"),
            (r"\bvida adicional\b", "vida adicional (HP)"),
            (r"\barmadura\b", "armadura (ARM)"),
            (r"\bresistencia mágica\b", "resistencia mágica (RM)"),
            (r"\bInnate:", "Pasiva:"),
            (r"\bActive:", "Activa:"),
            (r"\bPassive:", "Pasiva:")
        ]
        result = translated
        for pat, rep in replacements:
            result = re.sub(pat, rep, result, flags=re.I)
        return result
    except Exception:
        return text

def normalize_id(slug: str) -> str:
    clean = slug.lower().strip()
    if clean in ("wukong", "monkey-king", "monkeyking"):
        return "monkeyking"
    if "nunu" in clean:
        return "nunu"
    return re.sub(r"[^a-z0-9]", "", clean)

def load_champions_list() -> dict[str, str]:
    champs = {}
    for filename in ("videos_wr.json", "champions.json"):
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    items = data.values() if isinstance(data, dict) else data
                    for item in items:
                        if isinstance(item, dict):
                            raw_id = item.get("id") or item.get("slug") or item.get("name", "")
                            cid = normalize_id(raw_id)
                            if not cid:
                                continue
                            if cid in WIKI_NAME_OVERRIDES:
                                wiki_name = WIKI_NAME_OVERRIDES[cid]
                            else:
                                slug = item.get("slug") or cid
                                wiki_name = " ".join(w.capitalize() for w in slug.replace("-", " ").split())
                            champs[cid] = wiki_name
                if champs:
                    return champs
            except Exception as e:
                print(f"Aviso leyendo {filename}: {e}")
    return champs

def parse_abilities_from_html(html_text: str) -> list[dict]:
    soup = BeautifulSoup(html_text, "html.parser")
    abilities = []
    slots = ["P", "Q", "W", "E", "R"]

    all_skills = soup.find_all("div", class_=re.compile(r"\bskill\b"))
    skill_blocks = [b for b in all_skills if not b.find_parent("div", class_=re.compile(r"\bskill\b"))]

    for idx, block in enumerate(skill_blocks[:5]):
        slot = slots[idx] if idx < len(slots) else str(idx)

        # 1. Ícono principal 64px de la habilidad
        icon_url = ""
        for img in block.find_all("img"):
            src = img.get("src", "")
            width_attr = str(img.get("width", ""))
            if "64px-" in src or width_attr == "64":
                icon_url = src if src.startswith("http") else f"{WIKI_BASE}{src}"
                break
        if not icon_url:
            for img in block.find_all("img"):
                src = img.get("src", "")
                if "_WR.png" in src and not any(sz in src for sz in ("20px-", "15px-", "16px-")):
                    icon_url = src if src.startswith("http") else f"{WIKI_BASE}{src}"
                    break

        # Trabajamos sobre una copia limpia del bloque para extraer textos sin ensuciar
        block_copy = BeautifulSoup(str(block), "html.parser")

        # Eliminar tablas/cajas técnicas inferiores ("Info", "NOTICE TO API USERS", "Tips & Tricks")
        for trash in block_copy.find_all(["div", "table"], class_=re.compile(r"skill_info|ability-info|navbox|tabber|mw-collapsible")):
            trash.decompose()

        # 2. Extraer el nombre de la habilidad desde el encabezado
        ability_name_en = ""
        header_el = block_copy.find(["div", "span"], class_=re.compile(r"skill_header"))
        if header_el:
            # El nombre suele estar en el primer span/div o antes de COOLDOWN / CAST TIME / RANGE
            raw_h = header_el.get_text(" | ", strip=True)
            parts = [p.strip() for p in raw_h.split("|") if p.strip() and p.strip() != "✎"]
            if parts:
                ability_name_en = re.split(r"COOLDOWN:|STATIC COOLDOWN:|COST:|RANGE:|CAST TIME:", parts[0])[0].strip()
            header_el.decompose() # Quitamos la cabecera para que no se repita en la descripción

        # 3. Enfriamiento y escalado desde el texto original del bloque
        full_raw = re.sub(r"\s+", " ", block.get_text(" ", strip=True))
        cd_match = re.search(r"(?:STATIC )?COOLDOWN:\s*([0-9]+(?:\s*/\s*[0-9]+|\s*–\s*[0-9]+)?(?:\s*\([^)]+\))?)", full_raw)
        cooldown = cd_match.group(1).strip() if cd_match else ""

        scalings = re.findall(r"\(\+\s*[^)]*(?:AD|AP|HP|ARM|MR|bonus health|maximum health)[^)]*\)", full_raw, re.I)
        scaling_str = " • ".join(dict.fromkeys(s.strip() for s in scalings[:2]))

        # 4. Extraer descripción limpia del cuerpo restante del bloque
        raw_body = block_copy.get_text("\n", strip=True)
        # Cortar si llega a secciones técnicas de la Wiki
        raw_body = re.split(r"\b(?:Info|Targeting input|NOTICE TO API USERS|Tips & Tricks)\b", raw_body)[0]

        clean_lines = []
        for line in raw_body.split("\n"):
            line = re.sub(r"\s+", " ", line).strip()
            line = re.sub(r"\s+([,.])", r"\1", line)
            line = re.sub(r"(\d)\.\s+(\d)", r"\1.\2", line)
            if (
                len(line) > 3
                and line != "✎"
                and line != ability_name_en
                and not line.startswith(("COOLDOWN:", "STATIC COOLDOWN:", "CAST TIME:", "RANGE:", "WIDTH:", "SPEED:", "EFFECT RADIUS:", "COST:"))
            ):
                # Evitar repetir el nombre si quedó suelto arriba
                if not ability_name_en and len(line) < 40 and not line.endswith("."):
                    ability_name_en = line
                    continue
                clean_lines.append(line)

        # Unir fragmentos sueltos provocados por iconos inline (ej. "deals" + "50 bonus range")
        desc_en = " ".join(clean_lines)
        desc_en = re.sub(r"\s+([,.:;)])", r"\1", desc_en)
        desc_en = re.sub(r"(\()\s+", r"\1", desc_en)

        name_es = translate_to_es(ability_name_en) if ability_name_en else f"Habilidad {slot}"
        desc_es = translate_to_es(desc_en)

        if cooldown:
            desc_es = f"Enfriamiento: {cooldown}s\n{desc_es}".strip()

        abilities.append({
            "slot": slot,
            "key": slot,
            "name": name_es,
            "iconUrl": icon_url,
            "iconFile": icon_url.split("/")[-1] if icon_url else "",
            "cooldown": cooldown,
            "scaling": scaling_str,
            "description": desc_es
        })

    return abilities


def run_abilities_scraper():
    champs = load_champions_list()
    if not champs:
        return

    abilities_db = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        page = context.new_page()

        for cid in sorted(champs.keys()):
            wiki_name = champs[cid]
            url = f"{WIKI_BASE}/en-us/WR:{wiki_name.replace(' ', '_')}"
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1200)
                abilities = parse_abilities_from_html(page.content())
                if abilities:
                    abilities_db[cid] = {
                        "id": cid,
                        "name": wiki_name,
                        "abilities": abilities
                    }
                    print(f"[OK] {wiki_name} ({cid}) -> {len(abilities)} habilidades traducidas")
            except Exception as e:
                print(f"[Error] {wiki_name} ({cid}): {e}")

        browser.close()

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)
    print(f"Finalizado: {len(abilities_db)} campeones guardados.")

if __name__ == "__main__":
    run_abilities_scraper()
