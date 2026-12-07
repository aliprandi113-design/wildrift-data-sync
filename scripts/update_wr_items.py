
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

translator = GoogleTranslator(source="en", target="es")

ITEMS_CATALOG = [
    ("Boots_of_Speed", "Botas de Velocidad"),
    ("Seeker's_Armguard", "Guardabrazo del Buscador"),
    ("Quicksilver_Sash", "Fajín Mercurial"),
    ("Stridebreaker", "Rompeavances"),
    ("Goredrinker", "Bebedor de Sangre"),
    ("Mercurial_Scimitar", "Cimitarra Mercurial"),
    ("Chempunk_Chainsword", "Espada Sierra Quimopunk"),
    ("Manamune", "Manamune"),
    ("Muramana", "Muramana"),
    ("Eclipse", "Eclipse"),
    ("Sundered_Sky", "Cielo Desgarrado"),
    ("Experimental_Hexplate", "Hexoplaca Experimental"),
    ("Maw_of_Malmortius", "Fauces de Malmortius"),
    ("Black_Cleaver", "Cuchilla Oscura"),
    ("Wit's_End", "Final del Ingenio"),
    ("Blade_of_the_Ruined_King", "Espada del Rey Arruinado"),
    ("Dusk_and_Dawn", "Ocaso y Alba"),
    ("Spear_of_Shojin", "Lanza de Shojin"),
    ("Hullbreaker", "Rompecascos"),
    ("Death's_Dance", "Danza de la Muerte"),
    ("Guardian_Angel", "Ángel Guardián"),
    ("Sterak's_Gage", "Guantelete de Sterak"),
    ("Titanic_Hydra", "Hidra Titánica"),
    ("Divine_Sunderer", "Cercenador Divino"),
    ("Overlord's_Bloodmail", "Cota de Sangre del Señor Supremo"),
    ("Trinity_Force", "Fuerza de la Trinidad"),
    ("Youmuu's_Ghostblade", "Filo Fantasma de Youmuu"),
    ("Duskblade_of_Draktharr", "Hoja Crepuscular de Draktharr"),
    ("Edge_of_Night", "Filo de la Noche"),
    ("Serpent's_Fang", "Colmillo de Serpiente"),
    ("Serylda's_Grudge", "Rencor de Serylda"),
    ("The_Collector", "La Recaudadora"),
    ("Oceanid's_Trident", "Tridente de Oceánide"),
    ("Infinity_Edge", "Filo del Infinito"),
    ("Bloodthirster", "Sanguinaria"),
    ("Magnetic_Blaster", "Proyector Magnético"),
    ("Mortal_Reminder", "Recordatorio Mortal"),
    ("Terminus", "Terminus"),
    ("Essence_Reaver", "Segadora de Esencia"),
    ("Navori_Quickblades", "Cuchillas Rápidas de Navori"),
    ("Phantom_Dancer", "Bailarín Espectral"),
    ("Runaan's_Hurricane", "Huracán de Runaan"),
    ("Immortal_Shieldbow", "Arcoescudo Inmortal"),
    ("Rapid_Firecannon", "Cañón de Fuego Rápido"),
    ("Statikk_Shiv", "Daga de Statikk"),
    ("Stormrazor", "Navaja de Asalto"),
    ("Guinsoo's_Rageblade", "Espadafuria de Guinsoo"),
    ("Lord_Dominik's_Regards", "Recuerdos de Lord Dominik"),
    ("Yun_Tal_Wildarrows", "Flechas Salvajes de Yun Tal"),
    ("Fiendhunter_Bolts", "Virotes Cazademonios"),
    ("Galeforce", "Fuerza del Viento"),
    ("Kraken_Slayer", "Matakrakens"),
    ("Hexoptics_C44", "Hexóptica C44"),
    ("Rabadon's_Deathcap", "Sombrero Mortífero de Rabadon"),
    ("Infinity_Orb", "Orbe del Infinito"),
    ("Riftmaker", "Agrietador"),
    ("Crown_of_the_Shattered_Queen", "Corona de la Reina Fragmentada"),
    ("Psychic_Projector", "Proyector Psíquico"),
    ("Liandry's_Torment", "Tormento de Liandry"),
    ("Luden's_Echo", "Eco de Luden"),
    ("Morellonomicon", "Morellonomicón"),
    ("Lich_Bane", "Perdición del Liche"),
    ("Nashor's_Tooth", "Diente de Nashor"),
    ("Cosmic_Drive", "Impulso Cósmico"),
    ("Horizon_Focus", "Enfoque al Horizonte"),
    ("Rylai's_Crystal_Scepter", "Cetro de Cristal de Rylai"),
    ("Rod_of_Ages", "Vara de las Edades"),
    ("Archangel's_Staff", "Báculo del Arcángel"),
    ("Seraph's_Embrace", "Abrazo del Serafín"),
    ("Banshee's_Veil", "Velo de la Banshee"),
    ("Void_Staff", "Báculo del Vacío"),
    ("Cryptbloom", "Criptoflora"),
    ("Malignance", "Malignidad"),
    ("Blackfire_Torch", "Antorcha de Fuego Negro"),
    ("Stormsurge", "Sobrecarga Tormentosa"),
    ("Bloodletter's_Curse", "Maldición del Hemomante"),
    ("Zhonya's_Hourglass", "Reloj de Arena de Zhonya"),
    ("Hextech_Rocketbelt", "Protocinturón Hextech"),
    ("Heartsteel", "Corazón de Acero"),
    ("Amaranth's_Twinguard", "Guardia Gemela de Amaranto"),
    ("Sunfire_Aegis", "Égida de Fuego Solar"),
    ("Thornmail", "Cota de Espinas"),
    ("Force_of_Nature", "Fuerza de la Naturaleza"),
    ("Frozen_Heart", "Corazón de Hielo"),
    ("Dead_Man's_Plate", "Coraza del Muerto"),
    ("Randuin's_Omen", "Presagio de Randuin"),
    ("Spirit_Visage", "Apariencia Espiritual"),
    ("Warmog's_Armor", "Armadura de Warmog"),
    ("Iceborn_Gauntlet", "Guantelete de Hijo del Hielo"),
    ("Abyssal_Mask", "Máscara Abisal"),
    ("Dawnshroud", "Manto del Ocaso"),
    ("Mantle_of_the_Twelfth_Hour", "Manto de la Duodécima Hora"),
    ("Kaenic_Rookern", "Rookern Kaénico"),
    ("Hollow_Radiance", "Resplandor Vacío"),
    ("Unending_Despair", "Desesperación Eterna"),
    ("Radiant_Virtue", "Virtud Radiante"),
    ("Fimbulwinter", "Fimbulwinter"),
    ("Winter's_Approach", "Llegada del Invierno"),
    ("Gargoyle_Stoneplate", "Armadura Pétrea"),
    ("Harmonic_Echo", "Eco Armónico"),
    ("Ardent_Censer", "Pebetero Ardiente"),
    ("Staff_of_Flowing_Waters", "Báculo de Aguas Fluidas"),
    ("Protector's_Vow", "Promesa del Protector"),
    ("Zeke's_Convergence", "Convergencia de Zeke"),
    ("Imperial_Mandate", "Mandato Imperial"),
    ("Yordle_Trap", "Trampa Yordle"),
    ("Ixtali_Seedjar", "Semillero de Ixtal"),
    ("Redemption", "Redención"),
    ("Mikael's_Blessing", "Bendición de Mikael"),
    ("Echoes_of_Helia", "Ecos de Helia"),
    ("Shurelya's_Battlesong", "Canto de Guerra de Shurelya"),
    ("Knight's_Vow", "Promesa del Caballero"),
    ("Diadem_of_Songs", "Diadema de Canciones"),
    ("Whispering_Circlet", "Diadema Susurrante"),
    ("Black_Mist_Scythe", "Guadaña de Niebla Negra"),
    ("Bulwark_of_the_Mountain", "Baluarte de la Montaña"),
    ("Locket_of_the_Iron_Solari", "Relicario de los Solari de Hierro"),
    ("Boots_of_Mana", "Botas de Maná"),
    ("Boots_of_Dynamism", "Botas de Dinamismo"),
    ("Plated_Steelcaps", "Punteras de Acero Revestidas"),
    ("Armored_Advance", "Avance Blindado"),
    ("Mercury's_Treads", "Botas de Mercurio"),
    ("Chainlaced_Crushers", "Aplastadores Encadenados"),
    ("Berserker's_Greaves", "Grebas de Berserker"),
    ("Gunmetal_Greaves", "Grebas de Acero Oscuro"),
    ("Ionian_Boots_of_Lucidity", "Botas Jonias de la Lucidez"),
    ("Crimson_Lucidity", "Lucidez Carmesí"),
    ("Gluttonous_Greaves", "Grebas Glotonas"),
    ("Spellslinger's_Shoes", "Zapatos de Hechicero"),
    ("Immortal_Treads", "Botas Inmortales"),
    ("Armorcrusher_Boots", "Botas Rompearmaduras")
]

BOOTS_SLUGS = {
    "Boots_of_Speed", "Boots_of_Mana", "Boots_of_Dynamism", "Plated_Steelcaps",
    "Armored_Advance", "Mercury's_Treads", "Chainlaced_Crushers", "Berserker's_Greaves",
    "Gunmetal_Greaves", "Ionian_Boots_of_Lucidity", "Crimson_Lucidity",
    "Gluttonous_Greaves", "Spellslinger's_Shoes", "Immortal_Treads", "Armorcrusher_Boots"
}

ACTIVE_IDS = {
    "quicksilver_sash", "stridebreaker", "goredrinker", "mercurial_scimitar",
    "galeforce", "seekers_armguard", "redemption", "hextech_rocketbelt",
    "zhonyas_hourglass", "mikaels_blessing", "locket_of_the_iron_solari",
    "shurelyas_battlesong", "gargoyle_stoneplate"
}

COST_OVERRIDES = {
    "boots_of_speed": 400,
    "quicksilver_sash": 1100,
    "seekers_armguard": 1400,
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
    "galeforce": 3100,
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
        "wits_end", "blade_of_the_ruined_king",
        "spear_of_shojin", "hullbreaker", "deaths_dance", "guardian_angel",
        "steraks_gage", "titanic_hydra", "divine_sunderer", "overlords_bloodmail",
        "trinity_force"
    ],
    "Asesino": [
        "quicksilver_sash", "mercurial_scimitar",
        "youmuu", "duskblade", "edge_of_night", "serpent", "serylda",
        "collector", "axiom", "hubris", "profane", "opportunity", "oceanid",
        "eclipse", "manamune", "guardian_angel"
    ],
    "Tirador": [
        "quicksilver_sash", "galeforce", "mercurial_scimitar",
        "infinity_edge", "bloodthirster", "magnetic", "mortal",
        "terminus", "essence", "navori", "phantom", "runaan",
        "shieldbow", "muramana", "manamune", "rapid", "statikk", "stormrazor",
        "guinsoo", "lord_dominik", "yun_tal", "fiendhunter",
        "kraken", "hexoptics", "blade_of_the_ruined_king", "wits_end"
    ],
    "Magia": [
        "seekers_armguard", "redemption", "hextech_rocketbelt", "zhonyas_hourglass",
        "dusk_and_dawn", "rabadon", "infinity_orb", "riftmaker", "crown", "psychic",
        "liandry", "luden", "morello", "lich", "nashor", "cosmic",
        "horizon", "rylai", "rod_of_ages", "seraph", "archangel",
        "banshee", "void_staff", "cryptbloom", "malignance",
        "blackfire", "stormsurge", "bloodletter"
    ],
    "Defensa": [
        "quicksilver_sash", "seekers_armguard", "locket_of_the_iron_solari",
        "gargoyle_stoneplate", "zhonyas_hourglass",
        "heartsteel", "twinguard", "sunfire", "thornmail", "force_of_nature",
        "frozen_heart", "dead_man", "randuin", "spirit_visage", "warmog",
        "iceborn", "abyssal", "dawnshroud", "mantle", "kaenic", "hollow",
        "unending", "radiant", "fimbulwinter", "winters_approach",
        "protectors_vow", "zekes_convergence"
    ],
    "Soporte": [
        "redemption", "mikaels_blessing", "locket_of_the_iron_solari", "shurelyas_battlesong",
        "harmonic", "ardent", "flowing_waters", "protector", "zeke",
        "imperial", "yordle_trap", "ixtal", "helia", "knight", "diadem", "whispering",
        "black_mist_scythe", "bulwark_of_the_mountain"
    ],
}

def normalize_id(name: str) -> str:
    return re.sub(r"[^a-z0-9_]", "", name.lower().replace(" ", "_").replace("-", "_"))

def translate_stat_line(stat_en: str) -> str:
    s = re.sub(r"\s+", " ", stat_en).strip()
    replacements = [
        (r"attack damage", "Daño de Ataque"),
        (r"ability power", "Poder de Habilidad"),
        (r"ability haste", "Aceleración de Habilidad"),
        (r"attack speed", "Velocidad de Ataque"),
        (r"critical strike chance", "Probabilidad de Crítico"),
        (r"critical strike damage", "Daño Crítico"),
        (r"life steal", "Robo de Vida"),
        (r"physical vamp", "Vampirismo Físico"),
        (r"omnivamp", "Omnivampirismo"),
        (r"armor penetration", "Penetración de Armadura"),
        (r"magic penetration", "Penetración Mágica"),
        (r"magic resistance|magic resist", "Resistencia Mágica"),
        (r"armor", "Armadura"),
        (r"max health|health", "Vida Máxima"),
        (r"max mana|mana", "Maná Máximo"),
        (r"movement speed|move speed", "Velocidad de Movimiento"),
        (r"heal and shield power", "Poder de Curación y Escudos"),
        (r"tenacity", "Tenacidad"),
        (r"base health regeneration", "Regeneración de Vida Base"),
        (r"base mana regeneration", "Regeneración de Maná Base"),
    ]
    for pat, es in replacements:
        s = re.sub(pat, es, s, flags=re.IGNORECASE)
    return s

def extract_from_infobox(soup, infobox, fallback_text: str) -> tuple:
    stats_lines = []
    effect_lines = []

    if infobox:
        headers = infobox.find_all("div", class_="infobox-header")
        for h in headers:
            h_text = h.get_text(" ", strip=True).lower()
            sec = h.find_next_sibling("div", class_="infobox-section")
            if not sec:
                continue
            vals = [
                re.sub(r"\s+", " ", v.get_text(" ", strip=True)).strip()
                for v in sec.find_all("div", class_="infobox-data-value")
                if v.get_text(strip=True)
            ]
            if "stat" in h_text:
                stats_lines.extend(vals)
            elif any(k in h_text for k in ("passive", "active", "aura", "effect")):
                effect_lines.extend(vals)

    stats_blob = " | ".join(stats_lines) if stats_lines else fallback_text
    raw_desc = " ".join(effect_lines).strip()

    # Normaliza encabezados antes de traducir
    raw_desc = re.sub(r"(?:Passive|Active)\s+Unique\s*[–—-]\s*([^:]+):", r"Unique (\1):", raw_desc, flags=re.IGNORECASE)
    raw_desc = re.sub(r"Unique\s+(?:Passive|Active)\s*[–—-]\s*([^:]+):", r"Unique (\1):", raw_desc, flags=re.IGNORECASE)
    raw_desc = re.sub(r"Unique\s*[–—-]\s*([^:]+):", r"Unique (\1):", raw_desc, flags=re.IGNORECASE)

    desc_es = translate_to_spanish(raw_desc) if raw_desc else ""
    desc_es = re.sub(r"\bUnique\s*\(", "ÚNICA (", desc_es, flags=re.IGNORECASE)
    return stats_lines, stats_blob, desc_es

    def extract_effect(text: str) -> str:
        text = re.sub(r"\s+", " ", text or "").strip()
        # Busca los formatos de encabezado usados por la Wiki de Wild Rift.
        marker = re.search(
            r"(?:Passive\s+Unique|Active\s+Unique|Unique\s+(?:Passive|Active)|Unique)\s*[–—-]\s*[^:]{1,100}:?\s*",
            text,
            flags=re.IGNORECASE,
        )
        if not marker:
            return ""

        effect = text[marker.start():]
        # Evita incorporar recetas, costos, navegación y secciones ajenas al efecto.
        effect = re.split(
            r"\b(?:Limitations|Recipe|Builds into|Cost|Sell|Availability|Menu|Patch history|Stats)\b",
            effect,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0]
        return effect.strip(" .:-")

    # No eliminamos el infobox: en varias páginas es la única fuente de la pasiva.
    sources = []
    if infobox:
        sources.append(infobox.get_text(" ", strip=True))
    main_body = soup.find("div", class_="mw-parser-output")
    if main_body:
        sources.append(main_body.get_text(" ", strip=True))
    if fallback_text:
        sources.append(fallback_text)
    sources.append(soup.get_text(" ", strip=True))

    candidates = [extract_effect(source) for source in sources]
    candidates.extend(extract_effect(line) for line in effect_lines)
    candidates = [candidate for candidate in candidates if candidate]
    raw_desc = max(candidates, key=len) if candidates else ""

    # Normaliza los encabezados sin alterar el contenido del efecto.
    raw_desc = re.sub(
        r"^(?:Passive|Active)\s+Unique\s*[–—-]\s*([^:]+):?\s*",
        r"ÚNICA (\1): ",
        raw_desc,
        flags=re.IGNORECASE,
    )
    raw_desc = re.sub(
        r"^Unique\s+(?:Passive|Active)\s*[–—-]\s*([^:]+):?\s*",
        r"ÚNICA (\1): ",
        raw_desc,
        flags=re.IGNORECASE,
    )
    raw_desc = re.sub(
        r"^Unique\s*[–—-]\s*([^:]+):?\s*",
        r"ÚNICA (\1): ",
        raw_desc,
        flags=re.IGNORECASE,
    )

    desc_es = translate_to_spanish(raw_desc) if raw_desc else ""
    return stats_blob, desc_es

def infer_categories(item_id: str, is_boot: bool, stats: dict) -> list:
    if is_boot:
        return list(("Botas",))
    matched = list()
    for cat, keywords in CATEGORY_MAP.items():
        if any(k in item_id for k in keywords):
            matched.append(cat)
    if matched:
        return matched
    if stats["ap"] > 0 and stats["hp"] < 350:
        return list(("Magia",))
    if stats["armor"] > 0 or stats["mr"] > 0 or stats["hp"] >= 350:
        return list(("Defensa",))
    if stats["ad"] > 0:
        return list(("Peleador",))
    return list(("Otros",))

def infer_tier(item_id: str, is_boot: bool, cost: int) -> str:
    if is_boot:
        if item_id == "boots_of_speed" or cost <= 500:
            return "Basico"
        if cost <= 1300:
            return "Nivel Medio"
        return "Mejorado"
    if item_id in ACTIVE_IDS:
        return "Activo"
    return "Mejorado"

def parse_item_html(html: str, slug: str, spanish_name: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")
    infobox = soup.find("aside", class_="portable-infobox") or soup.find("div", class_="infobox")
    container = infobox if infobox else soup.find("div", class_="mw-parser-output")
    if not container:
        return None
    infobox_text = container.get_text(" ", strip=True)
    item_id = normalize_id(slug)
    if item_id in COST_OVERRIDES:
        cost = COST_OVERRIDES[item_id]
    else:
        cost = 0
        cost_match = re.search(r"(?:Cost|Buy|Gold|Price)[^\d]{0,15}(\d{3,4})", infobox_text, re.IGNORECASE)
        if cost_match:
            cost = int(cost_match.group(1))
        else:
            nums = [int(n) for n in re.findall(r"(\d{3,4})", infobox_text[:600]) if 400 <= int(n) <= 3800]
            if nums:
                cost = next(iter(nums))
    if cost == 0:
        return None
    icon_url = ""
    if infobox:
        img = infobox.find("img")
        if img:
            icon_url = img.get("data-src") or img.get("src") or ""
            if icon_url.startswith("/"):
                icon_url = WIKI_BASE + icon_url
            icon_url = re.sub(r"/\d+px-", "/80px-", icon_url)
        stats_lines, stats_blob, description_es = extract_from_infobox(soup, infobox, infobox_text)
    def find_stat(patterns):
        for pat in patterns:
            m = re.search(pat, stats_blob, re.IGNORECASE)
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
    # Filtramos los stats que ya tienen su propia línea de color en la app
    base_stat_regex = re.compile(r"^\+\d+\s*(?:max\s*)?(?:health|hp|attack damage|ad|ability power|ap|armor|magic resist(?:ance)?|ability haste)$", re.I)
    extra_stats = [translate_stat_line(s) for s in stats_lines if not base_stat_regex.match(s)]

    is_boot = slug in BOOTS_SLUGS
    cats = infer_categories(item_id, is_boot, stats)
    tier = infer_tier(item_id, is_boot, cost)
    ap_mult = 0.30 if "rabadon" in item_id else 0.0
    return {
        "id": item_id,
        "name": spanish_name,
        "category": next(iter(cats)),
        "categories": cats,
        "tier": tier,
        "cost": cost,
        "iconId": icon_url,
        "stats": stats,
        "extraStats": extra_stats,
        "description": description_es,
        "apMultiplier": ap_mult
    }

def new_light_page(context):
    page = context.new_page()
    page.route("**/*", lambda route: route.abort() if route.request.resource_type in {"image", "stylesheet", "font", "media"} else route.continue_())
    return page

def main():
    items_output = list()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu"]
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = new_light_page(context)
        total = len(ITEMS_CATALOG)
        print(f"Descargando {total} ítems directos desde la Wiki...", flush=True)
        for idx, (slug, spanish_name) in enumerate(ITEMS_CATALOG, 1):
            if idx % 25 == 0:
                page.close()
                page = new_light_page(context)
            url = f"{WIKI_BASE}/en-us/WR:{slug}"
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                item_data = parse_item_html(page.content(), slug, spanish_name)
                if item_data:
                    items_output.append(item_data)
                    print(f"[OK] ({idx}/{total}) {item_data['name']} - {item_data['cost']} oro", flush=True)
                else:
                    print(f"[!] Sin infobox/costo válido para {slug}", flush=True)
            except Exception as e:
                print(f"[Error] Saltando {slug}: {e}", flush=True)
                try:
                    page.close()
                except Exception:
                    pass
                page = new_light_page(context)
        browser.close()
    if items_output:
        items_output.sort(key=lambda x: (x["cost"], x["name"]))
        with open("items_wr.json", "w", encoding="utf-8") as f:
            json.dump(items_output, f, ensure_ascii=False, indent=2)
        print(f"Proceso finalizado: {len(items_output)} ítems guardados en items_wr.json", flush=True)

main()
