#!/usr/bin/env python3
"""Render the measured video bitrate versus VMAF curve."""
import csv
import os
from pathlib import Path
root = Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR', str(root / '.cache/matplotlib'))
os.environ.setdefault('XDG_CACHE_HOME', str(root / '.cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

with open(root / 'results/results.csv', newline='') as f:
    rows = list(csv.DictReader(f))
if len(rows) != 5 or sum(r['codec'] == 'h264' for r in rows) != 4:
    raise RuntimeError('Les cinq mesures doivent être présentes avant de tracer la courbe.')
fig, ax = plt.subplots(figsize=(10.5, 6), constrained_layout=True)
fig.set_facecolor('#f8fafc')
ax.set_facecolor('white')
h264 = sorted((r for r in rows if r['codec'] == 'h264'), key=lambda r: float(r['video_kbps']))
ax.plot([float(r['video_kbps']) / 1000 for r in h264],
        [float(r['vmaf']) for r in h264], 'o-', color='#2563eb',
        linewidth=2, markersize=8, label='H.264 / libx264 — 4 paliers')
for r in rows:
    x, y = float(r['video_kbps']) / 1000, float(r['vmaf'])
    if r['codec'] == 'av1':
        ax.scatter([x], [y], marker='D', s=95, color='#d97706', zorder=5,
                   label='AV1 / SVT-AV1 — 1080p, cible 2 Mbit/s')
    offset = (10, -32) if r['codec'] == 'av1' else (8, 10)
    ax.annotate(f"{r['height']}p · {x:.2f} Mbit/s\nVMAF {y:.2f}", (x, y),
                xytext=offset, textcoords='offset points', fontsize=9,
                color='#92400e' if r['codec'] == 'av1' else '#1e3a8a')
ax.set_title('Débit et qualité : H.264 et AV1', loc='left', fontsize=20, weight='bold', pad=25)
ax.text(0, 1.025, 'Big Buck Bunny — bande-annonce complète · 1080p · modèle VMAF v0.6.1',
        transform=ax.transAxes, fontsize=10, color='#475569')
ax.set_xlabel('Débit vidéo réellement mesuré (Mbit/s)', labelpad=12)
ax.set_ylabel('VMAF moyen (0–100)', labelpad=12)
ys = [float(r['vmaf']) for r in rows]
ax.set_ylim(max(0, min(ys)-5), 100)
ax.set_xlim(0, max(float(r['video_kbps'])/1000 for r in rows) * 1.25)
ax.grid(alpha=.18)
ax.spines[['top', 'right']].set_visible(False)
ax.legend(loc='lower right', framealpha=.95)
fig.savefig(root / 'results/rate_vs_vmaf.png', dpi=180)
fig.savefig(root / 'results/rate_vs_vmaf.svg')
header = '| Fichier | Résolution | Cible (kbit/s) | Débit vidéo (kbit/s) | Taille (Mo) | VMAF | PSNR-Y (dB) |\n'
table = header + '|---|---:|---:|---:|---:|---:|---:|\n'
for r in rows:
    table += (f"| {r['file']} | {r['width']}×{r['height']} | {r['target_kbps']} | "
              f"{float(r['video_kbps']):.1f} | {int(r['size_bytes'])/1e6:.2f} | "
              f"{float(r['vmaf']):.3f} | {float(r['psnr_y_db']):.3f} |\n")
(root / 'results/results.md').write_text(table)
