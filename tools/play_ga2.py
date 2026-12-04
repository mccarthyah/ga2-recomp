#!/usr/bin/env python3
"""Serve a browser display and P1 controls for the native GA2 build."""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
PAGE = Path(__file__).with_name('play_ga2.html')
PPM_HEADERS = {f'P6\n{width} 224\n255\n'.encode(): width for width in (320, 416)}
PPM_HEADER_SIZE = len(next(iter(PPM_HEADERS)))



def default_exe():
    if os.name == 'nt':
        return ROOT / 'build/native/ga2_boot.exe'
    make_exe = ROOT / 'build/ga2_boot'
    return make_exe if make_exe.is_file() else ROOT / 'build/native/ga2_boot'


class Guest:
    def __init__(self, eeprom, exe, *, environment=None, state_stream=False):
        self.environment = environment
        self.state_stream = state_stream
        self.state_line = None
        self.eeprom = eeprom
        self.exe = exe
        self.process = None
        self.errors = None

    def step(self, mask):
        pads = (mask,) if isinstance(mask, int) else mask
        acknowledge = bool(pads[0] & 1024)
        if self.process is None:
            self.errors = tempfile.TemporaryFile()
            try:
                self.process = subprocess.Popen(
                    [str(self.exe), '--play-stream', '--eeprom', str(self.eeprom)],
                    cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.errors,
                    env=self.environment)
            except OSError:
                self.close()
                raise
        try:
            self.process.stdin.write((','.join(map(str, pads)) + '\n').encode('ascii'))
            self.process.stdin.flush()
            if self.state_stream:
                self.state_line = self.process.stdout.readline().decode('ascii')
                if not self.state_line.startswith('S '):
                    raise RuntimeError('Missing guest state line')
                if acknowledge:
                    return None
            if acknowledge:
                if self.process.stdout.read(1) != b'\n':
                    raise RuntimeError('Missing replay acknowledgement')
                return None
            width = PPM_HEADERS.get(self.process.stdout.read(PPM_HEADER_SIZE))
            if width is None:
                raise RuntimeError('Missing frame header')
            size = width * 224 * 3
            pixels = self.process.stdout.read(size)
            if len(pixels) != size:
                raise RuntimeError('Incomplete video frame')
            return width, pixels
        except (OSError, RuntimeError) as error:
            try:
                code = self.process.wait(timeout=0.25)
                self.errors.seek(0)
                detail = self.errors.read(4096).decode(errors='replace').strip()
                message = detail or f'Native game exited (code {code}).'
            except subprocess.TimeoutExpired:
                message = f'Native frame stream failed: {error}.'
            finally:
                self.close()
            print(message, file=sys.stderr, flush=True)
            raise RuntimeError(message) from error

    def close(self):
        process, self.process = self.process, None
        if process is not None:
            for pipe in (process.stdin, process.stdout):
                try:
                    pipe.close()
                except OSError:
                    pass  # A failed Windows subprocess can leave a dead pipe.
            if process.poll() is None:
                process.terminate()
            process.wait()
        if self.errors is not None:
            self.errors.close()
            self.errors = None


class PlayServer(HTTPServer):
    def handle_error(self, request, client_address):
        # Browsers cancel requests on reload/navigation. Only suppress socket
        # disconnects here; native subprocess errors are handled in do_POST.
        if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code='-', size='-'):
        if self.path != '/frame' or str(code) != '200':
            super().log_request(code, size)

    def send_data(self, status, content_type, data, *, width=None):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        if width is not None:
            self.send_header('X-GA2-Width', str(width))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/':
            self.send_data(200, 'text/html; charset=utf-8', PAGE.read_bytes())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path not in ('/frame', '/boot', '/practice/save', '/practice/retry', '/replay/export'):
            self.send_error(404)
            return
        # A cross-site form cannot set this header, and no CORS access is granted.
        if self.headers.get('X-GA2-Frame') != '1':
            self.send_error(403)
            return
        length = self.headers.get('Content-Length', '')
        if length not in ('1', '2', '3', '4'):
            self.send_error(400, 'Invalid input size')
            return
        data = self.rfile.read(int(length))
        if not data.isdigit() or int(data) > 7167 or int(data) & 1024:
            self.send_error(400, 'Invalid input mask')
            return
        if self.path == '/replay/export':
            inputs = self.server.inputs
            if self.server.guest.process is None or not 0 < len(inputs) <= 100000:
                self.send_data(409, 'text/plain', b'No live replay to export, or the 100,000-frame limit was exceeded.')
                return
            replay = {'format': 1, 'seed': 0, 'source': 'browser-recording',
                      'completed_frames': len(inputs), 'inputs': inputs}
            self.send_data(200, 'application/json', json.dumps(replay).encode())
            return
        if self.path == '/practice/save':
            inputs = self.server.inputs
            if self.server.guest.process is None or not 0 < len(inputs) <= 100000:
                self.send_error(409, 'No live replayable frame to mark')
                return
            self.server.checkpoint = tuple(inputs)
            self.send_data(200, 'text/plain', str(len(inputs)).encode())
            return
        if self.path == '/practice/retry':
            checkpoint = self.server.checkpoint
            if not checkpoint:
                self.send_error(409, 'No practice checkpoint')
                return
            self.server.guest.close()
            self.server.inputs.clear()
            for index, saved_mask in enumerate(checkpoint):
                self.server.inputs.append(saved_mask)
                try:
                    frame = self.server.guest.step(saved_mask | (1024 if index + 1 < len(checkpoint) else 0))
                except (OSError, RuntimeError) as error:
                    self.send_failure(error)
                    return
            width, pixels = frame
            self.send_data(200, 'application/octet-stream', pixels, width=width)
            return
        if self.path == '/boot':
            self.server.inputs.clear()
        mask = int(data)
        steps = self.headers.get('X-GA2-Speed', '1') if self.path == '/frame' else '1'
        if steps not in ('1', '2', '3'):
            self.send_error(400, 'Speed must be 1, 2, or 3')
            return
        steps = int(steps)
        try:
            if self.path == '/boot':
                self.server.guest.close()
            for index in range(steps):
                if len(self.server.inputs) < 100001:
                    self.server.inputs.append(mask)
                frame = self.server.guest.step(mask | (1024 if index + 1 < steps else 0))
            width, pixels = frame
        except (OSError, RuntimeError) as error:
            self.send_failure(error)
            return
        self.send_data(200, 'application/octet-stream', pixels, width=width)


    def send_failure(self, error):
        inputs = self.server.inputs
        replay = {'seed': 0, 'source': 'browser', 'guest_error': str(error),
                  'completed_frames': len(inputs) - 1, 'inputs': inputs} if len(inputs) <= 100000 else None
        data = json.dumps({'error': str(error), 'replay': replay}).encode()
        self.send_data(503, 'application/json; charset=utf-8', data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path, help='128-byte initialized MAME settings dump')
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    eeprom = args.eeprom.resolve()
    if not eeprom.is_file() or eeprom.stat().st_size != 128:
        parser.error('EEPROM dump must be exactly 128 bytes')
    exe = args.exe.resolve()
    for path in (exe, ROOT / 'build/roms/ga2_tiles.bin', ROOT / 'build/roms/ga2_sprites.bin'):
        if not path.is_file():
            parser.error(f'{path} is missing; build and prepare the ROMs first (see README)')
    guest = Guest(eeprom, exe)
    try:
        with PlayServer((args.host, args.port), Handler) as server:
            server.guest = guest
            server.inputs = []
            server.checkpoint = None
            print(f'GA2 running at http://{args.host}:{server.server_port}', flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        guest.close()


if __name__ == '__main__':
    main()
