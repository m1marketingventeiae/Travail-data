r"""Les entreprises du commerce dans le Puy-de-Dôme : lesquelles recrutent ?

Usage : python3 -W ignore scripts/puydedome.py
Écrit data/puydedome.json : chaque entreprise du commerce (section G de la nomenclature) de 10 salariés ou plus qui a un
établissement ouvert dans le 63, avec le nombre d'annonces France Travail qu'elle a publiées dans le département.

Les annonces viennent de data/brut/ (toutes celles qu'on a vues du 29 septembre au 26 octobre 2026, avec ou sans salaire,
28 métiers du commerce, du marketing et de la logistique). Le rapprochement se fait par le nom, avec la règle d'entreprises.py ; une enseigne
portée par plusieurs entreprises (« Intermarché ») ne désigne aucune d'elles, son annonce n'est donc attribuée à personne.
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))
from entreprises import API, noms_officiels, norme  # noqa: E402
from resumer import departement  # noqa: E402

TRANCHES = ["11", "12", "21", "22", "31", "32", "41", "42", "51", "52", "53"]      # à partir de 10 salariés


def entreprises_du_63():
    liste, page = {}, 1
    while True:
        r = requests.get(API, params={"departement": "63", "section_activite_principale": "G", "etat_administratif": "A",
                                      "tranche_effectif_salarie": ",".join(TRANCHES), "per_page": 25, "page": page}, timeout=30)
        if r.status_code == 429:
            time.sleep(2)
            continue
        r.raise_for_status()
        d = r.json()
        liste.update({e["siren"]: e for e in d["results"]})
        if page >= d["total_pages"]:
            return list(liste.values())
        page += 1
        time.sleep(0.16)


def annonces_du_63():
    vues = {}
    for f in sorted((RACINE / "data" / "brut").glob("**/*.jsonl")):
        with f.open(encoding="utf-8") as fh:
            for ligne in fh:
                if ligne.strip():
                    o = json.loads(ligne)["offre"]
                    if departement(o.get("lieuTravail") or {}) == "63":
                        vues[o["id"]] = norme((o.get("entreprise") or {}).get("nom"))
    return vues


def main():
    annonces = annonces_du_63()
    par_nom = Counter(n for n in annonces.values() if n)
    trouvees = entreprises_du_63()
    porteurs = Counter(n for e in trouvees for n in noms_officiels(e))      # une enseigne partagée ne désigne personne
    lignes = [{"siren": e["siren"], "nom": e["nom_complet"], "naf": e["activite_principale"], "effectif": e["tranche_effectif_salarie"],
               "categorie": e["categorie_entreprise"], "annonces": sum(par_nom[n] for n in noms_officiels(e) if porteurs[n] == 1)} for e in trouvees]
    partagees = sum(v for n, v in par_nom.items() if porteurs[n] > 1)
    (RACINE / "data" / "puydedome.json").write_text(json.dumps(
        {"annonces": len(annonces), "annonces_nommees": sum(par_nom.values()), "annonces_ambigues": partagees, "entreprises": lignes}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(lignes), "entreprises,", sum(1 for x in lignes if x["annonces"]), "recrutent")


if __name__ == "__main__":
    main()
