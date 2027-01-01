# Bawsala — système de recommandation pédagogique (V3.2)

Plateforme de recommandation de ressources pédagogiques pour le Master SIE (ENS Meknès), mini-projet
RecSys, Piste 1 (EdNet-KT1 V2). Cascade sémantique → SASRec (seulement après validation sur données
réelles) → MMR, avec explications, parcours progressifs, mini-quiz, A/B testing, équité et MLOps.

## État vérifié (22/12/2026, V3.2)
Les statuts ci-dessous viennent de tests exécutés, pas d'un bilan déclaratif. Détail et preuves :
`docs/MATRICE_CONFORMITE.md` et `docs/RAPPORT_TESTS.md`.

| Élément | État |
|---|---|
| Tests automatiques | 122 réussis sur SQLite (1 ignoré : migration PostgreSQL sans base) ; 120 réussis sur PostgreSQL 16 avant la relecture des quiz (non relancé depuis) |
| Test navigateur (Playwright, desktop + mobile, 15 onglets admin) | 31/31, sur 3 passages consécutifs |
| Catalogue | 160 ressources, 0 Wikipédia (en 122, fr 24, ar 14) ; 156 URL confirmées par recherche web ; 7 questions de quiz par ressource (1 120), choix mélangés ; contrôle HTTP à lancer avec `scripts/validate_catalog.py --online` |
| Langue préférée | au moins 4 ressources sur 10 dans la langue choisie quand le catalogue en contient sur les thèmes choisis (mêmes règles dans les deux groupes A/B) |
| Latence | P95 HTTP ≈ 11 ms en local (SQLite) le 18/12 ; **non mesurée sur Render** |
| Mémoire (mesure locale, PyTorch CPU) | servir SASRec ≈ 417 Mio ; réentraîner dans le service ≈ 527 Mio → entraînement hors du service web sur Render (`scripts/retrain_offline.py`) |
| Image Docker | construite et testée sous `--memory=512m` (variante de vérification) ; **pas encore déployée** |
| SASRec sur données réelles, A/B, TN/TA, équité | **dépendent de la collecte réelle** (objectif 20–30 étudiants, 150–250 interactions) ; aucun chiffre inventé |

## Résultats offline EdNet-KT1 V2 (inchangés, nDCG@10)
| Modèle | nDCG@10 |
|---|---:|
| SASRec Standard, BCE | 0,036781 |
| SASRec Enrichi, BCE | 0,013415 |
| SASRec Standard, CE | 0,091575 |
| SASRec Enrichi, CE | 0,091228 |
| BERT4Rec | 0,085587 |
| Cascade sans MMR | 0,092111 |
| Cascade avec MMR (λ = 0,4) | 0,088984 |

Diversité ILD : 0,737125 → 0,829772 avec MMR. Biais de bundle : 9,3 % des cas de test ; hors bundle, SASRec
Standard CE obtient nDCG@10 = 0,012245. Ces chiffres mesurent la prédiction du prochain exercice EdNet, pas la
pertinence pédagogique ni l'amélioration réelle de l'apprentissage (voir `docs/JUSTIFICATION_RESULTATS_OFFLINE.md`).

## Fonctionnalités
- **Étudiant** : `/` — onboarding 3–5 thèmes, recommandations expliquées, fiches pédagogiques, parcours, quiz,
  favoris, données personnelles (export, effacement, retrait du consentement).
- **Administrateur** : `/admin` (jeton `ADMIN_TOKEN`) — statut du modèle, collecte réelle, offline, online,
  A/B, TN/TA, MMR, équité, monitoring, ETL, modèles, catalogue, exports CSV.

## Notebooks
Les expériences hors ligne sur EdNet (données, modèles, hybride, audit) sont dans [`notebooks/`](notebooks/README.md).

## Démarrage local
```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
export ADMIN_TOKEN=un-jeton-local-long
uvicorn app.main:app --reload
python -m pytest -q
```

## Réentraînement sur Render (512 Mo)
```bash
# sur votre poste, contre la base Neon (mêmes seuils 60 / 8 / 10, même règle de publication)
DATABASE_URL=<chaîne Neon> python scripts/retrain_offline.py --source real
# puis admin → ETL → « Recharger les modèles publiés » (ou POST /admin/models/reload)
```

## Documentation
`docs/RAPPORT_AUDIT_V3.md` · `docs/CORRECTIONS_EFFECTUEES.md` · `docs/MATRICE_CONFORMITE.md` ·
`docs/ARCHITECTURE.md` · `docs/GUIDE_INSTALLATION.md` · `docs/GUIDE_DEPLOIEMENT_RENDER.md` ·
`docs/GUIDE_MIGRATION_DATABASE.md` · `docs/GUIDE_ETUDIANT.md` · `docs/GUIDE_ADMIN.md` · `docs/GUIDE_SOUTENANCE.md` ·
`docs/MODEL_CARD.md` · `docs/DATA_CARD.md` · `docs/RAPPORT_TESTS.md` · `docs/RAPPORT_VALIDATION_CATALOGUE.md` ·
`docs/RAPPORT_MEMOIRE_RENDER.md` · `docs/JUSTIFICATION_RESULTATS_OFFLINE.md`

Aucun secret n'est dans ce dépôt : `DATABASE_URL` et `ADMIN_TOKEN` sont fournis par l'environnement (voir `.env.example`).
