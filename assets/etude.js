/* Les pages de l'étude : elles lisent data/analyses.json (écrit par scripts/analyser.py), remplissent les chiffres
   du texte et dessinent les graphiques.
   Dans le HTML :  <b data-v="h1.ecart|eur"></b>  = un chiffre ;  <div class="g" data-g="familles"></div>  = un graphique. */
const COUL = { "Magasin": "var(--magasin)", "Réseau et client": "var(--reseau)", "Direction commerciale": "var(--commercial)", "Marketing": "var(--marketing)" };
const FAMILLES = ["Magasin", "Réseau et client", "Direction commerciale"];
const NIV = { charge: "Chargé·e", assistant: "Assistant·e", responsable: "Responsable", directeur: "Directeur·rice", autre: "Autre" };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nbf = (v, d = 0) => Number(v).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d }).replace("-", "−");
const signe = v => v > 0 ? "+" : v < 0 ? "−" : "";
const seuil = (v, s, mots) => mots[s.filter(x => Math.abs(v) >= x).length];
const MOTS = ["quasi nul", "petit", "moyen", "fort"];
const FORMATS = {
  n: v => nbf(v), eur: v => nbf(Math.abs(v)) + "\u00a0€", eurs: v => signe(v) + nbf(Math.abs(v)) + "\u00a0€",
  mille: v => nbf(Math.round(Math.abs(v) / 1000) * 1000) + "\u00a0€", cent: v => nbf(Math.round(Math.abs(v) / 100) * 100) + "\u00a0€",
  d1: v => nbf(v, 1), d2: v => nbf(v, 2), d3: v => nbf(v, 3), abs2: v => nbf(Math.abs(v), 2), pct: v => nbf(v, 1) + "\u00a0%", pct0: v => nbf(v) + "\u00a0%", part: v => nbf(100 * v) + "\u00a0%",
  p: v => v < 0.001 ? "p\u00a0<\u00a00,001" : "p\u00a0=\u00a0" + nbf(v, v < 0.1 ? 3 : 2),
  effet_d: v => seuil(v, [.2, .5, .8], MOTS), effet_eta: v => seuil(v, [.01, .06, .14], MOTS), effet_v: v => seuil(v, [.1, .3, .5], MOTS), effet_r: v => seuil(v, [.1, .3, .5], MOTS),
  exp_pct: v => signe(v) + nbf(Math.abs(100 * (Math.exp(v) - 1))) + "\u00a0%",
  date: v => new Date(v + "T12:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" }).replace(/^1 /, "1er "),
};
const lire = (o, chemin) => chemin.split(".").reduce((x, k) => x == null ? x : x[k], o);

/* ---- Bulle d'aide, la même au survol, au toucher et au clavier ---- */
const bulle = document.body.appendChild(Object.assign(document.createElement("div"), { id: "bulle", role: "status" }));
const montrer = (e, t) => { bulle.textContent = t; bulle.style.display = "block"; const r = e.getBoundingClientRect(), b = bulle.getBoundingClientRect();
  bulle.style.left = Math.max(8, Math.min(innerWidth - b.width - 8, r.left + r.width / 2 - b.width / 2)) + "px"; bulle.style.top = (r.top - b.height - 8 < 4 ? r.bottom + 8 : r.top - b.height - 8) + "px"; };
for (const ev of ["pointerover", "focusin"]) document.addEventListener(ev, e => { const c = e.target.closest?.("[data-b]"); if (c) montrer(c, c.dataset.b); else bulle.style.display = "none"; });
addEventListener("scroll", () => bulle.style.display = "none", { passive: true });

/* ---- Pièces de dessin ---- */
const T = (x, y, t, a = "") => `<text x="${x}" y="${y}" ${a}>${esc(t)}</text>`;
const L = (x1, y1, x2, y2, a = "") => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" ${a}/>`;
const GRIS = 'fill="var(--gris)"', GRILLE = 'stroke="var(--trait)"', REF = 'stroke="var(--gris)" stroke-width="1.5" stroke-dasharray="6 4"';
const k = v => nbf(v / 1000) + "\u00a0k€";
const tableau = (tetes, lignes) => `<div class="table"><table><thead><tr>${tetes.map((t, i) => `<th${i ? ' class="n"' : ""}>${esc(t)}</th>`).join("")}</tr></thead><tbody>${lignes.map(l => `<tr>${l.map((c, i) => `<td${i ? ' class="n"' : ""}>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;

/* Points et intervalles sur un axe commun : écarts post hoc, coefficients. lignes : {l, v, lo, hi, c, b} */
function foret(w, lignes, { titre, bornes, fmt = v => signe(v) + nbf(Math.abs(v / 1000)) + "\u00a0k€", ref = "aucun écart" }) {
  const haut = 26, h = 58, H = haut + lignes.length * h + 26, [a, b] = bornes, x = v => 8 + (v - a) / (b - a) * (w - 16);
  const pas = [1e3, 2e3, 5e3, 1e4, 2e4].find(p => (b - a) / p <= Math.max(4, w / 90)), t = []; for (let v = Math.ceil(a / pas) * pas; v <= b; v += pas) t.push(v);
  return `<svg viewBox="0 0 ${w} ${H}" height="${H}" role="img" aria-label="${esc(titre)}">` + t.map(v => L(x(v), haut - 6, x(v), H - 22, v ? GRILLE : REF) + T(x(v), H - 4, v ? fmt(v) : "0", `text-anchor="middle" ${GRIS}`)).join("") +
    T(x(0), 12, ref, `text-anchor="${x(0) > w - 60 ? "end" : x(0) < 60 ? "start" : "middle"}" ${GRIS}`) +
    lignes.map((o, i) => { const y = haut + i * h, nul = o.lo <= 0 && o.hi >= 0, c = nul ? "#8a8a94" : o.c || "var(--encre)";
      return `<g tabindex="0" data-b="${esc(o.b)}"><rect x="0" y="${y}" width="${w}" height="${h}" fill="transparent"/>` + `<rect x="4" y="${y + 3}" width="${o.l.length * 6.9 + 8}" height="21" fill="var(--fond-g,#fff)"/>` + T(8, y + 18, o.l) +
        L(x(Math.max(a, o.lo)), y + 38, x(Math.min(b, o.hi)), y + 38, `stroke="${c}" stroke-width="2"`) + `<circle cx="${x(o.v)}" cy="${y + 38}" r="6" fill="${c}" stroke="#fff" stroke-width="2"/></g>`; }).join("") + "</svg>";
}
/* Une barre par catégorie, en pourcentage, avec la moyenne d'ensemble en pointillé */
function barresPct(w, lignes, moyenne, titre) {
  const max = Math.max(...lignes.map(l => l.v)) * 1.18, haut = 24, h = 54, H = haut + lignes.length * h, x = v => v / max * (w - 60);
  const y = i => haut + i * h, halo = 'paint-order="stroke" stroke="var(--fond-g,#fff)" stroke-width="6"';
  return `<svg viewBox="0 0 ${w} ${H}" height="${H}" role="img" aria-label="${esc(titre)}">` +
    lignes.map((o, i) => `<path d="M0 ${y(i) + 23}h${x(o.v) - 4}q4 0 4 4v12q0 4-4 4h${-(x(o.v) - 4)}z" fill="${o.c}"/>`).join("") +
    (moyenne == null ? "" : L(x(moyenne), haut, x(moyenne), H - 4, REF) + T(x(moyenne), 14, "ensemble : " + nbf(moyenne, 1) + "\u00a0%", `text-anchor="middle" ${GRIS}`)) +
    lignes.map((o, i) => T(0, y(i) + 16, o.l, halo) + T(x(o.v) + 8, y(i) + 38, nbf(o.v, 1) + "\u00a0%", 'font-weight="600" ' + halo) + `<rect tabindex="0" data-b="${esc(o.b)}" x="0" y="${y(i)}" width="${w}" height="${h}" fill="transparent"/>`).join("") + "</svg>";
}

const GRAPHES = {
  /* Histogrammes superposés, même axe : la distribution des salaires de chaque famille */
  familles(w, A) {
    const a = 15000, b = 100000, pas = 2500, n = (b - a) / pas, rang = 118, H = 3 * rang + 30, x = v => (Math.min(v, b) - a) / (b - a) * w, bw = w / n;
    const hs = FAMILLES.map(f => { const h = Array(n).fill(0); A.points[f].forEach(v => h[Math.min(n - 1, Math.floor((v - a) / pas))]++); return h.map(v => 100 * v / A.points[f].length); });
    const max = Math.max(...hs.flat());
    let s = [20, 40, 60, 80].map(v => L(x(v * 1000), 0, x(v * 1000), H - 24, GRILLE) + (v === 80 && w < 460 ? "" : T(x(v * 1000), H - 4, v + "\u00a0k€", `text-anchor="middle" ${GRIS}`))).join("") + T(w, H - 4, "100 k€ et +", `text-anchor="end" ${GRIS}`);
    FAMILLES.forEach((f, i) => { const bas = (i + 1) * rang, g = A.h2.groupes[f], m = x(g.mediane);
      s += hs[i].map((v, j) => { const h = v / max * (rang - 44); return `<g data-b="${esc(`${f} : ${nbf(v, 1)} % des offres entre ${nbf(a + j * pas)} et ${j === n - 1 ? "plus de 100 000" : nbf(a + (j + 1) * pas)} €`)}"><rect x="${j * bw}" y="${bas - rang + 34}" width="${bw}" height="${rang - 34}" fill="transparent"/>${v ? `<rect x="${j * bw + 1}" y="${bas - h}" width="${Math.max(1, bw - 2)}" height="${h}" rx="2" fill="${COUL[f]}"/>` : ""}</g>`; }).join("") +
        L(0, bas, w, bas, 'stroke="#9a9aa3"') + L(m, bas - rang + 26, m, bas, 'stroke="var(--encre)" stroke-width="1.5" stroke-dasharray="6 4" pointer-events="none"') +
        T(0, bas - rang + 20, f, 'font-weight="600"') + T(Math.max(m, w < 520 ? 190 : 170), bas - rang + 20, `médiane ${nbf(g.mediane)} €`, m > (w < 520 ? 190 : 170) ? 'text-anchor="middle"' : ""); });
    return [`<svg viewBox="0 0 ${w} ${H}" height="${H}" role="img" aria-label="Distribution des salaires affichés par famille de métiers">${s}</svg>`,
      tableau(["Famille", "Offres", "1er quartile", "Médiane", "Moyenne", "3e quartile", "Écart-type"], FAMILLES.map(f => { const g = A.h2.groupes[f]; return [f, nbf(g.n), ...["q1", "mediane", "moyenne", "q3", "ecart_type"].map(c => nbf(g[c]) + "\u00a0€")]; }))];
  },
  /* À niveau égal : médiane et moitié centrale des offres */
  niveaux(w, A) {
    const lig = ["charge", "responsable", "directeur"].flatMap(nv => FAMILLES.filter(f => A.niveaux[f][nv]).map(f => ({ nv, f, ...A.niveaux[f][nv] })));
    const a = 20000, b = 90000, x = v => (v - a) / (b - a) * (w - 72); let y = 0, prec = "", s = "";
    for (const o of lig) { if (o.nv !== prec) { y += prec ? 16 : 0; s += T(0, y + 16, NIV[o.nv], 'font-weight="600" font-size="16"'); y += 24; prec = o.nv; }
      s += `<g tabindex="0" data-b="${esc(`${NIV[o.nv]}, ${o.f} : médiane ${nbf(o.mediane)} €, la moitié des offres entre ${nbf(o.q1)} et ${nbf(o.q3)} € (${o.n} offres)`)}"><rect x="0" y="${y}" width="${w}" height="30" fill="transparent"/><rect x="${x(o.q1)}" y="${y + 11}" width="${x(o.q3) - x(o.q1)}" height="8" rx="4" fill="${COUL[o.f]}" opacity=".3"/><circle cx="${x(o.mediane)}" cy="${y + 15}" r="7" fill="${COUL[o.f]}" stroke="#fff" stroke-width="2"/>` + T(x(o.q3) + 8, y + 20, nbf(o.mediane) + "\u00a0€") + "</g>"; y += 30; }
    const H = y + 26, axe = [20, 40, 60, 80].map(v => L(x(v * 1000), 0, x(v * 1000), y, GRILLE) + T(x(v * 1000), H - 4, v + "\u00a0k€", `text-anchor="${v === 20 ? "start" : "middle"}" ${GRIS}`)).join("");
    return [`<svg viewBox="0 0 ${w} ${H}" height="${H}" role="img" aria-label="Salaire médian par niveau de poste et famille">${axe}${s}</svg>`, tableau(["Niveau et famille", "Offres", "1er quartile", "Médiane", "3e quartile"], lig.map(o => [NIV[o.nv] + ", " + o.f, nbf(o.n), nbf(o.q1) + "\u00a0€", nbf(o.mediane) + "\u00a0€", nbf(o.q3) + "\u00a0€"]))];
  },
  metiers(w, A) {
    const M = A.metiers, a = 20000, b = 75000, x = v => (Math.min(v, b) - a) / (b - a) * (w - 8), h = 50, H = M.length * h + 26;
    return [`<svg viewBox="0 0 ${w} ${H}" height="${H}" role="img" aria-label="Salaire médian des sept métiers">` + [20, 30, 40, 50, 60, 70].map(v => L(x(v * 1000), 0, x(v * 1000), H - 22, GRILLE) + T(x(v * 1000), H - 4, v + "\u00a0k€", `text-anchor="${v === 20 ? "start" : "middle"}" ${GRIS}`)).join("") +
      M.map((m, i) => `<g tabindex="0" data-b="${esc(`${m.libelle} (${m.code}) : médiane ${nbf(m.mediane)} €, la moitié des offres entre ${nbf(m.q1)} et ${nbf(m.q3)} € (${m.n} offres)`)}"><rect x="0" y="${i * h}" width="${w}" height="${h}" fill="transparent"/>` + T(0, i * h + 17, m.libelle, 'paint-order="stroke" stroke="var(--fond-g,#fff)" stroke-width="5"') + `<rect x="${x(m.q1)}" y="${i * h + 29}" width="${x(m.q3) - x(m.q1)}" height="8" rx="4" fill="${COUL[m.famille]}" opacity=".3"/><circle cx="${x(m.mediane)}" cy="${i * h + 33}" r="7" fill="${COUL[m.famille]}" stroke="#fff" stroke-width="2"/></g>`).join("") + "</svg>",
      tableau(["Métier", "Offres", "1er quartile", "Médiane", "Moyenne", "3e quartile"], M.map(m => [`${m.libelle} (${m.code})`, nbf(m.n), nbf(m.q1) + "\u00a0€", nbf(m.mediane) + "\u00a0€", nbf(m.moyenne) + "\u00a0€", nbf(m.q3) + "\u00a0€"]))];
  },
  posthoc: (w, A) => paires(w, A.h2.paires, "Écarts de salaire moyen entre familles"),
  temoin: (w, A) => paires(w, A.temoin.anova.paires, "Écarts de salaire moyen avec le marketing, France Travail seul"),
  taille: (w, A) => paires(w, A.entreprises.anova.paires, "Écarts de salaire moyen selon la taille de l'entreprise, tous métiers"),
  taille_magasin: (w, A) => paires(w, A.entreprises.magasin.paires, "Écarts de salaire moyen selon la taille de l'entreprise, postes en magasin"),
  modeles(w, A) {
    const lig = ["Magasin", "Réseau et client"].flatMap(f => A.h3.modeles.map(m => { const c = m.coefs[f]; return { l: `${f}, ${m.nom.replace("+ ", "avec ").replace("Famille", "famille")}`, v: c.b, lo: c.ic[0], hi: c.ic[1], c: COUL[f], b: `${FORMATS.eurs(c.b)} (entre ${FORMATS.eurs(c.ic[0])} et ${FORMATS.eurs(c.ic[1])}), ${FORMATS.p(c.p)}` }; }));
    return [foret(w, lig, { titre: "Écart avec la direction commerciale selon les variables contrôlées", bornes: [-22000, 3000], ref: "direction commerciale" }), tableau(["Écart avec la direction commerciale", "Euros", "Intervalle à 95 %", "p"], lig.map(o => [o.l, FORMATS.eurs(o.v), `${FORMATS.eurs(o.lo)} à ${FORMATS.eurs(o.hi)}`, o.b.split("), ")[1]]))];
  },
  coefs(w, A) {
    const C = A.h3.avec_anglais.coefs, noms = { responsable: "Responsable plutôt que chargé·e", directeur: "Directeur·rice plutôt que chargé·e", "Magasin": "Magasin plutôt que direction commerciale", "Réseau et client": "Réseau et client plutôt que direction commerciale", "Année d'expérience": "Une année d'expérience en plus", "Île-de-France": "En Île-de-France", "Anglais cité": "Anglais cité dans l'annonce" };
    const lig = Object.keys(noms).map(n => ({ l: noms[n], v: C[n].b, lo: C[n].ic[0], hi: C[n].ic[1], c: COUL[n], b: `${FORMATS.eurs(C[n].b)} (entre ${FORMATS.eurs(C[n].ic[0])} et ${FORMATS.eurs(C[n].ic[1])}), ${FORMATS.p(C[n].p)}, VIF ${nbf(C[n].vif, 1)}` })).sort((a, b) => b.v - a.v);
    return [foret(w, lig, { titre: "Effet de chaque variable sur le salaire affiché, toutes choses égales par ailleurs", bornes: [-19000, 16000], ref: "aucun effet" }), tableau(["Variable", "Effet", "Intervalle à 95 %", "p, VIF"], lig.map(o => [o.l, FORMATS.eurs(o.v), `${FORMATS.eurs(o.lo)} à ${FORMATS.eurs(o.hi)}`, o.b.split("), ")[1]]))];
  },
  debutants: (w, A) => parts(w, A.h5, "acceptent un débutant"),
  anglais: (w, A) => parts(w, A.h6, "citent l'anglais"),
  intermediaires: (w, A) => parts(w, A.entreprises.intermediaires, "passent par un intermédiaire"),
  affichage: (w, A) => [barresPct(w, FAMILLES.map(f => ({ l: f, v: A.affichage[f][2], c: COUL[f], b: `${f} : ${nbf(A.affichage[f][1])} offres sur ${nbf(A.affichage[f][0])} affichent un salaire` })), null, "Part des offres qui affichent un salaire"), tableau(["Famille", "Offres", "Avec salaire", "Part"], FAMILLES.map(f => [f, nbf(A.affichage[f][0]), nbf(A.affichage[f][1]), nbf(A.affichage[f][2], 1) + "\u00a0%"]))],
  competences: (w, A) => trois(w, A.marche.competences, "Part des annonces qui citent chaque compétence", "Compétence"),
  regions: (w, A) => trois(w, A.marche.regions, "Part des offres par région", "Région"),
  /* Offres actives à chaque relevé, une ligne par famille, nommée à son extrémité */
  mouvement(w, A) {
    const M = A.marche.mouvement, jours = M.dates.map(d => Date.parse(d)), H = 250, bas = H - 26, dr = w < 460 ? 96 : 150, g = 40, x = i => g + (jours[i] - jours[0]) / (jours[3] - jours[0]) * (w - g - dr), y = v => bas - (v - 1000) / 700 * (bas - 14);
    const court = { "Réseau et client": "Réseau", "Direction commerciale": "Direction com." }, date = d => new Date(d).toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
    const fin = FAMILLES.map(f => ({ f, y: y(M.actives[f].at(-1)) })).sort((a, b) => a.y - b.y); fin.forEach((o, i) => { if (i && o.y - fin[i - 1].y < 18) o.y = fin[i - 1].y + 18; });
    const s = [1000, 1200, 1400, 1600].map(v => L(g, y(v), w - dr, y(v), GRILLE) + T(0, y(v) + 5, nbf(v), GRIS)).join("") + M.dates.map((d, i) => T(x(i), H - 4, date(d), `text-anchor="middle" ${GRIS}`)).join("") +
      FAMILLES.map(f => `<polyline points="${M.actives[f].map((v, i) => x(i) + "," + y(v)).join(" ")}" fill="none" stroke="${COUL[f]}" stroke-width="2"/>` + M.actives[f].map((v, i) => `<circle tabindex="0" data-b="${esc(`${f}, ${date(M.dates[i])} : ${nbf(v)} offres actives`)}" cx="${x(i)}" cy="${y(v)}" r="5" fill="${COUL[f]}" stroke="var(--fond-g,#fff)" stroke-width="2"/>`).join("")).join("") +
      fin.map(o => T(w - dr + 12, o.y + 5, w < 460 ? court[o.f] || o.f : o.f)).join("");
    return [`<svg viewBox="0 0 ${w} ${H}" height="${H}" role="img" aria-label="Offres actives par famille, du 6 au 26 octobre 2026">${s}</svg>`, tableau(["Famille", ...M.dates.map(date)], FAMILLES.map(f => [f, ...M.actives[f].map(v => nbf(v))]))];
  },
  taille63: (w, A) => parts(w, A.puydedome.test, "ont publié une annonce", "Taille", "entreprises"),
  entonnoir(w, A, R) {
    const t = R.trace.filter((x, i) => !i || x[2]), max = t[0][1], h = 50, x = v => v / max * (w - 70);
    return [`<svg viewBox="0 0 ${w} ${t.length * h}" height="${t.length * h}" role="img" aria-label="Le nettoyage, étape par étape">` + t.map((o, i) => `<g tabindex="0" data-b="${esc(o[2] ? `${nbf(o[2])} offres retirées à cette étape` : "Toutes les offres collectées")}"><rect x="0" y="${i * h}" width="${w}" height="${h}" fill="transparent"/>` + T(0, i * h + 16, o[0] + (o[2] ? ` (− ${nbf(o[2])})` : "")) + `<path d="M0 ${i * h + 23}h${x(o[1]) - 4}q4 0 4 4v8q0 4-4 4h${-(x(o[1]) - 4)}z" fill="${i === t.length - 1 ? "var(--encre)" : "#a3a3ad"}"/>` + T(x(o[1]) + 8, i * h + 36, nbf(o[1]), 'font-weight="600"') + "</g>").join("") + "</svg>", tableau(["Étape", "Offres restantes", "Retirées"], t.map(o => [o[0], nbf(o[1]), nbf(o[2])]))];
  },
};
function paires(w, P, titre) {
  const lig = P.map(p => ({ l: `${p.b} par rapport à ${p.a}`, v: p.ecart, lo: p.ic[0], hi: p.ic[1], b: `${FORMATS.eurs(p.ecart)} (entre ${FORMATS.eurs(p.ic[0])} et ${FORMATS.eurs(p.ic[1])}), ${FORMATS.p(p.p)}, d = ${nbf(p.d, 2)}` }));
  const m = Math.max(...lig.flatMap(o => [o.lo, o.hi, 0])), n = Math.min(...lig.flatMap(o => [o.lo, o.hi, 0]));
  return [foret(w, lig, { titre, bornes: [n - 1500, m + 1500] }), tableau(["Comparaison", "Écart", "Intervalle à 95 %", "p et taille d'effet"], lig.map(o => [o.l, FORMATS.eurs(o.v), `${FORMATS.eurs(o.lo)} à ${FORMATS.eurs(o.hi)}`, o.b.split("), ")[1]]))];
}
/* Trois familles sur une même ligne : un point par famille */
function trois(w, lignes, titre, tete) {
  const max = Math.max(...lignes.flatMap(l => l[1])) * 1.08, h = 46, H = lignes.length * h + 24, x = v => 8 + v / max * (w - 40), pas = max > 40 ? 20 : 10, t = []; for (let v = 0; v <= max; v += pas) t.push(v);
  return [`<svg viewBox="0 0 ${w} ${H}" height="${H}" role="img" aria-label="${esc(titre)}">` + t.map(v => L(x(v), 0, x(v), H - 20, GRILLE) + T(x(v), H - 4, v + "\u00a0%", `text-anchor="${v ? "middle" : "start"}" ${GRIS}`)).join("") +
    lignes.map(([l, v], i) => { const y = i * h + 31; return T(0, i * h + 16, l, 'paint-order="stroke" stroke="var(--fond-g,#fff)" stroke-width="5"') + L(x(Math.min(...v)), y, x(Math.max(...v)), y, 'stroke="#a3a3ad" stroke-width="2"') + v.map((p, j) => `<circle tabindex="0" data-b="${esc(`${l}, ${FAMILLES[j]} : ${nbf(p, 1)} %`)}" cx="${x(p)}" cy="${y + (v.some((q, n) => n !== j && Math.abs(x(q) - x(p)) < 13) ? (j - 1) * 8 : 0)}" r="${v.some((q, n) => n !== j && Math.abs(x(q) - x(p)) < 13) ? 5 : 7}" fill="${COUL[FAMILLES[j]]}" stroke="var(--fond-g,#fff)" stroke-width="2"/>`).join(""); }).join("") + "</svg>",
    tableau([tete, ...FAMILLES], lignes.map(([l, v]) => [l, ...v.map(p => nbf(p, 1) + "\u00a0%")]))];
}
function parts(w, t, verbe, tete = "Famille", unite = "offres") {
  const oui = t.observe.reduce((s, x) => s + x[0], 0), lig = t.ordre.map((f, i) => ({ l: f, v: t.part[i], c: COUL[f] || "var(--encre)", b: `${f} : ${nbf(t.observe[i][0])} ${unite} sur ${nbf(t.observe[i][0] + t.observe[i][1])} ${verbe} ; sans lien, on en attendrait ${nbf(t.theorique[i][0], 1)}` }));
  return [barresPct(w, lig, 100 * oui / t.n, `Part des ${unite} qui ${verbe}`), tableau([tete, "Oui, observé", "Oui, théorique", "Non, observé", "Non, théorique", "Poids dans le chi²"], t.ordre.map((f, i) => [f, nbf(t.observe[i][0]), nbf(t.theorique[i][0], 1), nbf(t.observe[i][1]), nbf(t.theorique[i][1], 1), nbf(t.contributions[i][0] + t.contributions[i][1], 1)]))];
}

/* Le code-barres d'une étiquette : 40 traits, un tous les 2,5 % des offres, posés à leur salaire (échelle 15 à 100 k€). */
function codeBarres(svg, A) {
  const v = A.points[svg.dataset.code]; svg.setAttribute("viewBox", "0 0 200 38"); svg.setAttribute("preserveAspectRatio", "none");
  svg.innerHTML = Array.from({ length: 40 }, (_, i) => { const x = (Math.min(100000, v[Math.floor((i + .5) / 40 * v.length)]) - 15000) / 85000 * 198; return `<rect x="${x.toFixed(1)}" width="1.3" height="38"/>`; }).join("");
}

const Etude = {
  async demarrer(suite) {
    try {
      const besoin = document.querySelector('[data-g="entonnoir"],[data-r]');
      const [A, R] = await Promise.all([fetch("data/analyses.json", { cache: "no-cache" }).then(r => r.json()), besoin ? fetch("data/resume.json", { cache: "no-cache" }).then(r => r.json()) : null]);
      document.querySelectorAll("[data-si]").forEach(e => { if (!lire(A, e.dataset.si)) e.remove(); });
      document.querySelectorAll("[data-v]").forEach(e => { const [c, f = "n"] = e.dataset.v.split("|"), v = lire(A, c); if (v == null) console.error("chiffre absent :", c); else e.textContent = FORMATS[f](v); });
      document.querySelectorAll("svg[data-code]").forEach(s => codeBarres(s, A));
      document.querySelectorAll("[data-g]").forEach(e => {
        const plus = document.createElement("details"); plus.className = "chiffres-g"; plus.innerHTML = "<summary>Voir les chiffres</summary><div></div>"; e.after(plus);
        let large = 0; const dessiner = () => { const w = Math.floor(e.clientWidth); if (!w || w === large) return; large = w; const [svg, tab] = GRAPHES[e.dataset.g](w, A, R); e.innerHTML = svg; plus.lastChild.innerHTML = tab; };
        dessiner(); new ResizeObserver(dessiner).observe(e);
      });
      if (suite) suite(A, R);
      if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
    } catch (e) { console.error(e); const m = document.createElement("p"); m.className = "note"; m.textContent = "Les chiffres n'ont pas pu être chargés. Rechargez la page."; document.querySelector("main").prepend(m); }
  }
};
