#!/usr/bin/env python3
"""Fast Scene 1 route: existing practice route -> closed-loop ledge jump -> existing waterfall-zone inputs.

Writes the exact per-frame input words to a file that can be replayed open-loop:
    build/ga2_boot --play-stream --eeprom ga2-settings.bin.txt < hybrid-fast.masks > /dev/null
Milestones (frame numbers) are printed.  Requires build/ga2_boot (make).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autopilot as ap
from stress_native_play import practice_clear_route


def build(out_path, max_frames=20000):
    route = list(practice_clear_route(8000))
    g, pilot = ap.Game(), ap.Pilot(False)
    s = g.step(0)
    masks, ms, phase = [0 | ap.LOCKS | 1024], {}, 'route'
    for f in range(1, max_frames):
        if phase == 'route':
            mask = route[f] & ~6144
            if s.scroll == 495 and s.state in (0, 1, 10, 11):       # parked at the rock, controllable
                phase, ms['handoff'] = 'ledge', f
        if phase == 'ledge':
            mask = pilot.decide(s, f)
            if pilot.jump_done:
                ms.setdefault('jump', f)
            if 'jump' in ms and f > ms['jump'] + 3 and s.scroll < 100:   # scroll reset = new section
                phase, ms['section2'] = 'falls', f
        if phase == 'falls':
            k = f - ms['section2']
            mask = ap.RIGHT | (ap.MAGIC if k % 240 < 10 else ap.ATTACK if k % 22 < 8 else 0)
            if s.scroll >= 480:
                ms.setdefault('reach488', f)
            if 'reach488' in ms and s.scroll < 100:
                ms['section3'] = f
                break
        masks.append(mask | ap.LOCKS | 1024)
        s = g.step(mask)
    g.close()
    Path(out_path).write_text(''.join(f'{m}\n' for m in masks))
    return ms, len(masks)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'hybrid-fast.masks'
    milestones, n = build(out)
    print('milestones:', milestones, '| wrote', n, 'frames to', out)
