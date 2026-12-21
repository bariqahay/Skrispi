"""RSA-2048 key generation from manual prime and modular arithmetic."""

from dataclasses import dataclass

from .arithmetic import gcd, mod_inverse
from .primality import generate_prime

RSA_BITS = 2048
PUBLIC_EXPONENT = 65537


@dataclass(frozen=True, slots=True)
class RSAPublicKey:
    n: int
    e: int


@dataclass(frozen=True, slots=True, repr=False)
class RSAPrivateKey:
    n: int
    e: int
    d: int
    p: int
    q: int
    dp: int
    dq: int
    qinv: int


def validate_key_pair(public: RSAPublicKey, private: RSAPrivateKey) -> bool:
    """Structural and algebraic validation; prime testing is performed at creation."""
    if not isinstance(public, RSAPublicKey) or not isinstance(private, RSAPrivateKey):
        return False
    n, e, d, p, q = private.n, private.e, private.d, private.p, private.q
    if any(type(x) is not int for x in (n, e, d, p, q, private.dp, private.dq, private.qinv)):
        return False
    if p <= 2 or q <= 2 or p == q or n != p * q or public != RSAPublicKey(n, e):
        return False
    phi = (p - 1) * (q - 1)
    return (e == PUBLIC_EXPONENT and n.bit_length() == RSA_BITS
            and 1 < d < phi and gcd(e, phi) == 1
            and (e * d) % phi == 1
            and private.dp == d % (p - 1)
            and private.dq == d % (q - 1)
            and (q * private.qinv) % p == 1)


def generate_key_pair() -> tuple[RSAPublicKey, RSAPrivateKey]:
    """Generate exact-width n=pq, d=e^-1 mod phi(n), and CRT parameters."""
    while True:
        p = generate_prime(RSA_BITS // 2, PUBLIC_EXPONENT)
        q = generate_prime(RSA_BITS // 2, PUBLIC_EXPONENT)
        if p == q:
            continue
        n = p * q
        if n.bit_length() != RSA_BITS:
            continue
        phi = (p - 1) * (q - 1)
        if gcd(PUBLIC_EXPONENT, phi) != 1:
            continue
        d = mod_inverse(PUBLIC_EXPONENT, phi)
        public = RSAPublicKey(n, PUBLIC_EXPONENT)
        private = RSAPrivateKey(n, PUBLIC_EXPONENT, d, p, q,
                                d % (p - 1), d % (q - 1), mod_inverse(q, p))
        if not validate_key_pair(public, private):
            raise RuntimeError("generated RSA key pair failed validation")
        return public, private
