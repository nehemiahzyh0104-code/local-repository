#!/usr/bin/env python3
"""Delete only recognized evaluation build directories; reject source and project roots."""
from terminal import ArgumentParser, emit
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
parser = ArgumentParser(description=__doc__)
parser.add_argument('--build-dir', type=Path, default=root/'build')
args = parser.parse_args()
path = args.build_dir.resolve()
if path in (root, root.parent, Path('/'), Path.home()) or root.is_relative_to(path):
    parser.error('Refusing to delete a source or root directory')
if path.exists():
    if any((path/name).exists() for name in ('rtl', 'scripts', 'Makefile')):
        parser.error('The directory appears to contain source files; refusing to delete it')
    allowed = {'test','performance','debug','exercises','syn','area','sta','verilator','lint','lint.log','docs'}
    if any(p.name not in allowed for p in path.iterdir()):
        parser.error('The build directory contains unknown files; refusing to delete it')
    shutil.rmtree(path)
    emit(f'Cleaned {path}')
