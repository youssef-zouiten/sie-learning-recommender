"""Blockchain, Data Engineering, MLOps, Statistiques, Optimisation, Éthique et protection des données, XAI."""
from .helpers import WEB, add, q

BC, DE, MLOPS, ST, OPT, ETH, XAI = ("Blockchain", "Data Engineering", "MLOps et déploiement", "Statistiques et probabilités",
                                    "Optimisation", "Éthique et protection des données", "Explainable AI")

# ------------------------------------------------------------------ Blockchain
add("s3-1301", BC, "Fondamentaux", "Bitcoin: A Peer-to-Peer Electronic Cash System", "https://bitcoin.org/bitcoin.pdf",
    lang="en", level="intermédiaire", rtype="livre blanc", dur=45, institution=None, source="bitcoin.org", authors="S. Nakamoto", year=2008,
    desc="Livre blanc fondateur : chaîne de blocs, preuve de travail, résolution de la double dépense.",
    kw="bitcoin proof of work blockchain double spending", prereq="Fonctions de hachage",
    objectives="Expliquer comment la preuve de travail sécurise l'ordre des transactions.", skills="Principes de la blockchain",
    activity="Expliquer pourquoi modifier un ancien bloc oblige à refaire la preuve de travail des blocs suivants.", quality="A",
    quiz=[q("La preuve de travail sert à…", ["rendre coûteuse la réécriture de l'historique", "chiffrer les messages", "accélérer les paiements"], 0),
          q("Chaque bloc contient…", ["le hachage du bloc précédent", "le mot de passe de l'utilisateur", "une image"], 0)])

add("r043", BC, "Contrats intelligents", "Ethereum — documentation développeur", "https://ethereum.org/en/developers/docs/",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=180, institution="Ethereum Foundation (ethereum.org)",
    desc="Documentation officielle : comptes, transactions, EVM, gaz, contrats intelligents, réseaux de test.",
    kw="ethereum EVM gas smart contracts", prereq="Bases de la blockchain",
    objectives="Décrire le cycle de vie d'une transaction Ethereum.", skills="Ethereum, EVM",
    activity="Expliquer le rôle du gaz avec un exemple de transaction.", verified=WEB, quality="B",
    quiz=[q("Le gaz dans Ethereum mesure…", ["le coût de calcul d'une transaction", "la vitesse du réseau Internet", "la taille d'une image"], 0),
          q("L'EVM est…", ["la machine virtuelle qui exécute les contrats", "un portefeuille matériel", "un navigateur"], 0)])

add("s3-1302", BC, "Contrats intelligents", "Introduction to smart contracts (ethereum.org)", "https://ethereum.org/en/developers/docs/smart-contracts/",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=40, institution="Ethereum Foundation (ethereum.org)",
    desc="Ce qu'est un contrat intelligent, ses propriétés (déterminisme, immuabilité) et ses limites.",
    kw="smart contracts solidity immutability", prereq="Ethereum",
    objectives="Identifier ce qu'un contrat intelligent peut et ne peut pas faire.", skills="Contrats intelligents",
    activity="Décrire un contrat qui enregistre l'empreinte d'un diplôme.", verified=WEB, quality="B",
    quiz=[q("Un contrat intelligent déployé est en principe…", ["immuable", "modifiable à volonté", "privé par défaut"], 0),
          q("Pourquoi un contrat ne peut-il pas lire directement un site web ?", ["Il doit rester déterministe ; il passe par un oracle", "Il n'a pas de code", "Il est hors ligne"], 0)])

add("r045", BC, "Blockchain et éducation", "Blockcerts — standard ouvert de certificats sur blockchain", "https://www.blockcerts.org/",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=30, institution="Blockcerts (projet open source initié par le MIT Media Lab et Learning Machine)",
    desc="Standard ouvert pour émettre et vérifier des diplômes numériques ancrés dans une blockchain.",
    kw="blockcerts diplomas credentials verification", prereq="Bases de la blockchain",
    objectives="Expliquer comment vérifier un diplôme numérique sans tiers de confiance.", skills="Certification numérique",
    activity="Lister les données qui ne doivent pas être écrites en clair sur une blockchain publique.", quality="B",
    quiz=[q("Ce qui est ancré sur la blockchain est en général…", ["une empreinte (hash) du certificat", "le diplôme complet avec données personnelles", "la photo de l'étudiant"], 0),
          q("Pourquoi ne pas écrire de données personnelles sur une blockchain publique ?", ["Elles ne pourraient plus être effacées", "C'est plus rapide", "C'est obligatoire"], 0)])

add("s3-1303", BC, "Fondamentaux", "Bitcoin and Cryptocurrency Technologies (Princeton University)", "https://bitcoinbook.cs.princeton.edu/",
    lang="en", level="intermédiaire", rtype="livre", dur=1200, institution="Princeton University",
    authors="A. Narayanan, J. Bonneau, E. Felten, A. Miller, S. Goldfeder", year=2016,
    desc="Manuel universitaire (brouillon gratuit) : cryptographie, consensus, minage, anonymat, régulation.",
    kw="cryptography consensus mining princeton", prereq="Notions de cryptographie",
    objectives="Relier les primitives cryptographiques aux propriétés d'une blockchain.", skills="Cryptographie appliquée",
    activity="Expliquer la résistance aux collisions d'une fonction de hachage avec un exemple.",
    ref="Narayanan et al., Princeton University Press, 2016", peer=True, quality="A",
    quiz=[q("Une fonction de hachage résistante aux collisions…", ["rend difficile de trouver deux entrées de même hachage", "est réversible", "chiffre avec une clé"], 0),
          q("Le consensus dans Bitcoin repose sur…", ["la chaîne qui a le plus de travail cumulé", "un serveur central", "un vote par courriel"], 0)])

# ------------------------------------------------------------------ Data Engineering
add("s3-1401", DE, "Bases de données", "PostgreSQL Tutorial (documentation officielle)", "https://www.postgresql.org/docs/current/tutorial.html",
    lang="en", level="débutant", rtype="documentation officielle", dur=120, institution="PostgreSQL Global Development Group",
    desc="Tutoriel officiel : tables, requêtes, jointures, agrégats, transactions, fonctions fenêtres.",
    kw="postgresql sql joins transactions window functions", prereq="Aucun",
    objectives="Écrire des requêtes SQL d'agrégation sur des traces d'interaction.", skills="SQL",
    activity="Écrire la requête qui compte les interactions par cohorte dans la table events.", quality="B",
    quiz=[q("Une transaction garantit…", ["que toutes ses opérations réussissent ou aucune", "une réponse en moins de 100 ms", "le chiffrement des données"], 0),
          q("GROUP BY sert à…", ["agréger des lignes par valeur", "trier par date uniquement", "supprimer une table"], 0)])

add("s3-1402", DE, "Bases de données", "Neon — Connection pooling", "https://neon.com/docs/connect/connection-pooling",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=20, institution="Neon",
    desc="Pooling de connexions (PgBouncer) dans Neon : quand utiliser la chaîne « -pooler » et ses limites.",
    kw="neon postgres pooling pgbouncer serverless", prereq="PostgreSQL",
    objectives="Choisir entre connexion directe et poolée pour une application web.", skills="Déploiement de base de données",
    activity="Vérifier dans GUIDE_DEPLOIEMENT_RENDER.md quelle chaîne Neon utiliser et pourquoi.", verified=WEB, quality="B",
    quiz=[q("Le pooling de connexions sert à…", ["réutiliser un nombre limité de connexions", "chiffrer les tables", "sauvegarder la base"], 0),
          q("Le paramètre sslmode=require impose…", ["une connexion chiffrée TLS", "une connexion sans mot de passe", "un accès en lecture seule"], 0)])

add("s3-1403", DE, "Orchestration", "Apache Airflow — Building a Simple Data Pipeline (tutoriel)",
    "https://airflow.apache.org/docs/apache-airflow/3.0.5/tutorial/pipeline.html", lang="en", level="intermédiaire",
    rtype="documentation officielle", dur=60, institution="Apache Software Foundation",
    desc="Construire un DAG d'extraction, transformation et chargement avec tâches planifiées.",
    kw="airflow DAG ETL scheduling pipeline", prereq="Python, SQL",
    objectives="Modéliser un ETL comme un graphe de tâches planifiées.", skills="Orchestration ETL",
    activity="Dessiner le DAG équivalent à run_etl (extract, qualité, snapshot, train, validate, publish).", verified=WEB, quality="B",
    quiz=[q("Un DAG Airflow est…", ["un graphe orienté acyclique de tâches", "une base de données", "un modèle de langage"], 0),
          q("Pourquoi rendre une tâche ETL idempotente ?", ["Pour pouvoir la relancer sans dupliquer les données", "Pour la rendre plus lente", "Pour supprimer les logs"], 0)])

add("s3-1404", DE, "Python", "SQLAlchemy 2.0 — Unified Tutorial", "https://docs.sqlalchemy.org/en/20/tutorial/",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=120, institution="SQLAlchemy",
    desc="Tutoriel officiel : Engine, connexions, Core, ORM, transactions.",
    kw="sqlalchemy engine core orm transactions", prereq="Python, SQL",
    objectives="Comprendre engine.begin() et les transactions utilisées dans app/db.py.", skills="Accès aux données en Python",
    activity="Expliquer la différence entre engine.connect() et engine.begin() dans le code de la plateforme.", quality="B",
    quiz=[q("engine.begin() ouvre…", ["une transaction validée automatiquement à la fin du bloc", "un fichier CSV", "un serveur web"], 0),
          q("pool_pre_ping=True sert à…", ["vérifier qu'une connexion du pool est encore vivante", "accélérer les requêtes", "créer des tables"], 0)])

add("s3-1405", DE, "Python", "pandas — Getting started", "https://pandas.pydata.org/docs/getting_started/index.html",
    lang="en", level="débutant", rtype="documentation officielle", dur=90, institution="pandas (NumFOCUS)",
    desc="Introduction officielle : DataFrame, sélection, agrégation, jointures, séries temporelles.",
    kw="pandas dataframe groupby merge", prereq="Python",
    objectives="Manipuler des traces d'interaction avec pandas.", skills="Manipulation de données",
    activity="Calculer avec groupby le nombre d'événements par type dans un export CSV de la plateforme.", quality="B",
    quiz=[q("groupby().size() renvoie…", ["le nombre de lignes par groupe", "la moyenne des colonnes", "la liste des colonnes"], 0),
          q("merge sert à…", ["joindre deux DataFrame sur une clé", "trier un DataFrame", "supprimer des doublons"], 0)])

# ------------------------------------------------------------------ MLOps et déploiement
add("s3-1501", MLOPS, "Principes", "MLOps: Continuous delivery and automation pipelines in machine learning (Google Cloud)",
    "https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning", lang="en",
    level="intermédiaire", rtype="guide pratique", dur=60, institution="Google Cloud",
    desc="Niveaux de maturité MLOps (0, 1, 2) : entraînement continu, validation des données et du modèle, registre, déploiement.",
    kw="MLOps continuous training validation registry", prereq="Notions de ML et de déploiement",
    objectives="Situer SIE-Learn sur l'échelle de maturité MLOps.", skills="Conception d'un pipeline MLOps",
    activity="Classer chaque brique de SIE-Learn (ETL, registre, validation, rollback) dans un niveau de maturité.", verified=WEB, quality="B",
    quiz=[q("Au niveau 1 MLOps, le modèle est…", ["réentraîné automatiquement par un pipeline", "entraîné une seule fois à la main", "jamais évalué"], 0),
          q("Un registre de modèles sert à…", ["versionner, publier et revenir à un modèle antérieur", "stocker les mots de passe", "afficher le site"], 0)])

add("s3-1502", MLOPS, "Principes", "Practitioners guide to MLOps (Google Cloud, livre blanc)",
    "https://services.google.com/fh/files/misc/practitioners_guide_to_mlops_whitepaper.pdf", lang="en", level="avancé",
    rtype="rapport institutionnel", dur=120, institution="Google Cloud", year=2021,
    desc="Livre blanc : processus MLOps, gestion des données, expérimentation, monitoring et gouvernance des modèles.",
    kw="MLOps whitepaper monitoring governance", prereq="Notions de MLOps",
    objectives="Décrire le monitoring d'un modèle en production (dérive, performance).", skills="Monitoring ML",
    activity="Relier les indicateurs de dérive du dashboard (PSI) au chapitre monitoring.", verified=WEB, quality="B",
    quiz=[q("La dérive des données (data drift) désigne…", ["un changement de la distribution des entrées", "une panne du disque", "un bug d'affichage"], 0),
          q("Le monitoring d'un modèle en production surveille…", ["ses performances et ses entrées dans le temps", "uniquement le prix du serveur", "le design du site"], 0)])

add("r053", MLOPS, "API", "FastAPI — Tutorial - User Guide", "https://fastapi.tiangolo.com/tutorial/",
    lang="en", level="débutant", rtype="documentation officielle", dur=180, institution="FastAPI",
    desc="Tutoriel officiel : routes, validation Pydantic, dépendances, sécurité, middleware, tests.",
    kw="fastapi pydantic dependencies middleware", prereq="Python",
    objectives="Créer une API REST validée avec Pydantic.", skills="Développement d'API",
    activity="Lire le middleware de latence de app/main.py et expliquer ce qu'il mesure.", verified=WEB, quality="B",
    quiz=[q("Pydantic sert dans FastAPI à…", ["valider les données reçues", "servir les fichiers statiques", "héberger la base"], 0),
          q("Un middleware FastAPI s'exécute…", ["autour de chaque requête", "une seule fois au démarrage", "jamais"], 0)])

add("s3-1503", MLOPS, "API", "FastAPI — Tutoriel (version française)", "https://fastapi.tiangolo.com/fr/tutorial",
    lang="fr", level="débutant", rtype="documentation officielle", dur=180, institution="FastAPI",
    desc="Traduction française communautaire du tutoriel officiel (certaines pages peuvent rester en anglais).",
    kw="fastapi tutoriel routes validation", prereq="Python",
    objectives="Créer une première API avec des paramètres validés.", skills="Développement d'API",
    activity="Ajouter une route /ping à une copie locale de la plateforme et la tester.", verified=WEB, quality="B",
    quiz=[q("Le décorateur @app.get déclare…", ["une route HTTP GET", "une table SQL", "un modèle PyTorch"], 0),
          q("La documentation interactive de FastAPI est disponible sur…", ["/docs", "/admin", "/health"], 0)])

add("r059", MLOPS, "Conteneurs", "Docker — Get started", "https://docs.docker.com/get-started/",
    lang="en", level="débutant", rtype="documentation officielle", dur=90, institution="Docker",
    desc="Notions d'image, de conteneur, de registre et de Dockerfile.",
    kw="docker image container dockerfile", prereq="Ligne de commande",
    objectives="Construire et exécuter une image à partir d'un Dockerfile.", skills="Conteneurisation",
    activity="Construire l'image de la plateforme et lancer /health en local.", quality="B",
    quiz=[q("Une image Docker est…", ["un modèle immuable à partir duquel on lance des conteneurs", "une capture d'écran", "une base de données"], 0),
          q("COPY dans un Dockerfile…", ["copie des fichiers dans l'image", "supprime un conteneur", "ouvre un port"], 0)])

add("s3-1504", MLOPS, "Conteneurs", "Containerize a Python application (Docker docs)", "https://docs.docker.com/guides/python/containerize/",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=45, institution="Docker",
    desc="Guide officiel pour conteneuriser une application Python : Dockerfile, utilisateur non-root, compose.",
    kw="docker python dockerfile non-root", prereq="Docker",
    objectives="Écrire un Dockerfile sûr et léger pour une API Python.", skills="Conteneurisation Python",
    activity="Comparer le Dockerfile du guide avec celui de la plateforme (utilisateur non-root, cache pip).", verified=WEB, quality="B",
    quiz=[q("Pourquoi exécuter le conteneur avec un utilisateur non-root ?", ["Pour limiter l'impact d'une faille", "Pour accélérer pip", "Pour réduire la taille de l'image"], 0),
          q("Copier requirements.txt avant le code permet…", ["de profiter du cache des couches Docker", "de chiffrer le code", "d'éviter Python"], 0)])

add("s3-1505", MLOPS, "Hébergement", "Deploy for Free (Render docs)", "https://render.com/docs/free",
    lang="en", level="débutant", rtype="documentation officielle", dur=20, institution="Render",
    desc="Limites des instances gratuites : mise en veille après inactivité, disque éphémère, heures mensuelles.",
    kw="render free instance spin down ephemeral", prereq="Aucun",
    objectives="Expliquer pourquoi le modèle est stocké dans Neon et non sur le disque du conteneur.", skills="Hébergement cloud",
    activity="Relever dans la page la durée d'inactivité avant mise en veille.", verified=WEB, quality="B",
    quiz=[q("Sur une instance gratuite Render, le disque local est…", ["éphémère : il disparaît au redémarrage", "sauvegardé chaque heure", "partagé avec Neon"], 0),
          q("Une instance gratuite inactive est…", ["mise en veille puis redémarrée à la requête suivante", "supprimée", "facturée"], 0)])

add("s3-1506", MLOPS, "Principes", "Rules of Machine Learning: Best Practices for ML Engineering (Google)",
    "https://developers.google.com/machine-learning/guides/rules-of-ml", lang="en", level="intermédiaire", rtype="guide pratique",
    dur=60, institution="Google Machine Learning Education", authors="M. Zinkevich",
    desc="43 règles issues de la pratique : commencer simple, instrumenter, surveiller, éviter le biais entraînement-service.",
    kw="rules of ML training-serving skew monitoring", prereq="Bases du ML",
    objectives="Identifier le risque de biais entraînement-service (training-serving skew).", skills="Ingénierie ML",
    activity="Montrer comment app/feedback_rules.py évite un biais entre entraînement et inférence.", quality="B",
    quiz=[q("Le « training-serving skew » est…", ["une différence entre les données vues à l'entraînement et en production", "une erreur de syntaxe", "une panne réseau"], 0),
          q("La première règle recommande de…", ["ne pas craindre de lancer un produit sans ML au début", "commencer par le modèle le plus complexe", "ne jamais mesurer"], 0)])

# ------------------------------------------------------------------ Statistiques et probabilités
add("s3-1601", ST, "Fondamentaux", "OpenIntro Statistics (4e édition, gratuite)", "https://www.openintro.org/book/os/",
    lang="en", level="débutant", rtype="livre", dur=1800, institution="OpenIntro", authors="D. Diez, M. Çetinkaya-Rundel, C. Barr", year=2019,
    desc="Manuel libre d'introduction : données, probabilités, inférence, tests, régression.",
    kw="statistics inference hypothesis test regression", prereq="Aucun",
    objectives="Formuler et interpréter un test d'hypothèse.", skills="Inférence statistique",
    activity="Interpréter un intervalle de confiance à 95 % de la différence B − A du dashboard.", verified=WEB, quality="A",
    quiz=[q("Une p-value de 0,03 signifie…", ["des données au moins aussi extrêmes ont 3 % de chances si H0 est vraie", "H0 a 3 % de chances d'être vraie", "l'effet est grand"], 0),
          q("Un intervalle de confiance qui contient 0 pour une différence indique…", ["que la différence n'est pas significative au seuil choisi", "un effet certain", "une erreur de calcul"], 0)])

add("s3-1602", ST, "Fondamentaux", "Seeing Theory — A visual introduction to probability and statistics (Brown University)",
    "https://seeing-theory.brown.edu/", lang="en", level="débutant", rtype="cours en ligne", dur=120, institution="Brown University",
    desc="Visualisations interactives : probabilités, distributions, inférence fréquentiste et bayésienne, régression.",
    kw="probability visualization distributions bayesian", prereq="Aucun",
    objectives="Visualiser la loi des grands nombres et le théorème central limite.", skills="Intuition probabiliste",
    activity="Utiliser la page sur le théorème central limite et expliquer pourquoi le test de Welch utilise des moyennes.", quality="A",
    quiz=[q("Le théorème central limite dit que la moyenne d'un grand échantillon…", ["suit approximativement une loi normale", "est toujours nulle", "est uniforme"], 0),
          q("La loi des grands nombres dit que la moyenne empirique…", ["converge vers l'espérance", "diverge", "reste égale au premier tirage"], 0)])

add("s3-1603", ST, "Fondamentaux", "18.05 Introduction to Probability and Statistics (MIT OpenCourseWare)",
    "https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2014/", lang="en", level="intermédiaire",
    rtype="cours universitaire", dur=1800, institution="Massachusetts Institute of Technology (MIT OpenCourseWare)",
    desc="Cours complet : probabilités, variables aléatoires, inférence bayésienne et fréquentiste, tests, bootstrap.",
    kw="probability statistics bayesian frequentist bootstrap", prereq="Calcul différentiel et intégral",
    objectives="Comparer les approches bayésienne et fréquentiste.", skills="Probabilités et inférence",
    activity="Calculer un intervalle bootstrap de la note moyenne des étudiants à partir d'un export CSV.", quality="A",
    quiz=[q("Le bootstrap consiste à…", ["rééchantillonner avec remise les données observées", "collecter de nouvelles données", "supprimer les valeurs extrêmes"], 0),
          q("En inférence bayésienne, on met à jour…", ["une loi a priori en loi a posteriori", "la taille de l'échantillon", "le seuil alpha"], 0)])

add("s3-1604", ST, "Algèbre linéaire", "18.06SC Linear Algebra (MIT OpenCourseWare, Gilbert Strang)",
    "https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011", lang="en", level="intermédiaire", rtype="cours universitaire",
    dur=2400, institution="Massachusetts Institute of Technology (MIT OpenCourseWare)", authors="G. Strang",
    desc="Cours de référence : systèmes linéaires, espaces vectoriels, valeurs propres, SVD — base de la factorisation et de la LSA.",
    kw="linear algebra SVD eigenvalues projections", prereq="Aucun",
    objectives="Comprendre la SVD utilisée par la LSA de la composante sémantique.", skills="Algèbre linéaire",
    activity="Calculer la SVD d'une matrice 3×2 avec numpy et interpréter les valeurs singulières.", verified=WEB, quality="A",
    quiz=[q("La SVD décompose une matrice en…", ["U Σ Vᵀ", "A + B", "une seule valeur propre"], 0),
          q("La LSA garde les k plus grandes valeurs singulières pour…", ["obtenir une représentation compacte et débruitée", "augmenter la dimension", "chiffrer le texte"], 0)])

add("s3-1605", ST, "Tests statistiques", "scipy.stats.ttest_ind — documentation (test de Student / Welch)",
    "https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_ind.html", lang="en", level="intermédiaire",
    rtype="documentation officielle", dur=20, institution="SciPy",
    desc="Documentation de la fonction utilisée pour l'A/B test : option equal_var=False pour le test de Welch.",
    kw="t-test welch scipy p-value", prereq="Test d'hypothèse",
    objectives="Appeler correctement un test de Welch et lire son résultat.", skills="Tests statistiques en Python",
    activity="Recalculer le test de l'onglet A/B à partir de l'export CSV des résultats par étudiant.", quality="B",
    quiz=[q("equal_var=False dans ttest_ind correspond…", ["au test de Welch", "au test du khi-deux", "à une régression"], 0),
          q("Le test de Welch est préférable quand…", ["les variances des groupes peuvent différer", "les groupes sont identiques", "il n'y a qu'un groupe"], 0)])

# ------------------------------------------------------------------ Optimisation
add("s3-1701", OPT, "Optimisation convexe", "Convex Optimization (Boyd & Vandenberghe, livre gratuit)", "https://web.stanford.edu/~boyd/cvxbook/",
    lang="en", level="avancé", rtype="livre", dur=3000, institution="Stanford University / Cambridge University Press",
    authors="S. Boyd, L. Vandenberghe", year=2004,
    desc="Manuel de référence en libre accès : ensembles et fonctions convexes, dualité, algorithmes.",
    kw="convex optimization duality gradient methods", prereq="Algèbre linéaire, analyse",
    objectives="Reconnaître un problème convexe et ses conditions d'optimalité.", skills="Optimisation convexe",
    activity="Montrer que la perte de régression logistique est convexe.", ref="Boyd & Vandenberghe, Cambridge University Press, 2004",
    peer=True, verified=WEB, quality="A",
    quiz=[q("Pour une fonction convexe, un minimum local est…", ["un minimum global", "toujours un maximum", "impossible"], 0),
          q("La dualité de Lagrange fournit…", ["une borne sur la valeur optimale", "la solution exacte toujours", "un jeu de données"], 0)])

add("s3-1702", OPT, "Optimisation convexe", "EE364A : Convex Optimization I (Stanford Engineering Everywhere)", "https://see.stanford.edu/Course/EE364A",
    lang="en", level="avancé", rtype="cours universitaire", dur=1800, institution="Stanford University",
    desc="Cours vidéo complet associé au livre : modélisation, dualité, méthodes de point intérieur.",
    kw="convex optimization course stanford lectures", prereq="Algèbre linéaire",
    objectives="Modéliser un problème d'optimisation sous forme convexe.", skills="Modélisation mathématique",
    activity="Formuler le choix d'un λ de MMR comme un problème d'optimisation sous contrainte de pertinence minimale.",
    verified=WEB, quality="A",
    quiz=[q("Une contrainte d'égalité affine dans un problème convexe est…", ["autorisée", "interdite", "toujours non convexe"], 0),
          q("Les méthodes de point intérieur résolvent…", ["des problèmes convexes avec contraintes", "uniquement des tris", "des graphes de navigation"], 0)])

add("s3-1703", OPT, "Optimisation pour le deep learning", "Adam: A Method for Stochastic Optimization", "https://arxiv.org/abs/1412.6980",
    lang="en", level="avancé", rtype="prépublication (version publiée : ICLR 2015)", dur=45, institution="arXiv",
    authors="D. P. Kingma, J. Ba", year=2014,
    desc="Optimiseur à moments adaptatifs utilisé pour entraîner SASRec (lr = 0,001 offline, 0,003 sur la plateforme).",
    kw="Adam optimizer adaptive moments", prereq="Descente de gradient",
    objectives="Expliquer les deux moments estimés par Adam et leur correction de biais.", skills="Optimisation stochastique",
    activity="Comparer la courbe de perte de SASRec avec lr = 0,001 et 0,01 sur la simulation.", ref="Kingma & Ba, ICLR 2015", quality="A",
    quiz=[q("Adam estime…", ["la moyenne et la variance non centrée des gradients", "uniquement la valeur de la perte", "la taille du batch"], 0),
          q("La correction de biais d'Adam est utile…", ["au début de l'entraînement", "uniquement à la fin", "jamais"], 0)])

add("s3-1704", OPT, "Optimisation pour le deep learning", "Dive into Deep Learning — Optimization Algorithms", "https://d2l.ai/chapter_optimization/",
    lang="en", level="intermédiaire", rtype="livre", dur=240, institution="Dive into Deep Learning (d2l.ai)",
    authors="A. Zhang, Z. C. Lipton, M. Li, A. J. Smola",
    desc="SGD, momentum, Adagrad, RMSProp, Adam et planification du taux d'apprentissage, avec code.",
    kw="SGD momentum RMSProp Adam learning rate schedule", prereq="Descente de gradient",
    objectives="Comparer expérimentalement plusieurs optimiseurs.", skills="Réglage de l'entraînement",
    activity="Exécuter le notebook momentum et décrire l'effet du coefficient.", quality="A",
    quiz=[q("Le momentum aide à…", ["accélérer dans les directions constantes et amortir les oscillations", "supprimer le gradient", "augmenter le surapprentissage"], 0),
          q("Un planning de taux d'apprentissage consiste à…", ["faire varier le taux pendant l'entraînement", "fixer le taux à zéro", "changer de jeu de données"], 0)])

# ------------------------------------------------------------------ Éthique et protection des données
add("s3-1801", ETH, "Cadre marocain", "Loi n° 09-08 relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel (texte officiel)",
    "https://adala.justice.gov.ma/api/uploads/2024/04/30/Protection%20des%20personnes%20physiques-1714464099884.pdf", lang="fr",
    level="débutant", rtype="texte réglementaire", dur=60, institution="Ministère de la Justice du Royaume du Maroc (portail Adala)", year=2009,
    desc="Texte de la loi marocaine sur la protection des données personnelles, cadre exigé par l'énoncé (consentement, droits d'accès, de rectification et d'opposition).",
    kw="loi 09-08 données personnelles consentement CNDP Maroc", prereq="Aucun",
    objectives="Identifier les droits des personnes et les obligations du responsable de traitement.", skills="Conformité juridique (notions)",
    activity="Relier chaque droit de la loi à une fonction de la page « Confidentialité » de SIE-Learn.", verified=WEB, quality="A",
    quiz=[q("L'autorité de contrôle prévue par la loi 09-08 est…", ["la CNDP", "la CNIL", "l'UNESCO"], 0),
          q("Le consentement doit être…", ["libre, spécifique et éclairé", "implicite", "obtenu après la collecte"], 0)])

add("s3-1802", ETH, "Cadre européen", "Les fiches pratiques IA (CNIL)", "https://www.cnil.fr/fr/les-fiches-pratiques-ia",
    lang="fr", level="intermédiaire", rtype="guide pratique", dur=120, institution="CNIL",
    desc="Recommandations de la CNIL pour développer un système d'IA conforme au RGPD : finalité, base légale, minimisation, droits.",
    kw="CNIL RGPD IA finalité minimisation base légale", prereq="Notions de RGPD",
    objectives="Appliquer les principes de finalité et de minimisation à un système de recommandation.", skills="Protection des données dès la conception",
    activity="Vérifier que chaque donnée collectée par SIE-Learn a une finalité documentée.", verified=WEB, quality="A",
    quiz=[q("Le principe de minimisation impose de…", ["ne collecter que les données nécessaires à la finalité", "collecter un maximum de données", "garder les données indéfiniment"], 0),
          q("Une finalité doit être…", ["déterminée, explicite et légitime", "vague pour rester flexible", "secrète"], 0)])

add("s3-1803", ETH, "Cadre européen", "Recommandations de la CNIL sur l'application du RGPD au développement des systèmes d'IA (PDF)",
    "https://www.cnil.fr/sites/cnil/files/2024-04/recommandation_sur_l_application_du_rgpd_au_developpement_des_systemes_d_intelligence_artificielle_1.pdf",
    lang="fr", level="avancé", rtype="guide pratique", dur=120, institution="CNIL", year=2024,
    desc="Version PDF des premières recommandations : constitution des bases d'entraînement, information des personnes, exercice des droits.",
    kw="CNIL RGPD base d'entraînement droits effacement", prereq="Notions de RGPD",
    objectives="Comprendre l'impact d'une demande d'effacement sur un modèle déjà entraîné.", skills="Conformité des données d'entraînement",
    activity="Comparer la section sur l'exercice des droits avec la politique d'effacement de MODEL_CARD.md.", verified=WEB, quality="A",
    quiz=[q("Après une demande d'effacement, un modèle déjà entraîné…", ["doit être évalué au cas par cas (réentraînement, filtrage, documentation)", "est automatiquement effacé", "n'est jamais concerné"], 0),
          q("Informer les personnes dont les données servent à l'entraînement est…", ["une obligation de transparence", "facultatif", "interdit"], 0)])

add("s3-1804", ETH, "Cadre européen", "Guide d'auto-évaluation pour les systèmes d'intelligence artificielle (CNIL)",
    "https://www.cnil.fr/fr/intelligence-artificielle/guide", lang="fr", level="intermédiaire", rtype="guide pratique", dur=90, institution="CNIL",
    desc="Grille d'auto-évaluation : objectifs, données, entraînement, mise en production, droits des personnes.",
    kw="CNIL auto-évaluation IA conformité", prereq="Aucun",
    objectives="Auditer un système d'IA à l'aide d'une grille structurée.", skills="Audit de conformité",
    activity="Remplir trois questions de la grille pour SIE-Learn.", verified=WEB, quality="A",
    quiz=[q("Un guide d'auto-évaluation sert à…", ["identifier les points de conformité à améliorer", "certifier légalement un système", "remplacer un juriste"], 0),
          q("La conformité complète d'un système…", ["nécessite une validation juridique appropriée", "est garantie par un test automatisé", "est automatique avec un consentement"], 0)])

add("s3-1805", ETH, "Cadre européen", "Règlement (UE) 2024/1689 sur l'intelligence artificielle (AI Act) — EUR-Lex",
    "https://eur-lex.europa.eu/eli/reg/2024/1689/oj", lang="en", level="avancé", rtype="texte réglementaire", dur=240,
    institution="Union européenne (EUR-Lex)", year=2024,
    desc="Texte officiel de l'AI Act : approche par les risques ; certains systèmes d'IA utilisés dans l'éducation sont classés à haut risque (annexe III).",
    kw="AI Act high-risk education annex III", prereq="Aucun",
    objectives="Expliquer l'approche par les risques et le cas des systèmes éducatifs.", skills="Réglementation de l'IA",
    activity="Déterminer si un système de recommandation de ressources (sans notation des étudiants) relève de l'annexe III, en justifiant.",
    ref="Règlement (UE) 2024/1689 du 13 juin 2024", verified=WEB, quality="A",
    quiz=[q("L'AI Act classe les systèmes d'IA selon…", ["leur niveau de risque", "leur langage de programmation", "leur prix"], 0),
          q("Le domaine de l'éducation apparaît dans l'AI Act…", ["dans la liste des usages potentiellement à haut risque", "uniquement comme usage interdit", "nulle part"], 0)])

add("s3-1806", ETH, "Gestion des risques", "AI Risk Management Framework (AI RMF 1.0) — NIST AI 100-1",
    "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf", lang="en", level="intermédiaire", rtype="rapport institutionnel", dur=120,
    institution="National Institute of Standards and Technology (NIST)", year=2023,
    desc="Cadre volontaire de gestion des risques de l'IA : fonctions Govern, Map, Measure, Manage ; caractéristiques d'une IA digne de confiance.",
    kw="NIST AI RMF govern map measure manage trustworthy", prereq="Aucun",
    objectives="Appliquer les quatre fonctions du cadre à un système de recommandation éducatif.", skills="Gestion des risques IA",
    activity="Remplir une ligne Map / Measure pour le risque « bulle de filtres ».", ref="NIST AI 100-1, janvier 2023", verified=WEB, quality="A",
    quiz=[q("Les quatre fonctions de l'AI RMF sont…", ["Govern, Map, Measure, Manage", "Train, Test, Deploy, Delete", "Plan, Do, Check, Act"], 0),
          q("L'AI RMF est…", ["un cadre volontaire", "une loi européenne", "une norme obligatoire au Maroc"], 0)])

add("s3-1807", ETH, "Équité", "Fairlearn — User Guide : Assessment", "https://fairlearn.org/main/user_guide/assessment/",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=60, institution="Fairlearn (projet open source)",
    desc="Évaluer l'équité d'un modèle : métriques désagrégées par groupe, parité démographique, égalité des chances.",
    kw="fairlearn demographic parity equalized odds metricframe", prereq="Métriques de classification",
    objectives="Calculer des métriques par groupe et des écarts d'équité.", skills="Évaluation de l'équité",
    activity="Calculer l'écart de HR entre TN et TA et le comparer à l'onglet Équité.", verified=WEB, quality="B",
    quiz=[q("La parité démographique compare…", ["les taux de décisions positives entre groupes", "la précision globale", "la latence par groupe"], 0),
          q("Un MetricFrame sert à…", ["désagréger une métrique par groupe", "entraîner un modèle", "chiffrer un fichier"], 0)])

add("s3-1808", ETH, "Équité", "Fairness and Machine Learning: Limitations and Opportunities", "https://fairmlbook.org/",
    lang="en", level="avancé", rtype="livre", dur=1800, institution="MIT Press", authors="S. Barocas, M. Hardt, A. Narayanan", year=2023,
    desc="Manuel en libre accès : définitions de l'équité, causalité, limites des critères statistiques.",
    kw="fairness criteria causality discrimination", prereq="Probabilités",
    objectives="Comparer les critères d'indépendance, de séparation et de suffisance.", skills="Équité algorithmique",
    activity="Expliquer pourquoi plusieurs critères d'équité ne peuvent pas être satisfaits simultanément en général.",
    ref="Barocas, Hardt & Narayanan, MIT Press, 2023", peer=True, verified=WEB, quality="A",
    quiz=[q("Le critère de « séparation » correspond à…", ["l'égalité des taux d'erreur conditionnellement à la vraie classe", "l'égalité des taux de décision", "l'absence de données"], 0),
          q("Des critères d'équité différents sont…", ["souvent incompatibles entre eux", "toujours équivalents", "inutiles"], 0)])

add("s3-1809", ETH, "Documentation", "Datasheets for Datasets", "https://arxiv.org/abs/1803.09010",
    lang="en", level="intermédiaire", rtype="prépublication (version publiée : Communications of the ACM, 2021)", dur=45, institution="arXiv",
    authors="T. Gebru et al.", year=2018,
    desc="Questions standard pour documenter un jeu de données : motivation, composition, collecte, usages, maintenance.",
    kw="datasheets dataset documentation", prereq="Aucun",
    objectives="Rédiger une fiche de données (DATA_CARD) honnête.", skills="Documentation des données",
    activity="Compléter DATA_CARD.md avec la section « usages déconseillés ».", ref="Gebru et al., Communications of the ACM 64(12), 2021", verified=WEB, quality="A",
    quiz=[q("Une datasheet documente notamment…", ["comment et pourquoi les données ont été collectées", "la couleur du site", "le prix du serveur"], 0),
          q("Documenter les usages déconseillés sert à…", ["éviter des réutilisations inappropriées", "augmenter la taille du dataset", "cacher les limites"], 0)])

add("r050", ETH, "Documentation", "Model Cards for Model Reporting", "https://arxiv.org/abs/1810.03993",
    lang="en", level="intermédiaire", rtype="prépublication (version publiée : ACM FAT* 2019)", dur=40, institution="arXiv",
    authors="M. Mitchell et al.", year=2018,
    desc="Fiche standard d'un modèle : usage prévu, données, métriques désagrégées, limites, considérations éthiques.",
    kw="model card documentation fairness", prereq="Aucun",
    objectives="Rédiger une Model Card pour le moteur de SIE-Learn.", skills="Documentation des modèles",
    activity="Vérifier que MODEL_CARD.md distingue résultats offline, simulés et réels.",
    ref="Mitchell et al., ACM FAT* 2019", doi="10.1145/3287560.3287596", verified=WEB, quality="A",
    quiz=[q("Une Model Card contient notamment…", ["l'usage prévu et les limites du modèle", "le code source complet", "les mots de passe"], 0),
          q("Pourquoi rapporter des métriques désagrégées par groupe ?", ["Pour révéler des écarts de performance cachés par la moyenne", "Pour simplifier", "Pour réduire les données"], 0)])

# ------------------------------------------------------------------ Explainable AI
add("s3-1901", XAI, "Fondamentaux", "Interpretable Machine Learning (Christoph Molnar, livre en ligne)", "https://christophm.github.io/interpretable-ml-book/",
    lang="en", level="intermédiaire", rtype="livre", dur=1200, authors="C. Molnar", institution=None, source="christophm.github.io",
    desc="Livre en libre accès : modèles interprétables, importance des variables, LIME, valeurs de Shapley, exemples contrefactuels.",
    kw="interpretability LIME SHAP counterfactual feature importance", prereq="Bases du ML",
    objectives="Distinguer explications globales et locales.", skills="Explicabilité",
    activity="Classer les explications de SIE-Learn (raisons, scores) en globales ou locales.", verified=WEB, quality="B",
    quiz=[q("Une explication locale porte sur…", ["une prédiction particulière", "tout le modèle", "le jeu de données entier"], 0),
          q("Une explication contrefactuelle indique…", ["ce qui devrait changer pour obtenir un autre résultat", "le code du modèle", "la taille du modèle"], 0)])

add("s3-1902", XAI, "Méthodes", "A Unified Approach to Interpreting Model Predictions (SHAP)", "https://arxiv.org/abs/1705.07874",
    lang="en", level="avancé", rtype="prépublication (version publiée : NeurIPS 2017)", dur=60, institution="arXiv",
    authors="S. M. Lundberg, S.-I. Lee", year=2017,
    desc="Valeurs de Shapley pour attribuer une prédiction aux variables d'entrée.",
    kw="SHAP shapley values attribution", prereq="Bases du ML, notions de théorie des jeux",
    objectives="Expliquer la propriété d'additivité des valeurs SHAP.", skills="Attribution de prédictions",
    activity="Relier la décomposition du score final (sémantique, séquentiel, préférences) à une attribution additive.",
    ref="Lundberg & Lee, NeurIPS 2017", quality="A",
    quiz=[q("Les valeurs SHAP d'une prédiction…", ["s'additionnent pour retrouver l'écart à la valeur de base", "sont toujours positives", "ne dépendent pas des variables"], 0),
          q("Les valeurs de Shapley viennent…", ["de la théorie des jeux coopératifs", "de la cryptographie", "de la vision"], 0)])

add("s3-1903", XAI, "Méthodes", "\"Why Should I Trust You?\" Explaining the Predictions of Any Classifier (LIME)", "https://arxiv.org/abs/1602.04938",
    lang="en", level="avancé", rtype="prépublication (version publiée : KDD 2016)", dur=60, institution="arXiv",
    authors="M. T. Ribeiro, S. Singh, C. Guestrin", year=2016,
    desc="Explications locales par un modèle simple ajusté autour de la prédiction à expliquer.",
    kw="LIME local surrogate explanation", prereq="Bases du ML",
    objectives="Décrire le principe d'un modèle de substitution local.", skills="Explications locales",
    activity="Proposer une explication LIME pour une recommandation (quels mots du titre comptent ?).", ref="Ribeiro et al., ACM KDD 2016", quality="A",
    quiz=[q("LIME explique une prédiction en…", ["ajustant un modèle simple sur des perturbations autour de l'exemple", "réentraînant le modèle complet", "supprimant les données"], 0),
          q("LIME est…", ["agnostique au modèle", "réservé aux arbres", "réservé aux images"], 0)])

add("s3-1904", XAI, "Recommandation explicable", "Explainable Recommendation: A Survey and New Perspectives", "https://arxiv.org/abs/1804.11192",
    lang="en", level="avancé", rtype="prépublication (version publiée : Foundations and Trends in Information Retrieval, 2020)", dur=120,
    institution="arXiv", authors="Y. Zhang, X. Chen", year=2018,
    desc="Revue des méthodes d'explication en recommandation : explications par contenu, par voisins, textuelles, post-hoc.",
    kw="explainable recommendation survey post-hoc", prereq="Systèmes de recommandation",
    objectives="Classer les explications de SIE-Learn selon la typologie de la revue.", skills="Recommandation explicable",
    activity="Comparer une explication « proche de X que vous avez consulté » et une explication par profil.",
    ref="Zhang & Chen, Foundations and Trends in IR 14(1), 2020", quality="A",
    quiz=[q("Une explication « parce que vous avez aimé X » est de type…", ["basé sur l'historique (item-based)", "aléatoire", "démographique"], 0),
          q("Une explication post-hoc est produite…", ["après coup, par un module séparé du modèle", "avant l'entraînement", "par l'utilisateur"], 0)])

add("s3-1905", XAI, "Fondamentaux", "Explainable AI : principes (NIST IR 8312)", "https://nvlpubs.nist.gov/nistpubs/ir/2021/NIST.IR.8312.pdf",
    lang="en", level="intermédiaire", rtype="rapport institutionnel", dur=60, institution="National Institute of Standards and Technology (NIST)",
    authors="P. J. Phillips et al.", year=2021,
    desc="Quatre principes d'une IA explicable : explication, pertinence pour l'utilisateur, exactitude de l'explication, limites de connaissance.",
    kw="explainable AI principles NIST meaningful accuracy limits", prereq="Aucun",
    objectives="Évaluer les explications de SIE-Learn selon les quatre principes.", skills="Évaluation des explications",
    activity="Vérifier qu'aucune explication de la plateforme n'affirme une information absente du profil.", ref="NIST IR 8312, 2021", quality="A",
    quiz=[q("Le principe « knowledge limits » demande que le système…", ["signale quand il sort de son domaine de compétence", "explique tout parfaitement", "cache ses limites"], 0),
          q("Une explication « exacte » doit…", ["refléter réellement le fonctionnement du système", "être la plus courte possible", "plaire à l'utilisateur"], 0)])

add("s3-1810", ETH, "Cadre européen", "IA : les grands principes pour se mettre en conformité (CNIL)",
    "https://cnil.fr/fr/ia-les-grands-principes-pour-se-mettre-en-conformite", lang="fr", level="débutant", rtype="guide pratique", dur=30,
    institution="CNIL",
    desc="Synthèse courte des principes à respecter lors de la conception d'un système d'IA (finalité, base légale, minimisation, sécurité, droits).",
    kw="CNIL IA conformité principes RGPD", prereq="Aucun",
    objectives="Lister les principes de protection des données applicables à un projet d'IA.", skills="Protection des données (notions)",
    activity="Associer chaque principe à une fonctionnalité de SIE-Learn (consentement, export, suppression).", verified=WEB, quality="A",
    quiz=[q("La base légale d'un traitement doit être…", ["identifiée avant la collecte", "choisie après le déploiement", "facultative"], 0),
          q("La sécurité des données est…", ["une obligation du responsable de traitement", "optionnelle pour un prototype", "assurée par le navigateur seul"], 0)])
