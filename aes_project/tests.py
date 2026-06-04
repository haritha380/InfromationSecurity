"""Test suite for AES implementations and S-Box generator.

Prints PASS/FAIL for each required test with brief details.
Exits with non-zero code on failure.
"""
import sys
import os
import random
from standard_aes import aes_encrypt, aes_decrypt
from dynamic_aes import dynamic_aes_encrypt, dynamic_aes_decrypt
from sbox_generator import generate_sbox, generate_inverse_sbox


def test_correctness_roundtrip(num_trials=100) -> bool:
    for _ in range(num_trials):
        key = os.urandom(16)
        pt = os.urandom(16)
        ct = aes_encrypt(pt, key)
        if aes_decrypt(ct, key) != pt:
            print('Standard AES roundtrip failed')
            return False
        ct2 = dynamic_aes_encrypt(pt, key)
        if dynamic_aes_decrypt(ct2, key) != pt:
            print('Dynamic AES roundtrip failed')
            return False
    print(f'PASS: Correctness roundtrip ({num_trials} trials)')
    return True


def test_different_keys_change_ciphertext() -> bool:
    pt = b'\x00' * 16
    k1 = os.urandom(16)
    k2 = os.urandom(16)
    ct1 = aes_encrypt(pt, k1)
    ct2 = aes_encrypt(pt, k2)
    if ct1 == ct2:
        print('FAIL: Different keys produced same ciphertext for standard AES')
        return False
    ct1d = dynamic_aes_encrypt(pt, k1)
    ct2d = dynamic_aes_encrypt(pt, k2)
    if ct1d == ct2d:
        print('FAIL: Different keys produced same ciphertext for dynamic AES')
        return False
    print('PASS: Different keys produce different ciphertexts')
    return True


def test_determinism() -> bool:
    pt = os.urandom(16)
    k = os.urandom(16)
    ct1 = aes_encrypt(pt, k)
    ct2 = aes_encrypt(pt, k)
    if ct1 != ct2:
        print('FAIL: Standard AES non-deterministic')
        return False
    ct1d = dynamic_aes_encrypt(pt, k)
    ct2d = dynamic_aes_encrypt(pt, k)
    if ct1d != ct2d:
        print('FAIL: Dynamic AES non-deterministic')
        return False
    print('PASS: Determinism for same key')
    return True


def test_sbox_bijection_and_inverse() -> bool:
    k = os.urandom(16)
    s = generate_sbox(k)
    if len(s) != 256 or len(set(s)) != 256:
        print('FAIL: S-Box is not bijective')
        return False
    inv = generate_inverse_sbox(s)
    for i in range(256):
        if s[inv[i]] != i:
            print('FAIL: Inverse S-Box incorrect at', i)
            return False
    print('PASS: S-Box bijection and inverse correctness')
    return True


def test_known_vector() -> bool:
    # FIPS-197 Appendix B test vector
    key = bytes.fromhex('000102030405060708090a0b0c0d0e0f')
    pt = bytes.fromhex('00112233445566778899aabbccddeeff')
    expected_ct = bytes.fromhex('69c4e0d86a7b0430d8cdb78070b4c55a')
    ct = aes_encrypt(pt, key)
    if ct != expected_ct:
        print('FAIL: Known vector mismatch for standard AES')
        print('expected', expected_ct.hex(), 'got', ct.hex())
        return False
    print('PASS: Known AES test vector (FIPS-197)')
    return True


if __name__ == '__main__':
    all_ok = True
    all_ok &= test_correctness_roundtrip(100)
    all_ok &= test_different_keys_change_ciphertext()
    all_ok &= test_determinism()
    all_ok &= test_sbox_bijection_and_inverse()
    all_ok &= test_known_vector()
    if all_ok:
        print('\nALL TESTS PASS')
        sys.exit(0)
    else:
        print('\nSOME TESTS FAILED')
        sys.exit(1)
