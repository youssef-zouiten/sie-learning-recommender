"""Sécurité : mots de passe, sessions, jeton administrateur, limitation de débit, pseudonymisation.

- Mot de passe : PBKDF2-HMAC-SHA256 (bibliothèque standard), sel aléatoire, 200 000 itérations.
- Session : jeton aléatoire envoyé dans l'en-tête « Authorization: Bearer … » ; la base ne garde que
  son hachage SHA-256, donc une fuite de la base ne permet pas d'usurper une session.
- Administrateur : en-tête « X-Admin-Token » comparé en temps constant à la variable ADMIN_TOKEN.
  Jamais dans l'URL (elle finit dans les journaux et l'historique du navigateur).
- Pseudonymisation des instantanés : HMAC-SHA256 avec une clé secrète stockée en base.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request
from sqlalchemy import delete, insert, select

from . import config
from .db import engine, sessions, settings, users

PBKDF2_ITER = 200_000


# ------------------------------------------------------------------ mots de passe
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITER)
    return f"pbkdf2${PBKDF2_ITER}${salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    try:
        _, iterations, salt, digest = stored.split("$")
    except ValueError:
        return False
    test = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
    return hmac.compare_digest(test.hex(), digest)


# ------------------------------------------------------------------ sessions
def _sha(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def open_session(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    now = time.time()
    with engine.begin() as c:
        c.execute(delete(sessions).where(sessions.c.expires_at < now))          # ménage
        c.execute(insert(sessions).values(token_hash=_sha(token), user_id=user_id, created_at=now,
                                          expires_at=now + config.SESSION_DAYS * 86400))
    return token


def close_session(token: str):
    with engine.begin() as c:
        c.execute(delete(sessions).where(sessions.c.token_hash == _sha(token)))


def _bearer(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Connexion requise")
    return authorization[7:].strip()


def find_session(token: str, conn):
    """V3.3 : session et compte lus en une seule requête (un aller-retour vers la base au lieu de deux)."""
    return conn.execute(select(sessions.c.expires_at.label("_expires_at"), users)
                        .select_from(sessions.outerjoin(users, users.c.user_id == sessions.c.user_id))
                        .where(sessions.c.token_hash == _sha(token))).mappings().first()


def current_user(authorization: str | None = Header(None)) -> dict:
    """Dépendance FastAPI : renvoie l'étudiant connecté, ou 401."""
    token = _bearer(authorization)
    with engine.connect() as c:
        row = find_session(token, c)
    if not row or row["_expires_at"] < time.time():
        raise HTTPException(401, "Session expirée, reconnectez-vous")
    if row["user_id"] is None:
        raise HTTPException(401, "Compte introuvable")
    return {k: v for k, v in row.items() if k != "_expires_at"}


def consenting_user(authorization: str | None = Header(None)) -> dict:
    """Comme current_user, mais refuse (403) tant que le consentement n'est pas donné."""
    user = current_user(authorization)
    if not user["consent_at"]:
        raise HTTPException(403, "Consentement requis avant toute collecte")
    return user


def same_user(user: dict, user_id: str):
    """Un étudiant ne peut lire ou modifier que ses propres données."""
    if user["user_id"] != user_id:
        raise HTTPException(403, "Accès refusé aux données d'un autre utilisateur")


# ------------------------------------------------------------------ administrateur
def require_admin(x_admin_token: str | None = Header(None)):
    if not config.ADMIN_TOKEN:
        raise HTTPException(503, "Espace admin désactivé : définir la variable ADMIN_TOKEN")
    if not x_admin_token or not hmac.compare_digest(x_admin_token, config.ADMIN_TOKEN):
        raise HTTPException(401, "Jeton administrateur invalide")
    return True


# ------------------------------------------------------------------ limitation de débit
class RateLimiter:
    """Fenêtre glissante d'une minute par (adresse IP, catégorie). En mémoire : suffisant pour une
    seule instance Render ; à remplacer par Redis si l'on passe à plusieurs instances."""

    def __init__(self):
        self.hits: dict[tuple, deque] = defaultdict(deque)

    def allow(self, key: tuple, limit: int) -> bool:
        now = time.monotonic()
        q = self.hits[key]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


LIMITER = RateLimiter()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")        # Render est derrière un proxy
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "?"


def rate_limit_category(path: str) -> tuple[str, int]:
    if path.startswith("/api/auth/"):
        return "auth", config.AUTH_LIMIT_PER_MIN
    return "api", config.RATE_LIMIT_PER_MIN


# ------------------------------------------------------------------ pseudonymisation
def pseudo_key() -> bytes:
    """Clé HMAC propre à l'installation, créée une fois et conservée en base."""
    with engine.begin() as c:
        value = c.execute(select(settings.c.value).where(settings.c.key == "pseudo_key")).scalar()
        if value is None:
            value = secrets.token_hex(32)
            c.execute(insert(settings).values(key="pseudo_key", value=value))
    return bytes.fromhex(value)


def pseudonym(user_id: str, key: bytes) -> str:
    return hmac.new(key, user_id.encode(), hashlib.sha256).hexdigest()[:16]
