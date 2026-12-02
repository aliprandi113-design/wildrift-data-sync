import json
import re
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
    "Radiant Virtue": "Virtud Radiante",
    "Kaenic Rookern": "Kaenic Rookern",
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
    "Veil Enchant": "Encantamiento de Velo",
    "Dream Maker": "Creador de Sueños"
}

def infer_category(raw_name, text_l, stats):
    name_l = raw_name.lower()
    if "enchant" in name_l or "dream maker" in name_l:
        return "Encantamientos"
    if any(k in name_l for k in ["boots", "greaves", "steelcaps", "treads"]):
        return "Botas"
    if any(k in text_l for k in ["ally", "allies", "shield power", "heal power", "support"]):
        return "Soporte"
    if (stats["armor"] > 0 or stats["mr"] > 0) and stats["ad"] == 0 and stats["ap"] == 0:
        return "Defensa"
    if stats["ap"] > 0:
        return "Magia"
    if "attack speed" in text_l or "critical" in text_l:
        return "Tirador"
    if "armor penetration" in text_l or "lethality" in text_l:
        return "Asesino"
    return "Peleador"

def parse_item_text(raw_name, full_text):
    lines = [l.strip() for l in full_text.split("\n") if l.strip()]
    stats = {"hp": 0.0, "ad": 0.0, "ap": 0.0, "armor": 0.0, "mr": 0.0, "abilityHaste": 0}
    desc_lines = []
    cost = 0

    for line in lines:
        if line.lower() == raw_name.lower():
            continue
        m_cost = re.match(r"^(?:Gold|Cost)?[:\s]*(\d{3,4})$", line, re.I)
        if m_cost and cost == 0:
            cost = int(m_cost.group(1))
            continue

        m_hp = re.search(r"\+(\d+)\s*(?:Max\s*)?Health", line, re.I)
        m_ad = re.search(r"\+(\d+)\s*Attack\s*Damage", line, re.I)
        m_ap = re.search(r"\+(\d+)\s*Ability\s*Power", line, re.I)
        m_ar = re.search(r"\+(\d+)\s*Armor\b", line, re.I)
        m_mr = re.search(r"\+(\d+)\s*Magic\s*Resist", line, re.I)
        m_ah = re.search(r"\+(\d+)\s*Ability\s*Haste", line, re.I)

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
            desc_lines.append(line)

    return cost, stats, "\n".join(desc_lines)

def run_items_scraper():
    items_list = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        print("Abriendo https://wr-meta.com con Chromium...")
        page.goto("https://wr-meta.com", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4000)

        raw_cards = page.evaluate("""() => {
            const out = [];
            const imgs = document.querySelectorAll('img[alt*="Wild Rift"], img[src*="items"], .item img, [class*="item"] img');
            imgs.forEach(img => {
                const container = img.closest('div, li, tr, article, section') || img.parentElement;
                if (!container) return;
                let name = (img.getAttribute('alt') || '').replace(/Wild Rift/gi, '').replace(/Item/gi, '').trim();
                const heading = container.querySelector('h2, h3, h4, strong, b, [class*="title"], [class*="name"]');
                if (heading && heading.innerText.trim().length > 2) {
                    name = heading.innerText.trim();
                }
                const text = container.innerText || '';
                const src = img.getAttribute('data-src') || img.getAttribute('src') || '';
                if (name && text.length > 15 && text.length < 1500) {
                    out.push({ name, text, src });
                }
            });
            return out;
        }""")

        print(f"Tarjetas detectadas en WR-META: {len(raw_cards)}")

        seen = set()
        for card in raw_cards:
            raw_name = card["name"].split("\n")[0].strip()
            key = raw_name.lower()
            if not raw_name or key in seen or len(raw_name) > 45:
                continue

            cost, stats, description = parse_item_text(raw_name, card["text"])
            icon_url = card["src"]
            if icon_url.startswith("/"):
                icon_url = f"https://wr-meta.com{icon_url}"

            # Filtrar iconos de filtros de estadisticas y componentes sin costo
            if "/icons/stats/" in icon_url or cost == 0:
                continue
            if not description and sum(stats.values()) == 0:
                continue

            seen.add(key)
            category = infer_category(raw_name, card["text"].lower(), stats)
            item_id = re.sub(r"[^a-z0-9_]", "", key.replace(" ", "_"))
            display_name = NAME_TRANSLATIONS.get(raw_name, raw_name)
            ap_mult = 0.30 if "rabadon" in item_id else 0.0

            items_list.append({
                "id": item_id,
                "name": display_name,
                "category": category,
                "cost": cost,
                "iconId": icon_url,
                "stats": stats,
                "description": description,
                "apMultiplier": ap_mult
            })

        browser.close()

    items_list.sort(key=lambda x: (x["category"], -x["cost"], x["name"]))
    print(f"Items finales guardados en {OUTPUT_FILE}: {len(items_list)}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(items_list, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    run_items_scraper()
