"""Construit data/catalog.csv (catalogue scientifique V3) et data/retired_items.csv.

Usage : python data/build_catalog.py   (depuis le dossier plateforme/)

- Les ressources sont saisies dans data/sources/*.py (une ressource = un appel à add()).
- Les identifiants rXXX de l'ancien catalogue ne sont conservés QUE pour la même ressource
  (même article, même page, éventuellement à une URL canonique mise à jour).
- Les anciennes ressources retirées (Wikipédia, pages d'accueil génériques) sont listées dans
  retired_items.csv avec leur motif : leur identifiant n'est jamais réattribué.
"""
import json
import os
import random
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from sources import education, engineering_ethics, extension_v31, ml_dl, recsys  # noqa: E402,F401  (enregistrent les ressources)
from sources.helpers import RESOURCES  # noqa: E402
from sources import (quiz_v32_education, quiz_v32_engineering, quiz_v32_ethics,  # noqa: E402
                     quiz_v32_ml, quiz_v32_nlp_recsys)

# V3.2 (22/12/2026) : 5 questions supplémentaires par ressource (2 + 5 = 7), choix mélangés.
QUIZ_EXTRA = {}
for _m in (quiz_v32_education, quiz_v32_engineering, quiz_v32_ethics, quiz_v32_ml, quiz_v32_nlp_recsys):
    assert not set(_m.EXTRA) & set(QUIZ_EXTRA), "ressource présente dans deux modules de quiz"
    QUIZ_EXTRA.update(_m.EXTRA)
QUIZ_SIZE = 7

# Revérification V3.2 (22/12/2026) de 6 des 10 liens non confirmés le 21/12 : page lue (deeplearningbook.org,
# PDF de Lattimore, 2 pages unesco.org) ou DOI résolu vers la page de l'éditeur (PNAS, Taylor & Francis).
# Restent non confirmés : s3-109 (Kaggle, seule une copie du 27/10/2026 a pu être lue), s3-005 et s3-705
# (dl.acm.org refuse les accès automatisés), s3-404 (unesdoc.unesco.org : page sans contenu lisible).
WEB32 = "recherche-web-2026-12-22"
REVERIFIED_V32 = {"s3-206", "s3-019", "s3-1002", "s3-1204", "s3-1203", "s3-1102"}

COLUMNS = ["item_id", "title", "description", "url", "source", "institution", "authors", "publication_year",
           "resource_type", "language", "theme", "subtheme", "level", "duration_min", "keywords", "prerequisites",
           "learning_objectives", "skills", "practical_activity", "scientific_reference", "doi", "peer_reviewed",
           "link_is_preprint", "free_access", "requires_registration", "last_verified", "verified_by", "source_quality", "path_step", "quiz"]

# Ressources de l'ancien catalogue (V2, 64 ressources) qui ne sont pas reprises en V3.
KEPT_FROM_V2 = {"r007", "r008", "r009", "r010", "r014", "r021", "r023", "r030", "r036", "r043", "r045", "r050", "r053", "r059"}
RETIRED_REASON = {"r037": "page d'accueil générique de la documentation Moodle (remplacée par s3-704, page Analytics)",
                  "r047": "page d'accueil générique de la CNDP (remplacée par s3-1801, texte officiel de la loi 09-08)"}


def shuffle_question(item_id: str, n: int, question: str, correct: str, wrong: list) -> dict:
    """Mélange déterministe des choix (graine = identifiant + numéro de question) : la bonne
    réponse n'est plus toujours la première, et le CSV reste identique d'une construction à l'autre."""
    choices = [correct, *wrong]
    random.Random(f"{item_id}-q{n}").shuffle(choices)
    return {"q": question, "choices": choices, "answer": choices.index(correct)}


def full_quiz(item_id: str, raw: str) -> str:
    base = json.loads(raw) if raw else []
    pool = [(q["q"], q["choices"][q["answer"]], [c for i, c in enumerate(q["choices"]) if i != q["answer"]])
            for q in base]
    pool += [(q, ok, [w1, w2]) for q, ok, w1, w2 in QUIZ_EXTRA.get(item_id, [])]
    quiz = [shuffle_question(item_id, n, q, ok, wrong) for n, (q, ok, wrong) in enumerate(pool)]
    assert len(quiz) == QUIZ_SIZE, f"{item_id} : {len(quiz)} questions au lieu de {QUIZ_SIZE}"
    assert len({q["q"] for q in quiz}) == QUIZ_SIZE, f"{item_id} : question en double"
    for q in quiz:
        assert len(q["choices"]) == 3 and len(set(q["choices"])) == 3, f"{item_id} : choix invalides"
    return json.dumps(quiz, ensure_ascii=False)


def build(out_dir: str = HERE) -> pd.DataFrame:
    df = pd.DataFrame(RESOURCES)
    # Revérification V3.1 (21/12/2026) des URL non confirmées le 18/12 (voir sources/extension_v31.py)
    again = df.item_id.isin(extension_v31.REVERIFIED_V31) & df.verified_by.isna()
    df.loc[again, "verified_by"] = extension_v31.WEB31
    again = df.item_id.isin(REVERIFIED_V32) & df.verified_by.isna()
    df.loc[again, "verified_by"] = WEB32
    # Date de vérification = date portée par verified_by (« recherche-web-AAAA-MM-JJ »), sinon None
    df["last_verified"] = df["verified_by"].map(lambda v: v[-10:] if isinstance(v, str) and v else None)
    df["language"] = df["language"].str.lower()
    # peer_reviewed = la VERSION PUBLIÉE a-t-elle été évaluée par les pairs ? link_is_preprint = le lien
    # pointe-t-il vers une prépublication (arXiv) plutôt que vers la version de l'éditeur ?
    preprint = df.resource_type.str.startswith("prépublication")
    published = df.resource_type.str.contains("version publiée", regex=False)
    df.loc[preprint & published, "peer_reviewed"] = True
    df.loc[preprint & ~published, "peer_reviewed"] = False
    df["link_is_preprint"] = preprint
    assert set(QUIZ_EXTRA) == set(df.item_id), "chaque ressource doit avoir ses 5 questions V3.2"
    df["quiz"] = [full_quiz(i, q) for i, q in zip(df.item_id, df.quiz)]
    df = df[COLUMNS]
    assert df.item_id.is_unique, "identifiants en double"
    assert not df.url.str.contains("wikipedia.org", case=False).any(), "Wikipédia interdit dans le catalogue V3"
    df.to_csv(os.path.join(out_dir, "catalog.csv"), index=False)

    old_path = os.path.join(out_dir, "catalog_v2_legacy.csv")
    if os.path.exists(old_path):
        old = pd.read_csv(old_path)
        retired = old[~old.item_id.isin(KEPT_FROM_V2)][["item_id", "title", "url"]].copy()
        retired["reason"] = [RETIRED_REASON.get(i, "source Wikipédia : exclue du catalogue scientifique V3")
                             for i in retired.item_id]
        retired["retired_in"] = "V3 (2026-12-18)"
        retired.to_csv(os.path.join(out_dir, "retired_items.csv"), index=False)
    return df


if __name__ == "__main__":
    d = build()
    print(f"{len(d)} ressources ; langues : {d.language.value_counts().to_dict()} ; thèmes : {d.theme.nunique()}")
