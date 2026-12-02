import json
import re
import time
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

OUTPUT_FILE = "items_wr.json"
WIKI_URL = "https://wiki.leagueoflegends.com/en-us/WR:Wild_Rift"
BASE_URL = "https://wiki.leagueoflegends.com/en-us/WR:Item"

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
    "Amaranth's Twinguard": "Guardia Gemela de Amaranto",
    "Mantle of the Twelfth Hour": "Manto de la Duodécima Hora",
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
    "Dawnshroud": "Sudario del Alba",
    "Harmonic Echo": "Eco Armónico",
    "Ardent Censer": "Pebetero Ardiente",
    "Staff of Flowing Waters": "Báculo de Aguas Fluidas",
    "Protector's Vow": "Promesa del Protector",
    "Zeke's Convergence": "Convergencia de Zeke",
    "Imperial Mandate": "Mandato Imperial",
    "Yordle Trap": "Trampa Yordle",
    "Ixtali Seedjar": "Semillero de Ixtal",
    "Radiant Virtue": "Virtud Radiante",
    "Kaenic Rookern": "Rookern Kaénico",
    "Boots of Mana": "Botas de Maná",
    "Boots of Dynamism": "Botas de Dinamismo",
    "Plated Steelcaps": "Punteras de Acero Revestidas",
    "Mercury's Treads": "Botas de Mercurio",
    "Berserker's Greaves": "Grebas de Berserker",
    "Ionian Boots of Lucidity": "Botas Jonias de la Lucidez",
    "Gluttonous Greaves": "Grebas Glotonas",
    "Stasis Enchant": "Encantamiento de Estasis",
    "Protobelt Enchant": "Encantamiento de Protocinturón",
    "Gargoyle Stoneplate": "Encantamiento de Gárgola",
    "Quicksilver Sash": "Encantamiento de Fajín",
    "Locket of the Iron Solari": "Encantamiento de Relicario",
    "Meteor Enchant": "Encantamiento de Meteoro",
    "Magnetron Enchant": "Encantamiento de Magnetrón",
    "Veil Enchant": "Encantamiento de Velo",
    "Repulsor Enchant": "Encantamiento Repulsor",
    "Dream Maker": "Creador de Sueños"
}

def infer_category(raw_name, tier_name, text_l, stats):
    name_l = raw_name.lower()
    tier_l = tier_name.lower()
    if "enchant" in name_l or "enchant" in tier_l or "dream maker" in name_l:
        return "Encantamientos"
    if "boot" in tier_l or any(k in name_l for k in ["boots", "greaves", "steelcaps", "treads", "crushers", "shoes", "advance", "lucidity"]):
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

def parse_item_page(url, raw_name, tier_name, icon_url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    }
    resp = requests.get(url, headers=headers, timeout=15)
    soup = BeautifulSoup(resp.text, "html.parser")

    infobox = soup.select_one(".infobox, .portable-infobox")
    stats = {
        "hp": 0.0,
        "mana": 0.0,
        "ad": 0.0,
        "ap": 0.0,
        "armor": 0.0,
        "mr": 0.0,
        "abilityHaste": 0,
        "attackSpeed": 0.0,
        "critChance": 0.0,
        "moveSpeed": 0.0
    }
    cost = 0
    desc_lines = []
    recipe = []

    if infobox:
        # 1. Extraer Estadísticas (Stats)
        for row in infobox.select(".pi-data, tr"):
            text = row.get_text(" ", strip=True)
            
            # Costo
            if "Cost" in text or "Gold" in text:
                m_cost = re.search(r"\b(\d{3,4})\b", text)
                if m_cost and cost == 0:
                    cost = int(m_cost.group(1))

            # Stats numéricos
            m_hp = re.search(r"\+(\d+)\s*(?:Max\s*)?Health", text, re.I)
            m_mana = re.search(r"\+(\d+)\s*(?:Max\s*)?Mana", text, re.I)
            m_ad = re.search(r"\+(\d+)\s*Attack\s*Damage", text, re.I)
            m_ap = re.search(r"\+(\d+)\s*Ability\s*Power", text, re.I)
            m_ar = re.search(r"\+(\d+)\s*Armor\b", text, re.I)
            m_mr = re.search(r"\+(\d+)\s*Magic\s*Resist", text, re.I)
            m_ah = re.search(r"\+(\d+)\s*Ability\s*Haste", text, re.I)
            m_as = re.search(r"\+(\d+(?:\.\d+)?)%\s*Attack\s*Speed", text, re.I)
            m_crit = re.search(r"\+(\d+(?:\.\d+)?)%\s*Critical", text, re.I)
            m_ms = re.search(r"\+(\d+(?:\.\d+)?)%?\s*Move(?:ment)?\s*Speed", text, re.I)

            if m_hp: stats["hp"] = float(m_hp.group(1))
            if m_mana: stats["mana"] = float(m_mana.group(1))
            if m_ad: stats["ad"] = float(m_ad.group(1))
            if m_ap: stats["ap"] = float(m_ap.group(1))
            if m_ar: stats["armor"] = float(m_ar.group(1))
            if m_mr: stats["mr"] = float(m_mr.group(1))
            if m_ah: stats["abilityHaste"] = int(m_ah.group(1))
            if m_as: stats["attackSpeed"] = float(m_as.group(1))
            if m_crit: stats["critChance"] = float(m_crit.group(1))
            if m_ms: stats["moveSpeed"] = float(m_ms.group(1))

            # Pasivas / Activas (solo texto de juego dentro de la infobox)
            if any(k in text for k in ["PASSIVE", "ACTIVE", "UNIQUE", "Passive", "Active", "Unique"]):
                # Limpiar espacios dobles y evitar duplicados
                clean_effect = re.sub(r"\s+", " ", text).strip()
                if clean_effect not in desc_lines and len(clean_effect) > 10:
                    desc_lines.append(clean_effect)

        # 2. Extraer Receta (Builds from)
        for a in infobox.select('a[href*="/en-us/WR:"]'):
            item_title = a.get("title", "").replace("WR:", "").strip()
            if item_title and item_title != raw_name and item_title not in recipe:
                if "Item" not in item_title and "Gold" not in item_title:
                    recipe.append(item_title)

    full_desc = "\n".join(desc_lines)
    category = infer_category(raw_name, tier_name, full_desc.lower(), stats)

    return {
        "id": re.sub(r"[^a-z0-9]+", "_", raw_name.lower()).strip("_"),
        "name": NAME_TRANSLATIONS.get(raw_name, raw_name),
        "name_en": raw_name,
        "tier": tier_name,
        "category": category,
        "cost": cost,
        "icon": icon_url,
        "stats": stats,
        "description": full_desc,
        "recipe": recipe
    }

def run_items_scraper():
    items_list = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        print(f"Abriendo {WIKI_URL}...")
        page.goto(WIKI_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)

        # Extraer todos los enlaces e iconos organizados por sección (Basic, Mid tier, Upgraded, Boots)
        raw_entries = page.evaluate("""() => {
            const results = [];
            const seen = new Set();
            let currentTier = '';
            let stopReading = false;

            const elements = document.querySelectorAll('#mw-content-text h2, #mw-content-text h3, #mw-content-text dt, #mw-content-text a[href*="/en-us/WR:"]');
            elements.forEach(el => {
if (stopReading) return;
const tag = el.tagName;
if (tag === 'H2' || tag === 'H3' || tag === 'DT') {
const title = el.innerText.trim();
const titleL = title.toLowerCase();
// Detener cuando llegamos a modos especiales, eliminados o referencias
if (titleL.includes('special game mode') || titleL.includes('removed items') || titleL.includes('exclusive items') || titleL.includes('references')) {
if (results.length > 20) stopReading = true;
return;
}
if (titleL.includes('basic items')) currentTier = 'Básico';
else if (titleL.includes('mid tier items')) currentTier = 'Intermedio';
else if (titleL.includes('upgraded items')) currentTier = 'Mejorado';
else if (titleL.includes('boots')) currentTier = 'Botas';
else if (titleL.includes('trinkets')) currentTier = 'Centinelas';
return;
}
if (!currentTier) return;
const href = el.getAttribute('href');
const img = el.querySelector('img');
if (!href || !img) return;
// Limpiar nombre desde la URL (/en-us/WR:Trinity_Force -> Trinity Force)
const rawName = decodeURIComponent(href.split('/en-us/WR:')[1] || '').replace(/_/g, ' ').trim();
if (!rawName || seen.has(rawName) || rawName === 'Item') return;
seen.add(rawName);
let iconSrc = img.getAttribute('src') || '';
if (iconSrc.startsWith('/')) {
iconSrc = 'https://wiki.leagueoflegends.com' + iconSrc;
}
// Obtener imagen en resolución completa quitando /thumb/ y /40px-...
iconSrc = iconSrc.replace('/thumb/', '/').replace(/\/\d+px-[^\/]+$/, '');
results.push({
name: rawName,
tier: currentTier,
url: 'https://wiki.leagueoflegends.com' + href,
icon: iconSrc
});
});
return results;
}""")
browser.close()
print(f"Se encontraron {len(raw_entries)} ítems activos. Extrayendo detalles técnicos...")
for idx, entry in enumerate(raw_entries, 1):
try:
print(f"[{idx}/{len(raw_entries)}] Procesando: {entry['name']} ({entry['tier']})")
item_data = parse_item_page(entry["url"], entry["name"], entry["tier"], entry["icon"])
items_list.append(item_data)
time.sleep(0.2) # Pausa breve para no saturar el servidor de la Wiki
except Exception as e:
print(f"Error procesando {entry['name']}: {e}")
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
json.dump(items_list, f, ensure_ascii=False, indent=2)
print(f"¡Listo! Se guardaron {len(items_list)} ítems en {OUTPUT_FILE}.")
if name == "main":
run_items_scraper()
