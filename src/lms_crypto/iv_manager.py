"""Per-session 128-bit CTR range reservations using an AVL search tree."""

import secrets
from threading import RLock

BLOCK_BYTES = 16
COUNTER_LIMIT = 1 << 128
MAX_ATTEMPTS = 128
MAX_RESERVATIONS = 100_000


def block_count(byte_length: int) -> int:
    if type(byte_length) is not int or byte_length < 0:
        raise ValueError("nonnegative integer byte length required")
    return max(1, (byte_length + 15) // 16)


def validate_range(iv: bytes, byte_length: int) -> tuple[int, int]:
    if not isinstance(iv, bytes) or len(iv) != BLOCK_BYTES:
        raise ValueError("IV must contain exactly 16 bytes")
    start = int.from_bytes(iv, "big")
    end = start + block_count(byte_length) - 1
    if end >= COUNTER_LIMIT:
        raise ValueError("counter would wrap beyond 128 bits")
    return start, end


class _Node:
    __slots__ = ("start", "end", "height", "left", "right")

    def __init__(self, start: int, end: int):
        self.start, self.end = start, end
        self.height = 1
        self.left = self.right = None


def _height(node: _Node | None) -> int:
    return node.height if node else 0


def _rotate_left(root: _Node) -> _Node:
    pivot = root.right
    root.right = pivot.left
    pivot.left = root
    root.height = 1 + max(_height(root.left), _height(root.right))
    pivot.height = 1 + max(_height(pivot.left), _height(pivot.right))
    return pivot


def _rotate_right(root: _Node) -> _Node:
    pivot = root.left
    root.left = pivot.right
    pivot.right = root
    root.height = 1 + max(_height(root.left), _height(root.right))
    pivot.height = 1 + max(_height(pivot.left), _height(pivot.right))
    return pivot


def _insert(root: _Node | None, start: int, end: int) -> _Node:
    if root is None:
        return _Node(start, end)
    if start < root.start:
        root.left = _insert(root.left, start, end)
    else:
        root.right = _insert(root.right, start, end)
    root.height = 1 + max(_height(root.left), _height(root.right))
    balance = _height(root.left) - _height(root.right)
    if balance > 1:
        if start > root.left.start:
            root.left = _rotate_left(root.left)
        return _rotate_right(root)
    if balance < -1:
        if start < root.right.start:
            root.right = _rotate_right(root.right)
        return _rotate_left(root)
    return root


def _neighbors(root: _Node | None, start: int) -> tuple[_Node | None, _Node | None]:
    previous = following = None
    while root is not None:
        if start < root.start:
            following, root = root, root.left
        elif start > root.start:
            previous, root = root, root.right
        else:
            return root, root
    return previous, following


class IVManager:
    """One registry per AES key/session; no persistence across restart."""

    __slots__ = ("_root", "_count", "_random_bytes", "_lock", "_closed")

    def __init__(self, _random_bytes=None):
        # Injectable randomness is a controlled test seam; normal use selects secrets.
        if _random_bytes is not None and not callable(_random_bytes):
            raise TypeError("random source must be callable")
        self._random_bytes = _random_bytes if _random_bytes is not None else secrets.token_bytes
        self._root = None
        self._count = 0
        self._lock = RLock()
        self._closed = False

    def reserve(self, byte_length: int) -> bytes:
        blocks = block_count(byte_length)
        with self._lock:
            if self._closed:
                raise RuntimeError("IV session closed")
            if self._count >= MAX_RESERVATIONS:
                raise RuntimeError("session reservation limit reached; create a new key/session")
            for _ in range(MAX_ATTEMPTS):
                iv = self._random_bytes(BLOCK_BYTES)
                if not isinstance(iv, bytes) or len(iv) != BLOCK_BYTES:
                    raise ValueError("random source must provide exactly 16 bytes")
                start = int.from_bytes(iv, "big")
                end = start + blocks - 1
                if end >= COUNTER_LIMIT:
                    continue
                previous, following = _neighbors(self._root, start)
                if previous is not None and previous.end >= start:
                    continue
                if following is not None and following.start <= end:
                    continue
                self._root = _insert(self._root, start, end)
                self._count += 1
                return iv
            raise RuntimeError("no safe IV after 128 attempts")

    @property
    def reservation_count(self) -> int:
        with self._lock:
            return self._count

    def close(self) -> None:
        with self._lock:
            self._root = None
            self._closed = True
