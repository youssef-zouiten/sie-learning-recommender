"""Comparaison des représentations du catalogue AVANT tout remplacement (pas de remplacement sans mesure).

    python scripts/compare_embeddings.py [data/embeddings/*.npz ...]

Mesure faute de vraies interactions (indicateurs de substitution, à dire comme tels) :
- P@5 thème : part des 5 plus proches voisins d'une ressource qui partagent son thème ;
- P@5 parcours : part des voisins appartenant au même parcours (learning_paths.json) ;
- trans-langue : pour une ressource FR/AR, rang moyen de la plus proche ressource du même thème en
  anglais (une bonne représentation multilingue rapproche les langues).
Ces indicateurs ne remplacent pas une évaluation sur les interactions réelles (HR/nDCG en ligne).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.catalog import read_csv  # noqa: E402
from app.recommender import SemanticIndex, load_embeddings  # noqa: E402
from sklearn.preprocessing import normalize  # noqa: E402


def evaluate(name, E, rows, paths):
    sim = E @ E.T
    np.fill_diagonal(sim, -np.inf)
    theme = np.array([r["theme"] for r in rows])
    lang = np.array([r["lang"] for r in rows])
    ids = [r["item_id"] for r in rows]
    path_of = {i: p["path_id"] for p in paths for s in p["steps"] for i in s["items"]}
    nn = np.argsort(-sim, axis=1)[:, :5]
    p_theme = float(np.mean([np.mean(theme[nn[j]] == theme[j]) for j in range(len(rows))]))
    with_path = [j for j in range(len(rows)) if ids[j] in path_of]
    p_path = float(np.mean([np.mean([path_of.get(ids[k]) == path_of[ids[j]] for k in nn[j]]) for j in with_path]))
    ranks = []
    for j in np.where(lang != "en")[0]:
        order = np.argsort(-sim[j])
        target = [r for r, k in enumerate(order) if lang[k] == "en" and theme[k] == theme[j]]
        if target:
            ranks.append(target[0] + 1)
    return dict(representation=name, P5_theme=round(p_theme, 3), P5_parcours=round(p_path, 3),
                rang_moyen_trans_langue=round(float(np.mean(ranks)), 2) if ranks else None)


def main():
    rows = read_csv("data/catalog.csv")
    paths = json.load(open("data/learning_paths.json", encoding="utf-8"))["paths"]
    idx = SemanticIndex(rows)
    results = [evaluate("TF-IDF caractères (bras A)", normalize(idx.X).toarray(), rows, paths),
               evaluate("TF-IDF + LSA 48 dim (défaut)", idx.E, rows, paths)]
    for f in sys.argv[1:]:
        ext = load_embeddings(f, idx.ids)
        if ext is not None:
            results.append(evaluate(ext[1], ext[0], rows, paths))
    for r in results:
        print(r)


if __name__ == "__main__":
    main()
