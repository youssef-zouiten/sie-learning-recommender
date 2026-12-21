"""Réentraînement SASRec HORS du service web (V3.1).

Pourquoi : mesure du 21/12/2026 (docs/RAPPORT_MEMOIRE_RENDER.md) — avec PyTorch CPU, le processus web atteint
≈ 527 Mio en pic pendant un réentraînement (≈ 572 Mio sans OMP_NUM_THREADS=1), au-dessus des 512 Mo du plan
gratuit de Render. Le service web peut donc tourner avec ETL_ENABLED=0 et l'entraînement être lancé depuis un
poste de travail ou une tâche ponctuelle qui pointe vers la MÊME base (Neon). Le registre des modèles étant dans
la base, le service web n'a plus qu'à recharger le modèle publié (POST /admin/models/reload).

Rien n'est assoupli : même ETL (consentement, contrôles qualité, pseudonymisation), mêmes seuils (60 / 8 / 10),
même découpage leave-last-out et même règle de publication que l'entraînement déclenché depuis l'admin.

Usage :
    DATABASE_URL=postgresql://...  python scripts/retrain_offline.py --source real
    (variables lues comme le service : DATABASE_URL, WAREHOUSE_DIR, etc. Aucun secret n'est écrit ici.)
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", choices=["real", "simulation"], default="real")
    args = ap.parse_args(argv)

    from app import catalog
    from app.db import migrate
    from app.etl import run_etl
    from app.main import reload_engine          # import seul : le planificateur ETL n'est pas démarré
    from app.recommender import ENGINE

    migrate()                       # idempotent : ne supprime rien, ajoute seulement ce qui manque
    catalog.sync_from_csv()         # l'index doit correspondre au catalogue servi
    reload_engine()
    out = run_etl(args.source, ENGINE, reload_fn=lambda: None, trigger="offline")
    print(json.dumps({k: out.get(k) for k in ("status", "positives", "sequences", "model_version", "published",
                                              "rejected_because", "retrain", "error")},
                     ensure_ascii=False, indent=2, default=str))
    if out.get("published"):
        print("Modèle publié dans le registre : appeler POST /admin/models/reload sur le service web.")
    return 0 if out.get("status") == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
