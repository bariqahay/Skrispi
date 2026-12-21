"""Integer arithmetic used by the manual RSA implementation."""


def _integer(value: object, name: str) -> int:
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    return value


def gcd(a: int, b: int) -> int:
    """Euclid's algorithm; gcd(0, 0) is defined as 0 here."""
    a, b = abs(_integer(a, "a")), abs(_integer(b, "b"))
    while b:
        a, b = b, a % b
    return a


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    """Return nonnegative g and coefficients x,y such that ax+by=g."""
    a, b = _integer(a, "a"), _integer(b, "b")
    old_r, r = abs(a), abs(b)
    old_x, x = 1, 0
    old_y, y = 0, 1
    while r:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_x, x = x, old_x - quotient * x
        old_y, y = y, old_y - quotient * y
    return old_r, old_x * (-1 if a < 0 else 1), old_y * (-1 if b < 0 else 1)


def mod_inverse(a: int, modulus: int) -> int:
    """Compute a^-1 modulo modulus with extended Euclid."""
    a, modulus = _integer(a, "a"), _integer(modulus, "modulus")
    if modulus <= 1:
        raise ValueError("modulus must exceed 1")
    divisor, coefficient, _ = extended_gcd(a, modulus)
    if divisor != 1:
        raise ValueError("inverse does not exist")
    return coefficient % modulus


def mod_pow(base: int, exponent: int, modulus: int) -> int:
    """Binary square-and-multiply: base^exponent modulo modulus."""
    base = _integer(base, "base")
    exponent = _integer(exponent, "exponent")
    modulus = _integer(modulus, "modulus")
    if exponent < 0 or modulus <= 0:
        raise ValueError("exponent must be nonnegative and modulus positive")
    result = 1 % modulus
    factor = base % modulus
    while exponent:
        if exponent & 1:
            result = (result * factor) % modulus
        exponent >>= 1
        if exponent:
            factor = (factor * factor) % modulus
    return result
