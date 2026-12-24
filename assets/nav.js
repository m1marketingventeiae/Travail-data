/* L'en-tête et le pied, identiques sur toutes les pages. Chemins relatifs : le site vit dans /Travail-data/ sur GitHub Pages. */
(() => {
  const PAGES = [["index.html", "L'étude"], ["marche.html", "Le marché"], ["tests.html", "Les tests"], ["situer.html", "Situer une offre"], ["recommandations.html", "Recommandations"], ["donnees.html", "Les données"], ["explorer.html", "Annexe"]];
  const EXPLORER = ["explorer.html", "salaires.html", "exigences.html", "recruteurs.html", "mouvement.html", "desordre.html"];
  const ici = location.pathname.split("/").pop() || "index.html";
  const actif = u => u === ici || (u === "explorer.html" && EXPLORER.includes(ici));
  document.currentScript.insertAdjacentHTML("beforebegin", `<header class="entete"><div><a class="marque" href="index.html">Quitter le magasin ?</a><nav aria-label="Pages du site">${PAGES.map(([u, t]) => `<a href="${u}"${actif(u) ? ' aria-current="page"' : ""}>${t}</a>`).join("")}</nav></div></header>`);
  addEventListener("DOMContentLoaded", () => document.body.insertAdjacentHTML("beforeend", `<footer class="pied"><div>
    <p>Dossier de groupe, M1 Marketing-vente, IAE Clermont Auvergne. Données arrêtées au 26 octobre 2026 : annonces de France Travail, HelloWork, Adzuna, Welcome to the Jungle et Indeed.</p>
    <p>Un salaire affiché n'est pas un salaire versé. <a href="recommandations.html#limites">Lire les limites</a>. <a href="https://github.com/m1marketingventeiae/Travail-data">Code et données sur GitHub</a>, à partir du <a href="https://github.com/VincentFavarin/metier">dépôt du cours</a>.</p></div></footer>`));
})();
