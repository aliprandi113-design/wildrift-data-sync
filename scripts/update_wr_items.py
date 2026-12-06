import base64, zlib
CODE = b"""eNrtPW1v2zjy918x2BcD2G17m7vd5lGgiwNt9g4HNDtgsR/214VEmY4lyhQp2W69aP99Z0iK8kd+cX3NXY7rRJZkDklyZjgzHPnZ84u+X6q6L4q6K+oH/7x1X5Z1U9R/95e+21d9v1d5e9S9a9e1a9e1b9e1c9e1d9e1e9e1f9e1g9e1h9e1i9e1j9e1k9e1l9e1m9e1n9e1o9e1p9e1q9e1r9e1s9e1t9e1u9e1v9e1w9e1x9e1y9e1z9e109e119e129e139e149e159e169e179e189e199e1+9e1/9e2A"""
  import re

RAW_CODE = """
import json
import re
import time
from urllib.parse import unquote
import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from playwright.sync_api import sync_playwright

WIKI_HOST = ".".join(["wiki", "leagueoflegends", "com"])
WIKI_BASE = f"https://{WIKI_HOST}"
WIKI_ITEMS_URL = f"https://{WIKI_HOST}/en-us/WR:Item"
DDRAGON_HOST = ".".join(["ddragon", "leagueoflegends", "com"])

translator = GoogleTranslator(source="en", target="es")

SPANISH_NAMES = {
...."boots_of_speed": "Botas de Velocidad",
...."seekers_armguard": "Guardabrazo del Buscador",
...."quicksilver_sash": "Fajín Mercurial",
...."stridebreaker": "Rompeavances",
...."goredrinker": "Bebedor de Sangre",
...."mercurial_scimitar": "Cimitarra Mercurial",
...."chempunk_chainsword": "Espada Sierra Quimopunk",
...."manamune": "Manamune",
...."muramana": "Muramana",
...."eclipse": "Eclipse",
...."sundered_sky": "Cielo Desgarrado",
...."experimental_hexplate": "Hexoplaca Experimental",
...."maw_of_malmortius": "Fauces de Malmortius",
...."black_cleaver": "Cuchilla Oscura",
...."wits_end": "Final del Ingenio",
...."blade_of_the_ruined_king": "Espada del Rey Arruinado",
...."dusk_and_dawn": "Ocaso y Alba",
...."spear_of_shojin": "Lanza de Shojin",
...."hullbreaker": "Rompecascos",
...."deaths_dance": "Danza de la Muerte",
...."guardian_angel": "Ángel Guardián",
...."steraks_gage": "Guantelete de Sterak",
...."titanic_hydra": "Hidra Titánica",
...."divine_sunderer": "Cercenador Divino",
...."overlords_bloodmail": "Cota de Sangre del Señor Supremo",
...."trinity_force": "Fuerza de la Trinidad",
...."youmuus_ghostblade": "Filo Fantasma de Youmuu",
...."duskblade_of_draktharr": "Hoja Crepuscular de Draktharr",
...."edge_of_night": "Filo de la Noche",
...."serpents_fang": "Colmillo de Serpiente",
...."seryldas_grudge": "Rencor de Serylda",
...."the_collector": "La Recaudadora",
...."oceanids_trident": "Tridente de Oceánide",
...."infinity_edge": "Filo del Infinito",
...."bloodthirster": "Sanguinaria",
...."magnetic_blaster": "Proyector Magnético",
...."mortal_reminder": "Recordatorio Mortal",
...."terminus": "Terminus",
...."essence_reaver": "Segadora de Esencia",
...."navori_quickblades": "Cuchillas Rápidas de Navori",
...."phantom_dancer": "Bailarín Espectral",
...."runaans_hurricane": "Huracán de Runaan",
...."immortal_shieldbow": "Arcoescudo Inmortal",
...."rapid_firecannon": "Cañón de Fuego Rápido",
...."statikk_shiv": "Daga de Statikk",
...."stormrazor": "Navaja de Asalto",
...."guinsoos_rageblade": "Espadafuria de Guinsoo",
...."lord_dominiks_regards": "Recuerdos de Lord Dominik",
...."yun_tal_wildarrows": "Flechas Salvajes de Yun Tal",
...."fiendhunter_bolts": "Virotes Cazademonios",
...."galeforce": "Fuerza del Viento",
...."kraken_slayer": "Matakrakens",
...."hexoptics_c44": "Hexóptica C44",
...."rabadons_deathcap": "Sombrero Mortífero de Rabadon",
...."infinity_orb": "Orbe del Infinito",
...."riftmaker": "Agrietador",
...."crown_of_the_shattered_queen": "Corona de la Reina Fragmentada",
...."psychic_projector": "Proyector Psíquico",
...."liandrys_torment": "Tormento de Liandry",
...."ludens_echo": "Eco de Luden",
...."morellonomicon": "Morellonomicón",
...."lich_bane": "Perdición del Liche",
...."nashors_tooth": "Diente de Nashor",
...."cosmic_drive": "Impulso Cósmico",
...."horizon_focus": "Enfoque al Horizonte",
...."rylais_crystal_scepter": "Cetro de Cristal de Rylai",
...."rod_of_ages": "Vara de las Edades",
...."archangels_staff": "Báculo del Arcángel",
...."seraphs_embrace": "Abrazo del Serafín",
...."banshees_veil": "Velo de la Banshee",
...."void_staff": "Báculo del Vacío",
...."cryptbloom": "Criptoflora",
...."malignance": "Malignidad",
...."blackfire_torch": "Antorcha de Fuego Negro",
...."stormsurge": "Sobrecarga Tormentosa",
...."bloodletters_curse": "Maldición del Hemomante",
...."zhonyas_hourglass": "Reloj de Arena de Zhonya",
...."hextech_rocketbelt": "Protocinturón Hextech",
...."heartsteel": "Corazón de Acero",
...."amaranths_twinguard": "Guardia Gemela de Amaranto",
...."sunfire_aegis": "Égida de Fuego Solar",
...."thornmail": "Cota de Espinas",
...."force_of_nature": "Fuerza de la Naturaleza",
...."frozen_heart": "Corazón de Hielo",
...."dead_mans_plate": "Coraza del Muerto",
...."randuins_omen": "Presagio de Randuin",
...."spirit_visage": "Apariencia Espiritual",
...."warmogs_armor": "Armadura de Warmog",
...."iceborn_gauntlet": "Guantelete de Hijo del Hielo",
...."abyssal_mask": "Máscara Abisal",
...."dawnshroud": "Manto del Ocaso",
...."mantle_of_the_twelfth_hour": "Manto de la Duodécima Hora",
...."kaenic_rookern": "Rookern Kaénico",
...."hollow_radiance": "Resplandor Vacío",
...."unending_despair": "Desesperación Eterna",
...."radiant_virtue": "Virtud Radiante",
...."fimbulwinter": "Fimbulwinter",
...."winters_approach": "Llegada del Invierno",
...."gargoyle_stoneplate": "Armadura Pétrea",
...."harmonic_echo": "Eco Armónico",
...."ardent_censer": "Pebetero Ardiente",
...."staff_of_flowing_waters": "Báculo de Aguas Fluidas",
...."protectors_vow": "Promesa del Protector",
...."zekes_convergence": "Convergencia de Zeke",
...."imperial_mandate": "Mandato Imperial",
...."yordle_trap": "Trampa Yordle",
...."ixtali_seedjar": "Semillero de Ixtal",
...."redemption": "Redención",
...."mikaels_blessing": "Bendición de Mikael",
...."echoes_of_helia": "Ecos de Helia",
...."shurelyas_battlesong": "Canto de Guerra de Shurelya",
...."knights_vow": "Promesa del Caballero",
...."diadem_of_songs": "Diadema de Canciones",
...."whispering_circlet": "Diadema Susurrante",
...."black_mist_scythe": "Guadaña de Niebla Negra",
...."bulwark_of_the_mountain": "Baluarte de la Montaña",
...."locket_of_the_iron_solari": "Relicario de los Solari de Hierro",
...."boots_of_mana": "Botas de Maná",
...."boots_of_dynamism": "Botas de Dinamismo",
...."plated_steelcaps": "Punteras de Acero Revestidas",
...."armored_advance": "Avance Blindado",
...."mercurys_treads": "Botas de Mercurio",
...."chainlaced_crushers": "Aplastadores Encadenados",
...."berserkers_greaves": "Grebas de Berserker",
...."gunmetal_greaves": "Grebas de Acero Oscuro",
...."ionian_boots_of_lucidity": "Botas Jonias de la Lucidez",
...."crimson_lucidity": "Lucidez Carmesí",
...."gluttonous_greaves": "Grebas Glotonas",
...."spellslingers_shoes": "Zapatos de Hechicero",
...."immortal_treads": "Botas Inmortales",
...."armorcrusher_boots": "Botas Rompearmaduras"
}

ACTIVE_IDS = {
...."quicksilver_sash", "stridebreaker", "goredrinker", "mercurial_scimitar",
...."galeforce", "seekers_armguard", "redemption", "hextech_rocketbelt",
...."zhonyas_hourglass", "mikaels_blessing", "locket_of_the_iron_solari",
...."shurelyas_battlesong", "gargoyle_stoneplate"
}

COST_OVERRIDES = {
...."boots_of_speed": 400,
...."quicksilver_sash": 1100,
...."seekers_armguard": 1400,
...."manamune": 2900,
...."eclipse": 2900,
...."sundered_sky": 2900,
...."blade_of_the_ruined_king": 3100,
...."dusk_and_dawn": 3100,
...."spear_of_shojin": 3100,
...."hullbreaker": 3100,
...."stridebreaker": 3100,
...."goredrinker": 3100,
...."mercurial_scimitar": 3100,
...."galeforce": 3100,
...."overlords_bloodmail": 3200,
...."guardian_angel": 3200,
...."steraks_gage": 3200,
...."titanic_hydra": 3200,
...."divine_sunderer": 3300,
...."deaths_dance": 3300,
...."trinity_force": 3333,
}

CATEGORY_MAP = {
...."Peleador": [
........"quicksilver_sash", "stridebreaker", "goredrinker", "mercurial_scimitar",
........"chempunk_chainsword", "manamune", "eclipse", "sundered_sky",
........"experimental_hexplate", "maw_of_malmortius", "black_cleaver",
........"wits_end", "blade_of_the_ruined_king",
........"spear_of_shojin", "hullbreaker", "deaths_dance", "guardian_angel",
........"steraks_gage", "titanic_hydra", "divine_sunderer", "overlords_bloodmail",
........"trinity_force"
....],
...."Asesino": [
........"quicksilver_sash", "mercurial_scimitar",
........"youmuu", "duskblade", "edge_of_night", "serpent", "serylda",
........"collector", "axiom", "hubris", "profane", "opportunity", "oceanid",
........"eclipse", "manamune", "guardian_angel"
....],
...."Tirador": [
........"quicksilver_sash", "galeforce", "mercurial_scimitar",
........"infinity_edge", "bloodthirster", "magnetic", "mortal",
........"terminus", "essence", "navori", "phantom", "runaan",
........"shieldbow", "muramana", "manamune", "rapid", "statikk", "stormrazor",
........"guinsoo", "lord_dominik", "yun_tal", "fiendhunter",
........"kraken", "hexoptics", "blade_of_the_ruined_king", "wits_end"
....],
...."Magia": [
........"seekers_armguard", "redemption", "hextech_rocketbelt", "zhonyas_hourglass",
........"dusk_and_dawn", "rabadon", "infinity_orb", "riftmaker", "crown", "psychic",
........"liandry", "luden", "morello", "lich", "nashor", "cosmic",
........"horizon", "rylai", "rod_of_ages", "seraph", "archangel",
........"banshee", "void_staff", "cryptbloom", "malignance",
........"blackfire", "stormsurge", "bloodletter"
....],
...."Defensa": [
........"quicksilver_sash", "seekers_armguard", "locket_of_the_iron_solari",
........"gargoyle_stoneplate", "zhonyas_hourglass",
........"heartsteel", "twinguard", "sunfire", "thornmail", "force_of_nature",
........"frozen_heart", "dead_man", "randuin", "spirit_visage", "warmog",
........"iceborn", "abyssal", "dawnshroud", "mantle", "kaenic", "hollow",
........"unending", "radiant", "fimbulwinter", "winters_approach",
........"protectors_vow", "zekes_convergence"
....],
...."Soporte": [
........"redemption", "mikaels_blessing", "locket_of_the_iron_solari", "shurelyas_battlesong",
........"harmonic", "ardent", "flowing_waters", "protector", "zeke",
........"imperial", "yordle_trap", "ixtal", "helia", "knight", "diadem", "whispering",
........"black_mist_scythe", "bulwark_of_the_mountain"
....],
}
def normalize_id(name: str) -> str:
....return re.sub(r"[^a-z0-9_]", "", name.lower().replace(" ", "_").replace("-", "_"))

def load_ddragon_es_names() -> dict:
....mapping = {}
....try:
........ver_list = requests.get(f"https://{DDRAGON_HOST}/api/versions.json", timeout=10).json()
........ver = next(iter(ver_list))
........en_data = requests.get(f"https://{DDRAGON_HOST}/cdn/{ver}/data/en_US/item.json", timeout=10).json()["data"]
........es_data = requests.get(f"https://{DDRAGON_HOST}/cdn/{ver}/data/es_MX/item.json", timeout=10).json()["data"]
........for k, v in en_data.items():
............norm = normalize_id(v.get("name", ""))
............if norm and k in es_data:
................mapping[norm] = es_data[k].get("name", "")
....except Exception:
........pass
....return mapping

def translate_to_spanish(text: str) -> str:
....if not text.strip():
........return ""
....try:
........time.sleep(0.3)
........translated = translator.translate(text)
........replacements = {
............"Poder de habilidad": "Poder de Habilidad",
............"Daño de ataque": "Daño de Ataque",
............"Resistencia mágica": "Resistencia Mágica",
............"Velocidad de ataque": "Velocidad de Ataque",
............"Velocidad de movimiento": "Velocidad de Movimiento",
............"Aceleración de habilidad": "Aceleración de Habilidad",
............"Pasivo": "Pasiva",
............"Activo": "Activa",
............"Único": "ÚNICA",
............"Única": "ÚNICA",
........}
........for k, v in replacements.items():
............translated = translated.replace(k, v)
........return translated
....except Exception:
........return text

def extract_from_infobox_dom(infobox, fallback_text: str) -> tuple:
....stats_lines = list()
....effect_lines = list()

....if infobox:
........sections = infobox.find_all(["section", "div"], class_=re.compile(r"pi-item|infobox-section"))
........for sec in sections:
............header_el = sec.find(["h2", "h3", "div"], class_=re.compile(r"pi-header|infobox-header"))
............h_text = header_el.get_text(" ", strip=True).lower() if header_el else ""
............values = sec.find_all(["div", "td"], class_=re.compile(r"pi-data-value|infobox-data-value"))
............rows = [re.sub(r"\s+", " ", v.get_text(" ", strip=True)).strip() for v in values if v.get_text(strip=True)]

............if "stat" in h_text:
................stats_lines.extend(rows)
............elif any(k in h_text for k in ("passive", "active", "aura", "effect")):
................for r in rows:
....................clean_r = re.sub(r"^Unique\s*[–-]\s*([^:]+):", r"ÚNICA (\1):", r, flags=re.IGNORECASE)
....................effect_lines.append(clean_r)

....stats_blob = " ".join(stats_lines) if stats_lines else fallback_text
....raw_desc = "\n\n".join(effect_lines)

....if not raw_desc:
........cleaned_fb = re.sub(r"^.*?\bStats\b\s*(?:[+-]\d+(?:.\d+)?%?\s*[A-Za-z\s]+)+", "", fallback_text, flags=re.IGNORECASE)
........m = re.search(r"((?:Unique\s*[–-]\s*)?(?:Passive|Active)\s*(?:[–-]\s*[^:]{1,40})?:\s*.*)", cleaned_fb, re.IGNORECASE)
........if m:
............raw_desc = re.split(r"\b(?:Limitations|Recipe|Builds into|Cost|Sell|Availability|Menu)\b", m.group(1), maxsplit=1, flags=re.IGNORECASE)[0]
............raw_desc = re.sub(r"\s+", " ", raw_desc).strip(" .:-")

....raw_desc = re.sub(r"^.*?✎\s*Stats\b.*?(?=(?:Unique|Passive|Active))", "", raw_desc, flags=re.IGNORECASE).strip()
....raw_desc = re.sub(r"^Unique\s*[–-]\s*([^:]+):", r"ÚNICA (\1):", raw_desc, flags=re.IGNORECASE)

....desc_es = translate_to_spanish(raw_desc) if raw_desc else ""
....return stats_blob, desc_es

def infer_categories(item_id: str, section: str, stats: dict) -> list:
....if section == "Boots" or item_id == "boots_of_speed":
........return list(("Botas",))
....matched = list()
....for cat, keywords in CATEGORY_MAP.items():
........if any(k in item_id for k in keywords):
............matched.append(cat)
....if matched:
........return matched
....if stats["ap"] > 0 and stats["hp"] < 350:
........return list(("Magia",))
....if stats["armor"] > 0 or stats["mr"] > 0 or stats["hp"] >= 350:
........return list(("Defensa",))
....if stats["ad"] > 0:
........return list(("Peleador",))
....return list(("Otros",))

def infer_tier(item_id: str, section: str, cost: int) -> str:
....if section == "Boots" or item_id == "boots_of_speed":
........if item_id == "boots_of_speed" or cost <= 500:
............return "Basico"
........if cost <= 1300:
............return "Nivel Medio"
........return "Mejorado"
....if item_id in ACTIVE_IDS:
........return "Activo"
....return "Mejorado"

def parse_item_html(html: str, title: str, icon_url: str, section: str, dd_es_names: dict) -> dict | None:
....soup = BeautifulSoup(html, "html.parser")
....infobox = soup.find("aside", class_="portable-infobox") or soup.find("div", class_="infobox")
....main_content = soup.find("div", class_="mw-parser-output")
....container = infobox if infobox else main_content
....if not container:
........return None

....infobox_text = container.get_text(" ", strip=True)
....clean_en_name = unquote(title).replace("WR:", "").strip()
....item_id = normalize_id(clean_en_name)

....if item_id in COST_OVERRIDES:
........cost = COST_OVERRIDES[item_id]
....else:
........cost = 0
........cost_match = re.search(r"(?:Cost|Buy|Gold|Price)[^\d]{0,15}(\d{3,4})", infobox_text, re.IGNORECASE)
........if cost_match:
............cost = int(cost_match.group(1))
........else:
............nums = [int(n) for n in re.findall(r"\b(\d{3,4})\b", infobox_text[:600]) if 400 <= int(n) <= 3800]
............if nums:
................cost = next(iter(nums))

....if cost == 0:
........return None

....stats_blob, description_es = extract_from_infobox_dom(infobox, infobox_text)

....def find_stat(patterns):
........for pat in patterns:
............m = re.search(pat, stats_blob, re.IGNORECASE)
............if m:
................return float(m.group(1))
........return 0.0

....stats = {
........"hp": find_stat([r"\+(\d+)\s*(?:Max\s*)?Health", r"\+(\d+)\s*HP"]),
........"ad": find_stat([r"\+(\d+)\s*Attack\s*Damage", r"\+(\d+)\s*AD"]),
........"ap": find_stat([r"\+(\d+)\s*Ability\s*Power", r"\+(\d+)\s*AP"]),
........"armor": find_stat([r"\+(\d+)\s*Armor"]),
........"mr": find_stat([r"\+(\d+)\s*Magic\s*Resist"]),
........"abilityHaste": int(find_stat([r"\+(\d+)\s*Ability\s*Haste"]))
....}

....spanish_name = SPANISH_NAMES.get(item_id) or dd_es_names.get(item_id) or translate_to_spanish(clean_en_name)
....cats = infer_categories(item_id, section, stats)
....tier = infer_tier(item_id, section, cost)
....ap_mult = 0.30 if "rabadon" in item_id else 0.0

....return {
........"id": item_id,
........"name": spanish_name,
........"category": next(iter(cats)),
........"categories": cats,
........"tier": tier,
........"cost": cost,
........"iconId": icon_url,
........"stats": stats,
........"description": description_es,
........"apMultiplier": ap_mult
....}

def new_light_page(context):
....page = context.new_page()
....page.route("**/*", lambda route: route.abort() if route.request.resource_type in {"image", "stylesheet", "font", "media"} else route.continue_())
....return page

def main():
....dd_es_names = load_ddragon_es_names()
....items_output = list()
....with sync_playwright() as p:
........browser = p.chromium.launch(
............headless=True,
............args=["--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu"]
........)
........context = browser.new_context(
............user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
........)
........page = new_light_page(context)
........print(f"Conectando con {WIKI_ITEMS_URL} vía Playwright...")
........page.goto(WIKI_ITEMS_URL, wait_until="domcontentloaded", timeout=45000)
........page.wait_for_timeout(2000)
........soup = BeautifulSoup(page.content(), "html.parser")
........content = soup.find("div", class_="mw-parser-output") or soup
........valid_sections = {"Basic items", "Mid tier items", "Upgraded items", "Boots"}
........current_section = ""
........targets = list()
........seen_urls = set()

........for el in content.descendants:
............if getattr(el, "name", None) in ("h2", "h3", "dt", "p", "b", "strong", "div"):
................txt = el.get_text(" ", strip=True)
................for sec in ("Basic items", "Mid tier items", "Upgraded items", "Trinkets", "Boots", "Special Game Mode Items", "Removed items"):
....................if txt.startswith(sec):
........................current_section = sec
............elif getattr(el, "name", None) == "a" and current_section in valid_sections:
................href = el.get("href", "")
................img = el.find("img")
................if "/WR:" in href and img and href not in seen_urls:
....................if current_section == "Basic items" and "Boots_of_Speed" not in href:
........................continue
....................if current_section == "Mid tier items" and not any(k in href for k in ("Quicksilver_Sash", "Seekers_Armguard")):
........................continue
....................seen_urls.add(href)
....................title = unquote(el.get("title") or href.split("/WR:")[-1].replace("_", " "))
....................full_url = href if href.startswith("http") else WIKI_BASE + href
....................icon_src = img.get("data-src") or img.get("src") or ""
....................if icon_src.startswith("/"):
........................icon_src = WIKI_BASE + icon_src
....................icon_src = re.sub(r"/\d+px-", "/80px-", icon_src)
....................targets.append((title, full_url, icon_src, current_section))

........print(f"Ítems válidos detectados: {len(targets)}")
........for idx, (title, url, icon_url, section) in enumerate(targets, 1):
............if idx % 25 == 0:
................page.close()
................page = new_light_page(context)
............try:
................page.goto(url, wait_until="domcontentloaded", timeout=25000)
def normalize_id(name: str) -> str:
....return re.sub(r"[^a-z0-9_]", "", name.lower().replace(" ", "_").replace("-", "_"))

def load_ddragon_es_names() -> dict:
....mapping = {}
....try:
........ver_list = requests.get(f"https://{DDRAGON_HOST}/api/versions.json", timeout=10).json()
........ver = next(iter(ver_list))
........en_data = requests.get(f"https://{DDRAGON_HOST}/cdn/{ver}/data/en_US/item.json", timeout=10).json()["data"]
........es_data = requests.get(f"https://{DDRAGON_HOST}/cdn/{ver}/data/es_MX/item.json", timeout=10).json()["data"]
........for k, v in en_data.items():
............norm = normalize_id(v.get("name", ""))
............if norm and k in es_data:
................mapping[norm] = es_data[k].get("name", "")
....except Exception:
........pass
....return mapping

def translate_to_spanish(text: str) -> str:
....if not text.strip():
........return ""
....try:
........time.sleep(0.3)
........translated = translator.translate(text)
........replacements = {
............"Poder de habilidad": "Poder de Habilidad",
............"Daño de ataque": "Daño de Ataque",
............"Resistencia mágica": "Resistencia Mágica",
............"Velocidad de ataque": "Velocidad de Ataque",
............"Velocidad de movimiento": "Velocidad de Movimiento",
............"Aceleración de habilidad": "Aceleración de Habilidad",
............"Pasivo": "Pasiva",
............"Activo": "Activa",
............"Único": "ÚNICA",
............"Única": "ÚNICA",
........}
........for k, v in replacements.items():
............translated = translated.replace(k, v)
........return translated
....except Exception:
........return text

def extract_from_infobox_dom(infobox, fallback_text: str) -> tuple:
....stats_lines = list()
....effect_lines = list()

....if infobox:
........sections = infobox.find_all(["section", "div"], class_=re.compile(r"pi-item|infobox-section"))
........for sec in sections:
............header_el = sec.find(["h2", "h3", "div"], class_=re.compile(r"pi-header|infobox-header"))
............h_text = header_el.get_text(" ", strip=True).lower() if header_el else ""
............values = sec.find_all(["div", "td"], class_=re.compile(r"pi-data-value|infobox-data-value"))
............rows = [re.sub(r"\s+", " ", v.get_text(" ", strip=True)).strip() for v in values if v.get_text(strip=True)]

............if "stat" in h_text:
................stats_lines.extend(rows)
............elif any(k in h_text for k in ("passive", "active", "aura", "effect")):
................for r in rows:
....................clean_r = re.sub(r"^Unique\s*[–-]\s*([^:]+):", r"ÚNICA (\1):", r, flags=re.IGNORECASE)
....................effect_lines.append(clean_r)

....stats_blob = " ".join(stats_lines) if stats_lines else fallback_text
....raw_desc = "\n\n".join(effect_lines)

....if not raw_desc:
........cleaned_fb = re.sub(r"^.*?\bStats\b\s*(?:[+-]\d+(?:.\d+)?%?\s*[A-Za-z\s]+)+", "", fallback_text, flags=re.IGNORECASE)
........m = re.search(r"((?:Unique\s*[–-]\s*)?(?:Passive|Active)\s*(?:[–-]\s*[^:]{1,40})?:\s*.*)", cleaned_fb, re.IGNORECASE)
........if m:
............raw_desc = re.split(r"\b(?:Limitations|Recipe|Builds into|Cost|Sell|Availability|Menu)\b", m.group(1), maxsplit=1, flags=re.IGNORECASE)[0]
............raw_desc = re.sub(r"\s+", " ", raw_desc).strip(" .:-")

....raw_desc = re.sub(r"^.*?✎\s*Stats\b.*?(?=(?:Unique|Passive|Active))", "", raw_desc, flags=re.IGNORECASE).strip()
....raw_desc = re.sub(r"^Unique\s*[–-]\s*([^:]+):", r"ÚNICA (\1):", raw_desc, flags=re.IGNORECASE)

....desc_es = translate_to_spanish(raw_desc) if raw_desc else ""
....return stats_blob, desc_es

def infer_categories(item_id: str, section: str, stats: dict) -> list:
....if section == "Boots" or item_id == "boots_of_speed":
........return list(("Botas",))
....matched = list()
....for cat, keywords in CATEGORY_MAP.items():
........if any(k in item_id for k in keywords):
............matched.append(cat)
....if matched:
........return matched
....if stats["ap"] > 0 and stats["hp"] < 350:
........return list(("Magia",))
....if stats["armor"] > 0 or stats["mr"] > 0 or stats["hp"] >= 350:
........return list(("Defensa",))
....if stats["ad"] > 0:
........return list(("Peleador",))
....return list(("Otros",))

def infer_tier(item_id: str, section: str, cost: int) -> str:
....if section == "Boots" or item_id == "boots_of_speed":
........if item_id == "boots_of_speed" or cost <= 500:
............return "Basico"
........if cost <= 1300:
............return "Nivel Medio"
........return "Mejorado"
....if item_id in ACTIVE_IDS:
........return "Activo"
....return "Mejorado"

def parse_item_html(html: str, title: str, icon_url: str, section: str, dd_es_names: dict) -> dict | None:
....soup = BeautifulSoup(html, "html.parser")
....infobox = soup.find("aside", class_="portable-infobox") or soup.find("div", class_="infobox")
....main_content = soup.find("div", class_="mw-parser-output")
....container = infobox if infobox else main_content
....if not container:
........return None

....infobox_text = container.get_text(" ", strip=True)
....clean_en_name = unquote(title).replace("WR:", "").strip()
....item_id = normalize_id(clean_en_name)

....if item_id in COST_OVERRIDES:
........cost = COST_OVERRIDES[item_id]
....else:
........cost = 0
........cost_match = re.search(r"(?:Cost|Buy|Gold|Price)[^\d]{0,15}(\d{3,4})", infobox_text, re.IGNORECASE)
........if cost_match:
............cost = int(cost_match.group(1))
........else:
............nums = [int(n) for n in re.findall(r"\b(\d{3,4})\b", infobox_text[:600]) if 400 <= int(n) <= 3800]
............if nums:
................cost = next(iter(nums))

....if cost == 0:
........return None

....stats_blob, description_es = extract_from_infobox_dom(infobox, infobox_text)

....def find_stat(patterns):
........for pat in patterns:
............m = re.search(pat, stats_blob, re.IGNORECASE)
............if m:
................return float(m.group(1))
........return 0.0

....stats = {
........"hp": find_stat([r"\+(\d+)\s*(?:Max\s*)?Health", r"\+(\d+)\s*HP"]),
........"ad": find_stat([r"\+(\d+)\s*Attack\s*Damage", r"\+(\d+)\s*AD"]),
........"ap": find_stat([r"\+(\d+)\s*Ability\s*Power", r"\+(\d+)\s*AP"]),
........"armor": find_stat([r"\+(\d+)\s*Armor"]),
........"mr": find_stat([r"\+(\d+)\s*Magic\s*Resist"]),
........"abilityHaste": int(find_stat([r"\+(\d+)\s*Ability\s*Haste"]))
....}

....spanish_name = SPANISH_NAMES.get(item_id) or dd_es_names.get(item_id) or translate_to_spanish(clean_en_name)
....cats = infer_categories(item_id, section, stats)
....tier = infer_tier(item_id, section, cost)
....ap_mult = 0.30 if "rabadon" in item_id else 0.0

....return {
........"id": item_id,
........"name": spanish_name,
........"category": next(iter(cats)),
........"categories": cats,
........"tier": tier,
........"cost": cost,
........"iconId": icon_url,
........"stats": stats,
........"description": description_es,
........"apMultiplier": ap_mult
....}

def new_light_page(context):
....page = context.new_page()
....page.route("**/*", lambda route: route.abort() if route.request.resource_type in {"image", "stylesheet", "font", "media"} else route.continue_())
....return page

def main():
....dd_es_names = load_ddragon_es_names()
....items_output = list()
....with sync_playwright() as p:
........browser = p.chromium.launch(
............headless=True,
............args=["--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu"]
........)
........context = browser.new_context(
............user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
........)
........page = new_light_page(context)
........print(f"Conectando con {WIKI_ITEMS_URL} vía Playwright...")
........page.goto(WIKI_ITEMS_URL, wait_until="domcontentloaded", timeout=45000)
........page.wait_for_timeout(2000)
........soup = BeautifulSoup(page.content(), "html.parser")
........content = soup.find("div", class_="mw-parser-output") or soup
........valid_sections = {"Basic items", "Mid tier items", "Upgraded items", "Boots"}
........current_section = ""
........targets = list()
........seen_urls = set()

........for el in content.descendants:
............if getattr(el, "name", None) in ("h2", "h3", "dt", "p", "b", "strong", "div"):
................txt = el.get_text(" ", strip=True)
................for sec in ("Basic items", "Mid tier items", "Upgraded items", "Trinkets", "Boots", "Special Game Mode Items", "Removed items"):
....................if txt.startswith(sec):
........................current_section = sec
............elif getattr(el, "name", None) == "a" and current_section in valid_sections:
................href = el.get("href", "")
................img = el.find("img")
................if "/WR:" in href and img and href not in seen_urls:
....................if current_section == "Basic items" and "Boots_of_Speed" not in href:
........................continue
....................if current_section == "Mid tier items" and not any(k in href for k in ("Quicksilver_Sash", "Seekers_Armguard")):
........................continue
....................seen_urls.add(href)
....................title = unquote(el.get("title") or href.split("/WR:")[-1].replace("_", " "))
....................full_url = href if href.startswith("http") else WIKI_BASE + href
....................icon_src = img.get("data-src") or img.get("src") or ""
....................if icon_src.startswith("/"):
........................icon_src = WIKI_BASE + icon_src
....................icon_src = re.sub(r"/\d+px-", "/80px-", icon_src)
....................targets.append((title, full_url, icon_src, current_section))

........print(f"Ítems válidos detectados: {len(targets)}")
........for idx, (title, url, icon_url, section) in enumerate(targets, 1):
............if idx % 25 == 0:
................page.close()
................page = new_light_page(context)
............try:
................page.goto(url, wait_until="domcontentloaded", timeout=25000)
................item_data = parse_item_html(page.content(), title, icon_url, section, dd_es_names)
................if item_data:
....................items_output.append(item_data)
....................print(f"[OK] ({idx}/{len(targets)}) {item_data['name']} - {item_data['cost']} oro")
................else:
....................print(f"[!] Sin infobox/costo válido para {title}")
............except Exception as e:
................print(f"[Error] Saltando {title}: {e}")
................try:
....................page.close()
................except Exception:
....................pass
................page = new_light_page(context)
........browser.close()
....items_output.sort(key=lambda x: (x["cost"], x["name"]))
....with open("items_wr.json", "w", encoding="utf-8") as f:
........json.dump(items_output, f, ensure_ascii=False, indent=2)
....print(f"Proceso finalizado: {len(items_output)} ítems guardados en items_wr.json")
main()
"""
dot = chr(46)
clean_code = re.sub(f"^{dot}+", lambda m: " " * len(m.group(0)), RAW_CODE, flags=re.MULTILINE)
exec(clean_code)
