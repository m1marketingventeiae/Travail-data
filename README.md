# Quitter le magasin ?

Dossier de groupe du M1 Marketing-vente, IAE Clermont Auvergne. Le site : https://m1marketingventeiae.github.io/Travail-data/

**Notre question** : le retail paie-t-il moins que la direction commerciale, et d'où vient l'écart ?

Adapté du dépôt du cours [VincentFavarin/metier](https://github.com/VincentFavarin/metier) : autres métiers, autres sources,
et une étude statistique par-dessus. Les offres viennent de notre première veille,
[m1marketingventeiae/metier](https://github.com/m1marketingventeiae/metier), qui reste en ligne à part.

**Les données s'arrêtent au 26 octobre 2026.** Nous n'avons plus de clés pour l'API France Travail. Rien d'autre n'en dépend :
le site, le nettoyage et les tests fonctionnent sans aucune clé.

| Page | |
|---|---|
| `index.html` | la question, le résultat principal, le verdict de chaque hypothèse |
| `marche.html` | le marché : compétences, employeurs, régions, rythme, Puy-de-Dôme |
| `tests.html` | une fiche par hypothèse : variables, test, condition, résultat, taille d'effet, conclusion |
| `situer.html` | comparer un salaire proposé aux offres du même type |
| `recommandations.html` | ce qu'on en tire, et les limites |
| `donnees.html` | sources, nettoyage, variables, groupe témoin, croisement avec la base des entreprises |
| `explorer.html` et `salaires`, `exigences`, `recruteurs`, `mouvement`, `desordre` | en annexe : les offres avec filtres, carte et graphiques descriptifs (TD 1) |

## Refaire les calculs

```
pip install -r requirements.txt
python3 scripts/resumer.py        # nettoie et assemble les offres -> data/resume.json
python3 scripts/temoin.py         # groupe témoin marketing, depuis le dépôt du cours -> data/temoin.json
python3 scripts/entreprises.py    # base publique des entreprises, sans clé -> data/entreprises.json
python3 scripts/puydedome.py      # entreprises du commerce du 63 et leurs annonces -> data/puydedome.json
python3 scripts/analyser.py       # tous les tests -> data/analyses.json
python3 -m http.server 8125       # puis http://localhost:8125
```

Les chiffres des pages sont lus dans `data/analyses.json` : relancer `analyser.py` suffit à les mettre à jour.
Les phrases et les verdicts, eux, sont écrits à la main dans les pages : à relire si les résultats changent.

## Nos choix pour les tests

- **Trois familles** : magasin (D1301, D1302), réseau et client (D1509, M1704, D1402), direction commerciale (M1707, H1102).
- **Salaire** : milieu de la fourchette, ou le seul chiffre donné ; CDI hors temps partiel, de 15 000 à 200 000 € brut par an.
- **France Travail seul** pour l'expérience, les débutants et l'anglais : les autres sites ne donnent pas le texte de l'annonce.
- **Seuil** de 5 %, Levene puis Welch, Games-Howell après l'ANOVA, taille d'effet à côté de chaque p-value.
- **Régression** : erreurs types groupées par employeur, parce qu'un même employeur publie plusieurs annonces.

Corrections faites en décembre 2026 : les offres qui n'affichent qu'un seul chiffre de salaire sont comptées ; les annonces
d'« agent commercial indépendant » ne sont plus des CDI ; les conducteurs de travaux et autres métiers sans rapport sont retirés.

## Offres de Welcome to the Jungle

`data/externes/wttj.csv` : offres relevées dans le navigateur, page « jobs-matches » d'un compte connecté (rôle « responsable de magasin », France,
CDI, débutant) : lien de l'offre, métier ROME rattaché, intitulé, employeur, ville, salaire affiché, contrat, date de publication exacte.
Seules les offres qui affichent un salaire et ressemblent aux métiers suivis sont gardées (une dizaine de pages de résultats parcourues).

## Offres d'Indeed et de HelloWork

Ni l'un ni l'autre n'ouvre d'API d'offres : elles sont relevées dans le navigateur le 6 octobre 2026, une recherche par
métier (directeur et responsable de magasin, responsable de boutique, directeur régional, area manager, customer success
manager, responsable service client, key account manager, responsable grands comptes, directeur commercial, business
developer, ingénieur d'affaires), offres du dernier mois avec un salaire et un employeur.

- `data/externes/hellowork.csv` : cinq pages par recherche, avec date (« il y a N jours » ramené à une date), contrat et salaire.
  Les intitulés hors sujet (experts et gestionnaires de service client, postes qualité, RH, exploitation…) sont écartés.
- `data/externes/indeed.csv` : la première page seulement (Indeed demande une connexion dès la page 2), à Paris, Lyon,
  Marseille, Lille, Bordeaux, Toulouse et Nantes ; le relevé s'arrête au premier contrôle anti-robot. Pas de date sur la
  liste : elle est posée au milieu de la fenêtre, comme pour Adzuna. Quatre cartes « pièges » (identifiant factice, copie
  d'une vraie offre) ont été retirées.

Le salaire est réécrit en brut annuel (« 2 400 € / mois » × 12, « 14 € / heure » × 1 820 h). Le doublon se cherche aussi
d'une source à l'autre (même employeur, même intitulé, même département).

## Offres d'Adzuna

`data/externes/adzuna.csv` contient les offres Adzuna relevées dans le navigateur (recherche par métier, filtre « 30 derniers jours »
et salaire minimum, une page ou deux par recherche) : identifiant, métier ROME rattaché, intitulé, employeur, lieu (code INSEE), salaire tel qu'affiché.
`resumer.py` les fusionne avec celles de France Travail et applique les mêmes règles. Adzuna n'affiche ni la date exacte ni le contrat sur la liste :
la date est posée 15 jours avant le relevé (`date_approx`) et un contrat non lu est supposé CDI (`contrat_suppose`).
Pour en ajouter, complétez le CSV puis relancez `scripts/resumer.py`.
Relevé du 6 octobre 2026 pour le groupe retail : directeur et responsable de magasin (D1301), directeur régional,
area manager et multi-sites (D1509), customer success manager et responsable relation ou service client (M1704),
key account manager, account manager et responsable grands comptes (D1402), quatre pages par recherche. Le salaire
y est réécrit au format « 30000 - 40000 € BRUT ANNUEL » et la ville est gardée sans code postal (position retrouvée par son nom).

## Ce qui est gardé dans les chiffres

`scripts/resumer.py` (fonction `nettoyer`) ne garde que les annonces :
- publiées il y a **moins de 2 mois** (`AGE_MAX_JOURS`) ;
- avec un **nom d'entreprise** et un **salaire lisible** (`EXIGER_ENTREPRISE`, `EXIGER_SALAIRE`) ;
- qui ne viennent pas d'une **école ou d'un organisme de formation** (`ECOLES_NOM`, `ECOLES_SECTEUR`) ;
- en **CDI, CDD, intérim, alternance ou freelance** (champ `famille`) ;
- **sans doublon** : même employeur, même intitulé, même département, on garde la plus récente.

Le décompte de ce qui est retiré, et pourquoi, est écrit dans `data/resume.json` (`retires`).
Les consignes graphiques suivent le TD 1 du cours (data.iae-mod.fr) : trace du nettoyage avant le premier graphique (`trace` dans `data/resume.json`),
une phrase de lecture sous chaque graphique (ce qu'on voit, sur combien d'offres, à quelle date), tableaux d'effectifs et de fréquences,
expérience recodée en années, salaire minimum affiché décrit par médiane, moyenne, mode, écart-type, asymétrie et aplatissement face à la loi normale.
Les pages présentent les graphiques dans un ordre de lecture fixe : camemberts pour les parts,
colonnes dans l'ordre naturel (expérience, diplôme, salaire, âge), courbe pour le temps, barres classées pour les palmarès.

## Les métiers suivis

7 codes ROME (la liste vit dans `scripts/extraire.py`, `METIERS`), en deux groupes :

- **Retail & expérience client** — D1301 management de magasin de détail, D1302
  direction de boutique ou de point de vente, D1509 management du réseau
  commercial de détail (directeur de réseau, area manager, chef de secteur),
  M1704 management relation clientèle (expérience client, CRM, service client,
  customer success manager), D1402 relation commerciale grands comptes et
  entreprises (key account manager, ingénieur d'affaires).
- **Direction commerciale & international** — M1707 stratégie commerciale
  (directeur commercial, export ou international, business developer), H1102
  management et ingénierie d'affaires.

Les libellés officiels des codes sont à vérifier avec `scripts/extraire.py --verifier`
puis `--rome <code>` : un code qui ne renvoie aucune offre est probablement mal recopié.

La grille des outils et compétences cherchés dans les annonces est dans
`scripts/resumer.py`, `OUTILS` : management d'équipe, merchandising, KPI,
expérience client (NPS), omnicanal, grands comptes, appels d'offres, import-export,
CRM/ERP et langues.

## La chaîne

```
scripts/extraire.py     (à l'arrêt, faute de clés)  data/brut/ : chaque version d'annonce ; data/actives/ : les offres du jour
data/externes/*.csv     HelloWork, Adzuna, Welcome to the Jungle, Indeed, relevés dans le navigateur
scripts/resumer.py      nettoie, déduplique, place sur la carte
scripts/temoin.py       même nettoyage sur les 23 métiers du marketing du dépôt du cours
scripts/entreprises.py  SIREN, activité et taille de chaque employeur
scripts/puydedome.py    les entreprises du commerce du Puy-de-Dôme, et celles qui publient
scripts/analyser.py     les tests
```

- `assets/site.css`, `assets/nav.js` : l'habillage commun. `assets/etude.js` : les chiffres et graphiques de l'étude.
  `assets/commun.js`, `assets/commun.css` : les filtres et graphiques des pages d'exploration.
- `assets/vendor/` : Chart.js, Leaflet et la police Barlow, copiés ici pour que le site ne dépende d'aucun autre serveur
  (sauf le fond de carte).

## Relancer la collecte un jour

Avec de nouvelles clés francetravail.io : `cp .env.example .env`, y mettre les identifiants, puis `python3 scripts/extraire.py`.
Relancer ensuite les scripts ci-dessus et relire les verdicts.

## Règles

- Les identifiants sont dans `.env` (local) ou dans les secrets du dépôt
  (GitHub) : jamais dans un fichier versionné.
- Un canal, une requête, une date : chaque chiffre du site les affiche.
- Le scraping de LinkedIn, APEC, Indeed ou Welcome to the Jungle est autorisé
  dans ce dépôt tant qu'il reste **partiel** : consultation ponctuelle de
  quelques pages de résultats, sans moisson exhaustive ni automatisation
  quotidienne. Ces sites l'interdisent dans leurs CGU : c'est un choix assumé
  par l'auteur du dépôt, à ses risques. Les chiffres issus de ces sources
  restent partiels, et chaque offre garde sa source (champ `source`) sur le site.
