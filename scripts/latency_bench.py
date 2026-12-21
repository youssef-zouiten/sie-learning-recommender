"""Mesure de latence de /recommend sur un serveur EN COURS D'EXÉCUTION (local ou Render).

    python scripts/latency_bench.py http://localhost:8000 [ADMIN_TOKEN]
    python scripts/latency_bench.py https://<service>.onrender.com [ADMIN_TOKEN]

Crée 3 comptes de test (à reclasser en « test » dans l'admin si lancé en production), demande des
listes pour K = 1..30 (premier appel = calcul, second = cache) et affiche : la durée vue par le client
(réseau compris) et, si le jeton admin est fourni, la latence HTTP mesurée par le middleware serveur.
Le résultat dépend de l'environnement : n'écrire « Render » que pour une mesure faite sur Render.
"""
import json
import statistics
import sys
import time
import urllib.request
import uuid


def call(base, path, method="GET", body=None, headers=None):
    req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def pct(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


def main():
    base = sys.argv[1].rstrip("/")
    token = sys.argv[2] if len(sys.argv) > 2 else None
    themes = call(base, "/api/themes")
    client = {"calcul": [], "cache": []}
    for _ in range(3):
        r = call(base, "/api/auth/register", "POST", dict(username="bench" + uuid.uuid4().hex[:8],
                                                         password="bench-latence-1", cohort="TN", consent=True))
        h = {"Authorization": "Bearer " + r["token"]}
        call(base, "/api/me/preferences", "PUT", dict(themes=themes[:3], level="intermédiaire", lang_pref="fr"), h)
        uid = r["user"]["user_id"]
        for k in range(1, 31):
            for label in ("calcul", "cache"):
                t0 = time.perf_counter()
                out = call(base, f"/recommend/{uid}?k={k}", headers=h)
                client["cache" if out["cached"] else "calcul"].append(1000 * (time.perf_counter() - t0))
    for label, v in client.items():
        print(f"client {label:6s} n={len(v)} moyenne={statistics.mean(v):.1f} P50={pct(v, .5):.1f} "
              f"P95={pct(v, .95):.1f} P99={pct(v, .99):.1f} ms")
    if token:
        m = call(base, "/admin/metrics?source=real", headers={"X-Admin-Token": token})["ops"]["http_latency"]
        print("serveur (middleware) :", json.dumps(m.get("/recommend/{user_id}"), indent=1))
        print("environnement :", m.get("_environment"))


if __name__ == "__main__":
    main()
