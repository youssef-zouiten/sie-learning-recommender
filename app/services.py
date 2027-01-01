"""Logique métier de l'espace étudiant (appelée par les routes HTTP et par la simulation).

Règles appliquées ici, quel que soit l'appelant :
- aucune trace n'est enregistrée sans consentement ;
- une ressource doit exister dans le catalogue ;
- un reco_id doit appartenir à l'étudiant et contenir la ressource (pas d'attribution inventée) ;
- toute interaction qui modifie l'historique invalide le cache de recommandations de l'étudiant.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import time
from collections import Counter
from contextlib import nullcontext

from fastapi import HTTPException
from sqlalchemy import delete, func, insert, select, update

from . import catalog, config, feedback_rules
from .db import engine, erasures, events, favorites, reco_logs, sessions, settings, users
from .recommender import ENGINE

HISTORY_TYPES = ("click", "complete", "rating", "quiz")          # interactions qui modifient l'historique
CONSULTED_TYPES = ("click", "dwell", "complete", "rating", "quiz")
FEEDBACK_TYPES = ("click", "dwell", "rating", "complete")         # le quiz passe par submit_quiz (correction serveur)
ORIGINS = ("reco", "catalog", "path", "favorites", "history")


# ------------------------------------------------------------------ cache Top-K
class RecoCache:
    """Clé = (étudiant, K). Une entrée n'est valable que pour le même lambda, la même version du
    catalogue et le même modèle ; elle est supprimée dès que l'historique de l'étudiant change."""

    def __init__(self):
        self.data: dict[tuple, dict] = {}

    def get(self, user_id: str, k: int, signature: tuple):
        entry = self.data.get((user_id, k))
        if entry and entry["signature"] == signature and time.time() - entry["ts"] < config.CACHE_TTL_S:
            return entry["recs"]
        return None

    def put(self, user_id: str, k: int, signature: tuple, recs: list):
        self.data[(user_id, k)] = dict(ts=time.time(), signature=signature, recs=recs)

    def invalidate(self, user_id: str):
        for key in [key for key in self.data if key[0] == user_id]:
            del self.data[key]

    def clear(self):
        self.data.clear()


CACHE = RecoCache()


# ------------------------------------------------------------------ réglages
SETTINGS_TTL_S = 30
_SETTINGS: dict[str, tuple] = {}            # clé -> (heure de lecture, valeur en base ou None)


def get_setting(key: str, default):
    """V3.3 : valeur gardée 30 s en mémoire (elle ne change que dans l'admin, qui met la copie à jour)."""
    entry = _SETTINGS.get(key)
    if entry is None or time.time() - entry[0] > SETTINGS_TTL_S:
        with engine.connect() as c:
            entry = (time.time(), c.execute(select(settings.c.value).where(settings.c.key == key)).scalar())
        _SETTINGS[key] = entry
    return type(default)(entry[1]) if entry[1] is not None else default


def set_setting(key: str, value):
    with engine.begin() as c:
        c.execute(delete(settings).where(settings.c.key == key))
        c.execute(insert(settings).values(key=key, value=str(value)))
    _SETTINGS[key] = (time.time(), str(value))


def serving_source(user: dict) -> str:
    """Les agents simulés utilisent le modèle « simulation » ; tous les autres le modèle « real »."""
    return "simulation" if user.get("source") == "simulation" else "real"


# ------------------------------------------------------------------ comptes
def ab_group(user_id: str) -> str:
    return "A" if int(hashlib.sha256(user_id.encode()).hexdigest(), 16) % 2 == 0 else "B"


def create_user(cohort: str, source: str, username: str | None = None, pwd_hash: str | None = None,
                consent: bool = False) -> dict:
    uid = secrets.token_hex(8)
    now = time.time()
    row = dict(user_id=uid, username=username, pwd_hash=pwd_hash, cohort=cohort, ab_group=ab_group(uid),
               created_at=now, source=source, consent_at=now if consent else None,
               consent_version=config.CONSENT_VERSION if consent else None)
    with engine.begin() as c:
        c.execute(insert(users).values(**row))
    return row


def get_user(user_id: str) -> dict:
    with engine.connect() as c:
        u = c.execute(select(users).where(users.c.user_id == user_id)).mappings().first()
    if not u:
        raise HTTPException(404, "Utilisateur inconnu")
    return dict(u)


def _split(value: str | None) -> list[str]:
    return [t for t in (value or "").split(";") if t]


def public_profile(u: dict) -> dict:
    return dict(user_id=u["user_id"], username=u["username"], cohort=u["cohort"], ab_group=u["ab_group"],
                consent=bool(u["consent_at"]), consent_at=u["consent_at"],
                themes=_split(u["themes"]), level=u["level"], lang_pref=u["lang_pref"],
                goals=_split(u.get("goals")), resource_types=_split(u.get("resource_types")),
                weekly_minutes=u.get("weekly_minutes"), onboarded=bool(u["themes"]), source=u["source"],
                created_at=u["created_at"])


def log_erasure(kind: str, source: str | None, purged: int):
    """Journal anonyme (sans identifiant) : permet d'afficher « N effacements depuis l'entraînement
    du modèle publié » et de recommander un réentraînement."""
    with engine.begin() as c:
        c.execute(insert(erasures).values(ts=time.time(), kind=kind, source=source, snapshots_purged=purged))


def set_consent(user_id: str, given: bool):
    """Retrait du consentement : plus aucune collecte ni recommandation personnalisée, et l'étudiant
    est retiré des instantanés et du Feature Store (les traitements futurs ne le voient plus).
    Ses traces opérationnelles restent consultables par lui (export) jusqu'à suppression du compte."""
    values = dict(consent_at=time.time(), consent_version=config.CONSENT_VERSION) if given else dict(consent_at=None)
    with engine.begin() as c:
        c.execute(update(users).where(users.c.user_id == user_id).values(**values))
    if not given:
        from .etl import purge_user_from_snapshots
        log_erasure("retrait_consentement", get_user(user_id)["source"], purge_user_from_snapshots(user_id))
    CACHE.invalidate(user_id)


def set_preferences(user_id: str, themes: list[str], level: str, lang: str, cohort: str | None = None,
                    goals=None, resource_types=None, weekly_minutes: int | None = None):
    """Onboarding (problème 5) : 3 à 5 thèmes, niveau, langue, cohorte, objectifs, formats, temps."""
    themes = list(dict.fromkeys(themes))
    if not config.MIN_THEMES <= len(themes) <= config.MAX_THEMES:
        raise HTTPException(400, f"Choisissez entre {config.MIN_THEMES} et {config.MAX_THEMES} thèmes")
    known = set(ENGINE.index.theme.tolist())
    unknown = [t for t in themes if t not in known]
    if unknown:
        raise HTTPException(400, f"Thème inconnu : {unknown[0]}")
    for value, allowed, label in ((goals or [], config.GOALS, "Objectif"),
                                  (resource_types or [], config.RESOURCE_FORMATS, "Format")):
        bad = [v for v in value if v not in allowed]
        if bad:
            raise HTTPException(400, f"{label} inconnu : {bad[0]}")
    if weekly_minutes is not None and weekly_minutes not in config.WEEKLY_MINUTES:
        raise HTTPException(400, "Temps disponible invalide")
    values = dict(themes=";".join(themes), level=level, lang_pref=lang, goals=";".join(goals or []),
                  resource_types=";".join(resource_types or []), weekly_minutes=weekly_minutes,
                  onboarded_at=time.time())
    if cohort:
        values["cohort"] = cohort
    with engine.begin() as c:
        c.execute(update(users).where(users.c.user_id == user_id).values(**values))
    CACHE.invalidate(user_id)


# ------------------------------------------------------------------ historique
def user_events(user_id: str, conn=None) -> list[dict]:
    """`conn` : connexion déjà ouverte à réutiliser (évite d'en reprendre une dans le pool)."""
    with nullcontext(conn) if conn is not None else engine.connect() as c:
        return [dict(r) for r in c.execute(select(events).where(events.c.user_id == user_id)
                                           .where(events.c.type != "exposure").order_by(events.c.ts)).mappings()]


def history_state(evs: list[dict]) -> tuple[list[str], set]:
    """Historique positif ordonné (pour le profil) et ressources déjà consultées (exclues).
    Mêmes règles que l'entraînement : voir feedback_rules (dernière note qui fait foi)."""
    return feedback_rules.positive_sequence(evs), feedback_rules.consulted_items(evs)


# ------------------------------------------------------------------ recommandation
def recommend(user: dict, k: int, log: bool = True) -> dict:
    """Latence décomposée (problème 4) : inference_ms = moteur seul ; db_ms = lectures et écritures en
    base ; service_ms = tout le traitement métier. La durée HTTP complète (sérialisation comprise) est
    mesurée en plus par le middleware de main.py.

    V3.3 : même calcul et même mesure, mais une seule connexion pour toute la demande (au lieu de cinq prises
    dans le pool), et des fiches de ressources gardées en mémoire au lieu de relire tout le catalogue."""
    t0 = time.perf_counter()
    db_ms = inference_ms = 0.0
    if not user["consent_at"]:
        raise HTTPException(403, "Consentement requis")
    lam = get_setting("mmr_lambda", config.DEFAULT_LAMBDA)
    source = serving_source(user)
    arm = user["ab_group"]
    model_name = "baseline-pop-tfidf" if arm == "A" else f"cascade[{ENGINE.version(source)}]+MMR"
    signature = (lam, ENGINE.catalog_version, ENGINE.version(source), arm)
    uid = user["user_id"]
    recs = CACHE.get(uid, k, signature)
    hit = recs is not None
    evs = []
    t_db = time.perf_counter()
    with engine.connect() as c:
        if not hit:
            evs = user_events(uid, c)
        favs = favorite_ids(uid, c)
        db_ms += 1000 * (time.perf_counter() - t_db)
        if not hit:
            positive, consulted = history_state(evs)
            t_inf = time.perf_counter()
            recs = ENGINE.recommend(positive, consulted, k, lam=lam, arm=arm, themes=_split(user["themes"]),
                                    level=user["level"], lang=user["lang_pref"], source=source,
                                    formats=_split(user.get("resource_types")),
                                    weekly_minutes=user.get("weekly_minutes"),
                                    rejected=feedback_rules.rejected_items(evs))
            inference_ms = 1000 * (time.perf_counter() - t_inf)
            CACHE.put(uid, k, signature, recs)
        reco_id = secrets.token_hex(8)
        ids = [r["item_id"] for r in recs]
        if log:
            now = time.time()
            t_db = time.perf_counter()
            c.execute(insert(reco_logs).values(
                reco_id=reco_id, ts=now, user_id=uid, ab_group=arm, model=model_name,
                lam=lam if arm == "B" else 1.0, cached=int(hit), items=json.dumps(ids),
                k=k, source=user["source"], inference_ms=inference_ms))
            if ids:
                c.execute(insert(events), [dict(ts=now, user_id=uid, item_id=i, type="exposure",
                                                position=p, reco_id=reco_id, ab_group=arm, source=user["source"],
                                                origin="reco") for p, i in enumerate(ids)])
            c.commit()
            db_ms += 1000 * (time.perf_counter() - t_db)
        out = [dict(catalog.card(r["item_id"]), position=p, why=" · ".join(r["reasons"]), reasons=r["reasons"],
                    scores=r["scores"], favorite=r["item_id"] in favs) for p, r in enumerate(recs)]
        latency = 1000 * (time.perf_counter() - t0)
        if log:                          # latence de service enregistrée APRÈS toutes les écritures
            c.execute(update(reco_logs).where(reco_logs.c.reco_id == reco_id)
                      .values(latency_ms=latency, db_ms=db_ms))
            c.commit()
    return dict(reco_id=reco_id, model=model_name, k=k, lam=lam, cached=hit, latency_ms=round(latency, 2),
                timing=dict(service_ms=round(latency, 2), inference_ms=round(inference_ms, 2),
                            db_ms=round(db_ms, 2), cached=hit), items=out)


# ------------------------------------------------------------------ feedback
def _check_reco(user_id: str, reco_id: str, item_id: str) -> int:
    with engine.connect() as c:
        row = c.execute(select(reco_logs.c.user_id, reco_logs.c["items"]).where(reco_logs.c.reco_id == reco_id)).first()
    if not row or row[0] != user_id:
        raise HTTPException(403, "Cette recommandation n'appartient pas à cet étudiant")
    served = json.loads(row[1])
    if item_id not in served:
        raise HTTPException(400, "Cette ressource ne faisait pas partie de la recommandation")
    return served.index(item_id)


def record_event(user: dict, item_id: str, type_: str, value=None, reco_id: str | None = None,
                 origin: str = "catalog") -> dict:
    if not user["consent_at"]:
        raise HTTPException(403, "Consentement requis : aucune trace n'est enregistrée")
    if catalog.get_item(item_id, active_only=False) is None:
        raise HTTPException(404, "Ressource inconnue")
    if origin not in ORIGINS:
        raise HTTPException(400, "Origine inconnue")
    position = None
    if reco_id:
        position = _check_reco(user["user_id"], reco_id, item_id)
        origin = "reco"
    elif origin == "reco":
        raise HTTPException(400, "reco_id requis pour une interaction issue d'une recommandation")
    with engine.begin() as c:
        c.execute(insert(events).values(ts=time.time(), user_id=user["user_id"], item_id=item_id, type=type_,
                                        value=value, position=position, reco_id=reco_id,
                                        ab_group=user["ab_group"], source=user["source"], origin=origin))
    if type_ in HISTORY_TYPES:
        CACHE.invalidate(user["user_id"])
    return dict(ok=True, position=position)


def validate_value(type_: str, value):
    if type_ == "rating":
        if value is None or int(value) != value or not 1 <= value <= 5:
            raise HTTPException(400, "La note doit être un entier de 1 à 5")
    elif type_ == "dwell":
        if value is None or not 0 <= value <= 4 * 3600:
            raise HTTPException(400, "Durée de consultation invalide (0 à 4 h)")
    elif type_ == "complete":
        return 1.0
    elif type_ == "click":
        return None
    return float(value)


def submit_quiz(user: dict, item_id: str, answers: list[int], reco_id: str | None, origin: str) -> dict:
    item = catalog.get_item(item_id, active_only=False)
    if item is None:
        raise HTTPException(404, "Ressource inconnue")
    quiz = catalog.quiz_of(item)
    if not quiz:
        raise HTTPException(400, "Pas de quiz pour cette ressource")
    if len(answers) != len(quiz):
        raise HTTPException(400, "Répondez à toutes les questions")
    correction = []
    for q, a in zip(quiz, answers):
        if not 0 <= a < len(q["choices"]):
            raise HTTPException(400, "Réponse hors des choix proposés")
        correction.append(dict(q=q["q"], chosen=a, answer=q["answer"], ok=a == q["answer"],
                               answer_text=q["choices"][q["answer"]]))
    score = sum(c["ok"] for c in correction) / len(quiz)
    record_event(user, item_id, "quiz", score, reco_id, origin)
    return dict(score=score, correct=sum(c["ok"] for c in correction), total=len(quiz), correction=correction)


# ------------------------------------------------------------------ favoris
def favorite_ids(user_id: str, conn=None) -> set:
    with nullcontext(conn) if conn is not None else engine.connect() as c:
        return {r[0] for r in c.execute(select(favorites.c.item_id).where(favorites.c.user_id == user_id))}


def set_favorite(user_id: str, item_id: str, on: bool):
    if catalog.get_item(item_id, active_only=False) is None:
        raise HTTPException(404, "Ressource inconnue")
    with engine.begin() as c:
        c.execute(delete(favorites).where(favorites.c.user_id == user_id, favorites.c.item_id == item_id))
        if on:
            c.execute(insert(favorites).values(user_id=user_id, item_id=item_id, created_at=time.time()))


# ------------------------------------------------------------------ espace étudiant
MASTERY_SCORE = 0.7      # maîtrise = quiz réussi à 70 % ou plus (distinct de la lecture et de la complétion)


def item_status(user_id: str) -> dict:
    """Pour chaque ressource : ouverte (lecture), terminée (complétion déclarée), dernière note,
    meilleur score de quiz et maîtrise (quiz >= 70 %)."""
    status: dict[str, dict] = {}
    for e in user_events(user_id):
        s = status.setdefault(e["item_id"], dict(opened=False, completed=False, rating=None, quiz=None,
                                                 mastered=False))
        if e["type"] in ("click", "dwell"):
            s["opened"] = True
        elif e["type"] == "complete":
            s["completed"] = s["opened"] = True
        elif e["type"] == "rating":
            s["rating"] = e["value"]
        elif e["type"] == "quiz":
            s["quiz"] = max(s["quiz"] or 0, e["value"])
            s["mastered"] = s["quiz"] >= MASTERY_SCORE
    return status


def _matches(it: dict, q: str, theme: str, level: str, lang: str, type_: str, fmt: str, max_duration: int | None,
             institution: str, free: bool | None) -> bool:
    text = f"{it['title']} {it['description']} {it['keywords']} {it.get('skills') or ''} {it.get('authors') or ''}".lower()
    checks = (
        not q or q in text, not theme or it["theme"] == theme, not level or it["level"] == level,
        not lang or it["lang"] == lang, not type_ or it["type"] == type_,
        not fmt or (it.get("format") or catalog.format_of(it["type"])) == fmt,
        not max_duration or (it["duration_min"] or 0) <= max_duration,
        not institution or institution.lower() in (it.get("institution") or it.get("publisher") or "").lower(),
        free is None or bool(it.get("free_access")) == free,
    )
    return all(checks)


def catalog_view(user_id: str | None, q: str = "", theme: str = "", level: str = "", lang: str = "",
                 type_: str = "", fmt: str = "", max_duration: int | None = None, institution: str = "",
                 free: bool | None = None) -> list[dict]:
    status = item_status(user_id) if user_id else {}
    favs = favorite_ids(user_id) if user_id else set()
    q = q.lower().strip()
    out = []
    for it in catalog.active_items():
        if not _matches(it, q, theme, level, lang, type_, fmt, max_duration, institution, free):
            continue
        d = catalog.public_item(it)
        d.pop("quiz")
        d["status"] = status.get(it["item_id"], {})
        d["favorite"] = it["item_id"] in favs
        out.append(d)
    return out


PREVIEW_FIELDS = ("item_id", "title", "url", "institution", "level", "lang", "format", "type", "duration_min")


def public_preview(theme: str, level: str = "", lang: str = "", k: int = 3) -> dict:
    """Aperçu de l'accueil public : les ressources du thème les plus proches du niveau et de la langue
    choisis. La langue compte plus qu'un niveau d'écart, moins que deux. Aucun modèle, aucune trace."""
    rows = catalog.active_items()
    found = [it for it in rows if it["theme"] == theme]
    want = config.LEVELS.index(level) if level in config.LEVELS else None

    def distance(it):
        gap = abs(config.LEVELS.index(it["level"]) - want) if want is not None and it["level"] in config.LEVELS else 0
        return gap - (1.5 if it["lang"] == lang else 0), it["item_id"]

    best = [catalog.public_item(it) for it in sorted(found, key=distance)[:k]]
    return dict(items=[{f: d[f] for f in PREVIEW_FIELDS} for d in best], count=len(found), total=len(rows))


def public_paths() -> list[dict]:
    """Accueil public : titres des parcours et de leurs étapes, sans progression."""
    return [dict(path_id=p["path_id"], title=p["title"], theme=p.get("theme"), description=p.get("description"),
                 steps=[s["title"] for s in p["steps"]]) for p in learning_paths()]


def item_detail(user: dict, item_id: str) -> dict:
    """Fiche pédagogique : métadonnées, état de l'étudiant, parcours où la ressource apparaît et
    étape suivante. Une ressource retirée reste consultable depuis l'historique, signalée comme telle."""
    it = catalog.get_item(item_id, active_only=False)
    if it is None:
        raise HTTPException(404, "Ressource inconnue")
    d = catalog.public_item(it)
    d["status"] = item_status(user["user_id"]).get(item_id, {})
    d["favorite"] = item_id in favorite_ids(user["user_id"])
    d["paths"] = []
    for p in learning_paths():
        for n, step in enumerate(p["steps"]):
            if item_id in step["items"] or item_id in step.get("remediation", []):
                nxt = p["steps"][n + 1] if n + 1 < len(p["steps"]) else None
                d["paths"].append(dict(path_id=p["path_id"], title=p["title"], step=step["step"],
                                       step_title=step["title"], next_step=nxt["title"] if nxt else None,
                                       next_items=nxt["items"] if nxt else []))
    return d


# ------------------------------------------------------------------ parcours progressifs
_PATHS: dict = {}


def learning_paths() -> list[dict]:
    """Parcours définis dans data/learning_paths.json, restreints aux ressources actives."""
    import os
    path = config.LEARNING_PATHS_JSON
    mtime = os.path.getmtime(path) if os.path.exists(path) else None
    if _PATHS.get("mtime") != mtime:
        raw = json.load(open(path, encoding="utf-8"))["paths"] if mtime else []
        _PATHS.update(mtime=mtime, paths=raw)
    active = {i["item_id"] for i in catalog.active_items()}
    out = []
    for p in _PATHS["paths"]:
        steps = [dict(s, items=[i for i in s["items"] if i in active],
                      remediation=[i for i in s.get("remediation", []) if i in active]) for s in p["steps"]]
        out.append(dict(p, steps=[s for s in steps if s["items"]]))
    return out


def path_progress(user: dict, path_id: str) -> dict:
    """État d'un parcours : une étape est « lue » si une ressource est ouverte, « terminée » si une
    ressource est terminée, « maîtrisée » si un quiz d'une ressource de l'étape est réussi (>= 70 %).
    Étape courante = première étape non terminée ; remédiation proposée si le quiz de l'étape est < 50 %."""
    p = next((p for p in learning_paths() if p["path_id"] == path_id), None)
    if p is None:
        raise HTTPException(404, "Parcours inconnu")
    status = item_status(user["user_id"])
    items_ = {i["item_id"]: i for i in catalog.active_items()}
    steps, current = [], None
    for s in p["steps"]:
        st = [status.get(i, {}) for i in s["items"]]
        quiz = [x["quiz"] for x in st if x.get("quiz") is not None]
        state = dict(read=any(x.get("opened") for x in st), completed=any(x.get("completed") for x in st),
                     mastered=any(x.get("mastered") for x in st), best_quiz=max(quiz) if quiz else None)
        needs_remediation = state["best_quiz"] is not None and state["best_quiz"] < 0.5
        if current is None and not state["completed"]:
            current = s["step"]
        steps.append(dict(step=s["step"], title=s["title"], skills=s.get("skills"), state=state,
                          needs_remediation=needs_remediation,
                          items=[_path_item(items_[i], status.get(i, {})) for i in s["items"]],
                          remediation=[_path_item(items_[i], status.get(i, {})) for i in s["remediation"]]))
    n = len(steps)
    done = sum(s["state"]["completed"] for s in steps)
    nxt = next((s for s in steps if s["step"] == current), None)
    resume = None
    if nxt:
        resume = next((i for i in nxt["items"] if not i["status"].get("completed")), nxt["items"][0])
    return dict(path_id=p["path_id"], title=p["title"], description=p.get("description"),
                prerequisites=p.get("prerequisites"), steps=steps, total_steps=n, completed_steps=done,
                read_steps=sum(s["state"]["read"] for s in steps),
                mastered_steps=sum(s["state"]["mastered"] for s in steps),
                progress=round(done / n, 3) if n else None, current_step=current,
                next_step=nxt["title"] if nxt else None, resume=resume,
                skills_acquired=[s["skills"] for s in steps if s["state"]["mastered"] and s["skills"]])


def _path_item(it: dict, st: dict) -> dict:
    return dict(item_id=it["item_id"], title=it["title"], level=it["level"], lang=it["lang"],
                duration_min=it["duration_min"], format=it.get("format"), status=st)


def learning_path(user: dict, theme: str) -> dict:
    """Parcours simple d'un thème (compatibilité V2) : ressources du niveau débutant à avancé."""
    rank = {"débutant": 0, "intermédiaire": 1, "avancé": 2}
    items_ = [i for i in catalog_view(user["user_id"], theme=theme)]
    items_.sort(key=lambda d: (rank.get(d["level"], 1), d["lang"] != (user["lang_pref"] or ""), d["duration_min"]))
    next_id = next((d["item_id"] for d in items_ if not d["status"].get("completed")), None)
    done = sum(1 for d in items_ if d["status"].get("completed"))
    return dict(theme=theme, steps=items_, next=next_id, completed=done, total=len(items_))


def summary(user: dict) -> dict:
    """Tableau de bord de l'étudiant : uniquement ses vraies données (aucune valeur inventée)."""
    status = item_status(user["user_id"])
    items_ = {i["item_id"]: i for i in catalog.active_items()}
    completed = [i for i, s in status.items() if s["completed"]]
    quiz = [s["quiz"] for s in status.values() if s["quiz"] is not None]
    by_theme = Counter(items_[i]["theme"] for i in items_)
    done_theme = Counter(items_[i]["theme"] for i in completed if i in items_)
    minutes = sum(items_[i]["duration_min"] for i in completed if i in items_)
    return dict(
        consulted=sum(1 for s in status.values() if s["opened"] or s["completed"]),
        completed=len(completed), mastered=sum(1 for s in status.values() if s["mastered"]),
        quiz_taken=len(quiz), quiz_mean=round(sum(quiz) / len(quiz), 3) if quiz else None,
        favorites=len(favorite_ids(user["user_id"])), minutes_completed=int(minutes),
        themes_explored=len({items_[i]["theme"] for i, s in status.items() if i in items_}),
        progress=[dict(theme=t, completed=done_theme.get(t, 0), total=n) for t, n in sorted(by_theme.items())],
        paths=[dict(path_id=p["path_id"], title=p["title"], **{k: v for k, v in path_progress(user, p["path_id"]).items()
                                                               if k in ("progress", "completed_steps", "total_steps",
                                                                        "current_step", "next_step")})
               for p in learning_paths()])


def history(user_id: str) -> list[dict]:
    titles = {i["item_id"]: i for i in catalog.all_items()}
    out = []
    for e in reversed(user_events(user_id)):
        it = titles.get(e["item_id"], {})
        out.append(dict(ts=e["ts"], item_id=e["item_id"], title=it.get("title", e["item_id"]), theme=it.get("theme"), type=e["type"],
                        value=e["value"], origin=e["origin"], retired=not it.get("active", 1)))
    return out


def export_data(user: dict) -> dict:
    """Droit d'accès (Loi 09-08) : toutes les données liées au compte, sans le hachage du mot de passe."""
    with engine.connect() as c:
        ev = [dict(r) for r in c.execute(select(events).where(events.c.user_id == user["user_id"])).mappings()]
        logs = [dict(r) for r in c.execute(select(reco_logs).where(reco_logs.c.user_id == user["user_id"])).mappings()]
    profile = {k: v for k, v in user.items() if k != "pwd_hash"}
    return dict(profile=profile, events=ev, recommendations=logs, favorites=sorted(favorite_ids(user["user_id"])))


def reset_history(user_id: str, kind: str = "effacement_historique"):
    from .etl import purge_user_from_snapshots
    source = get_user(user_id)["source"]
    with engine.begin() as c:
        c.execute(delete(events).where(events.c.user_id == user_id))
        c.execute(delete(reco_logs).where(reco_logs.c.user_id == user_id))
        c.execute(delete(favorites).where(favorites.c.user_id == user_id))
    log_erasure(kind, source, purge_user_from_snapshots(user_id))
    CACHE.invalidate(user_id)


def delete_account(user_id: str):
    """Suppression du compte : traces, journaux, favoris, sessions, instantanés, cache. Le modèle
    SASRec déjà publié n'est pas modifié (voir DATA_CARD.md) : l'effacement est compté et l'admin
    voit qu'un réentraînement est recommandé ; le prochain entraînement n'inclura plus l'étudiant."""
    reset_history(user_id, kind="suppression_compte")
    with engine.begin() as c:
        c.execute(delete(sessions).where(sessions.c.user_id == user_id))
        c.execute(delete(users).where(users.c.user_id == user_id))


def popularity_by_source() -> dict[str, dict]:
    """Popularité (clics + complétions) calculée sur les SEULS étudiants consentants."""
    consenting = select(users.c.user_id).where(users.c.consent_at.is_not(None))
    with engine.connect() as c:
        rows = c.execute(select(events.c.source, events.c.item_id, func.count())
                         .where(events.c.type.in_(["click", "complete"]), events.c.user_id.in_(consenting))
                         .group_by(events.c.source, events.c.item_id)).all()
    pop: dict[str, dict] = {"real": {}, "simulation": {}}
    for source, item_id, n in rows:
        if source in ("real", "simulation"):
            pop[source][item_id] = pop[source].get(item_id, 0) + n
    return pop
