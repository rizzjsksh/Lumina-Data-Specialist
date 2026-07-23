"""Password hashing helpers backed by ``passlib[bcrypt]``.

Kept tiny on purpose: only ``hash_password`` and ``verify_password``.

Uses bcrypt_sha256 which pre-hashes with SHA256 to bypass bcrypt's 72-byte limit.
"""

from __future__ import annotations

from passlib.context import CryptContext

_pwd_context = CryptContext(schemes=["bcrypt_sha256"], deprecated="auto")


def hash_password(plain: str) -> str:
    """Return a bcrypt_sha256 hash of ``plain``.
    
    Uses SHA256 pre-hashing to handle passwords of any length.
    """
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Return True when ``plain`` matches ``hashed``."""
    return _pwd_context.verify(plain, hashed)
