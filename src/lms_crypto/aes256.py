"""Manual AES-256 forward block cipher with an algebraically generated S-Box."""

KEY_BYTES = 32
BLOCK_BYTES = 16
ROUNDS = 14
_SQUARE_BASIS = (1, 4, 16, 64, 27, 108, 171, 154)


def xtime(x: int) -> int:
    """Multiply a GF(2^8) byte by x, reducing modulo 0x11b."""
    return ((x << 1) ^ (0x1B & -(x >> 7))) & 0xFF


def gf_multiply(a: int, b: int) -> int:
    """Eight-step polynomial multiplication in GF(2^8)."""
    result = 0
    for _ in range(8):
        result ^= a & -(b & 1)
        a = xtime(a)
        b >>= 1
    return result


def _square(x: int) -> int:
    # Reduced squares of the eight polynomial basis elements, as in Java.
    result = 0
    for i in range(8):
        result ^= _SQUARE_BASIS[i] & -((x >> i) & 1)
    return result


def gf_inverse(x: int) -> int:
    """x^254 in GF(2^8); the inverse of zero is defined as zero for AES."""
    x2 = _square(x)
    x3 = gf_multiply(x2, x)
    x6 = _square(x3)
    x12 = _square(x6)
    x15 = gf_multiply(x12, x3)
    x30 = _square(x15)
    x60 = _square(x30)
    x120 = _square(x60)
    x240 = _square(x120)
    x252 = gf_multiply(x240, x12)
    return gf_multiply(x252, x2)


def _rot8(x: int, n: int) -> int:
    return ((x << n) | (x >> (8 - n))) & 0xFF


def substitute(x: int) -> int:
    """Algebraic AES S-Box: multiplicative inverse followed by affine map."""
    y = gf_inverse(x)
    return (y ^ _rot8(y, 1) ^ _rot8(y, 2) ^ _rot8(y, 3) ^ _rot8(y, 4) ^ 0x63) & 0xFF


# Construct every entry with the manual GF inverse and affine transformation.
# Lookup indices depend on key/state bytes; this Python implementation is not constant-time.
_SBOX = bytes(substitute(value) for value in range(256))


def rot_word(word: int) -> int:
    return ((word << 8) | (word >> 24)) & 0xFFFFFFFF


def sub_word(word: int) -> int:
    return (_SBOX[word >> 24] << 24 | _SBOX[(word >> 16) & 255] << 16
            | _SBOX[(word >> 8) & 255] << 8 | _SBOX[word & 255])


def key_expansion(key: bytes | bytearray) -> list[int]:
    """Expand 8 key words to 60 words (15 round keys of 4 words)."""
    if not isinstance(key, (bytes, bytearray)) or len(key) != KEY_BYTES:
        raise ValueError("AES-256 requires exactly 32 key bytes")
    words = [int.from_bytes(key[4 * i:4 * i + 4], "big") for i in range(8)]
    rcon = 1
    for i in range(8, 60):
        temp = words[i - 1]
        if i % 8 == 0:
            temp = sub_word(rot_word(temp)) ^ (rcon << 24)
            rcon = xtime(rcon)
        elif i % 8 == 4:
            temp = sub_word(temp)
        words.append(words[i - 8] ^ temp)
    return words


def add_round_key(state: bytearray, words: list[int], round_index: int) -> None:
    for column in range(4):
        word = words[4 * round_index + column]
        for row in range(4):
            state[4 * column + row] ^= (word >> (24 - 8 * row)) & 255


def sub_bytes(state: bytearray) -> None:
    for index in range(BLOCK_BYTES):
        state[index] = _SBOX[state[index]]


def shift_rows(state: bytearray) -> None:
    # Column-major state: state[4*c+r] is row r, column c.
    for row in range(1, 4):
        values = [state[4 * column + row] for column in range(4)]
        for column in range(4):
            state[4 * column + row] = values[(column + row) % 4]


def mix_columns(state: bytearray) -> None:
    for column in range(4):
        index = 4 * column
        a, b, c, d = state[index:index + 4]
        all_xor = a ^ b ^ c ^ d
        state[index] = a ^ all_xor ^ xtime(a ^ b)
        state[index + 1] = b ^ all_xor ^ xtime(b ^ c)
        state[index + 2] = c ^ all_xor ^ xtime(c ^ d)
        state[index + 3] = d ^ all_xor ^ xtime(d ^ a)


class AES256:
    """One expanded key; re-use for every counter block of a single message."""

    __slots__ = ("_words", "_closed")

    def __init__(self, key: bytes | bytearray):
        self._words = key_expansion(key)
        self._closed = False

    def encrypt_block(self, block: bytes) -> bytes:
        if self._closed:
            raise RuntimeError("AES block engine closed")
        if not isinstance(block, bytes) or len(block) != BLOCK_BYTES:
            raise ValueError("AES block must contain exactly 16 bytes")
        state = bytearray(block)
        try:
            add_round_key(state, self._words, 0)
            for round_index in range(1, ROUNDS):
                sub_bytes(state)
                shift_rows(state)
                mix_columns(state)
                add_round_key(state, self._words, round_index)
            sub_bytes(state)
            shift_rows(state)
            add_round_key(state, self._words, ROUNDS)  # no MixColumns in round 14
            return bytes(state)
        finally:
            state[:] = b"\0" * BLOCK_BYTES

    def close(self) -> None:
        for index in range(len(self._words)):
            self._words[index] = 0
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
