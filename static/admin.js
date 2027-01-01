/* Bawsala — tableau de bord administrateur. Chaque onglet a sa fonction de rendu.
   Les données affichées viennent uniquement de l'API (/admin/*) : aucune valeur inventée. */
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
/* Une métrique absente n'est jamais affichée comme 0 : « Données insuffisantes ». */
const NA = '<span class="muted small">Données insuffisantes</span>';
const f = (x, d = 3) => (x == null || Number.isNaN(x) ? NA : typeof x === "number" ? x.toFixed(d) : esc(x));
const pc = (x) => (x == null ? NA : (100 * x).toFixed(1) + " %");
const dt = (ts) => (ts ? new Date(ts * 1000).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" }) : "–");
const SOURCES = {
  real: "Étudiants réels TN/TA : seules données valables pour l'évaluation online du rapport.",
  simulation: "Agents synthétiques : comportement codé (hypothèses), utile pour démontrer la chaîne technique. Ne valide rien sur de vrais étudiants.",
  legacy: "Comptes créés avant la migration : provenance non vérifiée. Reclassez-les dans Vue générale → Comptes.",
  test: "Comptes de test de l'équipe : exclus de toutes les analyses.",
};

let TOKEN = sessionStorage.getItem("sie_admin") || "";
let TAB = "overview", M = null, OFF = null, charts = {}, timer = null;

async function api(path, opts = {}) {
  const r = await fetch(path, { ...opts, headers: { "X-Admin-Token": TOKEN, "Content-Type": "application/json" } });
  if (r.status === 401 || r.status === 503) { showLogin((await r.json()).detail); throw new Error("accès refusé"); }
  const body = await r.json();
  if (!r.ok) throw new Error(body.detail || "Erreur " + r.status);
  return body;
}

function table(head, rows, numericFrom = 1) {
  if (!rows.length) return '<div class="empty">Pas encore de données.</div>';
  return `<div class="tscroll"><table><tr>${head.map((h, i) => `<th class="${i >= numericFrom ? "num" : ""}">${h}</th>`).join("")}</tr>
    ${rows.map((r) => `<tr>${r.map((c, i) => `<td class="${i >= numericFrom ? "num" : ""}">${c}</td>`).join("")}</tr>`).join("")}</table></div>`;
}

/* Couleurs du site (émeraude, safran, menthe) au lieu des teintes par défaut de la bibliothèque. */
function chart(id, config) {
  if (charts[id]) charts[id].destroy();
  const el = document.getElementById(id);
  if (!el || !window.Chart) return;
  const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const colors = [css("--brand"), css("--cta"), css("--paper-m"), css("--paper-d"), css("--warn")];
  Chart.defaults.color = css("--muted"); Chart.defaults.borderColor = css("--line"); Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  (config.data?.datasets || []).forEach((d, i) => {
    const c = colors[i % colors.length];
    if (d.backgroundColor == null) d.backgroundColor = config.type === "line" ? c : c;
    if (d.borderColor == null && config.type === "line") d.borderColor = c;
  });
  charts[id] = new Chart(el, config);
}

/* ------------------------------------------------------------------ connexion */
function showLogin(msg) {
  $("#dash").classList.add("hidden");
  $("#login").classList.remove("hidden");
  if (msg) $("#loginErr").innerHTML = `<div class="notice warn">${esc(msg)}</div>`;
}
$("#tokEye").onclick = () => {
  const show = $("#token").type === "password";
  $("#token").type = show ? "text" : "password";
  $("#tokEye").textContent = show ? "Masquer" : "Afficher";
  $("#tokEye").setAttribute("aria-pressed", String(show));
};
$("#loginForm").onsubmit = async (e) => {
  e.preventDefault();
  TOKEN = $("#token").value.trim();
  try { await api("/admin/check"); sessionStorage.setItem("sie_admin", TOKEN); start(); } catch (_) { /* message déjà affiché */ }
};
$("#logout").onclick = () => { sessionStorage.removeItem("sie_admin"); TOKEN = ""; location.reload(); };

/* ------------------------------------------------------------------ chargement */
async function load() {
  const src = $("#source").value, k = $("#kfilter").value;
  $("#sourceNote").textContent = SOURCES[src];
  $("#sourceNote").className = "notice " + (src === "real" ? "ok" : "warn");
  M = await api(`/admin/metrics?source=${src}${k ? "&k=" + k : ""}`);
  $("#updated").textContent = `Mis à jour ${new Date().toLocaleTimeString("fr-FR")} · calcul ${M.generated_in_ms} ms · données « ${src} »${k ? " · K = " + k : ""}`;
  await render();
}

async function render() {
  drawNav();
  try { await TABS[TAB](); } catch (e) { $("#content").innerHTML = `<div class="notice warn">${esc(e.message)}</div>`; }
}

/* ------------------------------------------------------------------ navigation à deux niveaux
   Cinq sections ; chacune regroupe les écrans qui répondent à la même question. */
const GROUPS = [
  { id: "suivi", label: "Suivi", tabs: [["overview", "Vue générale"], ["monitoring", "Monitoring et Drift"]] },
  { id: "modele", label: "Modèle", tabs: [["status", "Statut du modèle"], ["models", "Gestion des modèles"]] },
  { id: "donnees", label: "Données", tabs: [["collection", "Collecte réelle"], ["catalog", "Catalogue"], ["etl", "Pipeline ETL"], ["exports", "Exports CSV"]] },
  { id: "eval", label: "Évaluation", tabs: [["offline", "Offline"], ["online", "Online"], ["simulation", "Simulation"]] },
  { id: "equite", label: "Comparaisons et équité", tabs: [["ab", "A/B Testing"], ["cohorts", "Comparaison TN/TA"], ["diversity", "Diversité et MMR"], ["fairness", "Équité"]] },
];
const groupOf = (t) => GROUPS.find((g) => g.tabs.some((x) => x[0] === t)) || GROUPS[0];
function drawNav() {
  const g = groupOf(TAB);
  $("#groups").innerHTML = GROUPS.map((x) => `<button role="tab" data-group="${x.id}" class="${x === g ? "active" : ""}" aria-selected="${x === g}">${x.label}</button>`).join("");
  $("#tabs").innerHTML = g.tabs.length > 1 ? g.tabs.map(([id, label]) => `<button data-tab="${id}" class="${id === TAB ? "active" : ""}" aria-current="${id === TAB}">${label}</button>`).join("") : "";
}

/* ------------------------------------------------------------------ onglets */
const TABS = { overview, status: statusTab, collection, offline, online, simulation, cohorts, ab, diversity, fairness, monitoring, etl, models, catalog, exports };

/* ------------------------------------------------------------------ V3 : statut du modèle */
function bar(x) { return `<div class="bar"><span style="width:${100 * (x || 0)}%"></span></div>`; }

function sourcePanel(title, st) {
  const d = st.data, th = d.thresholds, p = st.published, m = (p || st.last_candidate || {}).metrics || {};
  const prog = [["Interactions positives", d.positives, th.min_positives, d.progress.positives],
    ["Séquences (≥ 2 positives)", d.sequences, th.min_sequences, d.progress.sequences],
    ["Étudiants évaluables (≥ 4 positives)", d.eval_users, th.min_eval_users, d.progress.eval_users]];
  return `<div class="panel"><h2>${title}</h2>
    <p><b>Mode actuel :</b> ${esc(st.mode)} · modèle servi <code>${esc(st.serving)}</code></p>
    <p class="small muted">${esc(st.diagnostic || "")}</p>
    <div class="notice ${d.message.startsWith("seuils") ? "ok" : "warn"}">État des données : ${esc(d.message)}</div>
    ${table(["Seuil (non modifiable)", "Actuel", "Minimum", "Progression"], prog.map(([l, v, t, x]) => [l, v, t, bar(x)]), 1)}
    ${table(["Information", "Valeur"], [
      ["Étudiants consentants", d.consenting_students], ["Étudiants utilisables (séquences)", d.usable_students],
      ["Événements après contrôle qualité", d.events],
      ["Dernier ETL", st.last_etl ? `${dt(st.last_etl.started)} · ${esc(st.last_etl.status)} (${esc(st.last_etl.trigger)})` : "jamais lancé"],
      ["Dernier modèle publié", p ? `<code>${esc(p.version)}</code> le ${dt(p.published_at)}` : "aucun"],
      ["Données d'entraînement", p ? `<code>${esc(p.dataset_version)}</code>` : NA],
      ["Validation (cascade / sémantique / popularité, nDCG@10)", m.cascade_sasrec ? `${f(m.cascade_sasrec["nDCG@10"], 4)} / ${f(m.semantic_only["nDCG@10"], 4)} / ${f(m.popularity["nDCG@10"], 4)}` : NA],
      ["Dernier rejet", st.rejection_reason ? esc(st.rejection_reason) : "aucun"],
      ["Version du catalogue servie", `<code>${esc(st.catalog_version)}</code>`],
      ["Catalogue du modèle publié", p ? `<code>${esc(st.model_catalog_version)}</code>${st.catalog_changed_since_training ? ' <span class="tag warn">catalogue modifié depuis</span>' : ""}` : NA],
      ["Effacements depuis l'entraînement", st.erasures_since_training == null ? "sans objet" : st.erasures_since_training ? `${st.erasures_since_training} : réentraînement recommandé` : "0"],
    ], 1)}
    <p class="small muted">Règle de publication : ${esc(st.publication_rule)}.</p></div>`;
}

async function statusTab() {
  const s = await api("/admin/model-status");
  $("#content").innerHTML = `
    <div class="notice">Quatre moteurs distincts : (1) <b>résultats offline EdNet</b> des notebooks (figés, onglet Évaluation Offline) ;
      (2) <b>modèle réel SIE</b>, entraîné uniquement sur les étudiants consentants ; (3) <b>modèle simulé</b>, réservé aux agents ;
      (4) <b>moteur sémantique de cold-start</b> (${esc(s.semantic.embeddings)}, ${s.semantic.items} ressources), toujours disponible.</div>
    ${sourcePanel("Modèle réel SIE (étudiants TN/TA)", s.real)}
    ${sourcePanel("Modèle simulé (agents synthétiques)", s.simulation)}`;
}

async function collection() {
  const c = await api("/admin/collection");
  const days = Object.keys(c.daily);
  $("#content").innerHTML = `
    <div class="notice ok">${esc(c.note)} Aucune donnée réelle n'est générée par la plateforme.</div>
    <div class="kpis">
      <div class="kpi"><div class="v">${c.students}</div><div class="l">étudiants consentants · objectif ${c.target_students.join("–")}</div>${bar(c.progress_students)}</div>
      <div class="kpi"><div class="v">${c.active_students}</div><div class="l">étudiants actifs</div></div>
      <div class="kpi"><div class="v">${c.interactions}</div><div class="l">interactions · objectif ${c.target_interactions.join("–")}</div>${bar(c.progress_interactions)}</div>
    </div>
    <div class="panel"><h2>Par cohorte</h2>${table(["Cohorte", "Étudiants", "Interactions"], Object.entries(c.by_cohort).map(([k, v]) => [k, v.students, v.interactions]))}</div>
    <div class="panel"><h2>Par type</h2>${table(["Type", "Nombre"], Object.entries(c.by_type).map(([k, v]) => [esc(k), v]))}</div>
    <div class="panel"><h2>Par jour</h2>${days.length ? '<canvas id="cDays"></canvas>' : '<div class="empty">Aucune interaction réelle pour l\'instant.</div>'}</div>`;
  chart("cDays", { type: "bar", data: { labels: days, datasets: [{ label: "interactions réelles", data: days.map((d) => c.daily[d]) }] }, options: { animation: false } });
}

/* ------------------------------------------------------------------ V3 : catalogue */
async function catalog() {
  const c = await api("/admin/catalog");
  const q = (sessionStorage.getItem("sie_cat_q") || "").toLowerCase();
  const rows = c.items.filter((i) => !q || `${i.item_id} ${i.title} ${i.theme} ${i.institution || ""}`.toLowerCase().includes(q));
  $("#content").innerHTML = `
    <div class="kpis">
      <div class="kpi"><div class="v">${c.active}</div><div class="l">ressources actives</div></div>
      <div class="kpi"><div class="v">${c.retired}</div><div class="l">retirées (jamais supprimées)</div></div>
      <div class="kpi"><div class="v" style="font-size:1rem"><code>${esc(c.version)}</code></div><div class="l">version du catalogue · ${esc(c.embeddings)}</div></div>
    </div>
    <div class="panel row"><button id="check">Contrôler doublons et métadonnées</button><button id="reindex">Recalculer les embeddings</button>
      <a class="btn" id="exportCat" href="#">Exporter le catalogue (CSV)</a><span class="spacer"></span>
      <input id="catQ" placeholder="Filtrer" value="${esc(q)}"></div>
    <div id="checkOut"></div>
    <div class="panel"><h2>Ajouter ou modifier une ressource</h2>
      <p class="small muted">Contrôles : URL HTTPS unique, pas de Wikipédia, identifiant jamais réutilisé pour un autre site, quiz d'au moins 2 questions.
        Une ressource modifiée ici n'est plus écrasée par le CSV : exportez le catalogue et versionnez-le dans Git pour la rendre durable.</p>
      <form id="itemForm" class="filters">
        ${["item_id", "title", "url", "type", "theme", "institution", "authors", "doi", "skills", "learning_objectives", "prerequisites"].map((k) => `<input name="${k}" placeholder="${k}">`).join("")}
        <select name="lang"><option>fr</option><option>en</option><option>ar</option></select>
        <select name="level"><option>débutant</option><option>intermédiaire</option><option>avancé</option></select>
        <input name="duration_min" type="number" min="1" placeholder="durée (min)">
        <textarea name="description" placeholder="description" style="grid-column:1/-1"></textarea>
        <textarea name="quiz" placeholder='quiz JSON : [{"q":"…","choices":["a","b"],"answer":0}, …]' style="grid-column:1/-1"></textarea>
        <button class="primary">Enregistrer</button></form><div id="itemOut"></div></div>
    <div class="panel"><h2>Importer un CSV (format V3)</h2><input type="file" id="csvFile" accept=".csv"><div id="importOut"></div></div>
    <div class="panel"><h2>Ressources (${rows.length})</h2>${table(["ID", "Titre", "Thème", "Langue", "Niveau", "Établissement", "Vérifié", "Gestion", "État", ""],
      rows.slice(0, 300).map((i) => [esc(i.item_id), `<a href="${esc(i.url)}" target="_blank" rel="noopener" dir="auto">${esc(i.title)}</a>`, esc(i.theme), esc(i.lang), esc(i.level),
        esc(i.institution || ""), esc(i.last_verified || "non"), esc(i.managed_by || ""), i.active ? "active" : `retirée : ${esc(i.retired_reason || "")}`,
        `<button data-toggle="${esc(i.item_id)}" data-active="${i.active ? 1 : 0}">${i.active ? "Désactiver" : "Réactiver"}</button>`]), 99)}</div>`;
  $("#catQ").onchange = () => { sessionStorage.setItem("sie_cat_q", $("#catQ").value); catalog(); };
  $("#check").onclick = async () => {
    const r = await api("/admin/catalog/check");
    const issues = Object.entries(r.issues);
    $("#checkOut").innerHTML = `<div class="panel"><h2>Contrôle (${r.checked} ressources)</h2>${issues.length ? table(["ID", "Remarques"], issues.map(([k, v]) => [esc(k), esc(v.join(" | "))]), 9) : "Aucune remarque."}
      <p class="small muted">Dernier contrôle HTTP des liens : ${r.last_report ? esc(JSON.stringify(r.last_report.http)) : NA}. Le contrôle HTTP se lance avec <code>python scripts/validate_catalog.py --online</code>.</p></div>`;
  };
  $("#reindex").onclick = async () => { const r = await api("/admin/catalog/reindex", { method: "POST" }); alert("Index recalculé : " + r.catalog_version); };
  $("#exportCat").onclick = (e) => { e.preventDefault(); download("/admin/catalog/export.csv", "catalog_export.csv"); };
  $("#itemForm").onsubmit = async (e) => {
    e.preventDefault();
    const b = Object.fromEntries([...new FormData(e.target)].filter(([, v]) => v !== ""));
    b.duration_min = +b.duration_min || 0;
    try { const r = await api("/admin/catalog/items", { method: "PUT", body: JSON.stringify(b) }); $("#itemOut").innerHTML = `<div class="notice ok">${esc(r.result)} · version ${esc(r.catalog_version)}</div>`; }
    catch (err) { $("#itemOut").innerHTML = `<div class="notice warn">${esc(err.message)}</div>`; }
  };
  $("#csvFile").onchange = async (e) => {
    const text = await e.target.files[0].text();
    const r = await api("/admin/catalog/import", { method: "POST", body: JSON.stringify({ csv: text }) });
    $("#importOut").innerHTML = `<p>Importées : ${r.imported.length} · refusées : ${r.refused.length}</p>${r.refused.map((x) => `<div class="small">${esc(x)}</div>`).join("")}`;
  };
  document.querySelectorAll("[data-toggle]").forEach((b) => (b.onclick = async () => {
    const active = b.dataset.active !== "1";
    const reason = active ? "" : prompt("Motif de désactivation") || "désactivée par l'administrateur";
    await api(`/admin/catalog/items/${encodeURIComponent(b.dataset.toggle)}/active?active=${active}&reason=${encodeURIComponent(reason)}`, { method: "POST" });
    catalog();
  }));
}

/* ------------------------------------------------------------------ V3 : exports */
async function download(path, name) {
  const r = await fetch(path, { headers: { "X-Admin-Token": TOKEN } });
  if (!r.ok) return alert("Export impossible : " + r.status);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await r.blob());
  a.download = name; a.click();
}

async function exports() {
  const list = [["real_events", "Événements réels (consentants, pseudonymisés)"], ["simulation_events", "Événements simulés"],
    ["offline_metrics", "Résultats offline EdNet"], ["online_metrics", "Métriques online par liste (réel)"],
    ["ab_tests", "Tests A/B (réel)"], ["cohorts", "Résultats par étudiant et cohorte TN/TA (réel)"], ["latency", "Latences HTTP mesurées sur ce serveur"]];
  $("#content").innerHTML = `<div class="notice">Chaque export est séparé : jamais de mélange réel / simulé. Identifiants remplacés par un HMAC.</div>
    <div class="panel">${list.map(([k, l]) => `<p><button data-exp="${k}">Télécharger</button> ${esc(l)} <code class="small">sie_${k}.csv</code></p>`).join("")}</div>`;
  document.querySelectorAll("[data-exp]").forEach((b) => (b.onclick = () => download(`/admin/export/${b.dataset.exp}.csv`, `sie_${b.dataset.exp}.csv`)));
}

async function overview() {
  const v = M.volume, o = M.ops;
  const health = await (await fetch("/health")).json();
  const src = $("#source").value;
  const users = (await api("/admin/users")).filter((u) => u.source === src || u.source === "legacy");
  const labels = Object.keys(M.timeline), types = [...new Set(labels.flatMap((d) => Object.keys(M.timeline[d])))];
  $("#content").innerHTML = `
    <div class="notice ${M.alerts.length ? "warn" : "ok"}"><b>${M.alerts.length ? "Alertes en cours" : "Aucune alerte"}</b> (latence, dérive, ETL)${M.alerts.map((a) => `<br>${esc(a)}`).join("")}
      <br><span class="small muted">Diagnostic SASRec : réel → ${esc(health.diagnostic.real || "")} · simulation → ${esc(health.diagnostic.simulation || "")}</span></div>
    <div class="kpis">
      <div class="kpi"><div class="v">${v.users}</div><div class="l">comptes (TN ${v.users_TN} · TA ${v.users_TA}) · consentis ${v.consented}</div></div>
      <div class="kpi"><div class="v">${v.active_users}</div><div class="l">étudiants actifs · objectif ${v.target.students}</div></div>
      <div class="kpi"><div class="v">${v.interactions}</div><div class="l">interactions (TN ${v.interactions_TN} · TA ${v.interactions_TA}) · objectif ${v.target.interactions}</div></div>
      <div class="kpi"><div class="v ${o.latency_p95 > 100 ? "bad" : ""}">${f(o.latency_p95, 1)} ms</div><div class="l">latence P95 (${o.requests} listes servies)</div></div>
      <div class="kpi"><div class="v" style="font-size:1rem">${esc(health.models.real)}</div><div class="l">modèle servi aux étudiants réels</div></div>
    </div>
    <div class="panel"><h2>Activité par heure</h2>${labels.length ? '<canvas id="cTime"></canvas>' : '<div class="empty">Aucune interaction.</div>'}</div>
    <div class="panel"><h2>Interactions par type</h2>${table(["Type", "Nombre"], Object.entries(v.by_type).map(([k, n]) => [esc(k), n]))}</div>
    <div class="panel"><h2>Comptes et provenance</h2>
      <p class="small muted">Reclassez un ancien compte (« legacy ») en « real » s'il s'agit d'un vrai étudiant TN/TA, ou en « test » s'il s'agit d'un essai de l'équipe.
      Les événements du compte suivent. Identifiants masqués (minimisation).</p>
      ${table(["Pseudonyme", "Identifiant", "Cohorte", "Groupe", "Interactions", "Créé le", "Provenance"], users.slice(0, 200).map((u) => [
        `<code>${esc(u.user_id.slice(0, 8))}…</code>`, esc(u.username || "—"), esc(u.cohort), esc(u.ab_group), u.interactions, dt(u.created_at),
        `<select data-user="${esc(u.user_id)}">${["real", "simulation", "test", "legacy"].map((s) => `<option ${s === u.source ? "selected" : ""}>${s}</option>`).join("")}</select>`]), 4)}</div>`;
  chart("cTime", { type: "bar", data: { labels: labels.map((l) => l.slice(5)), datasets: types.map((t) => ({ label: t, data: labels.map((l) => M.timeline[l][t] || 0), stack: "s" })) },
    options: { animation: false, scales: { x: { stacked: true }, y: { stacked: true } } } });
  document.querySelectorAll("select[data-user]").forEach((s) => (s.onchange = async () => {
    if (!confirm(`Reclasser ce compte en « ${s.value} » ?`)) return load();
    await api(`/admin/users/${s.dataset.user}/source`, { method: "POST", body: JSON.stringify({ source: s.value }) });
    load();
  }));
}

async function offline() {
  OFF = OFF || (await api("/admin/offline"));
  const rows = OFF.rows, modelsList = [...new Set(rows.map((r) => r.model))];
  const prev = JSON.parse(sessionStorage.getItem("sie_off") || "{}");
  const sel = { split: prev.split || "test", K: prev.K || 10, metric: prev.metric || "nDCG", models: prev.models || modelsList };
  $("#content").innerHTML = `
    <div class="notice">Évaluation hors ligne sur EdNet-KT1 (10 000 cas Validation, 10 000 cas Test, découpage temporel global, items vus exclus).
      Source : notebooks 03, 04, 04b, 05 exécutés ; reproduction et contrôles de fuite : notebook 06.</div>
    <div class="panel row">
      <label class="small">Partition <select id="fSplit">${["validation", "test"].map((s) => `<option ${s === sel.split ? "selected" : ""}>${s}</option>`).join("")}</select></label>
      <label class="small">K <select id="fK">${[5, 10, 20].map((k) => `<option ${k == sel.K ? "selected" : ""}>${k}</option>`).join("")}</select></label>
      <label class="small">Métrique <select id="fMetric">${["nDCG", "HR", "MRR", "Precision", "Recall", "ILD", "Novelty", "Coverage"].map((m) => `<option ${m === sel.metric ? "selected" : ""}>${m}</option>`).join("")}</select></label>
      <div class="chips small" id="fModels">${modelsList.map((m) => `<label><input type="checkbox" value="${esc(m)}" ${sel.models.includes(m) ? "checked" : ""}>${esc(m)}</label>`).join("")}</div>
    </div>
    <div class="panel"><canvas id="cOff"></canvas></div>
    <div class="panel"><h2>Tableau complet (filtres appliqués)</h2><div id="tOff"></div></div>
    <div class="panel"><h2>Courbes d'entraînement (nDCG@10 Validation)</h2><canvas id="cHist"></canvas>
      <p class="small muted">Pointillés : ancienne version BCE à un négatif. Traits pleins : cross-entropy sur tout le catalogue.</p></div>
    <div class="panel"><h2>Reproduction depuis les checkpoints (notebook 06)</h2>${OFF.reproduction.length ? table(["Perte", "Modèle", "Annoncé", "Recalculé", "Écart", "Reproduit"],
      OFF.reproduction.map((r) => [esc(r.perte), esc(r.modèle), f(r.annoncé, 6), f(r.recalculé, 6), f(r.écart, 6), r.reproduit ? "oui" : "non"]), 2) : '<div class="empty">Notebook 06 non fourni.</div>'}</div>
    <div class="panel"><h2>Biais « bundle » (notebook 06)</h2>
      <p class="small">Dans EdNet, les questions d'un même bundle se suivent. 9,3 % des cas Test (30,1 % en Validation) ont une cible dans le même bundle que le dernier exercice :
      tous les modèles y sont presque parfaits. Une règle triviale « même bundle + popularité » atteint déjà une nDCG@10 Test proche de SASRec.
      La comparaison honnête porte donc aussi sur les transitions vers un autre bundle :</p>
      ${table(["Modèle (Test, autre bundle)", "HR@10", "nDCG@10", "MRR"], OFF.cross_bundle.map((r) => [esc(r[""] ?? r["Unnamed: 0"]), f(r.HR, 4), f(r.nDCG, 4), f(r.MRR, 4)]))}
      ${table(["Tous les cas Test", "HR@10", "nDCG@10", "MRR"], OFF.rule_bundle.map((r) => [esc(r[""] ?? r["Unnamed: 0"]), f(r.HR, 4), f(r.nDCG, 4), f(r.MRR, 4)]))}</div>
    <div class="panel"><h2>Cold-start item (Test, exercices absents de Train)</h2>${table(["Mode", "HR@10", "nDCG@10"], OFF.cold_start.map((r) => [esc(r.mode), f(r["HR@10"], 4), f(r["nDCG@10"], 4)]))}</div>`;
  const draw = () => {
    const s = { split: $("#fSplit").value, K: +$("#fK").value, metric: $("#fMetric").value, models: [...document.querySelectorAll("#fModels input:checked")].map((i) => i.value) };
    sessionStorage.setItem("sie_off", JSON.stringify(s));
    const data = rows.filter((r) => r.split === s.split && r.K === s.K && s.models.includes(r.model));
    chart("cOff", { type: "bar", data: { labels: data.map((r) => r.model), datasets: [{ label: `${s.metric}@${s.K} (${s.split})`, data: data.map((r) => r[s.metric]) }] },
      options: { animation: false, indexAxis: "y", plugins: { legend: { display: true } } } });
    $("#tOff").innerHTML = table(["Modèle", "Famille", "P", "R", "nDCG", "HR", "MRR", "ILD", "Nov.", "Cov."], data.map((r) => [esc(r.model), esc(r.family || ""),
      f(r.Precision, 4), f(r.Recall, 4), f(r.nDCG, 4), f(r.HR, 4), f(r.MRR, 4), f(r.ILD, 3), f(r.Novelty, 2), f(r.Coverage, 3)]), 2);
  };
  document.querySelectorAll("#content select, #fModels input").forEach((e) => (e.onchange = draw));
  draw();
  const series = [];
  const group = (rows, key, label, dash) => [...new Set(rows.map((r) => r[key]))].forEach((m) => {
    const g = rows.filter((r) => r[key] === m);
    series.push({ label: `${m}${label}`, data: g.map((r) => ({ x: r.epoch, y: r.val_ndcg10 })), borderDash: dash, pointRadius: 2 });
  });
  group(OFF.history_sasrec, "model", " (CE)", []);
  group(OFF.history_sasrec_bce, "model", " (BCE, ancien)", [6, 4]);
  group(OFF.history_04b, "model", " (04b)", [2, 2]);
  chart("cHist", { type: "line", data: { datasets: series }, options: { animation: false, parsing: false, scales: { x: { type: "linear", title: { display: true, text: "époque" } }, y: { title: { display: true, text: "nDCG@10 Validation" } } } } });
}

function describeRows(obj, metrics, digits = 3) {
  return Object.entries(obj).map(([g, m]) => [esc(g), ...metrics.map((k) => (m[k] ? `${f(m[k].mean, digits)} <span class="muted small">(n=${m[k].n})</span>` : "–"))]);
}

async function online() {
  const arms = M.online || {};
  $("#content").innerHTML = `
    <div class="notice">Une interaction compte pour une liste seulement si elle porte son reco_id (validé par le serveur). Pertinence graduée :
      clic 1, complétion 2, note ≥ 4 → 3, note ≤ 2 → 0. Moyenne par étudiant (n = étudiants). Recall : sur les items appréciés dans les 30 min.</div>
    <div class="panel"><h2>Qualité de classement par bras</h2>${table(["Bras", "Precision", "Recall", "nDCG", "HR", "MRR"], describeRows(arms, ["Precision", "Recall", "nDCG", "HR", "MRR"]))}</div>
    <div class="panel"><h2>Engagement (ce que font les étudiants)</h2>${table(["Groupe", "CTR", "Complétion / clic", "Temps médian (s)", "Note moyenne", "Thèmes explorés"], describeRows(M.engagement || {}, ["CTR", "completion", "dwell_median_s", "rating", "themes_explored"]))}</div>
    <div class="panel"><h2>Efficacité pédagogique (ce qu'ils réussissent)</h2>${table(["Groupe", "Score moyen aux quiz", "Taux de réussite (≥ 50 %)"], describeRows(M.efficacy || {}, ["quiz_score", "quiz_pass"]))}
      <p class="small muted">Un clic n'est pas un apprentissage : l'efficacité est mesurée par les mini-quiz, séparément de l'engagement.</p></div>
    <div class="panel"><h2>Piège du clic (ressource ouverte ≥ 3 fois)</h2>${table(["Groupe", "Paires répétées", "Dont difficulté probable (non terminée ou quiz < 50 %)", "Part"],
      Object.entries(M.click_trap || {}).map(([g, x]) => [g, x.repeated_pairs, x.suspected_difficulty, pc(x.share)]))}
      <p class="small muted">Ces répétitions ne sont pas comptées comme un intérêt supplémentaire : la pertinence d'une liste prend le maximum, pas la somme, des clics.</p></div>`;
}

async function simulation() {
  $("#content").innerHTML = `
    <div class="notice warn">Les agents synthétiques suivent des règles codées (thèmes préférés, parcours débutant → avancé, biais de position).
      Leurs données sont marquées « simulation » et n'entrent jamais dans les indicateurs des étudiants réels. Un SASRec entraîné dessus ne sert que les agents.</div>
    <div class="panel"><h2>Générer des agents</h2><form id="sim" class="row">
      <label class="small">Agents <input type="number" name="users" value="40" min="1" max="200" style="width:90px"></label>
      <label class="small">Sessions par agent <input type="number" name="sessions" value="4" min="1" max="10" style="width:90px"></label>
      <label class="small">Graine <input type="number" name="seed" value="0" style="width:90px"></label>
      <button class="primary">Lancer la simulation</button></form><div id="simOut"></div></div>
    <div class="panel"><h2>Entraîner et valider SASRec sur la simulation</h2>
      <button id="trainSim">Lancer l'ETL « simulation »</button><div id="trainOut"></div></div>
    <div class="panel small">Pour voir les indicateurs des agents, choisissez « Simulation synthétique » dans le sélecteur « Données » en haut.</div>`;
  $("#sim").onsubmit = async (e) => {
    e.preventDefault();
    const b = Object.fromEntries([...new FormData(e.target)].map(([k, v]) => [k, +v]));
    $("#simOut").innerHTML = '<p class="muted">Simulation en cours…</p>';
    try { const r = await api("/admin/simulate", { method: "POST", body: JSON.stringify(b) });
      $("#simOut").innerHTML = table(["Agents", "Listes", "Clics", "Complétions", "Quiz", "Notes", "P95 (ms)"], [[r.users, r.lists, r.clicks, r.completions, r.quizzes, r.ratings, f(r.latency_p95_ms, 1)]], 0);
    } catch (err) { $("#simOut").innerHTML = `<div class="notice warn">${esc(err.message)}</div>`; }
  };
  $("#trainSim").onclick = () => retrain("simulation", "#trainOut");
}

async function retrain(source, target) {
  $(target).innerHTML = '<p class="muted">ETL et entraînement en cours…</p>';
  try {
    const r = await api(`/admin/retrain?source=${source}`, { method: "POST" });
    const v = r.validation;
    $(target).innerHTML = `<p>Statut : <b>${esc(r.status)}</b> ${r.reason ? "· " + esc(r.reason) : ""} · jeu de données <code>${esc(r.dataset_version || "–")}</code></p>
      ${r.retrain ? `<div class="notice">${esc(r.retrain)}</div>` : ""}
      ${v ? `<p>Modèle <code>${esc(r.model_version)}</code> : <b>${r.published ? "publié" : "rejeté"}</b> ${r.rejected_because?.length ? "— " + r.rejected_because.map(esc).join(" ; ") : ""}</p>
      ${table(["Variante (test leave-last-out)", "HR@10", "nDCG@10"], ["cascade_sasrec", "semantic_only", "popularity"].map((k) => [k, f(v[k]["HR@10"], 4), f(v[k]["nDCG@10"], 4)]))}
      <p class="small muted">β choisi sur la validation : ${f(v.beta, 2)} · ${v.eval_users} étudiants évalués · perte ${f(v.loss_curve[0], 3)} → ${f(v.loss_curve.at(-1), 3)}</p>` : ""}
      ${r.error ? `<div class="notice warn">${esc(r.error)}</div>` : ""}`;
  } catch (e) { $(target).innerHTML = `<div class="notice warn">${esc(e.message)}</div>`; }
}

async function cohorts() {
  const fa = M.fairness || {}, bc = fa.by_cohort || {};
  const metrics = ["HR", "nDCG", "CTR", "completion", "quiz_score"];
  $("#content").innerHTML = `
    <div class="panel"><h2>Volume</h2>${table(["", "TN", "TA"], [["Comptes", M.volume.users_TN, M.volume.users_TA], ["Interactions", M.volume.interactions_TN, M.volume.interactions_TA]])}</div>
    <div class="panel"><h2>Résultats par cohorte (moyenne par étudiant)</h2>${table(["Indicateur", "TN", "TA"],
      metrics.map((m) => [m, ...["TN", "TA"].map((c) => (bc[c]?.[m] ? `${f(bc[c][m].mean)} <span class="muted small">(n=${bc[c][m].n})</span>` : "–"))]))}</div>
    <div class="panel"><h2>Engagement et efficacité par cohorte</h2>${table(["Cohorte", "CTR", "Complétion", "Score quiz"], ["TN", "TA"].map((c) => [c,
      f(M.engagement?.[c]?.CTR?.mean), f(M.engagement?.[c]?.completion?.mean), f(M.efficacy?.[c]?.quiz_score?.mean)]))}</div>`;
}

async function ab() {
  $("#content").innerHTML = `
    <div class="notice">A = baseline popularité + TF-IDF ; B = Cascade (SASRec si publié) + MMR. Les deux bras appliquent les mêmes préférences de langue et de niveau.
      Randomisation persistante par hachage du pseudonyme. Test t de Welch (variances inégales), IC 95 % de la différence B − A, d de Cohen (0,2 petit · 0,5 moyen · 0,8 grand).</div>
    <div class="panel">${table(["Métrique", "n A", "n B", "moy. A", "moy. B", "t", "p", "IC 95 % (B − A)", "d", "Statut"], (M.ab_test || []).map((a) => [esc(a.metric), a.n_A, a.n_B,
      f(a.mean_A), f(a.mean_B), f(a.t, 2), a.p_value == null ? "–" : `<b class="${a.p_value < 0.05 ? "" : "muted"}">${f(a.p_value, 3)}</b>`,
      a.ci95_diff ? `[${f(a.ci95_diff[0])} ; ${f(a.ci95_diff[1])}]` : "–", f(a.cohen_d, 2), esc(a.status)]))}
      <p class="small muted">Avec 20 à 30 étudiants, la puissance est faible : un p ≥ 0,05 ne prouve pas l'absence d'effet. Rapportez l'IC et le d.</p></div>`;
}

async function diversity() {
  OFF = OFF || (await api("/admin/offline"));
  const d = M.diversity || {};
  $("#content").innerHTML = `
    <div class="panel"><h2>Diversité online par bras</h2>${table(["Bras", "Listes", "ILD", "Coverage", "Novelty", "λ moyen"], Object.entries(d).map(([g, x]) => [g, x.lists, f(x.ILD), f(x.Coverage), f(x.Novelty, 2), f(x.lam_mean, 2)]))}</div>
    <div class="panel"><h2>Réglage de λ (MMR)</h2>
      <div class="row">λ = <b id="lamVal">${f(M.ops.mmr_lambda, 2)}</b><input type="range" id="lam" min="0" max="1" step="0.05" value="${M.ops.mmr_lambda}" style="width:50%"><button class="primary" id="lamApply">Appliquer</button></div>
      <p class="small muted">λ = 1 : pertinence seule ; plus λ baisse, plus la liste est diversifiée. Valeur retenue offline (EdNet) : 0,4.</p>
      <div class="row"><input id="prevUid" placeholder="pseudonyme d'un étudiant (Vue générale)" style="width:320px"><button id="prev">Comparer λ = 1 / 0,7 / 0,4</button></div><div id="prevOut"></div></div>
    <div class="panel"><h2>Compromis pertinence / diversité offline (Validation EdNet)</h2><canvas id="cLam"></canvas></div>`;
  $("#lam").oninput = (e) => ($("#lamVal").textContent = (+e.target.value).toFixed(2));
  $("#lamApply").onclick = async () => { await api("/admin/lambda?value=" + $("#lam").value, { method: "POST" }); load(); };
  $("#prev").onclick = async () => {
    const u = $("#prevUid").value.trim(), cols = [];
    for (const l of [1, 0.7, 0.4]) { try { cols.push([l, await api(`/admin/preview/${encodeURIComponent(u)}?lam=${l}`)]); } catch (e) { return ($("#prevOut").innerHTML = `<div class="notice warn">${esc(e.message)}</div>`); } }
    $("#prevOut").innerHTML = `<div class="grid">${cols.map(([l, recs]) => `<div class="card"><b>λ = ${l}</b><ol class="small">${recs.map((r) => `<li dir="auto">${esc(r.title)}</li>`).join("")}</ol></div>`).join("")}</div>`;
  };
  const lt = OFF.lambda_tuning;
  chart("cLam", { type: "line", data: { labels: lt.map((r) => r.lam), datasets: [{ label: "nDCG@10", data: lt.map((r) => r.nDCG), yAxisID: "y" }, { label: "ILD@10", data: lt.map((r) => r.ILD), yAxisID: "y1" }] },
    options: { animation: false, scales: { x: { reverse: false, title: { display: true, text: "λ" } }, y: { position: "left" }, y1: { position: "right", grid: { drawOnChartArea: false } } } } });
}

async function fairness() {
  const fa = M.fairness || {};
  const lang = Object.entries(fa.exposure_lang || {}), theme = Object.entries(fa.exposure_theme || {});
  $("#content").innerHTML = `
    <div class="panel"><h2>Écarts entre cohortes (TN − TA)</h2>${table(["Indicateur", "Écart"], Object.entries(fa.gaps || {}).map(([k, v]) => [esc(k.replaceAll("_", " ")), v == null ? "échantillon insuffisant" : f(v)]))}
      <p class="small muted">Parité statistique : écart de HR sur tous les étudiants. Égalité des chances : écart de HR parmi les étudiants engagés (au moins un clic).
      Calculé seulement avec au moins 5 étudiants par cohorte.</p></div>
    <div class="panel"><h2>Exposition par langue (part des recommandations vs part du catalogue)</h2>${table(["Langue", "Catalogue", "Exposition", "Ratio"], lang.map(([k, x]) => [k.toUpperCase(), pc(x.catalog), pc(x.exposure), f(x.ratio, 2)]))}</div>
    <div class="panel"><h2>Exposition par thème</h2><canvas id="cTheme"></canvas></div>`;
  chart("cTheme", { type: "bar", data: { labels: theme.map(([k]) => k), datasets: [{ label: "catalogue", data: theme.map(([, x]) => x.catalog) }, { label: "exposition", data: theme.map(([, x]) => x.exposure) }] },
    options: { animation: false, indexAxis: "y" } });
}

function latencyPanel(o) {
  const h = o.http_latency || {}, b = o.service_breakdown || {};
  const routes = Object.keys(h).filter((r) => !r.startsWith("_"));
  const q = (x) => (x && x.n ? [x.n, f(x.mean, 1), f(x.p50, 1), f(x.p95, 1), f(x.p99, 1)] : [0, NA, NA, NA, NA]);
  const rows = [];
  routes.forEach((r) => {
    rows.push([`<code>${esc(r)}</code>`, ...q(h[r].all)]);
    if (h[r].uncached) { rows.push(["&nbsp;&nbsp;sans cache", ...q(h[r].uncached)]); rows.push(["&nbsp;&nbsp;en cache", ...q(h[r].cached)]); }
  });
  const br = ["uncached", "cached"].flatMap((k) => (b[k] ? ["service_ms", "inference_ms", "db_ms"].map((m) => [`${k === "cached" ? "en cache" : "sans cache"} · ${m.replace("_ms", "")}`, ...q(b[k][m])]) : []));
  return `<div class="panel"><h2>Latence HTTP complète (middleware serveur)</h2>
    <p class="small muted">Mesurée sur l'environnement « ${esc(h._environment || "?")} » depuis le ${dt(h._since)} (fenêtre de ${h._window || "?"} requêtes par route).
      N'inclut ni le réseau du navigateur ni le réveil d'un service Render en veille. Une mesure locale n'est pas une mesure Render. Objectif : P95 &lt; 100 ms.</p>
    ${table(["Route", "n", "moyenne", "P50", "P95", "P99"], rows, 1)}</div>
    <div class="panel"><h2>Décomposition du service /recommend (journal persistant)</h2>
    ${table(["Partie", "n", "moyenne", "P50", "P95", "P99"], br, 1)}
    <p class="small muted">inference = moteur de recommandation seul ; db = lectures et écritures en base ; service = traitement métier complet.</p></div>`;
}

async function monitoring() {
  const o = M.ops, d = M.drift;
  $("#content").innerHTML = `
    <div class="kpis">
      <div class="kpi"><div class="v">${f(o.latency_p50, 1)} ms</div><div class="l">latence P50</div></div>
      <div class="kpi"><div class="v">${f(o.latency_p95, 1)} ms</div><div class="l">latence P95 (seuil ${o.threshold_ms} ms)</div></div>
      <div class="kpi"><div class="v">${f(o.latency_p95_uncached, 1)} ms</div><div class="l">P95 sans cache</div></div>
      <div class="kpi"><div class="v">${pc(o.cache_hit_rate)}</div><div class="l">taux de cache</div></div>
      <div class="kpi"><div class="v">${pc(o.http?.error_rate_5xx)}</div><div class="l">erreurs HTTP 5xx (${o.http?.["5xx"] ?? 0}/${o.http?.total ?? 0} requêtes depuis le ${dt(o.http?.since)})</div></div>
    </div>
    ${latencyPanel(o)}
    <div class="panel"><h2>Dérive depuis le dernier ETL</h2>${table(["Indicateur", "Valeur"], [
      ["Data drift : temps de lecture (PSI)", d.data_drift_dwell_PSI == null ? "pas assez de données (≥ 30 par période)" : f(d.data_drift_dwell_PSI)],
      ["Feature drift : thèmes consultés (PSI)", d.feature_drift_theme_PSI == null ? "pas assez de données" : f(d.feature_drift_theme_PSI)],
      ["Concept drift : Δ HR@K", d.concept_drift_HR_delta == null ? "pas assez de données" : f(d.concept_drift_HR_delta)],
      ["Période de référence jusqu'au", dt(d.reference_cut)]])}
      <p class="small muted">PSI &lt; 0,1 stable · 0,1–0,25 modérée · &gt; 0,25 alerte. Une baisse de HR de plus de 0,1 déclenche aussi une alerte.</p></div>
    <div class="panel"><h2>Alertes</h2>${M.alerts.length ? M.alerts.map((a) => `<div class="notice warn">${esc(a)}</div>`).join("") : "Aucune."}</div>`;
}

async function etl() {
  const e = await api("/admin/etl");
  $("#content").innerHTML = `
    <div class="panel"><h2>Lancer un cycle</h2>
      <p class="small muted">Automatique toutes les ${Math.round(e.every_s / 60)} min (${e.enabled ? "activé" : "désactivé"}), échéance calculée depuis la base.
      Seuils : ${e.thresholds.min_positives} interactions positives, ${e.thresholds.min_sequences} séquences, ${e.thresholds.min_eval_users} étudiants évaluables (≥ 4 positives).</p>
      ${e.inprocess_retrain ? "" : `<div class="notice">Réentraînement désactivé dans le service web (limite mémoire de l'hébergement). Lancer <code>python scripts/retrain_offline.py --source real</code> contre la même base, puis recharger le modèle publié.</div>`}
      <div class="row"><button class="primary" id="runReal">ETL étudiants réels</button><button id="runSim">ETL simulation</button><button id="reloadModels">Recharger les modèles publiés</button></div><div id="runOut"></div></div>
    <div class="panel"><h2>Historique des cycles</h2>${table(["#", "Début", "Provenance", "Déclencheur", "Statut", "Événements", "Jeu de données", "Modèle servi", "Détail"],
      e.runs.map((r) => [r.id, dt(r.started), esc(r.source), esc(r.trigger), esc(r.status), r.n_events ?? "–", `<code class="small">${esc(r.dataset_version || "–")}</code>`, esc(r.model_version || ""),
        esc(r.details.retrain || (r.details.published === true ? "publié" : r.details.published === false ? "rejeté : " + (r.details.rejected_because || []).join(" ; ") : r.details.error || ""))]), 99)}</div>
    <div class="panel"><h2>Versions du jeu de données (pseudonymisées)</h2>${table(["Version", "Créée", "Provenance", "Lignes", "Étudiants", "SHA-256", "Contrôle qualité"],
      e.datasets.map((d) => [`<code class="small">${esc(d.version)}</code>`, dt(d.created_at), esc(d.source), d.n_rows, d.n_users, `<code class="small">${esc((d.sha256 || "").slice(0, 12))}</code>`,
        esc(Object.entries(d.quality).filter(([k, v]) => v && !k.startsWith("rows")).map(([k, v]) => `${k} ${v}`).join(", ") || "OK")]), 3)}</div>`;
  $("#runReal").onclick = () => retrain("real", "#runOut");
  $("#runSim").onclick = () => retrain("simulation", "#runOut");
  $("#reloadModels").onclick = async () => {
    try {
      const r = await api("/admin/models/reload", { method: "POST" });
      $("#runOut").innerHTML = `<p>Modèles servis : réel <code>${esc(r.serving.real)}</code> · simulation <code>${esc(r.serving.simulation)}</code></p>`;
    } catch (err) { $("#runOut").innerHTML = `<div class="notice warn">${esc(err.message)}</div>`; }
  };
}

async function models() {
  const m = await api("/admin/models"), health = await (await fetch("/health")).json();
  $("#content").innerHTML = `
    <div class="kpis">${Object.entries(m.serving).map(([s, v]) => `<div class="kpi"><div class="v" style="font-size:1rem">${esc(v)}</div><div class="l">servi pour « ${s} » · ${esc(health.diagnostic[s] || "")}</div></div>`).join("")}</div>
    <div class="panel"><div class="row"><h2>Registre des modèles</h2><span class="spacer"></span>
      <button id="offReal" class="danger">Servir « semantic-only » aux réels</button><button id="offSim">… et à la simulation</button></div>
      ${table(["#", "Version", "Provenance", "Statut", "Créé", "HR@10 cascade / sém.", "nDCG@10 cascade / sém.", "β", "Étudiants éval.", "Note", ""],
        m.registry.map((r) => { const v = r.metrics || {}; const c = v.cascade_sasrec || {}, s = v.semantic_only || {};
          return [r.id, `<code class="small">${esc(r.version)}</code>`, esc(r.source), `<b>${esc(r.status)}</b>`, dt(r.created_at), `${f(c["HR@10"])} / ${f(s["HR@10"])}`,
            `${f(c["nDCG@10"])} / ${f(s["nDCG@10"])}`, f(v.beta, 2), v.eval_users ?? "–", esc(r.notes || ""),
            ["archived", "candidate"].includes(r.status) ? `<button data-activate="${r.id}">Publier (rollback)</button>` : ""]; }), 99)}
      <p class="small muted">Un modèle « rejected » n'a pas passé la validation et ne peut pas être publié. La publication est atomique : l'ancien modèle passe en « archived ».</p></div>`;
  document.querySelectorAll("[data-activate]").forEach((b) => (b.onclick = async () => {
    if (!confirm("Publier ce modèle à la place du modèle actuel ?")) return;
    await api(`/admin/models/${b.dataset.activate}/activate`, { method: "POST" }); models();
  }));
  $("#offReal").onclick = async () => { await api("/admin/models/deactivate?source=real", { method: "POST" }); models(); };
  $("#offSim").onclick = async () => { await api("/admin/models/deactivate?source=simulation", { method: "POST" }); models(); };
}

/* ------------------------------------------------------------------ démarrage */
function start() {
  $("#login").classList.add("hidden");
  $("#dash").classList.remove("hidden");
  load();
  clearInterval(timer);
  timer = setInterval(() => { if (!document.hidden && $("#auto").checked && ["overview", "online", "monitoring", "ab", "cohorts", "fairness"].includes(TAB)) load(); }, 15000);
}
document.addEventListener("DOMContentLoaded", () => {
  document.documentElement.dataset.theme = localStorage.getItem("sie_theme") || "light";
  $("#themeBtn").onclick = () => { const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = t; localStorage.setItem("sie_theme", t); };
  $("#tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) { TAB = b.dataset.tab; render(); } };
  $("#groups").onclick = (e) => { const b = e.target.closest("button"); if (b) { TAB = GROUPS.find((g) => g.id === b.dataset.group).tabs[0][0]; render(); } };
  $("#source").onchange = load;
  $("#kfilter").onchange = load;
  $("#refresh").onclick = load;
  if (TOKEN) api("/admin/check").then(start).catch(() => {}); else showLogin();
});
