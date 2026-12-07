"""scripts/engine.py: stdout is the answer alone, so a saved answer is valid JSON.

The Sunday ideas run saved `engine.py GET /api/idea-queue --full` to queue.json. The status code was printed first
on stdout, so the file began with "200" and the copy lint refused every run's pull request (2026-12-07).
"""
import contextlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import engine  # noqa: E402

failures = []


def check(name, got, want):
    if got != want:
        failures.append(f'{name}: got {got!r}, want {want!r}')


def run(argv, status, text):
    engine.operator_key = lambda: 'test-key'
    engine.call = lambda *a, **k: (status, text)
    sys.argv = ['engine.py', *argv]
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = engine.main()
    return code, out.getvalue(), err.getvalue()


answer = json.dumps({'ok': True, 'queue': [{'id': 'a', 'idea': 'x' * 2000}]})
code, out, err = run(['GET', '/api/idea-queue', '--full'], 200, answer)
check('exit code on 200', code, 0)
check('stdout parses as the answer', json.loads(out), json.loads(answer))
check('status on stderr', err.strip().splitlines()[-1], '200')

code, out, err = run(['GET', '/api/idea-queue'], 200, answer)
check('without --full stdout is the first 1,500 characters', out.rstrip('\n'), answer[:1500])

code, out, err = run(['GET', '/api/missing'], 404, '{"error":"not found"}')
check('exit code on 404', code, 1)
check('404 status on stderr', err.strip().splitlines()[-1], '404')
check('404 body on stdout', json.loads(out), {'error': 'not found'})

if failures:
    print('\n'.join(failures))
    sys.exit(1)
print('engine_cli_test: ok')
