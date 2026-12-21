"""Java-compatible authenticated record codec; no-MAC demo has no wire codec."""

from dataclasses import dataclass

from .authentication_encoding import DOMAIN, MAX_PAYLOAD_BYTES, encode_authentication_data

OVERHEAD_BYTES = len(DOMAIN) + 12 + 16 + 256 + 32
MAX_ENCODED_BYTES = OVERHEAD_BYTES + MAX_PAYLOAD_BYTES


@dataclass(frozen=True, slots=True)
class HybridRecord:
    iv: bytes
    encapsulated_key: bytes
    ciphertext: bytes
    tag: bytes

    def __post_init__(self) -> None:
        fields = (self.iv, self.encapsulated_key, self.ciphertext, self.tag)
        if any(not isinstance(item, bytes) for item in fields):
            raise TypeError("hybrid record fields must be bytes")
        # Match Java HybridRecord: permit bounded malformed metadata for receiver tests.
        if (len(self.iv) > 16 or len(self.encapsulated_key) > 256
                or len(self.tag) > 64 or len(self.ciphertext) > MAX_PAYLOAD_BYTES):
            raise ValueError("hybrid record component exceeds supported length")


def encode_record(record: HybridRecord) -> bytes:
    if not isinstance(record, HybridRecord):
        raise TypeError("HybridRecord required")
    if len(record.iv) != 16 or len(record.encapsulated_key) != 256 or len(record.tag) != 32:
        raise ValueError("invalid hybrid record encoding")
    return encode_authentication_data(record.iv, record.encapsulated_key, record.ciphertext) + record.tag


def decode_record(encoded: bytes) -> HybridRecord:
    if not isinstance(encoded, bytes) or not OVERHEAD_BYTES <= len(encoded) <= MAX_ENCODED_BYTES:
        raise ValueError("invalid hybrid record encoding")
    view = memoryview(encoded)
    pos = len(DOMAIN)
    if view[:pos] != DOMAIN:
        raise ValueError("invalid hybrid record encoding")
    if int.from_bytes(view[pos:pos + 4], "big") != 16:
        raise ValueError("invalid hybrid record encoding")
    pos += 4
    iv = bytes(view[pos:pos + 16]); pos += 16
    if int.from_bytes(view[pos:pos + 4], "big") != 256:
        raise ValueError("invalid hybrid record encoding")
    pos += 4
    encapsulation = bytes(view[pos:pos + 256]); pos += 256
    length = int.from_bytes(view[pos:pos + 4], "big"); pos += 4
    if length > MAX_PAYLOAD_BYTES or len(view) - pos - 32 != length:
        raise ValueError("invalid hybrid record encoding")
    ciphertext = bytes(view[pos:pos + length]); pos += length
    return HybridRecord(iv, encapsulation, ciphertext, bytes(view[pos:]))
