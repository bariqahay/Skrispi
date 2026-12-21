"""Distinct RSA-KEM internal secret and application subkey KDF profiles."""

from dataclasses import dataclass

from .kdf2 import kdf2_sha256

SUBKEY_DOMAIN = b"LMS-SUBKEYS-v1"
AES_LABEL = b"AES-256-CTR"
HMAC_LABEL = b"HMAC-SHA256"


@dataclass(frozen=True, slots=True, repr=False)
class DerivedKeys:
    aes_key: bytes
    hmac_key: bytes


def derive_rsa_kem_shared_secret(encoded_z: bytes) -> bytes:
    """Internal KDF only: fixed-width Z -> 32-byte shared secret."""
    if not isinstance(encoded_z, bytes) or len(encoded_z) != 256:
        raise ValueError("RSA-KEM Z must be exactly 256 bytes")
    return kdf2_sha256(encoded_z, 32)


def _subkey_seed(shared_secret: bytes, encapsulation: bytes, label: bytes) -> bytes:
    # Match Java ByteBuffer.putInt: signed positive lengths in big-endian u32 form.
    return (SUBKEY_DOMAIN + len(label).to_bytes(4, "big") + label
            + len(shared_secret).to_bytes(4, "big") + shared_secret
            + len(encapsulation).to_bytes(4, "big") + encapsulation)


def derive_subkeys(shared_secret: bytes, encapsulation: bytes) -> DerivedKeys:
    """Two independently labeled KDF2 calls; neither key is the raw shared secret."""
    if not isinstance(shared_secret, bytes) or len(shared_secret) != 32:
        raise ValueError("shared secret must be exactly 32 bytes")
    if not isinstance(encapsulation, bytes) or len(encapsulation) != 256:
        raise ValueError("encapsulation must be exactly 256 bytes")
    aes = kdf2_sha256(_subkey_seed(shared_secret, encapsulation, AES_LABEL), 32)
    hmac = kdf2_sha256(_subkey_seed(shared_secret, encapsulation, HMAC_LABEL), 32)
    return DerivedKeys(aes, hmac)
