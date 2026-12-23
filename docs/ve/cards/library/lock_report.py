"""Private diagnostics for the ordinary lock check. Never render, sign or change its verdict."""
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib import metadata
import json
import os
import platform
import re
import subprocess

from render_inputs import file_hash


def command(*args):
    try:
        run = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8',
                             errors='replace', check=True, timeout=8)
        return run.stdout.splitlines()[0]
    except (IndexError, OSError, subprocess.SubprocessError):
        return ''


def ffmpeg_cores():
    """Ask FFmpeg what it sees. No input bytes, rendered frames or output files."""
    try:
        run = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'debug',
                              '-f', 'rawvideo', '-s', '16x16', '-i', 'pipe:0', '-frames:v', '0', '-f', 'null', '-'],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                             encoding='utf-8', errors='replace', check=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    # Do not save the diagnostic stream. It can include local build details.
    counts = re.findall(r'^detected ([1-9][0-9]{0,5}) logical cores?\r?$', run.stderr, re.MULTILINE)
    return int(counts[0]) if len(counts) == 1 else None


def runtime():
    info = dict(system=platform.system(), release=platform.release(), machine=platform.machine(),
                python=platform.python_version())
    for name in ('playwright', 'Pillow', 'fonttools'):
        try:
            info[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            info[name] = None
    for name in ('ffmpeg', 'ffprobe'):
        match = re.match(name + r' version ([a-zA-Z0-9.+_-]+)', command(name, '-version'))
        info[name] = match[1] if match else None
    info['ffmpeg_logical_cores'] = ffmpeg_cores() if info['ffmpeg'] else None
    return info


def inputs(here):
    root = here.parents[3]
    files = [here / name for name in ('render.py', 'render_inputs.py', 'render_lock.py', 'lock_report.py',
                                      'frame_capture.py', 'encode_motion.py', 'native_proof.py',
                                      'library.html', 'library.json', 'lock.json')]
    files.extend(sorted(here.glob('*.js')))
    files.extend(sorted((root / 'assets/fonts/makeyourmindup').glob('*.ttf')))
    return {p.relative_to(root).as_posix(): file_hash(p) for p in files}


def stage(different):
    if different is None:
        return 'capture-incomplete'
    if any(field in different for field in ('width', 'height', 'frames', 'fps')):
        return 'geometry-or-timing'
    if any(field.endswith('_rgb24_sha256') for field in different):
        return 'before-encoding'
    if different == ['decoded_yuv420p_sha256']:
        return 'decoded-video'
    return 'other' if different else 'match'


def measurements(data):
    # Leave out approval words, other ledger fields, machine identifiers, local paths and exception text.
    if data is None:
        return None
    keys = ('width', 'height', 'fps', 'frames', 'first_rgb24_sha256', 'settled_rgb24_sha256',
            'source_rgb24_sha256', 'decoded_yuv420p_sha256')
    return {k: data[k] for k in keys if k in data}


class Report:
    def __init__(self):
        self.count = self.browser = None
        self.templates = []

    def record(self, row, actual, different):
        self.templates.append(dict(id=row['id'], renderer=row['renderer'], expected=measurements(row['fingerprint']),
                                   observed=measurements(actual), stage=stage(different), different=different))

    def verdict(self, completed, changed):
        if changed:
            return 'inputs-changed'
        stages = {item['stage'] for item in self.templates}
        if self.count != len(self.templates) or 'capture-incomplete' in stages:
            return 'incomplete'
        if stages - {'match'}:
            return 'mismatch'
        if not completed:
            return 'incomplete'
        return 'match' if self.count else 'no-locks'


@contextmanager
def recording(here, output):
    if (output.suffix.lower() != '.json' or output.is_symlink() or not output.parent.is_dir()
            or output.resolve().is_relative_to(here.parents[3])):
        raise ValueError('Choose a new .json file in an existing private directory outside the checkout.')
    report = Report()
    with open(output, 'x', encoding='utf-8', newline='\n', opener=lambda p, f: os.open(p, f, 0o600)) as stream:
        # A stopped process should leave an explicit non-result, never a blank file suggesting success.
        stream.write('{"schema":"library-lock-check/1","result":"incomplete"}\n')
        stream.flush()
        before = inputs(here)
        revision = command('git', '-C', str(here), 'rev-parse', 'HEAD')
        data = dict(schema='library-lock-check/1', revision=revision if re.fullmatch('[a-f0-9]{40,64}', revision) else None,
                    started_at=datetime.now(timezone.utc).isoformat(timespec='seconds'), runtime=runtime(), sha256=before)
        completed = False
        try:
            yield report
            completed = True
        finally:
            after = inputs(here)
            changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
            data['runtime']['chromium'] = report.browser
            data.update(result=report.verdict(completed, changed), changed_inputs=changed, locked=report.count,
                        templates=report.templates, finished_at=datetime.now(timezone.utc).isoformat(timespec='seconds'))
            payload = json.dumps(data, indent=2) + '\n'
            stream.seek(0)
            stream.write(payload)
        if changed:
            raise ValueError('Library inputs changed during the check. Retry from an unchanged checkout.')
