r"""Croise les employeurs des offres avec la base des entreprises de l'État (API Recherche d'entreprises, sans clé).

Usage : python3 -W ignore scripts/entreprises.py
Écrit data/entreprises.json : employeur de l'annonce -> SIREN, nom officiel, activité (NAF), catégorie (PME, ETI, GE), effectif.

La clé commune est le nom de l'entreprise, faute de SIREN dans les annonces. Règle prudente : on ne garde une réponse que si
le nom officiel, le sigle ou une enseigne est identique au nom de l'annonce, une fois retirés accents, ponctuation et formes
juridiques, et si son effectif est connu (un homonyme sans salarié ne recrute pas). Sinon, l'employeur reste « non trouvé » : mieux vaut un trou qu'une fausse entreprise.
Le fichier sert de cache : relancer le script n'interroge que les employeurs nouveaux.
"""
import json
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "data" / "entreprises.json"
API = "https://recherche-entreprises.api.gouv.fr/search"
JURIDIQUE = r"\b(sas|sasu|sarl|sa|eurl|snc|sci|scop|scea|groupe|group|holding|france|societe|ste|ets|etablissements|et|cie|compagnie|the|la|le|les|l|de|du|des|d)\b"


def norme(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", "", re.sub(JURIDIQUE, " ", t)) or re.sub(r"\s+", "", t)


def noms_officiels(e):
    noms = [e.get("nom_raison_sociale"), e.get("sigle")]
    m = re.match(r"^(.*?)\s*\((.*)\)\s*$", e.get("nom_complet") or "")
    noms += [m.group(1), *m.group(2).split(",")] if m else [e.get("nom_complet")]
    siege = e.get("siege") or {}
    noms += [siege.get("nom_commercial"), *(siege.get("liste_enseignes") or [])]
    for x in e.get("matching_etablissements") or []:
        noms += [x.get("nom_commercial"), *(x.get("liste_enseignes") or [])]
    return {norme(n) for n in noms if n} - {""}


def effectif(e):
    t = e.get("tranche_effectif_salarie") or ""
    return int(t) if t.isdigit() else -1


def chercher(nom):
    for essai in range(5):
        time.sleep(0.16)
        r = requests.get(API, params={"q": nom[:80], "etat_administratif": "A", "per_page": 25}, timeout=20)
        if r.status_code == 429:
            time.sleep(2 * (essai + 1))
            continue
        if r.status_code == 400:
            return None                              # nom trop court ou illisible pour l'API
        r.raise_for_status()
        bons = [e for e in r.json().get("results", []) if norme(nom) in noms_officiels(e) and effectif(e) >= 0]
        if not bons:
            return None
        e = max(bons, key=effectif)                  # homonymes : la plus grande, c'est elle qui publie des offres nationales
        return {"siren": e["siren"], "nom": e.get("nom_complet"), "naf": e.get("activite_principale"),
                "section": e.get("section_activite_principale"), "categorie": e.get("categorie_entreprise"),
                "effectif": e.get("tranche_effectif_salarie"), "homonymes": len(bons)}
    raise RuntimeError("API saturée")


def main():
    cache = json.loads(SORTIE.read_text(encoding="utf-8")) if SORTIE.exists() else {}
    offres = json.loads((RACINE / "data" / "resume.json").read_text(encoding="utf-8"))["offres"]
    noms = sorted({o["entreprise"].strip() for o in offres if o["entreprise"]} - cache.keys())
    try:
        with ThreadPoolExecutor(3) as pool:          # trois à la fois, sous la limite de 7 appels par seconde
            for i, (nom, trouve) in enumerate(zip(noms, pool.map(chercher, noms)), 1):
                cache[nom] = trouve
                if i % 200 == 0:
                    print(i, "/", len(noms), flush=True)
    finally:
        SORTIE.write_text(json.dumps(cache, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    trouves = sum(1 for v in cache.values() if v)
    print(f"{trouves} employeurs retrouvés sur {len(cache)}")


if __name__ == "__main__":
    main()
