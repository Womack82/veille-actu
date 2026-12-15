"""Recupere le texte complet de chaque article de articles.json -> txt/<id>.bin (chiffre)

Extraction simple (bibliotheque standard) : paragraphes <p> et intertitres <h2>/<h3>
a l'interieur de <article> (ou de toute la page a defaut), sans menus, pieds de page,
encadres ni formulaires. Met a jour articles.json (champ "tx").

Le site est public : chaque texte est chiffre avec la cle de cle.txt (jamais publiee),
pour que seul l'utilisateur, qui a active cette cle dans l'app, puisse le lire.
Format : b"VA1" + nonce (16 octets) + (JSON compresse zlib) XOR flux HMAC-SHA256(cle_enc, nonce || compteur).
Usage : python textes.py            (traite les articles sans texte)
        python textes.py --test URL (affiche l'extraction d'une page)
"""
import base64, hmac, json, hashlib, os, re, sys, time, zlib, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

DIR = Path(__file__).parent
TXT = DIR / "txt"
TXT.mkdir(exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (compatible; VeilleActu/1.0; lecteur personnel)", "Accept-Language": "fr,en"}
# Cle : variable d'environnement VEILLE_CLE (tache cloud) ou fichier cle.txt (local, jamais publie).
CLE_F = DIR / "cle.txt"
_k = os.environ.get("VEILLE_CLE", "").strip() or (CLE_F.read_text(encoding="utf-8").strip() if CLE_F.exists() else "")
if not _k:
    sys.exit("Pas de cle de lecture (VEILLE_CLE ou cle.txt) : textes non recuperes. Ne pas en creer une nouvelle.")
KEY = base64.urlsafe_b64decode(_k + "=" * (-len(_k) % 4))
KENC = hmac.new(KEY, b"enc", hashlib.sha256).digest()


def chiffre(data):
    nonce = os.urandom(16)
    out = bytearray(len(data))
    for i in range(0, len(data), 32):
        ks = hmac.new(KENC, nonce + (i // 32).to_bytes(4, "big"), hashlib.sha256).digest()
        for j, b in enumerate(data[i:i + 32]):
            out[i + j] = b ^ ks[j]
    return b"VA1" + nonce + bytes(out)


# Sources qui refusent les robots : on ne contourne pas, l'article s'ouvre sur le site.
NO_FETCH = {"Kotaku", "Konbini", "Le Monde"}
SKIP = {"nav", "footer", "aside", "form", "header", "script", "style", "noscript", "figure", "figcaption", "button", "svg", "template", "iframe"}
SKIP_CLASS = re.compile(r"(related|rebound|card-article|recommend|newsletter|share|social|comment|promo|advert|\bad\b|ads-|paywall|teaser|outbrain|taboola|read-more|lire-aussi|a-lire|subscribe|abonne|breadcrumb|caption|credit|signup|sign-up|byline|author|tags)", re.I)
BLOCK = {"p", "h2", "h3", "li", "blockquote"}
VOID = {"br", "img", "hr", "input", "meta", "link", "source", "wbr", "area", "col", "embed", "param", "track"}


class Ex(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.skip, self.art, self.cur, self.tag = [], 0, 0, None, None
        self.all, self.inart = [], []

    def handle_starttag(self, t, attrs):
        if t in VOID:
            return
        a = dict(attrs)
        bad = t in SKIP or bool(SKIP_CLASS.search((a.get("class") or "") + " " + (a.get("id") or ""))) \
            or a.get("aria-hidden") == "true" or a.get("hidden") is not None
        self.stack.append((t, bad, t == "article" or a.get("itemprop") == "articleBody"))
        if bad:
            self.skip += 1
        if self.stack[-1][2]:
            self.art += 1
        if t in BLOCK and not self.skip and self.cur is None:
            self.cur, self.tag = [], t

    def handle_endtag(self, t):
        if t in VOID:
            return
        if not any(x[0] == t for x in self.stack):
            return  # balise fermante orpheline : on l'ignore
        while self.stack:
            tt, bad, art = self.stack.pop()
            if bad:
                self.skip -= 1
            if art:
                self.art -= 1
            if tt == self.tag and self.cur is not None:
                s = re.sub(r"\s+", " ", "".join(self.cur)).strip()
                if s:
                    item = (self.tag if self.tag in ("h2", "h3") else "p", s)
                    self.all.append(item)
                    if self.art:
                        self.inart.append(item)
                self.cur, self.tag = None, None
            if tt == t:
                break

    def handle_data(self, d):
        if self.cur is not None and not self.skip:
            self.cur.append(d)


def extract(raw):
    p = Ex()
    try:
        p.feed(raw)
    except Exception:
        pass
    tot = sum(len(s) for _, s in p.all if len(s) >= 60)
    items = p.inart if sum(len(s) for _, s in p.inart) >= 0.6 * tot else p.all
    out, seen = [], set()
    for k, s in items:
        if s in seen:
            continue
        seen.add(s)
        if k == "p" and (len(s) < 60 and not s.endswith((".", "!", "?", "»", ":"))):
            continue
        if re.search(r"(cookies?|abonnez-vous|inscrivez-vous|newsletter|lire aussi|à lire aussi|sign up|subscribe|©|tous droits|all rights reserved|javascript|lecture automatique|participer au live|participez toujours au live|veuillez réessayer|nous ne publions pas tous les messages)", s, re.I) and len(s) < 220:
            continue
        # suggestions de videos en fin de page (Franceinfo) : "Titre vidéo 1 minute 56"
        if re.search(r"\bvidéo \d+ (minutes?|secondes?)( \d+)?$", s) or s.startswith("vidéo ") or s.endswith(" vidéo"):
            continue
        if re.search(r"privilégier l'affichage des articles de franceinfo", s, re.I):
            continue
        out.append([k, s[:3000]])
    while out and out[-1][0] != "p":
        out.pop()
    return out[:80]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        b = r.read(3_000_000)
        cs = r.headers.get_content_charset() or "utf-8"
    return b.decode(cs, "ignore")


def one(a):
    name = "txt/" + hashlib.sha1(a["u"].encode()).hexdigest()[:14] + ".bin"
    if a["s"] in NO_FETCH:
        return a["u"], ""
    time.sleep(0.4)
    try:
        blocs = extract(get(a["u"]))
    except urllib.error.HTTPError as e:
        # 429 / 5xx : on reessaiera a la prochaine collecte ; 403, 404... : abandon
        return a["u"], (None if e.code == 429 or e.code >= 500 else "")
    except Exception:
        return a["u"], None
    if sum(len(s) for k, s in blocs if k == "p") < 300:
        return a["u"], ""
    raw = zlib.compress(json.dumps({"b": blocs}, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9)
    (DIR / name).write_bytes(chiffre(raw))
    return a["u"], name


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--test":
        for k, s in extract(get(sys.argv[2])):
            print(k.upper(), s[:150])
        return
    AF = DIR / "articles.json"
    doc = json.loads(AF.read_text(encoding="utf-8"))
    todo = [a for a in doc["articles"] if "tx" not in a or (a["tx"] and not (DIR / a["tx"]).exists())]
    with ThreadPoolExecutor(3) as ex:
        res = dict(ex.map(one, todo))
    added = 0
    for a in doc["articles"]:
        if res.get(a["u"]) is not None:
            a["tx"] = res[a["u"]]
            added += bool(a["tx"])
    AF.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    used = {a.get("tx") for a in doc["articles"]}
    removed = 0
    for p in TXT.iterdir():
        if "txt/" + p.name not in used:
            p.unlink()
            removed += 1
    par = {}
    for a in doc["articles"]:
        s = par.setdefault(a["s"], [0, 0])
        s[1] += 1
        s[0] += bool(a.get("tx"))
    print(f"{added} textes ajoutes, {removed} retires")
    print(" ; ".join(f"{k} {v[0]}/{v[1]}" for k, v in par.items()))


if __name__ == "__main__":
    main()
