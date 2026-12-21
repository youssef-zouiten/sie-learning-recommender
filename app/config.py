"""Paramètres de la plateforme, lus dans les variables d'environnement.

Aucun secret n'est écrit dans le code : ADMIN_TOKEN et DATABASE_URL sont fournis par Render
(onglet Environment). Sans ADMIN_TOKEN, l'espace administrateur est simplement désactivé.
"""
import os

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///data/platform.db")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")          # pas de valeur par défaut
CATALOG_CSV = os.environ.get("CATALOG_CSV", "data/catalog.csv")
OFFLINE_CSV = os.environ.get("OFFLINE_CSV", "data/offline_metrics.csv")
WAREHOUSE_DIR = os.environ.get("WAREHOUSE_DIR", "warehouse")
# Copie locale des instantanés : désactivée par défaut (le disque Render est éphémère et une copie
# hors base compliquerait l'effacement). Les instantanés restent versionnés dans la base.
WAREHOUSE_LOCAL_COPY = os.environ.get("WAREHOUSE_LOCAL_COPY", "0") == "1"
LEARNING_PATHS_JSON = os.environ.get("LEARNING_PATHS_JSON", "data/learning_paths.json")
# Embeddings pré-calculés hors ligne (ex. Sentence Transformers sur Colab) ; vide = TF-IDF + LSA
EMBEDDINGS_FILE = os.environ.get("EMBEDDINGS_FILE", "")
# Environnement d'exécution, affiché à côté des latences (Render définit RENDER=true)
RUNTIME = "render" if os.environ.get("RENDER") else os.environ.get("RUNTIME_LABEL", "local")

# V3.1 : le réentraînement SASRec dans le processus web dépasse 512 Mo (mesure du 21/12/2026,
# docs/RAPPORT_MEMOIRE_RENDER.md). Sur Render il est donc désactivé par défaut ; l'entraînement se fait avec
# scripts/retrain_offline.py contre la même base, puis POST /admin/models/reload. INPROCESS_RETRAIN=1 le réactive
# (instance avec plus de mémoire).
INPROCESS_RETRAIN = os.environ.get("INPROCESS_RETRAIN", "0" if RUNTIME == "render" else "1") == "1"
ETL_EVERY_S = int(os.environ.get("ETL_EVERY_S", "1800"))  # période du ré-entraînement automatique
ETL_ENABLED = os.environ.get("ETL_ENABLED", "1") == "1"

SESSION_DAYS = int(os.environ.get("SESSION_DAYS", "7"))
RATE_LIMIT_PER_MIN = int(os.environ.get("RATE_LIMIT_PER_MIN", "240"))       # requêtes / minute / IP
AUTH_LIMIT_PER_MIN = int(os.environ.get("AUTH_LIMIT_PER_MIN", "10"))        # connexions / minute / IP

CACHE_TTL_S = 600
DEFAULT_LAMBDA = 0.7

# Provenance des données : jamais mélangées dans les indicateurs.
SOURCES = ("real", "simulation", "test", "legacy")
TRAINABLE_SOURCES = ("real", "simulation")

LEVELS = ("débutant", "intermédiaire", "avancé")
LANGS = ("fr", "en", "ar")
COHORTS = ("TN", "TA")
CONSENT_VERSION = "2026-12-v3"

# Onboarding V3 (problème 5)
MIN_THEMES, MAX_THEMES = 3, 5
GOALS = ("comprendre les bases", "préparer un projet", "approfondir la recherche", "préparer un examen",
         "se former à un outil")
RESOURCE_FORMATS = ("cours", "article", "livre", "documentation", "tutoriel", "données et code", "texte officiel")
WEEKLY_MINUTES = (60, 120, 240, 480)

# Objectifs de la collecte réelle (énoncé) : servent seulement à afficher la progression
TARGET_STUDENTS = (20, 30)
TARGET_INTERACTIONS = (150, 250)
