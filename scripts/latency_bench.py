"""Mesure honnête de la latence de /recommend sur un serveur EN COURS D'EXÉCUTION (local ou Render).

    python latency_bench.py https://<service>.onrender.com

Le jeton administrateur est demandé au clavier (il n'est ni affiché, ni enregistré). Aucun module à installer.

Séparation d'avec les vrais étudiants : chaque compte est créé SANS consentement, classé « test » dans l'admin, et
seulement ensuite utilisé. Aucune trace n'est donc jamais écrite avec la provenance « real ». À la fin, les comptes
et toutes leurs traces sont supprimés.

Ce qui est mesuré : timing.service_ms, la même mesure que « Latence P95 » du tableau de bord (objectif : 100 ms), sur
les seules demandes de ce test. Les 5 premières demandes (réveil du service) sont affichées à part, pas cachées.
Fermer l'onglet admin pendant la mesure : son rafraîchissement automatique occupe le processeur du serveur.
"""
import getpass
import json
import os
import sys
import time
import urllib.request
import uuid

STUDENTS, ROUNDS, PAUSE_S = 4, 25, 0.5
WARMUP = 5


def call(base, path, method="GET", body=None, headers=None):
    req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def pct(values, q):
    """Percentile avec interpolation linéaire, comme numpy et pandas (tableau de bord)."""
    v = sorted(values)
    x = q * (len(v) - 1)
    i = int(x)
    return v[i] + (x - i) * (v[min(i + 1, len(v) - 1)] - v[i])


def line(label, rows, i):
    v = [r[i] for r in rows]
    if v:
        print(f"  {label:26s} n={len(v):3d}  P50={pct(v, .5):6.1f} ms  P95={pct(v, .95):6.1f} ms  max={max(v):6.1f} ms")


def main():
    base = sys.argv[1].rstrip("/")
    admin = {"X-Admin-Token": os.environ.get("ADMIN_TOKEN") or getpass.getpass("Jeton administrateur : ")}
    call(base, "/admin/check", headers=admin)                    # jeton refusé : on s'arrête avant de créer un compte
    print("Version en ligne :", call(base, "/health").get("version", "3.2 ou avant"))
    themes = call(base, "/api/themes")
    students, rows = [], []
    try:
        for n in range(STUDENTS):
            r = call(base, "/api/auth/register", "POST", dict(username="bench" + uuid.uuid4().hex[:8],
                                                              password=uuid.uuid4().hex, cohort="TN", consent=False))
            uid, h = r["user"]["user_id"], {"Authorization": "Bearer " + r["token"]}
            students.append((uid, h))
            call(base, f"/admin/users/{uid}/source", "POST", dict(source="test"), admin)
            if call(base, "/api/me", headers=h)["source"] != "test":
                raise SystemExit("Compte non classé « test » : mesure arrêtée")
            call(base, "/api/me/consent", "POST", dict(given=True), h)
            call(base, "/api/me/preferences", "PUT", dict(themes=[themes[(n + j) % len(themes)] for j in range(3)],
                                                          level="intermédiaire", lang_pref=("fr", "en")[n % 2]), h)
        for i in range(ROUNDS * STUDENTS):
            uid, h = students[i % STUDENTS]
            t0 = time.perf_counter()
            r = call(base, f"/recommend/{uid}?k=10", headers=h)
            rows.append((r["timing"]["service_ms"], 1000 * (time.perf_counter() - t0), r["cached"]))
            if (i // STUDENTS) % 5 != 4:            # 4 fois sur 5 : un clic, donc la liste suivante est recalculée
                call(base, "/feedback", "POST", dict(item_id=r["items"][0]["item_id"], type="click",
                                                     reco_id=r["reco_id"]), h)
            time.sleep(PAUSE_S)
    finally:
        for uid, h in students:
            try:
                call(base, "/api/me", "DELETE", headers=h)
            except Exception as e:
                print(f"Compte de test {uid} non supprimé ({e}) : il reste classé à part, à supprimer à la main")
    print("Premières demandes (réveil) :", ", ".join(f"{r[0]:.0f}" for r in rows[:WARMUP]), "ms")
    kept = rows[WARMUP:]
    print("Durée côté serveur (mesure de l'objectif) :")
    line("toutes les demandes", rows, 0)
    line("sans les 5 premières", kept, 0)
    line("  liste recalculée", [r for r in kept if not r[2]], 0)
    line("  réponse en cache", [r for r in kept if r[2]], 0)
    print("Durée vue par ce poste (avec Internet, pour information) :")
    line("sans les 5 premières", kept, 1)
    p95 = pct([r[0] for r in rows], .95)
    print(f"RÉSULTAT : P95 = {p95:.0f} ms sur {len(rows)} demandes, objectif de 100 ms "
          f"{'ATTEINT' if p95 < 100 else 'NON ATTEINT'}")


if __name__ == "__main__":
    main()
