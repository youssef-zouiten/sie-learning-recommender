"""Catalogue de ressources : synchronisation CSV -> base, migration V2 -> V3, version, accès.

Règles de migration (problème 7) :
- une ressource retirée du CSV n'est jamais supprimée (l'historique y fait référence) : elle passe à
  active = 0, garde son identifiant et n'est plus recommandée ;
- un identifiant n'est JAMAIS réutilisé pour une autre ressource : si le CSV propose, sous un
  identifiant déjà connu, une URL d'un autre site, la ligne est refusée et signalée ;
- un identifiant listé dans data/retired_items.csv ne peut pas revenir dans le catalogue actif.

Le CSV V3 utilise des noms explicites (resource_type, language, source) ; la base garde les noms
historiques (type, lang, publisher) pour ne casser ni les anciennes traces ni l'API.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from urllib.parse import urlparse

import pandas as pd
from sqlalchemy import insert, select, update

from . import config
from .db import engine, items

log = logging.getLogger("sie.catalog")

# colonne CSV V3 -> colonne de la table items
CSV_TO_DB = {"resource_type": "type", "language": "lang", "source": "publisher"}
CONTENT_COLUMNS = ["title", "description", "url", "type", "lang", "theme", "level", "duration_min",
                   "keywords", "quiz"]
META_COLUMNS = ["subtheme", "publisher", "institution", "authors", "publication_year", "format", "prerequisites",
                "learning_objectives", "skills", "practical_activity", "scientific_reference", "doi",
                "peer_reviewed", "link_is_preprint", "free_access", "requires_registration", "last_verified",
                "verified_by", "source_quality", "path_step"]
BOOL_COLUMNS = {"peer_reviewed", "link_is_preprint", "free_access", "requires_registration"}
INT_COLUMNS = {"publication_year", "path_step", "duration_min"}

# Famille de format, utilisée pour les filtres et pour la diversité des listes
FORMATS = (("prépublication", "article"), ("article", "article"), ("actes", "article"), ("revue", "article"),
           ("mooc", "cours"), ("cours", "cours"), ("livre blanc", "article"), ("livre", "livre"), ("documentation", "documentation"),
           ("tutoriel", "tutoriel"), ("guide", "tutoriel"), ("jeu de données", "données et code"),
           ("dépôt", "données et code"), ("texte", "texte officiel"), ("rapport", "texte officiel"))


def format_of(resource_type: str | None) -> str:
    t = (resource_type or "").lower()
    return next((f for key, f in FORMATS if t.startswith(key)), "autre")


def _host(url: str | None) -> str:
    return urlparse(url or "").netloc.lower().removeprefix("www.")


def same_resource(old_url: str | None, new_url: str | None) -> bool:
    """Deux URL désignent la même ressource si elles sont sur le même site (www. ignoré).
    Un déplacement de page sur le même site est accepté ; un autre site est refusé."""
    return bool(old_url) and _host(old_url) == _host(new_url)


def catalog_version(rows: list[dict]) -> str:
    """Empreinte du contenu du catalogue actif : change dès qu'une ressource change."""
    h = hashlib.sha256()
    for r in sorted(rows, key=lambda r: r["item_id"]):
        h.update(json.dumps([r["item_id"]] + [str(r.get(c, "")) for c in CONTENT_COLUMNS],
                            ensure_ascii=False).encode())
    return h.hexdigest()[:12]


def _clean_value(col: str, v):
    if v is None or (isinstance(v, float) and pd.isna(v)) or v == "":
        return None
    if col in BOOL_COLUMNS:
        return int(str(v).lower() in ("true", "1", "oui"))
    if col in INT_COLUMNS:
        return int(float(v))
    return v


def read_csv(path: str) -> list[dict]:
    """Lit un CSV V2 ou V3 et renvoie des lignes au format de la table items."""
    df = pd.read_csv(path).rename(columns=CSV_TO_DB).drop_duplicates("item_id")
    rows = []
    for rec in df.to_dict("records"):
        row = {col: _clean_value(col, rec.get(col)) for col in CONTENT_COLUMNS + META_COLUMNS}
        row["item_id"] = rec["item_id"]
        row["duration_min"] = row["duration_min"] or 0
        row["format"] = format_of(row["type"])
        for col in ("description", "keywords", "quiz"):
            row[col] = row[col] or ""
        rows.append(row)
    return rows


def retired_ids(path: str | None = None) -> dict[str, str]:
    path = path or os.path.join(os.path.dirname(config.CATALOG_CSV), "retired_items.csv")
    if not os.path.exists(path):
        return {}
    df = pd.read_csv(path)
    reasons = df["reason"] if "reason" in df else pd.Series([""] * len(df))
    return dict(zip(df.item_id, reasons.fillna("")))


def sync_from_csv(path: str = config.CATALOG_CSV, retired_path: str | None = None) -> dict:
    wanted = {r["item_id"]: r for r in read_csv(path)}
    retired = retired_ids(retired_path)
    now = time.time()
    report = dict(added=0, updated=0, retired=0, refused=[], active=0)
    accepted = set()
    with engine.begin() as c:
        current = {r["item_id"]: dict(r) for r in c.execute(select(items)).mappings()}
        for item_id, row in wanted.items():
            old = current.get(item_id)
            if old is not None and old.get("managed_by") == "admin":
                accepted.add(item_id)              # modifiée dans l'admin : le CSV ne l'écrase pas
                continue
            if item_id in retired:
                report["refused"].append(f"{item_id} : identifiant retiré ({retired[item_id]}), non réutilisable")
                continue
            if old is not None and not same_resource(old["url"], row["url"]):
                report["refused"].append(f"{item_id} : URL d'un autre site que la ressource historique "
                                         f"({old['url']}) : créer un nouvel identifiant")
                continue
            accepted.add(item_id)
            if old is None:
                c.execute(insert(items).values(added_at=now, updated_at=now, active=1, managed_by="csv", **row))
                report["added"] += 1
            elif any(str(old.get(col)) != str(row[col]) for col in CONTENT_COLUMNS + META_COLUMNS) \
                    or old.get("active") != 1:
                c.execute(update(items).where(items.c.item_id == item_id)
                          .values(active=1, updated_at=now, retired_reason=None, **{k: v for k, v in row.items() if k != "item_id"}))
                report["updated"] += 1
        for item_id, old in current.items():
            if item_id not in accepted and old.get("active") != 0 and old.get("managed_by") != "admin":
                reason = retired.get(item_id) or "absente du catalogue courant"
                c.execute(update(items).where(items.c.item_id == item_id)
                          .values(active=0, updated_at=now, retired_reason=reason))
                report["retired"] += 1
    report["active"] = len(accepted)
    for message in report["refused"]:
        log.warning("Catalogue : ligne refusée — %s", message)
    return report


def upsert_admin(row: dict) -> str:
    """Ajout ou modification depuis l'admin. Mêmes règles d'identité que le CSV ; la ressource passe
    en gestion « admin » (le CSV ne l'écrase plus) : exporter le catalogue pour la rendre durable."""
    row = {k: _clean_value(k, row.get(k)) for k in CONTENT_COLUMNS + META_COLUMNS} | {"item_id": row["item_id"]}
    row["format"] = format_of(row["type"])
    row["duration_min"] = row["duration_min"] or 0
    for col in ("description", "keywords", "quiz"):
        row[col] = row[col] or ""
    if row["item_id"] in retired_ids():
        raise ValueError("identifiant retiré : non réutilisable")
    old = get_item(row["item_id"], active_only=False)
    now = time.time()
    with engine.begin() as c:
        if old is None:
            c.execute(insert(items).values(added_at=now, updated_at=now, active=1, managed_by="admin", **row))
            return "added"
        if not same_resource(old["url"], row["url"]):
            raise ValueError("cet identifiant désigne une autre ressource (autre site) : choisir un nouvel identifiant")
        values = {k: v for k, v in row.items() if k != "item_id"}
        c.execute(update(items).where(items.c.item_id == row["item_id"])
                  .values(updated_at=now, managed_by="admin", **values))
    return "updated"


def set_active(item_id: str, active: bool, reason: str | None = None):
    with engine.begin() as c:
        res = c.execute(update(items).where(items.c.item_id == item_id).values(
            active=int(active), managed_by="admin", updated_at=time.time(),
            retired_reason=None if active else (reason or "désactivée par l'administrateur")))
    if not res.rowcount:
        raise ValueError("ressource inconnue")


def export_rows() -> pd.DataFrame:
    """Catalogue complet au format CSV V3 (actives et retirées), pour le versionner dans Git."""
    df = pd.DataFrame(all_items()).rename(columns={v: k for k, v in CSV_TO_DB.items()})
    return df.drop(columns=["added_at", "updated_at"], errors="ignore")


def active_items() -> list[dict]:
    with engine.connect() as c:
        return [dict(r) for r in c.execute(select(items).where(items.c.active == 1).order_by(items.c.item_id)).mappings()]


def all_items() -> list[dict]:
    with engine.connect() as c:
        return [dict(r) for r in c.execute(select(items).order_by(items.c.item_id)).mappings()]


def get_item(item_id: str, active_only: bool = True) -> dict | None:
    q = select(items).where(items.c.item_id == item_id)
    if active_only:
        q = q.where(items.c.active == 1)
    with engine.connect() as c:
        row = c.execute(q).mappings().first()
    return dict(row) if row else None


def quiz_of(item: dict) -> list[dict]:
    return json.loads(item["quiz"]) if item.get("quiz") else []


# ------------------------------------------------------------------ fiches gardées en mémoire (V3.3)
_CARDS: dict[str, dict] = {}


def set_cards(rows: list[dict]):
    """Prépare une fois les fiches affichées dans les recommandations (sans quiz). Appelée par
    reload_engine(), donc à chaque changement de catalogue : mêmes lignes que l'index du moteur."""
    global _CARDS
    _CARDS = {r["item_id"]: _card(r) for r in rows}


def _card(row: dict) -> dict:
    d = public_item(row)
    d.pop("quiz")
    return d


def card(item_id: str) -> dict:
    """Fiche d'une ressource recommandée ; relue en base si le catalogue vient tout juste de changer."""
    d = _CARDS.get(item_id)
    return d if d is not None else _card(get_item(item_id, active_only=False))


PUBLIC_FIELDS = ["item_id", "title", "description", "url", "type", "lang", "theme", "level", "duration_min",
                 "keywords"] + META_COLUMNS


def public_item(item: dict) -> dict:
    """Version envoyée au navigateur : les questions du quiz SANS les bonnes réponses."""
    out = {k: item.get(k) for k in PUBLIC_FIELDS}
    for k in BOOL_COLUMNS:
        out[k] = None if out[k] is None else bool(out[k])
    out["format"] = out["format"] or format_of(out["type"])
    out["active"] = bool(item.get("active", 1))
    out["retired_reason"] = item.get("retired_reason")
    out["quiz"] = [{"q": q["q"], "choices": q["choices"]} for q in quiz_of(item)]
    out["has_quiz"] = bool(out["quiz"])
    return out
