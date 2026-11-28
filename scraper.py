import json
import ssl
import urllib.request
from bs4 import BeautifulSoup

URL_ROSTER = "https://leagueoflegends.com"
MERAKI_URL = "https://merakianalytics.com"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}
SSL_CTX = ssl._create_unverified_context()

def fetch_wildrift_champions():
    req = urllib.request.Request(URL_ROSTER, headers=HEADERS)
    html = urllib.request.urlopen(req, context=SSL_CTX).read().decode("utf-8")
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

def fetch_abilities_with_numbers(champions_list):
    req = urllib.request.Request(MERAKI_URL, headers=HEADERS)
    meraki_data = json.loads(urllib.request.urlopen(req, timeout=20, context=SSL_CTX).read().decode("utf-8"))

    by_key = {}
    for k, v in meraki_data.items():
        by_key[k.lower()] = v
        by_key[v.get("name", "").lower().replace(" ", "").replace("'", "").replace(".", "")] = v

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
        c_info = by_key.get(lookup) or by_key.get(champ["name"].lower().replace(" ", ""))
        if not c_info:
            continue

        abilities = c_info.get("abilities", {})
        parsed_spells = {}

        for slot in ["P", "Q", "W", "E", "R"]:
            spell_list = abilities.get(slot, [])
            if not spell_list:
                continue

            sp = spell_list[0]
            lines = []
            for eff in sp.get("effects", []):
                desc = eff.get("description", "").strip()
                if desc:
                    lines.append(desc)

                for lvl in eff.get("leveling", []):
                    attr = lvl.get("attribute", "")
                    mods = lvl.get("modifiers", [])
                    parts = []
                    for m in mods:
                        vals = m.get("values", [])
                        units = m.get("units", [])
                        if vals:
                            v_str = "/".join(str(int(x) if float(x).is_integer() else round(float(x), 1)) for x in vals[:4])
                            unit = units[0] if units else ""
                            parts.append(f"{v_str}{unit}")
                    if attr and parts:
                        lines.append(f"• {attr}: {' + '.join(parts)}")

            cd_vals = sp.get("cooldown", {}).get("modifiers", [{}])[0].get("values", []) if sp.get("cooldown") else []
            cd_str = "/".join(str(int(x) if float(x).is_integer() else x) for x in cd_vals[:4]) if cd_vals else ""

            cost_vals = sp.get("cost", {}).get("modifiers", [{}])[0].get("values", []) if sp.get("cost") else []
            cost_str = "/".join(str(int(x)) for x in cost_vals[:4] if x > 0) if cost_vals else ""

            if lines:
                parsed_spells[slot] = {
                    "name": sp.get("name", ""),
                    "description": "\n".join(lines),
                    "cooldown": cd_str,
                    "cost": cost_str
                }

        if parsed_spells:
            abilities_db[lookup] = parsed_spells

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)
    print(f"Habilidades con stats guardadas para {len(abilities_db)} campeones.")

if __name__ == "__main__":
    champs = fetch_wildrift_champions()
    fetch_abilities_with_numbers(champs)
