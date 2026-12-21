"""Règles de feedback centralisées (problème 6).

Les MÊMES fonctions servent à l'inférence en ligne (services.history_state), à l'entraînement
(etl.positive_sequences) et aux métriques en ligne (analytics) : un étudiant qui note 1 puis 5 une
ressource l'apprécie partout ; un étudiant qui note 5 puis 1 ne l'apprécie plus nulle part.

Règles
- La DERNIÈRE note d'une ressource fait foi (l'étudiant peut changer d'avis).
- Interaction positive : clic, complétion, ou note >= 4.
- Une ressource dont la dernière note est <= 2 est « rejetée » : elle sort de l'historique positif
  (profil et séquences SASRec), même si elle avait été cliquée ou terminée.
- Une note de 3 est neutre : elle ne rend pas la ressource positive et ne l'annule pas.
- Les expositions (ressource affichée) et le temps passé ne sont jamais des signaux positifs.
"""
from __future__ import annotations

from collections.abc import Iterable

POSITIVE_TYPES = ("click", "complete")
POSITIVE_RATING = 4
NEGATIVE_RATING = 2
CONSULTED_TYPES = ("click", "dwell", "complete", "rating", "quiz")


def last_ratings(events: Iterable[dict]) -> dict[str, float]:
    """Dernière note de chaque ressource. Les événements doivent être triés par date."""
    out: dict[str, float] = {}
    for e in events:
        if e["type"] == "rating" and e.get("value") is not None:
            out[e["item_id"]] = float(e["value"])
    return out


def rejected_items(events: list[dict]) -> set[str]:
    return {i for i, v in last_ratings(events).items() if v <= NEGATIVE_RATING}


def is_positive(event: dict) -> bool:
    if event["type"] in POSITIVE_TYPES:
        return True
    return event["type"] == "rating" and (event.get("value") or 0) >= POSITIVE_RATING


def positive_sequence(events: list[dict]) -> list[str]:
    """Ressources appréciées, dans l'ordre de leur PREMIÈRE interaction positive, sans doublon,
    sans les ressources rejetées. `events` : les événements d'UN étudiant, triés par date."""
    rejected = rejected_items(events)
    seq = [e["item_id"] for e in events if is_positive(e) and e["item_id"] not in rejected]
    return list(dict.fromkeys(seq))


def consulted_items(events: list[dict]) -> set[str]:
    return {e["item_id"] for e in events if e["type"] in CONSULTED_TYPES}
