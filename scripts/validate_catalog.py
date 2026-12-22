"""Validation du catalogue scientifique SIE-Learn.

Usage (depuis le dossier plateforme/) :
    python scripts/validate_catalog.py                 # contrôles hors ligne seulement
    python scripts/validate_catalog.py --online        # + contrôle HTTP des URL (≈ 3 à 5 min)
    python scripts/validate_catalog.py --online --out data/catalog_validation_report.csv

Contrôles hors ligne (rapides, exécutés aussi par les tests) :
    schéma, identifiants et URL en double, titres en double, langues, niveaux, durées, quiz,
    références (DOI, cohérence prépublication / évaluation par les pairs), domaines exclus
    (Wikipédia), pages d'accueil génériques, réutilisation d'un identifiant retiré, texte arabe.

Contrôle en ligne (--online) : une requête GET par URL, redirections suivies, délai de 15 s,
au plus une requête par seconde et par domaine, en-tête User-Agent générique. Classement :
    verifiee                    réponse 2xx (éventuellement après redirection sur le même site)
    redirigee                   réponse 2xx après redirection vers un autre domaine (à relire)
    non_verifiable              401, 403, 429, CAPTCHA ou refus d'un proxy : le lien N'EST PAS déclaré mort
    temporairement_indisponible erreur 5xx, délai dépassé, erreur réseau
    lien_mort                   404 ou 410
Le script ne modifie jamais le catalogue : il produit un rapport à relire par un humain.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from urllib.parse import urlparse

import pandas as pd

REQUIRED = ["item_id", "title", "description", "url", "resource_type", "language", "theme", "level", "duration_min", "quiz"]
LANGS = {"fr", "en", "ar"}
LEVELS = {"débutant", "intermédiaire", "avancé"}
EXCLUDED_DOMAINS = ("wikipedia.org",)
ARABIC = re.compile(r"[\u0600-\u06FF]")
DOI = re.compile(r"^10\.\d{4,9}/\S+$")
USER_AGENT = "SIE-Learn-catalog-validator/3.0 (projet universitaire ; contrôle de liens)"
QUIZ_MIN = 2          # minimum accepté (fiches ajoutées dans l'admin) ; le catalogue V3.2 en a 7 par ressource
TIMEOUT_S = 15
MIN_INTERVAL_PER_HOST_S = 1.0


# ------------------------------------------------------------------ contrôles hors ligne
def check_quiz(raw) -> list[str]:
    try:
        quiz = json.loads(raw) if isinstance(raw, str) and raw else []
    except json.JSONDecodeError:
        return ["quiz : JSON invalide"]
    problems = []
    if len(quiz) < QUIZ_MIN:
        problems.append(f"quiz : moins de {QUIZ_MIN} questions")
    for n, item in enumerate(quiz, 1):
        choices = item.get("choices") or []
        if not item.get("q"):
            problems.append(f"quiz Q{n} : question vide")
        if len(choices) < 2:
            problems.append(f"quiz Q{n} : moins de 2 choix")
        if len(set(choices)) != len(choices):
            problems.append(f"quiz Q{n} : choix en double")
        if not isinstance(item.get("answer"), int) or not 0 <= item["answer"] < len(choices):
            problems.append(f"quiz Q{n} : indice de bonne réponse invalide")
    return problems


def generic_homepage(url: str) -> bool:
    """Une URL sans chemin ni requête (« https://site.org/ ») est une page d'accueil générique.
    Exception : un site dédié à une seule ressource (cours, livre) — signalé en avertissement seulement."""
    p = urlparse(url)
    return p.path in ("", "/") and not p.query


def offline_checks(df: pd.DataFrame, retired_ids: set[str]) -> dict[str, list[str]]:
    issues: dict[str, list[str]] = defaultdict(list)
    for col in REQUIRED:
        if col not in df:
            issues["__schema__"].append(f"colonne manquante : {col}")
    dup_id = df.item_id[df.item_id.duplicated()].tolist()
    dup_url = df.url[df.url.str.rstrip("/").duplicated()].tolist()
    dup_title = df.title[df.title.str.lower().duplicated()].tolist()
    for r in df.itertuples(index=False):
        out = issues[r.item_id]
        if r.item_id in dup_id:
            out.append("identifiant en double")
        if r.url in dup_url:
            out.append("URL en double")
        if r.title in dup_title:
            out.append("titre en double")
        if r.item_id in retired_ids:
            out.append("ERREUR : identifiant d'une ressource retirée réutilisé")
        if not str(r.url).startswith("https://"):
            out.append("URL non HTTPS")
        if any(d in str(r.url) for d in EXCLUDED_DOMAINS):
            out.append("ERREUR : domaine exclu (Wikipédia)")
        if generic_homepage(str(r.url)):
            out.append("avertissement : page d'accueil (vérifier qu'elle est bien la ressource elle-même)")
        if r.language not in LANGS:
            out.append(f"langue inconnue : {r.language}")
        if r.language == "ar" and not ARABIC.search(f"{r.title} {r.description} {r.keywords}"):
            out.append("langue « ar » sans aucun texte arabe dans la fiche")
        if r.level not in LEVELS:
            out.append(f"niveau inconnu : {r.level}")
        if not (isinstance(r.duration_min, (int, float)) and 0 < r.duration_min <= 6000):
            out.append("durée hors bornes (1 à 6000 min)")
        doi = getattr(r, "doi", None)
        if isinstance(doi, str) and doi and not DOI.match(doi):
            out.append(f"DOI mal formé : {doi}")
        rtype = str(getattr(r, "resource_type", ""))
        peer = getattr(r, "peer_reviewed", None)
        if rtype.startswith("prépublication") and "version publiée" not in rtype and peer is True:
            out.append("incohérence : prépublication sans version publiée marquée évaluée par les pairs")
        if "arxiv.org" in str(r.url) and not rtype.startswith("prépublication"):
            out.append("lien arXiv non signalé comme prépublication")
        for p in check_quiz(r.quiz):
            out.append(p)
    return {k: v for k, v in issues.items() if v}


# ------------------------------------------------------------------ contrôle en ligne
def classify(status: int | None, error: str, final_url: str, url: str, body_start: str) -> str:
    if status is not None and 200 <= status < 300:
        if "captcha" in body_start.lower():
            return "non_verifiable"
        same = urlparse(final_url).netloc.removeprefix("www.") == urlparse(url).netloc.removeprefix("www.")
        return "verifiee" if same else "redirigee"
    if status in (401, 403, 407, 429):
        return "non_verifiable"
    if status in (404, 410):
        return "lien_mort"
    if status is not None and status >= 500:
        return "temporairement_indisponible"
    if "allowlist" in error.lower() or "proxy" in error.lower() or "tunnel" in error.lower():
        return "non_verifiable"
    return "temporairement_indisponible"


def fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/pdf,*/*"})
    t0 = time.perf_counter()
    status, final, error, body = None, url, "", ""
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            status, final = resp.status, resp.geturl()
            body = resp.read(4096).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        status, final, error = e.code, e.geturl() or url, f"HTTP {e.code}"
    except Exception as e:  # noqa: BLE001 — toute erreur réseau est rapportée, jamais fatale
        error = f"{type(e).__name__}: {e}"[:200]
    return dict(http_status=status, final_url=final, error=error, elapsed_ms=round(1000 * (time.perf_counter() - t0)),
                status=classify(status, error, final, url, body))


def online_checks(df: pd.DataFrame) -> dict[str, dict]:
    last_hit: dict[str, float] = {}
    results = {}
    for n, r in enumerate(df.itertuples(index=False), 1):
        host = urlparse(r.url).netloc
        wait = MIN_INTERVAL_PER_HOST_S - (time.time() - last_hit.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        results[r.item_id] = fetch(r.url)
        last_hit[host] = time.time()
        print(f"[{n}/{len(df)}] {results[r.item_id]['status']:<28} {r.url}", file=sys.stderr)
    return results


# ------------------------------------------------------------------ rapport
def run(catalog="data/catalog.csv", retired="data/retired_items.csv", out="data/catalog_validation_report.csv",
        online=False) -> pd.DataFrame:
    df = pd.read_csv(catalog)
    retired_df = pd.read_csv(retired) if retired and __import__("os").path.exists(retired) else pd.DataFrame(columns=["item_id"])
    issues = offline_checks(df, set(retired_df.item_id))
    http = online_checks(df) if online else {}
    rows = []
    for r in df.itertuples(index=False):
        h = http.get(r.item_id, {})
        rows.append(dict(item_id=r.item_id, title=r.title, url=r.url, language=r.language, level=r.level, theme=r.theme,
                         resource_type=r.resource_type, peer_reviewed=getattr(r, "peer_reviewed", None),
                         search_check=getattr(r, "verified_by", None) or "non_verifiee",
                         http_check=h.get("status", "non_execute"), http_status=h.get("http_status"),
                         final_url=h.get("final_url"), http_error=h.get("error"),
                         checked_at=time.strftime("%Y-%m-%d %H:%M") if h else None,
                         metadata_issues=" | ".join(issues.get(r.item_id, [])) or "aucun"))
    for r in retired_df.itertuples(index=False):
        rows.append(dict(item_id=r.item_id, title=getattr(r, "title", ""), url=getattr(r, "url", ""),
                         http_check="retiree", metadata_issues=f"retirée : {getattr(r, 'reason', '')}"))
    report = pd.DataFrame(rows)
    if out:
        report.to_csv(out, index=False, quoting=csv.QUOTE_MINIMAL)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalog", default="data/catalog.csv")
    ap.add_argument("--retired", default="data/retired_items.csv")
    ap.add_argument("--out", default="data/catalog_validation_report.csv")
    ap.add_argument("--online", action="store_true", help="contrôler les URL par HTTP")
    a = ap.parse_args()
    report = run(a.catalog, a.retired, a.out, a.online)
    active = report[report.http_check != "retiree"]
    errors = active.metadata_issues.str.contains("ERREUR")
    print(f"{len(active)} ressources actives, {int((report.http_check == 'retiree').sum())} retirées")
    print("Contrôle HTTP :", dict(Counter(active.http_check)))
    print("Recherche web :", dict(Counter(active.search_check)))
    print(f"Fiches avec remarque : {int((active.metadata_issues != 'aucun').sum())} ; erreurs bloquantes : {int(errors.sum())}")
    print(f"Rapport : {a.out}")
    sys.exit(1 if errors.any() else 0)


if __name__ == "__main__":
    main()
