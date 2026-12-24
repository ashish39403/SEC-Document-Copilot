from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()
# Verify a hash even for unknown emails to reduce timing differences.
_dummy_hash = _hasher.hash("unused-account-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        valid = _hasher.verify(password_hash or _dummy_hash, password)
        return valid and password_hash is not None
    except (InvalidHashError, VerificationError):
        return False
