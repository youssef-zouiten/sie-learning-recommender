"""Outil de saisie du catalogue V3 : une ressource = un appel à add(...).

Règles de saisie (voir docs/RAPPORT_VALIDATION_CATALOGUE.md) :
- aucun auteur, DOI, établissement ou année n'est inventé : valeur None si l'information n'est pas sûre ;
- peer_reviewed = True seulement pour une version publiée après relecture (conférence / revue) ;
  un lien arXiv reste une prépublication même si l'article a été publié ensuite (resource_type le dit) ;
- verified_by = "recherche-web-2026-12-18" : l'URL exacte (ou son équivalent canonique) est apparue dans
  les résultats d'un moteur de recherche le 18/12/2026 ; None : URL connue mais non vérifiée ici.
  Dans les deux cas, scripts/validate_catalog.py doit être exécuté pour le contrôle HTTP réel.
"""
import json

RESOURCES: list[dict] = []
WEB = "recherche-web-2026-12-18"


def q(question, choices, answer):
    return dict(q=question, choices=choices, answer=answer)


def add(item_id, theme, subtheme, title, url, *, lang, level, rtype, dur, desc, institution=None, source=None,
        authors=None, year=None, kw="", prereq="", objectives="", skills="", activity="", ref=None, doi=None,
        peer=None, free=True, registration=False, verified=None, quiz=(), path_step=None, quality=None):
    RESOURCES.append(dict(
        item_id=item_id, title=title, description=desc, url=url, source=source or institution, institution=institution,
        authors=authors, publication_year=year, resource_type=rtype, language=lang, theme=theme, subtheme=subtheme,
        level=level, duration_min=dur, keywords=kw, prerequisites=prereq, learning_objectives=objectives, skills=skills,
        practical_activity=activity, scientific_reference=ref, doi=doi, peer_reviewed=peer, free_access=free,
        requires_registration=registration, verified_by=verified, path_step=path_step, source_quality=quality,
        quiz=json.dumps(list(quiz), ensure_ascii=False)))
