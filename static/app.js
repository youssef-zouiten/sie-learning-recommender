/* Bawsala — espace étudiant (JavaScript sans framework).
   Organisation : 1. outils  2. session  3. routeur  4. pages publiques  5. carte de ressource
   6. pages de l'étudiant  7. mini-quiz  8. temps de consultation. */
"use strict";

/* ===================================================================== 1. outils */
const $ = (sel, root = document) => root.querySelector(sel);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pct = (x) => (x == null ? "–" : Math.round(100 * x) + " %");
const fmtDate = (ts) => new Date(ts * 1000).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });
const LEVELS = ["débutant", "intermédiaire", "avancé"];
const LANGS = { fr: "Français", en: "English", ar: "العربية" };

const icon = (name) => `<svg class="ico" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const fmtDuration = (min) => (min < 60 ? `${min} min` : `${Math.floor(min / 60)} h${min % 60 ? " " + String(min % 60).padStart(2, "0") : ""}`);
/* Icônes en papier découpé, une par thème ; un thème ajouté plus tard prend le livre. */
const paper = (name) => `<svg class="paper" aria-hidden="true"><use href="#p-${name}"/></svg>`;
const THEME_ICONS = {
  "Blockchain": "link", "Computer Vision": "eye", "Data Engineering": "data", "Deep Learning": "layers",
  "Educational Data Mining": "lens", "Explainable AI": "bulb", "IA pour l'éducation": "cap", "Knowledge Tracing": "route",
  "LLM et IA générative": "write", "Learning Analytics": "steps", "MLOps et déploiement": "cloud", "Machine Learning": "ml",
  "NLP et Transformers": "nlp", "Optimisation": "target", "Pédagogie numérique": "screen", "RAG et agents": "folder",
  "Statistiques et probabilités": "bell", "Systèmes de recommandation": "reco", "Systèmes tutoriels intelligents": "compass",
  "Éthique et protection des données": "shield",
};
const tile = (theme) => `<span class="tile" title="${esc(theme)}">${paper(THEME_ICONS[theme] || "book")}</span>`;
const LEVEL_CLASS = { "débutant": "lv-1", "intermédiaire": "lv-2", "avancé": "lv-3" };

function toast(msg, action) {                          // action facultative : { label, run }
  document.querySelectorAll(".toast").forEach((old) => old.remove());
  const t = document.createElement("div");
  t.className = "toast";
  t.setAttribute("role", "status");
  t.textContent = msg;
  if (action) {
    const b = document.createElement("button");
    b.textContent = action.label;
    b.onclick = () => { t.remove(); action.run(); };
    t.append(b);
  }
  document.body.appendChild(t);
  setTimeout(() => t.remove(), action ? 7000 : 2600);
}

/* Confirmation avant une action qui ne s'annule pas ; renvoie true si l'étudiant confirme. */
function ask(title, text, label) {
  return new Promise((resolve) => {
    const d = document.createElement("dialog");
    d.className = "ask";
    d.innerHTML = `<h2>${title}</h2><p>${text}</p><div class="row"><span class="spacer"></span><button value="no" autofocus>Annuler</button><button class="danger" value="yes">${label}</button></div>`;
    const done = (yes) => { d.remove(); resolve(yes); };   // sans attendre l'événement « close », parfois tardif
    d.onclick = (e) => { const b = e.target.closest("button"); if (b) done(b.value === "yes"); };
    d.oncancel = () => done(false);                        // touche Échap
    document.body.append(d);
    d.showModal();
  });
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers.Authorization = "Bearer " + state.token;
  let res;
  try { res = await fetch(path, { ...options, headers }); }
  catch (_) { throw new Error("Connexion impossible. Vérifiez votre réseau, puis réessayez."); }
  // sur /api/auth/password, 401 signifie « mot de passe actuel incorrect » : la session reste valable
  if (res.status === 401 && state.token && path !== "/api/auth/password") { logout(false); throw new Error("Session expirée, reconnectez-vous."); }
  const body = res.headers.get("content-type")?.includes("json") ? await res.json() : null;
  if (!res.ok) {
    const d = body?.detail;
    throw new Error(Array.isArray(d) ? d.map((x) => x.msg).join(" · ") : d || "Erreur " + res.status);
  }
  return body;
}
const post = (p, body) => api(p, { method: "POST", body: JSON.stringify(body || {}) });
const put = (p, body) => api(p, { method: "PUT", body: JSON.stringify(body || {}) });
const del = (p) => api(p, { method: "DELETE" });

/* Change de page ; si l'adresse est déjà la bonne, redessine (évite un double rendu et une double liste). */
function go(hash) {
  if (location.hash === hash) render();
  else location.hash = hash;
}

/* ===================================================================== 2. session */
const state = { token: localStorage.getItem("sie_token"), me: null, themes: [], options: null, reco: null, opened: {}, from: null, draft: null, scroll: null };

function saveSession(data) {
  state.token = data.token;
  state.me = data.user;
  localStorage.setItem("sie_token", data.token);
  localStorage.removeItem("sie_uid");               // ancien code de la version précédente, désormais inutile
}

async function logout(callServer = true) {
  if (callServer && state.token) { try { await post("/api/auth/logout"); } catch (_) { /* déjà expiré */ } }
  state.token = null; state.me = null; state.opened = {}; quizCtx = null;
  $("#returnBar")?.remove();
  localStorage.removeItem("sie_token");
  sessionStorage.removeItem("sie_filters"); sessionStorage.removeItem("sie_page"); sessionStorage.removeItem(CHOICE_KEY);   // recherche du compte précédent
  go("#/");
}

function applyTheme(t) {
  document.documentElement.dataset.theme = t;
  localStorage.setItem("sie_theme", t);
}
applyTheme(localStorage.getItem("sie_theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));

/* ===================================================================== 3. routeur */
const PAGES = { dashboard, recos, catalog, path: pathPage, progress, history: historyPage, favorites, profile, privacy, item: itemPage };

const TITLES = { dashboard: "Accueil", recos: "Pour vous", catalog: "Catalogue", path: "Mes parcours", progress: "Ma progression", history: "Historique",
  favorites: "Favoris", profile: "Profil", privacy: "Confidentialité", item: "Ressource" };
const SKELETON = `<div class="skeleton" aria-busy="true"><span class="sr">Chargement…</span><i class="sk-title"></i><i class="sk-wide"></i><div><i></i><i></i><i></i></div></div>`;

/* Les affichages passent l'un après l'autre : une page lente ne peut pas écraser la page demandée ensuite. */
let renderQueue = Promise.resolve(), renderLast = 0;
function render() {
  const mine = ++renderLast;
  return (renderQueue = renderQueue.catch(() => {}).then(() => (mine === renderLast ? draw() : null)));
}

function pageError(e) {
  $("#view").innerHTML = `<section class="panel empty-state" role="alert"><h1>Cette page n'a pas pu s'afficher</h1><p class="muted">${esc(e.message)}</p><button class="primary" id="retry">Réessayer</button></section>`;
  $("#retry").onclick = render;
}

async function draw() {
  const [route, arg] = (location.hash.replace("#/", "") || "").split("?")[0].split("/");
  state.arg = arg ? decodeURIComponent(arg) : null;
  if (!state.token) return renderPublic(route);
  try {
    state.me = await api("/api/me");
    if (!state.options) { state.options = await api("/api/options"); state.themes = state.options.themes; }
  } catch (e) {
    if (!state.token) return renderPublic("login");
    $("#public").classList.add("hidden"); $("#app").classList.remove("hidden");
    return pageError(e);                               // panne réseau : la session reste valable
  }
  $("#public").classList.add("hidden");
  $("#app").classList.remove("hidden");
  const name = state.me.username || "étudiant·e";     // pseudonyme choisi à l'inscription, jamais le nom réel
  $("#avatar").textContent = name.slice(0, 2).toUpperCase();
  $("#hello").innerHTML = `<b title="${esc(name)}">${esc(name)}</b><small>Cohorte ${esc(state.me.cohort)}</small>`;
  closeMenu();
  $("#app").classList.toggle("onboarding", !state.me.onboarded);
  if (!state.me.onboarded) { document.title = "Personnalisation · Bawsala"; return onboarding(); }
  const page = PAGES[route] ? route : "dashboard";
  if (page !== "item") state.from = null;            // l'origine ne vaut que pour la fiche ouverte depuis une carte
  document.title = `${TITLES[page]} · Bawsala`;
  document.querySelectorAll("#nav a, #tabbar a").forEach((a) => {
    a.classList.toggle("active", a.dataset.page === page);
    if (a.dataset.page === page) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  $("#view").onclick = null;                        // évite de garder le gestionnaire de la page précédente
  $("#view").innerHTML = SKELETON;
  try { await PAGES[page](); } catch (e) {
    if (!state.token) return;                          // session expirée : la page de connexion est déjà demandée
    pageError(e);
  }
}
window.addEventListener("hashchange", async () => {
  await render();
  if (!state.me?.onboarded) return;
  const back = state.scroll?.hash === location.hash;    // retour d'une fiche : on retrouve sa place dans la liste
  scrollTo(0, back ? state.scroll.y : 0);
  if (!location.hash.startsWith("#/item/")) state.scroll = null;
  $("#view").focus({ preventScroll: true });            // le lecteur d'écran repart du contenu
});

/* ===================================================================== 4. pages publiques */
const CONSENT_TEXT = `
  <ul class="small">
    <li><b>Responsable :</b> binôme du mini-projet RecSys, Master SIE, ENS Meknès (usage pédagogique).</li>
    <li><b>Données collectées :</b> identifiant que vous choisissez (pas votre nom), cohorte TN/TA, préférences,
        ressources ouvertes, temps de lecture, notes, complétions et scores aux mini-quiz.</li>
    <li><b>Finalités :</b> vous recommander des ressources et évaluer le système (résultats publiés de façon agrégée).</li>
    <li><b>Expérimentation :</b> vous êtes affecté·e au hasard à l'une de deux versions du système (test A/B).</li>
    <li><b>Vos droits (Loi 09-08) :</b> accès, rectification, opposition et suppression à tout moment depuis « Mes données ».</li>
    <li><b>Conservation :</b> jusqu'à la fin de l'évaluation du module, puis suppression.</li>
  </ul>`;

function renderPublic(route) {
  $("#app").classList.add("hidden");
  const box = $("#public");
  document.title = `${{ login: "Connexion", register: "Créer un compte", claim: "Ancien compte" }[route] || "Ressources pour le Master SIE"} · Bawsala`;
  box.classList.remove("hidden");
  if (route === "login") return loginPage(box);
  if (route === "register") return registerPage(box);
  if (route === "claim") return claimPage(box);
  landingPage(box);
}

/* ----- accueil public : l'outil de recherche fonctionne dès le premier écran, sans compte ----- */
const CHOICE_KEY = "sie_choice";                          // choix gardés dans l'onglet jusqu'à la personnalisation
function savedChoice() {
  try { return JSON.parse(sessionStorage.getItem(CHOICE_KEY)) || null; } catch (_) { return null; }
}

function landingPage(box) {
  const choice = { theme: "Machine Learning", level: "débutant", lang: "fr", ...savedChoice() };
  const quick = ["Machine Learning", "Data Engineering", "NLP et Transformers", "Systèmes de recommandation", "Learning Analytics"];
  const langNames = { fr: "Français", en: "Anglais", ar: "Arabe" };
  const short = { "NLP et Transformers": "NLP", "Systèmes de recommandation": "Recomman\u00addation" };
  const choices = (name, label, values, labels) => `<label class="drop"><span class="sr">${label}</span><select name="${name}">${values.map((v) => `<option value="${esc(v)}" ${choice[name] === v ? "selected" : ""}>${esc(labels[v])}</option>`).join("")}</select>${icon("chevron")}</label>`;
  box.innerHTML = `
  <div class="landing">
    <div class="hero">
      <header class="land-top"><a class="brand" href="#/"><span class="logo">${paper("logo")}</span>Bawsala</a><span class="spacer"></span>
        <button class="icon-btn" id="themeBtnPub" title="Mode clair / sombre" aria-label="Basculer le mode clair ou sombre">${icon("moon")}</button>
        <a class="btn" href="#/login">Se connecter</a></header>
      <div class="hero-in">
        <div class="hero-text"><h1>Apprenez à votre rythme.</h1>
          <p>Bawsala vous conseille des cours, des articles et des tutoriels pour le Master SIE, selon votre niveau et vos objectifs.</p>
          <a class="btn hero-btn" href="#/register">Créer un compte</a></div>
        <img class="hero-img" src="/static/img/accueil.webp" width="895" height="1120" alt="" fetchpriority="high">
      </div>
    </div>
    <main>
        <form class="land-sec finder" id="finder" aria-labelledby="finderTitle"><div>
          <h2 id="finderTitle">Essayez sans compte</h2>
          <p class="land-lead">Touchez un thème, ouvrez une ressource.</p>
          <fieldset class="subjects"><legend class="sr">Thème</legend>
            ${quick.map((t) => `<label class="subject"><input type="radio" name="theme" value="${esc(t)}" ${choice.theme === t ? "checked" : ""}>${tile(t)}<span>${esc(short[t] || t)}</span></label>`).join("")}
            <button type="button" class="subject" id="otherBtn" aria-expanded="false" aria-controls="otherList"></button>
            <div class="other-list" id="otherList" role="radiogroup" aria-label="Autres thèmes" hidden></div></fieldset></div>
          <div class="finder-card"><div class="finder-row"><b>À lire en premier</b>
            ${choices("level", "Niveau", ["débutant", "intermédiaire", "avancé"], { "débutant": "Débutant", "intermédiaire": "Intermédiaire", "avancé": "Avancé" })}
            ${choices("lang", "Langue", ["fr", "en", "ar"], langNames)}</div>
          <ul class="found" id="found"></ul>
          <div class="finder-foot"><p id="foundNote" role="status"></p><button>Garder ces choix</button></div></div>
        </form>
      <div class="land-band"><section class="land-sec land-how"><h2>Comment ça marche</h2>
        <ol><li><img src="/static/img/choisir.webp" width="800" height="800" alt="" loading="lazy"><h3>Choisissez</h3><p>Vos thèmes, votre niveau, votre langue.</p></li>
          <li><img src="/static/img/recommandations.webp" width="800" height="800" alt="" loading="lazy"><h3>Découvrez</h3><p>Des ressources pour vous, avec la raison.</p></li>
          <li><img src="/static/img/quiz.webp" width="800" height="800" alt="" loading="lazy"><h3>Vérifiez</h3><p>Un mini-quiz. À 70 %, c'est maîtrisé.</p></li></ol></section></div>
      <section class="land-sec" id="landPaths" hidden><div class="trail">
        <div class="trail-top"><h2>Ou suivez un parcours tout prêt</h2><img src="/static/img/parcours.webp" width="1493" height="640" alt="" loading="lazy"></div>
        <div class="trail-tabs" id="pathTabs"></div><div class="road" id="pathView" aria-live="polite"></div></div></section>
      <section class="land-sec land-why"><div><h2>Vous savez toujours pourquoi</h2>
          <p>Chaque conseil affiche sa raison. Avec votre accord, vos lectures et vos quiz l'affinent.</p>
          <details class="engine"><summary>Comment fonctionne le moteur</summary>
          <ol><li><b>Contenu :</b> un premier tri par similarité de contenu (titre, objectifs, compétences ; FR/EN/AR).</li>
            <li><b>SASRec :</b> un Transformer séquentiel réordonne la liste <i>seulement</i> après validation sur assez de données réelles ;
              en attendant, la plateforme fonctionne en mode sémantique et l'indique.</li>
            <li><b>MMR :</b> la liste finale est diversifiée pour éviter dix ressources identiques.</li>
            <li><b>XAI :</b> chaque recommandation explique pourquoi elle vous est proposée.</li></ol></details></div>
        <figure class="books"><div class="book read"><b>PostgreSQL Tutorial</b><span>Documentation officielle</span>
            <svg class="cover" viewBox="0 0 200 130" preserveAspectRatio="none" aria-hidden="true"><path class="k-m" d="M0 48C40 20 70 30 104 50S170 66 200 34V130H0Z"/><path class="k-c" d="M0 78C36 54 74 62 110 80S176 88 200 66V130H0Z"/><path class="k-d" d="M0 104C44 82 80 92 120 106S180 108 200 96V130H0Z"/></svg>${paper("data")}</div>
          <svg class="thread" viewBox="0 0 520 380" aria-hidden="true"><path pathLength="1" d="M196 96C250 60 268 120 238 172S196 306 240 316 292 268 279 232"/><circle cx="196" cy="96" r="6"/><circle cx="279" cy="232" r="6"/></svg>
          <div class="book next"><b>Le tutoriel Python</b><span>Python Software Foundation</span>
            <svg class="cover" viewBox="0 0 200 130" preserveAspectRatio="none" aria-hidden="true"><path class="k-c" d="M0 40C34 60 70 62 104 40S168 14 200 34V130H0Z"/><path class="k-m" d="M0 74C40 90 76 88 112 70S172 50 200 64V130H0Z"/><path class="k-g" d="M0 104C40 114 84 112 122 98S178 88 200 94V130H0Z"/></svg>${paper("code")}</div>
          <figcaption><span>Exemple : vous avez lu ceci.</span><span>Nous vous proposons cela, car les deux sont proches.</span></figcaption></figure></section>
      <section class="land-sec land-trust"><div>${paper("shelf")}<h3><span id="total">160</span> ressources vérifiées</h3><p>Universités, revues et documentations officielles. Aucune page Wikipédia.</p></div>
        <div>${paper("shield")}<h3>Vos données restent à vous</h3><p>Un pseudonyme suffit. Vous pouvez tout exporter ou supprimer (<span class="nowrap">loi 09-08</span>).</p></div></section>
      <section class="land-end"><h2>Prêt à commencer ?</h2><a class="btn hero-btn" href="#/register">Créer un compte</a>
        <svg class="dawn" viewBox="0 0 1600 420" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
          <g class="sun"><circle cx="800" cy="236" r="178" fill="#f6dfa6"/><circle cx="800" cy="236" r="138" fill="#f9cf70"/><circle cx="800" cy="236" r="98" fill="#fcbf3c"/></g>
          <path fill="#a9d8c1" d="M0 214C180 130 360 150 560 226S900 312 1090 226 1440 128 1600 196V420H0Z"/>
          <path fill="#5fae8d" d="M0 292C200 214 420 236 620 280 720 300 770 262 830 262S960 306 1080 290C1280 262 1420 230 1600 278V420H0Z"/>
          <path fill="#efe6d6" d="M826 263C842 280 760 290 762 312 764 336 930 330 926 362 922 392 760 392 700 420H920C960 400 1040 392 1030 356 1020 320 822 328 818 308 816 294 862 284 838 263Z"/>
          <path fill="#1f7d5e" d="M0 322C220 268 430 296 600 340 690 364 720 372 730 420H0Z"/><path fill="#1f7d5e" d="M1600 318C1400 276 1230 300 1090 340 1010 362 960 382 940 420H1600Z"/>
          <path fill="#0d4637" d="M829 176h7v88h-7Z"/><path fill="#0b6b4f" d="M836 176h62l-16 18 16 18h-62Z"/>
          <path fill="#0d4637" d="M300 344 334 262 368 344ZM356 352 382 292 408 352ZM1240 340 1276 250 1312 340ZM1190 348 1214 292 1238 348Z"/>
          <path fill="#8fcdb1" d="M470 366c-6-30 10-46 22-54 12 8 28 24 22 54ZM1130 370c-5-24 8-38 18-44 10 6 23 20 18 44Z"/>
          <path fill="#0d4637" d="M0 380C260 338 470 372 700 396S1220 352 1600 384V420H0Z"/></svg></section>
    </main>
    <footer class="land-foot"><div><span>Master SIE · ENS Meknès</span><span>Ancienne version avec un simple code ? <a href="#/claim">Sécuriser mon ancien compte</a></span></div></footer>
  </div>`;
  $("#themeBtnPub").onclick = toggleTheme;
  const form = $("#finder"), cache = new Map();
  let asked = 0;

  const show = (d) => {
    $("#total").textContent = d.total;
    const other = d.items.length && !d.items.some((it) => it.lang === choice.lang);
    $("#foundNote").textContent = !d.items.length ? "Aucune ressource sur ce thème pour l'instant."
      : other ? `Rien en ${langNames[choice.lang].toLowerCase()} ici : voici les plus proches.` : `${d.count} ressource${d.count > 1 ? "s" : ""} sur ce thème`;
    $("#found").innerHTML = d.items.map((it) => `<li><a href="${esc(it.url)}" target="_blank" rel="noopener">${tile(choice.theme)}
      <span class="found-text"><bdi lang="${esc(it.lang)}">${esc(it.title)}</bdi><small>${esc(it.lang).toUpperCase()} · ${esc(it.format || it.type)} · ${fmtDuration(it.duration_min)}</small></span>
      <span class="tag ${LEVEL_CLASS[it.level] || ""}">${esc(it.level)}</span><span class="sr">(nouvel onglet)</span></a></li>`).join("");
  };
  const refresh = async () => {
    const mine = ++asked, key = new URLSearchParams(choice).toString();
    try {
      if (!cache.has(key)) cache.set(key, await api("/api/preview?" + key));
      if (mine === asked && form.isConnected) show(cache.get(key));
    } catch (e) {
      if (mine !== asked || !form.isConnected) return;
      $("#found").innerHTML = "";
      $("#foundNote").innerHTML = `${esc(e.message)} <button type="button" id="again">Réessayer</button>`;
      $("#again").onclick = start;
    }
  };
  /* Un parcours est une route : aller puis retour au-delà de six étapes. Sur petit écran, la CSS la dessine à la verticale. */
  const road = (steps) => {
    const rows = steps.length > 6 ? 2 : 1, per = Math.ceil(steps.length / rows), height = rows > 1 ? 480 : 250;
    const at = steps.map((_, i) => {
      const row = Math.floor(i / per), col = row ? per - 1 - (i % per) : i;
      return { row, x: 90 + col * 980 / (per - 1), y: 120 + row * 230 + (col % 2) * 46, up: !(col % 2) || (rows > 1 && i === per - 1) };
    });
    const d = at.map((p, i) => {
      const q = at[i - 1];
      if (!q) return `M-60 ${p.y + 40}C0 ${p.y + 40} 20 ${p.y} ${p.x} ${p.y}`;
      return q.row === p.row ? `C${(q.x + p.x) / 2} ${q.y} ${(q.x + p.x) / 2} ${p.y} ${p.x} ${p.y}` : `C${q.x + 130} ${q.y} ${p.x + 130} ${p.y} ${p.x} ${p.y}`;
    }).join("");
    return `<div class="road-map" style="aspect-ratio:1200/${height}"><svg viewBox="0 0 1200 ${height}" aria-hidden="true"><path pathLength="1" d="${d}"/></svg>
      <ol>${steps.map((t, i) => `<li class="${at[i].up ? "up" : ""}" style="left:${at[i].x / 12}%;top:${100 * at[i].y / height}%"><span>${esc(t)}</span></li>`).join("")}</ol></div>`;
  };
  const showPaths = (paths) => {
    const open = (n) => {
      $("#pathTabs").querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", i === n));
      $("#pathView").innerHTML = road(paths[n].steps);
    };
    $("#pathTabs").innerHTML = paths.map((p, n) => `<button type="button" data-n="${n}">${esc(p.title)}</button>`).join("");
    $("#pathTabs").onclick = (e) => { const b = e.target.closest("button"); if (b) open(+b.dataset.n); };
    open(0);
    $("#landPaths").hidden = false;
  };
  const start = () => {                                   // thèmes et parcours viennent de l'API, pas d'une liste recopiée ici
    refresh();
    loadThemes();
    api("/api/preview/paths").then((paths) => { if (form.isConnected && paths.length) showPaths(paths); }).catch(() => {});   // refresh() propose déjà de réessayer
  };
  /* Autres thèmes : un panneau de tuiles illustrées. S'il n'a pas pu se charger, l'ouvrir relance le chargement. */
  const otherBtn = $("#otherBtn"), otherList = $("#otherList");
  const markOther = () => {
    const theme = quick.includes(choice.theme) ? "" : choice.theme;
    otherBtn.classList.toggle("on", !!theme);
    otherBtn.innerHTML = `${theme ? tile(theme) : `<span class="tile">${paper("shelf")}</span>`}<span>${esc(theme || "Autre thème")}</span>${icon("chevron")}`;
    otherList.querySelectorAll("input").forEach((r) => { r.checked = r.value === theme; });
    form.querySelectorAll('[name="theme"]').forEach((r) => { r.checked = r.value === choice.theme; });
  };
  const loadThemes = async () => {
    try {
      const { themes } = await api("/api/options");
      if (!form.isConnected) return;
      otherList.innerHTML = themes.filter((t) => !quick.includes(t)).sort((a, b) => a.localeCompare(b, "fr"))
        .map((t) => `<label class="subject"><input type="radio" name="other" value="${esc(t)}">${tile(t)}<span>${esc(t)}</span></label>`).join("");
      markOther();
    } catch (e) {
      if (form.isConnected) otherList.innerHTML = `<p role="status">${esc(e.message)}</p>`;
    }
  };
  const openOther = async (open) => {
    otherList.hidden = !open;
    otherBtn.setAttribute("aria-expanded", open);
    if (open && !otherList.querySelector("input")) { otherList.innerHTML = `<p role="status">Chargement…</p>`; await loadThemes(); }
  };
  otherBtn.onclick = () => openOther(otherList.hidden);
  otherList.onclick = (e) => { if (e.detail && e.target.closest("label")) setTimeout(() => openOther(false), 160); };   // à la souris ou au doigt ; au clavier, le panneau reste ouvert
  form.onkeydown = (e) => { if (e.key === "Escape" && !otherList.hidden) { openOther(false); otherBtn.focus(); } };
  box.onclick = (e) => { if (form.isConnected && !otherList.hidden && !e.target.closest(".subjects")) openOther(false); };
  form.onchange = (e) => {
    const { name, value } = e.target;
    choice[name === "other" ? "theme" : name] = value;
    markOther();
    refresh();
  };
  form.onsubmit = (e) => {
    e.preventDefault();
    try { sessionStorage.setItem(CHOICE_KEY, JSON.stringify(choice)); } catch (_) { /* stockage bloqué : on s'inscrit sans reprise */ }
    go("#/register");
  };
  markOther();
  start();
  reveal(box, ".finder > div, .land-how > h2, .land-how li, .trail, .land-why > *, .land-trust > div, .land-end");
}

/* Apparition au défilement : seuls les blocs encore sous l'écran sont masqués, puis montrés une seule fois. */
function reveal(root, selector) {
  if (!("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const seen = new IntersectionObserver((entries) => entries.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add("in"); seen.unobserve(e.target); }
  }), { rootMargin: "0px 0px -8% 0px" });
  root.querySelectorAll(selector).forEach((el) => {
    const { top, height } = el.getBoundingClientRect();
    if (height && top < innerHeight) return;             // déjà à l'écran : rien à cacher
    if (el.matches("li")) el.style.setProperty("--d", `${[...el.parentElement.children].indexOf(el) * 0.08}s`);
    el.classList.add("rv");
    seen.observe(el);
  });
}

/* Connexion et inscription : panneau de marque à gauche, formulaire à droite. */
function authSplit(title, lead, inner) {
  return `<div class="auth-split"><aside class="auth-brand">
      <a class="auth-logo" href="#/">${paper("logo")}Bawsala</a>
      <p class="auth-claim">Apprenez à votre rythme.</p>
      <p>Des ressources adaptées à votre niveau, à vos objectifs et à votre progression.</p>
      <p class="small">Master SIE · ENS Meknès</p>
      <img class="auth-img" src="/static/img/accueil.webp" width="895" height="1120" alt=""></aside>
    <main class="auth-form"><h1>${title}</h1><p class="muted">${lead}</p>${inner}</main></div>`;
}

function usernameField(label) {
  return `<label class="field" for="username">${label}</label>
      <input id="username" name="username" required pattern="[A-Za-z0-9_.\\-]{3,32}" maxlength="32" autocomplete="username" autocapitalize="none" spellcheck="false" aria-describedby="userHelp"
        title="3 à 32 caractères : lettres sans accent, chiffres, _ . -">
      <p class="small muted help" id="userHelp">Un pseudonyme, pas votre nom. 3 à 32 caractères : lettres sans accent, chiffres, _ . -</p>`;
}

function passwordField(label, autocomplete) {
  return `<label class="field" for="password">${label}</label>
    <div class="pw"><input id="password" name="password" type="password" autocomplete="${autocomplete}" required minlength="8" maxlength="128">
      <button type="button" class="icon-btn" id="pwEye" aria-pressed="false" aria-label="Afficher le mot de passe" title="Afficher le mot de passe">${icon("eye")}</button></div>`;
}

/* Branche l'œil du mot de passe et l'envoi ; le bouton est bloqué pendant la requête (pas de double inscription). */
function bindAuth(send) {
  $("#pwEye").onclick = () => {
    const show = $("#password").type === "password", label = show ? "Masquer le mot de passe" : "Afficher le mot de passe";
    $("#password").type = show ? "text" : "password";
    Object.assign($("#pwEye"), { innerHTML: icon(show ? "eye-off" : "eye"), title: label });
    $("#pwEye").setAttribute("aria-pressed", String(show));
    $("#pwEye").setAttribute("aria-label", label);
  };
  $("#f").onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("#f button.primary");
    btn.disabled = true;
    $("#err").innerHTML = "";
    try { saveSession(await send(new FormData(e.target))); go("#/dashboard"); }
    catch (err) { btn.disabled = false; $("#err").innerHTML = `<div class="notice warn">${esc(err.message)}</div>`; }
  };
}

function loginPage(box) {
  box.innerHTML = authSplit("Bon retour !", "Connectez-vous à votre espace.", `
    <form id="f"><label class="field" for="username">Identifiant</label>
      <input id="username" name="username" autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="Votre identifiant" required>
      ${passwordField("Mot de passe", "current-password")}
      <div id="err" role="alert"></div><button class="primary">Se connecter</button></form>
    <p class="center"><a href="#/register">Créer un compte</a></p>
    <p class="center small muted">Ancienne version avec un simple code ? <a href="#/claim">Sécuriser mon ancien compte</a></p>`);
  bindAuth((f) => post("/api/auth/login", Object.fromEntries(f)));
}

function registerPage(box) {
  box.innerHTML = authSplit("Créer un compte", "Quelques informations, puis vous choisirez vos centres d'intérêt.", `
    <form id="f">${usernameField("Identifiant")}
      ${passwordField("Mot de passe (8 caractères minimum)", "new-password")}
      <fieldset class="choices two"><legend>Votre cohorte</legend>
        <label class="choice"><input type="radio" name="cohort" value="TN" required><span>Temps Normal (TN)</span></label>
        <label class="choice"><input type="radio" name="cohort" value="TA"><span>Temps Aménagé (TA)</span></label></fieldset>
      <details class="small consent-info"><summary><b>Information et consentement (Loi 09-08)</b></summary>${CONSENT_TEXT}</details>
      <label class="consent-check"><input type="checkbox" name="consent"><span>J'ai lu ces informations et j'accepte que mes interactions soient enregistrées.</span></label>
      <p class="small muted">Facultatif : sans consentement, vous pouvez parcourir le catalogue, mais rien n'est enregistré et aucune recommandation personnalisée n'est calculée.</p>
      <div id="err" role="alert"></div><button class="primary">Créer mon compte</button></form>
    <p class="center">Déjà inscrit·e ? <a href="#/login">Se connecter</a></p>`);
  bindAuth((f) => post("/api/auth/register", { username: f.get("username"), password: f.get("password"), cohort: f.get("cohort"), consent: f.get("consent") === "on" }));
}

function claimPage(box) {
  const old = localStorage.getItem("sie_uid") || "";
  box.innerHTML = authSplit("Sécuriser mon ancien compte", "Choisissez un identifiant et un mot de passe pour retrouver votre historique.", `
    <form id="f"><label class="field" for="legacy_code">Ancien code</label>
      <input id="legacy_code" name="legacy_code" value="${esc(old)}" required minlength="8" maxlength="32" autocomplete="off" autocapitalize="none" spellcheck="false" aria-describedby="codeHelp">
      <p class="small muted help" id="codeHelp">Le code que l'ancienne version enregistrait dans ce navigateur.</p>
      ${usernameField("Nouvel identifiant")}
      ${passwordField("Mot de passe (8 caractères minimum)", "new-password")}
      <div id="err" role="alert"></div><button class="primary">Sécuriser mon compte</button></form>
    <p class="center">Compte déjà protégé ? <a href="#/login">Se connecter</a></p>`);
  bindAuth((f) => post("/api/auth/claim", Object.fromEntries(f)));
}

/* ===================================================================== onboarding */
function chips(id, values, chosen, type = "checkbox") {
  return `<div class="chips" id="${id}">${values.map((v) => `<label><input type="${type}" name="${id}" value="${esc(v)}" ${chosen.has(String(v)) ? "checked" : ""}>${esc(v)}</label>`).join("")}</div>`;
}

function preferencesForm(me) {
  const o = state.options;
  const minutes = { 60: "1 h", 120: "2 h", 240: "4 h", 480: "8 h ou plus" };
  return `
    <p class="small"><b>1. Thèmes</b> : choisissez entre ${o.min_themes} et ${o.max_themes} thèmes <span class="counter" id="themeCount"></span></p>
    ${chips("themes", o.themes, new Set(me.themes || []))}
    <div class="row" style="margin-top:14px">
      <label class="field">2. Niveau<select id="level">${o.levels.map((l) => `<option ${me.level === l ? "selected" : ""}>${l}</option>`).join("")}</select></label>
      <label class="field">3. Langue préférée<select id="lang">${Object.entries(LANGS).map(([k, v]) => `<option value="${k}" ${me.lang_pref === k ? "selected" : ""}>${v}</option>`).join("")}</select></label>
      <label class="field">4. Cohorte<select id="cohort">${o.cohorts.map((c) => `<option ${me.cohort === c ? "selected" : ""}>${c}</option>`).join("")}</select></label>
      <label class="field">5. Temps disponible par semaine<select id="weekly"><option value="">Non précisé</option>
        ${o.weekly_minutes.map((m) => `<option value="${m}" ${me.weekly_minutes === m ? "selected" : ""}>${minutes[m] || m + " min"}</option>`).join("")}</select></label>
    </div>
    <p class="small"><b>6. Objectifs</b> (facultatif, 3 au plus)</p>${chips("goals", o.goals, new Set(me.goals || []))}
    <p class="small" style="margin-top:12px"><b>7. Formats préférés</b> (facultatif)</p>${chips("formats", o.formats, new Set(me.resource_types || []))}`;
}

function bindThemeCounter() {
  const update = () => {
    const n = document.querySelectorAll("#themes input:checked").length;
    const o = state.options, ok = n >= o.min_themes && n <= o.max_themes;
    $("#themeCount").textContent = `(${n} sélectionné${n > 1 ? "s" : ""})`;
    $("#themeCount").classList.toggle("bad", !ok);
  };
  $("#themes").addEventListener("change", update);
  update();
}

const checked = (id) => [...document.querySelectorAll(`#${id} input:checked`)].map((i) => i.value);

async function savePreferences() {
  const themes = checked("themes"), o = state.options;
  if (themes.length < o.min_themes || themes.length > o.max_themes) throw new Error(`Choisissez entre ${o.min_themes} et ${o.max_themes} thèmes.`);
  const goals = checked("goals");
  if (goals.length > 3) throw new Error("Trois objectifs au plus.");
  state.me = await put("/api/me/preferences", { themes, level: $("#level").value, lang_pref: $("#lang").value, cohort: $("#cohort").value,
    goals, resource_types: checked("formats"), weekly_minutes: $("#weekly").value ? +$("#weekly").value : null });
}

/* Personnalisation en 3 étapes. Le brouillon reste en mémoire si la page est redessinée ; rien n'est envoyé avant la fin.
   La cohorte vient de l'inscription et reste modifiable dans « Profil ». */
const ONBOARDING_STEPS = ["Vos intérêts", "Votre niveau", "Vos objectifs"];
const WEEKLY_LABELS = { 60: "1 h", 120: "2 h", 240: "4 h", 480: "8 h ou plus" };

function onboarding() {
  const o = state.options, me = state.me;
  if (state.draft?.user !== me.user_id) {
    const kept = savedChoice();                          // phrase complétée sur l'accueil public
    state.draft = { user: me.user_id, step: 0, themes: kept && o.themes.includes(kept.theme) ? [kept.theme] : [],
      level: me.level || (o.levels.includes(kept?.level) ? kept.level : ""), lang: (o.langs.includes(kept?.lang) && kept.lang) || me.lang_pref || "fr", weekly: "", goals: [], formats: [] };
  }
  const d = state.draft;
  const cap = (v) => v[0].toUpperCase() + v.slice(1);
  const group = (name, legend, values, { multi = false, cls = "", labels = {} } = {}) => `<fieldset class="choices ${cls}"><legend>${legend}</legend>
    ${values.map((v) => `<label class="choice"><input type="${multi ? "checkbox" : "radio"}" name="${name}" value="${esc(v)}" ${(multi ? d[name].includes(String(v)) : d[name] === String(v)) ? "checked" : ""}>
      <span>${esc(labels[v] ?? cap(String(v)))}</span></label>`).join("")}</fieldset>`;
  const bodies = [
    () => `<h2 tabindex="-1">Quels domaines vous intéressent ?</h2><p class="muted" id="themeInfo" role="status"></p>
      ${group("themes", '<span class="sr">Thèmes</span>', o.themes, { multi: true, cls: "two" })}`,
    () => `<h2 tabindex="-1">Où en êtes-vous ?</h2>${group("level", "Votre niveau", o.levels, { cls: "three" })}
      ${group("lang", "Langue préférée", o.langs, { cls: "three", labels: LANGS })}
      ${group("weekly", "Temps disponible par semaine (facultatif)", ["", ...o.weekly_minutes], { cls: "three", labels: { "": "Non précisé", ...WEEKLY_LABELS } })}`,
    () => `<h2 tabindex="-1">Que voulez-vous accomplir ?</h2>${group("goals", "Objectifs (facultatif, 3 au plus)", o.goals, { multi: true, cls: "two" })}
      ${group("formats", "Formats préférés (facultatif)", o.formats, { multi: true, cls: "two" })}`,
  ];
  const last = ONBOARDING_STEPS.length - 1;
  const limits = { themes: o.max_themes, goals: 3 };

  const sync = () => {                                    // au maximum atteint, les autres choix sont bloqués au lieu de produire une erreur
    for (const [name, max] of Object.entries(limits)) {
      document.querySelectorAll(`#wizard input[name=${name}]`).forEach((i) => { i.disabled = !i.checked && d[name].length >= max; });
    }
    const n = d.themes.length;
    if ($("#themeInfo")) $("#themeInfo").textContent = `Choisissez entre ${o.min_themes} et ${o.max_themes} thèmes. ${n} sélectionné${n > 1 ? "s" : ""}.`;
  };
  const problem = () => d.step === 0 && d.themes.length < o.min_themes ? `Choisissez au moins ${o.min_themes} thèmes pour continuer.`
    : d.step === 1 && !d.level ? "Choisissez votre niveau pour continuer." : "";
  const draw = (focus) => {
    $("#view").innerHTML = `<section class="panel wizard" id="wizard">
      <div class="section-head"><h1>Personnalisons votre expérience</h1><span class="muted">${d.step + 1}/${ONBOARDING_STEPS.length}</span></div>
      <ol class="wizard-steps">${ONBOARDING_STEPS.map((s, i) => `<li class="${i <= d.step ? "on" : ""}" ${i === d.step ? 'aria-current="step"' : ""}>${s}</li>`).join("")}</ol>
      ${bodies[d.step]()}
      <div id="err" role="alert"></div>
      <div class="wizard-nav">${d.step ? '<button id="back">← Retour</button>' : ""}<span class="spacer"></span>
        <button class="primary" id="go">${d.step < last ? "Continuer →" : me.consent ? "Voir mes recommandations" : "Accéder à mon espace"}</button></div>
      <p class="small muted">Ces choix servent à vos premières recommandations et restent modifiables dans « Profil et préférences ».</p></section>`;
    sync();
    if (focus) { scrollTo(0, 0); $("#wizard h2").focus({ preventScroll: true }); }
    $("#wizard").onchange = (e) => {
      const { name, value, checked: on, type } = e.target;
      if (type === "checkbox") d[name] = on ? [...d[name], value] : d[name].filter((v) => v !== value);
      else d[name] = value;
      $("#err").innerHTML = "";
      sync();
    };
    if ($("#back")) $("#back").onclick = () => { d.step--; draw(true); };
    $("#go").onclick = async () => {
      const fail = (msg) => { $("#err").innerHTML = `<div class="notice warn">${esc(msg)}</div>`; };
      if (problem()) return fail(problem());
      if (d.step < last) { d.step++; return draw(true); }
      $("#go").disabled = true;
      try {
        state.me = await put("/api/me/preferences", { themes: d.themes, level: d.level, lang_pref: d.lang, cohort: me.cohort || null,
          goals: d.goals, resource_types: d.formats, weekly_minutes: d.weekly ? +d.weekly : null });
        state.draft = null;
        sessionStorage.removeItem(CHOICE_KEY);
        go(state.me.consent ? "#/recos" : "#/dashboard");
      } catch (err) { if ($("#go")) $("#go").disabled = false; if ($("#err")) fail(err.message); }
    };
  };
  draw(false);
}

/* ===================================================================== 5. carte de ressource */
function stars(it) {
  const r = it.status?.rating || 0;
  return `<span class="stars" title="Votre note">${[1, 2, 3, 4, 5].map((v) => `<button data-act="rate" data-v="${v}" class="${v <= r ? "on" : ""}" aria-label="${v} étoiles">★</button>`).join("")}</span>`;
}

/* Carte compacte des listes ; full = true sur la fiche, qui ajoute quiz, « Terminé » et note. */
function resourceCard(it, origin, recoId = null, full = false) {
  const s = it.status || {};
  const source = it.institution || it.publisher;
  const fiche = "#/item/" + encodeURIComponent(it.item_id);
  const [main, rest] = [(it.reasons || []).slice(0, 1), (it.reasons || []).slice(1)];
  const scores = it.scores ? `<p>Scores (écarts-types) : contenu ${it.scores.semantic ?? "–"} · séquentiel ${it.scores.sequential ?? "non utilisé"} · préférences ${it.scores.preferences ?? "–"} · final ${it.scores.final}</p>` : "";
  const short = !full && main.length ? `<p class="reason one">${icon("spark")}<span dir="ltr" lang="fr">${esc(main[0])}</span></p>` : "";
  const reasons = full && main.length ? `<div class="reason" dir="ltr" lang="fr">${icon("spark")}<div>${main.map(esc).join(" · ")}
      ${rest.length || scores ? `<details class="why"><summary>Pourquoi cette recommandation ?</summary>${rest.length ? `<ul>${rest.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}${scores}</details>` : ""}</div></div>` : "";
  const badges = [s.completed ? '<span class="tag ok">Terminé</span>' : s.opened ? '<span class="tag">Lu</span>' : "",
    s.mastered ? '<span class="tag ok">Maîtrisé</span>' : s.quiz != null ? `<span class="tag warn">Quiz ${pct(s.quiz)}</span>` : "",
    it.peer_reviewed ? '<span class="tag ok">Évalué par les pairs</span>' : it.link_is_preprint ? '<span class="tag warn">Prépublication</span>' : "",
    it.free_access === false ? '<span class="tag warn">Accès payant</span>' : "", it.requires_registration ? '<span class="tag">Inscription requise</span>' : ""].join("");
  const key = [s.mastered ? '<span class="tag ok">Maîtrisé</span>' : s.completed ? '<span class="tag ok">Terminé</span>' : "",
    it.free_access === false ? '<span class="tag warn">Accès payant</span>' : "", it.requires_registration ? '<span class="tag">Inscription requise</span>' : ""].join("");
  const favLabel = it.favorite ? "Retirer des favoris" : "Ajouter aux favoris";
  return `<article class="card ${full ? "full" : ""}" data-id="${esc(it.item_id)}" data-origin="${origin}" data-reco="${esc(recoId || "")}" ${it.lang === "ar" ? 'dir="rtl" lang="ar"' : `lang="${esc(it.lang)}"`}>
    <div class="card-top">${tile(it.theme)}${full ? `<span class="meta" dir="auto" lang="fr">${esc(it.theme)}</span>` : ""}
      <button class="icon-btn fav" data-act="fav" data-on="${it.favorite ? 1 : 0}" aria-pressed="${it.favorite ? "true" : "false"}" aria-label="${favLabel}" title="${favLabel}">${icon("bookmark")}</button></div>
    <h3 dir="auto">${full ? esc(it.title) : `<a href="${fiche}" data-fiche>${esc(it.title)}</a>`}</h3>
    ${full && source ? `<div class="meta" dir="auto">${esc(source)}${it.publication_year ? " · " + esc(it.publication_year) : ""}</div>` : ""}
    <div class="tags"><span class="tag ${LEVEL_CLASS[it.level] || ""}">${esc(it.level)}</span>
      <bdi class="meta" dir="ltr" lang="fr">${esc(it.lang).toUpperCase()} · ${esc(it.format || it.type)} · ${fmtDuration(it.duration_min)}</bdi></div>
    ${full ? (badges ? `<div class="tags">${badges}</div>` : "") : (key ? `<div class="tags">${key}</div>` : "")}
    ${full ? `<p class="desc" dir="auto">${esc(it.description)}</p>` : ""}
    ${full ? reasons : short}
    <div class="card-actions" lang="fr">
      <button class="primary" data-act="open">Consulter${icon("external")}</button>
      ${full ? `${it.has_quiz ? '<button data-act="quiz">Mini-quiz</button>' : ""}${s.completed ? "" : '<button data-act="done">Marquer comme terminé</button>'}
      <span class="spacer"></span><span class="small muted" dir="ltr">Votre avis : ${stars(it)}</span>`
    : `<a class="fiche-link" href="${fiche}" data-fiche>${it.has_quiz ? "Fiche et mini-quiz" : "Voir la fiche"}</a>`}
    </div>
  </article>`;
}

/* Un seul gestionnaire de clics pour toutes les cartes de la page. */
async function onCardClick(e) {
  const link = e.target.closest("a[data-fiche]");
  if (link) {                                          // la fiche garde l'origine : quiz, note et « Terminé » restent attribués à la recommandation
    const c = link.closest("[data-id]");
    state.scroll = { hash: location.hash, y: scrollY };
    state.from = { id: c.dataset.id, origin: c.dataset.origin, recoId: c.dataset.reco || null };
    return;
  }
  const btn = e.target.closest("button[data-act]");
  if (!btn) return;
  const card = btn.closest("[data-id]");
  const id = card.dataset.id, origin = card.dataset.origin, recoId = card.dataset.reco || null;
  const act = btn.dataset.act;
  const needsConsent = ["open", "done", "rate", "quiz"].includes(act);
  if (needsConsent && !state.me.consent && act !== "open") return toast("Activez le consentement dans « Confidentialité » pour enregistrer vos interactions.");
  try {
    if (act === "open") {
      const it = await api("/api/items/" + encodeURIComponent(id));
      if (state.me.consent) { await feedback(id, "click", null, origin, recoId); state.opened[id] = { t: Date.now(), origin, recoId }; }
      window.open(it.url, "_blank", "noopener");
    } else if (act === "done") {
      await feedback(id, "complete", null, origin, recoId);
      await render();
      toast("Ressource marquée comme terminée", $("#view [data-act=quiz]") ? { label: "Faire le mini-quiz", run: () => openQuiz(id, origin, recoId).catch((err) => toast(err.message)) } : null);
    } else if (act === "rate") {
      const v = +btn.dataset.v;
      await feedback(id, "rating", v, origin, recoId);
      card.querySelectorAll(".stars button").forEach((b) => b.classList.toggle("on", +b.dataset.v <= v));
      toast("Merci pour votre note");
    } else if (act === "quiz") {
      await openQuiz(id, origin, recoId);
    } else if (act === "fav") {
      const on = btn.dataset.on !== "1";
      await (on ? put : del)("/api/me/favorites/" + encodeURIComponent(id));
      btn.dataset.on = on ? "1" : "0";
      btn.setAttribute("aria-pressed", String(on));
      btn.title = on ? "Retirer des favoris" : "Ajouter aux favoris";
      btn.setAttribute("aria-label", btn.title);
      if (!on && location.hash === "#/favorites") {
        await render();
        toast("Retiré des favoris", { label: "Annuler", run: async () => { try { await put("/api/me/favorites/" + encodeURIComponent(id)); render(); } catch (err) { toast(err.message); } } });
      } else toast(on ? "Ajouté aux favoris" : "Retiré des favoris");
    }
  } catch (err) { toast(err.message); }
}

function feedback(item_id, type, value, origin, reco_id) {
  return post("/feedback", { item_id, type, value, origin: reco_id ? "reco" : origin, reco_id: reco_id || null });
}

function cardsGrid(list, origin, recoId) {
  if (!list.length) return '<div class="empty">Aucune ressource à afficher.</div>';
  return `<div class="grid" id="cards">${list.map((it) => resourceCard(it, origin, recoId)).join("")}</div>`;
}

/* Page encore vide : une explication et une action. */
function emptyState(name, title, text, href, label, cls = "") {
  return `<section class="panel empty-state ${cls}"><span class="empty-icon">${paper(name)}</span><h2>${title}</h2><p class="muted">${text}</p><a class="btn primary" href="${href}">${label}</a></section>`;
}

const kpi = (name, v, label) => `<div class="kpi"><span class="kpi-ic">${paper(name)}</span><div><div class="v">${v}</div><div class="l">${label}</div></div></div>`;
const ring = (share) => `<div class="ring plain" style="--p:${Math.round(100 * (share || 0))}" role="img" aria-label="${pct(share || 0)} terminé"><span>${pct(share || 0)}</span></div>`;

function consentBanner() {
  return state.me.consent ? "" : `<div class="notice warn">Vous n'avez pas donné votre consentement : rien n'est enregistré et les recommandations personnalisées sont désactivées.
    <a href="#/privacy">Gérer mon consentement</a></div>`;
}

/* ===================================================================== 6. pages de l'étudiant */
/* Parcours mis en avant : le plus avancé parmi ceux commencés, sinon un parcours sur un thème choisi, sinon le premier. */
async function featuredPath() {
  const open = (await api("/api/paths")).filter((p) => p.completed_steps < p.total_steps);
  const started = open.filter((p) => p.completed_steps > 0).sort((a, b) => b.progress - a.progress)[0];
  const pick = started || open.find((p) => (state.me.themes || []).includes(p.theme)) || open[0];
  return pick ? api("/api/paths/" + encodeURIComponent(pick.path_id)) : null;
}

function pathHero(p) {
  if (!p) return `<section class="path-hero"><div><p class="eyebrow">Mes parcours</p><h2>Tous les parcours sont terminés</h2>
    <a class="btn" href="#/catalog">Explorer le catalogue</a></div></section>`;
  const done = Math.round(100 * (p.progress || 0));
  return `<section class="path-hero"><div>
      <p class="eyebrow">${p.completed_steps ? "Continuer mon parcours" : "Parcours conseillé"}</p>
      <h2><a href="#/path/${encodeURIComponent(p.path_id)}">${esc(p.title)}</a></h2>
      <p>Étape ${p.current_step} sur ${p.total_steps} · ${esc(p.next_step)}</p>
      ${p.resume ? `<p class="small">Prochaine ressource : <bdi>${esc(p.resume.title)}</bdi> · ${fmtDuration(p.resume.duration_min)}</p>
      <a class="btn" href="#/item/${encodeURIComponent(p.resume.item_id)}">${p.completed_steps ? "Reprendre" : "Commencer"} →</a>` : ""}</div>
    <div class="ring" style="--p:${done}" role="img" aria-label="${done} % du parcours terminé"><span>${done} %</span></div></section>`;
}

/* Semaine en cours (lundi → dimanche, heure locale) : ressources distinctes marquées terminées.
   Le temps passé n'est pas affiché : il n'est mesuré que par le retour sur l'onglet, donc peu fiable. */
function weekPanel(events) {
  const now = new Date(), today = (now.getDay() + 6) % 7;
  const day = (i) => new Date(now.getFullYear(), now.getMonth(), now.getDate() - today + i).getTime() / 1000;
  const done = events.filter((e) => e.type === "complete" && e.ts >= day(0) && e.ts < day(7));
  const n = new Set(done.map((e) => e.item_id)).size;
  const names = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"];
  return `<section class="panel week"><h2>Cette semaine</h2>
    <p><b class="week-n">${n}</b> ressource${n > 1 ? "s" : ""} terminée${n > 1 ? "s" : ""}</p>
    <ul class="days">${names.map((d, i) => {
      const on = done.some((e) => e.ts >= day(i) && e.ts < day(i + 1));
      return `<li class="${on ? "on" : ""} ${i === today ? "today" : ""}" title="${d}"><span aria-hidden="true">${d[0].toUpperCase()}</span><span class="sr">${d} : ${on ? "au moins une ressource terminée" : "aucune ressource terminée"}</span></li>`;
    }).join("")}</ul>
    <p class="small muted">${n ? "Les jours en vert comptent au moins une ressource terminée." : "Terminez une ressource pour commencer votre semaine."}</p></section>`;
}

async function dashboard() {
  const [s, events, path, r] = await Promise.all([api("/api/me/summary"), api("/api/me/history"), featuredPath(),
    state.me.consent ? api(`/recommend/${state.me.user_id}?k=3`) : null]);
  if (r) state.reco = r;
  $("#view").innerHTML = `
    <div class="home-head"><div><h1>Bonjour, ${esc(state.me.username || "étudiant·e")}&nbsp;!</h1><p class="muted">Voici votre programme d'apprentissage.</p></div>
      <form class="search" id="homeSearch" role="search">${icon("search")}<input type="search" name="q" maxlength="80" placeholder="Rechercher une ressource" aria-label="Rechercher une ressource"></form></div>
    ${consentBanner()}
    <div class="home-top">${pathHero(path)}${weekPanel(events)}</div>
    ${s.consulted === 0 ? '<div class="notice">Commencez par ouvrir une ressource : vos indicateurs apparaîtront ici avec vos vraies activités.</div>'
    : `<div class="kpis">${kpi("eye", s.consulted, "Ressources consultées")}${kpi("target", s.completed, "Ressources terminées")}
      ${kpi("write", s.quiz_mean == null ? "–" : pct(s.quiz_mean), `Score moyen aux quiz (${s.quiz_taken})`)}${kpi("cap", s.mastered, "Ressources maîtrisées (quiz &ge; 70 %)")}</div>`}
    <div class="section-head"><h2>Recommandé pour vous</h2><a href="#/recos">Tout voir →</a></div>
    ${r ? cardsGrid(r.items, "reco", r.reco_id) : '<div class="empty">Donnez votre consentement pour recevoir des recommandations personnalisées.</div>'}`;
  $("#homeSearch").onsubmit = (e) => {
    e.preventDefault();
    sessionStorage.setItem("sie_filters", new URLSearchParams({ q: new FormData(e.target).get("q").trim() }).toString());
    sessionStorage.removeItem("sie_page");
    go("#/catalog");
  };
  $("#view").onclick = onCardClick;
}

function pathBars(paths) {
  return `<table class="pbars">${paths.map((p) => `<tr><td style="width:45%"><a href="#/path/${esc(p.path_id)}">${esc(p.title)}</a>
      <div class="small muted">${p.next_step ? "Étape en cours : " + esc(p.next_step) : "Parcours terminé"}</div></td>
    <td><div class="bar"><span style="width:${100 * (p.progress || 0)}%"></span></div></td>
    <td class="num" style="width:90px">${p.completed_steps}/${p.total_steps} étapes</td></tr>`).join("")}</table>`;
}

function progressBars(rows) {
  return `<table>${rows.map((p) => `<tr><td style="width:40%">${esc(p.theme)}</td>
    <td><div class="bar"><span style="width:${(100 * p.completed) / p.total}%"></span></div></td>
    <td class="num" style="width:80px">${p.completed}/${p.total}</td></tr>`).join("")}</table>`;
}

async function recos() {
  const k = +(sessionStorage.getItem("sie_k") || 10);
  $("#view").innerHTML = `<div class="row"><h1>Pour vous</h1><span class="spacer"></span>
      <label class="small">Nombre <select id="k">${[5, 10, 20].map((v) => `<option ${v === k ? "selected" : ""}>${v}</option>`).join("")}</select></label>
      <button id="refresh">Actualiser</button></div>${consentBanner()}<div id="list"></div><p class="small muted" id="meta"></p>`;
  $("#k").onchange = () => { sessionStorage.setItem("sie_k", $("#k").value); recos(); };
  $("#refresh").onclick = recos;
  if (!state.me.consent) return;
  const r = await api(`/recommend/${state.me.user_id}?k=${k}`);
  state.reco = r;
  $("#list").innerHTML = cardsGrid(r.items, "reco", r.reco_id);
  const mode = r.model.includes("sasrec") ? "cascade avec SASRec validé" : r.model.startsWith("baseline") ? "groupe A du test A/B, référence TF-IDF / popularité" : "sémantique seul (SASRec pas encore validé sur assez de données réelles)";
  $("#meta").textContent = `${r.items.length} ressources · mode du moteur : ${mode} · temps de calcul serveur ${r.latency_ms} ms${r.cached ? " (cache)" : ""}`;
  $("#list").onclick = onCardClick;
}

const PAGE_SIZE = 20;
const MORE_FILTERS = ["max_duration", "institution", "free"];

/* Ligne compacte du catalogue ; quiz, « Terminé » et note sont dans la fiche. */
function resourceRow(it) {
  const s = it.status || {}, favLabel = it.favorite ? "Retirer des favoris" : "Ajouter aux favoris";
  const meta = [it.institution || it.publisher, it.format || it.type, it.publication_year, fmtDuration(it.duration_min), String(it.lang).toUpperCase()];
  return `<li class="res-row" data-id="${esc(it.item_id)}" data-origin="catalog">
    ${tile(it.theme)}
    <div class="res-main"><h2><a href="#/item/${encodeURIComponent(it.item_id)}" data-fiche><bdi lang="${esc(it.lang)}">${esc(it.title)}</bdi></a></h2>
      <p class="meta">${meta.filter(Boolean).map((m) => `<bdi>${esc(m)}</bdi>`).join(" · ")}</p></div>
    <div class="res-tags">${s.mastered ? '<span class="tag ok">Maîtrisé</span>' : s.completed ? '<span class="tag ok">Terminé</span>' : s.opened ? '<span class="tag">Lu</span>' : ""}
      ${it.free_access === false ? '<span class="tag warn">Accès payant</span>' : ""}<span class="tag ${LEVEL_CLASS[it.level] || ""}">${esc(it.level)}</span></div>
    <button class="icon-btn fav" data-act="fav" data-on="${it.favorite ? 1 : 0}" aria-pressed="${it.favorite ? "true" : "false"}" aria-label="${favLabel}" title="${favLabel}">${icon("bookmark")}</button></li>`;
}

async function catalog() {
  const q = new URLSearchParams(sessionStorage.getItem("sie_filters") || "");
  const o = state.options;
  const opt = (name, label, values, labels = {}) => `<select data-f="${name}" aria-label="${label}"><option value="">${label}</option>
      ${values.map((v) => `<option value="${esc(v)}" ${q.get(name) === String(v) ? "selected" : ""}>${esc(labels[v] || v)}</option>`).join("")}</select>`;
  const more = MORE_FILTERS.some((f) => q.get(f));
  $("#view").innerHTML = `${consentBanner()}<section class="panel catalog">
    <div class="section-head"><h1>Explorer les ressources</h1><span class="tag" id="count" role="status"></span></div>
    <div class="search">${icon("search")}<input type="search" id="q" maxlength="80" placeholder="Rechercher un cours, un auteur, une compétence…" aria-label="Rechercher dans le catalogue" value="${esc(q.get("q") || "")}"></div>
    <div class="filter-bar">${opt("theme", "Domaine", o.themes)}${opt("level", "Niveau", o.levels)}${opt("lang", "Langue", o.langs, LANGS)}${opt("format", "Format", o.formats)}
      <button id="more" aria-expanded="${more}" aria-controls="moreFilters">${icon("sliders")}Plus de filtres</button><button class="ghost" id="reset" hidden>Effacer</button></div>
    <div class="filter-bar" id="moreFilters" ${more ? "" : "hidden"}>${opt("max_duration", "Durée", [30, 60, 120, 300], { 30: "30 min au plus", 60: "1 h au plus", 120: "2 h au plus", 300: "5 h au plus" })}
      ${opt("institution", "Établissement", o.institutions)}${opt("free", "Accès", ["true"], { true: "Accès libre uniquement" })}</div>
    <div id="list"></div><nav class="pager" id="pager" aria-label="Pages du catalogue"></nav></section>`;
  let list = [], request = 0, timer;
  let page = +(sessionStorage.getItem("sie_page") || 1);
  const draw = () => {
    const pages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
    page = Math.min(Math.max(1, page), pages);
    sessionStorage.setItem("sie_page", page);
    $("#list").innerHTML = list.length ? `<ul class="res-list">${list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map(resourceRow).join("")}</ul>`
      : '<div class="empty">Aucune ressource ne correspond à votre recherche.<br><button class="primary" data-reset style="margin-top:12px">Effacer les filtres</button></div>';
    $("#pager").innerHTML = pages < 2 ? "" : `<button data-p="-1" ${page === 1 ? "disabled" : ""}>← Précédent</button>
      <span class="small muted">Page ${page} sur ${pages}</span><button data-p="1" ${page === pages ? "disabled" : ""}>Suivant →</button>`;
  };
  const load = async () => {
    const params = new URLSearchParams({ q: $("#q").value });
    document.querySelectorAll("[data-f]").forEach((s) => s.value && params.set(s.dataset.f, s.value));
    sessionStorage.setItem("sie_filters", params.toString());
    $("#reset").hidden = ![...params.values()].some(Boolean);
    const mine = ++request;
    const found = await api("/api/catalog?" + params);
    if (mine !== request || !$("#pager")) return;       // réponse dépassée par une recherche plus récente, ou page quittée
    list = found;
    $("#count").textContent = `${list.length} ressource${list.length > 1 ? "s" : ""}`;
    draw();
  };
  const reload = () => { page = 1; load().catch((e) => toast(e.message)); };
  const reset = () => { clearTimeout(timer); sessionStorage.removeItem("sie_filters"); sessionStorage.removeItem("sie_page"); catalog().catch((e) => toast(e.message)); };
  $("#q").oninput = () => { clearTimeout(timer); timer = setTimeout(() => $("#pager") && reload(), 250); };
  document.querySelectorAll("[data-f]").forEach((s) => (s.onchange = reload));
  $("#more").onclick = () => {
    const box = $("#moreFilters");
    box.hidden = !box.hidden;
    $("#more").setAttribute("aria-expanded", String(!box.hidden));
  };
  $("#reset").onclick = reset;
  $("#pager").onclick = (e) => {
    const b = e.target.closest("[data-p]");
    if (!b) return;
    page += +b.dataset.p;
    draw();
    $("#list").scrollIntoView({ block: "start" });
    $("#list a").focus({ preventScroll: true });
  };
  $("#list").onclick = (e) => (e.target.closest("[data-reset]") ? reset() : onCardClick(e));
  await load();
}

async function pathPage() {
  if (state.arg) return pathDetail(state.arg);
  const mine = new Set(state.me.themes || []);
  const paths = await api("/api/paths");
  $("#view").innerHTML = `<h1>Mes parcours</h1>${consentBanner()}
    <p class="muted">Des ressources vérifiées, dans l'ordre où les étudier.</p>
    <div class="path-list">${paths.map((p) => {
      const over = p.completed_steps >= p.total_steps;
      return `<article class="panel path-card"><div class="path-head"><div>
          ${over ? '<span class="tag ok">Terminé</span>' : mine.has(p.theme) ? '<span class="tag">Selon vos thèmes</span>' : ""}
          <div class="path-title">${tile(p.theme)}<h2><a href="#/path/${encodeURIComponent(p.path_id)}">${esc(p.title)}</a></h2></div></div>${ring(p.progress)}</div>
        <p class="small muted">${esc(p.description || "")}</p>
        <p class="small">${p.completed_steps}/${p.total_steps} étapes terminées${p.next_step ? `<br>Étape en cours : <b>${esc(p.next_step)}</b>` : ""}</p>
        <a class="btn ${over ? "" : "primary"}" href="#/path/${encodeURIComponent(p.path_id)}">${over ? "Revoir" : p.completed_steps ? "Reprendre" : "Commencer"}</a></article>`;
    }).join("")}</div>`;
}

async function pathDetail(id) {
  const p = await api("/api/paths/" + encodeURIComponent(id));
  const li = (i) => `<li><a href="#/item/${encodeURIComponent(i.item_id)}"><bdi>${esc(i.title)}</bdi></a>
    <span class="small muted">${esc(i.level)} · ${esc(i.lang).toUpperCase()} · ${fmtDuration(i.duration_min)}</span>
    ${i.status.mastered ? '<span class="tag ok">Maîtrisé</span>' : i.status.completed ? '<span class="tag ok">Terminé</span>' : i.status.opened ? '<span class="tag">Lu</span>' : ""}</li>`;
  const step = (s) => {
    const current = s.step === p.current_step, done = s.state.completed || s.state.mastered;
    const label = s.state.mastered ? "Maîtrisée" : s.state.completed ? "Terminée" : current ? "En cours" : s.state.read ? "Lue" : "À venir";
    return `<li><details class="pstep ${done ? "done" : ""} ${current ? "current" : ""}" ${current || s.needs_remediation ? "open" : ""}>
      <summary><span class="dot">${done ? icon("check") : current ? icon("play") : ""}</span>
        <span class="pstep-title"><b>${esc(s.title)}</b><small>Étape ${s.step} · ${label}</small></span>${s.needs_remediation ? '<span class="tag warn">À revoir</span>' : ""}</summary>
      <div class="pstep-body">${s.skills ? `<p class="small muted">Compétences visées : ${esc(s.skills)}</p>` : ""}
        <ul>${s.items.map(li).join("")}</ul>
        ${s.needs_remediation ? `<div class="notice warn">Quiz de l'étape inférieur à 50 % : revoyez d'abord ces ressources.</div><ul>${s.remediation.map(li).join("")}</ul>`
    : s.remediation.length ? `<details class="small"><summary>Ressources pour réviser</summary><ul>${s.remediation.map(li).join("")}</ul></details>` : ""}</div></details></li>`;
  };
  $("#view").innerHTML = `<p class="small"><a href="#/path">← Tous les parcours</a></p>${consentBanner()}
    <section class="panel"><div class="path-head"><div><h1>${esc(p.title)}</h1><p class="muted">${esc(p.description || "")}</p></div>${ring(p.progress)}</div>
      <p class="small">${p.completed_steps}/${p.total_steps} étapes terminées · ${p.read_steps} lues · ${p.mastered_steps} maîtrisées<br><span class="muted">Prérequis : ${esc(p.prerequisites || "aucun")}</span></p>
      ${p.skills_acquired.length ? `<p class="small"><b>Compétences validées par quiz :</b> ${p.skills_acquired.map(esc).join(" · ")}</p>` : ""}
      ${p.resume ? `<a class="btn primary resume" href="#/item/${encodeURIComponent(p.resume.item_id)}">${p.completed_steps ? "Reprendre" : "Commencer"} : <bdi>${esc(p.resume.title)}</bdi></a>` : '<div class="notice ok">Parcours terminé.</div>'}
      <ol class="psteps">${p.steps.map(step).join("")}</ol>
      <p class="small muted">Une étape est <b>lue</b> quand une de ses ressources est ouverte, <b>terminée</b> quand une ressource est marquée terminée, <b>maîtrisée</b> quand un mini-quiz est réussi à 70 % ou plus.</p></section>`;
}

async function itemPage() {
  const it = await api("/api/me/items/" + encodeURIComponent(state.arg));
  const from = state.from?.id === it.item_id ? state.from : { origin: "catalog", recoId: null };
  // la fiche ne contient pas les explications : on reprend celles de la liste d'où vient l'étudiant
  const shown = from.recoId && state.reco?.reco_id === from.recoId ? state.reco.items.find((x) => x.item_id === it.item_id) : null;
  if (shown) Object.assign(it, { reasons: shown.reasons, scores: shown.scores });
  // le serveur ne donne que les identifiants des ressources suivantes : on relit leurs titres
  const ids = [...new Set(it.paths.flatMap((p) => p.next_items))];
  const next = Object.fromEntries((await Promise.all(ids.map((id) => api("/api/items/" + encodeURIComponent(id)).catch(() => null)))).filter(Boolean).map((n) => [n.item_id, n]));
  document.title = `${it.title} · Bawsala`;
  const row = (label, v) => (v == null || v === "" ? "" : `<dt>${label}</dt><dd><bdi>${v}</bdi></dd>`);
  const yesNo = (v) => (v == null ? null : v ? "oui" : "non");   // information inconnue : ligne absente
  $("#view").innerHTML = `<p class="small"><a href="#/catalog" id="backLink">← Retour</a></p>
    ${it.active ? "" : `<div class="notice warn">Ressource retirée du catalogue (${esc(it.retired_reason || "")}) : conservée dans votre historique, plus recommandée.</div>`}
    ${resourceCard(it, from.origin, from.recoId, true)}
    <div class="item-cols ${it.paths.length ? "" : "single"}"><section class="panel detail"><h2>Ce que vous allez apprendre</h2><dl>
      ${row("Objectif", esc(it.learning_objectives))}${row("Compétences", esc(it.skills))}${row("Prérequis", esc(it.prerequisites))}
      ${row("Activité pratique", esc(it.practical_activity))}</dl>
      <h2>À propos de la ressource</h2><dl>
      ${row("Type", esc(it.type))}${row("Auteurs", esc(it.authors))}${row("Établissement", esc(it.institution))}
      ${row("Année", esc(it.publication_year))}${row("Référence", esc(it.scientific_reference))}
      ${row("DOI", it.doi ? `<a href="https://doi.org/${esc(it.doi)}" target="_blank" rel="noopener">${esc(it.doi)}</a>` : "")}
      ${row("Évalué par les pairs", yesNo(it.peer_reviewed))}${row("Accès libre", yesNo(it.free_access))}
      ${row("Inscription requise", yesNo(it.requires_registration))}${row("Lien vérifié le", esc(it.last_verified || "non vérifié"))}
    </dl></section>
    ${it.paths.length ? `<section class="panel"><h2>Dans vos parcours</h2>${it.paths.map((p) => `<div class="in-path"><p><a href="#/path/${encodeURIComponent(p.path_id)}">${esc(p.title)}</a><br><span class="small muted">Étape ${p.step} · ${esc(p.step_title)}</span></p>
      ${p.next_step ? `<p class="small">Ensuite : <b>${esc(p.next_step)}</b></p><ul class="small">${p.next_items.filter((id) => next[id]).map((id) => `<li><a href="#/item/${encodeURIComponent(id)}"><bdi>${esc(next[id].title)}</bdi></a></li>`).join("")}</ul>` : ""}</div>`).join("")}</section>` : ""}</div>`;
  $("#backLink").onclick = (e) => { if (history.length > 1) { e.preventDefault(); history.back(); } };   // sinon : catalogue
  $("#view").onclick = onCardClick;
}

/* Ressources distinctes ouvertes ou terminées, pour chacun des sept derniers jours (heure locale). */
function activityChart(events) {
  const now = new Date();
  const start = (back) => new Date(now.getFullYear(), now.getMonth(), now.getDate() - back).getTime() / 1000;
  const days = [6, 5, 4, 3, 2, 1, 0].map((back) => {
    const date = new Date(start(back) * 1000);
    const n = new Set(events.filter((e) => ["click", "dwell", "complete"].includes(e.type) && e.ts >= start(back) && e.ts < start(back - 1)).map((e) => e.item_id)).size;
    return { n, short: back ? date.toLocaleDateString("fr-FR", { weekday: "short" }).replace(".", "") : "Auj.", long: date.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" }) };
  });
  const top = Math.max(4, Math.ceil(Math.max(...days.map((d) => d.n)) / 4) * 4);
  return `<div class="act"><div class="act-grid" aria-hidden="true">${[4, 3, 2, 1, 0].map((i) => `<span>${(top / 4) * i}</span>`).join("")}</div>
    <ul>${days.map((d) => { const tip = `${d.long} : ${d.n} ressource${d.n > 1 ? "s" : ""}`; return `<li tabindex="0" data-tip="${tip}" aria-label="${tip}"><i style="height:${(100 * d.n) / top}%"></i><span aria-hidden="true">${d.short}</span></li>`; }).join("")}</ul></div>`;
}

/* Meilleur score de chaque ressource, puis moyenne par domaine ; du plus faible au plus fort. */
function quizByTheme(quiz) {
  const best = {};
  for (const e of quiz) if (!best[e.item_id] || e.value > best[e.item_id].value) best[e.item_id] = e;
  const themes = {};
  for (const e of Object.values(best)) (themes[e.theme || "Autre"] ||= []).push(e);
  return Object.entries(themes).map(([theme, list]) => ({ theme, n: list.length, mean: list.reduce((a, e) => a + e.value, 0) / list.length,
    weakest: list.filter((e) => !e.retired).sort((a, b) => a.value - b.value)[0] })).sort((a, b) => a.mean - b.mean);
}

async function progress() {
  const [s, h] = await Promise.all([api("/api/me/summary"), api("/api/me/history")]);
  const head = `<h1>Ma progression</h1>${consentBanner()}`;
  if (!h.length) {
    $("#view").innerHTML = head + emptyState("steps", "Votre progression commence ici", "Ouvrez une ressource ou passez un mini-quiz : vos résultats apparaîtront sur cette page.", "#/catalog", "Explorer le catalogue");
    return;
  }
  const quiz = h.filter((e) => e.type === "quiz").reverse();
  const themes = quizByTheme(quiz);
  const review = themes.map((t) => t.weakest).filter((e) => e && e.value < 0.7).sort((a, b) => a.value - b.value)[0];
  $("#view").innerHTML = `${head}
    <div class="kpis">${kpi("eye", s.consulted, "Consultées")}${kpi("target", s.completed, "Terminées")}
      ${kpi("write", s.quiz_mean == null ? "–" : pct(s.quiz_mean), "Score moyen aux quiz")}${kpi("cap", s.mastered, "Maîtrisées (quiz &ge; 70 %)")}</div>
    <section class="panel"><h2>Activité des sept derniers jours</h2><p class="small muted">Nombre de ressources consultées par jour</p>${activityChart(h)}</section>
    <section class="panel"><h2>Résultats des quiz par domaine</h2>
      ${themes.length ? `<p class="small muted">Moyenne de vos meilleurs scores ; maîtrise à partir de 70 %.</p><ul class="scores">${themes.map((t) => `<li class="${t.mean >= 0.7 ? "good" : "low"}">
        <div><span>${esc(t.theme)} <small class="muted">${t.n} quiz</small></span><span><small>${t.mean >= 0.7 ? "✓ Acquis" : "À renforcer"}</small> <b>${pct(t.mean)}</b></span></div>
        <div class="bar"><span style="width:${100 * t.mean}%"></span></div></li>`).join("")}</ul>` : '<p class="muted">Aucun mini-quiz passé pour l\'instant. Vous les trouverez dans la fiche de chaque ressource.</p>'}
      ${review ? `<div class="review">${icon("bulb")}<div><b>Suggestion de révision</b><p>Votre meilleur score pour « <bdi>${esc(review.title)}</bdi> » est de ${pct(review.value)}. Relisez la ressource, puis refaites le mini-quiz.</p>
        <a href="#/item/${encodeURIComponent(review.item_id)}">Ouvrir la fiche →</a></div></div>` : ""}</section>
    ${quiz.length > 1 ? '<section class="panel"><h2>Évolution de vos scores</h2><p class="small muted">Score de chaque tentative, en % · <a href="#/history">détail dans l\'historique</a></p><div class="chart-box"><canvas id="quizChart" role="img" aria-label="Courbe des scores de vos mini-quiz dans le temps"></canvas></div></section>' : ""}
    <section class="panel"><h2>Avancement des parcours</h2>${pathBars(s.paths)}</section>
    <details class="panel"><summary><b>Ressources terminées par thème</b></summary>${progressBars(s.progress)}</details>`;
  if (quiz.length > 1 && window.Chart) {
    const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
    new Chart($("#quizChart"), { type: "line", data: { labels: quiz.map((e) => fmtDate(e.ts)),
      datasets: [{ label: "Score (%)", data: quiz.map((e) => Math.round(100 * e.value)), borderColor: css("--brand"), backgroundColor: css("--brand"), borderWidth: 2, pointRadius: 4, pointHoverRadius: 6 }] },
      options: { maintainAspectRatio: false, clip: false, interaction: { mode: "index", intersect: false },
        scales: { y: { min: 0, max: 100, ticks: { color: css("--muted"), stepSize: 25 }, grid: { color: css("--line") }, border: { display: false } },
          x: { ticks: { color: css("--muted"), maxTicksLimit: 6, maxRotation: 0 }, grid: { display: false } } },
        plugins: { legend: { display: false }, tooltip: { callbacks: { afterLabel: (c) => quiz[c.dataIndex].title } } } } });
  }
}

const ORIGINS = { reco: "Pour vous", catalog: "Catalogue", path: "Parcours", favorites: "Favoris", history: "Historique" };

/* Une ligne par ressource et par jour, avec tout ce qui s'y est passé, au lieu d'une ligne par clic. */
async function historyPage() {
  const h = await api("/api/me/history");
  if (!h.length) {
    $("#view").innerHTML = `<h1>Historique</h1>${consentBanner()}${emptyState("time", "Votre historique commence ici", "Retrouvez facilement les ressources que vous avez consultées.", "#/recos", "Voir mes recommandations")}`;
    return;
  }
  const midnight = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const today = midnight(new Date());
  const days = new Map();
  for (const e of h) {
    const key = midnight(new Date(e.ts * 1000));
    if (!days.has(key)) days.set(key, new Map());
    const items = days.get(key);
    if (!items.has(e.item_id)) items.set(e.item_id, []);
    items.get(e.item_id).push(e);
  }
  const dayName = (key) => {
    const ago = Math.round((today - key) / 864e5);
    return ago === 0 ? "Aujourd'hui" : ago === 1 ? "Hier" : new Date(key).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  };
  const line = (list) => {                                // list : du plus récent au plus ancien
    const e = list[0], of = (type) => list.filter((x) => x.type === type);
    const quiz = of("quiz").map((x) => x.value), rating = of("rating")[0], read = of("dwell").reduce((a, x) => a + x.value, 0);
    const facts = [new Date(e.ts * 1000).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }),
      read >= 60 ? `environ ${fmtDuration(Math.round(read / 60))} de consultation` : of("click").length ? "ouverte" : "", rating ? `notée ${rating.value}/5` : "", e.origin ? `depuis ${ORIGINS[e.origin] || e.origin}` : ""];
    return `<li class="res-row">${tile(e.theme)}
      <div class="res-main"><h3><a href="#/item/${encodeURIComponent(e.item_id)}"><bdi>${esc(e.title)}</bdi></a></h3><p class="meta">${facts.filter(Boolean).map(esc).join(" · ")}</p></div>
      <div class="res-tags">${e.retired ? '<span class="tag warn">Retirée du catalogue</span>' : ""}${of("complete").length ? '<span class="tag ok">Terminée</span>' : ""}
        ${quiz.length ? `<span class="tag ${Math.max(...quiz) >= 0.7 ? "ok" : "warn"}">Quiz ${pct(Math.max(...quiz))}</span>` : ""}</div></li>`;
  };
  $("#view").innerHTML = `<h1>Historique</h1>${consentBanner()}${[...days].map(([key, items]) => `<section class="panel day"><h2>${dayName(key)}</h2><ul class="res-list">${[...items.values()].map(line).join("")}</ul></section>`).join("")}`;
}

async function favorites() {
  const list = await api("/api/me/favorites");
  $("#view").innerHTML = `<h1>Favoris</h1>${list.length ? cardsGrid(list, "favorites")
    : emptyState("mark", "Enregistrez vos ressources", "Utilisez le marque-page pour retrouver vos ressources préférées.", "#/catalog", "Explorer le catalogue")}`;
  $("#view").onclick = onCardClick;
}

async function profile(edit = false) {
  const me = state.me;
  const cap = (v) => (v ? v[0].toUpperCase() + v.slice(1) : "Non précisé");
  const list = (v) => (v?.length ? cap(v.join(", ")) : "Non précisé");
  const fact = (name, label, value) => `<div class="fact">${icon(name)}<div><dt>${label}</dt><dd>${esc(value)}</dd></div></div>`;
  $("#view").innerHTML = `<h1>Profil et préférences</h1>
    <section class="panel"><div class="profile-head"><div class="avatar big" aria-hidden="true">${esc((me.username || "é").slice(0, 2).toUpperCase())}</div>
        <div><h2>${esc(me.username)}</h2><p class="muted">Master SIE · ENS Meknès</p></div><span class="tag ok">Profil configuré</span></div>
      ${edit ? `${preferencesForm(me)}<div id="err" role="alert"></div><div class="row" style="margin-top:14px"><button class="primary" id="save">Enregistrer</button><button id="cancel">Annuler</button></div>`
    : `<p class="small muted">Domaines d'intérêt</p><div class="tags">${me.themes.map((t) => `<span class="tag">${esc(t)}</span>`).join("")}</div>
      <dl class="facts">${fact("cap", "Niveau", cap(me.level))}${fact("globe", "Langue", LANGS[me.lang_pref] || "Non précisé")}
        ${fact("target", "Objectifs", list(me.goals))}${fact("book", "Formats préférés", list(me.resource_types))}
        ${fact("clock", "Temps par semaine", WEEKLY_LABELS[me.weekly_minutes] || "Non précisé")}${fact("user", "Cohorte", me.cohort === "TA" ? "Temps Aménagé (TA)" : "Temps Normal (TN)")}</dl>
      <button class="primary" id="edit">Modifier mes préférences</button>`}</section>
    <section class="panel"><h2>Mot de passe</h2><form id="pw" class="pw-form">
      <label class="field">Mot de passe actuel<input type="password" name="old_password" autocomplete="current-password" required></label>
      <label class="field">Nouveau mot de passe (8 caractères minimum)<input type="password" name="new_password" autocomplete="new-password" minlength="8" maxlength="128" required></label>
      <button>Modifier le mot de passe</button></form></section>
    <p class="small muted">Groupe d'expérimentation : ${esc(me.ab_group)} · inscrit·e le ${fmtDate(me.created_at)}</p>`;
  if (edit) {
    bindThemeCounter();
    $("#cancel").onclick = () => profile();
    $("#save").onclick = async () => {
      try { await savePreferences(); await render(); scrollTo(0, 0); toast("Préférences enregistrées"); }
      catch (e) { $("#err").innerHTML = `<div class="notice warn">${esc(e.message)}</div>`; }
    };
  } else $("#edit").onclick = () => profile(true);
  $("#pw").onsubmit = async (e) => {
    e.preventDefault();
    try { await post("/api/auth/password", Object.fromEntries(new FormData(e.target))); e.target.reset(); toast("Mot de passe modifié"); }
    catch (err) { toast(err.message); }
  };
}

async function privacy() {
  const me = state.me;
  const right = (title, text, button) => `<div class="right"><div><h3>${title}</h3><p class="small muted">${text}</p></div>${button}</div>`;
  $("#view").innerHTML = `<h1>Confidentialité</h1>
    <section class="panel"><h2>Consentement</h2>
      <p>${me.consent ? `<span class="tag ok">Actif</span> Donné le ${fmtDate(me.consent_at)}.` : '<span class="tag warn">Inactif</span> Aucune interaction n\'est enregistrée et vous ne recevez pas de recommandations personnalisées.'}</p>
      <p class="small muted">Retirer votre consentement arrête toute collecte et retire vos lignes des instantanés d'entraînement.
        Un modèle déjà publié n'est pas modifié ; il est remplacé au prochain réentraînement, qui ne vous inclura plus.</p>
      <details class="small consent-info"><summary>Rappel des informations (Loi 09-08)</summary>${CONSENT_TEXT}</details>
      <button id="consent" class="${me.consent ? "" : "primary"}">${me.consent ? "Retirer mon consentement" : "Donner mon consentement"}</button></section>
    <section class="panel"><h2>Mes données</h2>
      ${right("Télécharger une copie", "Votre profil, vos activités, vos recommandations et vos favoris, au format JSON.", '<button id="export">Télécharger</button>')}
      ${right("Effacer mon historique", "Supprime activités, recommandations et favoris, y compris vos lignes des instantanés pseudonymisés. Votre compte reste ouvert.", '<button id="reset" class="danger">Effacer</button>')}
      ${right("Supprimer mon compte", "Supprime le compte et toutes les données ci-dessus.", '<button id="delete" class="danger">Supprimer</button>')}</section>`;
  const run = (fn) => async () => { try { await fn(); } catch (e) { toast(e.message); } };
  $("#consent").onclick = run(async () => {
    if (me.consent && !await ask("Retirer votre consentement ?", "Vos activités ne seront plus enregistrées et vous ne recevrez plus de recommandations personnalisées. Vous pourrez le redonner ici.", "Retirer")) return;
    state.me = await post("/api/me/consent", { given: !me.consent });
    await render();
    toast(state.me.consent ? "Consentement enregistré" : "Consentement retiré");
  });
  $("#export").onclick = run(async () => {
    const data = await api("/api/me/export");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    a.download = "bawsala-mes-donnees.json"; a.click();
  });
  $("#reset").onclick = run(async () => {
    if (await ask("Effacer tout votre historique ?", "Activités, résultats de quiz, recommandations et favoris seront supprimés. Cette action est définitive.", "Effacer")) { await del("/api/me/history"); toast("Historique effacé"); }
  });
  $("#delete").onclick = run(async () => {
    if (await ask("Supprimer votre compte ?", "Votre compte et toutes vos données seront supprimés. Cette action est définitive.", "Supprimer mon compte")) { await del("/api/me"); logout(false); }
  });
}

/* ===================================================================== 7. mini-quiz */
let quizCtx = null;                                       // { id, title, lang, quiz, answers, i, result } ; gardé si la fenêtre est fermée en cours de route

async function openQuiz(id, origin, recoId) {
  if (quizCtx?.id !== id || quizCtx.result) {
    const it = await api("/api/items/" + encodeURIComponent(id));
    quizCtx = { id, title: it.title, lang: it.lang, quiz: it.quiz, answers: [], i: 0, result: null };
  }
  Object.assign(quizCtx, { origin, recoId });
  $("#returnBar")?.remove();
  drawQuiz();
  if (!$("#quizDlg").open) $("#quizDlg").showModal();
}

function quizHead(sub) {
  return `<header class="quiz-head"><div><h2 id="quizTitle">Mini-quiz</h2><p class="small muted"><bdi>${esc(sub)}</bdi></p></div>
    <button type="button" class="icon-btn" data-close aria-label="Fermer le mini-quiz" title="Fermer">${icon("close")}</button></header>`;
}

/* Une question à la fois ; « Suivant » attend une réponse, « Précédent » permet de la changer. */
function drawQuiz() {
  const c = quizCtx, dlg = $("#quizDlg"), q = c.quiz[c.i], last = c.i === c.quiz.length - 1;
  const dir = c.lang === "ar" ? 'dir="rtl" lang="ar"' : `lang="${esc(c.lang)}"`;
  dlg.innerHTML = `${quizHead(c.title)}
    <p class="small" id="quizStep">Question ${c.i + 1} sur ${c.quiz.length}</p>
    <div class="bar brand-bar" aria-hidden="true"><span style="width:${(100 * (c.i + 1)) / c.quiz.length}%"></span></div>
    <form id="quizForm"><fieldset class="choices" ${dir} aria-describedby="quizStep"><legend tabindex="-1">${esc(q.q)}</legend>
      ${q.choices.map((t, n) => `<label class="choice"><input type="radio" name="answer" value="${n}" ${c.answers[c.i] === n ? "checked" : ""}><span dir="auto">${esc(t)}</span></label>`).join("")}</fieldset>
      <div class="row quiz-nav">${c.i ? '<button type="button" id="quizPrev">← Précédent</button>' : ""}<span class="spacer"></span>
        <button class="primary" id="quizNext" ${c.answers[c.i] == null ? "disabled" : ""}>${last ? "Valider mes réponses" : "Suivant →"}</button></div></form>`;
  const move = (step) => { c.i += step; drawQuiz(); $("#quizForm legend").focus(); };
  $("#quizForm").onchange = (e) => { c.answers[c.i] = +e.target.value; $("#quizNext").disabled = false; };
  if (c.i) $("#quizPrev").onclick = () => move(-1);
  $("#quizForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!last) return move(1);
    $("#quizNext").disabled = true;
    try {
      c.result = await post(`/api/items/${encodeURIComponent(c.id)}/quiz`, { answers: c.answers, origin: c.recoId ? "reco" : c.origin, reco_id: c.recoId });
      drawQuizResult();
    } catch (err) { if ($("#quizNext")) $("#quizNext").disabled = false; toast(err.message); }
  };
}

/* Pas de bouton « Refaire » ici : les bonnes réponses viennent d'être montrées, la maîtrise n'aurait plus de sens. */
function drawQuizResult() {
  const c = quizCtx, r = c.result, ok = r.score >= 0.7, wrong = r.correction.map((x, n) => ({ ...x, n })).filter((x) => !x.ok);
  $("#quizDlg").innerHTML = `${quizHead(c.title)}
    <img class="quiz-img" src="/static/img/quiz.webp" alt="" width="560" height="160">
    <div class="quiz-score ${ok ? "good" : "low"}" role="status" tabindex="-1">${ring(r.score)}<div><b>${r.correct} sur ${r.total}</b><p>${ok ? "Ressource maîtrisée. Bravo !" : `Pas encore maîtrisée : il faut 70 %. Relisez la ressource, puis réessayez.`}</p></div></div>
    ${wrong.length ? `<h3>À revoir</h3><ul class="quiz-fix" ${c.lang === "ar" ? 'dir="rtl"' : ""}>${wrong.map((x) => `<li><b dir="auto">${esc(x.q)}</b>
      <span dir="ltr">Votre réponse : <bdi>${esc(c.quiz[x.n].choices[x.chosen])}</bdi></span><span class="right-answer" dir="ltr">${icon("check")}<span>Bonne réponse : <bdi>${esc(x.answer_text)}</bdi></span></span></li>`).join("")}</ul>` : ""}
    ${r.correct && wrong.length ? `<p class="small muted">${r.correct} autre${r.correct > 1 ? "s" : ""} réponse${r.correct > 1 ? "s" : ""} correcte${r.correct > 1 ? "s" : ""}.</p>` : ""}
    <div class="row quiz-nav"><span class="spacer"></span><button class="primary" data-close>${ok ? "Continuer" : "Fermer"}</button></div>`;
  $("#quizDlg").scrollTop = 0;
  $(".quiz-score").focus();
}
$("#quizDlg").addEventListener("click", (e) => { if (e.target.closest("[data-close]")) $("#quizDlg").close(); });
$("#quizDlg").addEventListener("close", () => { if (quizCtx?.result) { quizCtx = null; render(); } });

/* ===================================================================== 8. temps de consultation et retour */
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState !== "visible") return;
  let latest = null;
  for (const [id, o] of Object.entries(state.opened)) {
    const seconds = Math.min(4 * 3600, Math.round((Date.now() - o.t) / 1000));
    feedback(id, "dwell", seconds, o.origin, o.recoId).catch(() => {});
    delete state.opened[id];
    if (!latest || o.t > latest.t) latest = { id, ...o };
  }
  if (latest) returnBar(latest).catch(() => {});
});

/* Au retour d'une ressource : propose de la marquer terminée puis de passer le mini-quiz, sans bloquer la page. */
async function returnBar({ id, origin, recoId }) {
  const it = await api("/api/me/items/" + encodeURIComponent(id));
  if (it.status.mastered || (it.status.completed && !it.has_quiz)) return;
  $("#returnBar")?.remove();
  const bar = document.createElement("aside");
  bar.id = "returnBar";
  bar.setAttribute("role", "status");
  const paint = (done) => {
    bar.innerHTML = `<p><b>${done ? "Ressource terminée. On vérifie ?" : "Avez-vous terminé cette ressource ?"}</b><bdi class="small">${esc(it.title)}</bdi></p>
      <div class="row">${done ? "" : '<button class="primary" data-r="done">Oui, terminée</button>'}${it.has_quiz ? `<button class="${done ? "primary" : ""}" data-r="quiz">Faire le mini-quiz</button>` : ""}<button class="ghost" data-r="later">Plus tard</button></div>`;
  };
  paint(it.status.completed);
  bar.onclick = async (e) => {
    const act = e.target.closest("[data-r]")?.dataset.r;
    try {
      if (act === "later") bar.remove();
      if (act === "quiz") await openQuiz(id, origin, recoId);
      if (act === "done") {
        await feedback(id, "complete", null, origin, recoId);
        if (it.has_quiz) paint(true); else { bar.remove(); toast("Ressource marquée comme terminée"); }
        render();
      }
    } catch (err) { toast(err.message); }
  };
  document.body.append(bar);
}

/* ===================================================================== démarrage */
function closeMenu() {
  $("#sidebar").classList.remove("open");
  $("#menuBtn").setAttribute("aria-expanded", "false");
}
function toggleTheme() {
  applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  if ($("#quizChart")) render();                        // la courbe est dessinée avec les couleurs du mode choisi
}
document.addEventListener("DOMContentLoaded", () => {
  $("#themeBtn").onclick = toggleTheme;
  $("#logoutBtn").onclick = () => logout(true);
  $("#menuBtn").onclick = () => {
    const open = $("#sidebar").classList.toggle("open");
    $("#menuBtn").setAttribute("aria-expanded", String(open));
    if (open) $("#nav a").focus();
  };
  $("#scrim").onclick = closeMenu;
  $("#nav").onclick = $("#tabbar").onclick = (e) => { if (e.target.closest("a")) closeMenu(); };
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && $("#sidebar").classList.contains("open")) { closeMenu(); $("#menuBtn").focus(); }
  });
  render();
});
