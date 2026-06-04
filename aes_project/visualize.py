"""Visualization utilities for AES comparison results.

Generates and saves plots to results/ as PNG files.
"""
import os
import matplotlib.pyplot as plt
import numpy as np
from typing import List

BLUE = '#1f77b4'
ORANGE = '#ff7f0e'

os.makedirs('e:/InfromationSecurity/aes_project/results', exist_ok=True)


def plot_avalanche(std_pct: float, dyn_pct: float, fname: str = 'results/avalanche.png'):
    labels = ['Standard AES', 'Dynamic AES']
    vals = [std_pct, dyn_pct]
    plt.figure(figsize=(6,4))
    bars = plt.bar(labels, vals, color=[BLUE, ORANGE])
    plt.ylim(0,100)
    plt.ylabel('Avalanche Effect (%)')
    for bar in bars:
        h = bar.get_height()
        plt.text(bar.get_x()+bar.get_width()/2, h+1, f'{h:.2f}%', ha='center')
    plt.tight_layout()
    plt.savefig(f'e:/InfromationSecurity/aes_project/{fname}')
    plt.close()


def plot_nonlinearity(std_val: float, dyn_val: float, fname: str = 'results/nonlinearity.png'):
    labels = ['Standard AES', 'Dynamic AES']
    vals = [std_val, dyn_val]
    plt.figure(figsize=(6,4))
    bars = plt.bar(labels, vals, color=[BLUE, ORANGE])
    plt.axhline(112, color='gray', linestyle='--', label='Reference 112')
    plt.ylabel('Nonlinearity')
    for bar in bars:
        h = bar.get_height()
        plt.text(bar.get_x()+bar.get_width()/2, h+1, f'{h:.2f}', ha='center')
    plt.legend()
    plt.tight_layout()
    plt.savefig(f'e:/InfromationSecurity/aes_project/{fname}')
    plt.close()


def plot_differential_uniformity(std_val: int, dyn_val: int, fname: str = 'results/differential_uniformity.png'):
    labels = ['Standard AES', 'Dynamic AES']
    vals = [std_val, dyn_val]
    plt.figure(figsize=(6,4))
    bars = plt.bar(labels, vals, color=[BLUE, ORANGE])
    plt.axhline(4, color='gray', linestyle='--', label='Reference 4')
    plt.ylabel('Differential Uniformity (max count)')
    for bar in bars:
        h = bar.get_height()
        plt.text(bar.get_x()+bar.get_width()/2, h+0.5, f'{h}', ha='center')
    plt.legend()
    plt.tight_layout()
    plt.savefig(f'e:/InfromationSecurity/aes_project/{fname}')
    plt.close()


def boxplot_avalanche(std_vals: List[float], dyn_vals: List[float], fname: str = 'results/avalanche_box.png'):
    plt.figure(figsize=(8,5))
    plt.boxplot([std_vals, dyn_vals], labels=['Standard', 'Dynamic'], patch_artist=True,
                boxprops=dict(facecolor=BLUE), medianprops=dict(color='white'))
    plt.ylabel('Avalanche Effect (%)')
    plt.tight_layout()
    plt.savefig(f'e:/InfromationSecurity/aes_project/{fname}')
    plt.close()


def line_throughput(iters: List[int], std_vals: List[float], dyn_vals: List[float], fname: str = 'results/throughput_line.png'):
    plt.figure(figsize=(8,5))
    plt.plot(iters, std_vals, color=BLUE, label='Standard AES')
    plt.plot(iters, dyn_vals, color=ORANGE, label='Dynamic AES')
    plt.xlabel('Iterations')
    plt.ylabel('Throughput (MB/s)')
    plt.legend()
    plt.tight_layout()
    plt.savefig(f'e:/InfromationSecurity/aes_project/{fname}')
    plt.close()


def sbox_heatmap(sbox: List[int], fname: str = 'results/sbox_heatmap.png'):
    arr = np.array(sbox, dtype=np.uint8).reshape(16,16)
    plt.figure(figsize=(6,6))
    plt.imshow(arr, cmap='viridis')
    plt.colorbar()
    plt.title('S-Box Heatmap (16x16)')
    plt.tight_layout()
    plt.savefig(f'e:/InfromationSecurity/aes_project/{fname}')
    plt.close()


def timing_breakdown(std_us: float, dyn_us: float, sbox_us: float, fname: str = 'results/timing_breakdown.png'):
    labels = ['Standard AES', 'Dynamic AES', 'S-Box Gen']
    vals = [std_us, dyn_us, sbox_us]
    plt.figure(figsize=(6,4))
    bars = plt.bar(labels, vals, color=[BLUE, ORANGE, 'gray'])
    plt.ylabel('Time per encrypt (µs)')
    for bar in bars:
        h = bar.get_height()
        plt.text(bar.get_x()+bar.get_width()/2, h+0.5, f'{h:.2f}', ha='center')
    plt.tight_layout()
    plt.savefig(f'e:/InfromationSecurity/aes_project/{fname}')
    plt.close()


if __name__ == '__main__':
    # quick demo
    plot_avalanche(49.8, 50.2)
    plot_nonlinearity(112, 115)
    plot_differential_uniformity(4, 6)
    boxplot_avalanche([49,50,51], [48,52,50])
    line_throughput([100,1000,5000],[10,12,13],[9,11,12])
    sbox_heatmap(list(range(256)))
    timing_breakdown(10.5, 12.3, 1.5)
    print('visualize demo saved to results/')
