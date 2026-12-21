"""Big-endian integer/octet conversion with explicit RSA-sized bounds."""

from .arithmetic import _integer


def i2osp(value: int, length: int) -> bytes:
    value, length = _integer(value, "value"), _integer(length, "length")
    if not 0 <= length <= 256 or value < 0 or value.bit_length() > 8 * length:
        raise ValueError("integer or output length out of range")
    return value.to_bytes(length, "big")


def os2ip(octets: bytes | bytearray) -> int:
    if not isinstance(octets, (bytes, bytearray)):
        raise TypeError("octets must be bytes or bytearray")
    if len(octets) > 256:
        raise ValueError("octet string exceeds RSA-2048 length")
    return int.from_bytes(octets, "big")
