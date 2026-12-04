#!/usr/bin/env python3
"""Closed-loop Stern autopilot for the native recomp (experimental).

Reads the per-frame state line (GA2_STATE_STREAM=1) and chooses inputs from P1 and enemy
positions instead of fixed frame windows.  State line format (see src/main.cpp):
  S x y lane state scroll0 scroll1 scroll2 scroll3 fraction | slot:handler:x:y:lane:state ...
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCKS = 6144           # infinite health + magic practice locks
UP, DOWN, RIGHT, LEFT = 32, 16, 64, 128
ATTACK, JUMP, MAGIC, START = 1, 2, 4, 256
SHADOW = 0x064E51      # slot+1 of every character body (enemy shadow)
STATE_MAGIC = 28
STATE_INACTIVE = 22    # corpse / not yet spawned: never moves
NOT_ENEMY = {SHADOW, 0x06F14E, 0x073F40}


class State:
    def __init__(self, line):
        head, _, tail = line.partition('|')
        v = head.split()
        self.x, self.y, self.lane, self.state = (int(t) for t in v[1:5])
        self.scroll = int(v[5])
        self.objs = {}
        for item in tail.split():
            slot, handler, x, y, lane, st = item.split(':')
            self.objs[int(slot)] = (int(handler, 16), int(x), int(y), int(lane), int(st))

    def enemies(self):
        out = []
        for slot, (handler, x, y, lane, st) in self.objs.items():
            shadow = self.objs.get(slot + 1)
            if (shadow and shadow[0] == SHADOW and handler not in NOT_ENEMY and st != STATE_INACTIVE
                    and slot % 2 == 0 and 100 <= lane < 262):
                out.append((slot, handler, x, y, lane, st))
        return out

    def visible(self):
        return [e for e in self.enemies() if 0 <= e[2] <= 300]


class Game:
    def __init__(self, exe=None, eeprom=None):
        candidates = [ROOT / 'build/native/ga2_boot.exe', ROOT / 'build/native/ga2_boot', ROOT / 'build/ga2_boot']
        executable = Path(exe).resolve() if exe else next((p for p in candidates if p.is_file()), candidates[0])
        settings = Path(eeprom).resolve() if eeprom else ROOT / 'build/ga2-settings.bin.txt'
        env = dict(os.environ, GA2_STATE_STREAM='1')
        self.p = subprocess.Popen([str(executable), '--play-stream', '--eeprom',
                                   str(settings)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, env=env, bufsize=0, cwd=ROOT)
        self.frame = 0

    def step(self, mask):
        self.p.stdin.write(f'{mask | LOCKS | 1024}\n'.encode())
        self.p.stdin.flush()
        line = self.p.stdout.readline().decode()
        self.frame += 1
        if not line.startswith('S '):
            raise RuntimeError(f'Native state stream stopped at frame {self.frame}: {line!r}')
        return State(line)

    def close(self):
        self.p.stdin.close()
        self.p.wait()


class Pilot:
    """Decides one input word per frame from the current state."""

    def __init__(self, use_magic=False, stall=240):
        self.use_magic = use_magic
        self.stall = stall
        self.last_magic = -10_000
        self.facing = RIGHT
        self.last_scroll = None
        self.still = 0
        self.jump_until = -1
        self.jump_done = False

    def decide(self, s, frame):
        if frame < 470:
            return START if 100 <= frame < 110 else ATTACK if 400 <= frame < 406 else 0
        if self.last_scroll is not None and s.scroll == self.last_scroll:
            self.still += 1
        else:
            self.still = 0
        self.last_scroll = s.scroll
        if frame <= self.jump_until:                      # committed ledge jump
            return RIGHT | JUMP
        if frame <= self.jump_until + 85:                 # keep moving right through the arc and landing
            return RIGHT
        if s.state == STATE_MAGIC:
            return 0
        # Ledge: scroll parked at 495.  Step to the back lane (<= 208), line up in X, then jump.
        if not self.jump_done and s.scroll == 495 and s.state in (0, 1, 10, 11):
            if s.lane <= 208 and 150 <= s.x <= 175:
                self.jump_until = frame + 7
                self.jump_done = True
                return RIGHT | JUMP
            mask = UP if s.lane > 208 else 0
            if s.x < 150:
                mask |= RIGHT
            elif s.x > 175:
                mask |= LEFT
            return mask
        foes = s.visible()
        pending = len(s.enemies()) - len(foes)
        # Stall breaker: scroll parked with enemies alive -> cast magic (infinite-magic practice lock).
        if self.use_magic and self.still >= self.stall and s.enemies() and s.state in (0, 1, 10, 11) \
                and frame - self.last_magic > 240:
            self.last_magic = frame
            return MAGIC
        if not foes:
            if pending:
                return 0                                  # let off-screen enemies walk in
            self.facing = RIGHT
            return RIGHT
        px, pl = s.x, s.lane
        slot, handler, ex, ey, el, est = min(foes, key=lambda e: abs(e[2] - px) + 2 * abs(e[4] - pl))
        dx, dl = ex - px, el - pl
        mask = 0
        if abs(dl) > 8:
            mask |= UP if dl < 0 else DOWN
        reach = 48
        if abs(dx) > reach:
            mask |= RIGHT if dx > 0 else LEFT
        else:
            want = RIGHT if dx >= 0 else LEFT
            if self.facing != want:
                mask |= want                              # turn toward the enemy
            elif abs(dl) <= 10 and frame % 4 < 2:
                mask |= ATTACK
        if mask & (RIGHT | LEFT):
            self.facing = mask & (RIGHT | LEFT)
        return mask


def run(max_frames=20000, use_magic=False, report=500, quiet=False):
    g, pilot = Game(), Pilot(use_magic)
    s = g.step(0)
    log = []
    prev_scroll = 0
    for f in range(1, max_frames):
        s = g.step(pilot.decide(s, f))
        if f % report == 0:
            foes = s.enemies()
            log.append((f, s.x, s.y, s.lane, s.state, s.scroll, len(foes)))
            if not quiet:
                print(f'frame {f:6d} x={s.x:4d} y={s.y:4d} lane={s.lane:4d} state={s.state:3d} '
                      f'scroll={s.scroll:4d} enemies={len(foes)}')
    g.close()
    return log


if __name__ == '__main__':
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 6000, use_magic='--magic' in sys.argv)
