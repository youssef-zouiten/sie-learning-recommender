"""Routes de l'administrateur. Toutes exigent l'en-tête X-Admin-Token (jamais un paramètre d'URL)."""
from __future__ import annotations

import json
import math
import os

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update

from . import analytics, config, registry, services, simulation
from .db import dataset_versions, engine, etl_runs, events, users
from .etl import run_etl
from .recommender import ENGINE
from .security import require_admin

router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])


def _clean(o):
    """Remplace NaN / infini (invalides en JSON) par null, récursivement ; convertit les types numpy."""
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.generic):
        o = o.item()
    if isinstance(o, float) and not math.isfinite(o):
        return None
    return o


def _reload():
    from .main import reload_engine
    reload_engine()


@router.get("/check")
def check():
    return {"ok": True}


@router.get("/metrics")
def metrics(source: str = Query("real", pattern="^(real|simulation|test|legacy)$"),
            k: int | None = Query(None, ge=1, le=30)):
    lam = services.get_setting("mmr_lambda", config.DEFAULT_LAMBDA)
    return _clean(analytics.dashboard(ENGINE, lam, source, k))


@router.get("/offline")
def offline():
    """Résultats offline EdNet-KT1 (notebooks 03, 04, 04b, 05, 06) : tableau complet + courbes + provenance.
    Ces fichiers sont copiés depuis les archives de résultats ; la page les filtre côté navigateur."""
    folder = os.path.join(os.path.dirname(config.OFFLINE_CSV), "offline")

    def csv(name):
        path = os.path.join(folder, name)
        return pd.read_csv(path).to_dict("records") if os.path.exists(path) else []

    prov_path = os.path.join(folder, "provenance.json")
    prov = json.load(open(prov_path, encoding="utf-8")) if os.path.exists(prov_path) else {}
    rows = pd.read_csv(config.OFFLINE_CSV).to_dict("records") if os.path.exists(config.OFFLINE_CSV) else []
    return _clean(dict(rows=rows, lambda_tuning=csv("mmr_lambda_tuning.csv"), beta_tuning=csv("beta_tuning.csv"),
                       cold_start=csv("cold_start_item.csv"), history_sasrec=csv("training_history_sasrec_04.csv"),
                       history_sasrec_bce=csv("training_history_sasrec_04_bce_ancien.csv"),
                       history_04b=csv("training_history_04b.csv"), reproduction=csv("reproduction_06.csv"),
                       cross_bundle=csv("cross_bundle_06.csv"), rule_bundle=csv("rule_bundle_06.csv"),
                       provenance=prov))


@router.post("/lambda")
def set_lambda(value: float = Query(..., ge=0, le=1)):
    services.set_setting("mmr_lambda", value)
    services.CACHE.clear()
    return {"mmr_lambda": value}


@router.post("/retrain")
def retrain(source: str = Query("real", pattern="^(real|simulation)$")):
    if not config.INPROCESS_RETRAIN:
        raise HTTPException(409, "Réentraînement désactivé dans le service web (limite mémoire de l'hébergement) : "
                                 "lancer scripts/retrain_offline.py --source " + source + " contre la même base, "
                                 "puis POST /admin/models/reload. Variable INPROCESS_RETRAIN=1 pour le réactiver.")
    return _clean(run_etl(source, ENGINE, _reload, trigger="manual"))


@router.get("/models")
def models():
    return _clean(dict(registry=registry.listing(),
                       serving={s: ENGINE.version(s) for s in config.TRAINABLE_SOURCES}))


@router.post("/models/{model_id}/activate")
def activate(model_id: int):
    try:
        row = registry.activate(model_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
    _reload()
    return dict(ok=True, source=row["source"], serving=ENGINE.version(row["source"]))


@router.post("/models/reload")
def reload_models():
    """Recharge le catalogue et les modèles publiés depuis le registre (après scripts/retrain_offline.py)."""
    _reload()
    return dict(ok=True, serving={s: ENGINE.version(s) for s in config.TRAINABLE_SOURCES})


@router.post("/models/deactivate")
def deactivate(source: str = Query(..., pattern="^(real|simulation)$")):
    registry.deactivate(source)
    _reload()
    return dict(ok=True, serving=ENGINE.version(source))


@router.get("/etl")
def etl_history():
    cols = [c for c in dataset_versions.c if c.name != "blob"]
    with engine.connect() as c:
        runs = [dict(r) for r in c.execute(select(etl_runs).order_by(etl_runs.c.id.desc()).limit(50)).mappings()]
        data = [dict(r) for r in c.execute(select(*cols).order_by(dataset_versions.c.created_at.desc()).limit(50)).mappings()]
    for r in runs:
        r["details"] = json.loads(r["details"] or "{}")
    for d in data:
        d["quality"] = json.loads(d["quality"] or "{}")
    from .etl import MIN_EVAL_USERS, MIN_POSITIVES, MIN_SEQUENCES
    return _clean(dict(runs=runs, datasets=data, every_s=config.ETL_EVERY_S, enabled=config.ETL_ENABLED and config.INPROCESS_RETRAIN,
                       inprocess_retrain=config.INPROCESS_RETRAIN,
                       thresholds=dict(min_positives=MIN_POSITIVES, min_sequences=MIN_SEQUENCES,
                                       min_eval_users=MIN_EVAL_USERS)))


@router.get("/preview/{user_id}")
def preview(user_id: str, lam: float = Query(0.7, ge=0, le=1)):
    """Démo du curseur λ : Top-10 d'un étudiant pour un λ donné (bras B, sans journalisation)."""
    u = services.get_user(user_id)
    positive, consulted = services.history_state(services.user_events(user_id))
    themes = [t for t in (u["themes"] or "").split(";") if t]
    recs = ENGINE.recommend(positive, consulted, 10, lam=lam, arm="B", themes=themes, level=u["level"],
                            lang=u["lang_pref"], source=services.serving_source(u))
    titles = dict(zip(ENGINE.index.ids, ENGINE.index.title))
    return [dict(item_id=r["item_id"], title=titles[r["item_id"]], reasons=r["reasons"]) for r in recs]


@router.get("/users")
def user_list():
    with engine.connect() as c:
        counts = dict(c.execute(select(events.c.user_id, func.count()).where(events.c.type != "exposure")
                                .group_by(events.c.user_id)).all())
        rows = [dict(r) for r in c.execute(select(users.c.user_id, users.c.username, users.c.cohort, users.c.ab_group,
                                                  users.c.source, users.c.consent_at, users.c.created_at)
                                           .order_by(users.c.created_at.desc())).mappings()]
    for r in rows:
        r["interactions"] = int(counts.get(r["user_id"], 0))
        r["username"] = (r["username"][:2] + "…") if r["username"] else None     # minimisation
    return _clean(rows)


class SourceChange(BaseModel):
    source: str = Field(pattern="^(real|simulation|test|legacy)$")


@router.post("/users/{user_id}/source")
def set_source(user_id: str, s: SourceChange):
    """Reclasse un compte (ex. ancien compte « legacy » reconnu comme vrai étudiant ou comme test).
    Les événements du compte suivent, pour que les indicateurs restent cohérents."""
    services.get_user(user_id)
    with engine.begin() as c:
        c.execute(update(users).where(users.c.user_id == user_id).values(source=s.source))
        c.execute(update(events).where(events.c.user_id == user_id).values(source=s.source))
        from .db import reco_logs
        c.execute(update(reco_logs).where(reco_logs.c.user_id == user_id).values(source=s.source))
    services.CACHE.invalidate(user_id)
    return {"ok": True}


class SimRequest(BaseModel):
    users: int = Field(20, ge=1, le=200)
    sessions: int = Field(3, ge=1, le=10)
    seed: int = 0


@router.post("/simulate")
def simulate(r: SimRequest):
    """Génère des agents synthétiques (provenance « simulation », jamais mélangée au réel)."""
    out = simulation.run(r.users, r.sessions, r.seed)
    _reload()
    return out


# ================================================================== V3 : statut du modèle et collecte
def _source_status(source: str) -> dict:
    """État complet d'une provenance : modèle servi, données disponibles, progression vers les seuils,
    dernier entraînement, motif de rejet, versions. Calculé en direct depuis la base."""
    from .etl import data_status, extract, positive_sequences, quality_check
    from .main import MODEL_STATUS
    ev, us = extract(source)
    clean, quality = quality_check(ev, us, set(ENGINE.index.ids))
    seqs = positive_sequences(clean)
    ds = data_status(clean, seqs)
    th = ds["thresholds"]
    ds["progress"] = dict(positives=min(1.0, ds["positives"] / th["min_positives"]),
                          sequences=min(1.0, ds["sequences"] / th["min_sequences"]),
                          eval_users=min(1.0, ds["eval_users"] / th["min_eval_users"]))
    ds["usable_students"] = len(seqs)
    ds["consenting_students"] = int(len(us))
    reg = registry.listing()
    mine = [r for r in reg if r["source"] == source]
    published = next((r for r in mine if r["status"] == "published"), None)
    last = mine[0] if mine else None
    from .db import erasures
    with engine.connect() as c:
        since = (published or {}).get("created_at") or 0
        n_erased = c.execute(select(func.count()).select_from(erasures)
                             .where(erasures.c.ts > since, erasures.c.source == source)).scalar()
        last_run = c.execute(select(etl_runs).where(etl_runs.c.source == source)
                             .order_by(etl_runs.c.started.desc())).mappings().first()
    model = ENGINE.models.get(source)
    return dict(
        source=source, serving=ENGINE.version(source),
        mode="SASRec publié + cascade" if model else "semantic-only (aucun modèle validé pour cette provenance)",
        diagnostic=MODEL_STATUS.get(source), data=ds, quality=quality,
        published=published, last_candidate=last,
        rejection_reason=(last or {}).get("notes") if last and last["status"] == "rejected" else None,
        last_etl=dict(started=last_run["started"], status=last_run["status"], trigger=last_run["trigger"])
        if last_run else None,
        catalog_version=ENGINE.catalog_version,
        model_catalog_version=(published or {}).get("catalog_version"),
        catalog_changed_since_training=bool(published) and published.get("catalog_version") != ENGINE.catalog_version,
        erasures_since_training=int(n_erased or 0) if published else None,
        publication_rule=("publié seulement si nDCG@10 cascade >= sémantique seul, HR@10 >= 90 % du sémantique "
                          "seul, HR@10 >= popularité, perte en baisse d'au moins 10 %, et au moins "
                          f"{th['min_eval_users']} étudiants évaluables"))


@router.get("/model-status")
def model_status():
    """Les quatre « moteurs » sont distingués : résultats offline EdNet (notebooks), modèle réel SIE,
    modèle simulé, moteur sémantique de cold-start (toujours disponible)."""
    return _clean(dict(
        offline_ednet="résultats figés des notebooks 03–06 (EdNet-KT1), onglet Évaluation offline",
        real=_source_status("real"), simulation=_source_status("simulation"),
        semantic=dict(embeddings=ENGINE.index.embedding_name, items=len(ENGINE.index.ids),
                      catalog_version=ENGINE.catalog_version)))


@router.get("/collection")
def collection():
    """Progression de la collecte RÉELLE (étudiants consentants uniquement) vers l'objectif de l'énoncé."""
    with engine.connect() as c:
        us = pd.read_sql(select(users.c.user_id, users.c.cohort, users.c.created_at)
                         .where(users.c.source == "real", users.c.consent_at.is_not(None)), c)
        ev = pd.read_sql(select(events.c.user_id, events.c.type, events.c.ts)
                         .where(events.c.source == "real", events.c.type != "exposure",
                                events.c.user_id.in_(us.user_id.tolist() or [""])), c)
    active = ev.user_id.nunique()
    by_cohort = {c_: dict(students=int((us.cohort == c_).sum()),
                          interactions=int(ev.user_id.isin(us[us.cohort == c_].user_id).sum()))
                 for c_ in config.COHORTS}
    daily = ev.assign(day=pd.to_datetime(ev.ts, unit="s").dt.strftime("%Y-%m-%d")).groupby("day").size() if len(ev) else pd.Series(dtype=int)
    return _clean(dict(students=int(len(us)), active_students=int(active), interactions=int(len(ev)),
                       target_students=config.TARGET_STUDENTS, target_interactions=config.TARGET_INTERACTIONS,
                       progress_students=min(1.0, len(us) / config.TARGET_STUDENTS[0]),
                       progress_interactions=min(1.0, len(ev) / config.TARGET_INTERACTIONS[0]),
                       by_type={k: int(v) for k, v in ev.type.value_counts().items()},
                       by_cohort=by_cohort, daily={k: int(v) for k, v in daily.items()},
                       note="Comptes « real » consentants uniquement ; la simulation et les tests sont exclus."))


@router.get("/models/compare")
def compare_models(a: int, b: int):
    rows = {r["id"]: r for r in registry.listing()}
    if a not in rows or b not in rows:
        raise HTTPException(404, "modèle inconnu")
    keys = ("cascade_sasrec", "semantic_only", "popularity")
    pick = lambda r: dict(version=r["version"], status=r["status"], source=r["source"],  # noqa: E731
                          created_at=r["created_at"], dataset_version=r["dataset_version"],
                          catalog_version=r["catalog_version"], beta=r["metrics"].get("beta"),
                          eval_users=r["metrics"].get("eval_users"),
                          **{k: r["metrics"].get(k) for k in keys})
    return _clean(dict(a=pick(rows[a]), b=pick(rows[b])))


# ================================================================== V3 : gestion du catalogue
class ItemIn(BaseModel):
    item_id: str = Field(pattern=r"^[A-Za-z0-9_-]{2,16}$")
    title: str = Field(min_length=3, max_length=300)
    url: str = Field(pattern=r"^https://", max_length=500)
    description: str = Field("", max_length=2000)
    type: str = Field(max_length=120)
    lang: str = Field(pattern="^(fr|en|ar)$")
    theme: str = Field(max_length=64)
    level: str = Field(pattern="^(débutant|intermédiaire|avancé)$")
    duration_min: int = Field(ge=1, le=6000)
    keywords: str = ""
    quiz: str = "[]"
    subtheme: str | None = None
    publisher: str | None = None
    institution: str | None = None
    authors: str | None = None
    publication_year: int | None = None
    prerequisites: str | None = None
    learning_objectives: str | None = None
    skills: str | None = None
    practical_activity: str | None = None
    scientific_reference: str | None = None
    doi: str | None = None
    peer_reviewed: bool | None = None
    free_access: bool | None = True
    requires_registration: bool | None = False


def _validate_item(item: dict) -> list[str]:
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))
    from validate_catalog import EXCLUDED_DOMAINS, check_quiz
    problems = check_quiz(item.get("quiz"))
    if any(d in item["url"] for d in EXCLUDED_DOMAINS):
        problems.append("domaine exclu (Wikipédia)")
    from . import catalog as cat
    same_url = [r["item_id"] for r in cat.all_items() if r["url"].rstrip("/") == item["url"].rstrip("/")
                and r["item_id"] != item["item_id"]]
    if same_url:
        problems.append(f"URL déjà présente ({same_url[0]})")
    return problems


@router.get("/catalog")
def catalog_admin():
    from . import catalog as cat
    rows = [cat.public_item(r) | {"managed_by": r.get("managed_by")} for r in cat.all_items()]
    from .main import CATALOG_SYNC
    return _clean(dict(items=rows, version=ENGINE.catalog_version, active=sum(r["active"] for r in rows),
                       retired=sum(not r["active"] for r in rows), last_sync=CATALOG_SYNC,
                       embeddings=ENGINE.index.embedding_name))


@router.put("/catalog/items")
def catalog_upsert(item: ItemIn):
    from . import catalog as cat
    data = item.model_dump()
    problems = _validate_item(data)
    if problems:
        raise HTTPException(400, " ; ".join(problems))
    try:
        result = cat.upsert_admin(data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    _reload()
    return dict(ok=True, result=result, catalog_version=ENGINE.catalog_version)


@router.post("/catalog/items/{item_id}/active")
def catalog_active(item_id: str, active: bool, reason: str | None = Query(None, max_length=200)):
    from . import catalog as cat
    try:
        cat.set_active(item_id, active, reason)
    except ValueError as e:
        raise HTTPException(404, str(e))
    _reload()
    return dict(ok=True, catalog_version=ENGINE.catalog_version)


class CsvImport(BaseModel):
    csv: str = Field(max_length=2_000_000)


@router.post("/catalog/import")
def catalog_import(body: CsvImport):
    """Import CSV (format V3) : chaque ligne est contrôlée ; les lignes en erreur sont refusées une à une."""
    import io as _io
    from . import catalog as cat
    df = pd.read_csv(_io.StringIO(body.csv)).rename(columns=cat.CSV_TO_DB)
    done, refused = [], []
    for rec in df.to_dict("records"):
        rec = {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in rec.items()}
        try:
            row = ItemIn(**{k: v for k, v in rec.items() if k in ItemIn.model_fields}).model_dump()
            problems = _validate_item(row)
            if problems:
                raise ValueError(" ; ".join(problems))
            done.append(f"{row['item_id']} : {cat.upsert_admin(row)}")
        except Exception as e:  # noqa: BLE001 — une ligne fautive n'arrête pas l'import
            refused.append(f"{rec.get('item_id')} : {e}"[:300])
    _reload()
    return dict(imported=done, refused=refused, catalog_version=ENGINE.catalog_version)


@router.get("/catalog/check")
def catalog_check():
    """Contrôles hors ligne (doublons, métadonnées, quiz, références). Le contrôle HTTP des liens se
    lance avec scripts/validate_catalog.py --online (plusieurs minutes, respect des sites)."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))
    from validate_catalog import offline_checks
    from . import catalog as cat
    df = cat.export_rows()
    df = df[df.active == 1]
    issues = offline_checks(df, set(cat.retired_ids()))
    report_path = os.path.join(os.path.dirname(config.CATALOG_CSV), "catalog_validation_report.csv")
    last_report = None
    if os.path.exists(report_path):
        rep = pd.read_csv(report_path)
        last_report = dict(file=report_path, http=rep.http_check.value_counts().to_dict())
    return _clean(dict(checked=int(len(df)), issues=issues, last_report=last_report))


@router.post("/catalog/reindex")
def catalog_reindex():
    """Recalcule l'index sémantique (embeddings) et la version du catalogue."""
    _reload()
    return dict(ok=True, catalog_version=ENGINE.catalog_version, embeddings=ENGINE.index.embedding_name)


@router.get("/catalog/export.csv")
def catalog_export():
    from fastapi.responses import Response
    from . import catalog as cat
    return Response(cat.export_rows().to_csv(index=False), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=catalog_export.csv"})


# ================================================================== V3 : exports CSV séparés
EXPORTS = ("real_events", "simulation_events", "offline_metrics", "online_metrics", "ab_tests", "cohorts", "latency")


@router.get("/export/{kind}.csv")
def export_csv(kind: str):
    """Exports séparés : jamais de mélange réel / simulé. Les identifiants sont pseudonymisés (HMAC)
    et seuls les étudiants consentants sont exportés."""
    from fastapi.responses import Response
    from .security import pseudo_key, pseudonym
    if kind not in EXPORTS:
        raise HTTPException(404, f"export inconnu ; choix : {', '.join(EXPORTS)}")
    key = pseudo_key()
    if kind in ("real_events", "simulation_events"):
        from .etl import extract
        ev, _ = extract("real" if kind == "real_events" else "simulation")
        ev = ev.drop(columns=["id"], errors="ignore")
        ev["user_id"] = [pseudonym(u, key) for u in ev.user_id]
        df = ev
    elif kind == "offline_metrics":
        df = pd.read_csv(config.OFFLINE_CSV)
    elif kind == "latency":
        df = pd.DataFrame([dict(route=r, **{f"{k}_{m}": v for k, d in e.items() for m, v in d.items()})
                           for r, e in __import__("app.monitoring", fromlist=["LATENCY"]).LATENCY.summary().items()
                           if not r.startswith("_")])
    else:
        ev, logs, us, it = analytics.load("real")
        rank = analytics.ranking_per_list(logs, ev) if len(logs) else pd.DataFrame()
        outcomes = analytics.per_user_outcomes(ev, rank, us) if len(us) else pd.DataFrame()
        if kind == "online_metrics":
            df = rank
        elif kind == "ab_tests":
            df = pd.DataFrame([analytics.welch(outcomes[outcomes.ab_group == "A"][m], outcomes[outcomes.ab_group == "B"][m], m)
                               for m in ("nDCG", "HR", "CTR", "completion", "quiz_score", "rating")
                               if len(outcomes) and m in outcomes])
        else:
            df = outcomes
        if "user_id" in df:
            df["user_id"] = [pseudonym(u, key) for u in df.user_id]
    return Response(df.to_csv(index=False), media_type="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=sie_{kind}.csv"})
