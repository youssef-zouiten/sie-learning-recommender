"""Lance des agents synthétiques sur une instance de la plateforme (provenance « simulation »).

Les agents sont créés par l'endpoint administrateur /admin/simulate : leurs données sont marquées
« simulation » et n'apparaissent jamais dans les indicateurs des étudiants réels.
Conseil : pour des essais de charge répétés, utilisez une base séparée (branche Neon ou SQLite locale).

    python scripts/simulate.py --url http://localhost:8000 --token "$ADMIN_TOKEN" --users 40 --sessions 4
"""
import argparse
import json
import urllib.request

p = argparse.ArgumentParser()
p.add_argument("--url", default="http://localhost:8000")
p.add_argument("--token", required=True, help="valeur de ADMIN_TOKEN")
p.add_argument("--users", type=int, default=40)
p.add_argument("--sessions", type=int, default=4)
p.add_argument("--seed", type=int, default=0)
p.add_argument("--train", action="store_true", help="lancer ensuite l'ETL « simulation »")
a = p.parse_args()


def call(path, body=None):
    req = urllib.request.Request(a.url.rstrip("/") + path, method="POST", data=json.dumps(body or {}).encode(),
                                 headers={"X-Admin-Token": a.token, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


print(call("/admin/simulate", dict(users=a.users, sessions=a.sessions, seed=a.seed)))
if a.train:
    r = call("/admin/retrain?source=simulation")
    print({k: r.get(k) for k in ("status", "model_version", "published", "rejected_because", "retrain")})
