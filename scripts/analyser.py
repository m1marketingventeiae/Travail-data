r"""Les tests du dossier : que gagne-t-on à quitter le magasin ?

Usage : python3 -W ignore scripts/analyser.py
Lit data/resume.json, data/temoin.json et, s'il existe, data/entreprises.json.
Écrit data/analyses.json : tous les chiffres des pages « Tests », « Situer une offre » et « Recommandations ».

Conventions du cours (data.iae-mod.fr, CM 2) : seuil de 5 %, variances vérifiées par Levene puis Welch, taille d'effet
à côté de chaque p-value, comparaisons post hoc seulement si l'ANOVA est significative, puissance visée 80 %.
"""
import json
import math
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.power import TTestIndPower

RACINE = Path(__file__).resolve().parent.parent
IDF = {"75", "77", "78", "91", "92", "93", "94", "95"}
# Trois familles : le groupe « retail » du site est coupé en deux, car le magasin et le siège ne sont pas le même travail.
FAMILLE = {"D1301": "Magasin", "D1302": "Magasin",
           "D1509": "Réseau et client", "M1704": "Réseau et client", "D1402": "Réseau et client",
           "M1707": "Direction commerciale", "H1102": "Direction commerciale"}
ORDRE = ["Magasin", "Réseau et client", "Direction commerciale"]
SAL_MIN, SAL_MAX = 15_000, 200_000
NIVEAUX = ["charge", "assistant", "responsable", "directeur", "autre"]      # le premier est la référence


def r(x, n=3):
    x = float(x)
    return None if math.isnan(x) or math.isinf(x) else round(x, n)


def salaires(df):
    """CDI salariés, sans temps partiel déclaré ; salaire = milieu de la fourchette, ou le seul chiffre donné."""
    df = df.copy()
    df["sal"] = (df["smin"] + df["smax"].fillna(df["smin"])) / 2
    base = df[(df["famille"] == "cdi") & (df["temps"] != "partiel") & df["sal"].notna()]
    return base[base["sal"].between(SAL_MIN, SAL_MAX)].copy(), len(base)


def resume(x):
    q1, med, q3 = np.percentile(x, [25, 50, 75])
    return {"n": len(x), "moyenne": r(x.mean(), 0), "mediane": r(med, 0), "q1": r(q1, 0), "q3": r(q3, 0),
            "ecart_type": r(x.std(ddof=1), 0), "asymetrie": r(stats.skew(x), 2), "aplatissement": r(stats.kurtosis(x), 2)}


def d_cohen(a, b):
    s = math.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
    return (a.mean() - b.mean()) / s


def welch(a, b):
    t = stats.ttest_ind(a, b, equal_var=False)
    ic = t.confidence_interval(0.95)
    return {"a": resume(a), "b": resume(b), "ecart": r(a.mean() - b.mean(), 0), "ic": [r(ic.low, 0), r(ic.high, 0)],
            "t": r(t.statistic, 2), "ddl": r(t.df, 0), "p": float(t.pvalue), "d": r(d_cohen(a, b), 2),
            "levene_p": float(stats.levene(a, b).pvalue), "mann_whitney_p": float(stats.mannwhitneyu(a, b).pvalue),
            "d_detectable": r(TTestIndPower().solve_power(None, len(a), 0.05, 0.8, ratio=len(b) / len(a)), 2)}


def anova(groupes):
    """groupes : {nom: valeurs}. ANOVA classique, ANOVA de Welch, êta², puis Games-Howell pour chaque paire."""
    noms, g = list(groupes), [np.asarray(v, float) for v in groupes.values()]
    n, m, v = (np.array([f(x) for x in g]) for f in (len, np.mean, lambda x: x.var(ddof=1)))
    k, tout = len(g), np.concatenate(g)
    f = stats.f_oneway(*g)
    eta2 = (n * (m - tout.mean()) ** 2).sum() / ((tout - tout.mean()) ** 2).sum()
    w = n / v
    mw = (w * m).sum() / w.sum()
    lam = ((1 - w / w.sum()) ** 2 / (n - 1)).sum()
    fw = ((w * (m - mw) ** 2).sum() / (k - 1)) / (1 + 2 * (k - 2) / (k ** 2 - 1) * lam)
    ddl2 = (k ** 2 - 1) / (3 * lam)
    paires = []
    for i, j in combinations(range(k), 2):
        se2 = v[i] / n[i] + v[j] / n[j]
        ddl = se2 ** 2 / ((v[i] / n[i]) ** 2 / (n[i] - 1) + (v[j] / n[j]) ** 2 / (n[j] - 1))
        q = abs(m[i] - m[j]) / math.sqrt(se2 / 2)
        marge = stats.studentized_range.ppf(0.95, k, ddl) * math.sqrt(se2 / 2)
        e = m[j] - m[i]
        paires.append({"a": noms[i], "b": noms[j], "ecart": r(e, 0), "ic": [r(e - marge, 0), r(e + marge, 0)],
                       "p": float(stats.studentized_range.sf(q, k, ddl)), "d": r(d_cohen(g[j], g[i]), 2)})
    return {"groupes": {a: resume(b) for a, b in zip(noms, g)}, "f": r(f.statistic, 1), "ddl": [k - 1, int(n.sum() - k)],
            "p": float(f.pvalue), "eta2": r(eta2, 3), "levene_p": float(stats.levene(*g).pvalue),
            "welch_f": r(fw, 1), "welch_ddl2": r(ddl2, 0), "welch_p": float(stats.f.sf(fw, k - 1, ddl2)),
            "kruskal_p": float(stats.kruskal(*g).pvalue), "paires": paires}


def chi2(df, ligne, oui, ordre):
    """Tableau ligne × oui/non : effectifs observés et théoriques, chi² sans correction, V de Cramer."""
    tab = np.array([[int(df.loc[df[ligne] == x, oui].sum()), int((~df.loc[df[ligne] == x, oui]).sum())] for x in ordre])
    c, p, ddl, att = stats.chi2_contingency(tab, correction=False)
    paires = []
    for i, j in combinations(range(len(ordre)), 2):
        c2, p2, *_ = stats.chi2_contingency(tab[[i, j]], correction=False)
        paires.append({"a": ordre[i], "b": ordre[j], "chi2": r(c2, 1), "p_bonferroni": min(1.0, float(p2) * len(ordre) * (len(ordre) - 1) / 2)})
    return {"ordre": ordre, "observe": tab.tolist(), "theorique": np.round(att, 1).tolist(),
            "contributions": np.round((tab - att) ** 2 / att, 1).tolist(), "part": [r(100 * a / (a + b), 1) for a, b in tab],
            "chi2": r(c, 1), "ddl": int(ddl), "p": float(p), "v": r(math.sqrt(c / tab.sum() / (min(tab.shape) - 1)), 2),
            "n": int(tab.sum()), "attendu_min": r(att.min(), 1), "paires": paires}


def modele(df, formule, noms):
    """Moindres carrés ordinaires ; erreurs types groupées par employeur, car un même employeur publie plusieurs annonces."""
    grappes = pd.factorize(df["entreprise"].str.lower())[0]
    m = smf.ols(formule, data=df).fit(cov_type="cluster", cov_kwds={"groups": grappes})
    ic = m.conf_int()
    x = m.model.exog
    vif = {n: r(variance_inflation_factor(x, i), 2) for i, n in enumerate(m.model.exog_names) if n != "Intercept"}
    return m, {"n": int(m.nobs), "employeurs": int(grappes.max() + 1), "r2": r(m.rsquared, 3),
               "coefs": {noms.get(k, k): {"b": r(m.params[k], 4 if abs(m.params[k]) < 5 else 0), "ic": [r(ic.loc[k, 0], 4 if abs(m.params[k]) < 5 else 0), r(ic.loc[k, 1], 4 if abs(m.params[k]) < 5 else 0)],
                                             "p": float(m.pvalues[k]), "vif": vif.get(k)} for k in m.params.index}}


NOMS = {"Intercept": "constante", "magasin": "Magasin", "reseau": "Réseau et client", "idf": "Île-de-France",
        "exp_ans": "Année d'expérience", "anglais": "Anglais cité",
        **{f"n_{x}": x for x in NIVEAUX}}


def indicatrices(df):
    df["magasin"] = (df["fam"] == "Magasin").astype(int)
    df["reseau"] = (df["fam"] == "Réseau et client").astype(int)
    df["idf"] = df["dep"].isin(IDF).astype(int)
    for x in NIVEAUX[1:]:
        df[f"n_{x}"] = (df["niveau"] == x).astype(int)
    return df


# Des plateformes de recrutement ont une autre activité officielle (portail internet…) : leur nom les trahit.
INTERMEDIAIRE = r"recrut|int[eé]rim|staffing|emploi|gojob|\brh\b|talent|skaelia|opensourcing|michael page"
TAILLES = {"PME": "PME", "ETI": "Taille intermédiaire", "GE": "Grande entreprise"}


def entreprises(df, s, base):
    """NAF 78 (intérim, placement) et 70.22Z (conseil, où se rangent les cabinets de recrutement) : l'employeur affiché
    n'est alors qu'un intermédiaire, sa taille ne dit rien du poste. On les compte, puis on les écarte de l'ANOVA."""
    def joindre(x):
        e = x["entreprise"].str.strip().map(lambda n: base.get(n) or {})
        x = x.assign(naf=e.map(lambda v: v.get("naf") or ""), taille=e.map(lambda v: TAILLES.get(v.get("categorie"))))
        nom = x["entreprise"].str.contains(INTERMEDIAIRE, case=False, regex=True)
        return x.assign(intermediaire=x["naf"].str.startswith("78") | (x["naf"] == "70.22Z") | nom)
    tout, sal = joindre(df[df["famille"] != "indep"]), joindre(s)
    trouvees = tout[tout["naf"] != ""]
    direct = sal[sal["taille"].notna() & ~sal["intermediaire"]]
    g = {n: direct.loc[direct["taille"] == n, "sal"].to_numpy() for n in TAILLES.values()}
    m = modele(direct.assign(ge=(direct["taille"] == "Grande entreprise").astype(int), eti=(direct["taille"] == "Taille intermédiaire").astype(int)),
               "sal ~ magasin + reseau + " + " + ".join(f"n_{x}" for x in NIVEAUX[1:]) + " + idf + ge + eti",
               {**NOMS, "ge": "Grande entreprise", "eti": "Taille intermédiaire"})[1]
    return {"employeurs": int(df["entreprise"].str.strip().str.lower().nunique()), "trouves": int(trouvees["entreprise"].str.strip().str.lower().nunique()),
            "offres_trouvees": len(trouvees), "offres_directes": len(direct),
            "intermediaires": chi2(trouvees, "fam", "intermediaire", ORDRE), "anova": anova(g), "modele": m,
            "magasin": anova({n: direct.loc[(direct["taille"] == n) & (direct["fam"] == "Magasin"), "sal"].to_numpy() for n in TAILLES.values()}),
            "par_famille": {f: {n: resume(x) for n in TAILLES.values()
                                if len(x := direct.loc[(direct["fam"] == f) & (direct["taille"] == n), "sal"].to_numpy()) >= 10} for f in ORDRE}}


REGIONS = {"Île-de-France": "75 77 78 91 92 93 94 95", "Auvergne-Rhône-Alpes": "01 03 07 15 26 38 42 43 63 69 73 74",
           "Provence-Alpes-Côte d'Azur": "04 05 06 13 83 84", "Occitanie": "09 11 12 30 31 32 34 46 48 65 66 81 82",
           "Nouvelle-Aquitaine": "16 17 19 23 24 33 40 47 64 79 86 87", "Pays de la Loire": "44 49 53 72 85", "Hauts-de-France": "02 59 60 62 80",
           "Grand Est": "08 10 51 52 54 55 57 67 68 88", "Bretagne": "22 29 35 56", "Normandie": "14 27 50 61 76",
           "Bourgogne-Franche-Comté": "21 25 39 58 70 71 89 90", "Centre-Val de Loire": "18 28 36 37 41 45"}
COMPETENCES = ["Gestion de stock / inventaire", "Merchandising / VM", "Expérience / satisfaction client", "Gestion d'équipe / management",
               "Suivi de KPI / tableaux de bord", "Négociation", "Développement de portefeuille", "Déplacements", "CRM / Salesforce", "Anglais"]


def marche(df, base):
    """Le marché, famille par famille : qui recrute, quelles compétences, où, et comment les annonces se renouvellent."""
    ft = df[df["source"] == "France Travail"]
    res = {"n_ft": {f: int((ft["fam"] == f).sum()) for f in ORDRE}, "competences": [], "regions": []}
    for c in COMPETENCES:
        a = ft["outils"].apply(lambda o: c in o)
        res["competences"].append([c, [r(100 * a[ft["fam"] == f].mean(), 1) for f in ORDRE]])
    region = {d: n for n, l in REGIONS.items() for d in l.split()}
    loc = df.assign(region=df["dep"].map(region)).dropna(subset=["region"])
    res["n_regions"] = {f: int((loc["fam"] == f).sum()) for f in ORDRE}
    for n in loc["region"].value_counts().index[:9]:
        res["regions"].append([n, [r(100 * (loc.loc[loc["fam"] == f, "region"] == n).mean(), 1) for f in ORDRE]])
    # Les employeurs qui recrutent pour eux-mêmes : ni cabinet, ni intérim, ni annonces d'indépendants
    e = df[df["famille"] != "indep"].copy()
    naf = e["entreprise"].str.strip().map(lambda n: (base.get(n) or {}).get("naf") or "")
    e = e[~(naf.str.startswith("78") | (naf == "70.22Z") | e["entreprise"].str.contains(INTERMEDIAIRE, case=False, regex=True))]
    e["cle"] = e["entreprise"].str.strip().str.lower()
    res["employeurs"] = {}
    for f in ORDRE:
        x = e[e["fam"] == f]
        res["employeurs"][f] = [[x.loc[x["cle"] == k, "entreprise"].iloc[0].strip(), int(n)] for k, n in x["cle"].value_counts().head(6).items()]
    # Les relevés comparables : même méthode de collecte depuis le 6 octobre
    releves = {}
    for p in sorted((RACINE / "data" / "actives").glob("*.csv")):
        if p.stem >= "2026-10-06":
            a = pd.read_csv(p, dtype=str)
            releves[p.stem] = a[a["rome"].isin(FAMILLE)].set_index("id")["rome"].map(FAMILLE)
    jours = list(releves)
    depart = releves[jours[0]]
    res["mouvement"] = {"dates": jours, "actives": {f: [int((x == f).sum()) for x in releves.values()] for f in ORDRE},
                        "total": [len(x) for x in releves.values()],
                        "restantes": [r(100 * depart.index.isin(x.index).mean(), 1) for x in releves.values()]}
    reste = pd.DataFrame({"fam": depart, "reste": depart.index.isin(releves[jours[-1]].index)})
    res["mouvement"]["chi2"] = chi2(reste, "fam", "reste", ORDRE)
    return res


def puydedome(d):
    """La taille de l'entreprise et le fait de publier une annonce, dans le commerce du Puy-de-Dôme."""
    x = pd.DataFrame(d["entreprises"])
    grande = x["effectif"].astype(int) >= 21                      # code 21 de l'Insee : 50 à 99 salariés
    x = x.assign(taille=np.where(grande, "50 salariés ou plus", "10 à 49 salariés"), recrute=x["annonces"] > 0)
    t = chi2(x, "taille", "recrute", ["10 à 49 salariés", "50 salariés ou plus"])
    t["fisher_p"] = float(stats.fisher_exact(t["observe"]).pvalue)
    t["recruteuses"] = [[e["nom"], int(e["annonces"])] for e in d["entreprises"] if e["annonces"]]
    return {**{k: d[k] for k in ("annonces", "annonces_nommees", "annonces_ambigues")}, "test": t}


def main():
    d = json.loads((RACINE / "data" / "resume.json").read_text(encoding="utf-8"))
    df = pd.DataFrame(d["offres"])
    df["fam"] = df["rome"].map(FAMILLE)
    df["anglais"] = df["outils"].apply(lambda o: "Anglais" in o)
    libelles = {m["code"]: m["libelle"] for m in d["metiers"]}
    s, avant = salaires(df)
    s = indicatrices(s)
    ft = df[df["source"] == "France Travail"]
    sft = s[s["source"] == "France Travail"]
    par = lambda x, col="fam", ordre=ORDRE: {f: x.loc[x[col] == f, "sal"].to_numpy() for f in ordre}
    res = {"date": d["date"], "familles": {f: [[c, libelles[c]] for c in FAMILLE if FAMILLE[c] == f] for f in ORDRE},
           "echantillon": {"offres": len(df), "cdi": avant, "hors_plage": avant - len(s), "salaires": len(s), "ft": len(ft),
                           "ft_salaires": len(sft), "employeurs": int(df["entreprise"].str.strip().str.lower().nunique()),
                           "par_source": df["source"].value_counts().to_dict(),
                           "par_famille": {f: int((df["fam"] == f).sum()) for f in ORDRE}}}

    # H1 — le groupe retail entier face à la direction commerciale
    ret = s.loc[s["fam"] != "Direction commerciale", "sal"].to_numpy()
    com = s.loc[s["fam"] == "Direction commerciale", "sal"].to_numpy()
    res["h1"] = welch(ret, com)

    # H2 — trois familles, puis les sept métiers
    res["h2"] = anova(par(s))
    metiers = sorted(FAMILLE, key=lambda c: np.median(s.loc[s["rome"] == c, "sal"]))
    res["metiers"] = [{"code": c, "libelle": libelles[c], "famille": FAMILLE[c], **resume(s.loc[s["rome"] == c, "sal"].to_numpy())} for c in metiers]
    res["points"] = {f: sorted(int(x) for x in v) for f, v in par(s).items()}
    res["niveaux"] = {f: {nv: resume(x) for nv in NIVEAUX if len(x := s.loc[(s["fam"] == f) & (s["niveau"] == nv), "sal"].to_numpy()) >= 10} for f in ORDRE}

    # H3 — toutes choses égales par ailleurs : France Travail seul, la seule source qui donne l'expérience
    e = sft[sft["exp_ans"].notna()].copy()
    niv = " + ".join(f"n_{x}" for x in NIVEAUX[1:])
    e["anglais"] = e["anglais"].astype(int)
    formules = [("Famille seule", "sal ~ magasin + reseau"), ("+ niveau de poste", f"sal ~ magasin + reseau + {niv}"),
                ("+ expérience et région", f"sal ~ magasin + reseau + {niv} + exp_ans + idf")]
    res["h3"] = {"modeles": []}
    for nom, f in formules:
        m, x = modele(e, f, NOMS)
        res["h3"]["modeles"].append({"nom": nom, **x})
    res["h3"]["ecart_type_residuel"] = r(math.sqrt(m.scale), 0)
    res["h3"]["log"] = modele(e.assign(sal=np.log(e["sal"])), formules[-1][1], NOMS)[1]
    toutes = s.assign(sal=np.log(s["sal"]))
    res["h3"]["log_toutes_sources"] = modele(toutes, f"sal ~ magasin + reseau + {niv} + idf + C(source, Treatment('France Travail'))", NOMS)[1]
    res["h3"]["avec_anglais"] = modele(e, formules[-1][1] + " + anglais", NOMS)[1]
    pe, sp = stats.pearsonr(e["exp_ans"], e["sal"]), stats.spearmanr(e["exp_ans"], e["sal"])
    res["experience"] = {"n": len(e), "r": r(pe.statistic, 2), "p": float(pe.pvalue), "rho": r(sp.statistic, 2), "p_rho": float(sp.pvalue),
                         "par_famille": {f: r(e.loc[e["fam"] == f, "exp_ans"].mean(), 1) for f in ORDRE}}

    # H4 — l'Île-de-France : l'écart brut, puis ce qu'il en reste
    loc = s[s["dep"].fillna("") != ""]
    res["h4"] = welch(loc.loc[loc["idf"] == 1, "sal"].to_numpy(), loc.loc[loc["idf"] == 0, "sal"].to_numpy())
    res["h4"]["ft"] = welch(e.loc[e["idf"] == 1, "sal"].to_numpy(), e.loc[e["idf"] == 0, "sal"].to_numpy())
    res["h4"]["exp"] = [r(e.loc[e["idf"] == i, "exp_ans"].mean(), 1) for i in (1, 0)]

    # H5, H6 — deux qualitatives, sur France Travail (les autres sources n'ont ni expérience ni description)
    avec_exp = ft[ft["exp_exige"].notna()].copy()
    avec_exp["debutant"] = (avec_exp["exp_exige"] == "D") | (avec_exp["exp_ans"] == 0)
    res["h5"] = chi2(avec_exp, "fam", "debutant", ORDRE)
    res["h5"]["metiers"] = {c: [r(100 * g["debutant"].mean(), 1), len(g)] for c, g in avec_exp.groupby("rome")}
    res["h6"] = chi2(ft, "fam", "anglais", ORDRE)
    res["h6"]["metiers"] = {c: [r(100 * g["anglais"].mean(), 1), len(g)] for c, g in ft.groupby("rome")}

    # Qui affiche un salaire ? Le biais de sélection, mesuré
    a = {f: np.sum([d["affichage"][c] for c in FAMILLE if FAMILLE[c] == f], axis=0) for f in ORDRE}
    res["affichage"] = {f: [int(x[0]), int(x[1]), r(100 * x[1] / x[0], 1)] for f, x in a.items()}

    # Le témoin marketing : même source, même jour ; puis le même marché deux mois plus tard
    t = json.loads((RACINE / "data" / "temoin.json").read_text(encoding="utf-8"))
    mk = [salaires(pd.DataFrame(x["offres"], columns=t["champs"]))[0] for x in t["extractions"]]
    res["temoin"] = {"dates": [x["date"] for x in t["extractions"]], "metiers": len(t["metiers"]),
                     "anova": anova({**par(sft), "Marketing": mk[0]["sal"].to_numpy()}),
                     "stabilite": welch(mk[1]["sal"].to_numpy(), mk[0]["sal"].to_numpy())}

    # Robustesse : la conclusion tient-elle si l'on change une décision ?
    un = s.assign(e=s["entreprise"].str.lower()).groupby(["e", "rome", "niveau"], as_index=False).agg(sal=("sal", "median"), fam=("fam", "first"))
    variantes = [("Choix retenu", s), ("France Travail seul", sft), ("Sans France Travail", s[s["source"] != "France Travail"]),
                 ("Une seule offre par employeur, métier et niveau", un), ("Bas de la fourchette au lieu du milieu", s.assign(sal=s["smin"])),
                 ("Sans les fourchettes trop larges (plus du simple au double)", s[~(s["smax"] > 2 * s["smin"])])]
    res["robustesse"] = []
    for nom, x in variantes:
        g = par(x)
        res["robustesse"].append({"nom": nom, "n": len(x), "medianes": [r(np.median(v), 0) for v in g.values()], "moyennes": [r(v.mean(), 0) for v in g.values()],
                                  "d_magasin": r(d_cohen(g["Magasin"], g["Direction commerciale"]), 2),
                                  "d_reseau": r(d_cohen(g["Réseau et client"], g["Direction commerciale"]), 2),
                                  "p_magasin": float(stats.ttest_ind(g["Magasin"], g["Direction commerciale"], equal_var=False).pvalue),
                                  "p_reseau": float(stats.ttest_ind(g["Réseau et client"], g["Direction commerciale"], equal_var=False).pvalue)})

    # H7 — le croisement avec la base des entreprises : taille et activité de l'employeur
    f = RACINE / "data" / "entreprises.json"
    if f.exists():
        base = json.loads(f.read_text(encoding="utf-8"))
        res["entreprises"] = entreprises(df, s, base)
        res["marche"] = marche(df, base)
    f = RACINE / "data" / "puydedome.json"
    if f.exists():
        res["puydedome"] = puydedome(json.loads(f.read_text(encoding="utf-8")))

    (RACINE / "data" / "analyses.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return res


if __name__ == "__main__":
    x = main()
    x.pop("points")
    print(json.dumps(x, ensure_ascii=False, indent=None))
