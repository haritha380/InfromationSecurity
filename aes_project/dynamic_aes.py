"""Dynamic AES-128 using a key-dependent S-Box.

Functions:
 - dynamic_aes_encrypt(plaintext: bytes, key: bytes) -> bytes
 - dynamic_aes_decrypt(ciphertext: bytes, key: bytes) -> bytes

The S-Box (and its inverse) are generated once from the key via sbox_generator.generate_sbox.
Key expansion uses the same dynamic S-Box for SubWord so that encryption/decryption are consistent.
"""
from typing import List
from sbox_generator import generate_sbox, generate_inverse_sbox

# Reuse much of standard AES implementation but parameterize S-Box
RCON = [
    0x00000000,
    0x01000000,0x02000000,0x04000000,0x08000000,0x10000000,0x20000000,0x40000000,0x80000000,0x1b000000,0x36000000
]


def _bytes2matrix(b: bytes) -> List[List[int]]:
    return [list(b[i::4]) for i in range(4)]


def _matrix2bytes(m: List[List[int]]) -> bytes:
    return bytes([m[c][r] for r in range(4) for c in range(4)])


def _add_round_key(s, k):
    for c in range(4):
        for r in range(4):
            s[c][r] ^= (k[c] >> (24 - r*8)) & 0xFF


def _sub_bytes(s, sbox):
    for c in range(4):
        for r in range(4):
            s[c][r] = sbox[s[c][r]]


def _inv_sub_bytes(s, inv_sbox):
    for c in range(4):
        for r in range(4):
            s[c][r] = inv_sbox[s[c][r]]


def _shift_rows(s):
    for r in range(1, 4):
        row = [s[c][r] for c in range(4)]
        row = row[r:] + row[:r]
        for c in range(4):
            s[c][r] = row[c]


def _inv_shift_rows(s):
    for r in range(1, 4):
        row = [s[c][r] for c in range(4)]
        row = row[-r:] + row[:-r]
        for c in range(4):
            s[c][r] = row[c]


def _xtime(a):
    return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else (a << 1) & 0xFF


def _mix_single_column(a):
    t = a[0] ^ a[1] ^ a[2] ^ a[3]
    u = a[0]
    a[0] ^= t ^ _xtime(a[0] ^ a[1])
    a[1] ^= t ^ _xtime(a[1] ^ a[2])
    a[2] ^= t ^ _xtime(a[2] ^ a[3])
    a[3] ^= t ^ _xtime(a[3] ^ u)


def _mix_columns(s):
    for c in range(4):
        col = s[c]
        _mix_single_column(col)


def _inv_mix_columns(s):
    for c in range(4):
        a = s[c]
        u = _xtime(_xtime(a[0] ^ a[2]))
        v = _xtime(_xtime(a[1] ^ a[3]))
        a[0] ^= u
        a[1] ^= v
        a[2] ^= u
        a[3] ^= v
    _mix_columns(s)


def _key_expansion(key: bytes, sbox: List[int]) -> List[int]:
    """Expand 16-byte key into 44 32-bit words using the provided S-Box for SubWord."""
    assert len(key) == 16
    words = []
    for i in range(4):
        words.append(int.from_bytes(key[4*i:4*i+4], 'big'))
    for i in range(4, 44):
        temp = words[i-1]
        if i % 4 == 0:
            temp = ((temp << 8) & 0xFFFFFFFF) | (temp >> 24)
            temp = ((sbox[(temp >> 24) & 0xFF] << 24) |
                    (sbox[(temp >> 16) & 0xFF] << 16) |
                    (sbox[(temp >> 8) & 0xFF] << 8) |
                    (sbox[temp & 0xFF]))
            temp ^= RCON[i//4]
        words.append(words[i-4] ^ temp)
    return words


def dynamic_aes_encrypt(plaintext: bytes, key: bytes) -> bytes:
    """Encrypt a single 16-byte block with AES-128 using a key-dependent S-Box."""
    assert len(plaintext) == 16 and len(key) == 16
    sbox = generate_sbox(key)
    round_keys = _key_expansion(key, sbox)
    state = _bytes2matrix(plaintext)
    _add_round_key(state, round_keys[0:4])
    for rnd in range(1, 10):
        _sub_bytes(state, sbox)
        _shift_rows(state)
        _mix_columns(state)
        _add_round_key(state, round_keys[4*rnd:4*rnd+4])
    _sub_bytes(state, sbox)
    _shift_rows(state)
    _add_round_key(state, round_keys[40:44])
    return _matrix2bytes(state)


def dynamic_aes_decrypt(ciphertext: bytes, key: bytes) -> bytes:
    """Decrypt a single 16-byte block with AES-128 using a key-dependent S-Box."""
    assert len(ciphertext) == 16 and len(key) == 16
    sbox = generate_sbox(key)
    inv_sbox = generate_inverse_sbox(sbox)
    round_keys = _key_expansion(key, sbox)
    state = _bytes2matrix(ciphertext)
    _add_round_key(state, round_keys[40:44])
    _inv_shift_rows(state)
    _inv_sub_bytes(state, inv_sbox)
    for rnd in range(9, 0, -1):
        _add_round_key(state, round_keys[4*rnd:4*rnd+4])
        _inv_mix_columns(state)
        _inv_shift_rows(state)
        _inv_sub_bytes(state, inv_sbox)
    _add_round_key(state, round_keys[0:4])
    return _matrix2bytes(state)


if __name__ == '__main__':
    # Quick self-test against standard test vector using the same key S-Box
    key = bytes.fromhex('000102030405060708090a0b0c0d0e0f')
    pt = bytes.fromhex('00112233445566778899aabbccddeeff')
    ct = dynamic_aes_encrypt(pt, key)
    pt2 = dynamic_aes_decrypt(ct, key)
    assert pt == pt2
    print('dynamic_aes self-test passed')
