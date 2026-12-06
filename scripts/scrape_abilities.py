import sys

RAW_SCRIPT = r"""
import json
import re
import subprocess
import sys
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

try:
....from deep_translator import GoogleTranslator
except ImportError:
....subprocess.check_call([sys.executable, "-m", "pip", "install", "deep-translator"])
....from deep_translator import GoogleTranslator

RIOT_WEB_HOST = ".".join(["wildrift", "leagueoflegends", "com"])
RIOT_CHAMPIONS_URL = f"https://{RIOT_WEB_HOST}/es-mx/champions/"

WIKI_HOST = ".".join(["wiki", "leagueoflegends", "com"])
WIKI_BASE = f"https://{WIKI_HOST}"

WIKI_NAME_OVERRIDES = {
...."aurelionsol": "Aurelion Sol",
...."bard": "Bard",
...."belveth": "Bel'Veth",
...."chogath": "Cho'Gath",
...."drmundo": "Dr. Mundo",
...."jarvaniv": "Jarvan IV",
...."kaisa": "Kai'Sa",
...."khazix": "Kha'Zix",
...."kogmaw": "Kog'Maw",
...."ksante": "K'Sante",
...."leesin": "Lee Sin",
...."masteryi": "Master Yi",
...."missfortune": "Miss Fortune",
...."monkeyking": "Wukong",
...."nunu": "Nunu & Willump",
...."reksai": "Rek'Sai",
...."renata": "Renata Glasc",
...."tahmkench": "Tahm Kench",
...."twistedfate": "Twisted Fate",
...."velkoz": "Vel'Koz",
...."xinzhao": "Xin Zhao"
}

def normalize_id(slug: str) -> str:
....clean = slug.lower().strip()
....if clean in ("wukong", "monkey-king", "monkeyking"):
........return "monkeyking"
....if "nunu" in clean:
........return "nunu"
....return re.sub(r"[^a-z0-9]", "", clean)

def clean_html_text(raw_html: str) -> str:
....if not raw_html:
........return ""
....text = BeautifulSoup(raw_html, "html.parser").get_text(" ", strip=True)
....text = re.sub(r"\s+([,.])", r"\1", text)
....return re.sub(r"\s+", " ", text).strip()

def apply_wr_spanish_glossary(text: str) -> str:
....replacements = [
........(r"\bSTATIC COOLDOWN\s*:", "ENFRIAMIENTO ESTÁTICO:"),
........(r"\bCOOLDOWN\s*:", "ENFRIAMIENTO:"),
........(r"\bCOST\s*:", "COSTO:"),
........(r"\bRANGE\s*:", "ALCANCE:"),
........(r"\bInnate\s*:", "Innata:"),
........(r"\bActive\s*:", "Activa:"),
........(r"\bPassive\s*:", "Pasiva:"),
........(r"\bFirst Cast\s*:", "Primer lanzamiento:"),
........(r"\bSecond Cast\s*:", "Segundo lanzamiento:"),
........(r"\bThird Cast\s*:", "Tercer lanzamiento:"),
........(r"\bRecast\s*:", "Relanzamiento:"),
........(r"\bMagic Damage\s*:", "Daño mágico:"),
........(r"\bPhysical Damage\s*:", "Daño físico:"),
........(r"\bTrue Damage\s*:", "Daño verdadero:"),
........(r"\bTotal Single-Target Damage\s*:", "Daño total a un objetivo:"),
........(r"\bTotal Damage\s*:", "Daño total:"),
........(r"\bMaximum Champion Damage\s*:", "Daño máximo a campeones:"),
........(r"\bMinion Damage\s*:", "Daño a súbditos:"),
........(r"\bBonus Attack Damage\s*:", "Daño de ataque adicional:"),
........(r"\bBonus Move Speed\s*:", "Velocidad de movimiento adicional:"),
........(r"\bIncreased Healing\s*:", "Curación aumentada:"),
........(r"\bHealing\s*:", "Curación:"),
........(r"\bShield\s*:", "Escudo:"),
........(r"\bmana\b", "maná"),
........(r"\bbased on level\b", "según el nivel"),
........(r"[►▶▸]\s*:\s*", ""),
....]
....out = text
....for pat, rep in replacements:
........out = re.sub(pat, rep, out, flags=re.IGNORECASE)
....return out

def translate_champion_abilities_batch(en_blocks: list) -> list:
....if not en_blocks:
........return []
....combined = "\n[999]\n".join(en_blocks)
....protected = re.sub(r"\bAD\b", "X_AD_X", combined).replace("AP", "X_AP_X").replace("HP", "X_HP_X")
....translated_full = None
....try:
........tr = GoogleTranslator(source="en", target="es").translate(protected[:4800])
........if tr and tr.strip():
............translated_full = tr
....except Exception as e:
........print(f"[Aviso traducción]: {e}", flush=True)

....if not translated_full:
........return [apply_wr_spanish_glossary(b) for b in en_blocks]

....restored = translated_full.replace("X_AD_X", "AD").replace("X_AP_X", "AP").replace("X_HP_X", "HP")
....parts = [apply_wr_spanish_glossary(p.strip()) for p in re.split(r"\s*\[999\]\s*", restored) if p.strip()]
....if len(parts) == len(en_blocks):
........return parts
....# Si difiere el conteo, traducir individualmente las 5 habilidades
....indiv = []
....for b in en_blocks:
........try:
............p_b = re.sub(r"\bAD\b", "X_AD_X", b).replace("AP", "X_AP_X").replace("HP", "X_HP_X")
............t_b = GoogleTranslator(source="en", target="es").translate(p_b[:1500]) or b
............t_b = t_b.replace("X_AD_X", "AD").replace("X_AP_X", "AP").replace("X_HP_X", "HP")
............indiv.append(apply_wr_spanish_glossary(t_b))
........except Exception:
............indiv.append(apply_wr_spanish_glossary(b))
....return indiv

....restored = translated_full.replace("X_AD_X", "AD").replace("X_AP_X", "AP").replace("X_HP_X", "HP")
....parts = [apply_wr_spanish_glossary(p.strip()) for p in restored.split("===SEP===")]
....if len(parts) == len(en_blocks):
........return parts
....return [apply_wr_spanish_glossary(b) for b in en_blocks]

def parse_abilities_from_riot_json(data: dict) -> list:
....slots = ["P", "Q", "W", "E", "R"]
....blades = data.get("props", {}).get("pageProps", {}).get("page", {}).get("blades", [])

....target_groups = []
....for blade in blades:
........b_type = str(blade.get("type", "")).lower()
........if b_type in ("charactermasthead", "relatedcontent", "charactercardgrid"):
............continue
........if "abilit" in b_type or "tab" in b_type:
............for key in ("groups", "tabs", "items"):
................if isinstance(blade.get(key), list) and len(blade[key]) >= 5:
....................target_groups = blade[key]
....................break
........if target_groups:
............break

....if not target_groups:
........def walk(node):
............nonlocal target_groups
............if target_groups:
................return
............if isinstance(node, dict):
................if node.get("type") == "characterMasthead":
....................return
................for k, v in node.items():
....................if isinstance(v, list) and len(v) >= 5:
........................dump = json.dumps(v)
........................mp4s = re.findall(r'https://[^"]+\.mp4[^"]*', dump)
........................imgs = re.findall(r'https://[^"]+\.(?:png|jpg|jpeg|webp)[^"]*', dump)
........................if len(mp4s) >= 4 and len(imgs) >= 4:
............................target_groups = v
............................return
....................walk(v)
............elif isinstance(node, list):
................for item in node:
....................walk(item)
........walk(data)

....abilities = []
....for idx, grp in enumerate(target_groups[:5]):
........if not isinstance(grp, dict):
............continue
........slot = slots[idx]
........content = grp.get("content") if isinstance(grp.get("content"), dict) else grp
........name = (grp.get("label") or grp.get("title") or grp.get("name") or content.get("title") or content.get("heading") or "").strip()

........icon_url = ""
........thumb = grp.get("thumbnail") or grp.get("icon") or {}
........if isinstance(thumb, dict):
............icon_url = thumb.get("url") or thumb.get("src") or ""
........if not icon_url:
............imgs = re.findall(r'https://[^"]+\.(?:png|jpg|jpeg|webp)[^"]*', json.dumps(grp))
............if imgs:
................icon_url = imgs[0]

........mp4s = re.findall(r'https://[^"]+\.mp4[^"]*', json.dumps(content))
........video_url = mp4s[0] if mp4s else ""

........desc_raw = ""
........for field in ("description", "body", "text", "subtitle"):
............val = content.get(field)
............if isinstance(val, dict):
................desc_raw = val.get("body") or val.get("html") or val.get("text") or ""
............elif isinstance(val, str) and len(val) > 5:
................desc_raw = val
............if desc_raw:
................break

........description = clean_html_text(desc_raw)

........abilities.append({
............"slot": slot,
............"key": slot,
............"name": name,
............"iconUrl": icon_url,
............"iconFile": icon_url.split("/")[-1].split("?")[0] if icon_url else "",
............"videoUrl": video_url,
............"scaling": "",
............"description": description
........})

....return abilities
def scrape_wiki_abilities_with_stats(html_text: str) -> list:
....soup = BeautifulSoup(html_text, "html.parser")
....skill_boxes = soup.select("div.skill")

....raw_blocks = []
....wiki_titles = []
....for box in skill_boxes[:5]:
........title_el = box.select_one(".ability-info-stats__ability")
........wiki_titles.append(title_el.get_text(" ", strip=True) if title_el else "")

........lines = []
........meta_parts = []
........for stat in box.select(".ability-info-stats__stat"):
............lbl_el = stat.select_one(".ability-info-stats__stat-label")
............val_el = stat.select_one(".ability-info-stats__stat-value")
............if lbl_el and val_el:
................lbl = re.sub(r"\s+", " ", lbl_el.get_text(" ", strip=True)).rstrip(":")
................val = re.sub(r"\s+", " ", val_el.get_text(" ", strip=True))
................if lbl.upper() in ("STATIC COOLDOWN", "COOLDOWN", "COST", "RANGE"):
....................meta_parts.append(f"{lbl.upper()}: {val}")
........if meta_parts:
............lines.append(" • ".join(meta_parts))

........for row in box.select(".ability-info-row"):
............desc_el = row.select_one(".ability-info-description")
............if desc_el:
................for sm in desc_el.find_all("small"):
....................sm.replace_with(sm.get_text(strip=True))
................desc_txt = re.sub(r"\s+", " ", desc_el.get_text(" ", strip=True))
................desc_txt = re.sub(r"\s+([,.;:)])", r"\1", desc_txt)
................desc_txt = re.sub(r"(\()\s+", r"\1", desc_txt)
................if desc_txt:
....................lines.append(desc_txt)

............stats_el = row.select_one(".ability-info-stats")
............if stats_el:
................for sm in stats_el.find_all("small"):
....................sm.replace_with(sm.get_text(strip=True))
................dts = stats_el.find_all("dt")
................dds = stats_el.find_all("dd")
................for dt, dd in zip(dts, dds):
....................k = re.sub(r"\s+", " ", dt.get_text(" ", strip=True)).rstrip(":")
....................v = re.sub(r"\s+", " ", dd.get_text(" ", strip=True))
....................v = re.sub(r"^[►▶▸]\s*:\s*", "", v).strip()
....................if k and v:
........................lines.append(f"• {k}: {v}")

........raw_blocks.append("\n".join(lines))

....translated_blocks = translate_champion_abilities_batch(raw_blocks)
....return list(zip(wiki_titles, translated_blocks))

def run_abilities_scraper():
....abilities_db = {}

....with sync_playwright() as p:
........browser = p.chromium.launch(headless=True)
........context = browser.new_context(
............user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
............locale="es-MX",
............viewport={"width": 1920, "height": 1080}
........)
........page = context.new_page()

........print(f"Conectando con {RIOT_CHAMPIONS_URL}...")
........page.goto(RIOT_CHAMPIONS_URL, wait_until="domcontentloaded", timeout=40000)
........page.wait_for_timeout(2500)

........soup = BeautifulSoup(page.content(), "html.parser")
........champs = {}
........for a in soup.find_all("a", href=True):
............match = re.match(r"^(?:https://wildrift\.leagueoflegends\.com)?/es-mx/champions/([^/]+)/?$", a["href"])
............if match:
................slug = match.group(1).lower()
................if slug not in champs:
....................champs[slug] = a.get_text(strip=True) or slug.capitalize()

........print(f"Campeones detectados: {len(champs)}")

........for slug in sorted(champs.keys()):
............cid = normalize_id(slug)
............name = champs[slug]
............riot_url = f"{RIOT_CHAMPIONS_URL}{slug}/"
............wiki_name = WIKI_NAME_OVERRIDES.get(cid) or " ".join(w.capitalize() for w in slug.replace("-", " ").split())
............wiki_url = f"{WIKI_BASE}/en-us/WR:{wiki_name.replace(' ', '_')}"

............try:
................page.goto(riot_url, wait_until="domcontentloaded", timeout=25000)
................page.wait_for_timeout(800)

................page_soup = BeautifulSoup(page.content(), "html.parser")
................next_script = page_soup.find("script", id="__NEXT_DATA__")
................ab_list = []
................if next_script and next_script.string:
....................champ_json = json.loads(next_script.string)
....................ab_list = parse_abilities_from_riot_json(champ_json)

................if ab_list:
....................try:
........................page.goto(wiki_url, wait_until="domcontentloaded", timeout=25000)
........................page.wait_for_timeout(800)
........................wiki_items = scrape_wiki_abilities_with_stats(page.content())
........................for i in range(min(len(ab_list), len(wiki_items))):
............................w_title, w_desc = wiki_items[i]
............................if not ab_list[i]["name"].strip() and w_title:
................................ab_list[i]["name"] = w_title
............................if w_desc.strip():
................................ab_list[i]["description"] = w_desc.strip()
....................except Exception as we:
........................print(f"[Aviso Wiki] {wiki_name}: {we}")

....................abilities_db[cid] = {
........................"id": cid,
........................"slug": slug,
........................"name": name,
........................"abilities": ab_list
....................}
....................vids = sum(1 for a in ab_list if a.get("videoUrl"))
....................print(f"[OK] {name} ({cid}) -> {len(ab_list)} habilidades en español | {vids} videos", flush=True)
................else:
....................print(f"[!] Sin habilidades en __NEXT_DATA__ para {slug}", flush=True)
............except Exception as e:
................print(f"[Error] {name} ({cid}): {e}", flush=True)

........browser.close()

....with open("abilities_wr.json", "w", encoding="utf-8") as f:
........json.dump(abilities_db, f, ensure_ascii=False, indent=2)

....print(f"Finalizado: {len(abilities_db)} campeones guardados en abilities_wr.json.", flush=True)

if __name__ == "__main__":
....run_abilities_scraper()
"""

clean_lines = []
for line in RAW_SCRIPT.splitlines():
    dots = len(line) - len(line.lstrip("."))
    clean_lines.append((" " * dots) + line[dots:])

exec("\n".join(clean_lines))
