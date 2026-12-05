"""Helpers de seguridad para la aplicación del laboratorio endurecido."""
from __future__ import annotations

import hashlib
import hmac
import secrets

# Parámetros scrypt recomendados por OWASP para un compromiso razonable entre
# seguridad y rendimiento: N=2^15, r=8, p=3.
_SCRYPT_N = 1 << 15
_SCRYPT_R = 8
_SCRYPT_P = 3
_SCRYPT_DKLEN = 64
_SCRYPT_MAXMEM = 128 * 1024 * 1024


def hash_password(password: str) -> str:
    """Devuelve un hash scrypt con sal aleatoria única por contraseña."""
    if not isinstance(password, str) or not password:
        raise ValueError("La contraseña no puede estar vacía")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
        maxmem=_SCRYPT_MAXMEM,
    )
    return (
        f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}$"
        f"{salt.hex()}${digest.hex()}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifica exclusivamente hashes scrypt con los parámetros esperados."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    try:
        algorithm, n_text, r_text, p_text, salt_hex, digest_hex = stored_hash.split("$")
        if algorithm != "scrypt":
            return False
        n, r, p = int(n_text), int(r_text), int(p_text)
        if (n, r, p) != (_SCRYPT_N, _SCRYPT_R, _SCRYPT_P):
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        if len(salt) != 16 or len(expected) != _SCRYPT_DKLEN:
            return False
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=_SCRYPT_DKLEN,
            maxmem=_SCRYPT_MAXMEM,
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError):
        return False
