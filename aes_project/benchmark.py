"""Benchmarking for standard AES vs dynamic AES.

Functions:
 - run_benchmark(num_iterations=10000)
 - run_multi_key_benchmark(num_keys=100, iterations_per_key=1000)

Reports time per operation (microseconds), throughput (MB/s), and overhead %.
"""
import time
import os
import statistics
from typing import Dict
from standard_aes import aes_encrypt, aes_decrypt
from dynamic_aes import dynamic_aes_encrypt, dynamic_aes_decrypt
from sbox_generator import generate_sbox


def _time_function(fn, *args, iterations=1000):
    start = time.perf_counter()
    for _ in range(iterations):
        fn(*args)
    end = time.perf_counter()
    return end - start


def run_benchmark(num_iterations: int = 10000) -> Dict[str, float]:
    """Run benchmark for single random key and plaintext.

    Returns a dict with timings and throughputs.
    """
    key = os.urandom(16)
    pt = os.urandom(16)
    # Standard AES encrypt+decrypt
    t_std_enc = _time_function(aes_encrypt, pt, key, iterations=num_iterations)
    t_std_dec = _time_function(aes_decrypt, aes_encrypt(pt, key), key, iterations=num_iterations)
    # Dynamic AES encrypt+decrypt (includes internal S-Box gen)
    t_dyn_enc = _time_function(dynamic_aes_encrypt, pt, key, iterations=num_iterations)
    t_dyn_dec = _time_function(dynamic_aes_decrypt, dynamic_aes_encrypt(pt, key), key, iterations=num_iterations)
    # S-Box generation timing separately
    t_sbox = _time_function(generate_sbox, key, iterations=num_iterations)

    # compute times per operation in microseconds
    results = {}
    results['std_enc_us'] = (t_std_enc / num_iterations) * 1e6
    results['std_dec_us'] = (t_std_dec / num_iterations) * 1e6
    results['dyn_enc_us'] = (t_dyn_enc / num_iterations) * 1e6
    results['dyn_dec_us'] = (t_dyn_dec / num_iterations) * 1e6
    results['sbox_us'] = (t_sbox / num_iterations) * 1e6
    # throughput in MB/s (16 bytes per op)
    bytes_total = num_iterations * 16
    results['std_throughput_MBps'] = (bytes_total / t_std_enc) / (1024*1024)
    results['dyn_throughput_MBps'] = (bytes_total / t_dyn_enc) / (1024*1024)
    # overhead percent (dynamic over standard encryption time)
    results['overhead_pct'] = ((results['dyn_enc_us'] - results['std_enc_us']) / results['std_enc_us']) * 100.0
    return results


def run_multi_key_benchmark(num_keys: int = 100, iterations_per_key: int = 1000) -> Dict[str, Dict[str, float]]:
    """Run benchmark across multiple random keys and report mean ± std.

    Returns a dict of metrics each containing mean and stdev.
    """
    std_enc = []
    dyn_enc = []
    sbox_times = []
    for _ in range(num_keys):
        key = os.urandom(16)
        pt = os.urandom(16)
        t_std = _time_function(aes_encrypt, pt, key, iterations=iterations_per_key) / iterations_per_key
        t_dyn = _time_function(dynamic_aes_encrypt, pt, key, iterations=iterations_per_key) / iterations_per_key
        t_box = _time_function(generate_sbox, key, iterations=iterations_per_key) / iterations_per_key
        std_enc.append(t_std * 1e6)
        dyn_enc.append(t_dyn * 1e6)
        sbox_times.append(t_box * 1e6)
    def stats(lst):
        return {'mean': statistics.mean(lst), 'stdev': statistics.stdev(lst) if len(lst) > 1 else 0.0}
    return {
        'std_enc_us': stats(std_enc),
        'dyn_enc_us': stats(dyn_enc),
        'sbox_us': stats(sbox_times),
    }


if __name__ == '__main__':
    print('Running quick benchmark (small iterations)...')
    res = run_benchmark(num_iterations=1000)
    for k, v in res.items():
        print(f'{k}: {v}')
    multi = run_multi_key_benchmark(num_keys=10, iterations_per_key=200)
    print('multi-key sample:', multi)
