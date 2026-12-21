"""Manual Miller-Rabin and random odd prime candidate generation."""

import secrets

from .arithmetic import _integer, gcd, mod_pow

MILLER_RABIN_ROUNDS = 64
_SMALL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47)


def is_probable_prime(n: int, rounds: int = MILLER_RABIN_ROUNDS) -> bool:
    """Run independent uniform witnesses in [2,n-2] for odd n > 47."""
    n, rounds = _integer(n, "n"), _integer(rounds, "rounds")
    if rounds < 1:
        raise ValueError("rounds must be positive")
    if n < 2:
        return False
    for prime in _SMALL_PRIMES:
        if n == prime:
            return True
        if n % prime == 0:
            return False

    # n-1 = 2^s * d with odd d.
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        # randbelow uses rejection sampling; no reduction of random bytes mod n.
        witness = 2 + secrets.randbelow(n - 3)
        x = mod_pow(witness, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def generate_prime(bits: int, public_exponent: int = 65537) -> int:
    """Sample odd exact-width candidates until MR and gcd(e,p-1) pass."""
    bits = _integer(bits, "bits")
    public_exponent = _integer(public_exponent, "public_exponent")
    if bits < 16 or public_exponent <= 1 or public_exponent % 2 == 0:
        raise ValueError("invalid prime size or public exponent")
    while True:
        candidate = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if gcd(public_exponent, candidate - 1) == 1 and is_probable_prime(candidate):
            return candidate
