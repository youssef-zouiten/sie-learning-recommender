"""Mesure de la latence HTTP complète côté serveur (problème 4).

Le middleware de main.py chronomètre CHAQUE requête de l'API, de l'entrée dans FastAPI à la fin de la
réponse (authentification, accès base, moteur, sérialisation JSON comprises). Les durées sont gardées
en mémoire (fenêtre glissante des 2 000 dernières requêtes par route) : elles décrivent le serveur qui
tourne, depuis son démarrage, et sont étiquetées par l'environnement (local ou render).

Ce que cette mesure n'inclut pas : le réseau entre le navigateur et Render, et le réveil d'un service
gratuit en veille (plusieurs dizaines de secondes). Une mesure faite en local n'est donc jamais
présentée comme la performance de Render.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

import numpy as np

from . import config

WINDOW = 2000
TRACKED_PREFIXES = ("/api/", "/recommend", "/feedback", "/admin/")


class LatencyRecorder:
    def __init__(self):
        self.lock = threading.Lock()
        self.samples: dict[str, deque] = defaultdict(lambda: deque(maxlen=WINDOW))
        self.started = time.time()

    def record(self, route: str, ms: float, cached: bool | None = None):
        with self.lock:
            self.samples[route].append((ms, cached))

    @staticmethod
    def _stats(values: list[float]) -> dict:
        if not values:
            return dict(n=0)
        a = np.asarray(values)
        return dict(n=int(a.size), mean=float(a.mean()), p50=float(np.percentile(a, 50)),
                    p95=float(np.percentile(a, 95)), p99=float(np.percentile(a, 99)), max=float(a.max()))

    def summary(self) -> dict:
        with self.lock:
            data = {r: list(s) for r, s in self.samples.items()}
        out = {"_environment": config.RUNTIME, "_since": self.started, "_window": WINDOW}
        for route, s in sorted(data.items()):
            entry = dict(all=self._stats([m for m, _ in s]))
            cached = [m for m, c in s if c is True]
            uncached = [m for m, c in s if c is False]
            if cached or uncached:
                entry.update(cached=self._stats(cached), uncached=self._stats(uncached))
            out[route] = entry
        return out

    def clear(self):
        with self.lock:
            self.samples.clear()


LATENCY = LatencyRecorder()


def route_name(request) -> str:
    """Gabarit de la route (« /recommend/{user_id} ») plutôt que l'URL, pour ne pas stocker d'identifiant."""
    route = request.scope.get("route")
    return getattr(route, "path", None) or request.url.path.split("?")[0]
