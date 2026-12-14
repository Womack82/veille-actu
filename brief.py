"""brief_src.json (points avec "i" = index dans nouveaux.json, ou "u"/"s" directs) -> matin.json"""
import json
from pathlib import Path

DIR = Path(__file__).parent
src = json.loads((DIR / "brief_src.json").read_text(encoding="utf-8"))
arts = json.loads((DIR / "nouveaux.json").read_text(encoding="utf-8"))
for sec in src["sections"]:
    for p in sec["points"]:
        if "i" in p:
            a = arts[p.pop("i")]
            p.setdefault("u", a["lien"])
            p.setdefault("s", a["source"])
(DIR / "matin.json").write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
print("matin.json OK :", src["date"], sum(len(s["points"]) for s in src["sections"]), "points")
