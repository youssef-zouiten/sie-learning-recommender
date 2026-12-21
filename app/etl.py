"""Pipeline ETL + ré-entraînement + validation + publication (une provenance à la fois).

  1. Verrou         un seul entraînement à la fois (table locks), même avec plusieurs threads
  2. Extract        événements et étudiants d'UNE provenance (real ou simulation, jamais mélangées)
  3. Qualité        ressources inconnues, notes hors bornes, doublons, horodatages futurs, absence
                    de consentement : les lignes invalides sont écartées et comptées
  4. Load           instantané pseudonymisé (HMAC du pseudonyme), compressé, versionné (dataset_versions)
  5. Train          SASRec compact sur les séquences d'interactions positives
  6. Validate       leave-last-out : le dernier item positif de chaque étudiant est caché ;
                    on compare la cascade avec SASRec, le sémantique seul et la popularité
  7. Publish        seulement si la cascade avec SASRec a une nDCG@10 au moins égale au sémantique seul,
                    un HR@10 d'au moins 90 % du sémantique seul, bat la popularité, et que la perte a
                    réellement baissé (pas de modèle aléatoire)
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import logging
import math
import os
import random
import socket
import time

import numpy as np
import pandas as pd
from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from . import catalog, config, feedback_rules, registry
from .db import dataset_versions, engine, etl_runs, events, locks, users
from .security import pseudo_key, pseudonym

log = logging.getLogger("sie.etl")

MIN_POSITIVES = 60        # interactions positives minimales pour entraîner
MIN_SEQUENCES = 8         # étudiants avec au moins 2 interactions positives
MIN_EVAL_USERS = 10       # étudiants avec au moins 4 positives (validation + test leave-last-out)
EPOCHS = int(os.environ.get("SASREC_EPOCHS", "60"))
LR = float(os.environ.get("SASREC_LR", "0.003"))
LOCK_TTL_S = 3600
BETA_GRID = (0.2, 0.35, 0.5, 0.7)
EVENT_TYPES = {"exposure", "click", "dwell", "rating", "complete", "quiz"}


# ------------------------------------------------------------------ verrou
def acquire_lock(name="etl") -> bool:
    owner = f"{socket.gethostname()}:{os.getpid()}"
    with engine.begin() as c:
        c.execute(delete(locks).where(locks.c.name == name, locks.c.acquired_at < time.time() - LOCK_TTL_S))
    try:
        with engine.begin() as c:
            c.execute(insert(locks).values(name=name, acquired_at=time.time(), owner=owner))
        return True
    except IntegrityError:
        return False


def release_lock(name="etl"):
    with engine.begin() as c:
        c.execute(delete(locks).where(locks.c.name == name))


# ------------------------------------------------------------------ extract + qualité
def extract(source: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Événements des SEULS étudiants consentants (problème 3) : les traces d'un étudiant qui a retiré
    son consentement ne sont plus lues, donc n'entrent ni dans les instantanés ni dans le Feature Store."""
    consenting = select(users.c.user_id).where(users.c.source == source, users.c.consent_at.is_not(None))
    with engine.connect() as c:
        ev = pd.read_sql(select(events).where(events.c.source == source, events.c.user_id.in_(consenting)), c)
        us = pd.read_sql(select(users.c.user_id, users.c.consent_at, users.c.cohort)
                         .where(users.c.source == source, users.c.consent_at.is_not(None)), c)
    return ev, us


def quality_check(ev: pd.DataFrame, us: pd.DataFrame, known_items: set) -> tuple[pd.DataFrame, dict]:
    """Écarte les lignes invalides et renvoie un rapport chiffré."""
    report = {"rows_in": int(len(ev))}
    checks = {
        "type_inconnu": ~ev.type.isin(EVENT_TYPES),
        "ressource_inconnue": ~ev.item_id.isin(known_items),
        "note_hors_bornes": (ev.type == "rating") & ~ev.value.between(1, 5),
        "quiz_hors_bornes": (ev.type == "quiz") & ~ev.value.between(0, 1),
        "horodatage_futur": ev.ts > time.time() + 300,
        "etudiant_inconnu_ou_sans_consentement": ~ev.user_id.isin(us[us.consent_at.notna()].user_id),
    }
    bad = pd.Series(False, index=ev.index)
    for name, mask in checks.items():
        report[name] = int(mask.sum())
        bad |= mask
    clean = ev[~bad]
    dup = clean.duplicated(["user_id", "item_id", "type", "ts"])
    report["doublons"] = int(dup.sum())
    clean = clean[~dup]
    report["rows_out"] = int(len(clean))
    return clean, report


# ------------------------------------------------------------------ load (instantané versionné)
def snapshot(ev: pd.DataFrame, source: str, quality: dict) -> str:
    key = pseudo_key()
    snap = ev.drop(columns=["id"], errors="ignore").copy()
    snap["user_id"] = [pseudonym(u, key) for u in snap.user_id]          # aucun pseudonyme direct
    raw = snap.sort_values(["ts", "user_id", "item_id"]).to_csv(index=False).encode()
    sha = hashlib.sha256(raw).hexdigest()
    version = f"ds-{source}-{time.strftime('%Y%m%d-%H%M%S')}-{sha[:6]}"
    with engine.begin() as c:
        c.execute(insert(dataset_versions).values(
            version=version, created_at=time.time(), source=source, kind="events", n_rows=len(snap),
            n_users=int(snap.user_id.nunique()), sha256=sha, quality=json.dumps(quality),
            blob=gzip.compress(raw)))
    if config.WAREHOUSE_LOCAL_COPY:                                      # désactivée par défaut (V3)
        os.makedirs(config.WAREHOUSE_DIR, exist_ok=True)
        with open(os.path.join(config.WAREHOUSE_DIR, f"{version}.csv.gz"), "wb") as f:
            f.write(gzip.compress(raw))
    return version


def feature_snapshot(ev: pd.DataFrame, source: str, catalog_version: str) -> dict:
    """Feature Store versionné : profils étudiants (préférences + 20 dernières ressources appréciées +
    compteurs) et descripteurs des ressources. Pseudonymisé, stocké dans dataset_versions."""
    key = pseudo_key()
    with engine.connect() as c:                       # profils des seuls étudiants consentants
        prof = pd.read_sql(select(users.c.user_id, users.c.cohort, users.c.level, users.c.lang_pref, users.c.themes)
                           .where(users.c.source == source, users.c.consent_at.is_not(None)), c)
    seqs = {u: ";".join(s[-20:]) for u, s in sequences_by_user(ev).items()}
    counts = ev[ev.type != "exposure"].groupby(["user_id", "type"]).size().unstack(fill_value=0)
    feats = prof.set_index("user_id").join(counts)
    feats[counts.columns] = feats[counts.columns].fillna(0).astype(int)
    feats["recent_items"] = [seqs.get(u, "") for u in feats.index]
    feats.index = [pseudonym(u, key) for u in feats.index]
    raw = feats.rename_axis("user").reset_index().to_csv(index=False).encode()
    sha = hashlib.sha256(raw).hexdigest()
    version = f"fs-{source}-{time.strftime('%Y%m%d-%H%M%S')}-{sha[:6]}"
    out = {"user_features": version}
    with engine.begin() as c:
        c.execute(insert(dataset_versions).values(
            version=version, created_at=time.time(), source=source, kind="features", n_rows=len(feats),
            n_users=len(feats), sha256=sha, quality=json.dumps({"catalog_version": catalog_version}),
            blob=gzip.compress(raw)))
        cat_version = f"cat-{catalog_version}"
        if not c.execute(select(dataset_versions.c.version).where(dataset_versions.c.version == cat_version)).first():
            items_df = pd.DataFrame(catalog.active_items()).drop(columns=["quiz"], errors="ignore")
            raw_cat = items_df.to_csv(index=False).encode()
            c.execute(insert(dataset_versions).values(
                version=cat_version, created_at=time.time(), source="catalog", kind="catalog", n_rows=len(items_df),
                n_users=0, sha256=hashlib.sha256(raw_cat).hexdigest(), quality="{}", blob=gzip.compress(raw_cat)))
    out["item_features"] = cat_version
    return out


def purge_user_from_snapshots(user_id: str) -> int:
    """Droit à l'effacement / retrait du consentement : retire un étudiant de tous les instantanés
    stockés en base ET des éventuelles copies locales (warehouse/*.csv.gz)."""
    p = pseudonym(user_id, pseudo_key())
    changed = _purge_local_copies(p)
    with engine.begin() as c:
        rows = c.execute(select(dataset_versions.c.version, dataset_versions.c.blob, dataset_versions.c.kind)
                         .where(dataset_versions.c.kind.in_(["events", "features"]))).all()
        for version, blob, kind in rows:
            if not blob or not gzip.decompress(blob).strip():
                continue
            col = "user_id" if kind == "events" else "user"
            df = pd.read_csv(io.BytesIO(gzip.decompress(blob)))
            if col in df and (df[col] == p).any():
                df = df[df[col] != p]
                raw = df.to_csv(index=False).encode()
                c.execute(update(dataset_versions).where(dataset_versions.c.version == version).values(
                    blob=gzip.compress(raw), sha256=hashlib.sha256(raw).hexdigest(), n_rows=len(df),
                    n_users=int(df[col].nunique())))
                changed += 1
    return changed


def _purge_local_copies(pseudo: str) -> int:
    folder = config.WAREHOUSE_DIR
    if not os.path.isdir(folder):
        return 0
    changed = 0
    for name in os.listdir(folder):
        if not name.endswith(".csv.gz"):
            continue
        path = os.path.join(folder, name)
        df = pd.read_csv(path)
        col = "user_id" if "user_id" in df else "user"
        if col in df and (df[col] == pseudo).any():
            df[df[col] != pseudo].to_csv(path, index=False, compression="gzip")
            changed += 1
    return changed


# ------------------------------------------------------------------ transform
SEQ_COLUMNS = ("ts", "user_id", "item_id", "type", "value")


def sequences_by_user(ev: pd.DataFrame) -> dict[str, list[str]]:
    """{étudiant: ressources appréciées dans l'ordre}, selon les règles de feedback_rules
    (dernière note, clic / complétion / note >= 4). Robuste aux tables vides ou incomplètes."""
    if ev is None or len(ev) == 0 or any(c not in ev.columns for c in SEQ_COLUMNS):
        return {}
    useful = ev[ev.type.isin(["click", "complete", "rating"])]
    out = {}
    for user_id, g in useful.sort_values("ts", kind="stable").groupby("user_id"):
        seq = feedback_rules.positive_sequence(g[list(SEQ_COLUMNS)].to_dict("records"))
        if seq:
            out[user_id] = seq
    return out


def positive_sequences(ev: pd.DataFrame) -> list[list[str]]:
    """Séquences d'au moins 2 ressources appréciées (entrée de SASRec). Problème 1 corrigé :
    une table vide, sans interaction positive ou réduite aux expositions renvoie [] au lieu de
    lever KeyError('ts') (l'ancien filtre par liste vide sélectionnait zéro COLONNE)."""
    return [s for s in sequences_by_user(ev).values() if len(s) >= 2]


def data_status(ev: pd.DataFrame, seqs: list[list[str]]) -> dict:
    """Explique, en clair, pourquoi un entraînement est possible ou non (affiché dans l'admin)."""
    n = 0 if ev is None else len(ev)
    types = ev.type.value_counts().to_dict() if n and "type" in ev else {}
    n_pos = sum(len(s) for s in seqs)
    eval_users = sum(1 for s in seqs if len(s) >= 4)
    if n == 0:
        message = "aucun événement exploitable (aucune collecte, ou aucun étudiant consentant)"
    elif set(types) <= {"exposure"}:
        message = "uniquement des expositions : aucune interaction de l'étudiant (clic, note, complétion)"
    elif n_pos == 0:
        message = "aucune interaction positive (les notes <= 2 et les expositions ne comptent pas)"
    elif n_pos < MIN_POSITIVES or len(seqs) < MIN_SEQUENCES:
        message = "données insuffisantes pour entraîner SASRec"
    elif eval_users < MIN_EVAL_USERS:
        message = "pas assez d'étudiants évaluables pour la validation temporelle"
    else:
        message = "seuils atteints : entraînement possible"
    return dict(events=int(n), by_type={k: int(v) for k, v in types.items()}, positives=int(n_pos),
                sequences=len(seqs), eval_users=int(eval_users), message=message,
                thresholds=dict(min_positives=MIN_POSITIVES, min_sequences=MIN_SEQUENCES,
                                min_eval_users=MIN_EVAL_USERS))


# ------------------------------------------------------------------ train
def train_sasrec(train_seqs: list[list[int]], vocab_size: int, epochs: int = EPOCHS, seed: int = 0):
    import torch
    import torch.nn.functional as F
    from .seqmodel import DEFAULT_ARCH, SeqRec
    torch.manual_seed(seed)
    rng = random.Random(seed)
    net = SeqRec(vocab_size, **DEFAULT_ARCH)
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    curve = []
    data = [s for s in train_seqs if len(s) >= 2]
    for _ in range(epochs):
        net.train()
        rng.shuffle(data)
        total, n = 0.0, 0
        for b in range(0, len(data), 32):
            batch = data[b:b + 32]
            inp = torch.tensor([net.pad(s[:-1]) for s in batch])
            tgt = torch.tensor([net.pad(s[1:]) for s in batch])
            logits = net(inp) @ net.item_emb.weight.T
            loss = F.cross_entropy(logits.reshape(-1, vocab_size), tgt.reshape(-1), ignore_index=0)
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += loss.item() * len(batch)
            n += len(batch)
        curve.append(round(total / max(n, 1), 4))
    net.eval()
    return net, curve


# ------------------------------------------------------------------ validate
def _rank_metrics(scores: np.ndarray, target: int, k: int = 10) -> tuple[float, float]:
    order = np.argsort(-scores, kind="stable")
    rank = int(np.where(order == target)[0][0]) + 1 if target in order else 10 ** 6
    hit = rank <= k
    return float(hit), (1 / math.log2(rank + 1)) if hit else 0.0


def evaluate_gate(index, model, cases, pop: np.ndarray) -> dict:
    """Leave-last-out : pour chaque étudiant, rang du dernier item positif caché (historique exclu)."""
    from .recommender import cascade_scores
    res = {name: {"HR@10": [], "nDCG@10": []} for name in ("cascade_sasrec", "semantic_only", "popularity")}
    no_bonus = np.zeros(len(index.ids))
    for history, target in cases:
        valid = np.array([j for j, i in enumerate(index.ids) if i not in set(history)], dtype=int)
        t = index.pos[target]
        prof = index.profile(history)
        sem = index.E @ prof if prof is not None else None
        seq = model.scores(history, index)
        for name, s in (("cascade_sasrec", seq), ("semantic_only", None)):
            cand, final, _ = cascade_scores(index, valid, sem, s, model.beta, pop, no_bonus)
            full = np.full(len(index.ids), -np.inf)
            full[cand] = final
            hr, nd = _rank_metrics(full, t)
            res[name]["HR@10"].append(hr)
            res[name]["nDCG@10"].append(nd)
        full = np.full(len(index.ids), -np.inf)
        full[valid] = pop[valid]
        hr, nd = _rank_metrics(full, t)
        res["popularity"]["HR@10"].append(hr)
        res["popularity"]["nDCG@10"].append(nd)
    return {name: {m: round(float(np.mean(v)), 4) if v else None for m, v in d.items()} for name, d in res.items()}


def decide(metrics: dict, curve: list[float], n_eval: int) -> tuple[bool, list[str]]:
    reasons = []
    if n_eval < MIN_EVAL_USERS:
        reasons.append(f"{n_eval} étudiants évaluables < {MIN_EVAL_USERS}")
    if not curve or curve[-1] > 0.9 * curve[0]:
        reasons.append("la perte n'a pas baissé d'au moins 10 % : modèle non appris")
    cas, sem, pop = metrics["cascade_sasrec"], metrics["semantic_only"], metrics["popularity"]
    if n_eval and cas["nDCG@10"] < sem["nDCG@10"]:
        reasons.append(f"nDCG@10 cascade {cas['nDCG@10']} < sémantique seul {sem['nDCG@10']}")
    if n_eval and cas["HR@10"] < 0.9 * sem["HR@10"]:
        reasons.append(f"HR@10 cascade {cas['HR@10']} < 90 % du sémantique seul {sem['HR@10']}")
    if n_eval and cas["HR@10"] < pop["HR@10"]:
        reasons.append(f"HR@10 cascade {cas['HR@10']} < popularité {pop['HR@10']}")
    return not reasons, reasons


# ------------------------------------------------------------------ orchestration
def run_etl(source: str, engine_obj, reload_fn, trigger: str = "manual") -> dict:
    if source not in config.TRAINABLE_SOURCES:
        raise ValueError(f"provenance non entraînable : {source}")
    if not acquire_lock():
        return dict(status="skipped", reason="un autre entraînement est déjà en cours")
    started = time.time()
    with engine.begin() as c:
        run_id = c.execute(insert(etl_runs).values(started=started, status="running", source=source,
                                                   trigger=trigger)).inserted_primary_key[0]
    details: dict = {"source": source}
    status, model_version, dataset_version = "success", engine_obj.version(source), None
    try:
        details.update(_run_steps(source, engine_obj, reload_fn))
        dataset_version = details.get("dataset_version")
        model_version = engine_obj.version(source)
    except Exception as e:  # noqa: BLE001 — l'erreur est journalisée, le service continue
        log.exception("ETL %s en échec", source)
        status, details["error"] = "failed", repr(e)
    finally:
        release_lock()
    with engine.begin() as c:
        c.execute(update(etl_runs).where(etl_runs.c.id == run_id).values(
            finished=time.time(), status=status, n_events=details.get("quality", {}).get("rows_in"),
            model_version=model_version, dataset_version=dataset_version,
            details=json.dumps(details, ensure_ascii=False, default=str)))
    log.info("ETL %s : %s en %.1f s", source, status, time.time() - started)
    return dict(status=status, duration_s=round(time.time() - started, 2), **details)


def _run_steps(source, engine_obj, reload_fn) -> dict:
    out = {}
    ev, us = extract(source)
    index = engine_obj.index
    clean, quality = quality_check(ev, us, set(index.ids))
    out["quality"] = quality
    out["dataset_version"] = snapshot(clean, source, quality)
    out["feature_store"] = feature_snapshot(clean, source, engine_obj.catalog_version)
    seqs = positive_sequences(clean)
    n_pos = sum(len(s) for s in seqs)
    out.update(positives=n_pos, sequences=len(seqs), data_status=data_status(clean, seqs))
    if n_pos < MIN_POSITIVES or len(seqs) < MIN_SEQUENCES:
        out["retrain"] = (f"ignoré : {out['data_status']['message']} — {n_pos} interactions positives et "
                          f"{len(seqs)} séquences (minimum {MIN_POSITIVES} et {MIN_SEQUENCES})")
        return out

    vocab = {item_id: j + 1 for j, item_id in enumerate(index.ids)}     # 0 = PAD
    train, val_cases, test_cases = temporal_split(seqs)
    net, curve = train_sasrec([[vocab[i] for i in s] for s in train], len(vocab) + 1)
    from .recommender import SeqModel
    from .seqmodel import DEFAULT_ARCH
    trained = sorted({i for s in train for i in s})        # items réellement vus à l'entraînement
    candidate = SeqModel(net=net, vocab=vocab, version="candidate", source=source, trained_items=set(trained))
    train_pop = pd.Series([i for s in train for i in s]).value_counts()
    pop = np.array([train_pop.get(i, 0) for i in index.ids], float)     # sans les cibles cachées
    # beta choisi sur la validation (avant-dernier item), jamais sur le test (dernier item)
    beta_scores = {}
    for beta in BETA_GRID:
        candidate.beta = beta
        beta_scores[beta] = evaluate_gate(index, candidate, val_cases, pop)["cascade_sasrec"]["nDCG@10"] or 0
    candidate.beta = max(beta_scores, key=beta_scores.get)
    metrics = evaluate_gate(index, candidate, test_cases, pop)
    ok, reasons = decide(metrics, curve, len(test_cases))
    version = f"sasrec-{source[:3]}-{time.strftime('%Y%m%d-%H%M%S')}"
    metrics.update(beta=candidate.beta, beta_validation=beta_scores, eval_users=len(test_cases),
                   trained_items=trained, positives=n_pos, sequences=len(seqs),
                   train_sequences=len(train), loss_curve=curve, epochs=EPOCHS, lr=LR,
                   gate="leave-last-out : beta choisi sur l'avant-dernier item, décision sur le dernier")
    blob = registry.serialize(net, vocab, DEFAULT_ARCH)
    registry.register(version, source, "published" if ok else "rejected", blob, vocab, DEFAULT_ARCH, metrics,
                      out["dataset_version"], engine_obj.catalog_version,
                      notes="; ".join(reasons) if reasons else "validation réussie")
    out.update(model_version=version, published=ok, rejected_because=reasons, validation=metrics)
    if ok:
        reload_fn()
    return out


def temporal_split(seqs: list[list[str]]):
    """Découpage temporel par étudiant (aucune fuite : le modèle ne voit jamais les cibles évaluées).
    Séquence de 4 items ou plus : entraînement = s[:-2], validation = s[-2], test = s[-1].
    Séquences plus courtes : entraînement uniquement."""
    train, val, test = [], [], []
    for s in seqs:
        if len(s) >= 4:
            train.append(s[:-2])
            val.append((s[:-2], s[-2]))
            test.append((s[:-1], s[-1]))
        else:
            train.append(s)
    return train, val, test


def due_sources(now: float | None = None) -> list[str]:
    """Provenances dont le dernier ETL date de plus de ETL_EVERY_S (lu en base : survit aux redémarrages)."""
    now = now or time.time()
    due = []
    with engine.connect() as c:
        for source in config.TRAINABLE_SOURCES:
            n = c.execute(select(events.c.id).where(events.c.source == source).limit(1)).first()
            if n is None:
                continue
            last = c.execute(select(etl_runs.c.started).where(etl_runs.c.source == source)
                             .order_by(etl_runs.c.started.desc())).scalar()
            if last is None or now - last >= config.ETL_EVERY_S:
                due.append(source)
    return due


def scheduler_loop(engine_obj, reload_fn, period_s: int = 60):
    """Vérifie chaque minute si un ETL est dû. L'échéance est calculée depuis la base, donc un
    redémarrage (mise en veille Render) ne repousse plus indéfiniment l'entraînement."""
    while True:
        time.sleep(period_s)
        try:
            for source in due_sources():
                run_etl(source, engine_obj, reload_fn, trigger="schedule")
        except Exception:  # noqa: BLE001
            log.exception("planificateur ETL")
