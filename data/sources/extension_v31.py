"""Extension V3.1 du catalogue (21/12/2026) : ressources en français et en arabe.

Mêmes règles que helpers.py : chaque URL ci-dessous est apparue telle quelle dans les résultats d'un moteur
de recherche le 21/12/2026 (verified_by = WEB31). Les traductions retenues sont des versions officielles publiées
par l'éditeur lui-même (Google, OCDE, UNESCO, EUR-Lex, Hugging Face, ENISA, python.org) : aucune traduction
automatique n'a été ajoutée. Les métadonnées incertaines (auteurs, années) sont laissées à None.
Identifiants « s31-… » : nouveaux, jamais utilisés auparavant (aucune réutilisation d'un identifiant retiré).
"""
from .helpers import add, q

WEB31 = "recherche-web-2026-12-21"
ML, DL, NLP, LLM, AIED = "Machine Learning", "Deep Learning", "NLP et Transformers", "LLM et IA générative", "IA pour l'éducation"
DE, MLOPS, ST, ETH = "Data Engineering", "MLOps et déploiement", "Statistiques et probabilités", "Éthique et protection des données"
GOOGLE = "Google Machine Learning Education"

# ------------------------------------------------------------------ Éthique et protection des données (FR)
add("s31-001", ETH, "Cadre européen", "Règlement (UE) 2016/679 — Règlement général sur la protection des données (texte officiel, EUR-Lex)",
    "https://eur-lex.europa.eu/eli/reg/2016/679/oj/fra", lang="fr", level="intermédiaire", rtype="texte réglementaire", dur=180,
    institution="Union européenne (EUR-Lex, Office des publications)", year=2016,
    desc="Texte officiel du RGPD en français : principes, bases légales, consentement, droits des personnes, effacement.",
    kw="RGPD consentement droit à l'effacement article 17 minimisation", prereq="Aucun",
    objectives="Relier le consentement, le droit à l'effacement et la minimisation aux mécanismes de la plateforme.",
    skills="Conformité (notions juridiques)",
    activity="Lire les articles 7 et 17 et lister ce que SIE-Learn purge lors d'un retrait du consentement.",
    ref="Règlement (UE) 2016/679 du 27 avril 2016", verified=WEB31, quality="A",
    quiz=[q("L'article 17 du RGPD porte sur…", ["le droit à l'effacement", "la portabilité des modèles", "la latence des API"], 0),
          q("Le consentement au sens du RGPD doit être…", ["libre, spécifique, éclairé et univoque", "tacite", "définitif"], 0)])

add("s31-002", ETH, "Cadre européen", "Règlement (UE) 2024/1689 sur l'intelligence artificielle — version française officielle (EUR-Lex)",
    "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/fra", lang="fr", level="avancé", rtype="texte réglementaire", dur=240,
    institution="Union européenne (EUR-Lex, Office des publications)", year=2024,
    desc="Version française du règlement européen sur l'IA : approche par les risques, obligations de transparence, systèmes à haut risque.",
    kw="AI Act règlement IA haut risque éducation transparence", prereq="Notions de RGPD",
    objectives="Situer un système de recommandation éducatif dans la classification des risques du règlement.",
    skills="Analyse réglementaire de systèmes d'IA",
    activity="Lire l'annexe III (éducation) et argumenter si SIE-Learn relève ou non d'un usage à haut risque.",
    ref="Règlement (UE) 2024/1689 du 13 juin 2024", verified=WEB31, quality="A",
    quiz=[q("Le règlement européen sur l'IA classe les systèmes…", ["selon leur niveau de risque", "selon leur langage de programmation", "selon leur coût"], 0),
          q("Une obligation de transparence vise à…", ["informer les personnes qu'elles interagissent avec une IA", "publier le code source", "supprimer les journaux"], 0)])

add("s31-003", ETH, "Sécurité des données", "Guide de la sécurité des données personnelles — édition 2024 (CNIL)",
    "https://www.cnil.fr/fr/guide-de-la-securite-des-donnees-personnelles-nouvelle-edition-2024", lang="fr", level="intermédiaire",
    rtype="guide pratique", dur=120, institution="Commission nationale de l'informatique et des libertés (CNIL)", year=2024,
    desc="Fiches de mesures de sécurité : authentification, journalisation, sauvegardes, chiffrement, sous-traitance, développement.",
    kw="sécurité données personnelles sauvegarde chiffrement journalisation", prereq="Aucun",
    objectives="Choisir des mesures de sécurité proportionnées pour une application web qui traite des traces d'apprentissage.",
    skills="Sécurité applicative (organisation)",
    activity="Cocher la liste de contrôle du guide pour le déploiement Render + Neon et noter les écarts.",
    verified=WEB31, quality="A",
    quiz=[q("Une sauvegarde utile doit être…", ["testée par une restauration", "stockée sur le même disque", "jamais chiffrée"], 0),
          q("La journalisation des accès sert à…", ["détecter et analyser les incidents", "accélérer les requêtes", "remplacer le consentement"], 0)])

add("s31-004", ETH, "Anonymisation", "L'anonymisation de données personnelles (CNIL)",
    "https://www.cnil.fr/fr/lanonymisation-de-donnees-personnelles", lang="fr", level="intermédiaire", rtype="guide pratique", dur=30,
    institution="Commission nationale de l'informatique et des libertés (CNIL)",
    desc="Différence entre anonymisation et pseudonymisation, critères d'individualisation, de corrélation et d'inférence.",
    kw="anonymisation pseudonymisation ré-identification données personnelles", prereq="Aucun",
    objectives="Distinguer une donnée pseudonymisée (toujours personnelle) d'une donnée anonymisée.",
    skills="Protection des données dans les pipelines", activity="Classer les snapshots HMAC de l'ETL SIE-Learn : pseudonymisés ou anonymes ?",
    verified=WEB31, quality="A",
    quiz=[q("Des données pseudonymisées par HMAC sont…", ["toujours des données personnelles", "anonymes", "hors du champ du RGPD"], 0),
          q("Un critère d'anonymisation de la CNIL est l'impossibilité…", ["d'individualiser une personne", "de compresser le fichier", "de trier les lignes"], 0)])

add("s31-005", ETH, "Anonymisation", "Recherche scientifique (hors santé) : enjeux et avantages de l'anonymisation et de la pseudonymisation (CNIL)",
    "https://www.cnil.fr/fr/recherche-scientifique-hors-sante-enjeux-et-avantages-de-lanonymisation-et-de-la-pseudonymisation",
    lang="fr", level="intermédiaire", rtype="guide pratique", dur=25,
    institution="Commission nationale de l'informatique et des libertés (CNIL)",
    desc="Fiche destinée aux chercheurs : quand anonymiser, quand pseudonymiser, et quelles garanties prévoir dans un projet de recherche.",
    kw="recherche scientifique pseudonymisation anonymisation garanties", prereq="Notions de données personnelles (fiche CNIL sur l'anonymisation)",
    objectives="Appliquer les recommandations de la CNIL à une collecte de données d'étudiants dans un mémoire.",
    skills="Gouvernance des données de recherche",
    activity="Rédiger le paragraphe « protection des données » du rapport de collecte réelle SIE-Learn.",
    verified=WEB31, quality="A",
    quiz=[q("La pseudonymisation réduit…", ["le risque en cas de fuite, sans rendre les données anonymes", "le volume de données à zéro", "l'obligation d'information"], 0),
          q("Pour publier un jeu de données de recherche ouvert, il faut en principe…", ["l'anonymiser", "le pseudonymiser seulement", "le chiffrer avec un mot de passe public"], 0)])

add("s31-006", ETH, "Anonymisation", "Pseudonymisation : techniques et bonnes pratiques (ENISA, version française)",
    "https://www.enisa.europa.eu/sites/default/files/all_files/Pseudonymisation%20Techniques%20and%20best%20practices_FR.pdf",
    lang="fr", level="avancé", rtype="rapport institutionnel", dur=120,
    institution="Agence de l'Union européenne pour la cybersécurité (ENISA)", year=2019,
    desc="Rapport technique : compteurs, générateurs aléatoires, fonctions de hachage à clé (HMAC), chiffrement, et attaques par ré-identification.",
    kw="pseudonymisation HMAC hachage clé attaque dictionnaire", prereq="Notions de données personnelles (fiche CNIL sur l'anonymisation)",
    objectives="Justifier le choix d'un HMAC à clé secrète plutôt qu'un hachage simple pour pseudonymiser des identifiants.",
    skills="Pseudonymisation technique", activity="Comparer le HMAC de l'ETL SIE-Learn aux techniques décrites et identifier le secret à protéger.",
    verified=WEB31, quality="A",
    quiz=[q("Un hachage sans clé d'un identifiant court est vulnérable…", ["à une attaque par dictionnaire", "à une panne de disque", "au surapprentissage"], 0),
          q("Avec un HMAC, la sécurité repose sur…", ["le secret de la clé", "la longueur du nom de fichier", "le format CSV"], 0)])

# ------------------------------------------------------------------ IA pour l'éducation (FR, AR)
add("s31-007", AIED, "Politiques publiques", "Perspectives de l'OCDE sur l'éducation numérique 2023 : vers un écosystème numérique efficace",
    "https://www.oecd.org/fr/publications/perspectives-de-l-ocde-sur-l-education-numerique-2023_78afb124-fr.html",
    lang="fr", level="intermédiaire", rtype="rapport institutionnel", dur=360, institution="OCDE", year=2024,
    desc="Édition française du rapport : systèmes d'information sur les élèves, environnements d'apprentissage, évaluation numérique, confiance et équité.",
    kw="éducation numérique écosystème gouvernance données équité", prereq="Aucun", doi="10.1787/78afb124-fr",
    objectives="Situer une plateforme de recommandation dans un écosystème numérique éducatif national.",
    skills="Analyse des politiques éducatives numériques",
    activity="Relever dans le rapport deux conditions de confiance et vérifier si SIE-Learn les satisfait.",
    ref="OCDE (2024), Perspectives de l'OCDE sur l'éducation numérique 2023", verified=WEB31, quality="A",
    quiz=[q("Un écosystème numérique éducatif « efficace » doit notamment être…", ["fiable, utile et équitable", "entièrement privé", "sans données"], 0),
          q("Un DOI OCDE se termine par « -fr » pour indiquer…", ["l'édition française", "une prépublication", "une erreur"], 0)])

add("s31-008", AIED, "Politiques publiques", "الذكاء الاصطناعي والتعليم: إرشادات لواضعي السياسات (اليونسكو)",
    "https://unesdoc.unesco.org/ark:/48223/pf0000380040", lang="ar", level="intermédiaire", rtype="rapport institutionnel", dur=240,
    institution="UNESCO", year=2021,
    desc="Version arabe officielle du guide de l'UNESCO « AI and education: guidance for policy-makers » : usages, risques et recommandations.",
    kw="الذكاء الاصطناعي التعليم السياسات اليونسكو", prereq="Aucun",
    objectives="فهم الفرص والمخاطر المرتبطة باستخدام الذكاء الاصطناعي في التعليم.",
    skills="Analyse des politiques d'IA en éducation",
    activity="Résumer en arabe deux recommandations du guide et les relier à une fonction de SIE-Learn.",
    verified=WEB31, quality="A",
    quiz=[q("يهدف هذا الدليل أساسا إلى مساعدة…", ["واضعي السياسات التعليمية", "مطوري الألعاب", "شركات الإعلان"], 0),
          q("من مخاطر استخدام الذكاء الاصطناعي في التعليم التي يناقشها الدليل…", ["انتهاك خصوصية بيانات المتعلمين", "زيادة سرعة الإنترنت", "انخفاض أسعار الحواسيب"], 0)])

# ------------------------------------------------------------------ NLP (FR)
add("s31-009", NLP, "Transformers", "Cours Hugging Face — chapitre 1 : modèles Transformer (version française)",
    "https://huggingface.co/docs/course/fr/chapter1/1", lang="fr", level="intermédiaire", rtype="cours en ligne", dur=120,
    institution="Hugging Face",
    desc="Traduction française officielle du cours Hugging Face : pipelines, architecture Transformer, encodeurs et décodeurs.",
    kw="transformers pipeline encodeur décodeur attention", prereq="Python, notions de réseaux de neurones",
    objectives="Expliquer le rôle de l'attention et la différence encodeur / décodeur.", skills="Utilisation de modèles pré-entraînés",
    activity="Comparer l'auto-attention causale de SASRec à celle d'un décodeur décrite dans le chapitre.",
    verified=WEB31, quality="B",
    quiz=[q("Un modèle encodeur seul (type BERT) est surtout utilisé pour…", ["la compréhension de texte (classification)", "la génération longue", "la compression d'images"], 0),
          q("Le mécanisme d'attention permet…", ["de pondérer les éléments de la séquence entre eux", "de trier un tableau", "de chiffrer un texte"], 0)])

# ------------------------------------------------------------------ MLOps (FR, AR)
add("s31-010", MLOPS, "Bonnes pratiques", "Bonnes pratiques d'ingénierie du ML (Rules of Machine Learning, version française)",
    "https://developers.google.com/machine-learning/rules-of-ml/?hl=fr", lang="fr", level="intermédiaire", rtype="guide pratique", dur=90,
    institution=GOOGLE, authors="M. Zinkevich",
    desc="Version française officielle des règles d'ingénierie du ML : premier pipeline, métriques, biais entraînement / production.",
    kw="ingénierie ML pipeline métriques biais entraînement production", prereq="Bases du ML",
    objectives="Appliquer les premières règles (pipeline simple, métriques, surveillance) à un système de recommandation.",
    skills="Conception de systèmes ML", activity="Associer trois règles aux choix de déploiement de SIE-Learn (porte de publication, rollback).",
    verified=WEB31, quality="A",
    quiz=[q("La règle n° 1 recommande…", ["de ne pas hésiter à lancer un produit sans ML", "d'utiliser toujours un réseau profond", "d'éviter les métriques"], 0),
          q("Le biais entraînement / production (training-serving skew) désigne…", ["un écart entre les données d'entraînement et celles vues en production", "une erreur de syntaxe", "un problème d'affichage"], 0)])

add("s31-011", MLOPS, "Bonnes pratiques", "قواعد تعلُّم الآلة: أفضل الممارسات في هندسة تعلُّم الآلة (Google، النسخة العربية)",
    "https://developers.google.com/machine-learning/rules-of-ml/?hl=ar", lang="ar", level="intermédiaire", rtype="guide pratique", dur=90,
    institution=GOOGLE, authors="M. Zinkevich",
    desc="Version arabe officielle des « Rules of Machine Learning » de Google.",
    kw="هندسة تعلم الآلة أفضل الممارسات مقاييس", prereq="أساسيات تعلم الآلة",
    objectives="تطبيق القواعد الأولى لبناء نظام تعلم آلي في الإنتاج.", skills="Conception de systèmes ML",
    activity="Choisir en arabe trois règles et les relier au pipeline de SIE-Learn.", verified=WEB31, quality="A",
    quiz=[q("قبل استخدام تعلم الآلة يُنصح بـ…", ["بناء خط معالجة بسيط ومقاييس واضحة", "جمع أكبر نموذج ممكن", "تجاهل المراقبة"], 0),
          q("مراقبة النموذج بعد النشر ضرورية لأن…", ["البيانات قد تتغير مع الزمن", "النموذج لا يتغير أبدا", "الخادم لا يتعطل"], 0)])

add("s31-012", MLOPS, "Gestion de projet", "مراحل تطوير تعلُّم الآلة (Google، النسخة العربية)",
    "https://developers.google.com/machine-learning/managing-ml-projects/phases?hl=ar", lang="ar", level="débutant", rtype="guide pratique",
    dur=30, institution=GOOGLE,
    desc="Version arabe officielle : phases d'un projet ML (idéation, expérimentation, mise en production) et incertitude associée.",
    kw="إدارة مشاريع تعلم الآلة مراحل التطوير", prereq="Aucun",
    objectives="التمييز بين مرحلة التجريب ومرحلة الإنتاج في مشروع تعلم آلي.", skills="Gestion de projet ML",
    activity="Situer en arabe l'état actuel de SIE-Learn (collecte réelle) dans ces phases.", verified=WEB31, quality="B",
    quiz=[q("تتميز مشاريع تعلم الآلة عن البرمجيات التقليدية بـ…", ["قدر أكبر من عدم اليقين", "غياب البيانات", "عدم الحاجة للاختبار"], 0),
          q("المرحلة التي يُختبر فيها النموذج على بيانات حقيقية تسبق…", ["النشر في الإنتاج", "صياغة المشكلة", "جمع الأفكار"], 0)])

# ------------------------------------------------------------------ Machine Learning (FR, AR)
add("s31-013", ML, "Représentations", "Embeddings — module du Machine Learning Crash Course (version française)",
    "https://developers.google.com/machine-learning/crash-course/embeddings?hl=fr", lang="fr", level="intermédiaire", rtype="cours en ligne",
    dur=60, institution=GOOGLE,
    desc="Module officiel en français : espaces d'embeddings, embeddings statiques et contextuels, obtention d'embeddings.",
    kw="embeddings plongements similarité représentation", prereq="Bases du Machine Learning Crash Course",
    objectives="Expliquer comment un embedding rapproche des éléments similaires dans un espace vectoriel.",
    skills="Représentations vectorielles", activity="Relier ce module à la matrice d'embeddings d'items de SASRec et à l'index LSA.",
    verified=WEB31, quality="B",
    quiz=[q("Un embedding est…", ["une représentation vectorielle dense", "un fichier de configuration", "un type de base de données"], 0),
          q("Deux items proches dans l'espace d'embedding sont…", ["considérés comme similaires", "forcément identiques", "sans relation"], 0)])

add("s31-014", ML, "Représentations", "التضمينات (Embeddings) — وحدة من الدورة المكثّفة عن تعلُّم الآلة (Google)",
    "https://developers.google.com/machine-learning/crash-course/embeddings?hl=ar", lang="ar", level="intermédiaire", rtype="cours en ligne",
    dur=60, institution=GOOGLE,
    desc="Module officiel en arabe sur les embeddings, avec exercices interactifs et quiz.",
    kw="التضمينات تمثيل متجهي تشابه", prereq="أساسيات الدورة المكثّفة عن تعلُّم الآلة",
    objectives="فهم كيف تمثل التضمينات العناصر في فضاء متجهي.", skills="Représentations vectorielles",
    activity="Expliquer en arabe pourquoi deux ressources proches dans l'index sémantique sont recommandées ensemble.",
    verified=WEB31, quality="B",
    quiz=[q("التضمين هو…", ["تمثيل متجهي كثيف", "ملف نصي", "قاعدة بيانات"], 0),
          q("العنصران المتقاربان في فضاء التضمين يكونان…", ["متشابهين", "متطابقين دائما", "بلا علاقة"], 0)])

add("s31-015", ML, "Fondamentaux", "مقدّمة عن تعلُّم الآلة (Google، النسخة العربية)",
    "https://developers.google.com/machine-learning/intro-to-ml?hl=ar", lang="ar", level="débutant", rtype="cours en ligne", dur=30,
    institution=GOOGLE,
    desc="Cours d'introduction officiel en arabe : apprentissage supervisé, non supervisé, par renforcement et IA générative.",
    kw="مقدمة تعلم الآلة التعلم الخاضع للإشراف", prereq="Aucun",
    objectives="التمييز بين أنواع تعلم الآلة الرئيسية.", skills="Culture ML de base",
    activity="Classer en arabe la tâche de SIE-Learn (prédiction de la prochaine ressource) dans une famille d'apprentissage.",
    verified=WEB31, quality="B",
    quiz=[q("في التعلم الخاضع للإشراف تكون البيانات…", ["مصنفة بعلامات", "بدون أي علامات", "صورا فقط"], 0),
          q("التوصية بالمورد التالي مثال على…", ["التنبؤ من بيانات سابقة", "ضغط الملفات", "التشفير"], 0)])

add("s31-016", ML, "Fondamentaux", "وضع إطار لمشكلة تعلُّم الآلة (Google، النسخة العربية)",
    "https://developers.google.com/machine-learning/problem-framing/ml-framing?hl=ar", lang="ar", level="débutant", rtype="cours en ligne",
    dur=45, institution=GOOGLE,
    desc="Cours officiel en arabe : passer d'un besoin à une tâche ML, choisir la sortie du modèle et la métrique de succès.",
    kw="صياغة المشكلة تعلم الآلة مقاييس النجاح", prereq="مقدّمة عن تعلُّم الآلة",
    objectives="صياغة مشكلة التوصية كمسألة تعلم آلي مع مقياس نجاح واضح.", skills="Cadrage de projet ML",
    activity="Formuler en arabe l'objectif de SIE-Learn et sa métrique (nDCG@10) selon la démarche du cours.",
    verified=WEB31, quality="B",
    quiz=[q("أول خطوة في وضع إطار للمشكلة هي…", ["فهم الهدف والمشكلة", "اختيار أكبر نموذج", "شراء خوادم"], 0),
          q("مقياس النجاح يجب أن يكون…", ["قابلا للقياس ومرتبطا بالهدف", "غامضا", "غير مرتبط بالمستخدم"], 0)])

add("s31-017", ML, "Évaluation", "مسرد مصطلحات تعلُّم الآلة: المقاييس (Google)",
    "https://developers.google.com/machine-learning/glossary/metrics?hl=ar", lang="ar", level="intermédiaire",
    rtype="documentation officielle", dur=40, institution=GOOGLE,
    desc="Glossaire officiel en arabe des métriques : précision, rappel, AUC, perte, etc.",
    kw="مقاييس الدقة الاستدعاء precision recall", prereq="مقدّمة عن تعلُّم الآلة",
    objectives="تعريف مقاييس التقييم الشائعة بدقة.", skills="Évaluation de modèles",
    activity="Vérifier en arabe pourquoi un rappel ne peut pas dépasser 1 (correction n° 2 de la V3).", verified=WEB31, quality="B",
    quiz=[q("الاستدعاء (recall) قيمة تقع بين…", ["0 و 1", "0 و 100 دائما", "-1 و 1"], 0),
          q("الدقة (precision) هي نسبة…", ["التوقعات الإيجابية الصحيحة من كل التوقعات الإيجابية", "كل البيانات", "الأخطاء فقط"], 0)])

# ------------------------------------------------------------------ Deep Learning / LLM (AR)
add("s31-018", DL, "Modèles séquentiels", "مسرد مصطلحات تعلُّم الآلة: نماذج التسلسل (Google)",
    "https://developers.google.com/machine-learning/glossary/sequence?hl=ar", lang="ar", level="intermédiaire",
    rtype="documentation officielle", dur=30, institution=GOOGLE,
    desc="Glossaire officiel en arabe des modèles de séquence : RNN, LSTM, n-grammes, gradient explosif.",
    kw="نماذج التسلسل الشبكات العصبية المتكررة LSTM", prereq="مقدّمة عن تعلُّم الآلة",
    objectives="فهم المصطلحات الأساسية للنماذج التي تعالج التسلسلات.", skills="Modèles séquentiels (vocabulaire)",
    activity="Expliquer en arabe en quoi l'historique d'un étudiant est une séquence pour SASRec.", verified=WEB31, quality="B",
    quiz=[q("نموذج التسلسل يتعامل مع بيانات…", ["مرتبة زمنيا أو موضعيا", "عشوائية بلا ترتيب", "صور ثابتة فقط"], 0),
          q("LSTM هو نوع من…", ["الشبكات العصبية المتكررة", "قواعد البيانات", "بروتوكولات الشبكة"], 0)])

add("s31-019", LLM, "Fondamentaux", "مقدمة عن النماذج اللغوية الكبيرة — الدورة المكثّفة عن تعلُّم الآلة (Google)",
    "https://developers.google.com/machine-learning/crash-course/llm?hl=ar", lang="ar", level="intermédiaire", rtype="cours en ligne",
    dur=60, institution=GOOGLE,
    desc="Module officiel en arabe : modèles de langue, Transformers, réglage fin, distillation et ingénierie des requêtes.",
    kw="النماذج اللغوية الكبيرة المحولات الضبط الدقيق", prereq="التضمينات (Embeddings)",
    objectives="فهم مبدأ النماذج اللغوية الكبيرة وبنية المحولات.", skills="Culture LLM",
    activity="Comparer en arabe la prédiction du prochain mot (LLM) et la prédiction de la prochaine ressource (SASRec).",
    verified=WEB31, quality="B",
    quiz=[q("النموذج اللغوي يتنبأ بـ…", ["الرمز التالي في النص", "سعر السهم", "لون الصورة"], 0),
          q("التقطير (distillation) يهدف إلى…", ["إنتاج نموذج أصغر يحاكي نموذجا أكبر", "حذف البيانات", "زيادة حجم النموذج"], 0)])

add("s31-020", ETH, "Équité", "الإنصاف في تعلُّم الآلة — وحدة من الدورة المكثّفة (Google)",
    "https://developers.google.com/machine-learning/crash-course/fairness?hl=ar", lang="ar", level="intermédiaire", rtype="cours en ligne",
    dur=60, institution=GOOGLE,
    desc="Module officiel en arabe : types de biais, évaluation du biais et atténuation.",
    kw="الإنصاف التحيز تعلم الآلة", prereq="مقدّمة عن تعلُّم الآلة",
    objectives="تحديد أنواع التحيز وتقييمها في نموذج تعلم آلي.", skills="Évaluation de l'équité",
    activity="Identifier en arabe le biais du bundle (9,3 % des cas de test) et sa nature.", verified=WEB31, quality="B",
    quiz=[q("تحيز الاختيار ينشأ عندما…", ["لا تمثل البيانات المجتمع الحقيقي", "يكون النموذج سريعا", "تكون الشاشة صغيرة"], 0),
          q("تقييم الإنصاف يتطلب مقارنة الأداء…", ["بين مجموعات مختلفة", "على مثال واحد", "بدون بيانات"], 0)])

# ------------------------------------------------------------------ Statistiques / outils (FR)
add("s31-021", ST, "Apprentissage statistique", "Apprentissage statistique — introduction (Wikistat, Institut de mathématiques de Toulouse)",
    "https://www.math.univ-toulouse.fr/~besse/Wikistat/pdf/st-m-Intro-ApprentStat.pdf", lang="fr", level="intermédiaire",
    rtype="cours universitaire", dur=90, institution="Université de Toulouse — Institut de mathématiques (Wikistat)",
    desc="Vignette de cours en français : risque, sur-apprentissage, validation croisée, choix de modèle.",
    kw="apprentissage statistique validation croisée risque sur-apprentissage", prereq="Statistiques de base",
    objectives="Expliquer l'arbitrage biais / variance et le rôle d'un échantillon de test.", skills="Évaluation de modèles",
    activity="Relier le protocole leave-last-out de SIE-Learn aux principes de séparation apprentissage / test.",
    verified=WEB31, quality="B",
    quiz=[q("La validation croisée sert à…", ["estimer l'erreur de généralisation", "augmenter la taille du jeu d'entraînement", "supprimer les valeurs manquantes"], 0),
          q("Un modèle trop complexe risque…", ["le sur-apprentissage", "le sous-apprentissage systématique", "une erreur de syntaxe"], 0)])

add("s31-022", ML, "Outils", "Tutoriel : apprentissage statistique avec Python et scikit-learn (Wikistat)",
    "https://www.math.univ-toulouse.fr/~besse/Wikistat/pdf/st-tutor3-python-scikit.pdf", lang="fr", level="intermédiaire",
    rtype="tutoriel", dur=120, institution="Université de Toulouse — Institut de mathématiques (Wikistat)",
    desc="Tutoriel en français : pandas, scikit-learn, pipelines de modélisation et comparaison de méthodes.",
    kw="python scikit-learn pandas tutoriel", prereq="Python",
    objectives="Construire et comparer des modèles avec scikit-learn.", skills="scikit-learn",
    activity="Reproduire le TF-IDF + LSA de SIE-Learn avec scikit-learn en suivant le tutoriel.",
    verified=WEB31, quality="B",
    quiz=[q("Dans scikit-learn, la méthode fit()…", ["entraîne un estimateur", "affiche un graphique", "supprime les données"], 0),
          q("Un Pipeline scikit-learn permet…", ["d'enchaîner prétraitements et modèle", "de déployer sur Render", "de chiffrer un fichier"], 0)])

add("s31-023", DE, "Programmation Python", "Le tutoriel Python (documentation officielle, version française)",
    "https://docs.python.org/fr/3.12/tutorial/index.html", lang="fr", level="débutant", rtype="documentation officielle", dur=480,
    institution="Python Software Foundation",
    desc="Traduction française officielle du tutoriel Python : structures de données, modules, exceptions, classes.",
    kw="python tutoriel structures de données modules", prereq="Aucun",
    objectives="Maîtriser les bases du langage utilisées par l'ETL et l'API de SIE-Learn.", skills="Programmation Python",
    activity="Lire le chapitre sur les exceptions et repérer la gestion du KeyError('ts') corrigée dans l'ETL.",
    verified=WEB31, quality="A",
    quiz=[q("Un KeyError est levé quand…", ["une clé absente est lue dans un dictionnaire", "un fichier est trop gros", "le réseau est lent"], 0),
          q("Une compréhension de liste permet…", ["de construire une liste de façon concise", "de compiler en C", "de créer une base de données"], 0)])


# ------------------------------------------------------------------ Revérification du 21/12/2026
# Ressources déjà présentes en V3 (verified_by vide au 18/12) dont l'URL exacte, ou son équivalent canonique
# (même chemin avec ou sans « www. », numéro de version arXiv, paramètre authuser), est apparue dans les
# résultats d'un moteur de recherche le 21/12/2026. Aucune autre métadonnée n'est modifiée.
REVERIFIED_V31 = {
    "s3-703", "s3-704", "s3-803", "s3-804", "s3-904", "s3-906", "s3-1202", "s3-1301", "r045", "s3-1303", "s3-1401",
    "s3-1404", "s3-1405", "r059", "s3-1506", "s3-1602", "s3-1603", "s3-1605", "s3-1703", "s3-1704", "s3-1902",
    "s3-1903", "s3-1904", "s3-1905", "r014", "s3-105", "s3-113", "s3-207", "s3-301", "s3-302", "s3-305", "s3-306",
    "s3-402", "s3-405", "s3-504", "s3-505", "s3-602", "s3-603", "s3-604", "s3-605", "s3-002", "s3-003", "s3-004",
    "s3-007", "r010", "s3-010", "s3-011", "s3-020",
}
# Toujours sans confirmation par recherche web (restent « non vérifiable » tant que le contrôle HTTP n'est pas fait) :
# s3-705, s3-1002, s3-1102, s3-1203, s3-1204, s3-005, s3-019, s3-109, s3-206, s3-404.
# Application : build_catalog.py, après l'import de tous les modules sources.
