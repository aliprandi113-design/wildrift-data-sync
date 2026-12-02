import json
import re
from lupa import LuaRuntime
from playwright.sync_api import sync_playwright

OUTPUT_FILE = "items_wr.json"

NAME_TRANSLATIONS = {
    "Trinity Force": "Fuerza de la Trinidad",
    "Sundered Sky": "Cielo Desgarrado",
    "Divine Sunderer": "Cercenador Divino",
    "Black Cleaver": "Cuchilla Oscura",
    "Sterak's Gage": "Guantelete de Sterak",
    "Death's Dance": "Danza de la Muerte",
    "Titanic Hydra": "Hidra Titánica",
    "Spear of Shojin": "Lanza de Shojin",
    "Maw of Malmortius": "Fauces de Malmortius",
    "Hullbreaker": "Rompecascos",
    "Wit's End": "Final del Ingenio",
    "Chempunk Chainsword": "Espada Sierra Quimopunk",
    "Guardian Angel": "Ángel Guardián",
    "Youmuu's Ghostblade": "Filo Fantasma de Youmuu",
    "Duskblade of Draktharr": "Hoja Crepuscular de Draktharr",
    "Edge of Night": "Filo de la Noche",
    "Serpent's Fang": "Colmillo de Serpiente",
    "Serylda's Grudge": "Rencor de Serylda",
    "Eclipse": "Eclipse",
    "Infinity Edge": "Filo del Infinito",
    "Bloodthirster": "Sanguinaria",
    "The Collector": "La Recaudadora",
    "Magnetic Blaster": "Proyector Magnético",
    "Mortal Reminder": "Recordatorio Mortal",
    "Blade of the Ruined King": "Espada del Rey Arruinado",
    "Terminus": "Terminus",
    "Essence Reaver": "Segadora de Esencia",
    "Navori Quickblades": "Cuchillas Rápidas de Navori",
    "Phantom Dancer": "Bailarín Espectral",
    "Runaan's Hurricane": "Huracán de Runaan",
    "Immortal Shieldbow": "Arcoescudo Inmortal",
    "Manamune": "Manamune",
    "Muramana": "Muramana",
    "Rabadon's Deathcap": "Sombrero Mortífero de Rabadon",
    "Infinity Orb": "Orbe del Infinito",
    "Riftmaker": "Agrietador",
    "Crown of the Shattered Queen": "Corona de la Reina Fragmentada",
    "Psychic Projector": "Proyector Psíquico",
    "Liandry's Torment": "Tormento de Liandry",
    "Luden's Echo": "Eco de Luden",
    "Morellonomicon": "Morellonomicón",
    "Lich Bane": "Perdición del Liche",
    "Nashor's Tooth": "Diente de Nashor",
    "Cosmic Drive": "Impulso Cósmico",
    "Horizon Focus": "Enfoque al Horizonte",
    "Rylai's Crystal Scepter": "Cetro de Cristal de Rylai",
    "Rod of Ages": "Vara de las Edades",
    "Archangel's Staff": "Báculo del Arcángel",
    "Seraph's Embrace": "Abrazo del Serafín",
    "Heartsteel": "Corazón de Acero",
    "Amaranth's Twinguard": "Manto de la Duodécima Hora",
    "Sunfire Aegis": "Égida de Fuego Solar",
    "Thornmail": "Cota de Espinas",
    "Force of Nature": "Fuerza de la Naturaleza",
    "Frozen Heart": "Corazón de Hielo",
    "Dead Man's Plate": "Coraza del Muerto",
    "Randuin's Omen": "Presagio de Randuin",
    "Spirit Visage": "Apariencia Espiritual",
    "Warmog's Armor": "Armadura de Warmog",
    "Iceborn Gauntlet": "Guantelete de Hijo del Hielo",
    "Abyssal Mask": "Máscara Abisal",
    "Dawnshroud": "Amanecer de Dawnshroud",
    "Harmonic Echo": "Eco Armónico",
    "Ardent Censer": "Pebetero Ardiente",
    "Staff of Flowing Water": "Báculo de Aguas Fluidas",
    "Protector's Vow": "Promesa del Protector",
    "Zeke's Convergence": "Convergencia de Zeke",
    "Imperial Mandate": "Mandato Imperial",
    "Yordle Trap": "Trampa Yordle",
    "Ixtali Seedjar": "Semillero de Ixtal",
    "Boots of Mana": "Botas de Maná",
    "Boots of Dynamism": "Botas de Dinamismo",
    "Plated Steelcaps": "Punteras de Acero Revestidas",
    "Mercury's Treads": "Botas de Mercurio",
    "Berserker's Greaves": "Grebas de Berserker",
    "Ionian Boots of Lucidity": "Botas Jonias de la Lucidez",
    "Gluttonous Greaves": "Grebas Glotonas",
    "Stasis Enchant": "Encantamiento de Estasis",
    "Protobelt Enchant": "Encantamiento de Protocinturón",
    "Gargoyle Enchant": "Encantamiento de Gárgola",
    "Quicksilver Enchant": "Encantamiento de Fajín",
    "Locket Enchant": "Encantamiento de Relicario",
    "Glorious Enchant": "Encantamiento Glorioso",
    "Meteor Enchant": "Encantamiento de Meteoro",
    "Magnetron Enchant": "Encantamiento de Magnetrón",
    "Veil Enchant": "Encantamiento de Velo"
}

def clean_wikitext(text):
    if not text:
        return ""
    text = re.sub(r'\{\{as\|([^|}]+)(?:\|[^}]*)?\}\}', r'\1', text)
    text = re.sub(r'\{\{tt\|([^|}]+)\|[^}]*\}\}', r'\1', text)
    text = re.sub(r'\{\{fd\|([^}]+)\}\}', r'\1', text)
    text = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]+)\]\]', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def map_category(name, menus, stats):
    name_l = name.lower()
    if "enchant" in name_l or "enchantment" in menus:
        return "Encantamientos"
    if any(k in name_l for k in ["boots", "greaves", "steelcaps", "treads"]) or "boots" in menus:
        return "Botas"
    if "support" in menus:
        return "Soporte"
    if "defense" in menus or ((stats["armor"] > 0 or stats["mr"] > 0) and stats["ad"] == 0 and stats["ap"] == 0):
        return "Defensa"
    if "magic" in menus or stats["ap"] > 0:
        return "Magia"
    if "marksman" in menus or "attack speed" in menus:
        return "Tirador"
    if "assassin" in menus or "lethality" in menus:
        return "Asesino"
    return "Peleador"

def build_ingame_description(data, raw_stats):
    lines = []
    extra_stats = []
    if raw_stats.get("crit"):
        extra_stats.append(f"+{raw_stats['crit']}% Probabilidad de Crítico")
    if raw_stats.get("as"):
        extra_stats.append(f"+{raw_stats['as']}% Velocidad de Ataque")
    if raw_stats.get("armpen"):
        extra_stats.append(f"+{raw_stats['armpen']} Penetración de Armadura")
    if raw_stats.get("mpen"):
        extra_stats.append(f"+{raw_stats['mpen']} Penetración Mágica")
    if raw_stats.get("lifesteal"):
        extra_stats.append(f"+{raw_stats['lifesteal']}% Robo de Vida")
    if raw_stats.get("omnivamp"):
        extra_stats.append(f"+{raw_stats['omnivamp']}% Omnivampirismo")
    if raw_stats.get("ms"):
        extra_stats.append(f"+{raw_stats['ms']} Velocidad de Movimiento")
    if raw_stats.get("mana"):
        extra_stats.append(f"+{raw_stats['mana']} Maná Máximo")

    if extra_stats:
        lines.append("Estadísticas Adicionales: " + " • ".join(extra_stats))

    effects = dict(data["effects"]) if "effects" in data and data["effects"] else {}
    for _, eff in effects.items():
        if isinstance(eff, str):
            lines.append(clean_wikitext(eff))
        else:
            eff_dict = dict(eff)
            eff_name = clean_wikitext(str(eff_dict.get("name", "")))
            eff_desc = clean_wikitext(str(eff_dict.get("desc", "")))
            if eff_name and eff_desc:
                lines.append(f"{eff_name}: {eff_desc}")
            elif eff_desc:
                lines.append(eff_desc)

    return "\n".join(lines)

def run_items_scraper():
    lua_raw = ""
    urls = [
        "https://leagueoflegends.com",
        "https://leagueoflegends.com",
        "https://fandom.com"
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for url in urls:
            try:
                print(f"Consultando {url} con Chromium...")
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(3000)
                text = page.inner_text("body")
                print(f"Longitud recibida: {len(text)}")
                if "return" in text and "{" in text and len(text) > 5000:
                    lua_raw = text
                    print(f"Tabla Lua de Wild Rift obtenida desde {url}")
                    break
            except Exception as e:
                print(f"Error en {url}: {e}")

        browser.close()

    if not lua_raw:
        raise RuntimeError("No se pudo obtener la tabla Lua desde Chromium.")

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua_table = lua.execute(lua_raw)

    items_list = []
    for item_name, data in lua_table.items():
        if isinstance(data, str):
            continue
        tier = int(data["tier"]) if "tier" in data and data["tier"] else 0
        removed = bool(data["removed"]) if "removed" in data else False
        modes = dict(data["modes"]) if "modes" in data and data["modes"] else {}

        if removed or tier < 2:
            continue
        if modes and modes.get("classic") is False:
            continue

        raw_stats = dict(data["stats"]) if "stats" in data and data["stats"] else {}
        stats = {
            "hp": float(raw_stats.get("hp", 0.0)),
            "ad": float(raw_stats.get("ad", 0.0)),
            "ap": float(raw_stats.get("ap", 0.0)),
            "armor": float(raw_stats.get("armor", 0.0)),
            "mr": float(raw_stats.get("mr", 0.0)),
            "abilityHaste": int(raw_stats.get("ah", 0))
        }

        menus = [str(m).lower() for m in data["menu"].values()] if "menu" in data and data["menu"] else []
        category = map_category(item_name, menus, stats)

        cost = int(data["buy"]) if "buy" in data and data["buy"] else 0
        if category == "Botas" and cost < 1000:
            continue

        icon_filename = str(data["icon"]) if "icon" in data and data["icon"] else f"{item_name} item WR.png"
        safe_icon = icon_filename.replace(" ", "_")
        icon_url = f"https://leagueoflegends.com{safe_icon}"

        item_id = re.sub(r'[^a-z0-9_]', '', item_name.lower().replace(" ", "_"))
        display_name = NAME_TRANSLATIONS.get(item_name, item_name)
        ap_mult = 0.30 if "rabadon" in item_id else 0.0

        items_list.append({
            "id": item_id,
            "name": display_name,
        items_list.append({
            "id": item_id,
            "name": display_name,
            "category": category,
            "cost": cost,
            "iconId": icon_url,
            "stats": stats,
            "description": build_ingame_description(data, raw_stats),
            "apMultiplier": ap_mult
        })

    items_list.sort(key=lambda x: (x["category"], -x["cost"], x["name"]))
    print(f"Items finales guardados en {OUTPUT_FILE}: {len(items_list)}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(items_list, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    run_items_scraper()
