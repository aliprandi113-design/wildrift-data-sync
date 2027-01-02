import json
import os
import re
import urllib.request
from bs4 import BeautifulSoup

WIKI_RUNES_URL = "https://leagueoflegends.com"
DDRAGON_VERSIONS_URL = "https://leagueoflegends.com"

# Mapeo oficial de ramas de Wild Rift a español
BRANCH_MAP = {
    "Domination": "Dominación",
    "Precision": "Precisión",
    "Resolve": "Valor",
    "Inspiration": "Brujería",
    "Sorcery": "Brujería",
}

# Catálogo base sincronizable con nombres, subtítulos e iconPaths oficiales de Wild Rift
# El scraper actualiza automáticamente las descripciones y valores numéricos desde la Wiki
KNOWN_WR_RUNES = [
    # --- RUNAS CLAVE (tier = 0) ---
    {"id": "electrocute", "en": "Electrocute", "name": "Electrocutar", "subtitle": "Daño explosivo", "branch": "Dominación", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Domination/Electrocute/Electrocute.png"},
    {"id": "dark_harvest", "en": "Dark Harvest", "name": "Cosecha Oscura", "subtitle": "Ejecución y escalado de almas", "branch": "Dominación", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Domination/DarkHarvest/DarkHarvest.png"},
    {"id": "hail_of_blades", "en": "Hail of Blades", "name": "Lluvia de Espadas", "subtitle": "Ráfaga de velocidad de ataque", "branch": "Dominación", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Domination/HailOfBlades/HailOfBlades.png"},
    {"id": "conqueror", "en": "Conqueror", "name": "Conquistador", "subtitle": "Acumulación de daño adaptable", "branch": "Precisión", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Precision/Conqueror/Conqueror.png"},
    {"id": "lethal_tempo", "en": "Lethal Tempo", "name": "Compás Letal", "subtitle": "Velocidad de ataque", "branch": "Precisión", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Precision/LethalTempo/LethalTempoTemp.png"},
    {"id": "fleet_footwork", "en": "Fleet Footwork", "name": "Sobre la Marcha", "subtitle": "Curación y velocidad de movimiento", "branch": "Precisión", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Precision/FleetFootwork/FleetFootwork.png"},
    {"id": "empowerment", "en": "Empowerment", "name": "Potenciación", "subtitle": "Amplifica el daño recibido", "branch": "Precisión", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Precision/PressTheAttack/PressTheAttack.png"},
    {"id": "grasp_of_the_undying", "en": "Grasp of the Undying", "name": "Agarre del Perpetuo", "subtitle": "Vida máxima y daño mágico", "branch": "Valor", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Resolve/GraspOfTheUndying/GraspOfTheUndying.png"},
    {"id": "guardian", "en": "Guardian", "name": "Protector", "subtitle": "Escudo y celeridad para aliados", "branch": "Valor", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Resolve/Guardian/Guardian.png"},
    {"id": "summon_aery", "en": "Summon Aery", "name": "Invocación: Aery", "subtitle": "Daño o escudo periódico", "branch": "Brujería", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Sorcery/SummonAery/SummonAery.png"},
    {"id": "arcane_comet", "en": "Arcane Comet", "name": "Cometa Arcano", "subtitle": "Proyectil de daño en área", "branch": "Brujería", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Sorcery/ArcaneComet/ArcaneComet.png"},
    {"id": "phase_rush", "en": "Phase Rush", "name": "Irrupción de Fase", "subtitle": "Velocidad de movimiento y resistencia", "branch": "Brujería", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Sorcery/PhaseRush/PhaseRush.png"},
    {"id": "glacial_augment", "en": "Glacial Augment", "name": "Soberano del Hielo", "subtitle": "Ralentización en área", "branch": "Brujería", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Inspiration/GlacialAugment/GlacialAugment.png"},
    {"id": "first_strike", "en": "First Strike", "name": "Primer Golpe", "subtitle": "Daño verdadero y oro adicional", "branch": "Brujería", "slotType": "Clave", "tier": 0, "iconPath": "perk-images/Styles/Inspiration/FirstStrike/FirstStrike.png"},
]

def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "WildRiftBuilder-SyncBot/1.0"}
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def scrape_wiki_descriptions() -> dict:
    """Extrae las descripciones y valores numéricos actuales desde la Wiki oficial de Wild Rift."""
    descriptions = {}
    try:
        html = fetch_html(WIKI_RUNES_URL)
        soup = BeautifulSoup(html, "html.parser")
        for row in soup.select("table tr"):
            cols = row.find_all(["td", "th"])
            if len(cols) >= 2:
                rune_title = cols[0].get_text(" ", strip=True)
                desc_text = re.sub(r"\s+", " ", cols[1].get_text(" ", strip=True))
                if rune_title and len(desc_text) > 15:
                    descriptions[rune_title.lower()] = desc_text
    except Exception as e:
        print(f"[WARN] No se pudo consultar la Wiki: {e}")
    return descriptions

def main():
    wiki_descs = scrape_wiki_descriptions()
    output = []

    for r in KNOWN_WR_RUNES:
        en_key = r["en"].lower()
        # Si la Wiki tiene una descripción actualizada, la adjuntamos o sincronizamos
        synced_desc = wiki_descs.get(en_key, "")
        output.append({
            "id": r["id"],
            "name": r["name"],
            "subtitle": r["subtitle"],
            "description": synced_desc if synced_desc else f"Runa {r['name']} ({r['branch']})",
            "iconPath": r["iconPath"],
            "branch": r["branch"],
            "slotType": r["slotType"],
            "tier": r["tier"]
        })

    out_path = os.path.join(os.path.dirname(__file__), "..", "runes_wr.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"[OK] runes_wr.json actualizado con {len(output)} runas.")

if __name__ == "__main__":
    main()
