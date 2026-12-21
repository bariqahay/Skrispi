"""Manual RSA public and blinded CRT private primitive, without RSA-KEM."""

import secrets

from .arithmetic import _integer, gcd, mod_inverse, mod_pow
from .rsa_keygen import RSAPrivateKey, RSAPublicKey, validate_key_pair


def _check_representative(value: int, n: int) -> int:
    value = _integer(value, "representative")
    if not 0 <= value < n:
        raise ValueError("RSA representative must satisfy 0 <= value < n")
    return value


def rsa_public(value: int, key: RSAPublicKey) -> int:
    if (not isinstance(key, RSAPublicKey) or type(key.n) is not int
            or type(key.e) is not int or key.e != 65537 or key.n.bit_length() != 2048):
        raise ValueError("invalid RSA public key")
    return mod_pow(_check_representative(value, key.n), key.e, key.n)


def rsa_private(value: int, key: RSAPrivateKey) -> int:
    """Blind c, CRT exponentiate, unblind, and verify m^e=c (mod n)."""
    if not isinstance(key, RSAPrivateKey) or not validate_key_pair(RSAPublicKey(key.n, key.e), key):
        raise ValueError("invalid RSA private key parameters")
    c = _check_representative(value, key.n)
    while True:
        r = 2 + secrets.randbelow(key.n - 2)
        if gcd(r, key.n) == 1:
            break
    blinded = (c * mod_pow(r, key.e, key.n)) % key.n
    # m_p = c'^dP mod p; m_q = c'^dQ mod q; h = (m_p-m_q)*qInv mod p.
    mp = mod_pow(blinded % key.p, key.dp, key.p)
    mq = mod_pow(blinded % key.q, key.dq, key.q)
    h = ((mp - mq) * key.qinv) % key.p
    blinded_result = mq + key.q * h
    if mod_pow(blinded_result, key.e, key.n) != blinded:
        raise ValueError("RSA CRT verification failed")
    result = (blinded_result * mod_inverse(r, key.n)) % key.n
    if mod_pow(result, key.e, key.n) != c:
        raise ValueError("RSA private operation verification failed")
    return result
