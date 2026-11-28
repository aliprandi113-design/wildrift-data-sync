import json
import re
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup

URL_ROSTER = "https://leagueoflegends.com"
WIKI_API = "https://leagueoflegends.com"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "es-MX,es;q=0.9"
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

def clean_wiki_text(raw):
    # Limpia plantillas de MediaWiki dejando los valores numéricos visibles
    text = re.sub(r"\{\{as\|([^|}]+)(?:\|[^}]*)?\}\}", r"\1", raw)
    text = re.sub(r"\{\{pp\|([^|}]+)(?:\|[^}]*)?\}\}", r"\1", text)
    text = re.sub(r"\{\{ap\|([^}]+)\}\}", r"\1", text)
    text = re.sub(r"\{\{fd\|([^}]+)\}\}", r"\1", text)
    text = re.sub(r"\{\{tt\|([^|}]+)\|[^}]+\}\}", r"\1", text)
    text = re.sub(r"\{\{sbc\|([^}]+)\}\}", r"\1:", text)
    text = re.sub(r"\{\{cis\|([^|}]+)(?:\|[^}]*)?\}\}", r"\1", text)
    text = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\{\{[^}]+\}\}", "", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"'{2,3}", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def fetch_wr_abilities(champions_list):
    abilities_db = {}
    name_overrides = {
        "monkeyking": "Wukong",
        "nunu": "Nunu & Willump",
        "drmundo": "Dr. Mundo",
        "aurelionsol": "Aurelion Sol",
        "jarvaniv": "Jarvan IV",
        "leesin": "Lee Sin",
        "masteryi": "Master Yi",
        "missfortune": "Miss Fortune",
        "twistedfate": "Twisted Fate",
        "xinzhao": "Xin Zhao",
        "khazix": "Kha'Zix",
        "velkoz": "Vel'Koz",
        "chogath": "Cho'Gath",
        "kaisa": "Kai'Sa"
    }

    for champ in champions_list:
        slug = champ["id"].lower().replace("-", "")
        wiki_name = name_overrides.get(slug, champ["name"])
        page_title = urllib.parse.quote(f"WR:{wiki_name}")
        api_url = f"{WIKI_API}?action=query&prop=revisions&rvprop=content&rvslots=main&titles={page_title}&format=json"

        try:
            req = urllib.request.Request(api_url, headers=HEADERS)
            res = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))
            pages = res.get("query", {}).get("pages", {})
            content = ""
            for p in pages.values():
                revs = p.get("revisions", [])
                if revs:
                    content = revs[0].get("slots", {}).get("main", {}).get("*", "")

            if not content:
                continue

            # Extraemos bloques {{Ability frame ...}} de la página WR:Campeón
            blocks = re.findall(r"\{\{Ability frame(.*?)\n\}\}", content, re.DOTALL)
            parsed_spells = {}
            slot_order = ["P", "Q", "W", "E", "R"]

            for idx, block in enumerate(blocks[:5]):
                slot = slot_order[idx]
                name_m = re.search(r"\|name\s*=\s*(.+)", block)
                desc_m = re.search(r"\|description\s*=\s*(.+?)(?=\n\||\Z)", block, re.DOTALL)
                cd_m = re.search(r"\|cooldown\s*=\s*(.+)", block)
                cost_m = re.search(r"\|cost\s*=\s*(.+)", block)
                dmg_m = re.search(r"\|leveling\s*=\s*(.+?)(?=\n\||\Z)", block, re.DOTALL)

                desc_text = clean_wiki_text(desc_m.group(1)) if desc_m else ""
                lvl_text = clean_wiki_text(dmg_m.group(1)) if dmg_m else ""
                full_desc = f"{desc_text}\n• {lvl_text}".strip() if lvl_text else desc_text

                if full_desc:
                    parsed_spells[slot] = {
                        "name": clean_wiki_text(name_m.group(1)) if name_m else "",
                        "description": full_desc,
                        "cooldown": clean_wiki_text(cd_m.group(1)) if cd_m else "",
                        "cost": clean_wiki_text(cost_m.group(1)) if cost_m else ""
                    }

            if parsed_spells:
                abilities_db[slug] = parsed_spells
        except Exception:
            continue

    with open("abilities_wr.json", "w", encoding="utf-8") as f:
        json.dump(abilities_db, f, ensure_ascii=False, indent=2)
    print(f"Habilidades WR guardadas para {len(abilities_db)} campeones.")

if __name__ == "__main__":
    champs = fetch_wildrift_champions()
    fetch_wr_abilities(champs)
