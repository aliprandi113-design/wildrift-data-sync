import json
import re
from bs4 import BeautifulSoup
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

def parse_stats_and_desc(lines, raw_name, cost):
    stats = {"hp": 0.0, "ad": 0.0, "ap": 0.0, "armor": 0.0, "mr": 0.0, "abilityHaste": 0}
    desc_lines = []

    for line in lines:
        clean = line.strip()
        if not clean or clean.lower() == raw_name.lower() or clean == str(cost):
            continue
        if re.match(r"^(cost|gold|tier|recipe|builds into)[:\s]*\d*$", clean, re.I):
            continue

        m_hp = re.search(r"\+(\d+)\s*(?:Max\s*)?Health", clean, re.I)
        m_ad = re.search(r"\+(\d+)\s*Attack\s*Damage", clean, re.I)
        m_ap = re.search(r"\+(\d+)\s*Ability\s*Power", clean, re.I)
        m_ar = re.search(r"\+(\d+)\s*Armor\b", clean, re.I)
        m_mr = re.search(r"\+(\d+)\s*Magic\s*Resist", clean, re.I)
        m_ah = re.search(r"\+(\d+)\s*Ability\s*Haste", clean, re.I)

        if m_hp:
            stats["hp"] = float(m_hp.group(1))
        elif m_ad:
            stats["ad"] = float(m_ad.group(1))
        elif m_ap:
            stats["ap"] = float(m_ap.group(1))
        elif m_ar:
            stats["armor"] = float(m_ar.group(1))
        elif m_mr:
            stats["mr"] = float(m_mr.group(1))
        elif m_ah:
            stats["abilityHaste"] = int(m_ah.group(1))
        else:
            desc_lines.append(clean)

    return stats, "\n".join(desc_lines)

def infer_category(raw_name, hint, stats):
    name_l = raw_name.lower()
    hint_l = hint.lower()
    if "enchant" in name_l or "enchant" in hint_l:
        return "Encantamientos"
    if any(k in name_l for k in ["boots", "greaves", "steelcaps", "treads"]) or "boot" in hint_l:
        return "Botas"
    if "support" in hint_l:
        return "Soporte"
    if "defense" in hint_l or ((stats["armor"] > 0 or stats["mr"] > 0) and stats["ad"] == 0 and stats["ap"] == 0):
        return "Defensa"
    if "magic" in hint_l or stats["ap"] > 0:
        return "Magia"
    if "marksman" in hint_l or "attack speed" in hint_l:
        return "Tirador"
    if "assassin" in hint_l or "lethality" in hint_l:
        return "Asesino"
    return "Peleador"

def run_items_scraper():
    items_list = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        print("Abriendo WildRiftFire Items con Chromium...")
        page.goto("https://wildriftfire.com", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4000)

        # Extraer todos los nodos de ítems renderizados en el DOM usando JavaScript dentro del navegador
        raw_items = page.evaluate("""() => {
            const results = [];
            const cards = document.querySelectorAll('[class*="item"], [data-item], [data-name], .wf-items__block, a[href*="/item/"]');
            cards.forEach(el => {
                const img = el.querySelector('img');
                if (!img) return;
                const name = el.getAttribute('data-name') || img.getAttribute('alt') || el.querySelector('h3, h4, .name, [class*="name"]')?.innerText || '';
                if (!name || name.trim().length < 3) return;
                const text = el.innerText || '';
                const src = img.getAttribute('data-src') || img.getAttribute('src') || '';
                const cat = el.getAttribute('data-category') || el.closest('[data-category]')?.getAttribute('data-category') || '';
                results.push({ name: name.trim(), text: text.trim(), src, cat });
            });
            return results;
        }""")

        print(f"Bloques candidatos detectados en WildRiftFire: {len(raw_items)}")

        seen = set()
        for entry in raw_items:
            raw_name = entry["name"].split("\n")[0].strip()
            if not raw_name or raw_name.lower() in seen:
                continue

            lines = [l.strip() for l in entry["text"].split("\n") if l.strip()]
            # Buscar costo en oro (ej. 3000, 1400, 800)
            cost = 0
            for l in lines:
                m_cost = re.search(r"\b([5-9]\d{2}|[1-3]\d{3})\b", l)
                if m_cost and "+" not in l and "%" not in l:
                    cost = int(m_cost.group(1))
                    break

            stats, description = parse_stats_and_desc(lines, raw_name, cost)
            category = infer_category(raw_name, entry["cat"] + " " + entry["text"], stats)

            # Filtrar componentes básicos baratos (< 1000 oro) excepto botas/encantamientos
            if cost > 0 and cost < 1000 and category not in ("Botas", "Encantamientos"):
                continue
            if not description and sum(stats.values()) == 0:
                continue

            seen.add(raw_name.lower())
            icon_url = entry["src"]
            if icon_url.startswith("/"):
                icon_url = f"https://wildriftfire.com{icon_url}"

            item_id = re.sub(r"[^a-z0-9_]", "", raw_name.lower().replace(" ", "_"))
            items_list.append({
                "id": item_id,
                "name": NAME_TRANSLATIONS.get(raw_name, raw_name),
                "category": category,
                "cost": cost,
                "iconId": icon_url,
                "stats": stats,
                "description": description,
                "apMultiplier": 0.30 if "rabadon" in item_id else 0.0
            })

        browser.close()

    items_list.sort(key=lambda x: (x["category"], -x["cost"], x["name"]))
    print(f"Items finales guardados en {OUTPUT_FILE}: {len(items_list)}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(items_list, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    run_items_scraper()
