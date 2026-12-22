import os
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

WIKI_CATEGORY_URL = "https://leagueoflegends.com"
BASE_URL = "https://leagueoflegends.com"

# Mapeo de clave limpia -> palabras clave del nombre de archivo en la wiki
TARGET_ICONS = {
    "ic_stat_hp": ["Health_icon.png", "Health_colored_icon.png", "Health.png"],
    "ic_stat_ad": ["Attack_damage.png", "Attack_damage_colored_icon.png", "Attack_damage_icon.png"],
    "ic_stat_ap": ["Ability_power.png", "Ability_power_colored_icon.png", "Ability_power_icon.png"],
    "ic_stat_armor": ["Armor_colored_icon.png", "Armor_icon.png"],
    "ic_stat_mr": ["Magic_resistance_colored_icon.png", "Magic_resistance_icon.png"],
    "ic_stat_ah": ["Ability_haste_colored_icon.png", "Ability_haste_icon.png", "Cooldown_reduction_icon.png"],
    "ic_stat_as": ["Attack_speed_colored_icon.png", "Attack_speed_icon.png"],
    "ic_stat_crit": ["Critical_strike_chance_colored_icon.png", "Critical_strike_chance_icon.png", "Critical_strike_damage_icon.png"],
    "ic_stat_vamp": ["Omnivamp_colored_icon.png", "Omnivamp_icon.png", "Physical_vamp_icon.png"],
    "ic_stat_lifesteal": ["Life_steal_colored_icon.png", "Life_steal_icon.png"],
    "ic_stat_armor_pen": ["Armor_penetration_colored_icon.png", "Armor_penetration_icon.png"],
    "ic_stat_magic_pen": ["Magic_penetration_colored_icon.png", "Magic_penetration_icon.png"],
    "ic_stat_mana": ["Mana_colored_icon.png", "Mana_icon.png"],
    "ic_stat_mana_regen": ["Mana_regeneration_colored_icon.png", "Mana_regeneration_icon.png"],
    "ic_stat_hp_regen": ["Health_regeneration_colored_icon.png", "Health_regeneration_icon.png"],
    "ic_stat_ms": ["Movement_speed_colored_icon.png", "Movement_speed_icon.png"],
    "ic_stat_tenacity": ["Tenacity_colored_icon.png", "Tenacity_icon.png"],
    "ic_stat_heal_shield": ["Heal_and_shield_power_colored_icon.png", "Heal_and_shield_power_icon.png"],
}

OUTPUT_DIRS = ["assets/stat_icons"]
if os.path.isdir("app/src/main/res/drawable"):
    OUTPUT_DIRS.append("app/src/main/res/drawable")

for d in OUTPUT_DIRS:
    os.makedirs(d, exist_ok=True)

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) WildRiftBuilderBot/1.0"
}

print(f"Conectando a {WIKI_CATEGORY_URL}...")
resp = requests.get(WIKI_CATEGORY_URL, headers=headers, timeout=20)
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "html.parser")

# Extraer todas las imágenes de la galería de la categoría
available_images = {}
for img in soup.select(".gallerybox img, #mw-category-media img"):
    src = img.get("src") or ""
    if not src:
        continue
    # Convertir URL de miniatura (/images/thumb/x/xy/Archivo.png/120px-Archivo.png) a PNG original (/images/x/xy/Archivo.png)
    full_src = urljoin(BASE_URL, src)
    full_src = re.sub(r"/thumb/([^/]+/[^/]+/[^/]+)/\d+px-[^/]+$", r"/\1", full_src)
    filename = full_src.split("/")[-1].split("?")[0]
    available_images[filename] = full_src

print(f"Encontrados {len(available_images)} assets en la categoría.")

downloaded = 0
for out_name, candidates in TARGET_ICONS.items():
    chosen_url = None
    for cand in candidates:
        if cand in available_images:
            chosen_url = available_images[cand]
            break

    if not chosen_url:
        print(f"[AVISO] No se encontró candidato para {out_name}")
        continue

    img_resp = requests.get(chosen_url, headers=headers, timeout=20)
    if img_resp.status_code == 200:
        for d in OUTPUT_DIRS:
            out_path = os.path.join(d, f"{out_name}.png")
            with open(out_path, "wb") as f:
                f.write(img_resp.content)
        downloaded += 1
        print(f"[OK] {out_name}.png <- {chosen_url}")
    else:
        print(f"[ERROR] HTTP {img_resp.status_code} al bajar {chosen_url}")

print(f"Sincronización finalizada: {downloaded}/{len(TARGET_ICONS)} íconos descargados.")
