"""Canonical production MAC input from Java HybridEncoding (not D03 dummy)."""

DOMAIN = b"LMS-ETM-RSAKEM-KDF2-SHA256-v1"
MAX_PAYLOAD_BYTES = 16 * 1024 * 1024


def encode_authentication_data(iv: bytes, encapsulation: bytes, ciphertext: bytes) -> bytes:
    """DOMAIN || u32be(len(IV)) || IV || u32be(len(C)) || C || u32be(len(CT)) || CT."""
    if not all(isinstance(item, bytes) for item in (iv, encapsulation, ciphertext)):
        raise TypeError("authentication components must be bytes")
    if len(iv) != 16 or len(encapsulation) != 256 or len(ciphertext) > MAX_PAYLOAD_BYTES:
        raise ValueError("invalid hybrid authentication component length")
    return (DOMAIN + len(iv).to_bytes(4, "big") + iv
            + len(encapsulation).to_bytes(4, "big") + encapsulation
            + len(ciphertext).to_bytes(4, "big") + ciphertext)
