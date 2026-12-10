#!/usr/bin/env python3
"""Encode and measure the complete, unchanged Big Buck Bunny trailer."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://download.blender.org/peach/trailer/trailer_1080p.mov'
RUNGS = [
    ('h264_1080p_6000k', 'libx264', 1920, 1080, 6000),
    ('h264_1080p_3000k', 'libx264', 1920, 1080, 3000),
    ('h264_720p_1500k', 'libx264', 1280, 720, 1500),
    ('h264_480p_800k', 'libx264', 854, 480, 800),
    ('av1_1080p_2000k', 'libsvtav1', 1920, 1080, 2000),
]


def sha256(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ffmpeg', default='ffmpeg')
    ap.add_argument('--ffprobe', default='ffprobe')
    ap.add_argument('--force', action='store_true', help='Re-encode existing outputs')
    args = ap.parse_args()
    ffmpeg = shutil.which(args.ffmpeg)
    ffprobe = shutil.which(args.ffprobe)
    if not ffmpeg or not ffprobe:
        ap.error('FFmpeg and ffprobe must be installed or supplied with their paths.')
    os.chdir(ROOT)
    for folder in ('source', 'encodes', 'results', 'logs', '.passes'):
        Path(folder).mkdir(exist_ok=True)
    commands_path = Path('logs/commands.txt')
    commands = commands_path.read_text().splitlines() if commands_path.exists() else []
    commands.append('# New run')

    def run(cmd, logfile=None):
        commands.append(shlex.join(map(str, cmd)))
        Path('logs/commands.txt').write_text('\n'.join(commands) + '\n')
        if logfile:
            with open(logfile, 'w') as f:
                subprocess.run(list(map(str, cmd)), stdout=f, stderr=subprocess.STDOUT, check=True)
        else:
            return subprocess.check_output(list(map(str, cmd)), text=True)

    def probe(path):
        cmd = [ffprobe, '-v', 'error', '-threads', '2']
        cmd += ['-show_streams', '-show_format', '-of', 'json', path]
        return json.loads(run(cmd))

    encoders = run([ffmpeg, '-hide_banner', '-encoders'])
    filters = run([ffmpeg, '-hide_banner', '-filters'])
    for required, listing in [('libx264', encoders), ('libsvtav1', encoders), ('libvmaf', filters)]:
        if required not in listing:
            raise RuntimeError(f'Missing capability: {required}')
    Path('logs/ffmpeg_version.txt').write_text(run([ffmpeg, '-version']))
    Path('logs/ffprobe_version.txt').write_text(run([ffprobe, '-version']))
    Path('logs/platform.txt').write_text(platform.platform() + '\n')
    src = Path('source/trailer_1080p.mov')
    if not src.exists():
        print('Downloading the licensed original...', flush=True)
        temporary = src.with_suffix('.download')
        urllib.request.urlretrieve(URL, temporary)
        temporary.replace(src)
    before = sha256(src)
    source_info = probe(src)
    Path('results/source_probe.json').write_text(json.dumps(source_info, indent=2) + '\n')
    sv = next(s for s in source_info['streams'] if s['codec_type'] == 'video')
    if (sv['width'], sv['height']) != (1920, 1080):
        raise RuntimeError('The source must be the official 1080p trailer.')
    frame_count = int(sv['nb_frames'])
    fps = sv['avg_frame_rate']
    duration = float(sv['duration'])
    Path('results/source_sha256.txt').write_text(f'{before}  {src.as_posix()}\n')
    Path('source/ATTRIBUTION.txt').write_text(
        'Big Buck Bunny — official trailer, © 2008 Blender Foundation.\n'
        'https://peach.blender.org/trailer-page/\n'
        f'Original download: {URL}\n'
        'License: Creative Commons Attribution 3.0 Unported\n'
        'https://creativecommons.org/licenses/by/3.0/\n'
        'Original file unchanged. Derivatives: video transcoding and resizing; audio omitted.\n')

    rows = []
    for name, codec, width, height, kbps in RUNGS:
        out = Path(f'encodes/{name}.mp4')
        temporary_out = out.with_name(out.stem + '.partial.mp4')
        print(f'Encoding {name}...', flush=True)
        common = [ffmpeg, '-hide_banner', '-nostdin', '-y', '-i', src,
                  '-map', '0:v:0', '-an', '-sn', '-dn',
                  '-vf', f'scale={width}:{height}:flags=lanczos,setsar=1,format=yuv420p',
                  '-c:v', codec, '-b:v', f'{kbps}k', '-g', '50', '-pix_fmt', 'yuv420p']
        if not out.exists() or args.force:
            if codec == 'libx264':
                opts = ['-preset', 'medium', '-threads', '4', '-maxrate', f'{2*kbps}k',
                        '-bufsize', f'{2*kbps}k', '-passlogfile', f'.passes/{name}']
                run(common + opts + ['-pass', '1', '-f', 'null', os.devnull], f'logs/{name}_pass1.txt')
                run(common + opts + ['-pass', '2', '-movflags', '+faststart', temporary_out], f'logs/{name}_encode.txt')
            else:
                opts = ['-preset', '6', '-svtav1-params', 'lp=4:undershoot-pct=0',
                        '-passlogfile', f'.passes/{name}']
                run(common + opts + ['-pass', '1', '-f', 'null', os.devnull], f'logs/{name}_pass1.txt')
                run(common + opts + ['-pass', '2', '-movflags', '+faststart', temporary_out], f'logs/{name}_encode.txt')
            temporary_out.replace(out)
        info = probe(out)
        Path(f'results/{name}_probe.json').write_text(json.dumps(info, indent=2) + '\n')
        v = next(s for s in info['streams'] if s['codec_type'] == 'video')
        assert int(v['nb_frames']) == frame_count, (name, 'frame count mismatch')
        assert v['avg_frame_rate'] == fps, (name, 'frame rate mismatch')
        assert abs(float(v['duration']) - duration) < 0.0001, (name, 'duration mismatch')
        assert (v['width'], v['height']) == (width, height)
        assert v['codec_name'] == ('h264' if codec == 'libx264' else 'av1')
        print(f'Measuring {name} ({frame_count} frames)...', flush=True)
        metrics_path = Path(f'results/{name}_vmaf.json')
        graph = (f'[0:v]scale=1920:1080:flags=bicubic,setsar=1,format=yuv420p,'
                 f'settb=AVTB,setpts=PTS-STARTPTS[d];'
                 f'[1:v]setsar=1,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[r];'
                 f'[d][r]libvmaf=model=version=vmaf_v0.6.1:feature=name=psnr:'
                 f'n_threads=4:n_subsample=1:log_fmt=json:log_path={metrics_path.as_posix()}:'
                 f'shortest=1:repeatlast=0')
        run([ffmpeg, '-hide_banner', '-nostdin', '-y', '-threads', '4', '-i', out,
             '-threads', '4', '-i', src, '-filter_complex_threads', '2',
             '-lavfi', graph, '-an', '-f', 'null', os.devnull], f'logs/{name}_metrics.txt')
        metrics = json.loads(metrics_path.read_text())
        assert len(metrics['frames']) == frame_count, (name, 'not every frame scored')
        pooled = metrics['pooled_metrics']
        packets = json.loads(run([ffprobe, '-v', 'error', '-select_streams', 'v:0',
                                  '-show_packets', '-show_entries', 'packet=size',
                                  '-of', 'json', out]))
        video_bytes = sum(int(p['size']) for p in packets['packets'])
        actual = video_bytes * 8 / duration / 1000
        row = dict(file=out.name, codec=v['codec_name'], width=width, height=height,
                   target_kbps=kbps, video_kbps=round(actual, 3),
                   target_error_pct=round(100*(actual/kbps-1), 3),
                   size_bytes=out.stat().st_size, duration_s=duration, frames=frame_count,
                   fps=fps, vmaf=round(pooled['vmaf']['mean'], 6),
                   psnr_y_db=round(pooled['psnr_y']['mean'], 6),
                   psnr_cb_db=round(pooled['psnr_cb']['mean'], 6),
                   psnr_cr_db=round(pooled['psnr_cr']['mean'], 6))
        rows.append(row)
        with open('results/results.csv', 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(rows)
        print(f"  {actual:.1f} kb/s | VMAF {row['vmaf']:.3f} | PSNR-Y {row['psnr_y_db']:.3f} dB", flush=True)

    assert sha256(src) == before, 'Original source changed!'
    Path('results/validation.json').write_text(json.dumps(dict(
        original_unchanged=True, source_sha256=before, source_video_frames=frame_count,
        frames_scored_per_encode=frame_count, frame_rate=fps,
        video_duration_s=duration, completed_encodes=len(rows), all_checks_passed=True), indent=2) + '\n')
    subprocess.run([sys.executable, 'scripts/plot.py'], check=True)
    print('Completed: five encodes, full-frame metrics, table and plot.', flush=True)


if __name__ == '__main__':
    main()
