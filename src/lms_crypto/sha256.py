"""Readable, streaming SHA-256 implementation following FIPS 180-4 §6.2."""

_MASK = 0xFFFFFFFF
_INITIAL = (
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
)
_ROUND_CONSTANTS = (
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5, 0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3, 0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC, 0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7, 0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13, 0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3, 0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5, 0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208, 0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
)


def _rotr(word: int, amount: int) -> int:
    return ((word >> amount) | (word << (32 - amount))) & _MASK


def _small_sigma0(word: int) -> int:
    return _rotr(word, 7) ^ _rotr(word, 18) ^ (word >> 3)


def _small_sigma1(word: int) -> int:
    return _rotr(word, 17) ^ _rotr(word, 19) ^ (word >> 10)


def _big_sigma0(word: int) -> int:
    return _rotr(word, 2) ^ _rotr(word, 13) ^ _rotr(word, 22)


def _big_sigma1(word: int) -> int:
    return _rotr(word, 6) ^ _rotr(word, 11) ^ _rotr(word, 25)


class SHA256:
    """Incremental SHA-256; digest() snapshots state and permits further update()."""

    digest_size = 32
    block_size = 64

    def __init__(self, data: bytes | bytearray | memoryview = b"") -> None:
        self._state = list(_INITIAL)
        self._buffer = bytearray()
        self._byte_count = 0
        self.update(data)

    def copy(self) -> "SHA256":
        clone = SHA256()
        clone._state = self._state.copy()
        clone._buffer = self._buffer.copy()
        clone._byte_count = self._byte_count
        return clone

    def update(self, data: bytes | bytearray | memoryview) -> "SHA256":
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("SHA-256 input must be bytes-like")
        view = memoryview(data)
        if view.ndim != 1 or view.itemsize != 1:
            raise TypeError("SHA-256 input must be a one-dimensional byte buffer")
        if self._byte_count + len(view) >= (1 << 61):
            raise ValueError("SHA-256 message length exceeds 64-bit bit-length field")
        self._byte_count += len(view)
        offset = 0
        if self._buffer:
            needed = self.block_size - len(self._buffer)
            taken = min(needed, len(view))
            self._buffer.extend(view[:taken])
            offset = taken
            if len(self._buffer) == self.block_size:
                self._compress(self._buffer)
                self._buffer.clear()
        while offset + self.block_size <= len(view):
            self._compress(view[offset:offset + self.block_size])
            offset += self.block_size
        if offset < len(view):
            self._buffer.extend(view[offset:])
        return self

    def _compress(self, block: bytes | bytearray | memoryview) -> None:
        # W[0..15] are sixteen big-endian 32-bit words from the 512-bit block.
        words = [int.from_bytes(block[i:i + 4], "big") for i in range(0, 64, 4)]
        for index in range(16, 64):
            words.append((words[index - 16] + _small_sigma0(words[index - 15])
                          + words[index - 7] + _small_sigma1(words[index - 2])) & _MASK)
        a, b, c, d, e, f, g, h = self._state
        for index in range(64):
            choice = (e & f) ^ ((~e & _MASK) & g)
            majority = (a & b) ^ (a & c) ^ (b & c)
            t1 = (h + _big_sigma1(e) + choice + _ROUND_CONSTANTS[index] + words[index]) & _MASK
            t2 = (_big_sigma0(a) + majority) & _MASK
            a, b, c, d, e, f, g, h = (t1 + t2) & _MASK, a, b, c, (d + t1) & _MASK, e, f, g
        self._state = [(old + new) & _MASK for old, new in zip(self._state, (a, b, c, d, e, f, g, h))]

    def digest(self) -> bytes:
        snapshot = self.copy()
        # l = original message length in bits, encoded as an unsigned 64-bit BE integer.
        tail = bytes(snapshot._buffer) + b"\x80"
        tail += b"\x00" * ((56 - len(tail)) % 64)
        tail += (snapshot._byte_count * 8).to_bytes(8, "big")
        for offset in range(0, len(tail), 64):
            snapshot._compress(memoryview(tail)[offset:offset + 64])
        return b"".join(word.to_bytes(4, "big") for word in snapshot._state)

    def hexdigest(self) -> str:
        return self.digest().hex()


def sha256(data: bytes | bytearray | memoryview) -> bytes:
    return SHA256(data).digest()
