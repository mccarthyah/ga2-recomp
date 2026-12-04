#!/usr/bin/env python3
"""Build static browser assets and a checked catalog of recorded replay legs."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'build/site'
ROWS = [
    ('solo/stern','Stern'), ('solo/dora','Dora'), ('solo/goah','Goah'), ('solo/trix','Trix'),
    ('pairs/12','Stern + Dora'), ('pairs/13','Stern + Goah'), ('pairs/14','Stern + Trix'),
    ('pairs/23','Dora + Goah'), ('pairs/24','Dora + Trix'), ('pairs/34','Goah + Trix'),
    ('trios/123','Stern + Dora + Goah'), ('trios/124','Stern + Dora + Trix'),
    ('trios/134','Stern + Goah + Trix'), ('trios/234','Dora + Goah + Trix'), ('quartet','All four'),
]

def frame(path):
    with path.open('rb') as f: header = f.read(21)
    if len(header) != 21 or header[:17] != b'GA2-WORLD-STATE-2': raise ValueError(f'Invalid checkpoint: {path}')
    return int.from_bytes(header[17:], 'little')

def catalog(output):
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for directory, label in ROWS:
        folder = ROOT / 'playtest-checkpoints' / directory
        if directory == 'solo/goah': start, inputs = 'scene5-ship.state', 'scene5-ship-to-fin-inputs.txt'
        elif directory == 'trios/234': start, inputs = 'scene5-final-approach.state', 'scene5-finish-inputs.txt'
        else: start, inputs = 'scene5-arena.state', 'scene5-finish-inputs.txt'
        begin, final, stream = folder / start, folder / 'scene5-fin.state', folder / inputs
        with stream.open(encoding='ascii') as lines:
            frames = sum(1 for _ in lines)
        if frame(final) - frame(begin) != frames: raise ValueError(f'Replay length mismatch: {directory}')
        dest = output / directory
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(begin, dest / 'start.state')
        shutil.copy2(stream, dest / 'inputs.txt')
        rows.append({'id': directory, 'label': label, 'startFrame': frame(begin), 'endFrame': frame(final),
                     'state': f'replays/{directory}/start.state', 'inputs': f'replays/{directory}/inputs.txt',
                     'endSha256': hashlib.sha256(final.read_bytes()).hexdigest(),
                     'note': 'Native Continue from Dora; locks active for Goah.' if directory == 'solo/goah'
                     else 'Goah joined at the Stage 5 opening; not a boot-to-Fin quartet run.' if directory == 'quartet'
                     else 'Goah joined at the Stage 5 opening.' if directory == 'trios/123' else 'Final recorded Stage 5 leg; practice locks were active.'})
    # Longer routes are concatenations of recorded segments, never invented inputs.
    extras = [
        ('solo/goah-long', 'Goah · Continue to Fin', 'solo/goah', ROOT / 'playtest-checkpoints/solo/dora/scene5-title.state',
         ['scene5-continue-inputs.txt', 'scene5-opening-to-ship-inputs.txt', 'scene5-ship-to-fin-inputs.txt'],
         'Dora expires with health lock off; Goah is selected via native Continue. Goah clears with practice locks.'),
        ('trios/123-long', 'Stern + Dora + Goah · opening to Fin', 'trios/123', None,
         ['scene5-opening-to-arena-inputs.txt', 'scene5-finish-inputs.txt'],
         'Goah joined at the Stage 5 opening; not a continuous trio run from boot.'),
        ('trios/234-long', 'Dora + Goah + Trix · storage to Fin', 'trios/234', 'scene5-storage-hall.state',
         ['scene5-storage-to-transition-inputs.txt', 'scene5-transition-to-arena-boss-inputs.txt',
          'scene5-arena-to-ship-inputs.txt', 'scene5-ship-to-final-approach-inputs.txt', 'scene5-finish-inputs.txt'],
         'Begins at the recorded Stage 5 storage checkpoint; practice locks active.'),
        ('quartet-long', 'All four · opening to Fin', 'quartet', None,
         ['scene5-opening-to-arena-inputs.txt', 'scene5-finish-inputs.txt'],
         'Goah joined at the Stage 5 opening; not a continuous four-player run from boot.'),
    ]
    for identity, label, directory, start_name, inputs, note in extras:
        folder = ROOT / 'playtest-checkpoints' / directory
        begin = start_name if isinstance(start_name, Path) else folder / (start_name or 'scene5-opening.state')
        final = folder / 'scene5-fin.state'
        dest = output / identity
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(begin, dest / 'start.state')
        count = 0
        with (dest / 'inputs.txt').open('wb') as target:
            for name in inputs:
                source = folder / name
                with source.open('rb') as data:
                    for line in data:
                        if not line.endswith(b'\n'): raise ValueError(f'Incomplete input line: {source}')
                        target.write(line)
                        count += 1
        if frame(final) - frame(begin) != count: raise ValueError(f'Long replay length mismatch: {identity}')
        rows.append({'id': identity, 'label': label, 'startFrame': frame(begin), 'endFrame': frame(final),
                     'state': f'replays/{identity}/start.state', 'inputs': f'replays/{identity}/inputs.txt',
                     'endSha256': hashlib.sha256(final.read_bytes()).hexdigest(), 'note': note})
    return rows

def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--emxx', default='em++', help='Emscripten C++ compiler')
    p.add_argument('--assets-only', action='store_true')
    a = p.parse_args()
    # A clean deploy directory prevents stale or manually copied ROM files from
    # leaking into the Pages artifact. Assets-only is for local UI iteration.
    if not a.assets_only and OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    for file in ('index.html', 'style.css', 'app.js', 'worker.js', 'rom.js'):
        shutil.copy2(ROOT / 'web' / file, OUT / file)
    shutil.copy2(ROOT / 'tools/ga2_manifest.json', OUT / 'manifest.json')
    shutil.copy2(ROOT / 'ga2-settings.bin.txt', OUT / 'settings.bin')
    (OUT / 'replays.json').write_text(json.dumps(catalog(OUT / 'replays'), indent=2) + '\n')
    if a.assets_only: return
    # The translated program is generated locally, never shipped as a raw ROM.
    subprocess.run([sys.executable, 'tools/recompile.py', 'ga2.zip', 'build/web-lift.cpp', '--partitioned', '--image', 'build/web-program.bin'], cwd=ROOT, check=True)
    subprocess.run([sys.executable, 'tools/lift_v25_startup.py', 'ga2.zip', 'build/v25_startup.h'], cwd=ROOT, check=True)
    base = [a.emxx, '-std=c++20', '-fexceptions', '-Isrc', '-Ibuild']
    for src, obj, opt in [('build/web-lift.cpp', 'build/web-lift.o', '-O0'), ('web/runtime.cpp', 'build/web-runtime.o', '-O1')]:
        subprocess.run(base + [opt, '-c', src, '-o', obj], cwd=ROOT, check=True)
    exports = ['ga2_init','ga2_boot','ga2_load','ga2_save','ga2_step','ga2_render','ga2_width','ga2_frame_number','ga2_error','ga2_pc']
    subprocess.run([a.emxx, '-O0', '-fexceptions', 'build/web-runtime.o', 'build/web-lift.o',
                    '-sEXPORTED_FUNCTIONS=' + json.dumps(['_' + n for n in exports]),
                    '-sEXPORTED_RUNTIME_METHODS=["FS","UTF8ToString","HEAPU8"]', '-sMODULARIZE=1', '-sEXPORT_NAME=createGA2',
                    '-sALLOW_MEMORY_GROWTH=1', '-sENVIRONMENT=web,worker,node', '-sNO_EXIT_RUNTIME=1',
                    '-sINVOKE_RUN=0', '-o', str(OUT / 'ga2.js')], cwd=ROOT, check=True)
    print(f'Built {OUT}; generated code is ROM-derived. Review distribution rights before deployment.')
if __name__ == '__main__': main()
