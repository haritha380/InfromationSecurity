"""Key-dependent dynamic S-Box generator.

Functions:
 - generate_sbox(key: bytes) -> list[int]
 - generate_inverse_sbox(sbox: list[int]) -> list[int]

Deterministic: same key -> same S-Box. Uses SHA-256 of key as seed.
"""
from typing import List
import hashlib
import random


def generate_sbox(key: bytes) -> List[int]:
    """Generate a key-dependent bijective S-Box.

    Args:
        key: 16-byte AES key

    Returns:
        A list of 256 integers forming a permutation of 0..255.
    """
    if not isinstance(key, (bytes, bytearray)):
        raise TypeError('key must be bytes')
    if len(key) != 16:
        raise ValueError('key must be 16 bytes')
    # Derive seed from SHA-256(key)
    digest = hashlib.sha256(key).digest()
    seed = int.from_bytes(digest, 'big')
    rng = random.Random(seed)
    sbox = list(range(256))
    # Fisher-Yates shuffle with deterministic RNG
    for i in range(255, 0, -1):
        j = rng.randrange(i+1)
        sbox[i], sbox[j] = sbox[j], sbox[i]
    return sbox


def generate_inverse_sbox(sbox: List[int]) -> List[int]:
    """Compute inverse S-Box for a given S-Box permutation.

    Args:
        sbox: list of 256 unique integers 0..255

    Returns:
        inv: list where inv[sbox[i]] == i
    """
    if len(sbox) != 256:
        raise ValueError('sbox must have 256 entries')
    inv = [0] * 256
    for i, v in enumerate(sbox):
        inv[v] = i
    return inv


if __name__ == '__main__':
    # simple determinism check
    k = b'\x00' * 16
    s1 = generate_sbox(k)
    s2 = generate_sbox(k)
    assert s1 == s2
    assert len(set(s1)) == 256
    inv = generate_inverse_sbox(s1)
    for i in range(256):
        assert s1[inv[i]] == i
    print('sbox_generator self-test passed')
