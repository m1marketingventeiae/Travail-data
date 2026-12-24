r"""Le groupe témoin : les offres des 23 métiers du marketing que suit le dépôt du cours
(github.com/VincentFavarin/metier), remises aux mêmes règles que les nôtres.

Usage : python3 -W ignore scripts/temoin.py [dossier d'une copie du dépôt]

Sert à deux choses :
  - comparer nos métiers au marketing, le même jour (26 octobre 2026), sur la même source (France Travail) ;
  - savoir si les salaires affichés ont bougé depuis : nos données s'arrêtent au 26 octobre, celles du cours continuent.
Écrit data/temoin.json. Aucune clé d'API n'est nécessaire : tout vient d'un dépôt public.
"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))
from resumer import departement, exp_ans, famille_contrat, nettoyer, niveau, salaire_min_max, temps_travail  # noqa: E402

DEPOT = "https://github.com/VincentFavarin/metier"
DATE_COMMUNE = "2026-10-26"
CHAMPS = ["rome", "niveau", "smin", "smax", "dep", "exp_ans", "famille", "temps", "entreprise"]


def offres_du(depot, jour, metiers):
    with (depot / "data" / "actives" / f"{jour}.csv").open(encoding="utf-8") as f:
        actives = {r["id"]: r["rome"] for r in csv.DictReader(f) if r["rome"] in metiers}
    versions = {}
    for f in sorted((depot / "data" / "brut").glob("**/*.jsonl")):
        with f.open(encoding="utf-8") as fh:
            for ligne in fh:
                if ligne.strip():
                    v = json.loads(ligne)
                    if v["id"] in actives and v["vu_le"] <= jour:      # la version connue ce jour-là
                        versions[v["id"]] = v["offre"]
    offres = []
    for i, o in versions.items():
        lieu = o.get("lieuTravail") or {}
        smin, smax = salaire_min_max((o.get("salaire") or {}).get("libelle"))
        offres.append({"id": i, "rome": actives[i], "intitule": o.get("intitule"),
                       "entreprise": (o.get("entreprise") or {}).get("nom"), "lieu": lieu.get("libelle"),
                       "dep": departement(lieu), "famille": famille_contrat(o), "smin": smin, "smax": smax,
                       "date": (o.get("dateCreation") or "")[:10], "niveau": niveau(o.get("intitule")),
                       "exp_ans": exp_ans(o.get("experienceLibelle")), "temps": temps_travail(o),
                       "secteur": o.get("secteurActiviteLibelle")})
    gardees, _, trace = nettoyer(offres, jour)
    return {"date": jour, "trace": trace, "offres": [[o[c] for c in CHAMPS] for o in gardees]}


def main():
    with tempfile.TemporaryDirectory() as tmp:
        depot = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tmp) / "depot"
        if not depot.exists():
            subprocess.run(["git", "clone", "-q", "--depth", "1", DEPOT, str(depot)], check=True)
        metiers = {m["code"]: m["libelle"] for m in
                   json.loads((depot / "data" / "resume.json").read_text(encoding="utf-8"))["metiers"]}
        dernier = sorted((depot / "data" / "actives").glob("*.csv"))[-1].stem
        res = {"source": DEPOT, "metiers": metiers, "champs": CHAMPS,
               "extractions": [offres_du(depot, j, metiers) for j in (DATE_COMMUNE, dernier)]}
    (RACINE / "data" / "temoin.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for e in res["extractions"]:
        print(e["date"], e["trace"])


if __name__ == "__main__":
    main()
