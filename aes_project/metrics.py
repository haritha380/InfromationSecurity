"""Security metric computations for S-Boxes and AES implementations.

Contains:
 - avalanche_effect(encrypt_fn, key, num_trials=1000)
 - compute_nonlinearity(sbox)
 - compute_differential_uniformity(sbox)
 - compute_strict_avalanche_criterion(sbox)
 - compute_bit_independence(sbox)

All functions accept standard or dynamic S-Boxes.
"""
from typing import Callable, List
import os
import random
import math


# Precompute bitcount for bytes 0..255
_BITCOUNT = [bin(i).count('1') for i in range(256)]


def _hamming_distance_bytes(a: bytes, b: bytes) -> int:
    """Return number of differing bits between two byte strings of equal length."""
    assert len(a) == len(b)
    dist = 0
    for x, y in zip(a, b):
        dist += _BITCOUNT[x ^ y]
    return dist


def avalanche_effect(encrypt_fn: Callable[[bytes, bytes], bytes], key: bytes, num_trials: int = 1000) -> float:
    """Compute avalanche effect percentage for a 16-byte block cipher.

    For each trial: random 16-byte plaintext, encrypt, then flip each of 128 bits
    one at a time and measure the Hamming distance of ciphertexts. Return average
    percentage of output bits changed (ideal ~50%).
    """
    if num_trials <= 0:
        raise ValueError('num_trials must be positive')
    total_changed_bits = 0
    total_flips = 0
    for _ in range(num_trials):
        pt = os.urandom(16)
        ct = encrypt_fn(pt, key)
        # For each of 128 bit positions
        for bitpos in range(128):
            byte_idx = bitpos // 8
            bit_mask = 1 << (7 - (bitpos % 8))
            pt2 = bytearray(pt)
            pt2[byte_idx] ^= bit_mask
            ct2 = encrypt_fn(bytes(pt2), key)
            hd = _hamming_distance_bytes(ct, ct2)
            total_changed_bits += hd
            total_flips += 1
    # percentage of output bits flipped
    avg = (total_changed_bits / total_flips) / 128.0 * 100.0
    return avg


# Fast Walsh-Hadamard transform (in-place) for length power of two list
def _fwht(a: List[int]) -> List[int]:
    n = len(a)
    h = 1
    out = a[:]
    while h < n:
        for i in range(0, n, h*2):
            for j in range(i, i+h):
                x = out[j]
                y = out[j+h]
                out[j] = x + y
                out[j+h] = x - y
        h *= 2
    return out


def compute_nonlinearity(sbox: List[int]) -> float:
    """Compute average nonlinearity of the 8 output Boolean functions of S-Box.

    Nonlinearity per bit: 128 - (max_abs_walsh)/2. Return average across 8 bits.
    """
    if len(sbox) != 256:
        raise ValueError('sbox must have 256 entries')
    total = 0.0
    for bit in range(8):
        # build boolean function as +/-1 sequence
        seq = [1 if ((sbox[x] >> bit) & 1) == 0 else -1 for x in range(256)]
        coeffs = _fwht(seq)
        max_abs = max(abs(c) for c in coeffs)
        nonlin = 128 - (max_abs / 2.0)
        total += nonlin
    return total / 8.0


def compute_differential_uniformity(sbox: List[int]) -> int:
    """Compute differential uniformity (maximum count of solutions) of S-Box."""
    if len(sbox) != 256:
        raise ValueError('sbox must have 256 entries')
    max_count = 0
    # For each non-zero input difference
    for delta_in in range(1, 256):
        counts = [0] * 256
        for x in range(256):
            delta_out = sbox[x] ^ sbox[x ^ delta_in]
            counts[delta_out] += 1
        local_max = max(counts)
        if local_max > max_count:
            max_count = local_max
    return max_count


def compute_strict_avalanche_criterion(sbox: List[int]) -> float:
    """Compute SAC satisfaction score (1.0 is perfect).

    For each input bit i and each output bit j, compute probability that output
    bit j changes when input bit i is flipped. Score is closeness to 0.5.
    """
    if len(sbox) != 256:
        raise ValueError('sbox must have 256 entries')
    scores = []
    for in_bit in range(8):
        mask = 1 << in_bit
        for out_bit in range(8):
            changes = 0
            for x in range(256):
                v = sbox[x] ^ sbox[x ^ mask]
                if ((v >> out_bit) & 1) != 0:
                    changes += 1
            frac = changes / 256.0
            # map to score in [0,1], 1 when frac==0.5
            score = 1.0 - abs(frac - 0.5) / 0.5
            if score < 0:
                score = 0.0
            scores.append(score)
    return sum(scores) / len(scores)


def _pearson_corr(a: List[int], b: List[int]) -> float:
    n = len(a)
    if n == 0:
        return 0.0
    mean_a = sum(a) / n
    mean_b = sum(b) / n
    num = sum((ai - mean_a) * (bi - mean_b) for ai, bi in zip(a, b))
    den_a = math.sqrt(sum((ai - mean_a) ** 2 for ai in a))
    den_b = math.sqrt(sum((bi - mean_b) ** 2 for bi in b))
    if den_a == 0 or den_b == 0:
        return 0.0
    return num / (den_a * den_b)


def compute_bit_independence(sbox: List[int]) -> float:
    """Compute bit independence metric (1.0 = perfect independence).

    For each pair of output bits (i,j) and for each input bit flip, compute
    correlation between the change indicators of the two output bits. Score is
    average of (1 - |corr|) over all pairs and input bits.
    """
    if len(sbox) != 256:
        raise ValueError('sbox must have 256 entries')
    pairs = []
    for i in range(8):
        for j in range(i+1, 8):
            pairs.append((i, j))
    scores = []
    for in_bit in range(8):
        mask = 1 << in_bit
        for (i, j) in pairs:
            Ai = []
            Bj = []
            for x in range(256):
                v = sbox[x] ^ sbox[x ^ mask]
                Ai.append((v >> i) & 1)
                Bj.append((v >> j) & 1)
            corr = _pearson_corr(Ai, Bj)
            scores.append(1.0 - abs(corr))
    # average score
    return sum(scores) / len(scores)


if __name__ == '__main__':
    # quick smoke using identity S-Box
    id_sbox = list(range(256))
    print('nonlinearity (identity):', compute_nonlinearity(id_sbox))
    print('diff uniformity (identity):', compute_differential_uniformity(id_sbox))
    print('SAC (identity):', compute_strict_avalanche_criterion(id_sbox))
    print('bit independence (identity):', compute_bit_independence(id_sbox))
