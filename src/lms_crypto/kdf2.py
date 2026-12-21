"""KDF2-SHA256 profile used by the Java Bouncy Castle KDF2BytesGenerator."""

from .sha256 import SHA256

_DIGEST_BYTES = 32
_MAX_OUTPUT_BYTES = 1024 * 1024  # Operational cap; application requests exactly 32.


def kdf2_sha256(seed: bytes, output_length: int, other_info: bytes = b"") -> bytes:
    """KDF2: H(seed || I2OSP(counter,4) || other_info), counter starts at 1."""
    if not isinstance(seed, bytes) or not isinstance(other_info, bytes):
        raise TypeError("seed and other_info must be bytes")
    if type(output_length) is not int:
        raise TypeError("output_length must be an integer")
    if not 0 <= output_length <= _MAX_OUTPUT_BYTES:
        raise ValueError("output_length outside supported bound")
    blocks = (output_length + _DIGEST_BYTES - 1) // _DIGEST_BYTES
    if blocks > 0xFFFFFFFF:
        raise ValueError("KDF2 counter would overflow")
    output = bytearray()
    prefix = SHA256(seed)
    for counter in range(1, blocks + 1):
        digest = prefix.copy()
        digest.update(counter.to_bytes(4, "big"))
        digest.update(other_info)
        output.extend(digest.digest())
    return bytes(output[:output_length])
