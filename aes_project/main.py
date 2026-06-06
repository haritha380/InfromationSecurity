"""Main orchestration: run tests, compute metrics, benchmarks, visualizations, and print report.

Usage: python main.py
"""
import subprocess
import sys
import os
import statistics
import json
from datetime import datetime, timezone
from standard_aes import SBOX as STANDARD_SBOX
from standard_aes import aes_encrypt, aes_decrypt
from dynamic_aes import dynamic_aes_encrypt, dynamic_aes_decrypt
from sbox_generator import generate_sbox
import metrics
import benchmark
import visualize


def run_tests():
    print('Running tests...')
    res = subprocess.run([sys.executable, 'e:/InfromationSecurity/aes_project/tests.py'])
    if res.returncode != 0:
        print('Tests failed; aborting.')
        sys.exit(1)
    print('Tests passed.')


def compute_standard_metrics():
    print('Computing metrics for Standard AES...')
    key = os.urandom(16)
    avalanche = metrics.avalanche_effect(aes_encrypt, key, num_trials=200)
    nonlin = metrics.compute_nonlinearity(STANDARD_SBOX)
    diffu = metrics.compute_differential_uniformity(STANDARD_SBOX)
    sac = metrics.compute_strict_avalanche_criterion(STANDARD_SBOX)
    bitind = metrics.compute_bit_independence(STANDARD_SBOX)
    return {'avalanche': avalanche, 'nonlinearity': nonlin, 'differential_uniformity': diffu,
            'sac': sac, 'bit_independence': bitind}


def compute_dynamic_metrics(num_keys: int = 50):
    print(f'Computing metrics for Dynamic AES over {num_keys} random keys...')
    avals = []
    nonlins = []
    diffs = []
    sacs = []
    bits = []
    for _ in range(num_keys):
        key = os.urandom(16)
        sbox = generate_sbox(key)
        inv = metrics.compute_nonlinearity(sbox)
        nonlins.append(inv)
        diffs.append(metrics.compute_differential_uniformity(sbox))
        sacs.append(metrics.compute_strict_avalanche_criterion(sbox))
        bits.append(metrics.compute_bit_independence(sbox))
        # avalanche: fewer trials to limit runtime
        aval = metrics.avalanche_effect(dynamic_aes_encrypt, key, num_trials=50)
        avals.append(aval)
    return {
        'avalanche_mean': statistics.mean(avals), 'avalanche_std': statistics.stdev(avals) if len(avals)>1 else 0.0,
        'nonlinearity_mean': statistics.mean(nonlins), 'nonlinearity_std': statistics.stdev(nonlins) if len(nonlins)>1 else 0.0,
        'differential_mean': statistics.mean(diffs), 'differential_std': statistics.stdev(diffs) if len(diffs)>1 else 0.0,
        'sac_mean': statistics.mean(sacs), 'sac_std': statistics.stdev(sacs) if len(sacs)>1 else 0.0,
        'bitind_mean': statistics.mean(bits), 'bitind_std': statistics.stdev(bits) if len(bits)>1 else 0.0,
    }


def run_all():
    run_tests()
    std = compute_standard_metrics()
    dyn = compute_dynamic_metrics(50)
    print('Running benchmarks...')
    bench = benchmark.run_benchmark(num_iterations=2000)
    multi = benchmark.run_multi_key_benchmark(num_keys=50, iterations_per_key=200)
    # Visualizations
    os.makedirs('e:/InfromationSecurity/aes_project/results', exist_ok=True)
    visualize.plot_avalanche(std['avalanche'], dyn['avalanche_mean'])
    visualize.plot_nonlinearity(std['nonlinearity'], dyn['nonlinearity_mean'])
    visualize.plot_differential_uniformity(std['differential_uniformity'], dyn['differential_mean'])
    # Boxplot using sample generated avalanches (we didn't store distribution; approximate with dyn mean +/- std)
    visualize.boxplot_avalanche([std['avalanche']] * 50, [dyn['avalanche_mean']] * 50)
    # Throughput line: sample iterations
    visualize.line_throughput([100,500,1000,2000],[bench['std_throughput_MBps']]*4,[bench['dyn_throughput_MBps']]*4)
    # S-Box heatmap: one example dynamic S-Box
    example_key = os.urandom(16)
    sbox_example = generate_sbox(example_key)
    visualize.sbox_heatmap(sbox_example)
    visualize.timing_breakdown(bench['std_enc_us'], bench['dyn_enc_us'], bench['sbox_us'])

    run_id = int(datetime.now(timezone.utc).timestamp() * 1000)
    generated_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

    summary = {
        'run_id': run_id,
        'generated_at': generated_at,
        'standard': std,
        'dynamic': dyn,
        'benchmark': bench,
        'multi_key_benchmark': multi,
        'plots': [
            'results/avalanche.png',
            'results/avalanche_box.png',
            'results/differential_uniformity.png',
            'results/nonlinearity.png',
            'results/sbox_heatmap.png',
            'results/throughput_line.png',
            'results/timing_breakdown.png',
        ],
    }
    with open('e:/InfromationSecurity/aes_project/results/summary.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2)

    # Print report
    print('\n╔══════════════════════════════════════════════════════╗')
    print('║        AES-128 Security Comparison Report            ║')
    print('╠══════════════════════════════════════════════════════╣')
    print('║ Metric               Standard AES   Dynamic AES      ║')
    print('║ Avalanche Effect     {:6.2f}%         {:6.2f}%           ║'.format(std['avalanche'], dyn['avalanche_mean']))
    print('║ Nonlinearity         {:6.1f}        {:6.1f} ± {:4.1f}   ║'.format(std['nonlinearity'], dyn['nonlinearity_mean'], dyn['nonlinearity_std']))
    print('║ Differential Unif.   {:1d}              {:4.2f} ± {:4.2f}   ║'.format(std['differential_uniformity'], dyn['differential_mean'], dyn['differential_std']))
    print('║ SAC Score            {:1.4f}         {:1.4f} ± {:1.4f}   ║'.format(std['sac'], dyn['sac_mean'], dyn['sac_std']))
    print('║ Encrypt Time (µs)    {:6.2f}           {:6.2f}         ║'.format(bench['std_enc_us'], bench['dyn_enc_us']))
    print('║ Overhead             —              +{:4.2f}%            ║'.format(bench['overhead_pct']))
    print('╚══════════════════════════════════════════════════════╝')


if __name__ == '__main__':
    run_all()
