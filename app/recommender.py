"""Moteur de recommandation hybride Cascade (même patron que le notebook 05).

  Étage 1  candidats = profil sémantique (embeddings texte) ∪ top du Transformer SASRec
  Étage 2  re-ranking : beta·z(SASRec) + (1 − beta)·z(sémantique) + préférences (langue, niveau)
           beta = 0 pour une ressource inconnue du modèle (cold-start item) ;
           sans historique, le profil vient des thèmes de l'onboarding (cold-start utilisateur)
  Étage 3  MMR(lambda) sur la similarité sémantique, pour diversifier la liste

Bras A (baseline de l'A/B test) : TF-IDF sur l'historique, sinon popularité ; pas de SASRec ni de MMR.
Les deux bras appliquent les mêmes préférences de langue et de niveau : l'A/B test mesure donc
l'apport de la cascade (SASRec + MMR), pas celui des préférences.

Un SASRec n'est utilisé que s'il a été publié dans le registre pour la même provenance de données
(un modèle entraîné sur la simulation ne sert jamais les vrais étudiants).

Ajouts V3 (poids documentés, en écarts-types du score z, choisis pour qu'une préférence départage
des ressources de pertinence proche sans jamais écraser la pertinence) :
  langue préférée +0,4 · écart de niveau −0,3 par marche · ressource « avancée » pour un débutant −0,6
  de plus · format préféré +0,2 · durée > 2 × le temps hebdomadaire −0,3 · qualité de source A +0,1 /
  C −0,1 · proximité d'une ressource rejetée (dernière note <= 2) −0,5 × similarité.
  Diversité : au plus 3 ressources d'un même établissement et 4 d'un même format dans un Top-10
  (contrainte appliquée après la MMR, par substitution dans le vivier de candidats).
Ajout V3.2 (langue préférée, mêmes règles dans les deux bras) : 122 ressources sur 160 sont en anglais
et l'index TF-IDF de caractères rapproche les textes d'une même langue, si bien que la MMR écartait les
ressources françaises comme « redondantes » ; un étudiant FR (Deep Learning, RecSys, ML) recevait 10
ressources anglaises. Désormais : (1) les 15 meilleures ressources de la langue préférée ET des thèmes
choisis entrent dans le vivier de candidats ; (2) quota : au moins 4 sur 10 dans la langue préférée si le
vivier en contient sur ces thèmes (substitution des dernières ressources d'une autre langue). Aucune
ressource hors thèmes n'est ajoutée pour remplir le quota. Le contrôle ETL (sans langue) est inchangé.
Cold-start item (problème 8) : une ressource absente des séquences d'ENTRAÎNEMENT du modèle a un
score SASRec NaN (son embedding n'a jamais reçu de gradient) : elle est classée par le seul
composant sémantique, et l'explication le dit.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

LEVEL_RANK = {"débutant": 0, "intermédiaire": 1, "avancé": 2}
LANG_BONUS = 0.4          # en écarts-types : la langue préférée passe devant à pertinence égale
LEVEL_PENALTY = 0.3       # par marche de niveau d'écart
BEGINNER_ADVANCED_PENALTY = 0.6   # protection des débutants : pas d'articles avancés en tête de liste
FORMAT_BONUS = 0.2
LONG_PENALTY = 0.3        # ressource plus longue que 2 × le temps disponible par semaine
QUALITY_BONUS = {"A": 0.1, "B": 0.0, "C": -0.1}
REJECTED_PENALTY = 0.5
MAX_SAME_INSTITUTION = 3
MAX_SAME_FORMAT = 4
CANDIDATES = 40
LANG_CANDIDATES = 15      # ressources de la langue préférée ajoutées au vivier de candidats (bras B)
LANG_MIN_SHARE = 0.4      # au moins 4 ressources sur 10 dans la langue préférée, si le vivier en contient
DOC_FIELDS = ("title", "description", "keywords", "theme", "subtheme", "skills", "learning_objectives",
              "prerequisites")


def zscore(a: np.ndarray) -> np.ndarray:
    """Centre-réduit ; renvoie 0 si toutes les valeurs sont égales (évite la division par ~0)."""
    a = np.asarray(a, float)
    sd = a.std()
    if a.size == 0 or sd < 1e-9:
        return np.zeros_like(a)
    return (a - a.mean()) / sd


def mmr(candidates: list[int], scores: np.ndarray, sim: np.ndarray, k: int, lam: float) -> list[int]:
    """Maximal Marginal Relevance : argmax λ·pertinence − (1 − λ)·max similarité aux items déjà choisis.
    Les scores sont ramenés dans [0, 1] pour être comparables à la similarité cosinus."""
    s = np.asarray(scores, float)
    s = (s - s.min()) / (s.max() - s.min() + 1e-9)
    chosen, max_sim = [], np.zeros(len(candidates))
    available = np.ones(len(candidates), bool)
    S = sim[np.ix_(candidates, candidates)]
    for _ in range(min(k, len(candidates))):
        value = lam * s - (1 - lam) * max_sim
        value[~available] = -np.inf
        j = int(np.argmax(value))
        chosen.append(j)
        available[j] = False
        max_sim = np.maximum(max_sim, S[j])
    return [candidates[j] for j in chosen]


def language_quota(top: list[int], pool: list[int], index: "SemanticIndex", lang: str | None, themes, k: int) -> list[int]:
    """V3.2 — quota de langue, identique dans les deux bras de l'A/B test.
    Si le Top-k contient moins de ceil(LANG_MIN_SHARE · k) ressources dans la langue préférée, les
    meilleures ressources de cette langue présentes dans le vivier classé (et dans les thèmes choisis)
    remplacent les dernières ressources d'une autre langue. Rien n'est ajouté hors thèmes : s'il n'existe
    pas de ressource de la langue sur ces thèmes, la liste reste inchangée (pas de remplissage)."""
    if not lang or not top:
        return top
    need = int(np.ceil(LANG_MIN_SHARE * k)) - sum(index.lang[j] == lang for j in top)
    if need <= 0:
        return top
    shown = set(top)
    extra = [j for j in pool if j not in shown and index.lang_match(np.array([j]), lang, themes)[0]][:need]
    out = list(top)
    for j in extra:
        for pos in range(len(out) - 1, -1, -1):
            if index.lang[out[pos]] != lang:
                out[pos] = j
                break
    # ordre : celui du vivier (pertinence), pour que les ressources promues ne restent pas toutes en bas
    rank = {j: n for n, j in enumerate(pool)}
    promoted = set(extra)
    kept = [j for j in out if j not in promoted]
    merged, pi = [], iter(sorted(promoted, key=lambda j: rank.get(j, 0)))
    nxt = next(pi, None)
    for j in kept:
        while nxt is not None and rank.get(nxt, 0) <= rank.get(j, len(pool)):
            merged.append(nxt)
            nxt = next(pi, None)
        merged.append(j)
    while nxt is not None:
        merged.append(nxt)
        nxt = next(pi, None)
    return merged[:k]


class SemanticIndex:
    """Embeddings légers multilingues : TF-IDF de n-grammes de caractères (FR/EN/AR) puis LSA."""

    def __init__(self, rows: list[dict], dim: int = 48, embeddings_file: str = ""):
        self.ids = [r["item_id"] for r in rows]
        self.pos = {i: j for j, i in enumerate(self.ids)}
        col = lambda f: np.array([r.get(f) for r in rows], dtype=object)  # noqa: E731
        self.title = np.array([r.get("title") or r["item_id"] for r in rows], dtype=object)
        self.theme, self.lang, self.fmt = col("theme"), col("lang"), col("format")
        self.institution = np.array([r.get("institution") or r.get("publisher") or "" for r in rows], dtype=object)
        self.quality = col("source_quality")
        self.duration = np.array([r.get("duration_min") or 0 for r in rows], float)
        self.level = np.array([LEVEL_RANK.get(r.get("level"), 1) for r in rows])
        docs = [document(r) for r in rows]
        tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        X = tfidf.fit_transform(docs)
        self.X = normalize(X)                        # TF-IDF « pur » pour le bras A
        self.embedding_name = "tfidf-char-lsa"
        external = load_embeddings(embeddings_file, self.ids) if embeddings_file else None
        if external is not None:
            self.E, self.embedding_name = external
        else:
            dim = max(2, min(dim, X.shape[0] - 1, X.shape[1] - 1))
            self.E = normalize(TruncatedSVD(dim, random_state=42).fit_transform(X)).astype(np.float32)
        self.sim = self.E @ self.E.T
        # V3.3 : vecteur de chaque thème calculé une fois (il ne dépend que du catalogue)
        self.theme_vec = {t: normalize(self.E[self.theme == t].mean(0, keepdims=True))[0]
                          for t in set(self.theme.tolist())}

    def profile(self, history: list[str], themes=()) -> np.ndarray | None:
        """Moyenne pondérée des embeddings : récence (0,9^âge) pour l'historique, 0,5 par thème choisi."""
        vecs, weights = [], []
        known = [i for i in history if i in self.pos][-20:]
        for age, item_id in enumerate(reversed(known)):
            vecs.append(self.E[self.pos[item_id]])
            weights.append(0.9 ** age)
        for t in themes:
            if t in self.theme_vec:
                vecs.append(self.theme_vec[t])
                weights.append(0.5)
        if not vecs:
            return None
        p = (np.array(weights)[:, None] * np.stack(vecs)).sum(0)
        return p / (np.linalg.norm(p) + 1e-9)

    def lang_match(self, rows: np.ndarray, lang: str, themes=()) -> np.ndarray:
        """Ressources (indices `rows`) dans la langue `lang` et, si des thèmes sont choisis, dans ces thèmes."""
        ok = self.lang[rows] == lang
        if themes:
            ok &= np.isin(self.theme[rows], list(themes))
        return ok

    def preference_bonus(self, level: str | None, lang: str | None, formats=(), weekly_minutes=None,
                         rejected=()) -> np.ndarray:
        bonus = np.zeros(len(self.ids))
        if lang:
            bonus += LANG_BONUS * (self.lang == lang)
        if level in LEVEL_RANK:
            bonus -= LEVEL_PENALTY * np.abs(self.level - LEVEL_RANK[level])
            if level == "débutant":
                bonus -= BEGINNER_ADVANCED_PENALTY * (self.level == 2)
        if formats:
            bonus += FORMAT_BONUS * np.isin(self.fmt, list(formats))
        if weekly_minutes:
            bonus -= LONG_PENALTY * (self.duration > 2 * weekly_minutes)
        bonus += np.array([QUALITY_BONUS.get(q, 0.0) for q in self.quality])
        rej = [self.pos[i] for i in rejected if i in self.pos]
        if rej:
            bonus -= REJECTED_PENALTY * np.clip(self.sim[:, rej].max(1), 0, 1)
        return bonus


def document(r: dict) -> str:
    """Texte riche d'une ressource pour l'index sémantique (V3 : compétences, objectifs, prérequis)."""
    text = " ".join(str(r.get(f) or "") for f in DOC_FIELDS)
    # Le renommage du site (SIE-Learn -> Bawsala) ne doit pas déplacer les vecteurs pendant la collecte :
    # l'index garde l'ancien nom, donc les recommandations restent identiques et comparables.
    text = text.replace("Bawsala", "SIE-Learn")
    return text + f" theme_{r.get('theme')} format_{r.get('format')} lang_{r.get('lang')}"


def load_embeddings(path: str, ids: list[str]):
    """Embeddings pré-calculés hors ligne (scripts/compute_embeddings.py) : fichier .npz avec
    `ids`, `E` et `model`. Utilisés seulement s'ils couvrent TOUT le catalogue actif ; sinon on garde
    TF-IDF + LSA (une ressource sans vecteur serait invisible)."""
    import logging
    import os
    if not os.path.exists(path):
        logging.getLogger("sie.reco").warning("Embeddings %s introuvables : TF-IDF + LSA", path)
        return None
    data = np.load(path, allow_pickle=False)
    pos = {i: j for j, i in enumerate(data["ids"].tolist())}
    if any(i not in pos for i in ids):
        logging.getLogger("sie.reco").warning("Embeddings %s incomplets pour ce catalogue : TF-IDF + LSA", path)
        return None
    E = normalize(data["E"][[pos[i] for i in ids]]).astype(np.float32)
    return E, str(data["model"])


@dataclass
class SeqModel:
    """SASRec publié dans le registre, prêt à servir."""
    net: object
    vocab: dict
    version: str
    source: str
    beta: float = 0.7
    coverage: float = 1.0
    meta: dict = field(default_factory=dict)
    trained_items: set | None = None     # ressources vues dans les séquences d'entraînement

    def known(self, item_id: str) -> bool:
        """Une ressource est « connue » si elle a été VUE à l'entraînement, pas seulement présente
        dans le vocabulaire (sinon son embedding aléatoire produirait un score faussement fiable)."""
        if item_id not in self.vocab:
            return False
        return self.trained_items is None or item_id in self.trained_items

    def scores(self, history: list[str], index: SemanticIndex) -> np.ndarray | None:
        """Score SASRec de chaque ressource de l'index ; NaN pour les ressources jamais vues à l'entraînement."""
        import torch
        seq = [self.vocab[i] for i in history if self.known(i)][-self.net.max_len:]
        if not seq:
            return None
        with torch.no_grad():
            out = self.net.score([seq])[0]
        s = np.full(len(index.ids), np.nan)
        for j, item_id in enumerate(index.ids):
            if self.known(item_id):
                s[j] = out[self.vocab[item_id]]
        return s


def cascade_scores(index: SemanticIndex, valid: np.ndarray, sem: np.ndarray | None, seq: np.ndarray | None,
                   beta: float, pop: np.ndarray, bonus: np.ndarray, lang: str | None = None, themes=()):
    """Étages 1 et 2. Renvoie (candidats, score final, détails par candidat)."""
    sem_v = sem if sem is not None else np.zeros(len(index.ids))
    c1 = valid[np.argsort(-sem_v[valid], kind="stable")[:CANDIDATES]]
    if lang:                                       # V3.2 : les meilleures ressources de la langue préférée
        own = valid[index.lang_match(valid, lang, themes)]   # (et des thèmes choisis) entrent toujours dans
        if len(own):                               # le vivier : sinon le bonus de langue ne peut pas jouer
            c1 = np.unique(np.concatenate([c1, own[np.argsort(-sem_v[own], kind="stable")[:LANG_CANDIDATES]]]))
    if seq is not None:
        sv = np.where(np.isnan(seq[valid]), -np.inf, seq[valid])
        c2 = valid[np.argsort(-sv, kind="stable")[:CANDIDATES]]
        cand = np.unique(np.concatenate([c1, c2]))
    else:
        cand = c1
    warm = np.zeros(len(cand), bool)
    z_seq = np.zeros(len(cand))
    if sem is None and seq is None:                # aucun signal : popularité
        z_sem = np.zeros(len(cand))
        final = zscore(np.log1p(pop[cand]))
    else:
        z_sem = zscore(sem_v[cand])
        if seq is not None:
            warm = ~np.isnan(seq[cand])
            if warm.sum() > 1:
                z_seq[warm] = zscore(seq[cand][warm])
        b = np.where(warm, beta, 0.0)              # cold-start item : beta = 0 (bascule sémantique)
        final = b * z_seq + (1 - b) * z_sem + 0.05 * zscore(np.log1p(pop[cand]))
    final = final + bonus[cand]
    details = dict(z_sem=z_sem, z_seq=z_seq, warm=warm, bonus=bonus[cand])
    return cand, final, details


class Engine:
    def __init__(self):
        self.lock = threading.Lock()
        self.index: SemanticIndex | None = None
        self.catalog_version = ""
        self.pop: dict[str, np.ndarray] = {}
        self.models: dict[str, SeqModel] = {}       # provenance -> SASRec publié

    # ---------------------------------------------------------------- état
    def load_catalog(self, rows: list[dict], version: str, popularity: dict[str, dict], embeddings_file: str = ""):
        index = SemanticIndex(rows, embeddings_file=embeddings_file)
        pop = {src: np.array([counts.get(i, 0) for i in index.ids], float) for src, counts in popularity.items()}
        with self.lock:
            self.index, self.catalog_version, self.pop = index, version, pop

    def set_model(self, source: str, model: SeqModel | None):
        with self.lock:
            if model is None:
                self.models.pop(source, None)
            else:
                self.models[source] = model

    def version(self, source: str) -> str:
        m = self.models.get(source)
        return m.version if m else "semantic-only"

    def popularity(self, source: str) -> np.ndarray:
        p = self.pop.get(source)
        return p if p is not None else np.zeros(len(self.index.ids))

    # ---------------------------------------------------------------- recommandation
    def recommend(self, history: list[str], exclude: set, k: int = 10, lam: float = 0.7, arm: str = "B",
                  themes=(), level: str | None = None, lang: str | None = None, source: str = "real",
                  formats=(), weekly_minutes=None, rejected=()) -> list[dict]:
        index = self.index
        valid = np.array([j for j, i in enumerate(index.ids) if i not in exclude], dtype=int)
        if len(valid) == 0:
            return []
        pop = self.popularity(source)
        bonus = index.preference_bonus(level, lang, formats, weekly_minutes, rejected)
        prof = index.profile(history, themes)
        sem = index.E @ prof if prof is not None else None
        if arm == "A":
            return self._baseline(history, valid, sem, pop, bonus, k, themes, level, lang)

        model = self.models.get(source)
        seq = model.scores(history, index) if model else None
        cand, final, det = cascade_scores(index, valid, sem, seq, model.beta if model else 0.0, pop, bonus, lang, themes)
        order = np.argsort(-final, kind="stable")
        pool_size = max(3 * k, 20)
        pool = [int(cand[o]) for o in order[:pool_size]]
        pool_scores = final[order[:pool_size]]
        top = mmr(pool, pool_scores, index.sim, len(pool), lam) if lam < 1 else pool
        top = diversify(top, index, k)
        top = language_quota(top, [int(cand[o]) for o in order], index, lang, themes, k)
        relevance_top = set(pool[:k])
        pos_in_cand = {int(c): n for n, c in enumerate(cand)}
        out = []
        for j in top:
            n = pos_in_cand[j]
            reasons = self._reasons(j, history, themes, level, lang, prof is not None, formats)
            if model is not None:
                if det["warm"][n] and det["z_seq"][n] > 0:
                    reasons.insert(0, f"Suite fréquente des ressources que vous avez appréciées (SASRec {model.version})")
                elif not det["warm"][n]:
                    reasons.append("Ressource jamais vue par le modèle séquentiel : choisie par similarité de contenu")
            if lam < 1 and j not in relevance_top:
                reasons.append("Ajoutée pour diversifier votre liste (MMR)")
            out.append(dict(item_id=index.ids[j], reasons=reasons,
                            scores=dict(semantic=round(float(det["z_sem"][n]), 3),
                                        sequential=round(float(det["z_seq"][n]), 3) if det["warm"][n] else None,
                                        preferences=round(float(det["bonus"][n]), 3),
                                        final=round(float(final[n]), 3))))
        return out

    def _baseline(self, history, valid, sem, pop, bonus, k, themes, level, lang):
        index = self.index
        h = [index.pos[i] for i in history if i in index.pos][-20:]
        if h:
            p = normalize(np.asarray(index.X[h].mean(0)))
            score = np.asarray(index.X @ p.T).ravel()
        elif sem is not None:
            score = sem
        else:
            score = np.log1p(pop)
        score = zscore(score) + 1e-3 * pop + bonus
        ranked = [int(j) for j in valid[np.argsort(-score[valid], kind="stable")[:max(3 * k, 20)]]]
        top = language_quota(ranked[:k], ranked, index, lang, themes, k)
        return [dict(item_id=index.ids[j], reasons=self._reasons(j, history, themes, level, lang, bool(h) or sem is not None),
                     scores=dict(final=round(float(score[j]), 3))) for j in top]

    def _reasons(self, j, history, themes, level, lang, has_profile, formats=()) -> list[str]:
        """Explications lisibles (XAI) : titres des ressources, jamais d'indices internes."""
        index = self.index
        reasons = []
        hist_pos = [index.pos[i] for i in history if i in index.pos]
        if hist_pos:
            nearest = max(hist_pos, key=lambda h: index.sim[j, h])
            reasons.append(f"Proche de « {index.title[nearest]} » que vous avez consulté")
        if index.theme[j] in themes:
            reasons.append(f"Thème choisi : {index.theme[j]}")
        if lang and index.lang[j] == lang:
            reasons.append(f"Dans votre langue préférée ({lang.upper()})")
        if level in LEVEL_RANK and index.level[j] == LEVEL_RANK[level]:
            reasons.append(f"Niveau adapté ({level})")
        if formats and index.fmt[j] in formats:
            reasons.append(f"Format que vous préférez ({index.fmt[j]})")
        if not has_profile:
            reasons.append("Populaire auprès des étudiants")
        return reasons or ["Ressource du catalogue SIE"]


def diversify(ranked: list[int], index: SemanticIndex, k: int) -> list[int]:
    """Garde l'ordre de la MMR mais saute une ressource si son établissement ou son format est déjà
    trop présent ; complète ensuite avec les ressources sautées si la liste est trop courte."""
    chosen, skipped = [], []
    inst, fmt = {}, {}
    for j in ranked:
        i_key, f_key = index.institution[j], index.fmt[j]
        if (i_key and inst.get(i_key, 0) >= MAX_SAME_INSTITUTION) or fmt.get(f_key, 0) >= MAX_SAME_FORMAT:
            skipped.append(j)
            continue
        chosen.append(j)
        inst[i_key] = inst.get(i_key, 0) + 1
        fmt[f_key] = fmt.get(f_key, 0) + 1
        if len(chosen) == k:
            return chosen
    return (chosen + skipped)[:k]


ENGINE = Engine()
