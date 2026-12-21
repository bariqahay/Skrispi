"""Explicit RSA-KEM research profile matching the Java implementation.

The production entry point always samples z with the OS-backed secrets module.
The underscored representative entry point exists only for deterministic tests.
"""

import secrets
from dataclasses import dataclass

from .integer_encoding import i2osp, os2ip
from .key_derivation import derive_rsa_kem_shared_secret, derive_subkeys, DerivedKeys
from .rsa_keygen import RSA_BITS, PUBLIC_EXPONENT, RSAPublicKey, RSAPrivateKey, validate_key_pair
from .rsa_operations import rsa_public, rsa_private

RSA_OCTETS = RSA_BITS // 8
SHARED_SECRET_OCTETS = 32
MAX_SAMPLING_ATTEMPTS = 128


@dataclass(frozen=True, slots=True, repr=False)
class KemResult:
    encapsulated_key: bytes
    shared_secret: bytes


def _validate_public_key(key: RSAPublicKey) -> None:
    if (not isinstance(key, RSAPublicKey) or type(key.n) is not int
            or type(key.e) is not int or key.n <= 0 or key.n.bit_length() != RSA_BITS
            or key.n % 2 == 0 or key.e != PUBLIC_EXPONENT):
        raise ValueError("RSA-2048 public key with exponent 65537 required")


def _validate_private_key(key: RSAPrivateKey) -> None:
    if (not isinstance(key, RSAPrivateKey) or type(key.n) is not int
            or key.n % 2 == 0 or not validate_key_pair(RSAPublicKey(key.n, key.e), key)):
        raise ValueError("invalid RSA CRT private key")


def sample_z_below_modulus(n: int) -> int:
    """Uniform rejection sampling over the Java profile's 0 <= z < n."""
    if type(n) is not int or n <= 0:
        raise ValueError("positive integer modulus required")
    for _ in range(MAX_SAMPLING_ATTEMPTS):
        candidate = secrets.randbits(n.bit_length())
        if candidate < n:
            return candidate
    raise RuntimeError("RSA-KEM sampling retry limit reached")


def _encapsulate_representative_for_test(key: RSAPublicKey, z: int) -> KemResult:
    """Deterministic fixture seam; never called by an external production API."""
    _validate_public_key(key)
    if type(z) is not int or not 0 <= z < key.n:
        raise ValueError("RSA-KEM representative outside [0,n)")
    c = rsa_public(z, key)                      # c = z^e mod n (manual exponentiation)
    encapsulated_key = i2osp(c, RSA_OCTETS)    # fixed-width, unsigned big-endian C
    encoded_z = i2osp(z, RSA_OCTETS)
    shared_secret = derive_rsa_kem_shared_secret(encoded_z)  # manual KDF2-SHA256
    return KemResult(encapsulated_key, shared_secret)


def encapsulate(key: RSAPublicKey) -> KemResult:
    """Random RSA-KEM encapsulation; no caller-supplied z or deterministic mode."""
    _validate_public_key(key)
    return _encapsulate_representative_for_test(key, sample_z_below_modulus(key.n))


def decapsulate(key: RSAPrivateKey, encapsulated_key: bytes) -> bytes:
    """Validate C, use blinded CRT, verify z^e=c, then run internal KDF2."""
    _validate_private_key(key)
    if not isinstance(encapsulated_key, bytes) or len(encapsulated_key) != RSA_OCTETS:
        raise ValueError("RSA-KEM encapsulated key must be exactly 256 bytes")
    c = os2ip(encapsulated_key)
    if c >= key.n:
        raise ValueError("RSA-KEM encapsulated key outside [0,n)")
    z = rsa_private(c, key)  # Stage 2: random blinding, CRT, pre/post-unblinding checks
    if rsa_public(z, RSAPublicKey(key.n, key.e)) != c:
        raise ValueError("RSA-KEM private operation verification failed")
    return derive_rsa_kem_shared_secret(i2osp(z, RSA_OCTETS))


def derive_session_subkeys(result: KemResult) -> DerivedKeys:
    """Application KDF2 with separate AES/HMAC labels; distinct from internal KDF."""
    if not isinstance(result, KemResult):
        raise TypeError("KemResult required")
    return derive_subkeys(result.shared_secret, result.encapsulated_key)
