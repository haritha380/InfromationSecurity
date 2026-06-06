"""Serve the AES comparison dashboard locally.

Run:
    python serve_frontend.py
Then open:
    http://127.0.0.1:8000/frontend/
"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import json
import os
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

STATE_LOCK = threading.Lock()
TEST_STATE = {
    'run_id': 0,
    'running': False,
    'exit_code': None,
    'started_at': None,
    'finished_at': None,
    'logs': [],
}


def _snapshot_state(log_limit: int | None = None):
    with STATE_LOCK:
        logs = TEST_STATE['logs']
        if log_limit is not None and log_limit >= 0:
            logs = logs[-log_limit:]
        return {
            'run_id': TEST_STATE['run_id'],
            'running': TEST_STATE['running'],
            'exit_code': TEST_STATE['exit_code'],
            'started_at': TEST_STATE['started_at'],
            'finished_at': TEST_STATE['finished_at'],
            'logs': list(logs),
        }


def _append_log(line: str):
    with STATE_LOCK:
        TEST_STATE['logs'].append(line.rstrip('\n'))
        if len(TEST_STATE['logs']) > 2000:
            TEST_STATE['logs'] = TEST_STATE['logs'][-2000:]


def _run_tests_worker():
    tests_path = ROOT / 'tests.py'
    main_path = ROOT / 'main.py'
    try:
        proc = subprocess.Popen(
            [sys.executable, str(tests_path)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
    except Exception as exc:
        _append_log(f'ERROR: Failed to start tests: {exc}')
        with STATE_LOCK:
            TEST_STATE['running'] = False
            TEST_STATE['exit_code'] = -1
            TEST_STATE['finished_at'] = time.time()
        return

    with proc.stdout:
        for line in proc.stdout:
            _append_log(line)

    exit_code = proc.wait()
    if exit_code == 0:
        _append_log('TEST RUN COMPLETED: PASS')
        _append_log('Regenerating summary and plots...')
        try:
            regen_proc = subprocess.Popen(
                [sys.executable, str(main_path)],
                cwd=str(ROOT),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
        except Exception as exc:
            _append_log(f'ERROR: Failed to start summary regeneration: {exc}')
            exit_code = -2
        else:
            with regen_proc.stdout:
                for line in regen_proc.stdout:
                    _append_log(f'[main] {line}')

            regen_exit_code = regen_proc.wait()
            if regen_exit_code == 0:
                _append_log('SUMMARY REGENERATION COMPLETED: PASS')
            else:
                _append_log(f'SUMMARY REGENERATION COMPLETED: FAIL (exit code {regen_exit_code})')
                exit_code = regen_exit_code
    else:
        _append_log(f'TEST RUN COMPLETED: FAIL (exit code {exit_code})')

    with STATE_LOCK:
        TEST_STATE['running'] = False
        TEST_STATE['exit_code'] = exit_code
        TEST_STATE['finished_at'] = time.time()


def start_test_run():
    with STATE_LOCK:
        if TEST_STATE['running']:
            return False
        TEST_STATE['run_id'] += 1
        TEST_STATE['running'] = True
        TEST_STATE['exit_code'] = None
        TEST_STATE['started_at'] = time.time()
        TEST_STATE['finished_at'] = None
        TEST_STATE['logs'] = ['Starting tests...']

    thread = threading.Thread(target=_run_tests_worker, daemon=True)
    thread.start()
    return True


class DashboardHandler(SimpleHTTPRequestHandler):
    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle_tests_status(self, query):
        log_limit = None
        tail = query.get('tail', [None])[0]
        if tail is not None:
            try:
                log_limit = max(0, int(tail))
            except ValueError:
                log_limit = None
        payload = _snapshot_state(log_limit=log_limit)
        self._send_json(payload, status=200)

    def _handle_tests_run(self):
        started = start_test_run()
        payload = _snapshot_state()
        self._send_json(payload, status=202 if started else 409)

    def _handle_tests_events(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Connection', 'keep-alive')
        self.end_headers()

        last_payload = None
        try:
            while True:
                payload = _snapshot_state(log_limit=300)
                message = json.dumps(payload)
                if message != last_payload:
                    self.wfile.write(f'data: {message}\n\n'.encode('utf-8'))
                    self.wfile.flush()
                    last_payload = message
                time.sleep(0.5)
        except (BrokenPipeError, ConnectionResetError):
            return

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/tests/status':
            return self._handle_tests_status(parse_qs(parsed.query))
        if parsed.path == '/api/tests/events':
            return self._handle_tests_events()
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/tests/run':
            return self._handle_tests_run()
        self.send_error(404, 'Not Found')

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 8000), DashboardHandler)
    print('Serving dashboard at http://127.0.0.1:8000/frontend/')
    print('Press Ctrl+C to stop.')
    server.serve_forever()
