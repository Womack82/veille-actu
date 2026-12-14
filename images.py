"""Trouve l'adresse du visuel de chaque article de articles.json (champ im).

Le site public affiche l'image depuis le site du media : on ne copie aucune image.
1. Relit les flux RSS pour trouver l'image de chaque lien (enclosure, media:content, media:thumbnail).
2. A defaut, lit la balise og:image de la page de l'article.
"""
import json, re, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DIR = Path(__file__).parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VeilleActu/1.0"}
MEDIA = "{http://search.yahoo.com/mrss/}"
ATOM = "{http://www.w3.org/2005/Atom}"


def get(url, n=8_000_000):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return r.read(n)


def feed_images():
    m = {}
    for f in json.loads((DIR / "feeds.json").read_text(encoding="utf-8")):
        try:
            root = ET.fromstring(get(f["url"]))
        except Exception:
            continue
        for it in root.findall(".//item") or root.findall(f".//{ATOM}entry"):
            link = (it.findtext("link") or "").strip()
            if not link:
                l = it.find(f"{ATOM}link")
                link = l.get("href", "") if l is not None else ""
            best, bw = "", -1
            for el in it.findall(f"{MEDIA}content") + it.findall(f"{MEDIA}thumbnail") + it.findall("enclosure"):
                u = el.get("url", "")
                if not u or (el.tag == "enclosure" and not el.get("type", "image").startswith("image")):
                    continue
                w = int(el.get("width") or 600)
                score = w if w <= 1200 else 1200 - w / 10
                if score > bw:
                    best, bw = u, score
            if link and best:
                m[link] = best
    return m


def og_image(url):
    try:
        h = get(url, 400_000).decode("utf-8", "ignore")
    except Exception:
        return ""
    for pat in (r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image'):
        mm = re.search(pat, h)
        if mm:
            return mm.group(1).replace("&amp;", "&")
    return ""


def fetch(a, imap):
    src = (imap.get(a["u"]) or og_image(a["u"])).strip()
    return a["u"], src if src.startswith("https://") else ""


def main():
    AF = DIR / "articles.json"
    doc = json.loads(AF.read_text(encoding="utf-8"))
    todo = [a for a in doc["articles"] if not str(a.get("im", "")).startswith("https://") and a.get("im") != ""]
    imap = feed_images() if todo else {}
    with ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(lambda a: fetch(a, imap), todo))
    for a in doc["articles"]:
        if a["u"] in res:
            a["im"] = res[a["u"]]
    AF.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ok = sum(1 for a in doc["articles"] if a.get("im"))
    print(f"{len(res)} visuels cherches, {ok}/{len(doc['articles'])} articles illustres")


if __name__ == "__main__":
    main()
