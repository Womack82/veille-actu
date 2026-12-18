"""Repere les articles qui parlent sans doute du meme evenement sans etre dans le meme groupe.

Usage, apres build.py :
  python doublons.py                      paires ou au moins un article vient de la derniere collecte
  python doublons.py --tout               toutes les paires de articles.json
  python doublons.py ID=groupe ID=groupe  range ces articles dans un groupe (articles.json)
                                          ID = identifiant affiche, 6 caracteres ou plus

Le script propose seulement : des titres proches ne sont pas toujours le meme evenement.
"""
import collections, json, math, re, sys, unicodedata
from pathlib import Path

DIR = Path(__file__).parent
AF = DIR / "articles.json"
SEUIL = 0.42
VIDES = set("dans pour avec plus sans sous leur leurs cette mais apres avant selon entre etre sont fait deux trois "
            "contre depuis comme tout tous quand elle elles nous vous notre votre ainsi meme aussi encore chez vers "
            "that with from this have their your about".split())


def mots(titre):
    s = unicodedata.normalize("NFD", titre.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return {m[:7] for m in re.findall(r"[a-z0-9]+", s) if len(m) > 3 and m not in VIDES}


def paires(arts, nouveaux):
    """nouveaux : liens de la derniere collecte, ou None pour tout comparer."""
    titres = [mots(a["t"]) for a in arts]
    freq = collections.Counter(m for t in titres for m in t)

    def poids(ms):  # un mot rare compte plus qu'un mot courant
        return sum(math.log(len(arts) / freq[m]) for m in ms)

    out = []
    for i, a in enumerate(arts):
        for j in range(i + 1, len(arts)):
            b = arts[j]
            if nouveaux is not None and a["u"] not in nouveaux and b["u"] not in nouveaux:
                continue
            if a.get("g") and a.get("g") == b.get("g"):
                continue
            # guides et bandes-annonces d'un meme site : titres en serie, pas des doublons
            if a["th"] == b["th"] == "jeux" and a["s"] == b["s"]:
                continue
            commun = titres[i] & titres[j]
            if len(commun) < 2:
                continue
            total = poids(titres[i]) + poids(titres[j])
            score = 2 * poids(commun) / total if total else 0
            if score >= SEUIL:
                out.append((score, a, b))
    return sorted(out, key=lambda p: -p[0])


def ranger(doc, args):
    """Tout est verifie avant d'ecrire : une erreur ne laisse pas un fichier a moitie modifie."""
    choix = []
    for arg in args:
        ident, sep, groupe = arg.partition("=")
        if not sep or len(ident) < 6 or not re.fullmatch(r"[a-z0-9-]+", groupe):
            sys.exit(f"Argument invalide : {arg} (attendu : ID=groupe)")
        trouves = [a for a in doc["articles"] if a["id"].startswith(ident)]
        if len(trouves) != 1:
            sys.exit(f"{ident} : {len(trouves)} article(s) trouve(s), rien n'a ete modifie")
        choix.append((trouves[0], groupe))
    for a, groupe in choix:
        a["g"] = groupe
    AF.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(choix)} articles ranges dans {len({g for _, g in choix})} groupes")


def main():
    args = sys.argv[1:]
    doc = json.loads(AF.read_text(encoding="utf-8"))
    if args and args != ["--tout"]:
        return ranger(doc, args)
    nouveaux = None
    if not args:
        nouveaux = {a["lien"] for a in json.loads((DIR / "nouveaux.json").read_text(encoding="utf-8"))}
    ps = paires(doc["articles"], nouveaux)
    for score, *deux in ps:
        print(f"{score:.2f}")
        for a in deux:
            print(f"   {a['id'][:8]} | {a['s']} | groupe : {a.get('g', '-')} | {a['t']}")
    print(f"{len(ps)} paires a verifier")


if __name__ == "__main__":
    main()
