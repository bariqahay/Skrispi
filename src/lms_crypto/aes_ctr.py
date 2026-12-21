"""Manual AES-256-CTR with full-width big-endian counter and per-key IV registry."""

from dataclasses import dataclass
from threading import RLock

from .aes256 import AES256, BLOCK_BYTES, KEY_BYTES
from .iv_manager import IVManager, validate_range


def increment_counter(counter: bytearray) -> None:
    if not isinstance(counter, bytearray) or len(counter) != BLOCK_BYTES:
        raise ValueError("counter must be a 16-byte bytearray")
    index = BLOCK_BYTES - 1
    while index >= 0 and counter[index] == 255:
        index -= 1
    if index < 0:
        raise ValueError("counter would wrap beyond 128 bits")
    counter[index] += 1
    counter[index + 1:] = b"\0" * (BLOCK_BYTES - index - 1)


def ctr_transform(key: bytes | bytearray, iv: bytes, data: bytes) -> bytes:
    """Same forward AES block operation for both encryption and decryption."""
    if not isinstance(data, bytes):
        raise TypeError("input must be bytes")
    validate_range(iv, len(data))
    counter = bytearray(iv)
    output = bytearray(len(data))
    try:
        with AES256(key) as aes:  # expand once per message, reuse for each block
            for offset in range(0, len(data), BLOCK_BYTES):
                stream = aes.encrypt_block(bytes(counter))  # S_i = E_K(T_i)
                take = min(BLOCK_BYTES, len(data) - offset)
                for index in range(take):
                    output[offset + index] = data[offset + index] ^ stream[index]
                if offset + take < len(data):
                    increment_counter(counter)
        return bytes(output)
    finally:
        counter[:] = b"\0" * BLOCK_BYTES
        output[:] = b"\0" * len(output)


@dataclass(frozen=True, slots=True)
class CTRCiphertext:
    iv: bytes
    ciphertext: bytes

    def __post_init__(self):
        validate_range(self.iv, len(self.ciphertext))


class AESCTRService:
    """One AES key and IV registry per session; CTR alone has no integrity."""

    __slots__ = ("_key", "_iv_manager", "_lock", "_closed")

    def __init__(self, key: bytes, iv_manager: IVManager | None = None):
        if not isinstance(key, bytes) or len(key) != KEY_BYTES:
            raise ValueError("AES-256 key must contain exactly 32 bytes")
        if iv_manager is not None and not isinstance(iv_manager, IVManager):
            raise TypeError("IVManager required")
        self._key = bytearray(key)
        self._iv_manager = iv_manager if iv_manager is not None else IVManager()
        self._lock = RLock()
        self._closed = False

    def encrypt(self, plaintext: bytes) -> CTRCiphertext:
        with self._lock:
            self._ensure_open()
            if not isinstance(plaintext, bytes):
                raise TypeError("plaintext must be bytes")
            iv = self._iv_manager.reserve(len(plaintext))  # retained even if transform fails
            return CTRCiphertext(iv, ctr_transform(self._key, iv, plaintext))

    def decrypt(self, encrypted: CTRCiphertext) -> bytes:
        with self._lock:
            self._ensure_open()
            if not isinstance(encrypted, CTRCiphertext):
                raise TypeError("CTRCiphertext required")
            return ctr_transform(self._key, encrypted.iv, encrypted.ciphertext)

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("AES-CTR session closed")

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._key[:] = b"\0" * KEY_BYTES
                self._iv_manager.close()
                self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
