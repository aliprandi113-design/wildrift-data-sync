import json
import re
import urllib.request
from bs4 import BeautifulSoup

URL_ROSTER = "https://leagueoflegends.com"
CDRAGON_BASE = "https://communitydragon.org"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def fetch_wildrift_champions():
    req = urllib.request.Request(URL_ROSTER, headers=HEADERS)
    html = urllib.request.urlopen(req).read().decode("utf-8")
    soup = BeautifulSoup(html, "html.parser")

    champions_list = []
    seen_slugs = set()

    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/champions/" in href and href.rstrip("/") != "/es-mx/champions":
            slug = href.rstrip("/").split("/")[-1]
            if not slug or slug in seen_slugs:
                continue

            name = a.get_text(strip=True)
            img = a.find("img")
            img_url = (img.get("src") or img.get("data-src") or "") if img else ""

            if name:
                seen_slugs.add(slug)
                champions_list.append({
                    "id": slug,
                    "name": name,
                    "imageUrl": img_url
                })

    champions_list.sort(key=lambda x: x["name"])
    with open("champions.json", "w", encoding="utf-8") as f:
        json.dump(champions_list, f, ensure_ascii=False, indent=2)
    print(f"Roster guardado: {len(champions_list)} campeones.")
    return champions_list

def clean_cdragon_desc(raw_desc):
    # Convierte etiquetas de CDragon a texto legible manteniendo números y porcentajes
    text = re.sub(r"<br\s*/?>", "\n", raw_desc, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    # Limpia marcadores @Var@ dejando solo el nombre o eliminando llaves vacías
    text = re.sub(r"@[^@]+@", "", text)
    text = re.sub(r"\(\s*\+?\s*\)", "", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text

def fetch_cdragon_abilities(champions_list):
    # Descargamos el resumen oficial de campeones en español de Community Dragon
    summary_url = f"{CDRAGON_BASE}/champion-summary.json"
    req = urllib.request.Request(summary_url, headers=HEADERS)
    summary = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))

    alias_to_id = {}
    for item in summary:
        cid = item.get("id", -1)
        alias = item.get("alias", "").lower()
        name = item.get("name", "").lower()
        if cid > 0:
            alias_to_id[alias] = cid
            alias_to_id[name] = cid

    slug_overrides = {
        "wukong": "monkeyking",
        "bardo": "bard",
        "maestroyi": "masteryi",
        "nunuandwillump": "nunu"
    }

    abilities_db = {}
    for champ in champions_list:
        raw_slug = champ["id"].lower().replace("-", "")
        lookup = slug_overrides.get(raw_slug, raw_slug)
        cid = alias_to_id.get(lookup) or alias_to_id.get(champ["name"].lower())
        if not cid:
            continue

        try:
            champ_url = f"{CDRAGON_BASE}/champions/{cid}.json"
            c_req = urllib.request.Request(champ_url, headers=HEADERS)
            c_data = json.loads(urllib.request.urlopen(c_req, timeout=10).read().decode("utf-8"))

            parsed_spells = {}
            passive = c_data.get("passive", {})
            if passive:
                parsed_spells["P"] = {
                    "name": passive.get("name", ""),
                    "description": clean_cdragon_desc(passive.get("description", "")),
                    "cooldown": "",
                    "cost": ""
                }

            for sp in c_data.get("spells", []):
                key = sp.get("spellKey", "").upper()
                if key not in ["Q", "W", "E", "R"]:
                    continue

                # Extraemos los coeficientes reales (AD, AP, HP, etc.)
                coeffs = sp.get("coefficients", {})
                scaling_notes = []
                for k, v in coeffs.items():
                    if isinstance(v, (int, float)) and v > 0:
                        pct = int(round(v * 100)) if v <= 5 else int(round(v))
                        label = "AP" if "ap" in k.lower() else ("AD" if "ad" in k.lower() else k)
                        scaling_notes.append(f"+{pct}% {label}")

                # Extraemos los montos base por nivel (effectAmounts)
                effects = sp.get("effectAmounts", {})
                lvl_values = []
                for eff_name, arr in effects.items():
                    if isinstance(arr, list) and len(arr) >= 5:
                        # Tomamos niveles 1 a 4 (Wild Rift usa 4 niveles en habilidades básicas)
                        vals = [str(int(x) if float(x).is_integer() else round(float(x), 1)) for x in arr[1:5] if x != 0]
                        if len(set(vals)) > 1:
                            lvl_values.append("/".join(vals))

                base_desc = clean_cdragon_desc(sp.get("description", ""))
                stats_line = []
                if lvl_values:
                    stats_line.append(f"Valores por nivel: {' | '.join(lvl_values[:3])}")
                if scaling_notes:
                    stats_line.append(f"Escalado: {', '.join(scaling_notes)}")

                full_desc = base_desc
                if stats_line:
                    full_desc += "\n\n• " + "\n• ".join(stats_line)

                cd_list = sp.get("cooldownCoefficients", [])
                cd_str = "/".join(str(int(x) if float(x).is_integer() else x) for x in cd_list[:4]) if cd_list else ""

                cost_list = sp.get("costCoefficients", [])
                cost_str = "/".join(str(int(x)) for x in cost_list[:4] if x > 0) if cost_list else ""

                parsed_spells[key] = {
                    "name": sp.get("name", ""),
                    "description": full_desc,
                    "cooldown": cd_str,
                    "cost": cost_str
                }

            if parsed_spells:
                abilities_db[lookup] = parsed_spells
        except Exception as e:
            print(f"Error en {lookup}: {e}")
            continue

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)
    print(f"Habilidades guardadas para {len(abilities_db)} campeones.")

if __name__ == "__main__":
    champs = fetch_wildrift_champions()
    fetch_cdragon_abilities(champs)
