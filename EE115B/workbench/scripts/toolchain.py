"""Resolve OpenSTA from an override, PATH, or a legacy local installation."""
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


def find_opensta():
    override = os.environ.get('OPENSTA')
    if override:
        return shutil.which(override)
    system = shutil.which('sta')
    if system:
        return system
    local = ROOT / '.tools/opensta/usr/bin/sta'
    if local.is_file() and os.access(local, os.X_OK):
        return str(local)
    return None
