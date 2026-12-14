"""Fusionne nouveaux.json + classif.txt dans articles.json (fichier publie avec l'app).

classif.txt : une ligne par article retenu, champs separes par le signe paragraphe (U+00A7)
  index | theme | region | importance(1-5) | groupe | [titre FR] | [resume FR]
Titre/resume FR seulement pour les articles en anglais (traduction).
Un index absent de classif.txt = article ignore.
"""
import json, hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta

SEP = "§"


def court(s, n=170):
    s = s.strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"

DIR = Path(__file__).parent
arts = json.loads((DIR / "nouveaux.json").read_text(encoding="utf-8"))
out = []
for line in (DIR / "classif.txt").read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    f = [x.strip() for x in line.split(SEP)] + [""] * 7
    a = arts[int(f[0])]
    o = {"t": f[5] or a["titre"], "r": court(f[6] or a["resume"]), "u": a["lien"],
         "s": a["source"], "d": a["date"], "th": f[1], "rg": f[2], "i": int(f[3]),
         "id": hashlib.sha1(a["lien"].encode()).hexdigest()[:14]}
    o["t"] = o["t"].replace(" | ", " : ").replace("&#8217;", "’")
    if f[4]:
        o["g"] = f[4]
    if a["langue"] != "fr":
        o["en"] = True
        o["to"] = a["titre"]
    out.append(o)
now = datetime.now(timezone.utc)
# fusion avec articles.json existant, on garde 3 jours
AF = DIR / "articles.json"
old = json.loads(AF.read_text(encoding="utf-8"))["articles"] if AF.exists() else []
liens = {o["u"] for o in out}
anc = {o["u"]: o for o in old}
for o in out:  # garder visuel et texte deja recuperes
    for k in ("im", "tx"):
        if k in anc.get(o["u"], {}):
            o[k] = anc[o["u"]][k]
lim = (now - timedelta(days=3)).isoformat()
keep = [o for o in old if o["u"] not in liens and o["d"] >= lim[:16]]
allx = sorted(out + keep, key=lambda o: o["d"], reverse=True)
doc = {"maj": now.isoformat(timespec="seconds"), "articles": allx}
AF.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{len(out)} nouveaux + {len(keep)} gardes = {len(allx)} articles -> articles.json ({AF.stat().st_size} octets)")
