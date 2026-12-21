"""Learning Analytics, Educational Data Mining, Knowledge Tracing, IA pour l'éducation, STI, pédagogie numérique."""
from .helpers import WEB, add, q

LA, EDM, KT, AIED, ITS, PED = ("Learning Analytics", "Educational Data Mining", "Knowledge Tracing",
                               "IA pour l'éducation", "Systèmes tutoriels intelligents", "Pédagogie numérique")

# ------------------------------------------------------------------ Learning Analytics
add("s3-701", LA, "Fondamentaux", "Handbook of Learning Analytics — Second edition (SoLAR)", "https://solaresearch.org/hla-22/",
    lang="en", level="intermédiaire", rtype="livre", dur=1200, institution="Society for Learning Analytics Research (SoLAR)",
    authors="C. Lang, G. Siemens, A. F. Wise, D. Gašević, A. Merceron (éd.)", year=2022,
    desc="Ouvrage collectif en libre accès : méthodes, tableaux de bord, éthique, prédiction, apprentissage collaboratif.",
    kw="learning analytics handbook dashboards ethics prediction", prereq="Notions de statistiques",
    objectives="Situer les tableaux de bord et les modèles prédictifs dans le champ des learning analytics.",
    skills="Analyse des traces d'apprentissage", activity="Lire le chapitre sur les tableaux de bord et critiquer le dashboard admin SIE-Learn.",
    ref="Lang et al. (éd.), SoLAR, 2022", peer=True, verified=WEB, quality="A",
    quiz=[q("Les learning analytics visent à…", ["comprendre et améliorer l'apprentissage à partir des traces", "remplacer les enseignants", "noter automatiquement tous les examens"], 0),
          q("Un risque des tableaux de bord étudiants est…", ["d'induire des comparaisons démotivantes", "d'être toujours neutres", "de supprimer les données"], 0)])

add("s3-702", LA, "Fondamentaux", "Handbook of Learning Analytics — First edition (SoLAR)", "https://dx.doi.org/10.18608/hla17",
    lang="en", level="intermédiaire", rtype="livre", dur=1200, institution="Society for Learning Analytics Research (SoLAR)",
    authors="C. Lang, G. Siemens, A. Wise, D. Gašević (éd.)", year=2017,
    desc="Première édition en libre accès : fondements, techniques (prédiction, analyse de réseaux, texte) et applications.",
    kw="learning analytics methods prediction network analysis", prereq="Statistiques de base",
    objectives="Connaître les grandes familles de méthodes de learning analytics.", skills="Méthodes de LA",
    activity="Comparer un chapitre de la 1re édition avec son équivalent de la 2e édition.",
    ref="Lang et al. (éd.), SoLAR, 2017", doi="10.18608/hla17", peer=True, verified=WEB, quality="A",
    quiz=[q("Un DOI permet…", ["d'identifier durablement une publication", "de chiffrer un fichier", "de mesurer une latence"], 0),
          q("L'analyse de réseaux sociaux en LA étudie…", ["les interactions entre apprenants", "la vitesse du réseau Wi-Fi", "les pixels d'une image"], 0)])

add("s3-703", LA, "Données ouvertes", "Open University Learning Analytics Dataset (OULAD)", "https://research.stem.open.ac.uk/ouanalyse/dataset/",
    lang="en", level="intermédiaire", rtype="jeu de données", dur=90, institution="The Open University (Royaume-Uni)",
    desc="Traces VLE, résultats et données démographiques anonymisées de plus de 30 000 étudiants ; cité dans l'énoncé.",
    kw="OULAD dataset VLE clicks dropout", prereq="pandas",
    objectives="Explorer un jeu de traces LMS et formuler une question de recherche.", skills="Analyse exploratoire",
    activity="Comparer la structure d'OULAD avec nos tables events et users.", quality="A",
    quiz=[q("OULAD contient notamment…", ["des clics dans l'environnement d'apprentissage", "des images médicales", "des transactions bancaires"], 0),
          q("Pourquoi utiliser un jeu de données public ?", ["Pour comparer ses résultats à ceux d'autres travaux", "Pour éviter toute éthique", "Pour remplacer la collecte réelle exigée"], 0)])

add("s3-704", LA, "Outils", "Moodle — Analytics (documentation)", "https://docs.moodle.org/en/Analytics",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=45, institution="Moodle HQ",
    desc="Modèles prédictifs intégrés à Moodle (étudiants à risque), indicateurs et cibles.",
    kw="moodle analytics prediction at-risk students", prereq="Usage d'un LMS",
    objectives="Décrire comment un LMS calcule des indicateurs prédictifs.", skills="Analytics dans un LMS",
    activity="Lister les indicateurs Moodle qui existent aussi dans SIE-Learn.", quality="B",
    quiz=[q("Un modèle « étudiants à risque » cherche à…", ["repérer tôt un risque de décrochage", "classer les cours par prix", "supprimer des comptes"], 0),
          q("Un indicateur dans Moodle Analytics est…", ["une caractéristique calculée à partir des traces", "un mot de passe", "un thème graphique"], 0)])

add("s3-705", LA, "Conférences", "International Conference on Learning Analytics & Knowledge (LAK) — actes ACM",
    "https://dl.acm.org/conference/lak", lang="en", level="avancé", rtype="actes de conférence", dur=120,
    institution="ACM Digital Library / SoLAR",
    desc="Actes de la conférence LAK : principale venue scientifique du domaine (certains articles en accès libre).",
    kw="LAK conference proceedings learning analytics", prereq="Bases de LA",
    objectives="Trouver des articles récents et évalués par les pairs sur un sujet de LA.", skills="Recherche bibliographique",
    activity="Trouver un article LAK sur la recommandation de ressources et noter son protocole.", peer=True, free=False, quality="A",
    quiz=[q("Les actes LAK contiennent…", ["des articles évalués par les pairs", "uniquement des billets de blog", "des brevets"], 0),
          q("Pourquoi préférer une source évaluée par les pairs ?", ["Elle a été relue par des experts du domaine", "Elle est toujours gratuite", "Elle est plus courte"], 0)])

# ------------------------------------------------------------------ Educational Data Mining
add("r036", EDM, "Jeux de données", "EdNet : A Large-Scale Hierarchical Dataset in Education", "https://arxiv.org/abs/1912.03072",
    lang="en", level="intermédiaire", rtype="prépublication (version publiée : AIED 2020)", dur=45, institution="arXiv",
    authors="Y. Choi et al.", year=2019,
    desc="Présentation d'EdNet (KT1–KT4), le jeu de données de notre évaluation offline : plus de 780 000 étudiants.",
    kw="EdNet dataset knowledge tracing hierarchical", prereq="Notion de séquence d'interactions",
    objectives="Décrire les quatre niveaux de granularité d'EdNet.", skills="Compréhension d'un dataset éducatif",
    activity="Expliquer pourquoi KT1 suffit pour la recommandation de la prochaine question.",
    ref="Choi et al., AIED 2020", verified=WEB, path_step=12, quality="A",
    quiz=[q("EdNet-KT1 enregistre principalement…", ["les réponses des étudiants aux questions", "les vidéos regardées uniquement", "les notes finales"], 0),
          q("Les questions EdNet portent sur…", ["la préparation au TOEIC", "le Master SIE", "la blockchain"], 0)])

add("s3-801", EDM, "Revues", "Journal of Educational Data Mining (JEDM)", "https://jedm.educationaldatamining.org/",
    lang="en", level="avancé", rtype="revue scientifique", dur=120, institution="International Educational Data Mining Society",
    desc="Revue en libre accès, évaluée par les pairs, de la communauté EDM.",
    kw="JEDM journal educational data mining open access", prereq="Bases de fouille de données",
    objectives="Identifier un article récent et pertinent pour la recommandation éducative.", skills="Veille scientifique",
    activity="Trouver un article JEDM sur la recommandation et résumer sa méthode d'évaluation.", peer=True, verified=WEB, quality="A",
    quiz=[q("Le JEDM est…", ["une revue évaluée par les pairs en libre accès", "un logiciel", "un jeu de données"], 0),
          q("La fouille de données éducatives cherche à…", ["découvrir des régularités utiles dans des données d'apprentissage", "remplacer les cours", "chiffrer les données"], 0)])

add("s3-802", EDM, "Conférences", "International Educational Data Mining Society — conférences EDM", "https://educationaldatamining.org/",
    lang="en", level="intermédiaire", rtype="actes de conférence", dur=60, institution="International Educational Data Mining Society",
    desc="Société savante EDM : conférence annuelle, actes en libre accès, jeux de données et ressources.",
    kw="EDM conference proceedings society", prereq="Aucun",
    objectives="Naviguer dans les actes EDM pour trouver des travaux comparables.", skills="Recherche bibliographique",
    activity="Trouver dans les actes EDM un article sur le knowledge tracing.", peer=True, verified=WEB, quality="A",
    quiz=[q("Les actes de la conférence EDM sont…", ["en libre accès", "uniquement payants", "confidentiels"], 0),
          q("Le knowledge tracing est un sujet…", ["central de la communauté EDM", "sans lien avec l'éducation", "réservé à la vision"], 0)])

add("s3-803", EDM, "Jeux de données", "MOOCCubeX — dépôt officiel", "https://github.com/THU-KEG/MOOCCubeX",
    lang="en", level="intermédiaire", rtype="jeu de données", dur=60, institution="Tsinghua University (THU-KEG)",
    desc="Grand dépôt de cours, vidéos, concepts et graphe de prérequis ; cité par l'énoncé pour la Piste 1.",
    kw="MOOCCubeX prerequisites concepts MOOC", prereq="pandas",
    objectives="Comprendre comment un graphe de prérequis peut guider un parcours.", skills="Graphes de prérequis",
    activity="Proposer comment importer des prérequis MOOCCubeX dans learning_paths.json.", quality="A",
    quiz=[q("Un graphe de prérequis relie…", ["un concept aux concepts à maîtriser avant", "deux serveurs", "deux mots de passe"], 0),
          q("Pourquoi les prérequis aident-ils la recommandation ?", ["Ils évitent de proposer une notion trop avancée trop tôt", "Ils augmentent la latence", "Ils remplacent le profil"], 0)])

add("s3-804", EDM, "Jeux de données", "ASSISTments datasets", "https://sites.google.com/site/assistmentsdata",
    lang="en", level="intermédiaire", rtype="jeu de données", dur=60, institution="ASSISTments (Worcester Polytechnic Institute)",
    desc="Jeux de données de résolution d'exercices de mathématiques avec indices et compétences ; cités dans l'énoncé.",
    kw="ASSISTments skill builder knowledge tracing", prereq="pandas",
    objectives="Identifier les colonnes utiles au knowledge tracing.", skills="Préparation de données KT",
    activity="Relever les colonnes compétence, réponse et horodatage d'un fichier ASSISTments.", quality="A",
    quiz=[q("ASSISTments enregistre notamment…", ["les réponses et les indices demandés", "les achats en ligne", "des images satellites"], 0),
          q("Une colonne « skill » sert à…", ["relier chaque exercice à une compétence", "stocker le mot de passe", "mesurer la latence"], 0)])

# ------------------------------------------------------------------ Knowledge Tracing
add("s3-901", KT, "Modèles classiques", "Knowledge tracing: Modeling the acquisition of procedural knowledge",
    "https://link.springer.com/doi/10.1007/BF01099821", lang="en", level="avancé", rtype="article publié", dur=75,
    institution="Springer (User Modeling and User-Adapted Interaction)", authors="A. T. Corbett, J. R. Anderson", year=1994,
    desc="Article fondateur du Bayesian Knowledge Tracing (BKT) : probabilités d'apprentissage, d'oubli, de chance et d'erreur.",
    kw="BKT bayesian knowledge tracing mastery", prereq="Probabilités conditionnelles",
    objectives="Décrire les quatre paramètres de BKT et la notion de maîtrise.", skills="Modélisation de la maîtrise",
    activity="Mettre à jour à la main P(maîtrise) après une bonne réponse avec des paramètres donnés.",
    ref="Corbett & Anderson, UMUAI 4(4), 1994", doi="10.1007/BF01099821", peer=True, free=False, verified=WEB, quality="A",
    quiz=[q("Le paramètre « guess » de BKT est…", ["la probabilité de répondre juste sans maîtriser", "la probabilité d'oublier", "le nombre d'essais"], 0),
          q("Pourquoi SIE-Learn distingue-t-il complétion et maîtrise ?", ["Terminer une ressource ne prouve pas qu'elle est maîtrisée", "Les deux sont identiques", "La maîtrise ne se mesure pas"], 0)])

add("s3-902", KT, "Modèles profonds", "Deep Knowledge Tracing", "https://papers.neurips.cc/paper/2015/hash/bac9162b47c56fc8a4d2a519803d51b3-Abstract.html",
    lang="en", level="avancé", rtype="article publié", dur=60, institution="NeurIPS", authors="C. Piech et al.", year=2015,
    desc="Premier modèle de knowledge tracing par réseau récurrent (LSTM).",
    kw="DKT LSTM knowledge tracing", prereq="RNN, BKT",
    objectives="Comparer DKT et BKT.", skills="Knowledge tracing profond",
    activity="Expliquer comment encoder (question, réponse) en entrée d'un RNN.", ref="Piech et al., NeurIPS 2015", peer=True, verified=WEB, quality="A",
    quiz=[q("DKT utilise…", ["un réseau récurrent", "un arbre de décision", "une règle manuelle"], 0),
          q("L'entrée de DKT à chaque pas encode…", ["la question et la justesse de la réponse", "la photo de l'étudiant", "le prix du cours"], 0)])

add("s3-903", KT, "Modèles profonds", "A Self-Attentive model for Knowledge Tracing (SAKT)", "https://arxiv.org/abs/1907.06837",
    lang="en", level="avancé", rtype="prépublication (version publiée : EDM 2019)", dur=45, institution="arXiv",
    authors="S. Pandey, G. Karypis", year=2019,
    desc="Applique l'auto-attention au knowledge tracing : pont direct entre SASRec et l'EDM.",
    kw="SAKT self-attention knowledge tracing", prereq="Transformer, DKT",
    objectives="Comparer SAKT (prédire la justesse) et SASRec (prédire le prochain item).", skills="Attention appliquée à l'éducation",
    activity="Écrire en une phrase la différence de cible entre SAKT et SASRec.", ref="Pandey & Karypis, EDM 2019", verified=WEB, quality="A",
    quiz=[q("SAKT prédit…", ["si l'étudiant répondra juste à la prochaine question", "la prochaine question", "la note du cours"], 0),
          q("Prédire le prochain exercice et prédire la réussite sont…", ["deux tâches différentes", "la même tâche", "sans lien avec l'apprentissage"], 0)])

add("s3-904", KT, "Modèles profonds", "Context-Aware Attentive Knowledge Tracing (AKT)", "https://arxiv.org/abs/2007.12324",
    lang="en", level="avancé", rtype="prépublication (version publiée : KDD 2020)", dur=60, institution="arXiv",
    authors="A. Ghosh, N. Heffernan, A. S. Lan", year=2020,
    desc="Attention monotone avec décroissance temporelle et embeddings de type Rasch pour le knowledge tracing.",
    kw="AKT attention Rasch knowledge tracing", prereq="SAKT",
    objectives="Expliquer l'intérêt d'une décroissance de l'attention avec le temps.", skills="Knowledge tracing avancé",
    activity="Relier la décroissance d'AKT au poids de récence 0,9^âge du profil SIE-Learn.", ref="Ghosh et al., KDD 2020", quality="A",
    quiz=[q("La décroissance temporelle de l'attention modélise…", ["l'oubli", "la latence réseau", "la taille du vocabulaire"], 0),
          q("Le modèle de Rasch relie la réussite à…", ["la capacité de l'apprenant et la difficulté de la question", "l'heure de la journée", "la langue du navigateur"], 0)])

add("s3-905", KT, "Évaluation", "Empirical Evaluation of Deep Learning Models for Knowledge Tracing: Of Hyperparameters and Metrics on Performance and Replicability",
    "https://arxiv.org/abs/2112.15072", lang="en", level="avancé", rtype="prépublication (version publiée : JEDM)", dur=75, institution="arXiv",
    authors="S. Sarsa, J. Leinonen, A. Hellas", year=2021,
    desc="Comparaison systématique de modèles de KT : les gains des modèles profonds dépendent des hyperparamètres et des métriques.",
    kw="knowledge tracing replicability hyperparameters metrics", prereq="DKT, SAKT",
    objectives="Identifier les biais de comparaison entre modèles de KT.", skills="Évaluation rigoureuse",
    activity="Relier les conclusions de l'article à notre analyse du biais bundle EdNet.", verified=WEB, quality="A",
    quiz=[q("L'article montre que le classement des modèles dépend…", ["des hyperparamètres et des métriques choisis", "uniquement du langage de programmation", "de la couleur des courbes"], 0),
          q("Une conclusion prudente consiste à…", ["rapporter plusieurs métriques et conditions", "garder la meilleure métrique seulement", "supprimer les baselines"], 0)])

add("s3-906", KT, "Outils", "pyKT: A Python Library to Benchmark Deep Learning based Knowledge Tracing Models",
    "https://arxiv.org/abs/2206.11460", lang="en", level="avancé", rtype="prépublication (version publiée : NeurIPS 2022, Datasets and Benchmarks)",
    dur=60, institution="arXiv", authors="Z. Liu et al.", year=2022,
    desc="Bibliothèque et protocole communs pour comparer les modèles de KT sur plusieurs jeux de données.",
    kw="pyKT benchmark knowledge tracing library", prereq="PyTorch, KT",
    objectives="Reproduire un modèle de KT avec un protocole standard.", skills="Benchmark reproductible",
    activity="Lister les jeux de données pris en charge par pyKT qui sont aussi cités dans l'énoncé.", quality="A",
    quiz=[q("Un benchmark commun sert à…", ["comparer des modèles dans les mêmes conditions", "remplacer les données réelles", "augmenter les scores"], 0),
          q("Une fuite de données dans un benchmark KT peut venir…", ["d'informations futures utilisées pour prédire le passé", "d'un split temporel strict", "d'une graine fixe"], 0)])

# ------------------------------------------------------------------ IA pour l'éducation
add("s3-1001", AIED, "Politiques publiques", "OECD Digital Education Outlook 2023", "https://www.oecd.org/en/publications/oecd-digital-education-outlook-2023_c74f03de-en.html",
    lang="en", level="intermédiaire", rtype="rapport institutionnel", dur=240, institution="OCDE", year=2023,
    desc="Panorama des écosystèmes numériques éducatifs : infrastructures, gouvernance des données, IA et outils d'apprentissage.",
    kw="OECD digital education ecosystems governance AI", prereq="Aucun",
    objectives="Situer une plateforme comme SIE-Learn dans un écosystème numérique éducatif.", skills="Analyse de politiques éducatives",
    activity="Identifier dans le rapport un enjeu de gouvernance des données applicable au Maroc.", ref="OCDE, 2023", verified=WEB, quality="A",
    quiz=[q("Le rapport traite principalement…", ["des écosystèmes numériques de l'éducation", "de la blockchain financière", "de la vision par ordinateur"], 0),
          q("La gouvernance des données éducatives concerne…", ["qui collecte, accède et utilise les données, et à quelles fins", "uniquement le stockage physique", "le design des logos"], 0)])

add("s3-1002", AIED, "Éthique en éducation", "Recommendation on the Ethics of Artificial Intelligence (UNESCO)",
    "https://www.unesco.org/en/artificial-intelligence/recommendation-ethics", lang="en", level="débutant", rtype="texte normatif", dur=90,
    institution="UNESCO", year=2021,
    desc="Premier cadre normatif mondial sur l'éthique de l'IA adopté par les États membres, avec des domaines d'action dont l'éducation.",
    kw="UNESCO ethics AI recommendation human rights", prereq="Aucun",
    objectives="Citer les valeurs et principes de la Recommandation et leur application en éducation.", skills="Éthique de l'IA",
    activity="Relier trois principes de la Recommandation à des choix de SIE-Learn (consentement, explications, équité).",
    ref="UNESCO, Recommandation adoptée en novembre 2021", quality="A",
    quiz=[q("La Recommandation de l'UNESCO sur l'éthique de l'IA a été adoptée en…", ["2021", "1998", "2030"], 0),
          q("Un principe central de la Recommandation est…", ["le respect des droits humains et de la dignité", "la maximisation du profit", "l'absence de transparence"], 0)])

add("s3-1003", AIED, "Recherche", "Intelligent Tutoring Systems: A Comprehensive Historical Survey with Recent Developments",
    "https://arxiv.org/abs/1812.09628", lang="en", level="intermédiaire", rtype="prépublication", dur=90, institution="arXiv",
    authors="A. Alkhatlan, J. Kalita", year=2018,
    desc="Revue historique des systèmes tutoriels intelligents et de leurs composantes (modèle de l'apprenant, du domaine, pédagogique).",
    kw="intelligent tutoring systems survey learner model", prereq="Aucun",
    objectives="Décrire l'architecture classique d'un STI.", skills="Architecture des STI",
    activity="Associer chaque module d'un STI à un composant de SIE-Learn.", verified=WEB, quality="B",
    quiz=[q("Un STI comporte classiquement…", ["un modèle du domaine, de l'apprenant et pédagogique", "uniquement un moteur de recherche", "aucun modèle"], 0),
          q("Le modèle de l'apprenant représente…", ["ce que l'apprenant sait et ne sait pas", "le prix des cours", "la configuration du serveur"], 0)])

# ------------------------------------------------------------------ Systèmes tutoriels intelligents
add("s3-1101", ITS, "Efficacité", "The Relative Effectiveness of Human Tutoring, Intelligent Tutoring Systems, and Other Tutoring Systems",
    "https://eric.ed.gov/?id=EJ946764", lang="en", level="intermédiaire", rtype="article publié", dur=90,
    institution="Educational Psychologist (notice ERIC)", authors="K. VanLehn", year=2011,
    desc="Méta-analyse : les STI au niveau des étapes atteignent une efficacité proche du tutorat humain.",
    kw="tutoring effectiveness meta-analysis step-based", prereq="Notion de taille d'effet",
    objectives="Interpréter une taille d'effet dans une méta-analyse éducative.", skills="Lecture de méta-analyse",
    activity="Expliquer pourquoi un d de Cohen de 0,76 est considéré comme important.",
    ref="VanLehn, Educational Psychologist 46(4), 2011", doi="10.1080/00461520.2011.611369", peer=True, verified=WEB, quality="A",
    quiz=[q("Selon VanLehn, les STI « au niveau des étapes »…", ["approchent l'efficacité du tutorat humain", "sont toujours inefficaces", "remplacent tous les cours"], 0),
          q("Une méta-analyse…", ["agrège les résultats de nombreuses études", "décrit un seul étudiant", "est un logiciel"], 0)])

add("s3-1102", ITS, "Conception", "Cognitive Tutors: Lessons Learned", "https://doi.org/10.1207/s15327809jls0402_2",
    lang="en", level="avancé", rtype="article publié", dur=75, institution="Journal of the Learning Sciences",
    authors="J. R. Anderson, A. T. Corbett, K. R. Koedinger, R. Pelletier", year=1995,
    desc="Retour d'expérience sur dix ans de tuteurs cognitifs : principes de conception et résultats.",
    kw="cognitive tutors model tracing design principles", prereq="Notions de STI",
    objectives="Extraire des principes de conception de tuteurs.", skills="Conception pédagogique de STI",
    activity="Choisir un principe et proposer son application dans un mini-quiz SIE-Learn.",
    ref="Anderson et al., Journal of the Learning Sciences 4(2), 1995", doi="10.1207/s15327809jls0402_2", peer=True, free=False, quality="A",
    quiz=[q("Le « model tracing » consiste à…", ["suivre les étapes de l'élève avec un modèle cognitif", "tracer des graphiques", "compresser des vidéos"], 0),
          q("Un retour immédiat sur une erreur sert à…", ["corriger rapidement une conception erronée", "punir l'élève", "réduire la mémoire"], 0)])

# ------------------------------------------------------------------ Pédagogie numérique
add("s3-1201", PED, "Conception universelle", "Universal Design for Learning Guidelines 3.0 (CAST)", "https://udlguidelines.cast.org/",
    lang="en", level="débutant", rtype="guide pratique", dur=60, institution="CAST", year=2024,
    desc="Lignes directrices de la conception universelle de l'apprentissage : engagement, représentation, action et expression.",
    kw="UDL universal design for learning accessibility", prereq="Aucun",
    objectives="Appliquer les principes UDL à une ressource numérique.", skills="Conception pédagogique inclusive",
    activity="Proposer deux formats alternatifs pour une ressource du catalogue.", verified=WEB, quality="A",
    quiz=[q("UDL recommande de proposer…", ["plusieurs moyens de représentation", "un seul format pour tous", "uniquement des examens écrits"], 0),
          q("Varier les formats de ressources sert à…", ["s'adapter à la diversité des apprenants", "augmenter la latence", "réduire l'accessibilité"], 0)])

add("s3-1202", PED, "Sciences de l'apprentissage", "Test-Enhanced Learning: Taking Memory Tests Improves Long-Term Retention",
    "https://doi.org/10.1111/j.1467-9280.2006.01693.x", lang="en", level="intermédiaire", rtype="article publié", dur=45,
    institution="Psychological Science", authors="H. L. Roediger, J. D. Karpicke", year=2006,
    desc="L'effet de test : se tester améliore la rétention à long terme plus que relire ; justifie les mini-quiz.",
    kw="testing effect retrieval practice retention", prereq="Aucun",
    objectives="Expliquer l'effet de test et son lien avec les mini-quiz.", skills="Sciences cognitives de l'apprentissage",
    activity="Proposer une question de rappel pour une ressource que vous avez terminée.",
    ref="Roediger & Karpicke, Psychological Science 17(3), 2006", doi="10.1111/j.1467-9280.2006.01693.x", peer=True, free=False, quality="A",
    quiz=[q("L'effet de test montre que…", ["se tester améliore la mémorisation à long terme", "relire est toujours meilleur", "les tests nuisent à l'apprentissage"], 0),
          q("Dans SIE-Learn, le mini-quiz sert à…", ["vérifier la compréhension, distincte de la simple lecture", "mesurer la latence", "remplacer le consentement"], 0)])

add("s3-1203", PED, "Sciences de l'apprentissage", "Active learning increases student performance in science, engineering, and mathematics",
    "https://doi.org/10.1073/pnas.1319030111", lang="en", level="intermédiaire", rtype="article publié", dur=45,
    institution="PNAS", authors="S. Freeman et al.", year=2014,
    desc="Méta-analyse de 225 études : l'apprentissage actif améliore les résultats et réduit les échecs en STEM.",
    kw="active learning meta-analysis STEM", prereq="Notion de méta-analyse",
    objectives="Justifier l'ajout d'activités pratiques à chaque recommandation.", skills="Pédagogie active",
    activity="Rédiger une activité pratique pour une ressource qui n'en a pas.",
    ref="Freeman et al., PNAS 111(23), 2014", doi="10.1073/pnas.1319030111", peer=True, quality="A",
    quiz=[q("L'apprentissage actif implique que l'étudiant…", ["fasse quelque chose et réfléchisse à ce qu'il fait", "écoute passivement", "ne pose aucune question"], 0),
          q("Cette étude est…", ["une méta-analyse de nombreuses études", "un témoignage isolé", "un tutoriel de code"], 0)])

add("s3-1204", PED, "Ressources éducatives libres", "Recommendation on Open Educational Resources (UNESCO, 2019)",
    "https://www.unesco.org/en/legal-affairs/recommendation-open-educational-resources-oer", lang="en", level="débutant",
    rtype="texte normatif", dur=45, institution="UNESCO", year=2019,
    desc="Instrument normatif sur les ressources éducatives libres : accès, qualité, inclusion, licences ouvertes.",
    kw="OER open educational resources licenses UNESCO", prereq="Aucun",
    objectives="Définir une REL et les conditions de sa réutilisation.", skills="Licences ouvertes",
    activity="Vérifier la licence de trois ressources du catalogue.", ref="UNESCO, 2019", quality="A",
    quiz=[q("Une ressource éducative libre est…", ["sous licence ouverte permettant réutilisation et adaptation", "toujours payante", "réservée à une université"], 0),
          q("Une licence Creative Commons BY exige…", ["de citer l'auteur", "de payer l'auteur", "de ne jamais modifier"], 0)])
