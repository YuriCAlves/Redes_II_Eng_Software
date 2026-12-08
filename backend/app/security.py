"""Hash de senha (Argon2id) e sessões no servidor."""
import hashlib
import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError

from . import config
from .db import get_db

_ph = PasswordHasher()

# Hash falso para igualar o tempo de resposta quando o usuário não existe
_DUMMY_HASH = _ph.hash("dummy-password-not-used")


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return _ph.verify(password_hash or _DUMMY_HASH, password) and bool(password_hash)
    except (VerifyMismatchError, InvalidHashError):
        return False


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    with get_db() as db:
        db.execute("DELETE FROM sessions WHERE expires_at < ? OR last_seen < ?", (now, now - config.SESSION_IDLE))
        db.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at, last_seen) VALUES (?,?,?,?)",
            (_digest(token), user_id, now + config.SESSION_TTL, now),
        )
    return token


def get_user_by_token(token: str | None):
    """Sessão válida = dentro da expiração absoluta E com atividade nos últimos SESSION_IDLE s."""
    if not token:
        return None
    now = int(time.time())
    digest = _digest(token)
    with get_db() as db:
        row = db.execute(
            """SELECT u.id, u.username, u.role, s.last_seen
               FROM sessions s JOIN users u ON u.id = s.user_id
               WHERE s.token_hash = ? AND s.expires_at >= ? AND s.last_seen >= ? AND u.active = 1""",
            (digest, now, now - config.SESSION_IDLE),
        ).fetchone()
        if row is None:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (digest,))
            return None
        if now - row["last_seen"] >= 15:  # evita uma escrita por requisição
            db.execute("UPDATE sessions SET last_seen = ? WHERE token_hash = ?", (now, digest))
    return {"id": row["id"], "username": row["username"], "role": row["role"]}


# ---- limite de tentativas de login (em memória: um processo uvicorn) ----
_failures: dict[str, list[float]] = {}
_blocked_until: dict[str, float] = {}


def login_blocked(key: str) -> int:
    """Segundos restantes de bloqueio para usuário+IP (0 = liberado)."""
    left = _blocked_until.get(key, 0) - time.time()
    return int(left) + 1 if left > 0 else 0


def register_login_failure(key: str) -> bool:
    """Conta uma falha; devolve True se esta falha disparou o bloqueio."""
    now = time.time()
    recent = [t for t in _failures.get(key, []) if now - t < config.LOGIN_WINDOW] + [now]
    _failures[key] = recent
    if len(recent) >= config.LOGIN_MAX_FAILURES:
        _blocked_until[key] = now + config.LOGIN_BLOCK
        _failures.pop(key, None)
        return True
    return False


def clear_login_failures(key: str) -> None:
    _failures.pop(key, None)
    _blocked_until.pop(key, None)


def delete_session(token: str | None) -> None:
    if token:
        with get_db() as db:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (_digest(token),))
