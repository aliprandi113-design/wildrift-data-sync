import json
import re
import cloudscraper
from bs4 import BeautifulSoup

OUTPUT_FILE = "items_wr.json"
URL = "https://wildriftfire.com"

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

def main():
    scraper = cloudscraper.create_scraper()
    html = scraper.get(URL, timeout=20).text
    soup = BeautifulSoup(html, "html.parser")

    items_list = []
    seen = set()

    for block in soup.select("[data-name]"):
        raw_name = block.get("data-name", "").strip()
        if not raw_name or raw_name in seen:
            continue
        seen.add(raw_name)

        cost_str = re.sub(r"[^0-9]", "", block.get("data-cost", "0"))
        cost = int(cost_str) if cost_str else 0

        img = block.select_one("img")
        icon_url = img.get("data-src") or img.get("src") or "" if img else ""
        if icon_url.startswith("/"):
            icon_url = f"https://wildriftfire.com{icon_url}"

        text_lines = [line.strip() for line in block.get_text("\n").split("\n") if line.strip()]
        stats = {"hp": 0.0, "ad": 0.0, "ap": 0.0, "armor": 0.0, "mr": 0.0, "abilityHaste": 0}
        desc_lines = []

        for line in text_lines:
            if line.lower() == raw_name.lower() or line == str(cost):
                continue
            m_hp = re.search(r"\+(\d+)\s*Max Health", line, re.I)
            m_ad = re.search(r"\+(\d+)\s*Attack Damage", line, re.I)
            m_ap = re.search(r"\+(\d+)\s*Ability Power", line, re.I)
            m_ar = re.search(r"\+(\d+)\s*Armor", line, re.I)
            m_mr = re.search(r"\+(\d+)\s*Magic Resist", line, re.I)
            m_ah = re.search(r"\+(\d+)\s*Ability Haste", line, re.I)
            if m_hp: stats["hp"] = float(m_hp.group(1))
            elif m_ad: stats["ad"] = float(m_ad.group(1))
            elif m_ap: stats["ap"] = float(m_ap.group(1))
            elif m_ar: stats["armor"] = float(m_ar.group(1))
            elif m_mr: stats["mr"] = float(m_mr.group(1))
            elif m_ah: stats["abilityHaste"] = int(m_ah.group(1))
            else:
                desc_lines.append(line)

        cat_raw = block.get("data-category", "").lower()
        name_l = raw_name.lower()
        if "enchant" in name_l or "enchant" in cat_raw:
            category = "Encantamientos"
        elif any(k in name_l for k in ["boots", "greaves", "steelcaps", "treads"]) or "boot" in cat_raw:
            category = "Botas"
        elif "support" in cat_raw:
            category = "Soporte"
        elif "defense" in cat_raw or ((stats["armor"] > 0 or stats["mr"] > 0) and stats["ad"] == 0 and stats["ap"] == 0):
            category = "Defensa"
        elif "magic" in cat_raw or stats["ap"] > 0:
            category = "Magia"
        elif "marksman" in cat_raw:
            category = "Tirador"
        elif "assassin" in cat_raw:
            category = "Asesino"
        else:
            category = "Peleador"

        if cost < 1000 and category != "Botas":
            continue

        item_id = re.sub(r"[^a-z0-9_]", "", raw_name.lower().replace(" ", "_"))
        items_list.append({
            "id": item_id,
            "name": NAME_TRANSLATIONS.get(raw_name, raw_name),
            "category": category,
            "cost": cost,
            "iconId": icon_url,
            "stats": stats,
            "description": "\n".join(desc_lines),
            "apMultiplier": 0.30 if "rabadon" in item_id else 0.0
        })

    print(f"Total items extraidos: {len(items_list)}")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(items_list, f, ensure_ascii=False, indent=2)

main()
