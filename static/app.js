/* SIE Learn — espace étudiant (JavaScript sans framework).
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
const TYPES_LABEL = { click: "Ouverture", dwell: "Temps de lecture", rating: "Note", complete: "Terminé", quiz: "Mini-quiz" };

function toast(msg) {
  document.querySelectorAll(".toast").forEach((old) => old.remove());
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2600);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers.Authorization = "Bearer " + state.token;
  const res = await fetch(path, { ...options, headers });
  if (res.status === 401 && state.token) { logout(false); throw new Error("Session expirée, reconnectez-vous."); }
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
const state = { token: localStorage.getItem("sie_token"), me: null, themes: [], options: null, reco: null, opened: {} };

function saveSession(data) {
  state.token = data.token;
  state.me = data.user;
  localStorage.setItem("sie_token", data.token);
  localStorage.removeItem("sie_uid");               // ancien code de la version précédente, désormais inutile
}

async function logout(callServer = true) {
  if (callServer && state.token) { try { await post("/api/auth/logout"); } catch (_) { /* déjà expiré */ } }
  state.token = null; state.me = null;
  localStorage.removeItem("sie_token");
  go("#/");
}

function applyTheme(t) {
  document.documentElement.dataset.theme = t;
  localStorage.setItem("sie_theme", t);
}
applyTheme(localStorage.getItem("sie_theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));

/* ===================================================================== 3. routeur */
const PAGES = { dashboard, recos, catalog, path: pathPage, progress, history: historyPage, favorites, profile, privacy, item: itemPage };

async function render() {
  const [route, arg] = (location.hash.replace("#/", "") || "").split("?")[0].split("/");
  state.arg = arg ? decodeURIComponent(arg) : null;
  if (!state.token) return renderPublic(route);
  try {
    state.me = await api("/api/me");
    if (!state.options) { state.options = await api("/api/options"); state.themes = state.options.themes; }
  } catch (e) { return renderPublic("login"); }
  $("#public").classList.add("hidden");
  $("#app").classList.remove("hidden");
  $("#hello").textContent = `Bonjour ${state.me.username || "étudiant·e"} · cohorte ${state.me.cohort}`;
  if (!state.me.onboarded) return onboarding();
  const page = PAGES[route] ? route : "dashboard";
  document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("active", a.dataset.page === page));
  $("#sidebar").classList.remove("open");
  $("#menuBtn").setAttribute("aria-expanded", "false");
  $("#view").onclick = null;                        // évite de garder le gestionnaire de la page précédente
  $("#view").innerHTML = '<p class="muted">Chargement…</p>';
  try { await PAGES[page](); } catch (e) { $("#view").innerHTML = `<div class="notice warn">${esc(e.message)}</div>`; }
}
window.addEventListener("hashchange", render);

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
  box.classList.remove("hidden");
  if (route === "login") return loginPage(box);
  if (route === "register") return registerPage(box);
  if (route === "claim") return claimPage(box);
  box.innerHTML = `
  <div class="landing">
    <div class="row"><div class="brand"><div class="logo">S</div><div>SIE Learn<small>Intelligent Learning &amp; Recommendation Platform</small></div></div>
      <span class="spacer"></span><button class="ghost" id="themeBtnPub" aria-label="Basculer le mode clair ou sombre">Clair / sombre</button>
      <a class="btn" href="#/login">Se connecter</a><a class="btn primary" href="#/register">Créer un compte</a></div>
    <section class="hero">
      <div>
        <h1>Des ressources choisies pour votre parcours en Master SIE</h1>
        <p class="lead">SIE Learn recommande des cours universitaires, articles scientifiques et documentations officielles
        adaptés à vos thèmes, à votre niveau et à votre langue, puis s'ajuste à ce que vous consultez, terminez et réussissez aux mini-quiz.</p>
        <div class="row"><a class="btn primary" href="#/register">Commencer</a><a class="btn" href="#/login">J'ai déjà un compte</a></div>
        <p class="small muted" style="margin-top:12px">Ancienne version avec un simple code ? <a href="#/claim">Sécuriser mon ancien compte</a></p>
      </div>
      <div class="hero-box">
        <h3>Comment ça marche ?</h3>
        <ol class="small">
          <li><b>Contenu :</b> un premier tri par similarité de contenu (titre, objectifs, compétences ; FR/EN/AR).</li>
          <li><b>SASRec :</b> un Transformer séquentiel réordonne la liste <i>seulement</i> après validation sur assez de données réelles ;
            en attendant, la plateforme fonctionne en mode sémantique et l'indique.</li>
          <li><b>MMR :</b> la liste finale est diversifiée pour éviter dix ressources identiques.</li>
          <li><b>XAI :</b> chaque recommandation explique pourquoi elle vous est proposée.</li>
        </ol>
      </div>
    </section>
    <div class="features">
      <div class="panel"><h3>Ressources vérifiées</h3><p class="small muted">137 ressources d'universités, de revues et de documentations officielles ; aucune page Wikipédia.</p></div>
      <div class="panel"><h3>Parcours progressifs</h3><p class="small muted">Cinq parcours, dont les 12 étapes de la Piste 1 : du filtrage par contenu à SASRec et au projet EdNet.</p></div>
      <div class="panel"><h3>Mini-quiz</h3><p class="small muted">Vérifiez votre compréhension ; la maîtrise d'une étape exige 70 % au quiz.</p></div>
      <div class="panel"><h3>Loi 09-08</h3><p class="small muted">Pseudonyme, consentement explicite, export et suppression de vos données.</p></div>
    </div>
  </div>`;
  $("#themeBtnPub").onclick = toggleTheme;
}

function authShell(title, inner) {
  return `<div class="auth"><div class="brand"><div class="logo">S</div><div>SIE Learn<small>Intelligent Learning &amp; Recommendation</small></div></div>
    <div class="panel"><h2>${title}</h2>${inner}</div><p class="center small"><a href="#/">Retour à l'accueil</a></p></div>`;
}

function loginPage(box) {
  box.innerHTML = authShell("Connexion", `
    <form id="f"><label class="field">Identifiant<input name="username" autocomplete="username" required></label>
    <label class="field">Mot de passe<input name="password" type="password" autocomplete="current-password" required minlength="8"></label>
    <div id="err"></div><button class="primary" style="width:100%">Se connecter</button></form>
    <p class="small muted" style="margin-top:12px">Pas encore de compte ? <a href="#/register">Créer un compte</a></p>`);
  $("#f").onsubmit = async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    try { saveSession(await post("/api/auth/login", Object.fromEntries(f))); go("#/dashboard"); }
    catch (err) { $("#err").innerHTML = `<div class="notice warn">${esc(err.message)}</div>`; }
  };
}

function registerPage(box) {
  box.innerHTML = authShell("Créer un compte", `
    <form id="f">
      <label class="field">Identifiant (pseudonyme, pas votre nom)<input name="username" required pattern="[A-Za-z0-9_.\\-]{3,32}" autocomplete="username"></label>
      <label class="field">Mot de passe (8 caractères minimum)<input name="password" type="password" required minlength="8" autocomplete="new-password"></label>
      <p class="small">Votre cohorte :</p>
      <div class="chips" style="margin-bottom:12px"><label><input type="radio" name="cohort" value="TN" required>Temps Normal (TN)</label>
      <label><input type="radio" name="cohort" value="TA">Temps Aménagé (TA)</label></div>
      <details class="small" open><summary><b>Information et consentement (Loi 09-08)</b></summary>${CONSENT_TEXT}</details>
      <label class="row small" style="margin:10px 0"><input type="checkbox" name="consent"> J'ai lu ces informations et j'accepte que mes interactions soient enregistrées.</label>
      <p class="small muted">Sans consentement, vous pouvez parcourir le catalogue, mais rien n'est enregistré et aucune recommandation personnalisée n'est calculée.</p>
      <div id="err"></div><button class="primary" style="width:100%">Créer mon compte</button>
    </form>`);
  $("#f").onsubmit = async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const body = { username: f.get("username"), password: f.get("password"), cohort: f.get("cohort"), consent: f.get("consent") === "on" };
    try { saveSession(await post("/api/auth/register", body)); go("#/dashboard"); }
    catch (err) { $("#err").innerHTML = `<div class="notice warn">${esc(err.message)}</div>`; }
  };
}

function claimPage(box) {
  const old = localStorage.getItem("sie_uid") || "";
  box.innerHTML = authShell("Sécuriser mon ancien compte", `
    <p class="small muted">L'ancienne version vous identifiait par un simple code enregistré dans ce navigateur.
    Choisissez un identifiant et un mot de passe pour retrouver votre historique.</p>
    <form id="f"><label class="field">Ancien code<input name="legacy_code" value="${esc(old)}" required></label>
    <label class="field">Nouvel identifiant<input name="username" required></label>
    <label class="field">Mot de passe<input name="password" type="password" required minlength="8"></label>
    <div id="err"></div><button class="primary" style="width:100%">Sécuriser</button></form>`);
  $("#f").onsubmit = async (e) => {
    e.preventDefault();
    try { saveSession(await post("/api/auth/claim", Object.fromEntries(new FormData(e.target)))); go("#/dashboard"); }
    catch (err) { $("#err").innerHTML = `<div class="notice warn">${esc(err.message)}</div>`; }
  };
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

function onboarding() {
  $("#view").innerHTML = `<div class="panel"><h1>Bienvenue sur SIE Learn</h1>
    <p class="muted">Ces choix servent à vos premières recommandations, avant tout historique. Ils prennent une minute et restent modifiables dans « Profil ».</p>
    ${preferencesForm(state.me)}<div id="err"></div><button class="primary" id="go" style="margin-top:12px">Voir mes recommandations</button></div>`;
  bindThemeCounter();
  $("#go").onclick = async () => {
    try { await savePreferences(); go("#/recos"); }
    catch (e) { $("#err").innerHTML = `<div class="notice warn">${esc(e.message)}</div>`; }
  };
}

/* ===================================================================== 5. carte de ressource */
function stars(it) {
  const r = it.status?.rating || 0;
  return `<span class="stars" title="Votre note">${[1, 2, 3, 4, 5].map((v) => `<button data-act="rate" data-v="${v}" class="${v <= r ? "on" : ""}" aria-label="${v} étoiles">★</button>`).join("")}</span>`;
}

function resourceCard(it, origin, recoId = null) {
  const s = it.status || {};
  const reasons = it.reasons ? `<details class="why"><summary>Pourquoi cette recommandation ?</summary><ul>${it.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
      ${it.scores ? `<p class="small" style="margin-top:6px">Scores (écarts-types) : contenu ${it.scores.semantic ?? "–"} · séquentiel ${it.scores.sequential ?? "non utilisé"} · préférences ${it.scores.preferences ?? "–"} · final ${it.scores.final}</p>` : ""}</details>` : "";
  const source = it.institution || it.publisher;
  const badges = [s.completed ? '<span class="tag ok">Terminé</span>' : s.opened ? '<span class="tag">Lu</span>' : "",
    s.mastered ? '<span class="tag ok">Maîtrisé</span>' : s.quiz != null ? `<span class="tag warn">Quiz ${pct(s.quiz)}</span>` : "",
    it.peer_reviewed ? '<span class="tag ok">Évalué par les pairs</span>' : it.link_is_preprint ? '<span class="tag warn">Prépublication</span>' : "",
    it.free_access === false ? '<span class="tag warn">Accès payant</span>' : "", it.requires_registration ? '<span class="tag">Inscription requise</span>' : ""].join("");
  return `<article class="card" data-id="${esc(it.item_id)}" data-origin="${origin}" data-reco="${esc(recoId || "")}" ${it.lang === "ar" ? 'dir="rtl" lang="ar"' : `lang="${esc(it.lang)}"`}>
    <div class="tags"><span class="tag">${esc(it.theme)}</span><span class="tag">${esc(it.level)}</span><span class="tag">${esc(it.lang).toUpperCase()}</span>
      <span class="tag">${esc(it.format || it.type)} · ${esc(it.duration_min)} min</span>${badges}</div>
    <h3 dir="auto">${esc(it.title)}</h3>
    ${source ? `<div class="meta" dir="auto">${esc(source)}${it.publication_year ? " · " + esc(it.publication_year) : ""}</div>` : ""}
    <p class="small muted" dir="auto">${esc(it.description)}</p>
    ${it.learning_objectives ? `<div class="objective" dir="auto"><b>Objectif :</b> ${esc(it.learning_objectives)}</div>` : ""}
    ${it.skills ? `<div class="skills muted" dir="auto">Compétences : ${esc(it.skills)}</div>` : ""}
    ${reasons}
    <div class="row">
      <button class="primary" data-act="open">Consulter</button>
      <a class="btn" href="#/item/${encodeURIComponent(it.item_id)}">Fiche</a>
      ${it.has_quiz ? '<button data-act="quiz">Mini-quiz</button>' : ""}
      ${s.completed ? "" : '<button data-act="done">Terminé</button>'}
    </div>
    <div class="row small muted">Votre avis : ${stars(it)}<span class="spacer"></span>
      <button class="ghost" data-act="fav" data-on="${it.favorite ? 1 : 0}" aria-pressed="${it.favorite ? "true" : "false"}">${it.favorite ? "Retirer des favoris" : "Ajouter aux favoris"}</button></div>
  </article>`;
}

/* Un seul gestionnaire de clics pour toutes les cartes de la page. */
async function onCardClick(e) {
  const btn = e.target.closest("button[data-act]");
  if (!btn) return;
  const card = btn.closest(".card");
  const id = card.dataset.id, origin = card.dataset.origin, recoId = card.dataset.reco || null;
  const act = btn.dataset.act;
  const needsConsent = ["open", "done", "rate", "quiz"].includes(act);
  if (needsConsent && !state.me.consent && act !== "open") return toast("Activez le consentement dans « Mes données » pour enregistrer vos interactions.");
  try {
    if (act === "open") {
      const it = await api("/api/items/" + encodeURIComponent(id));
      if (state.me.consent) { await feedback(id, "click", null, origin, recoId); state.opened[id] = { t: Date.now(), origin, recoId }; }
      window.open(it.url, "_blank", "noopener");
    } else if (act === "done") {
      await feedback(id, "complete", null, origin, recoId);
      btn.remove(); toast("Ressource marquée comme terminée");
    } else if (act === "rate") {
      const v = +btn.dataset.v;
      await feedback(id, "rating", v, origin, recoId);
      card.querySelectorAll(".stars button").forEach((b) => b.classList.toggle("on", +b.dataset.v <= v));
      toast("Merci pour votre note");
    } else if (act === "quiz") {
      openQuiz(id, origin, recoId);
    } else if (act === "fav") {
      const on = btn.dataset.on !== "1";
      await (on ? put : del)("/api/me/favorites/" + encodeURIComponent(id));
      btn.dataset.on = on ? "1" : "0";
      btn.setAttribute("aria-pressed", String(on));
      btn.textContent = on ? "Retirer des favoris" : "Ajouter aux favoris";
      toast(on ? "Ajouté aux favoris" : "Retiré des favoris");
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

function consentBanner() {
  return state.me.consent ? "" : `<div class="notice warn">Vous n'avez pas donné votre consentement : rien n'est enregistré et les recommandations personnalisées sont désactivées.
    <a href="#/privacy">Gérer mon consentement</a></div>`;
}

/* ===================================================================== 6. pages de l'étudiant */
async function dashboard() {
  const s = await api("/api/me/summary");
  let recoHtml = "";
  if (state.me.consent) {
    const r = await api(`/recommend/${state.me.user_id}?k=3`);
    state.reco = r;
    recoHtml = cardsGrid(r.items, "reco", r.reco_id);
  }
  $("#view").innerHTML = `
    <h1>Tableau de bord</h1>${consentBanner()}
    <div class="kpis">
      <div class="kpi"><div class="v">${s.consulted}</div><div class="l">ressources consultées</div></div>
      <div class="kpi"><div class="v">${s.completed}</div><div class="l">ressources terminées</div></div>
      <div class="kpi"><div class="v">${s.minutes_completed} min</div><div class="l">de lecture terminée</div></div>
      <div class="kpi"><div class="v">${s.quiz_mean == null ? "–" : pct(s.quiz_mean)}</div><div class="l">score moyen aux quiz (${s.quiz_taken})</div></div>
      <div class="kpi"><div class="v">${s.mastered}</div><div class="l">ressources maîtrisées (quiz &ge; 70 %)</div></div>
    </div>
    ${s.consulted === 0 ? '<div class="notice">Commencez par ouvrir une recommandation : vos indicateurs se rempliront avec vos vraies activités.</div>' : ""}
    <div class="panel"><div class="row"><h2>Pour vous maintenant</h2><span class="spacer"></span><a class="btn" href="#/recos">Toutes les recommandations →</a></div>${recoHtml || '<p class="muted">Consentement requis.</p>'}</div>
    <div class="panel"><div class="row"><h2>Mes parcours</h2><span class="spacer"></span><a class="btn" href="#/path">Tous les parcours</a></div>${pathBars(s.paths)}</div>`;
  $("#view").onclick = onCardClick;
}

function pathBars(paths) {
  return `<table>${paths.map((p) => `<tr><td style="width:45%"><a href="#/path/${esc(p.path_id)}">${esc(p.title)}</a>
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
  $("#view").innerHTML = `<div class="row"><h1>Recommandations</h1><span class="spacer"></span>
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

async function catalog() {
  const q = new URLSearchParams(sessionStorage.getItem("sie_filters") || "");
  const o = state.options;
  const opt = (name, label, values, labels = {}) => `<select data-f="${name}" aria-label="${label}"><option value="">${label}</option>
      ${values.map((v) => `<option value="${esc(v)}" ${q.get(name) === String(v) ? "selected" : ""}>${esc(labels[v] || v)}</option>`).join("")}</select>`;
  $("#view").innerHTML = `<h1>Catalogue</h1>${consentBanner()}
    <div class="panel"><div class="filters">
      <input type="search" id="q" placeholder="Rechercher un titre, un auteur, une compétence…" value="${esc(q.get("q") || "")}">
      ${opt("theme", "Tous les domaines", o.themes)}${opt("level", "Tous niveaux", o.levels)}
      ${opt("lang", "Toutes langues", o.langs, LANGS)}${opt("format", "Tous formats", o.formats)}
      ${opt("max_duration", "Toute durée", [30, 60, 120, 300], { 30: "30 min au plus", 60: "1 h au plus", 120: "2 h au plus", 300: "5 h au plus" })}
      ${opt("institution", "Tous établissements", o.institutions)}
      ${opt("free", "Accès libre ou non", ["true"], { true: "Accès libre uniquement" })}
      <button id="reset">Effacer les filtres</button></div></div>
    <p class="small muted" id="count"></p><div id="list"></div>`;
  const load = async () => {
    const params = new URLSearchParams({ q: $("#q").value });
    document.querySelectorAll("[data-f]").forEach((s) => s.value && params.set(s.dataset.f, s.value));
    sessionStorage.setItem("sie_filters", params.toString());
    const list = await api("/api/catalog?" + params);
    $("#count").textContent = `${list.length} ressource(s)`;
    $("#list").innerHTML = cardsGrid(list, "catalog");
  };
  let timer;
  $("#q").oninput = () => { clearTimeout(timer); timer = setTimeout(load, 250); };
  document.querySelectorAll("[data-f]").forEach((s) => (s.onchange = load));
  $("#reset").onclick = () => { sessionStorage.removeItem("sie_filters"); catalog(); };
  $("#list").onclick = onCardClick;
  await load();
}

async function pathPage() {
  if (state.arg) return pathDetail(state.arg);
  const paths = await api("/api/paths");
  $("#view").innerHTML = `<h1>Parcours d'apprentissage</h1>${consentBanner()}
    <p class="muted">Chaque parcours ordonne des ressources vérifiées. <b>Lu</b> : une ressource de l'étape est ouverte ;
      <b>terminé</b> : une ressource est marquée terminée ; <b>maîtrisé</b> : un mini-quiz de l'étape est réussi à 70 % ou plus.</p>
    <div class="path-list">${paths.map((p) => `<div class="panel"><h2>${esc(p.title)}</h2><p class="small muted">${esc(p.description || "")}</p>
      <div class="bar"><span style="width:${100 * (p.progress || 0)}%"></span></div>
      <p class="small">${p.completed_steps}/${p.total_steps} étapes terminées${p.next_step ? " · en cours : " + esc(p.next_step) : ""}</p>
      <a class="btn primary" href="#/path/${esc(p.path_id)}">${p.completed_steps ? "Reprendre" : "Commencer"}</a></div>`).join("")}</div>`;
}

async function pathDetail(id) {
  const p = await api("/api/paths/" + encodeURIComponent(id));
  const li = (i) => `<li dir="auto"><a href="#/item/${encodeURIComponent(i.item_id)}">${esc(i.title)}</a>
    <span class="small muted">· ${esc(i.level)} · ${esc(i.lang).toUpperCase()} · ${esc(i.duration_min)} min</span>
    ${i.status.completed ? '<span class="tag ok">Terminé</span>' : i.status.opened ? '<span class="tag">Lu</span>' : ""}${i.status.mastered ? '<span class="tag ok">Maîtrisé</span>' : ""}</li>`;
  $("#view").innerHTML = `<p class="small"><a href="#/path">Tous les parcours</a></p><h1>${esc(p.title)}</h1>${consentBanner()}
    <div class="panel"><div class="row"><b>${p.completed_steps}/${p.total_steps} étapes terminées</b><span class="spacer"></span>
      <span class="small muted">${p.read_steps} lues · ${p.mastered_steps} maîtrisées</span></div>
      <div class="bar" style="margin:8px 0"><span style="width:${100 * (p.progress || 0)}%"></span></div>
      <p class="small muted">Prérequis : ${esc(p.prerequisites || "aucun")}</p>
      ${p.resume ? `<a class="btn primary" href="#/item/${encodeURIComponent(p.resume.item_id)}">Reprendre : ${esc(p.resume.title)}</a>` : '<div class="notice ok">Parcours terminé.</div>'}
      ${p.skills_acquired.length ? `<p class="small" style="margin-top:10px"><b>Compétences validées par quiz :</b> ${p.skills_acquired.map(esc).join(" · ")}</p>` : ""}</div>
    ${p.steps.map((s) => `<div class="step ${s.step === p.current_step ? "current" : ""}">
      <div class="row"><b>Étape ${s.step} · ${esc(s.title)}</b><span class="spacer"></span><span class="state">
        ${s.state.mastered ? '<span class="tag ok">Maîtrisée</span>' : s.state.completed ? '<span class="tag ok">Terminée</span>' : s.state.read ? '<span class="tag">Lue</span>' : '<span class="tag">À faire</span>'}
        ${s.step === p.current_step ? '<span class="tag warn">Étape en cours</span>' : ""}</span></div>
      ${s.skills ? `<p class="small muted">Compétences visées : ${esc(s.skills)}</p>` : ""}
      <ul>${s.items.map(li).join("")}</ul>
      ${s.needs_remediation ? `<div class="notice warn small">Quiz de l'étape inférieur à 50 % : revoyez d'abord ces ressources.</div><ul>${s.remediation.map(li).join("")}</ul>`
        : s.remediation.length ? `<details class="small"><summary>Ressources de remédiation</summary><ul>${s.remediation.map(li).join("")}</ul></details>` : ""}
    </div>`).join("")}`;
}

async function itemPage() {
  const it = await api("/api/me/items/" + encodeURIComponent(state.arg));
  const row = (label, v) => v == null || v === "" ? "" : `<dt>${label}</dt><dd dir="auto">${v}</dd>`;
  const yesNo = (v) => v == null ? "inconnu" : v ? "oui" : "non";
  $("#view").innerHTML = `<p class="small"><a href="javascript:history.back()">Retour</a></p>
    ${it.active ? "" : `<div class="notice warn">Ressource retirée du catalogue (${esc(it.retired_reason || "")}) : conservée dans votre historique, plus recommandée.</div>`}
    <div class="grid" style="grid-template-columns:1fr">${resourceCard(it, "catalog")}</div>
    <div class="panel detail"><h2>Fiche pédagogique</h2><dl>
      ${row("Objectif", esc(it.learning_objectives))}${row("Prérequis", esc(it.prerequisites))}${row("Compétences", esc(it.skills))}
      ${row("Activité pratique", esc(it.practical_activity))}${row("Durée estimée", esc(it.duration_min) + " min")}
      ${row("Type", esc(it.type))}${row("Auteurs", esc(it.authors))}${row("Établissement", esc(it.institution))}
      ${row("Année", esc(it.publication_year))}${row("Référence", esc(it.scientific_reference))}
      ${row("DOI", it.doi ? `<a href="https://doi.org/${esc(it.doi)}" target="_blank" rel="noopener">${esc(it.doi)}</a>` : "")}
      ${row("Évalué par les pairs", yesNo(it.peer_reviewed))}${row("Accès libre", yesNo(it.free_access))}
      ${row("Inscription requise", yesNo(it.requires_registration))}${row("Lien vérifié le", esc(it.last_verified || "non vérifié"))}
    </dl></div>
    ${it.paths.length ? `<div class="panel"><h2>Dans vos parcours</h2>${it.paths.map((p) => `<p><a href="#/path/${esc(p.path_id)}">${esc(p.title)}</a> · étape ${p.step} (${esc(p.step_title)})
      ${p.next_step ? `<br><span class="small">Étape suivante : <b>${esc(p.next_step)}</b> ${p.next_items.map((i) => `<a href="#/item/${encodeURIComponent(i)}">${esc(i)}</a>`).join(" ")}</span>` : ""}</p>`).join("")}</div>` : ""}`;
  $("#view").onclick = onCardClick;
}

async function progress() {
  const [s, h] = await Promise.all([api("/api/me/summary"), api("/api/me/history")]);
  const quiz = h.filter((e) => e.type === "quiz").reverse();
  $("#view").innerHTML = `<h1>Progression et quiz</h1>
    <div class="kpis">
      <div class="kpi"><div class="v">${s.consulted}</div><div class="l">lues (ouvertes)</div></div>
      <div class="kpi"><div class="v">${s.completed}</div><div class="l">terminées (déclaré)</div></div>
      <div class="kpi"><div class="v">${s.mastered}</div><div class="l">maîtrisées (quiz &ge; 70 %)</div></div>
    </div>
    <div class="panel"><h2>Parcours</h2>${pathBars(s.paths)}</div>
    <div class="panel"><h2>Ressources terminées par thème</h2>${progressBars(s.progress)}</div>
    <div class="panel"><h2>Scores aux mini-quiz</h2>${quiz.length ? '<canvas id="quizChart"></canvas>' : '<div class="empty">Aucun quiz passé pour l\'instant.</div>'}</div>`;
  if (quiz.length && window.Chart) {
    new Chart($("#quizChart"), { type: "line", data: { labels: quiz.map((e) => fmtDate(e.ts)),
      datasets: [{ label: "Score (%)", data: quiz.map((e) => Math.round(100 * e.value)), tension: 0.25 }] },
      options: { scales: { y: { min: 0, max: 100 } }, plugins: { tooltip: { callbacks: { afterLabel: (c) => quiz[c.dataIndex].title } } } } });
  }
}

async function historyPage() {
  const h = await api("/api/me/history");
  $("#view").innerHTML = `<h1>Historique</h1>${h.length ? `<div class="panel"><table><tr><th>Date</th><th>Ressource</th><th>Action</th><th class="num">Valeur</th><th>Depuis</th></tr>
    ${h.map((e) => `<tr><td>${fmtDate(e.ts)}</td><td dir="auto">${esc(e.title)}${e.retired ? " <span class=\"tag warn\">retirée</span>" : ""}</td><td>${TYPES_LABEL[e.type] || esc(e.type)}</td>
      <td class="num">${e.type === "quiz" ? pct(e.value) : e.type === "dwell" ? Math.round(e.value) + " s" : e.type === "rating" ? e.value + " ★" : ""}</td><td class="small muted">${esc(e.origin || "")}</td></tr>`).join("")}</table></div>`
    : '<div class="empty">Votre historique est vide.</div>'}`;
}

async function favorites() {
  const list = await api("/api/me/favorites");
  $("#view").innerHTML = `<h1>Favoris</h1>${cardsGrid(list, "favorites")}`;
  $("#view").onclick = onCardClick;
}

async function profile() {
  $("#view").innerHTML = `<h1>Profil et préférences</h1>
    <div class="panel"><h2>Préférences de recommandation</h2>${preferencesForm(state.me)}<div id="err"></div><button class="primary" id="save" style="margin-top:12px">Enregistrer</button></div>
    <div class="panel"><h2>Mot de passe</h2><form id="pw" class="row">
      <input type="password" name="old_password" placeholder="Mot de passe actuel" required>
      <input type="password" name="new_password" placeholder="Nouveau (8 caractères min.)" minlength="8" required>
      <button>Modifier</button></form></div>
    <div class="panel small muted">Identifiant : <b>${esc(state.me.username)}</b> · groupe d'expérimentation : ${esc(state.me.ab_group)} · inscrit le ${fmtDate(state.me.created_at)}</div>`;
  bindThemeCounter();
  $("#save").onclick = async () => {
    try { await savePreferences(); toast("Préférences enregistrées"); }
    catch (e) { $("#err").innerHTML = `<div class="notice warn">${esc(e.message)}</div>`; }
  };
  $("#pw").onsubmit = async (e) => {
    e.preventDefault();
    try { await post("/api/auth/password", Object.fromEntries(new FormData(e.target))); e.target.reset(); toast("Mot de passe modifié"); }
    catch (err) { toast(err.message); }
  };
}

async function privacy() {
  const me = state.me;
  $("#view").innerHTML = `<h1>Mes données personnelles</h1>
    <div class="panel"><h2>Consentement</h2>
      <p>${me.consent ? `Donné le ${fmtDate(me.consent_at)}.` : "Non donné : aucune interaction n'est enregistrée."}</p>
      <p class="small muted">Retirer votre consentement arrête toute collecte et retire vos lignes des instantanés d'entraînement.
        Un modèle déjà publié n'est pas modifié ; il est remplacé au prochain réentraînement, qui ne vous inclura plus.</p>
      <details class="small"><summary>Rappel des informations (Loi 09-08)</summary>${CONSENT_TEXT}</details>
      <button id="consent" class="${me.consent ? "danger" : "primary"}">${me.consent ? "Retirer mon consentement" : "Donner mon consentement"}</button></div>
    <div class="panel"><h2>Exercer mes droits</h2>
      <div class="row"><button id="export">Télécharger mes données (JSON)</button>
      <button id="reset" class="danger">Effacer mon historique</button>
      <button id="delete" class="danger">Supprimer mon compte</button></div>
      <p class="small muted" style="margin-top:10px">L'effacement retire aussi vos lignes des instantanés pseudonymisés utilisés pour l'entraînement.</p></div>`;
  $("#consent").onclick = async () => { state.me = await post("/api/me/consent", { given: !me.consent }); privacy(); };
  $("#export").onclick = async () => {
    const data = await api("/api/me/export");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    a.download = "sie-learn-mes-donnees.json"; a.click();
  };
  $("#reset").onclick = async () => { if (confirm("Effacer tout votre historique ?")) { await del("/api/me/history"); toast("Historique effacé"); } };
  $("#delete").onclick = async () => { if (confirm("Supprimer définitivement votre compte et toutes vos données ?")) { await del("/api/me"); logout(false); } };
}

/* ===================================================================== 7. mini-quiz */
let quizCtx = null;
async function openQuiz(id, origin, recoId) {
  const it = await api("/api/items/" + encodeURIComponent(id));
  quizCtx = { id, origin, recoId, n: it.quiz.length };
  $("#quizTitle").textContent = "Mini-quiz · " + it.title;
  $("#quizResult").innerHTML = "";
  $("#quizSubmit").hidden = false;
  $("#quizForm").innerHTML = it.quiz.map((q, i) => `<fieldset style="border:none;padding:0;margin:0 0 12px"><p dir="auto"><b>${i + 1}. ${esc(q.q)}</b></p>
    ${q.choices.map((c, j) => `<label dir="auto" style="display:block;margin:4px 0"><input type="radio" name="q${i}" value="${j}"> ${esc(c)}</label>`).join("")}</fieldset>`).join("");
  $("#quizDlg").showModal();
}
$("#quizSubmit")?.addEventListener("click", async () => {
  const answers = [...Array(quizCtx.n).keys()].map((i) => document.querySelector(`input[name=q${i}]:checked`));
  if (answers.some((a) => !a)) return toast("Répondez à toutes les questions.");
  $("#quizSubmit").hidden = true;                                   // une seule tentative par ouverture
  try {
    const r = await post(`/api/items/${encodeURIComponent(quizCtx.id)}/quiz`, { answers: answers.map((a) => +a.value), origin: quizCtx.recoId ? "reco" : quizCtx.origin, reco_id: quizCtx.recoId });
    $("#quizForm").innerHTML = "";
    $("#quizResult").innerHTML = `<p>Score : <b>${r.correct}/${r.total}</b></p>` + r.correction.map((c) =>
      `<p dir="auto"><span class="tag ${c.ok ? "ok" : "warn"}">${c.ok ? "Correct" : "Incorrect"}</span> ${esc(c.q)}<br><span class="small muted">Bonne réponse : ${esc(c.answer_text)}</span></p>`).join("")
      + `<p class="small muted">${r.score >= 0.7 ? "Ressource maîtrisée (70 % ou plus)." : "Maîtrise à partir de 70 % : vous pourrez réessayer après relecture."}</p>`;
  } catch (e) { $("#quizSubmit").hidden = false; toast(e.message); }
});
$("#quizClose")?.addEventListener("click", () => { $("#quizDlg").close(); if (location.hash.includes("progress") || location.hash.includes("path")) render(); });

/* ===================================================================== 8. temps de consultation */
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState !== "visible") return;
  for (const [id, o] of Object.entries(state.opened)) {
    const seconds = Math.min(4 * 3600, Math.round((Date.now() - o.t) / 1000));
    feedback(id, "dwell", seconds, o.origin, o.recoId).catch(() => {});
    delete state.opened[id];
  }
});

/* ===================================================================== démarrage */
function toggleTheme() { applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"); }
document.addEventListener("DOMContentLoaded", () => {
  $("#themeBtn").onclick = toggleTheme;
  $("#logoutBtn").onclick = () => logout(true);
  $("#menuBtn").onclick = () => {
    const open = $("#sidebar").classList.toggle("open");
    $("#menuBtn").setAttribute("aria-expanded", String(open));
  };
  render();
});
