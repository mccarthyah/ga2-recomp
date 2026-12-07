#!/usr/bin/env python3
"""Replay recorded combat inputs that previously hit untranslated guest jumps."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'tests/gameplay_regressions.json'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def verify_inputs(manifest):
    streams = {}
    for case in manifest['cases']:
        name = case['name']
        if name in streams:
            raise ValueError(f'Duplicate regression name: {name}')
        data = (ROOT / case.get('inputs', manifest['inputs'])).read_bytes()
        if sha256(data) != case.get('inputs_sha256', manifest['inputs_sha256']):
            raise ValueError(f'{name}: input hash mismatch')
        lines = data.splitlines()
        if len(lines) != manifest['frames'] or not data.endswith(b'\n'):
            raise ValueError(f'{name}: input count mismatch')
        for line in lines:
            if not line.isdigit() or int(line) > 32767 or not int(line) & 1024:
                raise ValueError(f'{name}: expected valid P1 inputs with rendering suppressed')
        state = (ROOT / case['checkpoint']).read_bytes()
        if sha256(state) != case['checkpoint_sha256']:
            raise ValueError(f'{name}: checkpoint hash mismatch')
        if state[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(state[17:21], 'little') != case['start_frame']:
            raise ValueError(f'{name}: checkpoint frame mismatch')
        streams[name] = data
    return streams


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=ROOT / 'build/ga2_boot')
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    inputs = verify_inputs(manifest)
    # Ignore unrelated diagnostic environment variables inherited from the shell.
    base_env = {key: value for key, value in os.environ.items() if not key.startswith('GA2_')}
    with tempfile.TemporaryDirectory(prefix='ga2-combat-regressions-') as temp:
        for case in manifest['cases']:
            end = Path(temp) / 'end.state'
            end.unlink(missing_ok=True)
            env = dict(base_env, GA2_LOAD_STATE=str(ROOT / case['checkpoint']),
                       GA2_SAVE_STATE=str(end), GA2_SAVE_AFTER=str(case['start_frame'] + manifest['frames']),
                       GA2_TRACE_DISPATCH='1')
            result = subprocess.run([str(args.exe.resolve()), '--play-stream', '--eeprom', str(ROOT / 'ga2-settings.bin.txt')],
                                    cwd=ROOT, env=env, input=inputs[case['name']], capture_output=True, timeout=180)
            if result.returncode != 0 or result.stdout != b'\n' * manifest['frames']:
                raise RuntimeError(f"{case['name']}: stopped after {len(result.stdout)} frames (exit {result.returncode}):\n"
                                   + result.stderr.decode(errors='replace')[-6000:])
            dispatches = set(result.stderr.decode(errors='replace').splitlines())
            missing = set(case['dispatches']) - dispatches
            if missing:
                raise RuntimeError(f"{case['name']}: expected dispatches not observed: {sorted(missing)}")
            if not end.is_file() or sha256(end.read_bytes()) != case['end_sha256']:
                raise RuntimeError(f"{case['name']}: final checkpoint mismatch")
            print(f"{case['name']}: {manifest['frames']} frames, expected dispatches and checkpoint verified", flush=True)


if __name__ == '__main__':
    main()
