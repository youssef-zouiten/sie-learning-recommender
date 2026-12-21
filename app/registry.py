"""Registre des modèles (Model Registry) stocké dans la base PostgreSQL Neon.

Pourquoi en base ? Le disque d'un service Render gratuit est effacé à chaque redémarrage ou
redéploiement : un fichier models/*.pt disparaît, d'où l'ancien « semantic-only » permanent.
Le checkpoint (quelques centaines de Ko) est donc enregistré en octets dans model_registry.

Statuts : candidate (évalué, pas encore servi) · published (servi) · rejected (n'a pas passé la
validation) · archived (ancien modèle publié, disponible pour un rollback).
La publication est atomique : dans UNE transaction, l'ancien modèle passe en archived et le
nouveau en published. Il y a au plus un modèle publié par provenance.
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import time

from sqlalchemy import insert, select, update

from .db import engine, model_registry

log = logging.getLogger("sie.registry")
MIN_COVERAGE = 0.5          # part minimale du catalogue actif connue du modèle pour le servir


def serialize(net, vocab: dict, arch: dict) -> bytes:
    import torch
    buffer = io.BytesIO()
    torch.save(dict(state_dict=net.state_dict(), vocab=vocab, arch=arch), buffer)
    return buffer.getvalue()


def deserialize(blob: bytes):
    import torch
    from .seqmodel import SeqRec
    ck = torch.load(io.BytesIO(blob), map_location="cpu", weights_only=True)
    net = SeqRec(len(ck["vocab"]) + 1, **ck["arch"])
    net.load_state_dict(ck["state_dict"])
    net.eval()
    return net, ck["vocab"], ck["arch"]


def register(version, source, status, blob, vocab, arch, metrics, dataset_version, catalog_version, notes=""):
    """Enregistre un modèle évalué. S'il est « published », la bascule est atomique."""
    now = time.time()
    row = dict(version=version, source=source, status="candidate", created_at=now,
               dataset_version=dataset_version, catalog_version=catalog_version,
               arch=json.dumps(arch), vocab=json.dumps(vocab), metrics=json.dumps(metrics), notes=notes,
               sha256=hashlib.sha256(blob).hexdigest() if blob else None, blob=blob)
    with engine.begin() as c:
        model_id = c.execute(insert(model_registry).values(**row)).inserted_primary_key[0]
        if status == "published":
            _publish(c, model_id, source, now)
        elif status != "candidate":
            c.execute(update(model_registry).where(model_registry.c.id == model_id).values(status=status))
    return model_id


def _publish(c, model_id, source, now):
    c.execute(update(model_registry)
              .where(model_registry.c.source == source, model_registry.c.status == "published")
              .values(status="archived"))
    c.execute(update(model_registry).where(model_registry.c.id == model_id)
              .values(status="published", published_at=now))


def activate(model_id: int) -> dict:
    """Rollback / promotion : republie un modèle archivé ou candidat (jamais un modèle rejeté)."""
    with engine.begin() as c:
        row = c.execute(select(model_registry.c.id, model_registry.c.source, model_registry.c.status)
                        .where(model_registry.c.id == model_id)).mappings().first()
        if not row:
            raise ValueError("modèle inconnu")
        if row["status"] == "rejected":
            raise ValueError("un modèle rejeté par la validation ne peut pas être publié")
        _publish(c, model_id, row["source"], time.time())
    return dict(row)


def deactivate(source: str):
    """Retour au mode sémantique seul pour une provenance (le modèle publié passe en archived)."""
    with engine.begin() as c:
        c.execute(update(model_registry)
                  .where(model_registry.c.source == source, model_registry.c.status == "published")
                  .values(status="archived"))


def published(source: str) -> dict | None:
    with engine.connect() as c:
        row = c.execute(select(model_registry).where(model_registry.c.source == source,
                                                     model_registry.c.status == "published")
                        .order_by(model_registry.c.published_at.desc())).mappings().first()
    return dict(row) if row else None


def listing() -> list[dict]:
    cols = [c for c in model_registry.c if c.name not in ("blob", "vocab")]
    with engine.connect() as c:
        rows = [dict(r) for r in c.execute(select(*cols).order_by(model_registry.c.id.desc())).mappings()]
    for r in rows:
        r["metrics"] = json.loads(r["metrics"] or "{}")
        r["metrics"]["n_trained_items"] = len(r["metrics"].pop("trained_items", []) or [])
        r["arch"] = json.loads(r["arch"] or "{}")
    return rows


def load_for_serving(source: str, catalog_ids: list[str]):
    """Charge le modèle publié d'une provenance après trois contrôles :
    1. empreinte SHA-256 du checkpoint ; 2. désérialisation ; 3. compatibilité vocabulaire / catalogue.
    Renvoie (SeqModel | None, message de diagnostic)."""
    from .recommender import SeqModel
    row = published(source)
    if row is None:
        return None, f"aucun modèle publié pour la provenance « {source} »"
    if not row["blob"] or hashlib.sha256(row["blob"]).hexdigest() != row["sha256"]:
        return None, f"{row['version']} : checkpoint absent ou corrompu (SHA-256 différent)"
    try:
        net, vocab, _ = deserialize(row["blob"])
    except Exception as e:  # noqa: BLE001
        return None, f"{row['version']} : échec du chargement ({e!r})"
    metrics = json.loads(row["metrics"] or "{}")
    # Ressources réellement vues à l'entraînement (modèles V3). Les modèles V2 n'ont pas cette liste :
    # on retombe sur le vocabulaire, ce qui est signalé dans le diagnostic.
    trained = set(metrics["trained_items"]) if "trained_items" in metrics else None
    known_set = trained if trained is not None else set(vocab)
    known = sum(1 for i in catalog_ids if i in known_set and i in vocab)
    coverage = known / max(len(catalog_ids), 1)
    if coverage < MIN_COVERAGE:
        return None, (f"{row['version']} : seulement {coverage:.0%} du catalogue actif vu à l'entraînement "
                      f"(minimum {MIN_COVERAGE:.0%}) : modèle incompatible avec ce catalogue, réentraînement requis")
    model = SeqModel(net=net, vocab=vocab, version=row["version"], source=source,
                     beta=float(metrics.get("beta", 0.7)), coverage=coverage, trained_items=trained,
                     meta=dict(id=row["id"], dataset_version=row["dataset_version"], metrics=metrics))
    note = "" if trained is not None else " ; ancien modèle sans liste d'items entraînés"
    return model, f"{row['version']} chargé ({coverage:.0%} du catalogue vu à l'entraînement{note})"
