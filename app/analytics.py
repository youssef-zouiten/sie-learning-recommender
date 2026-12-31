"""Indicateurs du tableau de bord administrateur, calculés pour UNE provenance à la fois
(real, simulation, test ou legacy) : les agents simulés ne sont jamais mélangés aux étudiants.

Choix méthodologiques
- Attribution : une interaction compte pour une liste seulement si elle porte le reco_id de cette
  liste (validé côté serveur). Aucune attribution rétroactive d'interactions antérieures.
- Pertinence graduée par (liste, ressource) : clic = 1, complétion = 2, note >= 4 = 3 ;
  une note <= 2 annule la pertinence (feedback explicite négatif), une note de 3 vaut 1.
- Unité statistique de l'A/B test : l'étudiant (moyenne de ses listes), pas la requête.
- Engagement (clics, complétions, temps) et efficacité pédagogique (score aux mini-quiz) sont
  rapportés séparément : un clic n'est pas un apprentissage.
- Échantillons trop petits : les tests ne sont pas calculés et le motif est affiché.
- Rappel en ligne (problème 2 corrigé) : pour une liste L servie à l'instant t, l'ensemble pertinent
  R(L) = ressources attribuées à L avec un gain > 0 ∪ ressources appréciées (règles de feedback_rules)
  par l'étudiant entre t et t + 30 min, quelle que soit l'origine. Rappel = succès attribués à L / |R(L)|
  (même numérateur que la précision). Les succès de L étant inclus dans R(L), le rappel est dans [0, 1]. Les doublons de L
  sont ignorés ; une même interaction peut être pertinente pour plusieurs listes servies dans la
  fenêtre (chaque liste a son propre R), mais elle n'est comptée qu'une fois par liste.
  L'ancienne version divisait les succès d'une liste par les seules interactions de la fenêtre :
  un clic sur la liste après 30 min ou une note de 3 donnaient un rappel > 1 (ex. 2,0).
- Seuls les étudiants consentants sont lus (un retrait du consentement les sort des indicateurs).
"""
from __future__ import annotations

import json
import math
import time

import numpy as np
import pandas as pd
from scipy import stats
from sqlalchemy import select

from . import feedback_rules
from .db import engine, etl_runs, events, items, reco_logs, users

MIN_N_TEST = 5          # étudiants minimum par groupe pour un test statistique
MIN_N_PSI = 30          # observations minimum par période pour un PSI
RECALL_WINDOW_S = 1800  # fenêtre de 30 min pour le rappel online


def _read(query) -> pd.DataFrame:
    with engine.connect() as c:
        return pd.read_sql(query, c)


def load(source: str, k: int | None = None):
    consenting = select(users.c.user_id).where(users.c.consent_at.is_not(None))
    ev = _read(select(events).where(events.c.source == source, events.c.user_id.in_(consenting)))
    logs = _read(select(reco_logs).where(reco_logs.c.source == source, reco_logs.c.user_id.in_(consenting)))
    if k:                                    # filtre Top-K : seulement les listes servies avec ce K
        logs = logs[logs.k == k]
        ev = ev[ev.reco_id.isna() | ev.reco_id.isin(logs.reco_id)]
    us = _read(select(users.c.user_id, users.c.cohort, users.c.ab_group, users.c.consent_at, users.c.created_at)
               .where(users.c.source == source, users.c.consent_at.is_not(None)))
    # V3.3 : seules les colonnes utilisées (relire les quiz des 160 ressources ralentissait tout le serveur)
    it = _read(select(items.c.item_id, items.c.theme, items.c.lang).where(items.c.active == 1))
    ev = ev.merge(us[["user_id", "cohort"]], on="user_id", how="left")
    ev = ev.merge(it[["item_id", "theme"]], on="item_id", how="left")
    logs = logs.merge(us[["user_id", "cohort"]], on="user_id", how="left")
    return ev, logs, us, it


# ------------------------------------------------------------------ pertinence et classement
def graded_relevance(ev: pd.DataFrame) -> dict:
    """{(reco_id, item_id): gain} à partir des seules interactions attribuées à une liste."""
    att = ev[ev.reco_id.notna() & ev.type.isin(["click", "complete", "rating"])].sort_values("ts")
    gains: dict = {}
    last_rating: dict = {}
    for r in att.itertuples():
        key = (r.reco_id, r.item_id)
        if r.type == "click":
            gains[key] = max(gains.get(key, 0), 1)
        elif r.type == "complete":
            gains[key] = max(gains.get(key, 0), 2)
        else:
            last_rating[key] = r.value
            gains[key] = max(gains.get(key, 0), 3 if r.value >= 4 else 1)
    for key, v in last_rating.items():
        if v <= 2:
            gains[key] = 0
    return gains


def window_positives(ev: pd.DataFrame) -> dict[str, list[tuple[float, str]]]:
    """{étudiant: [(date, ressource appréciée)]}, ressources rejetées (dernière note <= 2) exclues."""
    out = {}
    cols = ["ts", "user_id", "item_id", "type", "value"]
    useful = ev[ev.type.isin(["click", "complete", "rating"])].sort_values("ts", kind="stable")
    for u, g in useful.groupby("user_id"):
        recs = g[cols].to_dict("records")
        rejected = feedback_rules.rejected_items(recs)
        out[u] = [(e["ts"], e["item_id"]) for e in recs if feedback_rules.is_positive(e) and e["item_id"] not in rejected]
    return out


def list_metrics(recs: list[str], gains: dict, relevant: set) -> dict:
    """Métriques d'UNE liste. `gains` : gain gradué par ressource attribuée ; `relevant` : R(L)."""
    recs = list(dict.fromkeys(recs))                 # une ressource en double ne compte qu'une fois
    k = len(recs) or 1
    g = [gains.get(i, 0) for i in recs]
    hits = [x > 0 for x in g]
    relevant = relevant | {i for i in recs if gains.get(i, 0) > 0}
    dcg = sum((2 ** x - 1) / math.log2(p + 2) for p, x in enumerate(g))
    idcg = sum((2 ** x - 1) / math.log2(p + 2) for p, x in enumerate(sorted(g, reverse=True)))
    first = next((p for p, h in enumerate(hits) if h), None)
    recall = sum(hits) / len(relevant) if relevant else np.nan      # succès attribués ⊆ R(L)
    assert np.isnan(recall) or 0 <= recall <= 1, "rappel hors de [0, 1]"
    return dict(Precision=sum(hits) / k, Recall=recall, nDCG=dcg / idcg if idcg else 0.0, HR=float(any(hits)),
                MRR=1 / (first + 1) if first is not None else 0.0)


def ranking_per_list(logs: pd.DataFrame, ev: pd.DataFrame) -> pd.DataFrame:
    gains = graded_relevance(ev)
    by_list: dict = {}
    for (rid, iid), gain in gains.items():
        by_list.setdefault(rid, {})[iid] = gain
    positives = window_positives(ev)
    rows = []
    for l in logs.itertuples():
        window = {i for t, i in positives.get(l.user_id, []) if l.ts <= t <= l.ts + RECALL_WINDOW_S}
        m = list_metrics(json.loads(l.items), by_list.get(l.reco_id, {}), window)
        rows.append(dict(reco_id=l.reco_id, user_id=l.user_id, ab_group=l.ab_group, cohort=l.cohort, ts=l.ts, **m))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ engagement et efficacité
def per_user_outcomes(ev: pd.DataFrame, rank: pd.DataFrame, us: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par étudiant : classement moyen, engagement et efficacité pédagogique."""
    att = ev[ev.reco_id.notna()]
    expo = att[att.type == "exposure"].groupby("user_id").size()
    clicks = att[att.type == "click"].drop_duplicates(["reco_id", "item_id"]).groupby("user_id").size()
    comp = att[att.type == "complete"].drop_duplicates(["reco_id", "item_id"]).groupby("user_id").size()
    quiz = ev[ev.type == "quiz"].groupby("user_id").value
    rating = ev[ev.type == "rating"].groupby("user_id").value.mean()
    dwell = ev[ev.type == "dwell"].groupby("user_id").value.median()
    df = us.set_index("user_id")[["cohort", "ab_group"]].copy()
    if len(rank):
        df = df.join(rank.groupby("user_id")[["Precision", "Recall", "nDCG", "HR", "MRR"]].mean())
    df["CTR"] = clicks.reindex(df.index).fillna(0) / expo.reindex(df.index)
    df["completion"] = comp.reindex(df.index).fillna(0) / clicks.reindex(df.index).replace(0, np.nan)
    df["quiz_score"] = quiz.mean().reindex(df.index)
    df["quiz_pass"] = quiz.apply(lambda s: (s >= 0.5).mean()).reindex(df.index) if len(quiz.size()) else np.nan
    df["rating"] = rating.reindex(df.index)
    df["dwell_median_s"] = dwell.reindex(df.index)
    if "theme" in ev:
        opened = ev[ev.type.isin(["click", "complete"])]
        df["themes_explored"] = opened.groupby("user_id").theme.nunique().reindex(df.index)
    return df.reset_index()


def click_trap(ev: pd.DataFrame) -> dict:
    """Piège du clic (Chapitre 1) : une ressource ouverte 3 fois ou plus sans être terminée, ou avec un
    quiz < 50 %, signale plutôt une difficulté qu'un intérêt. On compte ces paires (étudiant, ressource)."""
    clicks = ev[ev.type == "click"].groupby(["user_id", "item_id"]).size()
    repeated = set(clicks[clicks >= 3].index)
    done = set(zip(ev[ev.type == "complete"].user_id, ev[ev.type == "complete"].item_id))
    low = ev[(ev.type == "quiz") & (ev.value < 0.5)]
    low_quiz = set(zip(low.user_id, low.item_id))
    suspect = [p for p in repeated if p not in done or p in low_quiz]
    return dict(repeated_pairs=len(repeated), suspected_difficulty=len(suspect),
                share=(len(suspect) / len(repeated)) if repeated else None)


def quantiles(x: pd.Series) -> dict:
    x = x.dropna()
    if not len(x):
        return dict(n=0)
    return dict(n=int(len(x)), mean=float(x.mean()), p50=float(x.quantile(.5)), p95=float(x.quantile(.95)),
                p99=float(x.quantile(.99)))


def latency_breakdown(logs: pd.DataFrame) -> dict:
    """Latence de service enregistrée dans reco_logs (persistante, survit aux redémarrages),
    séparée entre réponses en cache et calculées, avec temps d'inférence et temps base de données."""
    if not len(logs):
        return {}
    out = {}
    for label, d in (("cached", logs[logs.cached == 1]), ("uncached", logs[logs.cached == 0])):
        out[label] = dict(service_ms=quantiles(d.latency_ms))
        if "inference_ms" in d:
            out[label]["inference_ms"] = quantiles(d.inference_ms)
        if "db_ms" in d:
            out[label]["db_ms"] = quantiles(d.db_ms)
    return out


def describe(series: pd.Series) -> dict:
    s = series.dropna()
    return dict(n=int(len(s)), mean=float(s.mean()) if len(s) else None)


# ------------------------------------------------------------------ tests statistiques
def welch(a: pd.Series, b: pd.Series, metric: str) -> dict:
    a, b = a.dropna(), b.dropna()
    out = dict(metric=metric, n_A=int(len(a)), n_B=int(len(b)),
               mean_A=float(a.mean()) if len(a) else None, mean_B=float(b.mean()) if len(b) else None,
               t=None, p_value=None, cohen_d=None, ci95_diff=None, status="ok")
    if len(a) < MIN_N_TEST or len(b) < MIN_N_TEST:
        out["status"] = f"échantillon insuffisant (minimum {MIN_N_TEST} étudiants par groupe)"
        return out
    if a.var() == 0 and b.var() == 0:
        out["status"] = "variance nulle dans les deux groupes : test non défini"
        return out
    t, p = stats.ttest_ind(b, a, equal_var=False)
    va, vb = a.var() / len(a), b.var() / len(b)
    dof = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    half = stats.t.ppf(0.975, dof) * math.sqrt(va + vb)
    diff = b.mean() - a.mean()
    sp = math.sqrt(((len(a) - 1) * a.var() + (len(b) - 1) * b.var()) / (len(a) + len(b) - 2))
    out.update(t=float(t), p_value=float(p), cohen_d=float(diff / sp) if sp > 0 else None,
               ci95_diff=[float(diff - half), float(diff + half)])
    return out


def psi(ref, cur, bins) -> float | None:
    """Population Stability Index : < 0,1 stable ; 0,1–0,25 modérée ; > 0,25 forte."""
    if len(ref) < MIN_N_PSI or len(cur) < MIN_N_PSI:
        return None
    r = np.histogram(ref, bins)[0] + 0.5
    c = np.histogram(cur, bins)[0] + 0.5
    r, c = r / r.sum(), c / c.sum()
    return float(((c - r) * np.log(c / r)).sum())


# ------------------------------------------------------------------ diversité et équité
def diversity(logs: pd.DataFrame, engine_obj, source_pop: np.ndarray, n_items: int) -> dict:
    idx = engine_obj.index
    p = (source_pop + 1) / (source_pop + 1).sum()
    out = {}
    for arm, d in logs.groupby("ab_group"):
        ild, nov, cov = [], [], set()
        for s in d["items"]:
            pos = [idx.pos[i] for i in json.loads(s) if i in idx.pos]
            cov.update(pos)
            if len(pos) > 1:
                S = idx.sim[np.ix_(pos, pos)]
                ild.append(float((1 - S)[np.triu_indices(len(pos), 1)].mean()))
            nov += [-math.log2(p[j]) for j in pos]
        out[arm] = dict(lists=int(len(d)), ILD=float(np.mean(ild)) if ild else None,
                        Coverage=len(cov) / max(n_items, 1), Novelty=float(np.mean(nov)) if nov else None,
                        lam_mean=float(d.lam.mean()))
    return out


def fairness(outcomes: pd.DataFrame, ev: pd.DataFrame, it: pd.DataFrame) -> dict:
    res = {"by_cohort": {}, "gaps": {}, "exposure_lang": {}, "exposure_theme": {}}
    for c in ("TN", "TA"):
        d = outcomes[outcomes.cohort == c]
        res["by_cohort"][c] = {m: describe(d[m]) for m in ("HR", "nDCG", "CTR", "completion", "quiz_score")
                               if m in d}
    engaged = outcomes[outcomes.CTR > 0] if "CTR" in outcomes else outcomes.iloc[0:0]
    gaps = {"parite_statistique_HR": (outcomes, "HR"), "egalite_des_chances_HR_engages": (engaged, "HR"),
            "CTR": (outcomes, "CTR"), "score_quiz": (outcomes, "quiz_score")}
    for name, (d, m) in gaps.items():
        if m not in d:
            continue
        tn, ta = d[d.cohort == "TN"][m].dropna(), d[d.cohort == "TA"][m].dropna()
        ok = len(tn) >= MIN_N_TEST and len(ta) >= MIN_N_TEST
        res["gaps"][f"{name}_TN_moins_TA"] = float(tn.mean() - ta.mean()) if ok else None
    # parité statistique / égalité des chances : écart de HR entre cohortes, sur tous puis sur les engagés
    expo = ev[ev.type == "exposure"].merge(it[["item_id", "lang"]], on="item_id", how="left")
    for col, key in (("lang", "exposure_lang"), ("theme", "exposure_theme")):
        for v in sorted(it[col].dropna().unique()):
            share_cat = float((it[col] == v).mean())
            share_exp = float((expo[col] == v).mean()) if len(expo) else None
            res[key][v] = dict(catalog=share_cat, exposure=share_exp,
                               ratio=(share_exp / share_cat) if share_exp is not None and share_cat else None)
    return res


# ------------------------------------------------------------------ tableau de bord
def dashboard(engine_obj, lam: float, source: str = "real", k: int | None = None) -> dict:
    t0 = time.time()
    now = time.time()
    ev, logs, us, it = load(source, k)
    inter = ev[ev.type != "exposure"]
    rank = ranking_per_list(logs, ev) if len(logs) else pd.DataFrame()
    outcomes = per_user_outcomes(ev, rank, us) if len(us) else pd.DataFrame()

    volume = dict(source=source, users=int(len(us)), consented=int(us.consent_at.notna().sum()),
                  users_TN=int((us.cohort == "TN").sum()), users_TA=int((us.cohort == "TA").sum()),
                  active_users=int(inter.user_id.nunique()), interactions=int(len(inter)),
                  interactions_TN=int((inter.cohort == "TN").sum()), interactions_TA=int((inter.cohort == "TA").sum()),
                  by_type={k: int(v) for k, v in inter.type.value_counts().items()},
                  exposures=int((ev.type == "exposure").sum()), lists=int(len(logs)),
                  last_hour=int((inter.ts > now - 3600).sum()),
                  target=dict(students="20–30", interactions="150–250"))
    timeline = {}
    if len(inter):
        tl = inter.assign(day=pd.to_datetime(inter.ts, unit="s").dt.strftime("%Y-%m-%d %Hh")).groupby(["day", "type"]).size()
        timeline = {d: g.droplevel(0).to_dict() for d, g in tl.groupby(level=0)}
        timeline = dict(list(timeline.items())[-72:])

    online = {}
    if len(outcomes):
        for arm, d in outcomes.groupby("ab_group"):
            online[arm] = {m: describe(d[m]) for m in ("Precision", "Recall", "nDCG", "HR", "MRR") if m in d}
    engagement = {}
    efficacy = {}
    if len(outcomes):
        for key, d in list(outcomes.groupby("ab_group")) + list(outcomes.groupby("cohort")) + [("all", outcomes)]:
            engagement[key] = {m: describe(d[m]) for m in ("CTR", "completion", "dwell_median_s", "rating",
                                                            "themes_explored") if m in d}
            efficacy[key] = {m: describe(d[m]) for m in ("quiz_score", "quiz_pass")}

    ab = []
    if len(outcomes):
        A, B = outcomes[outcomes.ab_group == "A"], outcomes[outcomes.ab_group == "B"]
        for m in ("nDCG", "HR", "CTR", "completion", "quiz_score", "rating"):
            if m in outcomes:
                ab.append(welch(A[m], B[m], m))

    lat = logs.latency_ms.dropna() if len(logs) else pd.Series(dtype=float)
    unc = logs[logs.cached == 0].latency_ms.dropna() if len(logs) else pd.Series(dtype=float)
    with engine.connect() as c:
        last = c.execute(select(etl_runs).where(etl_runs.c.source == source)
                         .order_by(etl_runs.c.started.desc())).mappings().first()
    last = dict(last) if last else None
    ops = dict(requests=int(len(logs)), latency_p50=float(lat.quantile(.5)) if len(lat) else None,
               latency_p95=float(lat.quantile(.95)) if len(lat) else None,
               latency_p95_uncached=float(unc.quantile(.95)) if len(unc) else None,
               cache_hit_rate=float(logs.cached.mean()) if len(logs) else None, threshold_ms=100,
               mmr_lambda=lam, model_real=engine_obj.version("real"),
               model_simulation=engine_obj.version("simulation"),
               catalog_version=engine_obj.catalog_version,
               last_etl={k: v for k, v in last.items() if k != "details"} if last else None)

    drift, alerts = {}, []
    cut = (last or {}).get("finished") or (inter.ts.median() if len(inter) else now)
    ref, cur = inter[inter.ts <= cut], inter[inter.ts > cut]
    drift["data_drift_dwell_PSI"] = psi(np.log1p(ref[ref.type == "dwell"].value.clip(lower=0)),
                                        np.log1p(cur[cur.type == "dwell"].value.clip(lower=0)), np.linspace(0, 10, 11))
    themes = {t: j for j, t in enumerate(sorted(it.theme.dropna().unique()))}
    th = inter
    drift["feature_drift_theme_PSI"] = psi(th[th.ts <= cut].theme.map(themes).dropna(),
                                           th[th.ts > cut].theme.map(themes).dropna(), np.arange(len(themes) + 1) - .5)
    drift["concept_drift_HR_delta"] = None
    if len(rank):
        a, b = rank[rank.ts <= cut].HR, rank[rank.ts > cut].HR
        if len(a) >= MIN_N_PSI and len(b) >= MIN_N_PSI:
            drift["concept_drift_HR_delta"] = float(b.mean() - a.mean())
    drift["reference_cut"] = cut
    for k, v in drift.items():
        if k.endswith("PSI") and v is not None and v > 0.25:
            alerts.append(f"Dérive détectée : {k} = {v:.3f}")
        if k.endswith("delta") and v is not None and v < -0.1:
            alerts.append(f"Baisse de performance : {k} = {v:.3f}")
    from .main import HTTP_STATS
    from .monitoring import LATENCY
    ops["http"] = dict(HTTP_STATS, error_rate_5xx=(HTTP_STATS["5xx"] / HTTP_STATS["total"]) if HTTP_STATS["total"] else None)
    ops["service_breakdown"] = latency_breakdown(logs)
    ops["http_latency"] = LATENCY.summary()
    p95 = (ops["http_latency"].get("/recommend/{user_id}") or {}).get("all", {}).get("p95")
    if p95 is not None and p95 > 100:
        alerts.append(f"Latence HTTP P95 de /recommend {p95:.0f} ms > 100 ms (mesurée sur ce serveur)")
    if last and last["status"] == "failed":
        alerts.append("Le dernier ETL a échoué (voir l'onglet Pipeline ETL)")

    return dict(generated_in_ms=round(1000 * (time.time() - t0), 1), source=source, k_filter=k, volume=volume,
                timeline=timeline, online=online, engagement=engagement, efficacy=efficacy, ab_test=ab,
                diversity=diversity(logs, engine_obj, engine_obj.popularity("simulation" if source == "simulation" else "real"),
                                    len(it)) if len(logs) else {},
                fairness=fairness(outcomes, ev, it) if len(outcomes) else {},
                click_trap={c: click_trap(inter[inter.cohort == c]) for c in ("TN", "TA")} | {"all": click_trap(inter)},
                ops=ops, drift=drift, alerts=alerts,
                notes=dict(min_n_test=MIN_N_TEST, min_n_psi=MIN_N_PSI, recall_window_s=RECALL_WINDOW_S))
