"""API FastAPI de Bawsala — Intelligent Learning & Recommendation Platform.

Points d'entrée demandés par l'énoncé : /recommend/{user_id}, /feedback, /admin/metrics.
Les routes de l'espace étudiant sont ici ; celles de l'administrateur sont dans admin.py.
"""
from __future__ import annotations

import logging
import re
import threading
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update

import time

from . import catalog, config, registry, security, services
from .monitoring import LATENCY, TRACKED_PREFIXES, route_name
from .db import URL, engine, migrate, users
from .recommender import ENGINE
from .security import consenting_user, current_user, same_user

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")
log = logging.getLogger("sie.api")

MODEL_STATUS: dict[str, str] = {}          # diagnostic du chargement SASRec, affiché par /health
HTTP_STATS = {"total": 0, "5xx": 0, "4xx": 0, "since": None}   # taux d'erreur HTTP depuis le démarrage
CATALOG_SYNC: dict = {}                    # rapport de la dernière synchronisation du catalogue


# ------------------------------------------------------------------ démarrage
def reload_engine():
    """(Re)construit l'index du catalogue et recharge les modèles publiés depuis le registre."""
    rows = catalog.active_items()
    catalog.set_cards(rows)
    ENGINE.load_catalog(rows, catalog.catalog_version(rows), services.popularity_by_source(), config.EMBEDDINGS_FILE)
    for source in config.TRAINABLE_SOURCES:
        model, message = registry.load_for_serving(source, ENGINE.index.ids)
        ENGINE.set_model(source, model)
        MODEL_STATUS[source] = message
        log.info("Modèle %s : %s", source, message)
    services.CACHE.clear()


def warm_up():
    """V3.3 : exécute une fois, en lecture seule, le chemin d'une recommandation. Sinon le premier étudiant après
    chaque réveil du service paie la préparation des requêtes SQL et du moteur. Aucune trace n'est écrite."""
    try:
        services.get_setting("mmr_lambda", config.DEFAULT_LAMBDA)
        with engine.connect() as c:
            security.find_session("prechauffage", c)
            services.user_events("prechauffage", c)
            services.favorite_ids("prechauffage", c)
        for arm in ("A", "B"):
            ENGINE.recommend(ENGINE.index.ids[:2], set(), 10, arm=arm, themes=ENGINE.index.theme[:3].tolist(),
                             level="débutant", lang="fr")
    except Exception:                      # jamais bloquant pour le démarrage
        log.exception("Préchauffage ignoré")


def startup():
    import time as _t
    HTTP_STATS["since"] = _t.time()
    changes = migrate()
    if changes:
        log.info("Migration de la base : %s", "; ".join(changes))
    CATALOG_SYNC.clear()
    CATALOG_SYNC.update(catalog.sync_from_csv())
    log.info("Catalogue : %s", CATALOG_SYNC)
    reload_engine()
    warm_up()
    if not config.ADMIN_TOKEN:
        log.warning("ADMIN_TOKEN absent : l'espace administrateur est désactivé")
    if config.ETL_ENABLED and not config.INPROCESS_RETRAIN:
        log.warning("ETL automatique non démarré : INPROCESS_RETRAIN=0 (réentraînement hors du service web)")
    elif config.ETL_ENABLED:
        from .etl import scheduler_loop
        threading.Thread(target=scheduler_loop, args=(ENGINE, reload_engine), daemon=True).start()


@asynccontextmanager
async def lifespan(_app):
    startup()
    yield


app = FastAPI(title="Bawsala — Intelligent Learning & Recommendation Platform", lifespan=lifespan)


@app.middleware("http")
async def protect(request: Request, call_next):
    """Limitation de débit par IP, mesure de la latence HTTP complète, en-têtes de sécurité."""
    t0 = time.perf_counter()
    path = request.url.path
    if path.startswith(("/api/", "/recommend", "/feedback", "/admin/")):
        name, limit = security.rate_limit_category(path)
        if not security.LIMITER.allow((security.client_ip(request), name), limit):
            return JSONResponse({"detail": "Trop de requêtes, réessayez dans une minute"}, status_code=429)
    try:
        response = await call_next(request)
    except Exception:
        HTTP_STATS["total"] += 1
        HTTP_STATS["5xx"] += 1
        log.exception("Erreur 500 sur %s", path)
        return JSONResponse({"detail": "Erreur interne"}, status_code=500)
    if path.startswith(TRACKED_PREFIXES):
        LATENCY.record(route_name(request), 1000 * (time.perf_counter() - t0),
                       getattr(request.state, "cached", None))
    HTTP_STATS["total"] += 1
    if response.status_code >= 500:
        HTTP_STATS["5xx"] += 1
    elif response.status_code >= 400:
        HTTP_STATS["4xx"] += 1
    if path in ("/", "/admin") or path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"      # le navigateur revalide (304) : pas d'ancienne page après une mise à jour
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "connect-src 'self'; frame-ancestors 'none'")
    return response


# ------------------------------------------------------------------ schémas validés
USERNAME = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


class Credentials(BaseModel):
    username: str
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def _username(cls, v):
        if not USERNAME.match(v):
            raise ValueError("3 à 32 caractères : lettres, chiffres, _ . -")
        return v.lower()


class Register(Credentials):
    cohort: Literal["TN", "TA"]
    consent: bool = False


class Claim(Credentials):
    legacy_code: str = Field(min_length=8, max_length=32)


class PasswordChange(BaseModel):
    old_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class Consent(BaseModel):
    given: bool


class Preferences(BaseModel):
    themes: list[str] = Field(min_length=config.MIN_THEMES, max_length=config.MAX_THEMES)
    level: Literal["débutant", "intermédiaire", "avancé"] = "intermédiaire"
    lang_pref: Literal["fr", "en", "ar"] = "fr"
    cohort: Literal["TN", "TA"] | None = None
    goals: list[str] = Field(default_factory=list, max_length=3)
    resource_types: list[str] = Field(default_factory=list, max_length=7)
    weekly_minutes: int | None = None


class Feedback(BaseModel):
    item_id: str = Field(max_length=16)
    type: Literal["click", "dwell", "rating", "complete"]
    value: float | None = None
    reco_id: str | None = Field(None, max_length=32)
    origin: Literal["reco", "catalog", "path", "favorites", "history"] = "catalog"
    user_id: str | None = None          # accepté pour compatibilité ; doit être celui de la session
    position: int | None = None         # ignoré : la position est relue dans le journal serveur


class QuizAnswer(BaseModel):
    answers: list[int] = Field(min_length=1, max_length=20)
    reco_id: str | None = Field(None, max_length=32)
    origin: Literal["reco", "catalog", "path", "favorites", "history"] = "catalog"


# ------------------------------------------------------------------ authentification
@app.post("/api/auth/register")
def register(r: Register):
    with engine.connect() as c:
        if c.execute(select(users.c.user_id).where(users.c.username == r.username)).first():
            raise HTTPException(409, "Identifiant déjà utilisé")
    u = services.create_user(r.cohort, "real", r.username, security.hash_password(r.password), r.consent)
    return dict(token=security.open_session(u["user_id"]), user=services.public_profile(services.get_user(u["user_id"])))


@app.post("/api/auth/login")
def login(r: Credentials):
    with engine.connect() as c:
        u = c.execute(select(users).where(users.c.username == r.username)).mappings().first()
    if not security.check_password(r.password, u["pwd_hash"] if u else security.hash_password("leurre-temps-constant")):
        raise HTTPException(401, "Identifiant ou mot de passe incorrect")
    return dict(token=security.open_session(u["user_id"]), user=services.public_profile(dict(u)))


@app.post("/api/auth/claim")
def claim_legacy(r: Claim):
    """Sécurise un ancien compte (code aléatoire seul, version précédente) avec identifiant + mot de passe."""
    u = services.get_user(r.legacy_code)
    if u["pwd_hash"]:
        raise HTTPException(409, "Ce compte est déjà protégé : connectez-vous")
    with engine.begin() as c:
        if c.execute(select(users.c.user_id).where(users.c.username == r.username)).first():
            raise HTTPException(409, "Identifiant déjà utilisé")
        c.execute(update(users).where(users.c.user_id == u["user_id"])
                  .values(username=r.username, pwd_hash=security.hash_password(r.password)))
    return dict(token=security.open_session(u["user_id"]), user=services.public_profile(services.get_user(u["user_id"])))


@app.post("/api/auth/logout")
def logout(request: Request, user=Depends(current_user)):
    security.close_session(request.headers["authorization"][7:].strip())
    return {"ok": True}


@app.post("/api/auth/password")
def change_password(p: PasswordChange, user=Depends(current_user)):
    if not security.check_password(p.old_password, user["pwd_hash"]):
        raise HTTPException(401, "Mot de passe actuel incorrect")
    with engine.begin() as c:
        c.execute(update(users).where(users.c.user_id == user["user_id"])
                  .values(pwd_hash=security.hash_password(p.new_password)))
    return {"ok": True}


# ------------------------------------------------------------------ profil et consentement
@app.get("/api/me")
def me(user=Depends(current_user)):
    return services.public_profile(user)


@app.post("/api/me/consent")
def consent(c: Consent, user=Depends(current_user)):
    services.set_consent(user["user_id"], c.given)
    return services.public_profile(services.get_user(user["user_id"]))


@app.put("/api/me/preferences")
def preferences(p: Preferences, user=Depends(current_user)):
    services.set_preferences(user["user_id"], p.themes, p.level, p.lang_pref, p.cohort, p.goals,
                             p.resource_types, p.weekly_minutes)
    return services.public_profile(services.get_user(user["user_id"]))


@app.get("/api/me/summary")
def my_summary(user=Depends(current_user)):
    return services.summary(user)


@app.get("/api/me/history")
def my_history(user=Depends(current_user)):
    return services.history(user["user_id"])


@app.get("/api/me/favorites")
def my_favorites(user=Depends(current_user)):
    favs = services.favorite_ids(user["user_id"])
    return [d for d in services.catalog_view(user["user_id"]) if d["item_id"] in favs]


@app.put("/api/me/favorites/{item_id}")
def add_favorite(item_id: str, user=Depends(current_user)):
    services.set_favorite(user["user_id"], item_id, True)
    return {"ok": True}


@app.delete("/api/me/favorites/{item_id}")
def remove_favorite(item_id: str, user=Depends(current_user)):
    services.set_favorite(user["user_id"], item_id, False)
    return {"ok": True}


@app.get("/api/me/export")
def my_export(user=Depends(current_user)):
    return services.export_data(user)


@app.delete("/api/me/history")
def my_reset(user=Depends(current_user)):
    services.reset_history(user["user_id"])
    return {"ok": True}


@app.delete("/api/me")
def my_delete(user=Depends(current_user)):
    services.delete_account(user["user_id"])
    return {"ok": True}


# ------------------------------------------------------------------ catalogue, parcours, quiz
@app.get("/api/themes")
def themes():
    return sorted(set(ENGINE.index.theme.tolist()))


@app.get("/api/options")
def options():
    """Listes fermées de l'onboarding et des filtres (une seule source : config.py et le catalogue)."""
    rows = catalog.active_items()
    insts = sorted({r.get("institution") or r.get("publisher") for r in rows if r.get("institution") or r.get("publisher")})
    return dict(themes=sorted(set(ENGINE.index.theme.tolist())), levels=config.LEVELS, langs=config.LANGS,
                cohorts=config.COHORTS, goals=config.GOALS, formats=config.RESOURCE_FORMATS,
                weekly_minutes=config.WEEKLY_MINUTES, min_themes=config.MIN_THEMES, max_themes=config.MAX_THEMES,
                institutions=insts)


@app.get("/api/catalog")
def catalog_list(q: str = Query("", max_length=80), theme: str = "", level: str = "", lang: str = "",
                 type: str = "", format: str = "", max_duration: int | None = Query(None, ge=1),
                 institution: str = Query("", max_length=80), free: bool | None = None, user=Depends(current_user)):
    return services.catalog_view(user["user_id"], q, theme, level, lang, type, format, max_duration, institution, free)


@app.get("/api/preview")
def preview(theme: str = Query(..., max_length=80), level: str = Query("", max_length=20),
            lang: str = Query("", max_length=5)):
    """Accueil public : trois ressources d'un thème, sans compte et sans rien enregistrer."""
    return services.public_preview(theme, level, lang)


@app.get("/api/preview/paths")
def preview_paths():
    return services.public_paths()


@app.get("/api/items/{item_id}")
def item(item_id: str):
    it = catalog.get_item(item_id)
    if not it:
        raise HTTPException(404, "Ressource inconnue")
    return catalog.public_item(it)            # questions du quiz SANS les réponses


@app.get("/api/me/items/{item_id}")
def item_detail(item_id: str, user=Depends(current_user)):
    """Fiche pédagogique complète avec l'état de l'étudiant et l'étape suivante de ses parcours."""
    return services.item_detail(user, item_id)


@app.get("/api/paths")
def paths(user=Depends(current_user)):
    return [dict(path_id=p["path_id"], title=p["title"], theme=p.get("theme"), description=p.get("description"),
                 **{k: v for k, v in services.path_progress(user, p["path_id"]).items()
                    if k in ("progress", "completed_steps", "total_steps", "current_step", "next_step")})
            for p in services.learning_paths()]


@app.get("/api/paths/{path_id}")
def path_detail(path_id: str, user=Depends(current_user)):
    return services.path_progress(user, path_id)


@app.post("/api/items/{item_id}/quiz")
def quiz(item_id: str, a: QuizAnswer, user=Depends(consenting_user)):
    return services.submit_quiz(user, item_id, a.answers, a.reco_id, a.origin)


@app.get("/api/path")
def path(theme: str, user=Depends(current_user)):
    if theme not in set(ENGINE.index.theme.tolist()):
        raise HTTPException(404, "Thème inconnu")
    return services.learning_path(user, theme)


# ------------------------------------------------------------------ recommandation et feedback
@app.get("/recommend/{user_id}")
def recommend(request: Request, user_id: str, k: int = Query(10, ge=1, le=30), user=Depends(consenting_user)):
    same_user(user, user_id)
    out = services.recommend(user, k)
    request.state.cached = out["cached"]          # lu par le middleware de latence
    return JSONResponse(out)                      # V3.3 : que des types JSON simples, pas de conversion à refaire


@app.post("/feedback")
def feedback(f: Feedback, user=Depends(consenting_user)):
    if f.user_id and f.user_id != user["user_id"]:
        raise HTTPException(403, "Accès refusé aux données d'un autre utilisateur")
    value = services.validate_value(f.type, f.value)
    return services.record_event(user, f.item_id, f.type, value, f.reco_id, f.origin)


@app.get("/health")
def health():
    return {"status": "ok", "version": "3.3", "model": ENGINE.version("real"),
            "models": {s: ENGINE.version(s) for s in config.TRAINABLE_SOURCES},
            "diagnostic": MODEL_STATUS, "catalog_version": ENGINE.catalog_version,
            "items": len(ENGINE.index.ids), "database": URL.split(":")[0].split("+")[0],
            "embeddings": ENGINE.index.embedding_name, "runtime": config.RUNTIME,
            "admin_enabled": bool(config.ADMIN_TOKEN)}


# ------------------------------------------------------------------ pages
from .admin import router as admin_router  # noqa: E402  (après la définition de reload_engine)

app.include_router(admin_router)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index():
    return FileResponse("static/index.html")


@app.get("/admin")
def admin_page():
    return FileResponse("static/admin.html")
