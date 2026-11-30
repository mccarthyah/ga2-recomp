#!/usr/bin/env python3
"""Play deterministic GA2 scripts live in a browser, without recording video."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import struct
from threading import BoundedSemaphore
import time
import zlib

from play_ga2 import Guest, default_exe
from find_go_prompt import AUTO_GO_FINAL_FRAME, SCENE2_GO_FRAMES, CaveSteering, auto_cave_steering, scene2_route
from probe_four_player import four_player_route
from stress_native_play import PLAYER_CLEAR_FRAMES, player_clear_route, player_magic_route, practice_clear_route


PAGE = Path(__file__).with_suffix('.html')


def recorded_route(name, frames):
    runs = json.loads((PAGE.parent / 'replays' / f'{name}.json').read_text(encoding='utf-8'))
    if sum(count for _, count in runs) != frames:
        raise RuntimeError('Recorded replay length does not match')
    for mask, count in runs:
        for _ in range(count):
            yield (mask,)


ROUTES = {
    '/replay/stern-scene2-go': (lambda count: ((mask,) for mask in scene2_route(count)), SCENE2_GO_FRAMES),
    '/replay/stern-auto-go': (lambda count: ((mask,) for mask in practice_clear_route(count)), AUTO_GO_FINAL_FRAME + 1),
    '/replay/stern-go': (lambda count: ((mask,) for mask in player_clear_route(count)), 34329),
    '/replay/stern-magic': (lambda count: ((mask,) for mask in player_magic_route(count)), PLAYER_CLEAR_FRAMES),
    '/replay/stern-player-clear': (lambda count: ((mask,) for mask in player_clear_route(count)), PLAYER_CLEAR_FRAMES),
    '/replay/stern-platform': (lambda count: recorded_route('stern-platform', count), 4704),
    '/replay/stern-into-screen': (lambda count: recorded_route('stern-into-screen', count), 14179),
    '/replay/four-player': (four_player_route, 6501),
    '/replay/stern-jumps': (lambda count: ((mask,) for mask in practice_clear_route(count, forward_jumps=True)), 61801),
    '/replay/stern': (lambda count: ((mask,) for mask in practice_clear_route(count)), 59501),
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def chunk(self, data):
        self.wfile.write(f'{len(data):x}\r\n'.encode() + data + b'\r\n')

    def do_GET(self):
        if self.path == '/':
            page = PAGE.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(page)))
            self.end_headers()
            self.wfile.write(page)
            return
        if self.path not in ROUTES:
            self.send_error(404)
            return
        if not self.server.slots.acquire(blocking=False):
            self.send_error(503, 'All replay slots are busy; try again shortly')
            return
        guest = Guest(self.server.eeprom, self.server.exe)
        try:
            self.connection.settimeout(10)
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Cache-Control', 'no-store, no-transform')
            self.send_header('Transfer-Encoding', 'chunked')
            self.send_header('X-Accel-Buffering', 'no')
            self.end_headers()
            route, total = ROUTES[self.path]
            steering = CaveSteering() if self.path == "/replay/stern-go" else None
            if self.path == "/replay/stern-auto-go":
                steering = auto_cave_steering()
            if self.path == '/replay/stern-scene2-go':
                start = PLAYER_CLEAR_FRAMES - 1
                steering = CaveSteering(start, 24, start % 24, follow_right=True)
            next_frame = time.monotonic()
            try:
                for i, (first, *rest) in enumerate(route(total)):
                    draw = i % 2 == 0 or i == total - 1
                    if steering is not None:
                        first = steering.input(i, first)
                    frame = guest.step((first | (0 if draw else 1024), *rest))
                    if frame is None:
                        continue
                    width, pixels = frame
                    if steering is not None:
                        steering.observe(i, width, pixels)
                    if steering is not None and i == total - 1 and steering.trigger_frame is None:
                        raise RuntimeError('The replay never saw GO Up at the cave entrance.')
                    if (steering is not None and steering.follow_right and i == total - 1
                            and steering.right_frame is None):
                        raise RuntimeError('The replay never saw GO Right inside the cave.')
                    payload = zlib.compress(pixels, level=1)
                    self.chunk(struct.pack('>IHI', i, width, len(payload)) + payload)
                    next_frame = max(next_frame + 1 / 30, time.monotonic())
                    time.sleep(max(0, next_frame - time.monotonic()))
            except RuntimeError as error:
                payload = str(error).encode('utf-8')
                self.chunk(struct.pack('>IHI', i, 0, len(payload)) + payload)
            self.chunk(b'')
        except (OSError, TimeoutError):
            pass  # Browser stopped watching or disconnected.
        finally:
            guest.close()
            self.server.slots.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8766)
    args = parser.parse_args()
    if not args.eeprom.is_file() or args.eeprom.stat().st_size != 128 or not args.exe.is_file():
        parser.error('Expected a 128-byte EEPROM dump and a built native executable')
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        server.eeprom, server.exe = args.eeprom.resolve(), args.exe.resolve()
        server.slots = BoundedSemaphore(2)
        print(f'Live GA2 replay at http://{args.host}:{args.port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
