"""Machine Learning, Deep Learning, NLP, LLM, RAG et agents, Computer Vision."""
from .helpers import WEB, add, q

ML, DL, NLP, LLM, RAG, CV = ("Machine Learning", "Deep Learning", "NLP et Transformers", "LLM et IA générative",
                             "RAG et agents", "Computer Vision")

# ------------------------------------------------------------------ Machine Learning
add("s3-101", ML, "Fondamentaux", "CS229 : Machine Learning (Stanford University)", "https://cs229.stanford.edu/",
    lang="en", level="avancé", rtype="cours universitaire", dur=1800, institution="Stanford University",
    desc="Cours de référence : apprentissage supervisé, modèles génératifs, SVM, réseaux de neurones, apprentissage non supervisé ; notes de cours en accès libre.",
    kw="supervised learning regression classification generalization", prereq="Algèbre linéaire, probabilités, calcul différentiel",
    objectives="Dériver et implémenter les principaux algorithmes d'apprentissage supervisé.",
    skills="Modélisation probabiliste, optimisation, généralisation", activity="Implémenter une régression logistique par descente de gradient sur un petit jeu de données.",
    verified=WEB, quality="A",
    quiz=[q("La régression logistique modélise…", ["la probabilité d'une classe via la fonction sigmoïde", "une valeur continue sans borne", "un regroupement non supervisé"], 0),
          q("Le compromis biais-variance concerne…", ["la capacité de généralisation d'un modèle", "la vitesse du disque", "le format des données"], 0)])

add("r014", ML, "Outils", "scikit-learn — Getting started", "https://scikit-learn.org/stable/getting_started.html",
    lang="en", level="débutant", rtype="documentation officielle", dur=30, institution="scikit-learn",
    desc="Premiers pas avec l'API fit / predict, les pipelines et la validation croisée.",
    kw="scikit-learn fit predict pipeline", prereq="Python",
    objectives="Entraîner et évaluer un premier modèle avec l'API scikit-learn.",
    skills="API scikit-learn, pipelines", activity="Construire un pipeline TfidfVectorizer + LogisticRegression sur 20 phrases.",
    quality="B",
    quiz=[q("Quelle méthode entraîne un estimateur scikit-learn ?", ["fit", "train_now", "learn"], 0),
          q("Un Pipeline sert à…", ["enchaîner prétraitements et modèle sans fuite de données", "dessiner des graphiques", "stocker des fichiers"], 0)])

add("s3-102", ML, "Évaluation", "scikit-learn User Guide — Model selection and evaluation", "https://scikit-learn.org/stable/model_selection.html",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=90, institution="scikit-learn",
    desc="Validation croisée, recherche d'hyperparamètres, métriques, courbes d'apprentissage.",
    kw="cross-validation grid search metrics learning curve", prereq="Bases du ML",
    objectives="Choisir un protocole de validation adapté, y compris temporel (TimeSeriesSplit).",
    skills="Validation croisée, sélection de modèle", activity="Comparer KFold et TimeSeriesSplit sur des données horodatées et expliquer la différence.",
    verified=WEB, quality="B",
    quiz=[q("Pourquoi éviter un KFold mélangé sur des données temporelles ?", ["Il ferait apprendre sur le futur pour prédire le passé", "Il est trop rapide", "Il interdit les métriques"], 0),
          q("La recherche d'hyperparamètres doit être évaluée sur…", ["un jeu de validation distinct du test", "le jeu de test", "le jeu d'entraînement uniquement"], 0)])

add("s3-103", ML, "Fondamentaux", "Machine Learning Crash Course (Google)", "https://developers.google.com/machine-learning/crash-course",
    lang="en", level="débutant", rtype="cours en ligne", dur=900, institution="Google Machine Learning Education",
    desc="Cours d'introduction avec exercices interactifs : régression, classification, données, équité, systèmes en production.",
    kw="linear regression logistic regression overfitting", prereq="Algèbre de base, Python",
    objectives="Maîtriser les notions de perte, de descente de gradient et de généralisation.",
    skills="Entraîner et évaluer un modèle simple", activity="Faire l'exercice interactif sur le taux d'apprentissage et noter son effet.",
    verified=WEB, quality="B",
    quiz=[q("Un taux d'apprentissage trop grand peut…", ["faire diverger l'entraînement", "garantir la convergence", "supprimer le besoin de données"], 0),
          q("Le surapprentissage se repère quand…", ["l'erreur de validation remonte alors que l'erreur d'entraînement baisse", "les deux erreurs baissent", "le modèle est trop simple"], 0)])

add("s3-104", ML, "Fondamentaux", "دورة مكثّفة عن تعلُّم الآلة (Google, النسخة العربية)",
    "https://developers.google.com/machine-learning/crash-course?hl=ar", lang="ar", level="débutant", rtype="cours en ligne", dur=900,
    institution="Google Machine Learning Education",
    desc="Version arabe officielle du Machine Learning Crash Course : notions de base, exercices et glossaire.",
    kw="تعلم الآلة انحدار تصنيف", prereq="الجبر الأساسي",
    objectives="فهم دالة الخسارة والانحدار التدرجي والتعميم.", skills="Entraîner un modèle simple",
    activity="Expliquer en arabe la différence entre surapprentissage et sous-apprentissage.", verified=WEB, quality="B",
    quiz=[q("الانحدار التدرجي يستخدم من أجل…", ["تقليل دالة الخسارة", "جمع البيانات", "عرض النتائج"], 0),
          q("الإفراط في التخصيص (overfitting) يعني أن النموذج…", ["يحفظ بيانات التدريب ولا يعمم جيدا", "بسيط جدا", "لا يتدرب"], 0)])

add("s3-105", ML, "Fondamentaux", "Machine Learning Crash Course (Google, version française)",
    "https://developers.google.com/machine-learning/crash-course?hl=fr", lang="fr", level="débutant", rtype="cours en ligne", dur=900,
    institution="Google Machine Learning Education",
    desc="Traduction française officielle proposée par Google (à confirmer par validate_catalog.py : certaines pages peuvent rester en anglais).",
    kw="régression classification perte généralisation", prereq="Algèbre de base",
    objectives="Comprendre perte, descente de gradient et généralisation.", skills="Entraîner un modèle simple",
    activity="Résumer en cinq lignes la notion d'ensemble de validation.", quality="B",
    quiz=[q("L'ensemble de validation sert à…", ["régler les hyperparamètres sans toucher au test", "entraîner le modèle", "remplacer le test final"], 0),
          q("La perte quadratique moyenne est adaptée…", ["à la régression", "au clustering", "au chiffrement"], 0)])

add("s3-106", ML, "Fondamentaux", "Machine learning avec scikit-learn (MOOC Inria, FUN)",
    "https://www.fun-mooc.fr/fr/cours/machine-learning-python-scikit-learn/", lang="fr", level="intermédiaire",
    rtype="MOOC", dur=1800, institution="Inria (FUN MOOC)", registration=True,
    desc="MOOC des développeurs de scikit-learn : pipelines, validation, modèles linéaires, arbres, ensembles, réglage d'hyperparamètres.",
    kw="scikit-learn pipeline validation arbres ensembles", prereq="Python, pandas",
    objectives="Construire des pipelines prédictifs et les évaluer correctement.",
    skills="Pipelines, validation croisée, réglage d'hyperparamètres", activity="Refaire le notebook « premier modèle » du MOOC sur un jeu de données de votre choix.",
    verified=WEB, quality="A",
    quiz=[q("Pourquoi placer la normalisation dans le pipeline ?", ["Pour qu'elle soit apprise uniquement sur les plis d'entraînement", "Pour accélérer l'affichage", "Pour éviter d'utiliser un modèle"], 0),
          q("Une forêt aléatoire est…", ["un ensemble d'arbres de décision", "un réseau de neurones récurrent", "une méthode de clustering"], 0)])

add("s3-107", ML, "Fondamentaux", "10-601 Introduction to Machine Learning (Carnegie Mellon University)",
    "https://www.cs.cmu.edu/~mgormley/courses/10601-f25/", lang="en", level="intermédiaire", rtype="cours universitaire", dur=1800,
    institution="Carnegie Mellon University",
    desc="Cours universitaire complet : arbres, kNN, perceptron, régression, réseaux de neurones, apprentissage par renforcement, avec supports en ligne.",
    kw="decision trees knn perceptron neural networks", prereq="Probabilités, programmation",
    objectives="Relier chaque algorithme à son hypothèse et à sa fonction objectif.",
    skills="Algorithmes supervisés classiques", activity="Implémenter un kNN et mesurer l'effet de k sur l'erreur de validation.",
    verified=WEB, quality="A",
    quiz=[q("Dans un kNN, un k très petit tend à…", ["surapprendre", "sous-apprendre", "supprimer le bruit"], 0),
          q("Un arbre de décision choisit ses coupes en maximisant…", ["un gain d'information (ou une baisse d'impureté)", "le nombre de feuilles", "la latence"], 0)])

add("s3-108", ML, "Intelligence artificielle", "CS 188 : Introduction to Artificial Intelligence (UC Berkeley)",
    "https://inst.eecs.berkeley.edu/~cs188/fa21", lang="en", level="intermédiaire", rtype="cours universitaire", dur=1800,
    institution="UC Berkeley",
    desc="Recherche, jeux, MDP, apprentissage par renforcement, réseaux bayésiens et ML ; projets Pac-Man.",
    kw="search MDP reinforcement learning bayes nets", prereq="Programmation Python, probabilités",
    objectives="Formuler un problème comme recherche, MDP ou inférence probabiliste.",
    skills="Agents rationnels, MDP", activity="Écrire les équations de Bellman pour un MDP à trois états.",
    verified=WEB, quality="A",
    quiz=[q("Un MDP est défini notamment par…", ["des états, des actions, des transitions et des récompenses", "des pixels", "un seul état"], 0),
          q("A* garantit l'optimalité si l'heuristique est…", ["admissible", "aléatoire", "négative"], 0)])

add("s3-109", ML, "Fondamentaux", "Intro to Machine Learning (Kaggle Learn)", "https://www.kaggle.com/learn/intro-to-machine-learning",
    lang="en", level="débutant", rtype="tutoriel", dur=180, institution="Kaggle", registration=True,
    desc="Micro-cours pratique dans des notebooks exécutables : arbres de décision, validation, forêts aléatoires.",
    kw="kaggle decision tree random forest validation", prereq="Python",
    objectives="Construire un premier modèle et mesurer son erreur sur un jeu de validation.",
    skills="Notebooks, validation simple", activity="Terminer l'exercice « Underfitting and Overfitting » et noter la meilleure profondeur.",
    quality="B",
    quiz=[q("Pourquoi utiliser un jeu de validation ?", ["Pour estimer l'erreur sur des données non vues", "Pour entraîner plus vite", "Pour cacher les erreurs"], 0),
          q("Une forêt aléatoire réduit en général…", ["la variance d'un arbre seul", "le nombre de données", "la taille du catalogue"], 0)])

add("s3-110", ML, "Intelligence artificielle", "L'intelligence artificielle pour tous (FUN MOOC)",
    "https://www.fun-mooc.fr/en/courses/lintelligence-artificielle-pour-tous/", lang="fr", level="débutant", rtype="MOOC", dur=600,
    institution="FUN MOOC", registration=True,
    desc="MOOC francophone d'initiation : notions clés de l'IA, apprentissage automatique, enjeux sociétaux.",
    kw="intelligence artificielle initiation enjeux", prereq="Aucun",
    objectives="Expliquer les notions de base de l'IA à un public non spécialiste.", skills="Culture générale IA",
    activity="Expliquer à un camarade de TA ce qu'est un système de recommandation en trois phrases.",
    verified=WEB, quality="A",
    quiz=[q("L'apprentissage automatique consiste à…", ["apprendre des régularités à partir de données", "écrire toutes les règles à la main", "stocker des fichiers"], 0),
          q("Un biais dans les données d'entraînement peut…", ["être reproduit par le modèle", "disparaître automatiquement", "accélérer le modèle"], 0)])

add("s3-111", ML, "Intelligence artificielle", "AI For Everyone (DeepLearning.AI, version arabe)", "https://www.coursera.org/learn/ai-for-everyone-ar",
    lang="ar", level="débutant", rtype="MOOC", dur=360, institution="DeepLearning.AI (Coursera)", authors="A. Ng", registration=True,
    desc="Version arabe du cours non technique d'Andrew Ng : ce que l'IA peut faire, projets IA, impact sur les organisations. Accès en auditeur libre possible selon Coursera.",
    kw="الذكاء الاصطناعي للجميع مشاريع", prereq="Aucun",
    objectives="Identifier un projet IA réaliste et ses étapes.", skills="Culture générale IA, gestion de projet IA",
    activity="Décrire en arabe le projet SIE-Learn selon les étapes d'un projet IA vues dans le cours.",
    verified=WEB, quality="B",
    quiz=[q("التعلم الخاضع للإشراف يتعلم من…", ["أمثلة مدخلات مع مخرجاتها الصحيحة", "قواعد يكتبها المبرمج يدويا", "صور فقط"], 0),
          q("أول خطوة في مشروع ذكاء اصطناعي هي غالبا…", ["تحديد المشكلة وجمع البيانات", "نشر النموذج", "شراء خوادم"], 0)])

add("s3-112", ML, "Intelligence artificielle", "ITI — Artificial Intelligence Academy for Professionals (Mahara-Tech)",
    "https://maharatech.gov.eg/local/academy/ai-professionals.php", lang="ar", level="intermédiaire", rtype="MOOC", dur=1200,
    institution="Information Technology Institute (Égypte), plateforme Mahara-Tech", registration=True,
    desc="Parcours gratuits en arabe de l'Institut des technologies de l'information égyptien : science des données, ML, IA.",
    kw="تعلم الآلة علم البيانات ذكاء اصطناعي", prereq="Programmation de base",
    objectives="Suivre un parcours de ML en arabe avec exercices.", skills="ML appliqué",
    activity="Choisir un module du parcours et le relier à un thème du catalogue SIE.", verified=WEB, quality="B",
    quiz=[q("علم البيانات يبدأ عادة بـ…", ["فهم البيانات وتنظيفها", "نشر النموذج", "اختيار الألوان"], 0),
          q("مجموعة الاختبار تستخدم من أجل…", ["التقييم النهائي على بيانات غير مرئية", "التدريب", "ضبط المعلمات"], 0)])

add("s3-113", ML, "Intelligence artificielle", "Elements of AI (University of Helsinki & MinnaLearn)", "https://www.elementsofai.com/",
    lang="en", level="débutant", rtype="MOOC", dur=1800, institution="University of Helsinki", registration=True,
    desc="Cours d'initiation gratuit, disponible dans de nombreuses langues européennes dont le français : définition de l'IA, ML, réseaux de neurones, implications.",
    kw="elements of AI introduction helsinki", prereq="Aucun",
    objectives="Définir l'IA et distinguer ses grandes familles de méthodes.", skills="Culture générale IA",
    activity="Faire les exercices du chapitre 1 et comparer les définitions proposées.", quality="A",
    quiz=[q("Le cours Elements of AI est conçu par…", ["l'Université d'Helsinki et MinnaLearn", "une banque", "un réseau social"], 0),
          q("Un réseau de neurones apprend en…", ["ajustant ses poids à partir d'exemples", "copiant un dictionnaire", "ignorant les erreurs"], 0)])

# ------------------------------------------------------------------ Deep Learning
add("s3-201", DL, "Fondamentaux", "Dive into Deep Learning — Attention Mechanisms and Transformers",
    "https://d2l.ai/chapter_attention-mechanisms-and-transformers/", lang="en", level="intermédiaire", rtype="livre", dur=300,
    institution="Dive into Deep Learning (d2l.ai)", authors="A. Zhang, Z. C. Lipton, M. Li, A. J. Smola",
    desc="Chapitre interactif avec code PyTorch : attention, auto-attention, encodage positionnel, Transformer.",
    kw="attention self-attention positional encoding transformer pytorch", prereq="Réseaux de neurones, PyTorch",
    objectives="Implémenter l'attention par produit scalaire et un bloc Transformer.",
    skills="Auto-attention, encodage positionnel", activity="Exécuter le notebook du chapitre et visualiser une matrice d'attention.",
    ref="Zhang et al., Dive into Deep Learning, Cambridge University Press, 2023", verified=WEB, path_step=6, quality="A",
    quiz=[q("L'attention par produit scalaire divise par √d pour…", ["éviter des valeurs trop grandes dans le softmax", "réduire la mémoire", "ajouter du bruit"], 0),
          q("L'encodage positionnel est nécessaire car…", ["l'auto-attention ne connaît pas l'ordre des éléments", "les mots sont trop longs", "le softmax l'exige"], 0)])

add("s3-202", DL, "Fondamentaux", "Dive into Deep Learning — The Transformer Block",
    "https://d2l.ai/chapter_attention-mechanisms-and-transformers/transformer.html", lang="en", level="avancé", rtype="livre", dur=90,
    institution="Dive into Deep Learning (d2l.ai)", authors="A. Zhang, Z. C. Lipton, M. Li, A. J. Smola",
    desc="Implémentation pas à pas d'un encodeur-décodeur Transformer : multi-têtes, normalisation, connexions résiduelles.",
    kw="transformer encoder decoder multi-head layernorm", prereq="Mécanisme d'attention",
    objectives="Décrire chaque sous-couche d'un bloc Transformer et son rôle.",
    skills="Architecture Transformer", activity="Comparer le bloc d2l avec SeqRec (app/seqmodel.py) : norm_first, GELU, dropout.",
    verified=WEB, path_step=6, quality="A",
    quiz=[q("À quoi servent les connexions résiduelles ?", ["À faciliter l'apprentissage de réseaux profonds", "À réduire le vocabulaire", "À trier les données"], 0),
          q("L'attention multi-têtes permet…", ["de capturer plusieurs types de relations en parallèle", "de supprimer l'encodage positionnel", "d'éviter tout paramètre"], 0)])

add("r021", DL, "Outils", "PyTorch — Learn the Basics", "https://docs.pytorch.org/tutorials/beginner/basics/intro.html",
    lang="en", level="débutant", rtype="tutoriel", dur=120, institution="PyTorch",
    desc="Tutoriel officiel : tenseurs, datasets, modèles, autograd, optimisation, sauvegarde.",
    kw="pytorch tensors autograd training loop", prereq="Python, numpy",
    objectives="Écrire une boucle d'entraînement PyTorch complète.", skills="PyTorch, autograd",
    activity="Réécrire la boucle de train_sasrec (app/etl.py) en commentant chaque ligne.", verified=WEB, quality="B",
    quiz=[q("Que fait loss.backward() ?", ["Calcule les gradients par rétropropagation", "Met à jour les poids", "Charge les données"], 0),
          q("Pourquoi appeler optimizer.zero_grad() ?", ["Parce que les gradients s'accumulent par défaut", "Pour sauvegarder le modèle", "Pour passer en mode évaluation"], 0)])

add("s3-203", DL, "Outils", "Deep Learning with PyTorch: A 60 Minute Blitz", "https://docs.pytorch.org/tutorials/beginner/deep_learning_60min_blitz.html",
    lang="en", level="débutant", rtype="tutoriel", dur=60, institution="PyTorch",
    desc="Introduction rapide aux tenseurs, à autograd et à l'entraînement d'un petit classifieur d'images.",
    kw="pytorch blitz tensors classifier", prereq="Python",
    objectives="Entraîner un petit réseau convolutif en moins d'une heure.", skills="PyTorch",
    activity="Modifier le nombre de canaux du réseau et observer l'effet sur la précision.", verified=WEB, quality="B",
    quiz=[q("torch.no_grad() sert à…", ["désactiver le calcul des gradients à l'inférence", "accélérer l'entraînement", "supprimer le modèle"], 0),
          q("Un tenseur PyTorch peut être placé…", ["sur CPU ou GPU", "uniquement sur disque", "uniquement dans un fichier CSV"], 0)])

add("s3-204", DL, "Fondamentaux", "MIT 6.S191 : Introduction to Deep Learning (MIT OpenCourseWare)",
    "https://ocw.mit.edu/courses/6-s191-introduction-to-deep-learning-january-iap-2020", lang="en", level="intermédiaire",
    rtype="cours universitaire", dur=600, institution="Massachusetts Institute of Technology (MIT OpenCourseWare)",
    desc="Cours intensif du MIT : réseaux profonds, modélisation de séquences, vision, modèles génératifs, avec laboratoires.",
    kw="deep learning sequence modeling generative MIT", prereq="Algèbre linéaire, Python",
    objectives="Relier les architectures profondes (RNN, CNN, Transformers) aux types de données.",
    skills="Architectures profondes", activity="Suivre le cours sur la modélisation de séquences et le relier à SASRec.",
    verified=WEB, quality="A",
    quiz=[q("Les RNN traitent une séquence…", ["élément par élément en gardant un état caché", "en une seule multiplication sans état", "sans ordre"], 0),
          q("Un problème classique des RNN sur de longues séquences est…", ["la disparition du gradient", "l'absence de paramètres", "le surcoût de stockage"], 0)])

add("s3-205", DL, "Fondamentaux", "Neural Networks: Zero to Hero (Andrej Karpathy)", "https://karpathy.ai/zero-to-hero.html",
    lang="en", level="intermédiaire", rtype="cours en ligne", dur=900, authors="A. Karpathy", institution=None, source="karpathy.ai",
    desc="Série de vidéos et de notebooks qui construit pas à pas la rétropropagation, puis un modèle de langage de type GPT.",
    kw="backpropagation micrograd makemore GPT", prereq="Python, dérivées",
    objectives="Implémenter la rétropropagation à la main puis un petit Transformer causal.",
    skills="Rétropropagation, modèles de langage", activity="Refaire micrograd et calculer à la main un gradient simple.",
    verified=WEB, quality="B",
    quiz=[q("La rétropropagation applique…", ["la règle de dérivation en chaîne", "un tri rapide", "une moyenne mobile"], 0),
          q("Un modèle de langage causal prédit…", ["le prochain élément à partir des précédents", "un élément masqué au milieu", "la longueur du texte"], 0)])

add("s3-206", DL, "Fondamentaux", "Deep Learning (livre en ligne)", "https://www.deeplearningbook.org/",
    lang="en", level="avancé", rtype="livre", dur=2400, institution="MIT Press", authors="I. Goodfellow, Y. Bengio, A. Courville", year=2016,
    desc="Manuel de référence (version HTML gratuite) : bases mathématiques, régularisation, optimisation, réseaux convolutifs et récurrents.",
    kw="deep learning book regularization optimization", prereq="Algèbre linéaire, probabilités",
    objectives="Maîtriser les fondements théoriques de l'apprentissage profond.", skills="Théorie du deep learning",
    activity="Lire le chapitre sur la régularisation et relier le dropout à DEFAULT_ARCH (dropout 0,2).",
    ref="Goodfellow, Bengio & Courville, MIT Press, 2016", peer=True, quality="A",
    quiz=[q("Le dropout consiste à…", ["désactiver aléatoirement des neurones pendant l'entraînement", "supprimer des données", "réduire le taux d'apprentissage"], 0),
          q("L'arrêt précoce (early stopping) est une forme de…", ["régularisation", "normalisation des entrées", "augmentation de données"], 0)])

add("s3-207", DL, "Outils", "TensorFlow Tutorials", "https://www.tensorflow.org/tutorials",
    lang="en", level="débutant", rtype="tutoriel", dur=300, institution="Google (TensorFlow)",
    desc="Tutoriels officiels exécutables dans Google Colab : classification, texte, séries temporelles, recommandation (TFRS).",
    kw="tensorflow keras colab tutorials", prereq="Python",
    objectives="Exécuter un tutoriel complet dans Colab et en adapter un paramètre.", skills="Keras, Colab",
    activity="Ouvrir un tutoriel dans Colab, changer le nombre d'époques et commenter la courbe de perte.", quality="B",
    quiz=[q("Google Colab permet…", ["d'exécuter des notebooks dans le navigateur", "d'héberger une base PostgreSQL", "de compiler du C++ uniquement"], 0),
          q("Keras est…", ["l'API haut niveau de TensorFlow", "un format d'image", "une base de données"], 0)])

# ------------------------------------------------------------------ NLP et Transformers
add("s3-301", NLP, "Fondamentaux", "CS224N : Natural Language Processing with Deep Learning (Stanford)",
    "https://web.stanford.edu/class/cs224n/", lang="en", level="avancé", rtype="cours universitaire", dur=1800,
    institution="Stanford University",
    desc="Cours de référence : word vectors, réseaux récurrents, attention, Transformers, modèles de langage pré-entraînés.",
    kw="NLP word vectors transformers pretraining", prereq="Deep Learning, Python",
    objectives="Comprendre l'évolution des représentations du texte jusqu'aux Transformers pré-entraînés.",
    skills="Représentations du langage, Transformers", activity="Comparer les embeddings LSA de la plateforme et des word vectors appris.",
    quality="A",
    quiz=[q("Word2vec apprend des vecteurs de mots à partir…", ["du contexte d'apparition des mots", "de la longueur des mots", "de l'ordre alphabétique"], 0),
          q("Les modèles pré-entraînés sont ensuite…", ["adaptés (fine-tuning) à une tâche", "jetés", "réentraînés de zéro à chaque requête"], 0)])

add("r023", NLP, "Transformers", "Attention Is All You Need", "https://arxiv.org/abs/1706.03762",
    lang="en", level="avancé", rtype="prépublication (version publiée : NeurIPS 2017)", dur=90, institution="arXiv",
    authors="A. Vaswani, N. Shazeer, N. Parmar, J. Uszkoreit, L. Jones, A. N. Gomez, Ł. Kaiser, I. Polosukhin", year=2017,
    desc="Article introduisant le Transformer : l'auto-attention remplace la récurrence.",
    kw="transformer self-attention multi-head positional encoding", prereq="Réseaux de neurones, attention",
    objectives="Expliquer l'auto-attention multi-têtes et le rôle de l'encodage positionnel.",
    skills="Architecture Transformer", activity="Calculer à la main une attention sur 3 tokens avec des vecteurs de dimension 2.",
    ref="Vaswani et al., NeurIPS 2017", verified=WEB, path_step=6, quality="A",
    quiz=[q("Quelle opération remplace la récurrence dans le Transformer ?", ["L'auto-attention", "La convolution 3D", "Le pooling"], 0),
          q("Quel avantage l'auto-attention offre-t-elle par rapport à un RNN ?", ["Le calcul en parallèle sur toute la séquence", "Moins de paramètres dans tous les cas", "Aucun besoin de données"], 0)])

add("s3-302", NLP, "Transformers", "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
    "https://arxiv.org/abs/1810.04805", lang="en", level="avancé", rtype="prépublication (version publiée : NAACL 2019)", dur=75,
    institution="arXiv", authors="J. Devlin, M.-W. Chang, K. Lee, K. Toutanova", year=2018,
    desc="Pré-entraînement bidirectionnel par masquage de tokens : l'idée reprise par BERT4Rec pour les séquences d'items.",
    kw="BERT masked language model pretraining", prereq="Transformer",
    objectives="Relier le masked language modeling de BERT à l'entraînement Cloze de BERT4Rec.",
    skills="Pré-entraînement, fine-tuning", activity="Écrire un exemple de séquence d'items masquée comme dans BERT4Rec.",
    ref="Devlin et al., NAACL-HLT 2019", path_step=8, quality="A",
    quiz=[q("La tâche principale de pré-entraînement de BERT est…", ["prédire des tokens masqués", "traduire des phrases", "générer des images"], 0),
          q("BERT est bidirectionnel car…", ["chaque token voit le contexte à gauche et à droite", "il lit deux fois le texte", "il utilise deux GPU"], 0)])

add("r030", NLP, "Transformers", "Hugging Face — LLM Course (anciennement NLP Course)", "https://huggingface.co/learn/llm-course/chapter1/1",
    lang="en", level="intermédiaire", rtype="cours en ligne", dur=900, institution="Hugging Face",
    desc="Cours gratuit : pipelines, tokenizers, fine-tuning, datasets, puis grands modèles de langage.",
    kw="hugging face transformers tokenizer fine-tuning", prereq="Python, bases du deep learning",
    objectives="Utiliser la bibliothèque transformers pour charger, affiner et évaluer un modèle.",
    skills="Bibliothèque transformers, tokenization", activity="Tokeniser un titre de ressource FR et un titre AR et comparer le nombre de tokens.",
    verified=WEB, quality="B",
    quiz=[q("Le tokenizer transforme le texte en…", ["identifiants de tokens", "images", "requêtes SQL"], 0),
          q("Le fine-tuning consiste à…", ["continuer l'entraînement d'un modèle pré-entraîné sur une tâche", "entraîner de zéro", "compresser un fichier"], 0)])

add("s3-303", NLP, "Embeddings de phrases", "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks",
    "https://aclanthology.org/D19-1410", lang="en", level="avancé", rtype="article publié", dur=60,
    institution="ACL Anthology", authors="N. Reimers, I. Gurevych", year=2019,
    desc="Embeddings de phrases comparables par cosinus : la base des modèles sentence-transformers étudiés pour le cold-start item.",
    kw="sentence embeddings siamese BERT cosine similarity", prereq="BERT, similarité cosinus",
    objectives="Expliquer pourquoi des embeddings de phrases conviennent à la recherche sémantique.",
    skills="Recherche sémantique", activity="Lire scripts/compute_embeddings.py et identifier le modèle multilingue proposé.",
    ref="Reimers & Gurevych, EMNLP-IJCNLP 2019", doi="10.18653/v1/D19-1410", peer=True, verified=WEB, quality="A",
    quiz=[q("Sentence-BERT produit…", ["un vecteur par phrase comparable par cosinus", "une traduction", "un arbre syntaxique"], 0),
          q("Pourquoi est-ce utile pour une ressource jamais consultée ?", ["On peut la comparer au profil par son texte", "On connaît déjà ses clics", "Elle n'a pas de texte"], 0)])

add("s3-304", NLP, "Langue arabe", "AraBERT: Transformer-based Model for Arabic Language Understanding",
    "https://arxiv.org/abs/2003.00104", lang="en", level="avancé", rtype="prépublication", dur=45, institution="arXiv",
    authors="W. Antoun, F. Baly, H. Hajj", year=2020,
    desc="Modèle BERT pré-entraîné sur l'arabe (article en anglais) : utile pour discuter du traitement des ressources arabes.",
    kw="arabic NLP BERT AraBERT", prereq="BERT",
    objectives="Identifier les difficultés propres au traitement automatique de l'arabe.",
    skills="NLP multilingue", activity="Lister deux difficultés de l'arabe (morphologie, diacritiques) pour la recherche sémantique.",
    ref="Antoun et al., workshop OSACT (LREC 2020)", verified=WEB, quality="A",
    quiz=[q("Pourquoi un modèle spécifique à l'arabe peut-il aider ?", ["La morphologie riche de l'arabe est mal couverte par des modèles généraux", "L'arabe n'a pas de mots", "Pour éviter tout pré-entraînement"], 0),
          q("Cet article est rédigé en…", ["anglais", "arabe", "français"], 0)])

add("s3-305", NLP, "Fondamentaux", "Speech and Language Processing (3e édition, brouillon en ligne)", "https://web.stanford.edu/~jurafsky/slp3/",
    lang="en", level="intermédiaire", rtype="livre", dur=2400, institution="Stanford University", authors="D. Jurafsky, J. H. Martin",
    desc="Manuel de référence en NLP, chapitres gratuits : n-grammes, embeddings, Transformers, LLM, recherche d'information.",
    kw="NLP textbook embeddings tf-idf transformers", prereq="Probabilités, Python",
    objectives="Comprendre TF-IDF et les embeddings utilisés par la composante sémantique.",
    skills="Représentation du texte", activity="Lire la section TF-IDF et recalculer un poids sur deux descriptions du catalogue.",
    quality="A",
    quiz=[q("TF-IDF donne un poids élevé à un mot…", ["fréquent dans le document mais rare dans le corpus", "présent dans tous les documents", "absent du document"], 0),
          q("La similarité cosinus compare…", ["l'angle entre deux vecteurs", "la longueur des documents", "le nombre de fichiers"], 0)])

add("s3-306", NLP, "Embeddings de phrases", "Efficient Estimation of Word Representations in Vector Space (word2vec)",
    "https://arxiv.org/abs/1301.3781", lang="en", level="intermédiaire", rtype="prépublication", dur=40, institution="arXiv",
    authors="T. Mikolov, K. Chen, G. Corrado, J. Dean", year=2013,
    desc="Article word2vec (CBOW et skip-gram) : apprendre des vecteurs de mots à partir du contexte.",
    kw="word2vec skip-gram CBOW embeddings", prereq="Réseaux de neurones simples",
    objectives="Expliquer CBOW et skip-gram.", skills="Embeddings",
    activity="Relier skip-gram à l'apprentissage des embeddings d'items dans SASRec.", quality="A",
    quiz=[q("Skip-gram prédit…", ["les mots du contexte à partir du mot central", "le mot central à partir du contexte", "la longueur d'une phrase"], 0),
          q("Des mots proches sémantiquement ont des vecteurs…", ["proches", "orthogonaux toujours", "nuls"], 0)])

# ------------------------------------------------------------------ LLM et IA générative
add("s3-401", LLM, "Adaptation des modèles", "LoRA: Low-Rank Adaptation of Large Language Models", "https://arxiv.org/abs/2106.09685",
    lang="en", level="avancé", rtype="prépublication (version publiée : ICLR 2022)", dur=60, institution="arXiv",
    authors="E. J. Hu, Y. Shen, P. Wallis, Z. Allen-Zhu, Y. Li, S. Wang, L. Wang, W. Chen", year=2021,
    desc="Adaptation efficace d'un LLM en n'entraînant que des matrices de faible rang ajoutées aux poids gelés.",
    kw="LoRA fine-tuning low-rank parameter-efficient", prereq="Transformers, algèbre linéaire",
    objectives="Expliquer pourquoi LoRA réduit le nombre de paramètres entraînables.", skills="Fine-tuning efficace",
    activity="Calculer le nombre de paramètres de LoRA pour une matrice 768×768 avec un rang 8.",
    ref="Hu et al., ICLR 2022", verified=WEB, quality="A",
    quiz=[q("LoRA entraîne…", ["des matrices de faible rang ajoutées aux poids gelés", "tous les poids du modèle", "uniquement le tokenizer"], 0),
          q("Pour une matrice 768×768 et un rang 8, LoRA ajoute…", ["2 × 768 × 8 = 12 288 paramètres", "768 × 768 paramètres", "8 paramètres"], 0)])

add("s3-402", LLM, "Alignement", "Training language models to follow instructions with human feedback (InstructGPT)",
    "https://arxiv.org/abs/2203.02155", lang="en", level="avancé", rtype="prépublication (version publiée : NeurIPS 2022)", dur=75,
    institution="arXiv", authors="L. Ouyang et al.", year=2022,
    desc="Fine-tuning supervisé puis apprentissage par renforcement à partir de préférences humaines (RLHF).",
    kw="RLHF instruction tuning reward model", prereq="LLM, notions d'apprentissage par renforcement",
    objectives="Décrire les trois étapes de l'alignement par RLHF.", skills="Alignement des LLM",
    activity="Schématiser les trois étapes : SFT, modèle de récompense, optimisation PPO.", ref="Ouyang et al., NeurIPS 2022", quality="A",
    quiz=[q("Le modèle de récompense est entraîné à partir…", ["de comparaisons de réponses par des humains", "des poids du tokenizer", "de clics aléatoires"], 0),
          q("RLHF signifie…", ["Reinforcement Learning from Human Feedback", "Recurrent Layer High Frequency", "Random Linear Hidden Features"], 0)])

add("s3-403", LLM, "Pratique", "DeepLearning.AI — Short Courses", "https://www.deeplearning.ai/short-courses/",
    lang="en", level="intermédiaire", rtype="cours en ligne", dur=90, institution="DeepLearning.AI", registration=True,
    desc="Cours courts et pratiques (environ une heure) sur les LLM, le prompting, RAG, agents et évaluation, avec notebooks.",
    kw="LLM prompting RAG agents short courses", prereq="Python",
    objectives="Expérimenter rapidement une technique LLM dans un notebook guidé.", skills="Prototypage LLM",
    activity="Suivre un cours court sur RAG et noter ce qui changerait pour un catalogue pédagogique.", verified=WEB, quality="B",
    quiz=[q("Un prompt « few-shot » contient…", ["quelques exemples de la tâche", "aucune instruction", "uniquement du code"], 0),
          q("Pourquoi évaluer systématiquement les réponses d'un LLM ?", ["Parce qu'elles peuvent être fausses ou inventées", "Parce qu'elles sont toujours justes", "Pour réduire la latence"], 0)])

add("s3-404", LLM, "IA générative en éducation", "Guidance for generative AI in education and research (UNESCO)",
    "https://unesdoc.unesco.org/ark:/48223/pf0000386693", lang="en", level="débutant", rtype="rapport institutionnel", dur=120,
    institution="UNESCO", authors="F. Miao, W. Holmes", year=2023,
    desc="Recommandations de l'UNESCO pour un usage de l'IA générative centré sur l'humain : réglementation, âge minimum, validation, capacités des enseignants.",
    kw="generative AI education policy UNESCO", prereq="Aucun",
    objectives="Identifier les mesures recommandées avant d'utiliser l'IA générative en classe.", skills="Politique éducative et IA",
    activity="Lister trois recommandations applicables à une plateforme comme SIE-Learn.", ref="UNESCO, 2023", quality="A",
    quiz=[q("L'approche défendue par l'UNESCO est…", ["centrée sur l'humain", "centrée sur la seule performance", "sans réglementation"], 0),
          q("Avant d'adopter un outil d'IA générative, il faut notamment…", ["valider ses risques et sa conformité", "l'imposer sans formation", "supprimer les enseignants"], 0)])

add("s3-405", LLM, "Modèles ouverts", "Llama 2: Open Foundation and Fine-Tuned Chat Models", "https://arxiv.org/abs/2307.09288",
    lang="en", level="avancé", rtype="prépublication", dur=120, institution="arXiv", authors="H. Touvron et al.", year=2023,
    desc="Rapport technique d'une famille de LLM à poids ouverts : données, pré-entraînement, alignement, sécurité.",
    kw="Llama open weights pretraining safety", prereq="Transformers, LLM",
    objectives="Lire un rapport technique de LLM et en extraire les choix d'entraînement.", skills="Lecture de rapport technique",
    activity="Relever les étapes d'alignement décrites et les comparer à InstructGPT.", quality="B",
    quiz=[q("Un rapport technique publié sur arXiv est…", ["une prépublication non relue par les pairs", "toujours un article de revue", "une norme ISO"], 0),
          q("« Poids ouverts » signifie…", ["les paramètres du modèle sont téléchargeables", "le code est payant", "les données sont publiques"], 0)])

# ------------------------------------------------------------------ RAG et agents
add("s3-501", RAG, "RAG", "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", "https://arxiv.org/abs/2005.11401",
    lang="en", level="avancé", rtype="prépublication (version publiée : NeurIPS 2020)", dur=75, institution="arXiv",
    authors="P. Lewis et al.", year=2020,
    desc="Article fondateur du RAG : un retriever dense fournit des passages à un générateur seq2seq.",
    kw="RAG retrieval dense retriever generation", prereq="Transformers, embeddings",
    objectives="Expliquer comment la recherche documentaire réduit les hallucinations d'un générateur.",
    skills="Architecture RAG", activity="Proposer un RAG qui expliquerait une ressource du catalogue à partir de sa fiche.",
    ref="Lewis et al., NeurIPS 2020", verified=WEB, quality="A",
    quiz=[q("Dans un RAG, le retriever…", ["sélectionne des passages pertinents avant la génération", "génère le texte final", "entraîne le tokenizer"], 0),
          q("Un intérêt du RAG est…", ["mettre à jour les connaissances sans réentraîner le générateur", "supprimer toute base documentaire", "éviter les embeddings"], 0)])

add("s3-502", RAG, "Agents", "ReAct: Synergizing Reasoning and Acting in Language Models", "https://arxiv.org/abs/2210.03629",
    lang="en", level="avancé", rtype="prépublication (version publiée : ICLR 2023)", dur=60, institution="arXiv",
    authors="S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, Y. Cao", year=2022,
    desc="Le modèle alterne raisonnement et actions (outils, recherche) : un patron de base des agents LLM.",
    kw="ReAct agents reasoning acting tools", prereq="LLM, prompting",
    objectives="Décrire la boucle pensée → action → observation d'un agent.", skills="Conception d'agents",
    activity="Écrire une trace ReAct pour « trouver un cours sur MMR en français ».", ref="Yao et al., ICLR 2023", verified=WEB, quality="A",
    quiz=[q("ReAct alterne…", ["raisonnement et actions sur des outils", "entraînement et test", "lecture et écriture disque"], 0),
          q("L'observation dans ReAct est…", ["le résultat renvoyé par l'outil", "la question de l'utilisateur", "le poids du modèle"], 0)])

add("s3-503", RAG, "Agents", "Hugging Face — AI Agents Course", "https://huggingface.co/learn/agents-course/unit0/introduction",
    lang="en", level="intermédiaire", rtype="cours en ligne", dur=900, institution="Hugging Face",
    desc="Cours gratuit sur les agents : outils, boucle de pensée-action, frameworks (smolagents, LangGraph, LlamaIndex), cas d'usage.",
    kw="agents tools smolagents langgraph", prereq="Python, LLM",
    objectives="Construire un agent simple qui appelle un outil.", skills="Agents LLM",
    activity="Concevoir un outil « chercher_ressource(thème, niveau) » appelant le catalogue SIE.", verified=WEB, quality="B",
    quiz=[q("Un outil d'agent est…", ["une fonction que le LLM peut appeler", "un jeu de données", "un GPU"], 0),
          q("Pourquoi limiter les outils accessibles à un agent ?", ["Pour réduire les risques d'actions non souhaitées", "Pour augmenter la latence", "Pour supprimer les logs"], 0)])

add("s3-504", RAG, "RAG", "Retrieval-Augmented Generation for Large Language Models: A Survey", "https://arxiv.org/abs/2312.10997",
    lang="en", level="avancé", rtype="prépublication", dur=120, institution="arXiv", authors="Y. Gao et al.", year=2023,
    desc="Revue des variantes de RAG (naïf, avancé, modulaire) et de leur évaluation.",
    kw="RAG survey retrieval evaluation", prereq="RAG",
    objectives="Situer les variantes de RAG et leurs critères d'évaluation.", skills="Veille scientifique",
    activity="Classer un RAG pédagogique selon la typologie de la revue.", quality="B",
    quiz=[q("Une revue de littérature sur arXiv est…", ["une prépublication non relue", "toujours publiée en revue", "un jeu de données"], 0),
          q("Le « chunking » consiste à…", ["découper les documents en passages indexables", "compresser le modèle", "supprimer les doublons d'utilisateurs"], 0)])

add("s3-505", RAG, "Embeddings", "Sentence Transformers — documentation", "https://www.sbert.net/",
    lang="en", level="intermédiaire", rtype="documentation officielle", dur=60, institution="UKP Lab / Hugging Face",
    desc="Documentation de la bibliothèque sentence-transformers : modèles multilingues, recherche sémantique, encodage hors ligne.",
    kw="sentence-transformers multilingual semantic search", prereq="Python, embeddings",
    objectives="Calculer des embeddings multilingues hors ligne pour un catalogue.", skills="Recherche sémantique",
    activity="Exécuter scripts/compute_embeddings.py dans Colab et comparer avec la LSA.", quality="B",
    quiz=[q("Pourquoi calculer les embeddings hors ligne pour Render ?", ["Pour ne pas charger le modèle en mémoire sur l'instance gratuite", "Pour éviter les tests", "Pour supprimer la LSA"], 0),
          q("Un modèle multilingue permet…", ["de comparer des textes FR, EN et AR dans le même espace", "de traduire automatiquement", "d'éviter tout prétraitement"], 0)])

# ------------------------------------------------------------------ Computer Vision
add("s3-601", CV, "Fondamentaux", "CS231n : Deep Learning for Computer Vision (Stanford)", "https://cs231n.stanford.edu/",
    lang="en", level="avancé", rtype="cours universitaire", dur=1800, institution="Stanford University",
    desc="Cours de référence : classification d'images, CNN, entraînement, détection, segmentation, Transformers visuels.",
    kw="CNN image classification detection segmentation", prereq="Deep Learning, Python",
    objectives="Concevoir et entraîner un réseau convolutif pour la classification d'images.", skills="CNN, vision",
    activity="Calculer la taille de sortie d'une convolution 3×3, stride 1, padding 1 sur une image 32×32.",
    verified=WEB, quality="A",
    quiz=[q("Une convolution 3×3, stride 1, padding 1 sur 32×32 donne…", ["32×32", "30×30", "16×16"], 0),
          q("Le pooling sert à…", ["réduire la résolution spatiale", "augmenter le nombre de classes", "normaliser les labels"], 0)])

add("s3-602", CV, "Architectures", "Deep Residual Learning for Image Recognition (ResNet)", "https://arxiv.org/abs/1512.03385",
    lang="en", level="avancé", rtype="prépublication (version publiée : CVPR 2016)", dur=60, institution="arXiv",
    authors="K. He, X. Zhang, S. Ren, J. Sun", year=2015,
    desc="Connexions résiduelles qui permettent d'entraîner des réseaux très profonds ; reprises dans les Transformers.",
    kw="ResNet residual connections deep networks", prereq="CNN",
    objectives="Expliquer le rôle des connexions résiduelles.", skills="Architectures profondes",
    activity="Repérer les connexions résiduelles dans nn.TransformerEncoderLayer utilisé par SeqRec.",
    ref="He et al., CVPR 2016", quality="A",
    quiz=[q("Une connexion résiduelle calcule…", ["F(x) + x", "F(x) × 0", "x seul"], 0),
          q("Le problème résolu par ResNet est…", ["la dégradation de l'entraînement des réseaux très profonds", "le manque de données", "la latence réseau"], 0)])

add("s3-603", CV, "Architectures", "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale (ViT)",
    "https://arxiv.org/abs/2010.11929", lang="en", level="avancé", rtype="prépublication (version publiée : ICLR 2021)", dur=60,
    institution="arXiv", authors="A. Dosovitskiy et al.", year=2020,
    desc="Applique un Transformer à des patchs d'image : même architecture que pour le texte ou les séquences d'items.",
    kw="ViT vision transformer patches", prereq="Transformer, CNN",
    objectives="Comparer ViT et CNN.", skills="Transformers visuels",
    activity="Calculer le nombre de patchs 16×16 d'une image 224×224.", ref="Dosovitskiy et al., ICLR 2021", quality="A",
    quiz=[q("Une image 224×224 découpée en patchs 16×16 donne…", ["196 patchs", "224 patchs", "16 patchs"], 0),
          q("ViT traite les patchs comme…", ["une séquence de tokens", "un graphe", "un tableau SQL"], 0)])

add("s3-604", CV, "Pratique", "OpenCV-Python Tutorials", "https://docs.opencv.org/4.x/d6/d00/tutorial_py_root.html",
    lang="en", level="débutant", rtype="documentation officielle", dur=300, institution="OpenCV",
    desc="Tutoriels officiels : manipulation d'images, filtres, détection de contours, caractéristiques.",
    kw="opencv image processing filters edges", prereq="Python, numpy",
    objectives="Appliquer des traitements d'images de base.", skills="Traitement d'images",
    activity="Appliquer un filtre de Canny sur une image et commenter les seuils.", quality="B",
    quiz=[q("Le détecteur de Canny détecte…", ["des contours", "des visages uniquement", "du texte"], 0),
          q("Une image en niveaux de gris a…", ["un seul canal", "trois canaux", "aucun pixel"], 0)])

add("s3-605", CV, "Pratique", "Transfer Learning for Computer Vision Tutorial (PyTorch)",
    "https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html", lang="en", level="intermédiaire",
    rtype="tutoriel", dur=60, institution="PyTorch",
    desc="Réutiliser un réseau pré-entraîné sur ImageNet pour une nouvelle tâche avec peu de données.",
    kw="transfer learning fine-tuning resnet pytorch", prereq="PyTorch, CNN",
    objectives="Distinguer extraction de caractéristiques et fine-tuning.", skills="Transfer learning",
    activity="Geler toutes les couches sauf la dernière et comparer la précision.", quality="B",
    quiz=[q("Geler les couches d'un réseau pré-entraîné signifie…", ["ne pas mettre à jour leurs poids", "les supprimer", "les réinitialiser"], 0),
          q("Le transfer learning est utile quand…", ["on dispose de peu de données pour la nouvelle tâche", "on a des milliards d'exemples étiquetés", "on veut éviter toute évaluation"], 0)])

add("s3-114", ML, "Intelligence artificielle", "Class'Code IAI : comprendre l'intelligence artificielle (MOOC Inria, présentation France Num)",
    "https://www.francenum.gouv.fr/formations/decouvrir-et-comprendre-lintelligence-artificielle-avec-le-mooc-classcode-iai",
    lang="fr", level="débutant", rtype="MOOC", dur=480, institution="Inria Learning Lab (présentation par France Num)",
    desc="Fiche officielle de présentation du MOOC gratuit Class'Code IAI d'Inria, avec le lien d'inscription : notions d'IA, apprentissage, enjeux.",
    kw="MOOC IA initiation Inria Class'Code", prereq="Aucun",
    objectives="Acquérir une culture de base en IA pour en discuter les enjeux.", skills="Culture générale IA",
    activity="Résumer une activité « débranchée » du MOOC et l'adapter à des étudiants de Master.", verified=WEB, quality="A",
    quiz=[q("Class'Code IAI est conçu par…", ["Inria", "une entreprise de jeux vidéo", "la CNIL"], 0),
          q("Une activité « débranchée » est…", ["une activité sans ordinateur pour comprendre un concept", "une panne de courant", "un quiz en ligne"], 0)])
