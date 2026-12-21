"""HMAC-SHA256 construction with manual SHA-256 and constant-time tag compare."""

from hmac import compare_digest  # Comparison only; hmac.new is never used here.

from .sha256 import SHA256, sha256

_BLOCK_BYTES = 64
TAG_BYTES = 32


class HMACSHA256:
    def __init__(self, key: bytes) -> None:
        if not isinstance(key, bytes):
            raise TypeError("HMAC key must be bytes")
        normalized = sha256(key) if len(key) > _BLOCK_BYTES else key
        padded = normalized.ljust(_BLOCK_BYTES, b"\x00")
        ipad = bytes(value ^ 0x36 for value in padded)
        opad = bytes(value ^ 0x5C for value in padded)
        self._inner = SHA256(ipad)
        self._outer = SHA256(opad)

    def update(self, data: bytes | bytearray | memoryview) -> "HMACSHA256":
        self._inner.update(data)
        return self

    def digest(self) -> bytes:
        outer = self._outer.copy()
        outer.update(self._inner.digest())
        return outer.digest()


def hmac_sha256(key: bytes, message: bytes | bytearray | memoryview) -> bytes:
    return HMACSHA256(key).update(message).digest()


def verify_tag(key: bytes, message: bytes | bytearray | memoryview, tag: bytes) -> bool:
    if not isinstance(tag, bytes) or len(tag) != TAG_BYTES:
        return False
    return compare_digest(hmac_sha256(key, message), tag)
