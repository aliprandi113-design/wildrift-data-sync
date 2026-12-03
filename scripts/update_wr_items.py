import json
import re
from urllib.parse import unquote
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

WIKI_HOST = ".".join(["wiki", "leagueoflegends", "com"])
WIKI_BASE = f"https://{WIKI_HOST}"
WIKI_ITEMS_URL = f"https://{WIKI_HOST}/en-us/WR:Item"

ACTIVE_IDS = {
    "quicksilver_sash", "stridebreaker", "goredrinker", "mercurial_scimitar",
    "zhonyas_hourglass", "hextech_rocketbelt", "locket_of_the_iron_solari",
    "gargoyle_stoneplate", "redemption", "shurelyas_battlesong"
}

COST_OVERRIDES = {
    "quicksilver_sash": 1100,
    "manamune": 2900,
    "eclipse": 2900,
    "sundered_sky": 2900,
    "blade_of_the_ruined_king": 3100,
    "dusk_and_dawn": 3100,
    "spear_of_shojin": 3100,
    "hullbreaker": 3100,
    "stridebreaker": 3100,
    "goredrinker": 3100,
    "mercurial_scimitar": 3100,
    "overlords_bloodmail": 3200,
    "guardian_angel": 3200,
    "steraks_gage": 3200,
    "titanic_hydra": 3200,
    "divine_sunderer": 3300,
    "deaths_dance": 3300,
    "trinity_force": 3333,
}

CATEGORY_MAP = {
    "Peleador": [
        "quicksilver_sash", "stridebreaker", "goredrinker", "mercurial_scimitar",
        "chempunk_chainsword", "manamune", "eclipse", "sundered_sky",
        "experimental_hexplate", "maw_of_malmortius", "black_cleaver",
        "wits_end", "blade_of_the_ruined_king", "dusk_and_dawn",
        "spear_of_shojin", "hullbreaker", "deaths_dance", "guardian_angel",
        "steraks_gage", "titanic_hydra", "divine_sunderer", "overlords_bloodmail",
        "trinity_force"
    ],
    "Asesino": [
        "youmuu", "duskblade", "edge_of_night", "serpent", "serylda",
        "collector", "axiom", "hubris", "profane", "opportunity"
    ],
    "Tirador": [
        "infinity_edge", "bloodthirster", "magnetic", "mortal",
        "terminus", "essence", "navori", "phantom", "runaan",
        "shieldbow", "muramana", "rapid", "statikk", "stormrazor",
        "guinsoo", "lord_dominik", "yun_tal", "fiendhunter",
        "galeforce", "kraken", "hexoptics"
    ],
    "Magia": [
        "rabadon", "infinity_orb", "riftmaker", "crown", "psychic",
        "liandry", "luden", "morello", "lich", "nashor", "cosmic",
        "horizon", "rylai", "rod_of_ages", "seraph", "archangel",
        "banshee", "void_staff", "cryptbloom", "malignance",
        "blackfire", "stormsurge", "bloodletter", "zhonyas_hourglass",
        "hextech_rocketbelt"
    ],
    "Defensa": [
        "heartsteel", "twinguard", "sunfire", "thornmail", "force_of_nature",
        "frozen_heart", "dead_man", "randuin", "spirit_visage", "warmog",
        "iceborn", "abyssal", "dawnshroud", "mantle", "kaenic", "hollow",
        "unending", "radiant", "fimbulwinter", "winters_approach",
        "gargoyle_stoneplate"
    ],
    "Soporte": [
        "harmonic", "ardent", "flowing_waters", "protector", "zeke",
        "imperial", "yordle_trap", "ixtal", "redemption", "mikael",
        "helia", "shurelya", "knight", "diadem", "whispering",
        "black_mist_scythe", "bulwark_of_the_mountain",
        "locket_of_the_iron_solari"
    ],
}

def normalize_id(name: str) -> str:
    return re.sub(r"[^a-z0-9_]", "", name.lower().replace(" ", "_").replace("-", "_"))

def infer_category(item_id: str, section: str, stats: dict) -> str:
    if section == "Boots":
        return "Botas"
    if "enchant" in item_id:
        return "Encantamientos"
    for cat, keywords in CATEGORY_MAP.items():
        if any(k in item_id for k in keywords):
            return cat
    if stats["ap"] > 0 and stats["hp"] < 350:
        return "Magia"
    if stats["armor"] > 0 or stats["mr"] > 0 or stats["hp"] >= 350:
        return "Defensa"
    if stats["ad"] > 0:
        return "Peleador"
    return "Otros"

def parse_item_html(html: str, title: str, icon_url: str, section: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")
    infobox = soup.find("aside", class_="portable-infobox") or soup.find("table", class_="infobox") or soup.find("div", class_="infobox")
    container = infobox if infobox else soup.find("div", class_="mw-parser-output")
    if not container:
        return None

    text = container.get_text(" ", strip=True)
    clean_name = unquote(title).replace("WR:", "").strip()
    item_id = normalize_id(clean_name)

    if item_id in COST_OVERRIDES:
        cost = COST_OVERRIDES[item_id]
    else:
        cost = 0
        cost_match = re.search(r"(?:Cost|Buy|Gold|Price)[^\d]{0,15}(\d{3,4})", text, re.IGNORECASE)
        if cost_match:
            cost = int(cost_match.group(1))
        else:
            nums = [int(n) for n in re.findall(r"\b(\d{3,4})\b", text[:600]) if 400 <= int(n) <= 3800]
            if nums:
                cost = nums[0]

    if cost == 0:
        return None

    def find_stat(patterns):
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                return float(m.group(1))
        return 0.0

    stats = {
        "hp": find_stat([r"\+(\d+)\s*(?:Max\s*)?Health", r"\+(\d+)\s*HP"]),
        "ad": find_stat([r"\+(\d+)\s*Attack\s*Damage", r"\+(\d+)\s*AD"]),
        "ap": find_stat([r"\+(\d+)\s*Ability\s*Power", r"\+(\d+)\s*AP"]),
        "armor": find_stat([r"\+(\d+)\s*Armor"]),
        "mr": find_stat([r"\+(\d+)\s*Magic\s*Resist"]),
        "abilityHaste": int(find_stat([r"\+(\d+)\s*Ability\s*Haste"]))
    }

    desc_parts = []
    for p in container.find_all(["div", "p", "li", "td"]):
        t = p.get_text(" ", strip=True)
        if any(k in t for k in ["Passive", "Active", "UNIQUE"]) and 20 < len(t) < 400:
            if t not in desc_parts:
                desc_parts.append(t)

    description = " | ".join(desc_parts[:2]) if desc_parts else text[:220]
    category = infer_category(item_id, section, stats)
    tier = "Activo" if item_id in ACTIVE_IDS else "Mejorado"
    ap_mult = 0.30 if "rabadon" in item_id else 0.0

    return {
        "id": item_id,
        "name": clean_name,
        "category": category,
        "tier": tier,
        "cost": cost,
        "iconId": icon_url,
        "stats": stats,
        "description": description,
        "apMultiplier": ap_mult
    }

def new_light_page(context):
    page = context.new_page()
    page.route("**/*", lambda route: route.abort() if route.request.resource_type in {"image", "stylesheet", "font", "media"} else route.continue_())
    return page

def main():
    items_output = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu"]
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = new_light_page(context)

        print(f"Conectando con {WIKI_ITEMS_URL} vía Playwright...")
        page.goto(WIKI_ITEMS_URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(2000)

        soup = BeautifulSoup(page.content(), "html.parser")
        print("Título de la página cargada:", soup.title.string if soup.title else "Sin título")

        content = soup.find("div", class_="mw-parser-output") or soup
        valid_sections = {"Mid tier items", "Upgraded items", "Boots"}
        current_section = ""
        targets = []
        seen_urls = set()

        for el in content.descendants:
            if getattr(el, "name", None) in ("h2", "h3", "dt", "p", "b", "strong", "div"):
                txt = el.get_text(" ", strip=True)
                for sec in ("Basic items", "Mid tier items", "Upgraded items", "Trinkets", "Boots", "Special Game Mode Items", "Removed items"):
                    if txt.startswith(sec):
                        current_section = sec
            elif getattr(el, "name", None) == "a" and current_section in valid_sections:
                href = el.get("href", "")
                img = el.find("img")
                if "/WR:" in href and img and href not in seen_urls:
                    if "Boots_of_Speed" in href:
                        continue
                    if current_section == "Mid tier items" and "Quicksilver_Sash" not in href:
                        continue
                    seen_urls.add(href)
                    title = unquote(el.get("title") or href.split("/WR:")[-1].replace("_", " "))
                    full_url = href if href.startswith("http") else WIKI_BASE + href
                    icon_src = img.get("data-src") or img.get("src") or ""
                    if icon_src.startswith("/"):
                        icon_src = WIKI_BASE + icon_src
                    icon_src = re.sub(r"/\d+px-", "/80px-", icon_src)
                    targets.append((title, full_url, icon_src, current_section))

        print(f"Ítems válidos detectados: {len(targets)}")

        for idx, (title, url, icon_url, section) in enumerate(targets, 1):
            if idx % 25 == 0:
                page.close()
                page = new_light_page(context)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                item_data = parse_item_html(page.content(), title, icon_url, section)
                if item_data:
                    items_output.append(item_data)
                    print(f"[OK] ({idx}/{len(targets)}) {item_data['name']} ({item_data['category']} - {item_data['tier']}) - {item_data['cost']} oro")
                else:
                    print(f"[!] Sin infobox/costo válido para {title}")
            except Exception as e:
                print(f"[Error] Saltando {title}: {e}")
                try:
                    page.close()
                except Exception:
                    pass
                page = new_light_page(context)

        browser.close()

    items_output.sort(key=lambda x: (x["cost"], x["name"]))

    with open("items_wr.json", "w", encoding="utf-8") as f:
        json.dump(items_output, f, ensure_ascii=False, indent=2)
    print(f"Proceso finalizado: {len(items_output)} ítems guardados en items_wr.json")

if __name__ == "__main__":
    main()

