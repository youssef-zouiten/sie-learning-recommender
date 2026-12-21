"""Agents synthétiques (personas d'apprenants) pour démontrer le fonctionnement technique.

Toutes leurs données portent la provenance « simulation » : elles n'apparaissent jamais dans les
indicateurs des vrais étudiants, et un SASRec entraîné dessus ne sert que les agents simulés.
Hypothèses de comportement (codées ici, donc NON observées) :
- chaque agent préfère 3 à 5 thèmes (comme l'onboarding V3) ;
- il suit un parcours ordonné dans chaque thème (débutant -> avancé) : la « prochaine étape » de son
  parcours est beaucoup plus souvent ouverte que les autres ressources du thème ;
- biais de position : les premières ressources de la liste sont plus souvent ouvertes.
La dépendance à l'ordre est volontaire : elle permet de vérifier que la chaîne SASRec fonctionne
techniquement. Les résultats obtenus ne valident rien sur de vrais étudiants.
"""
from __future__ import annotations

import random

from . import catalog, services
from .recommender import ENGINE

LEVEL = {"débutant": 0, "intermédiaire": 1, "avancé": 2}


def theme_paths() -> dict[str, list[str]]:
    """Parcours de référence de chaque thème : niveau croissant puis identifiant."""
    paths: dict[str, list] = {}
    for it in catalog.active_items():
        paths.setdefault(it["theme"], []).append((LEVEL.get(it["level"], 1), it["item_id"]))
    return {t: [i for _, i in sorted(v)] for t, v in paths.items()}


def run(n_users: int = 20, sessions: int = 3, seed: int = 0) -> dict:
    rng = random.Random(seed)
    themes = sorted(set(ENGINE.index.theme.tolist()))
    paths = theme_paths()
    quiz_items = {i["item_id"]: len(catalog.quiz_of(i)) for i in catalog.active_items()}
    stats = dict(users=0, lists=0, clicks=0, completions=0, quizzes=0, ratings=0)
    latencies = []
    for _ in range(n_users):
        u = services.create_user(rng.choice(["TN", "TN", "TA"]), "simulation", consent=True)
        favourite = rng.sample(themes, rng.randint(3, 5))
        services.set_preferences(u["user_id"], favourite, rng.choice(["débutant", "intermédiaire", "avancé"]),
                                 rng.choice(["fr", "fr", "en", "ar"]))
        user = services.get_user(u["user_id"])
        done: set = set()
        stats["users"] += 1
        for _ in range(sessions):
            reco = services.recommend(user, 10)
            latencies.append(reco["latency_ms"])
            stats["lists"] += 1
            for it in reco["items"]:
                likes = it["theme"] in favourite
                path = paths.get(it["theme"], [])
                next_step = next((i for i in path if i not in done), None)
                if likes and it["item_id"] == next_step:
                    p_click = 0.9
                else:
                    p_click = (0.25 if likes else 0.08) * (1 - 0.05 * it["position"])
                if rng.random() > p_click:
                    continue
                rid, iid = reco["reco_id"], it["item_id"]
                services.record_event(user, iid, "click", None, rid)
                services.record_event(user, iid, "dwell", round(rng.lognormvariate(5, 1), 1), rid)
                stats["clicks"] += 1
                if rng.random() < (0.7 if likes else 0.3):
                    services.record_event(user, iid, "complete", 1.0, rid)
                    done.add(iid)
                    stats["completions"] += 1
                    n_q = quiz_items.get(iid, 0)
                    if n_q:
                        answers = [rng.randint(0, 2) for _ in range(n_q)]
                        services.submit_quiz(user, iid, answers, rid, "reco")
                        stats["quizzes"] += 1
                if rng.random() < 0.6:
                    services.record_event(user, iid, "rating", float(rng.choice([4, 5]) if likes else rng.choice([2, 3, 4])), rid)
                    stats["ratings"] += 1
    latencies.sort()
    stats["latency_p95_ms"] = round(latencies[int(0.95 * (len(latencies) - 1))], 2) if latencies else None
    return stats
