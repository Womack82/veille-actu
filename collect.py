"""Collecteur de flux RSS pour l'app Veille actu.

Usage : python collect.py [heures]   (par defaut : 8)
Ecrit nouveaux.json : articles publies dans les N dernieres heures,
pas encore vus (seen.json garde les liens deja traites 10 jours).
"""
import json, sys, time, re, html, urllib.request, email.utils
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timezone, timedelta

DIR = Path(__file__).parent
FEEDS = json.loads((DIR / "feeds.json").read_text(encoding="utf-8"))
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 8
SEEN_F = DIR / "seen.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VeilleActu/1.0"}


def text(el, *names):
    for n in names:
        f = el.find(n)
        if f is not None and (f.text or "").strip():
            return f.text.strip()
    return ""


def clean(s, n=400):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n]


def parse_date(s):
    if not s:
        return None
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def fetch(feed):
    req = urllib.request.Request(feed["url"], headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        root = ET.fromstring(r.read())
    atom = "{http://www.w3.org/2005/Atom}"
    items = root.findall(".//item") or root.findall(f".//{atom}entry")
    out = []
    for it in items:
        link = text(it, "link")
        if not link:
            l = it.find(f"{atom}link")
            link = l.get("href") if l is not None else ""
        out.append({
            "titre": clean(text(it, "title", f"{atom}title"), 300),
            "resume": clean(text(it, "description", f"{atom}summary", f"{atom}content")),
            "lien": link.strip(),
            "date": parse_date(text(it, "pubDate", f"{atom}updated", f"{atom}published",
                                    "{http://purl.org/dc/elements/1.1/}date")),
            "source": feed["source"], "langue": feed["langue"],
            "rubrique": feed.get("rubrique", ""),
        })
    return out


def main():
    seen = json.loads(SEEN_F.read_text()) if SEEN_F.exists() else {}
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=HOURS)
    news, report = [], []
    for f in FEEDS:
        try:
            items = fetch(f)
            n = 0
            for a in items:
                if not a["lien"].startswith("https://") or a["lien"] in seen:
                    continue
                if a["date"] and a["date"] < cutoff:
                    continue
                d = a["date"] or now
                a["date"] = d.isoformat(timespec="minutes")
                seen[a["lien"]] = now.isoformat()
                news.append(a)
                n += 1
            report.append(f"OK  {f['source']} / {f.get('rubrique','')}: {len(items)} items, {n} nouveaux")
        except Exception as e:
            report.append(f"ERR {f['source']} / {f.get('rubrique','')}: {e}")
    # oublier les liens vus il y a plus de 10 jours
    lim = (now - timedelta(days=10)).isoformat()
    seen = {k: v for k, v in seen.items() if v > lim}
    SEEN_F.write_text(json.dumps(seen))
    (DIR / "nouveaux.json").write_text(json.dumps(news, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(report))
    print(f"TOTAL nouveaux: {len(news)} -> nouveaux.json")


if __name__ == "__main__":
    main()
