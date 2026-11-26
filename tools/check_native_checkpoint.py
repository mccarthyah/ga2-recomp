#!/usr/bin/env python3
"""Run the native boot against the local EEPROM capture and check its stop PC."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from play_ga2 import default_exe


def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path, help='128-byte settings dump from MAME')
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--coin-test', action='store_true', help='verify the scripted coin/Start path')
    args = parser.parse_args()
    plan = json.loads(Path(__file__).with_name('boot_checkpoints.json').read_text(encoding='utf-8'))
    command = [str(args.exe.resolve()), '--eeprom', str(args.eeprom.resolve())]
    if args.coin_test:
        plan = plan['coin_test']
        command.append('--coin-test')
    try:
        result = subprocess.run(command,
                                cwd=root, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f'native run failed: {error}\n')
    print(result.stdout, end='')
    print(result.stderr, end='', file=sys.stderr)
    observed = re.search(r'^Stopped at 0x([0-9a-f]+):', result.stdout, re.MULTILINE)
    count = re.search(r'^Executed ([0-9]+) native V60 operations$', result.stdout, re.MULTILINE)
    if (result.returncode or not observed or not count
            or int(observed[1], 16) != int(plan['candidate'], 16)
            or int(count[1]) != plan['native_instructions']):
        parser.exit(1, f"expected native stop 0x{plan['candidate']} after {plan['native_instructions']} instructions\n")
    print(f"Native checkpoint verified: 0x{plan['candidate']}")


if __name__ == '__main__':
    main()
