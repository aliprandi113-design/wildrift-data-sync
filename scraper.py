import json
import urllib.request
from bs4 import BeautifulSoup

URL = "https://wildrift.leagueoflegends.com/es-mx/champions/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "es-MX,es;q=0.9"
}

def fetch_wildrift_champions():
    req = urllib.request.Request(URL, headers=HEADERS)
    html = urllib.request.urlopen(req).read().decode("utf-8")
    soup = BeautifulSoup(html, "html.parser")

    champions_list = []
    seen_slugs = set()

    # Buscamos todos los enlaces que apuntan a /es-mx/champions/<nombre>/
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/champions/" in href and href.rstrip("/") != "/es-mx/champions":
            slug = href.rstrip("/").split("/")[-1]
            if not slug or slug in seen_slugs:
                continue

            # Extraemos el nombre visible y la imagen dentro de la tarjeta
            name = a.get_text(strip=True)
            img = a.find("img")
            img_url = ""
            if img:
                img_url = img.get("src") or img.get("data-src") or ""

            if name:
                seen_slugs.add(slug)
                champions_list.append({
                    "id": slug,
                    "name": name,
                    "imageUrl": img_url
                })

    champions_list.sort(key=lambda x: x["name"])
    print(f"Total campeones encontrados: {len(champions_list)}")

    with open("champions.json", "w", encoding="utf-8") as f:
        json.dump(champions_list, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    fetch_wildrift_champions()

