"""Terminal-only highlighting. Reports and captured tool logs stay plain text."""
import argparse
import os
import re
import sys

STYLES = {'success': '1;32', 'error': '1;31', 'warning': '1;33',
          'progress': '1;36', 'metric': '1;35', 'ranking': '1;93', 'path': '1;34'}


def color_enabled(stream):
    if os.environ.get('NO_COLOR'):
        return False
    mode = os.environ.get('COLOR', 'auto').lower()
    if mode == 'never':
        return False
    if mode == 'always':
        return True
    return stream.isatty() and os.environ.get('TERM') != 'dumb'


def category(line):
    text = line.strip()
    if re.search(r'^(FAIL(?:ED)?\b|%?(?:FATAL|ERROR)\b)|\berror:', text, re.IGNORECASE):
        return 'error'
    if re.search(r'^%?warning\b|\bwarning:', text, re.IGNORECASE):
        return 'warning'
    if text.startswith(('PASS', 'DONE ', 'DEBUG complete;', 'Cleaned ', 'Packaged ')):
        return 'success'
    if text.startswith(('Result:', 'Report:', 'Waveform:', 'Critical path:', 'Mapped netlist:', 'Verify with:')):
        return 'path'
    if text.startswith('Average frame interval:'):
        return 'ranking'
    if text.startswith(('Average cycles:', 'Minimum/maximum cycles:', 'Clock period',
                        'Throughput:', 'Area =', 'Correctness gate:')):
        return 'metric'
    if text.startswith(('Running:', 'RUN cycles=', '[synthesis]', 'Performance samples:')):
        return 'progress'
    return None


def emit(message, kind=None, file=None, flush=False):
    stream = sys.stdout if file is None else file
    enabled = color_enabled(stream)
    lines = str(message).split('\n')
    for index, line in enumerate(lines):
        style = STYLES.get(kind or category(line))
        if enabled and style and line:
            line = f'\033[{style}m{line}\033[0m'
        stream.write(line)
        if index < len(lines) - 1:
            stream.write('\n')
    stream.write('\n')
    if flush:
        stream.flush()


class ArgumentParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Python 3.14 adds native argparse color. Use the same settings as emit().
        self.color = False

    def _print_message(self, message, file=None):
        if message:
            emit(message.rstrip('\n'), file=sys.stderr if file is None else file)


def emit_diagnostics(text, log):
    errors = []
    warnings = []
    for line in text.splitlines():
        kind = category(line)
        if kind == 'error':
            errors.append(line)
        elif kind == 'warning':
            warnings.append(line)
    lines = errors + warnings
    for line in lines[:5]:
        emit(line, file=sys.stderr)
    if len(lines) > 5:
        emit(f'{len(lines) - 5} more diagnostics in {log}', kind='path', file=sys.stderr)
    return bool(lines)


def plain_environment():
    # Captured subprocess output is a log, even when the parent forces color.
    return dict(os.environ, NO_COLOR='1', COLOR='never', FORCE_COLOR='0')
