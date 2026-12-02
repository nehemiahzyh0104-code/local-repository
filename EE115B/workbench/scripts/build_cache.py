"""Successful build records and locks for generated artifacts."""

from contextlib import contextmanager
import fcntl
import hashlib
import json
from pathlib import Path
import re
import shutil


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def file_hashes(directory, names):
    return {name: digest(directory / name) for name in names}


def files_match(directory, hashes):
    if not isinstance(hashes, dict) or not hashes:
        return False
    try:
        return file_hashes(directory, hashes) == hashes
    except OSError:
        return False


def tool_identity(command):
    executable = shutil.which(command)
    if executable is None:
        return None
    path = Path(executable).resolve()
    stat = path.stat()
    return [str(path), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]


def source_cacheable(sources):
    # These constructs can read files outside the enumerated RTL sources.
    external_input = re.compile(rb'`include\b|\$readmem[bh]\b')
    return all(not external_input.search(path.read_bytes()) for path in sources)


def read_record(path):
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def write_record(path, record):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(record, indent=2) + '\n')
    temp.replace(path)


@contextmanager
def build_lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / '.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield
