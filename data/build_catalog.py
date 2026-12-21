"""Construit data/catalog.csv (catalogue scientifique V3) et data/retired_items.csv.

Usage : python data/build_catalog.py   (depuis le dossier plateforme/)

- Les ressources sont saisies dans data/sources/*.py (une ressource = un appel à add()).
- Les identifiants rXXX de l'ancien catalogue ne sont conservés QUE pour la même ressource
  (même article, même page, éventuellement à une URL canonique mise à jour).
- Les anciennes ressources retirées (Wikipédia, pages d'accueil génériques) sont listées dans
  retired_items.csv avec leur motif : leur identifiant n'est jamais réattribué.
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from sources import education, engineering_ethics, extension_v31, ml_dl, recsys  # noqa: E402,F401  (enregistrent les ressources)
from sources.helpers import RESOURCES  # noqa: E402

COLUMNS = ["item_id", "title", "description", "url", "source", "institution", "authors", "publication_year",
           "resource_type", "language", "theme", "subtheme", "level", "duration_min", "keywords", "prerequisites",
           "learning_objectives", "skills", "practical_activity", "scientific_reference", "doi", "peer_reviewed",
           "link_is_preprint", "free_access", "requires_registration", "last_verified", "verified_by", "source_quality", "path_step", "quiz"]

# Ressources de l'ancien catalogue (V2, 64 ressources) qui ne sont pas reprises en V3.
KEPT_FROM_V2 = {"r007", "r008", "r009", "r010", "r014", "r021", "r023", "r030", "r036", "r043", "r045", "r050", "r053", "r059"}
RETIRED_REASON = {"r037": "page d'accueil générique de la documentation Moodle (remplacée par s3-704, page Analytics)",
                  "r047": "page d'accueil générique de la CNDP (remplacée par s3-1801, texte officiel de la loi 09-08)"}


def build(out_dir: str = HERE) -> pd.DataFrame:
    df = pd.DataFrame(RESOURCES)
    # Revérification V3.1 (21/12/2026) des URL non confirmées le 18/12 (voir sources/extension_v31.py)
    again = df.item_id.isin(extension_v31.REVERIFIED_V31) & df.verified_by.isna()
    df.loc[again, "verified_by"] = extension_v31.WEB31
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
