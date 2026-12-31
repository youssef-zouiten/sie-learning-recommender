"""Base de données (SQLite en local, PostgreSQL Neon en production via DATABASE_URL).

Tables métier
- users            comptes pseudonymes (identifiant choisi, mot de passe haché), cohorte, groupe A/B,
                   consentement, préférences, provenance (real / simulation / test / legacy)
- sessions         jetons de connexion (seul le hachage SHA-256 est stocké)
- items            catalogue de ressources (actives ou retirées, jamais supprimées)
- events           traces horodatées : exposure, click, dwell, rating, complete, quiz
- reco_logs        chaque liste servie (bras A/B, modèle, lambda, Top-K, latence)
- favorites        ressources mises de côté par l'étudiant

Tables MLOps
- etl_runs         historique des cycles ETL
- dataset_versions instantanés versionnés et pseudonymisés (événements, catalogue)
- model_registry   registre des modèles : checkpoint (octets), métriques, statut, provenance
- locks            verrou anti-entraînements simultanés
- erasures         journal anonyme des effacements (pour savoir si un modèle a été entraîné avant)
- settings         paramètres modifiables en direct (lambda MMR, clé de pseudonymisation)

La fonction migrate() ajoute les colonnes et tables manquantes sans rien supprimer :
les anciennes lignes reçoivent la provenance « legacy » (origine non vérifiée).
"""
import os
import time

from sqlalchemy import (Column, Float, Integer, LargeBinary, MetaData, String, Table, Text, create_engine,
                        event, inspect, text)

from .config import DATABASE_URL


def _normalise_url(url: str) -> str:
    # Neon / Render donnent « postgres://… » : on force le pilote psycopg2 installé.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix):]
    return url


URL = _normalise_url(DATABASE_URL)
if URL.startswith("sqlite"):
    engine = create_engine(URL, pool_pre_ping=True, future=True)
else:
    # Neon : connexions fermées après inactivité (scale-to-zero) -> pre_ping + recyclage ; petit pool
    # (une seule instance Render gratuite). SSL : garder « sslmode=require » dans DATABASE_URL.
    # V3.3 (latence) : LIFO = on reprend toujours la connexion la plus récemment utilisée. En FIFO, les requêtes
    # tournaient sur toutes les connexions du pool et tombaient sur des connexions expirées à rouvrir (TLS +
    # authentification). pre_ping détecte déjà les connexions coupées par Neon : le recyclage peut être plus long.
    # keepalives / tcp_user_timeout : une connexion coupée sans prévenir est détectée en 10 s, pas en minutes.
    engine = create_engine(URL, pool_pre_ping=True, future=True, pool_size=int(os.environ.get("DB_POOL_SIZE", "5")),
                           max_overflow=5, pool_recycle=1800, pool_use_lifo=True,
                           connect_args=dict(keepalives=1, keepalives_idle=30, keepalives_interval=10,
                                             keepalives_count=3, tcp_user_timeout=10000))
if URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA journal_mode=WAL")

meta = MetaData()

users = Table(
    "users", meta,
    Column("user_id", String(32), primary_key=True),        # pseudonyme aléatoire interne
    Column("username", String(40), unique=True),            # identifiant de connexion choisi (pas le nom réel)
    Column("pwd_hash", Text),
    Column("cohort", String(4)),
    Column("ab_group", String(1)),
    Column("consent_at", Float),
    Column("consent_version", String(16)),
    Column("themes", Text),
    Column("level", String(16)),
    Column("lang_pref", String(8)),
    Column("goals", Text),                                   # objectifs d'apprentissage (onboarding V3)
    Column("resource_types", Text),                          # formats préférés (cours, article, …)
    Column("weekly_minutes", Integer),                       # temps disponible par semaine
    Column("onboarded_at", Float),
    Column("created_at", Float),
    Column("source", String(12), index=True),
)
sessions = Table(
    "sessions", meta,
    Column("token_hash", String(64), primary_key=True),
    Column("user_id", String(32), index=True),
    Column("created_at", Float),
    Column("expires_at", Float),
)
items = Table(
    "items", meta,
    Column("item_id", String(16), primary_key=True),
    Column("title", Text), Column("description", Text), Column("url", Text),
    Column("type", Text), Column("lang", String(4)), Column("theme", String(64)),
    Column("level", String(16)), Column("duration_min", Integer), Column("keywords", Text),
    Column("quiz", Text), Column("added_at", Float),
    Column("active", Integer), Column("updated_at", Float),
    # métadonnées scientifiques et pédagogiques (catalogue V3) ; NULL quand l'information est inconnue
    Column("subtheme", Text), Column("publisher", Text), Column("institution", Text), Column("authors", Text),
    Column("publication_year", Integer), Column("format", String(24)), Column("prerequisites", Text),
    Column("learning_objectives", Text), Column("skills", Text), Column("practical_activity", Text),
    Column("scientific_reference", Text), Column("doi", Text), Column("peer_reviewed", Integer),
    Column("link_is_preprint", Integer), Column("free_access", Integer), Column("requires_registration", Integer),
    Column("last_verified", String(16)), Column("verified_by", Text), Column("source_quality", String(2)),
    Column("path_step", Integer), Column("retired_reason", Text),
    Column("managed_by", String(8)),                         # csv (fichier versionné) ou admin (interface)
)
events = Table(
    "events", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("ts", Float, index=True), Column("user_id", String(32), index=True),
    Column("item_id", String(16)), Column("type", String(16)),
    Column("value", Float), Column("position", Integer), Column("reco_id", String(32), index=True),
    Column("ab_group", String(1)),
    Column("source", String(12), index=True),
    Column("origin", String(16)),                            # reco / catalog / path / favorites
)
reco_logs = Table(
    "reco_logs", meta,
    Column("reco_id", String(32), primary_key=True), Column("ts", Float, index=True),
    Column("user_id", String(32), index=True), Column("ab_group", String(1)), Column("model", String(64)),
    Column("lam", Float), Column("latency_ms", Float), Column("cached", Integer), Column("items", Text),
    Column("k", Integer), Column("source", String(12), index=True),
    Column("inference_ms", Float), Column("db_ms", Float),   # décomposition de la latence (V3)
)
favorites = Table(
    "favorites", meta,
    Column("user_id", String(32), primary_key=True), Column("item_id", String(16), primary_key=True),
    Column("created_at", Float),
)
etl_runs = Table(
    "etl_runs", meta,
    Column("id", Integer, primary_key=True, autoincrement=True), Column("started", Float),
    Column("finished", Float), Column("status", String(16)), Column("n_events", Integer),
    Column("model_version", String(48)), Column("details", Text),
    Column("source", String(12)), Column("dataset_version", String(48)), Column("trigger", String(16)),
)
dataset_versions = Table(
    "dataset_versions", meta,
    Column("version", String(48), primary_key=True), Column("created_at", Float),
    Column("source", String(12)), Column("kind", String(12)),          # events / catalog
    Column("n_rows", Integer), Column("n_users", Integer), Column("sha256", String(64)),
    Column("quality", Text), Column("blob", LargeBinary),               # CSV gzip pseudonymisé
)
model_registry = Table(
    "model_registry", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("version", String(48), unique=True), Column("source", String(12)),
    Column("status", String(12)),                  # published / candidate / rejected / archived
    Column("created_at", Float), Column("published_at", Float),
    Column("dataset_version", String(48)), Column("catalog_version", String(16)),
    Column("arch", Text), Column("vocab", Text), Column("metrics", Text), Column("notes", Text),
    Column("sha256", String(64)), Column("blob", LargeBinary),
)
locks = Table(
    "locks", meta,
    Column("name", String(32), primary_key=True), Column("acquired_at", Float), Column("owner", String(64)),
)
erasures = Table(                                   # journal des effacements, SANS identifiant d'étudiant
    "erasures", meta,
    Column("id", Integer, primary_key=True, autoincrement=True), Column("ts", Float),
    Column("kind", String(40)), Column("source", String(12)), Column("snapshots_purged", Integer),
)
settings = Table("settings", meta, Column("key", String(32), primary_key=True), Column("value", Text))

# Valeur donnée aux anciennes lignes lors de la migration (colonne -> valeur).
BACKFILL = {
    ("users", "source"): "legacy", ("events", "source"): "legacy", ("reco_logs", "source"): "legacy",
    ("items", "active"): 1, ("items", "managed_by"): "csv", ("events", "origin"): "reco", ("etl_runs", "source"): "legacy",
}


# Colonnes élargies en V3 (ex. « documentation officielle » > 16 caractères). L'élargissement d'un
# VARCHAR en TEXT est sans perte sur PostgreSQL ; SQLite n'impose pas de longueur.
WIDEN = {("items", "type"): "TEXT"}


def migrate() -> list[str]:
    """Crée les tables manquantes et ajoute les colonnes manquantes (ALTER TABLE ADD COLUMN).
    Ne supprime ni ne modifie aucune donnée existante, sauf le remplissage des nouvelles colonnes."""
    import os
    if URL.startswith("sqlite"):
        os.makedirs("data", exist_ok=True)
    meta.create_all(engine)
    done = []
    insp = inspect(engine)
    with engine.begin() as c:
        for table in meta.sorted_tables:
            existing = {col["name"] for col in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in existing:
                    continue
                col_type = col.type.compile(dialect=engine.dialect)
                c.execute(text(f'ALTER TABLE {table.name} ADD COLUMN {col.name} {col_type}'))
                done.append(f"{table.name}.{col.name}")
        if not URL.startswith("sqlite"):
            for (tname, cname), new_type in WIDEN.items():
                col = next((x for x in insp.get_columns(tname) if x["name"] == cname), None)
                if col is not None and getattr(col["type"], "length", None):
                    c.execute(text(f"ALTER TABLE {tname} ALTER COLUMN {cname} TYPE {new_type}"))
                    done.append(f"{tname}.{cname} élargie en {new_type}")
        # index utiles sur les colonnes ajoutées (create_all ne les crée pas sur une table existante)
        c.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ux_users_username ON users (username)"))
        for tname, cname in (("events", "source"), ("events", "reco_id"), ("reco_logs", "source"),
                             ("reco_logs", "user_id"), ("users", "source")):
            c.execute(text(f"CREATE INDEX IF NOT EXISTS ix_{tname}_{cname}_m ON {tname} ({cname})"))
        for (tname, cname), value in BACKFILL.items():
            res = c.execute(text(f"UPDATE {tname} SET {cname} = :v WHERE {cname} IS NULL"), {"v": value})
            if res.rowcount:
                done.append(f"{tname}.{cname} := {value!r} ({res.rowcount} lignes)")
    return done


def now() -> float:
    return time.time()
