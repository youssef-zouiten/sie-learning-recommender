"""Pré-calcul HORS LIGNE des embeddings Sentence Transformers du catalogue (Colab ou poste local).

    pip install sentence-transformers
    python scripts/compute_embeddings.py --model intfloat/multilingual-e5-small
    python scripts/compute_embeddings.py --model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

Sortie : data/embeddings/<nom>.npz (ids, E, model). Le serveur Render ne charge PAS le modèle
(≈ 450 Mo de RAM avec PyTorch, trop pour 512 Mo) : il lit seulement la matrice (137 × 384 flottants,
≈ 200 Ko) via EMBEDDINGS_FILE. Un profil étudiant reste une moyenne de vecteurs de ressources, donc
aucun encodage n'est nécessaire en ligne. Avant d'activer le fichier : scripts/compare_embeddings.py.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.catalog import read_csv  # noqa: E402
from app.recommender import document  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="intfloat/multilingual-e5-small")
    ap.add_argument("--catalog", default="data/catalog.csv")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from sentence_transformers import SentenceTransformer
    rows = read_csv(a.catalog)
    texts = [document(r) for r in rows]
    if "e5" in a.model:                      # convention des modèles E5 : préfixe « passage: »
        texts = ["passage: " + t for t in texts]
    model = SentenceTransformer(a.model, device="cpu")
    E = model.encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=True)
    out = a.out or os.path.join("data", "embeddings", a.model.split("/")[-1] + ".npz")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    np.savez(out, ids=np.array([r["item_id"] for r in rows]), E=E.astype(np.float32), model=a.model)
    print(f"{out} : {E.shape}")


if __name__ == "__main__":
    main()
