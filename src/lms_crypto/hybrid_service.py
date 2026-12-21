"""Per-session manual RSA-KEM + KDF2 + AES-CTR + optional Encrypt-then-MAC."""

from dataclasses import dataclass
from hmac import compare_digest
from threading import RLock
from typing import Callable

from .aes_ctr import AESCTRService, CTRCiphertext
from .authentication_encoding import MAX_PAYLOAD_BYTES, encode_authentication_data
from .hmac_sha256 import hmac_sha256, verify_tag
from .hybrid_record import HybridRecord, decode_record
from .iv_manager import IVManager
from .key_derivation import derive_subkeys
from .rsa_kem import KemResult, encapsulate, decapsulate
from .rsa_keygen import RSAPublicKey, RSAPrivateKey

_SENDER_TOKEN = object()


@dataclass(frozen=True, slots=True)
class DemoPacket:
    """In-memory no-MAC baseline only; never accepted by authenticated codec."""
    iv: bytes
    encapsulated_key: bytes
    ciphertext: bytes
    tag: bytes = b""

    def __post_init__(self) -> None:
        if (not all(isinstance(x, bytes) for x in
                    (self.iv, self.encapsulated_key, self.ciphertext, self.tag))
                or len(self.iv) != 16 or len(self.encapsulated_key) != 256
                or len(self.ciphertext) > MAX_PAYLOAD_BYTES or self.tag):
            raise ValueError("invalid no-MAC demo packet")


class HybridSender:
    def __init__(self, result: KemResult, *, authenticated: bool = True,
                 _iv_manager: IVManager | None = None, _token: object = None):
        if _token is not _SENDER_TOKEN:
            raise TypeError("use new_sender to create a fresh key-bound IV registry")
        if not isinstance(result, KemResult) or not isinstance(authenticated, bool):
            raise TypeError("KemResult and explicit boolean mode required")
        keys = derive_subkeys(result.shared_secret, result.encapsulated_key)
        self._aes = AESCTRService(keys.aes_key, _iv_manager)
        self._hmac_key = bytearray(keys.hmac_key)
        self._encapsulation = result.encapsulated_key
        self._authenticated = authenticated
        self._lock = RLock()
        self._closed = False

    @property
    def encapsulated_key(self) -> bytes:
        with self._lock:
            self._ensure_open()
            return bytes(self._encapsulation)

    def encrypt(self, plaintext: bytes) -> HybridRecord | DemoPacket:
        with self._lock:
            self._ensure_open()
            if not isinstance(plaintext, bytes) or len(plaintext) > MAX_PAYLOAD_BYTES:
                raise ValueError("plaintext must be bytes within 16 MiB")
            encrypted = self._aes.encrypt(plaintext)
            if not self._authenticated:
                return DemoPacket(encrypted.iv, self._encapsulation, encrypted.ciphertext)
            frame = encode_authentication_data(encrypted.iv, self._encapsulation, encrypted.ciphertext)
            tag = hmac_sha256(bytes(self._hmac_key), frame)
            return HybridRecord(encrypted.iv, self._encapsulation, encrypted.ciphertext, tag)

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("hybrid session closed")

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._aes.close()
                self._hmac_key[:] = b"\0" * 32
                self._encapsulation = b""
                self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class HybridReceiver:
    """Decrypt-only: reopening a receiver cannot reset an encryption IV registry."""

    def __init__(self, private_key: RSAPrivateKey, encapsulation: bytes, *,
                 authenticated: bool = True, _before_decrypt: Callable[[], None] | None = None):
        if not isinstance(authenticated, bool) or not isinstance(encapsulation, bytes) or len(encapsulation) != 256:
            raise ValueError("explicit boolean mode and 256-byte encapsulation required")
        if _before_decrypt is not None and not callable(_before_decrypt):
            raise TypeError("observer must be callable")
        secret = decapsulate(private_key, encapsulation)
        keys = derive_subkeys(secret, encapsulation)
        self._aes = AESCTRService(keys.aes_key)
        self._hmac_key = bytearray(keys.hmac_key)
        self._encapsulation = bytes(encapsulation)
        self._authenticated = authenticated
        self._before_decrypt = _before_decrypt
        self._lock = RLock()
        self._closed = False

    def decrypt(self, record: HybridRecord | DemoPacket) -> bytes:
        with self._lock:
            self._ensure_open()
            if self._authenticated:
                if not isinstance(record, HybridRecord):
                    raise ValueError("authenticated record required")
                if (len(record.iv) != 16 or len(record.encapsulated_key) != 256
                        or len(record.tag) != 32
                        or not compare_digest(self._encapsulation, record.encapsulated_key)):
                    raise ValueError("authentication failed")
                frame = encode_authentication_data(record.iv, record.encapsulated_key, record.ciphertext)
                if not verify_tag(bytes(self._hmac_key), frame, record.tag):
                    raise ValueError("authentication failed")
            else:
                if not isinstance(record, DemoPacket) or not compare_digest(self._encapsulation, record.encapsulated_key):
                    raise ValueError("invalid no-MAC demo packet")
            encrypted = CTRCiphertext(record.iv, record.ciphertext)
            if self._before_decrypt is not None:
                self._before_decrypt()
            return self._aes.decrypt(encrypted)

    def decrypt_encoded(self, encoded: bytes) -> bytes:
        if not self._authenticated:
            raise ValueError("no-MAC demo has no encoded record profile")
        return self.decrypt(decode_record(encoded))

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("hybrid session closed")

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._aes.close()
                self._hmac_key[:] = b"\0" * 32
                self._encapsulation = b""
                self._before_decrypt = None
                self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def new_sender(public_key: RSAPublicKey, *, authenticated: bool = True) -> HybridSender:
    if not isinstance(authenticated, bool):
        raise TypeError("explicit boolean mode required")
    return HybridSender(encapsulate(public_key), authenticated=authenticated, _token=_SENDER_TOKEN)


def _new_sender_for_test(result: KemResult, iv_manager: IVManager) -> HybridSender:
    """Controlled fixture only; never call with a key used by another sender."""
    return HybridSender(result, _iv_manager=iv_manager, _token=_SENDER_TOKEN)


def new_receiver(private_key: RSAPrivateKey, encapsulation: bytes, *,
                 authenticated: bool = True) -> HybridReceiver:
    return HybridReceiver(private_key, encapsulation, authenticated=authenticated)
