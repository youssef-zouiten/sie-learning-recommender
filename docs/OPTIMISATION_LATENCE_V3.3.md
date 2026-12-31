# V3.3 : réduction de la latence de l'API de recommandation

Objectif de l'énoncé : P95 < 100 ms. Mesure en production avant la V3.3 (30/12/2026, 71 demandes) :
P50 = 64 ms, P95 = 159 ms, dont 71 ms en moyenne passées dans la base pour une liste recalculée.

## Causes et corrections
| Cause (V3.2) | Correction (V3.3) | Fichier |
|---|---|---|
| Une demande prenait 7 fois une connexion : 30 ordres SQL, chacun un aller-retour vers Neon | Une connexion pour l'authentification, une pour la recommandation : 14 ordres SQL | `app/services.py`, `app/security.py` |
| Tout le catalogue (quiz compris) était relu en base pour afficher 10 ressources | Fiches préparées en mémoire, refaites à chaque changement de catalogue | `app/catalog.py`, `app/main.py` |
| Les connexions du pool tournaient et beaucoup étaient expirées (rouverture coûteuse) | La connexion la plus récente est reprise en premier ; détection des coupures conservée | `app/db.py` |
| Le premier étudiant après un réveil payait la préparation du moteur et du SQL | Préchauffage au démarrage, en lecture seule | `app/main.py` |
| L'onglet admin ouvert relançait un calcul lourd toutes les 15 s, même caché | Pas de rafraîchissement quand l'onglet est caché ; quiz non relus | `static/admin.js`, `app/analytics.py` |
| Vecteurs de thèmes recalculés à chaque demande | Calculés une fois par catalogue | `app/recommender.py` |

## Ce qui ne change pas
- Les recommandations : 456 réponses (24 profils, bras A et B, plusieurs K et λ) identiques en V3.2 et V3.3,
  textes et scores compris, ainsi que les traces écrites en base.
- La mesure : `service_ms` couvre toujours tout le traitement, écritures comprises ; seuil toujours à 100 ms.
- Consentement relu en base à chaque demande ; cache vidé à chaque interaction, retrait ou effacement.
- Aucun changement de structure de la base. Tests : 129 réussis sur SQLite et sur PostgreSQL 16 (1 ignoré).

## Mesure locale, avant / après
PostgreSQL 16 avec TLS, 2 ms de réseau ajoutées, 0,2 processeur, 3 étudiants simultanés, ~60 demandes.
Ce n'est PAS une mesure de Render.

| Mesure `service_ms` | V3.2 | V3.3 |
|---|---|---|
| P50 | 79 ms | 28 ms |
| P95 | 103 ms | 32 ms |
| P95, onglet admin ouvert | 102 ms | 37 ms |

Limite : avec 0,1 processeur et 8 étudiants simultanés, le P95 local de la V3.3 reste au-dessus de 100 ms
(284 ms sans l'onglet admin, 698 ms avec ; V3.2 avec l'onglet : 1 793 ms). Forte charge = instance plus puissante.

## Mesurer en production, honnêtement
Le P95 du tableau de bord (provenance « real ») porte sur tout l'historique : il garde les demandes d'avant la V3.3
et baissera lentement. Ne pas effacer ces lignes. Pour mesurer la V3.3 seule :

    python scripts/latency_bench.py https://sie-learning-recommender.onrender.com

(Sans ordinateur : ouvrir `scripts/mesure_latence.ipynb` dans Google Colab.)

Le script demande le jeton admin au clavier, crée 4 comptes classés « test » AVANT le consentement (donc aucune trace
« real »), fait 100 demandes, affiche P50 et P95, puis supprime ces comptes. Fermer l'onglet admin pendant la mesure.
Citer le résultat avec sa date, le nombre de demandes et la mention « comptes de test, après la V3.3 ».
