#!/usr/bin/env python3
"""Student entry point: Verilator C++ regression/performance, Icarus waveform debug, and independent exercises."""
from terminal import ArgumentParser, emit, emit_diagnostics, plain_environment
from evaluate import TOP, timing_signature
from build_cache import build_lock, files_match, read_record, source_cacheable, tool_identity, write_record
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
VERBOSE = os.environ.get('VERBOSE') == '1'
DEFAULT_VECTOR = ''.join(f'{i:04x}' for i in range(32))  # Low bits are loaded first, giving the input order 31..0.


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes(sources):
    return {str(path): sha(path) for path in sources}


def version(command):
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=True)
    return result.stdout.splitlines()[0]


def command(command_line, log, step, cwd=None, show_diagnostics=False):
    emit(step, kind='progress', flush=True)
    if VERBOSE:
        emit('Running: ' + shlex.join(map(str, command_line)), flush=True)
    with log.open('w') as output:
        result = subprocess.run(command_line, cwd=cwd, stdout=output, stderr=subprocess.STDOUT, env=plain_environment())
    output = log.read_text()
    if VERBOSE and output.strip():
        emit(output.rstrip('\n'), file=sys.stderr if result.returncode else None)
    elif result.returncode:
        if not emit_diagnostics(output, log) and output.strip():
            emit('\n'.join(output.rstrip().splitlines()[-5:]), file=sys.stderr)
    elif show_diagnostics:
        emit_diagnostics(output, log)
    if result.returncode:
        raise RuntimeError(f'{step} failed (exit {result.returncode}). Log: {log}')
    return output


def parse_vector(value):
    if ',' in value:
        numbers = [int(part.strip(), 0) for part in value.split(',')]
        if len(numbers) != 32 or any(not 0 <= v <= 65535 for v in numbers):
            raise ValueError('Comma-separated input must contain exactly 32 integers in 0..65535; the first value is loaded first')
        return ''.join(f'{v:04x}' for v in reversed(numbers))
    integer = int(value, 16)
    if not 0 <= integer < 1 << 512:
        raise ValueError('VECTOR must be a nonnegative integer of at most 128 hexadecimal digits')
    return f'{integer:0128x}'


def require(names):
    for name in names:
        if not shutil.which(name):
            raise RuntimeError(f'Cannot find {name}; use the course VirtualBox image and run make tools')


def open_wave(path):
    if not path.is_file():
        raise RuntimeError('No wave.vcd found. Use $dumpfile("wave.vcd") and $dumpvars in your testbench.')
    require(['gtkwave'])
    if not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        raise RuntimeError(f'No graphical session is available; the waveform was saved to {path}')
    subprocess.Popen(['gtkwave', str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ensure_binary(args, sources):
    require(['verilator', 'make', 'g++'])
    is_sorter = args.module == TOP
    build = args.build_dir / 'verilator' if is_sorter else args.build_dir / 'exercises' / args.module / 'verilator'
    build.mkdir(parents=True, exist_ok=True)
    executable = build / ('sorter_sim' if is_sorter else args.module + '_sim')
    harness = ROOT / 'sim' / ('sorter_tb.cpp' if is_sorter else args.module + '_tb.cpp')
    top = args.module
    if args.module in ('decoder', 'compare_swap'):
        top += '_test_top'
    dependencies = sources + [harness]
    if not is_sorter:
        dependencies.append(ROOT / 'sim/exercise_support.h')
    flags = ['verilator', '--cc', '--exe', '--build', '-Wall', '-j', str(args.jobs),
             '--top-module', top, '--prefix', 'V' + top, '--Mdir', str(build),
             '-CFLAGS', '-O3', '-o', executable.name, *map(str, sources), str(harness)]
    signature = {'sources_sha256': source_hashes(dependencies),
                 'verilator': version(['verilator', '--version']),
                 'compiler': version(['g++', '--version']), 'command': flags}
    record = build / 'signature.json'
    # Reuse an executable only when sources, testbench, tools, and parameters all match.
    if executable.exists() and record.exists() and json.loads(record.read_text()) == signature:
        return executable, signature, True
    record.unlink(missing_ok=True)
    executable.unlink(missing_ok=True)
    command(flags, build / 'compile.log', f'Building Verilator simulation for {args.module}', show_diagnostics=True)
    if not executable.exists():
        raise RuntimeError('Verilator did not produce a simulation executable')
    if source_hashes(dependencies) != signature['sources_sha256']:
        raise RuntimeError('Source files changed during compilation; run the command again')
    record.write_text(json.dumps(signature, ensure_ascii=False, indent=2) + '\n')
    return executable, signature, False


def compiled_exercise(args, sources, out):
    # Use parameter adapters only in tests.
    selected = [args.rtl_dir / f'{args.module}.v']
    if args.module in ('decoder', 'compare_swap'):
        selected.append(ROOT / 'sim' / f'{args.module}_test_top.v')
    executable, signature, reused = ensure_binary(args, selected)
    raw = out / 'cpp_result.json'
    raw.unlink(missing_ok=True)
    started = time.monotonic()
    text = command([str(executable), '--output', str(raw), '--seed', str(args.seed),
                    '--random-cases', str(args.random_cases)], out / 'simulation.log', f'Testing {args.module}')
    if not raw.exists() or f'PASS exercise: {args.module},' not in text or 'FAIL' in text:
        raise RuntimeError('The exercise test did not complete successfully')
    result = json.loads(raw.read_text())
    if (result.get('status') != 'passed' or result.get('module') != args.module
            or result.get('seed') != args.seed or result.get('random_cases') != args.random_cases
            or result.get('checks', 0) <= 0):
        raise RuntimeError('The exercise test returned an invalid result')
    dependencies = selected + [ROOT / 'sim' / f'{args.module}_tb.cpp', ROOT / 'sim/exercise_support.h']
    if source_hashes(dependencies) != signature['sources_sha256']:
        raise RuntimeError('Source files changed during testing; run the command again')
    result.update(mode='test', simulator='verilator', compiled_binary_reused=reused,
                  elapsed_seconds=time.monotonic()-started, sources_sha256=signature['sources_sha256'],
                  verilator_version=signature['verilator'], compiler_version=signature['compiler'])
    if not VERBOSE:
        emit(text.rstrip('\n'))
    return result


def ensure_sta(args, sources):
    require(['yosys'])
    out = args.build_dir / 'sta'
    summary = out / 'summary.json'
    wanted = {'sources_sha256': source_hashes(sources),
              'flow_sha256': sha(ROOT / 'config/synth.ys'),
              'abc_script_sha256': sha(ROOT / 'config/abc_fast.script'),
              'yosys_version': version(['yosys', '-V'])}
    wanted.update(timing_signature())
    signature = dict(wanted, evaluator_sha256=sha(ROOT / 'scripts/evaluate.py'),
                     toolchain_sha256=sha(ROOT / 'scripts/toolchain.py'))
    stamp = out / 'cache_signature.json'
    if summary.exists() and stamp.exists() and json.loads(stamp.read_text()) == signature:
        data = json.loads(summary.read_text())
        if all(data.get('metadata', {}).get(k) == v for k, v in wanted.items()):
            return data
    out.mkdir(parents=True, exist_ok=True)
    stamp.unlink(missing_ok=True)
    command([sys.executable, str(ROOT / 'scripts/evaluate.py'), 'timing',
             '--rtl-dir', str(args.rtl_dir), '--out', str(out)], out / 'command.log', 'Estimating the clock period')
    data = json.loads(summary.read_text())
    stamp.write_text(json.dumps(signature, indent=2) + '\n')
    return data


def compiled_simulation(args, sources, out):
    executable, signature, reused = ensure_binary(args, sources)
    raw = out / 'cpp_result.json'
    raw.unlink(missing_ok=True)
    started = time.monotonic()
    cmd = [str(executable), '--mode', args.mode, '--output', str(raw),
           '--seed', str(args.seed), '--timeout', str(args.timeout_cycles),
           '--random-cases', str(args.random_cases), '--expected-interval', str(args.expected_interval)]
    text = command(cmd, out / 'simulation.log',
                   'Measuring sorter performance' if args.mode == 'performance' else 'Testing the full sorter')
    if not raw.exists() or f'PASS {args.mode}:' not in text or 'FAIL' in text:
        raise RuntimeError('The test did not complete and cannot be considered passed')
    result = json.loads(raw.read_text())
    if result.get('status') != 'passed':
        raise RuntimeError(f'Functional test failed: {result}')
    if source_hashes(sources + [ROOT / 'sim/sorter_tb.cpp']) != signature['sources_sha256']:
        raise RuntimeError('Source files changed during testing; run the command again')
    result['measured_cases'] = result['random_cases']
    if args.mode == 'test':
        result['random_cases'] = args.random_cases
    result.update(simulator='verilator', compiled_binary_reused=reused,
                  elapsed_seconds=time.monotonic()-started, sources_sha256=signature['sources_sha256'],
                  verilator_version=signature['verilator'], compiler_version=signature['compiler'])
    if args.mode == 'performance':
        if result['random_cases'] != 10000 or result['seed'] != 115:
            raise RuntimeError('Official performance statistics require exactly 10000 tasks with seed=115')
        intervals = result['measured_intervals']
        if intervals != 9999 or abs(result['total_cycles'] / intervals - result['average_cycles']) > 1e-6:
            raise RuntimeError('Invalid frame interval statistics')
        timing = ensure_sta(args, sources)
        if (timing['metadata']['sources_sha256'] != source_hashes(sources)
                or source_hashes(sources + [ROOT / 'sim/sorter_tb.cpp']) != signature['sources_sha256']):
            raise RuntimeError('Source files changed during synthesis/testing; run the command again')
        result['clock_period_ns'] = timing['clock_period_ns']
        result['average_frame_interval_ns'] = result['average_cycles'] * timing['clock_period_ns']
        result['throughput_mvalues_s'] = 32000 / result['average_frame_interval_ns']
        for key in timing_signature():
            result[key] = timing['metadata'][key]
        result['flow_sha256'] = timing['metadata']['flow_sha256']
        result['abc_script_sha256'] = timing['metadata']['abc_script_sha256']
        result['synthesis_strategy'] = timing['metadata']['synthesis_strategy']
        result['timing_sources_sha256'] = timing['metadata']['sources_sha256']
        report = ('Performance samples: 10000 uniform random 32x16-bit tasks; MT19937 seed=115, low 16 output bits\n'
                  f"Average cycles: {result['average_cycles']:.4f} cycles/frame\n"
                  f"Minimum/maximum cycles: {result['min_cycles']}/{result['max_cycles']} cycles/frame\n"
                  f"Clock period: {result['clock_period_ns']:.6f} ns (Nangate45, pre-layout)\n"
                  f"Average frame interval: {result['average_frame_interval_ns']:.4f} ns/frame\n"
                  f"Throughput: {result['throughput_mvalues_s']:.4f} million values/s\n"
                  'Measured between successive final output transfers; 9999 intervals. Timing excludes placement and routing.\n')
        (out / 'performance.txt').write_text(report)
        emit(report)
    elif not VERBOSE:
        emit(text.rstrip('\n'))
    return result


def debug_inputs(args, sources):
    if args.tb:
        return [p for p in sources if p != args.tb] + [args.tb], args.tb.stem, []
    if args.module != TOP:
        tb = ROOT / 'tests' / f'tb_{args.module}.v'
        selected = [args.rtl_dir / f'{args.module}.v']
        top = f'tb_{args.module}'
        sim_args = []
    else:
        tb = ROOT / 'tests/tb_sorter_debug.v'
        selected = sources
        top = 'tb_sorter_debug'
        sim_args = [f'+vector={parse_vector(args.vector)}', f'+timeout_cycles={args.timeout_cycles}']
        if args.full_wave:
            sim_args.append('+full_wave')
    return selected + [tb], top, sim_args


def wave_signature(sources, sim_args):
    return {'sources': source_hashes(sources), 'arguments': sim_args,
            'icarus': tool_identity('iverilog'), 'vvp': tool_identity('vvp'),
            'runner': sha(Path(__file__))}


def waveform_stamp(waveform):
    stat = waveform.stat()
    return [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]


def waveform_is_current(args, sources, out):
    waveform = out / 'wave.vcd'
    record = read_record(out / 'wave-cache.json')
    if not record or not waveform.is_file():
        return False
    inputs, _, sim_args = debug_inputs(args, sources)
    return (source_cacheable(inputs) and record.get('signature') == wave_signature(inputs, sim_args)
            and record.get('waveform') == waveform_stamp(waveform))


def icarus_simulation(args, sources, out):
    with build_lock(out):
        return run_icarus(args, sources, out)


def run_icarus(args, sources, out):
    require(['iverilog', 'vvp'])
    inputs, top, sim_args = debug_inputs(args, sources)
    signature = wave_signature(inputs, sim_args)
    cacheable = source_cacheable(inputs)
    record = out / 'wave-cache.json'
    record.unlink(missing_ok=True)
    waveform = out / 'wave.vcd'
    waveform.unlink(missing_ok=True)
    command(['iverilog', '-g2005', '-Wall', '-s', top, '-o', str(out / 'simulation.vvp'),
             *map(str, inputs)], out / 'compile.log', f'Compiling {args.module} with Icarus Verilog',
            show_diagnostics=True)
    started = time.monotonic()
    try:
        text = command(['vvp', '-i', str(out / 'simulation.vvp'), *sim_args], out / 'simulation.log',
                       f'Simulating {args.module}', cwd=out)
    finally:
        if waveform.is_file():
            stamp = waveform_stamp(waveform)
            if stamp[0] and cacheable and wave_signature(inputs, sim_args) == signature:
                write_record(record, {'signature': signature, 'waveform': stamp})
            emit(f'Waveform: {waveform}', flush=True)
    marker = 'PASS:' if args.module != TOP else 'DEBUG complete;'
    if not args.tb and (marker not in text or 'FAIL' in text):
        raise RuntimeError('The Icarus test did not complete successfully')
    if args.tb and not VERBOSE:
        emit(text.rstrip())
    elif not VERBOSE:
        for line in text.splitlines():
            if line.startswith(('PASS:', 'Ascending values:', 'DEBUG complete;')):
                emit(line)
            elif line.startswith('DONE cycles='):
                emit(line.split(' sorted_data=', 1)[0])
    if args.gui:
        open_wave(waveform)
    return {'status': 'passed', 'mode': args.mode, 'simulator': 'iverilog',
            'elapsed_seconds': time.monotonic()-started,
            'sources_sha256': signature['sources'], 'waveform': str(waveform) if waveform.is_file() else None}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['lint', 'test', 'performance', 'debug', 'exercise', 'wave'])
    parser.add_argument('--rtl-dir', type=Path, default=ROOT / 'rtl')
    parser.add_argument('--build-dir', type=Path, default=ROOT / 'build')
    parser.add_argument('--random-cases', type=int, default=1000, help='Number of random functional cases in test mode only')
    parser.add_argument('--seed', type=int, default=115, help='Fixed at 115 in performance mode')
    parser.add_argument('--timeout-cycles', type=int, default=100000)
    parser.add_argument('--expected-interval', type=int, default=0, help='Optional instructor check; optimized designs have no fixed-cycle requirement by default')
    parser.add_argument('--vector', default=DEFAULT_VECTOR)
    parser.add_argument('--tb', type=Path, help='Custom Verilog testbench; its top module must match its filename')
    parser.add_argument('--full-wave', action='store_true')
    parser.add_argument('--gui', action='store_true')
    parser.add_argument('--check-wave', action='store_true', help='Check waveform freshness without opening it')
    parser.add_argument('--jobs', type=int, default=2)
    test_modules = (TOP, 'Reg', 'decoder', 'compare_swap', 'bubble_pass_control')
    parser.add_argument('--module', default=TOP,
                        help='Verilog top module for lint; otherwise one of ' + ', '.join(test_modules))
    args = parser.parse_args()
    if args.tb:
        if args.mode not in ('debug', 'wave') or not args.tb.is_file():
            parser.error('--tb requires an existing testbench file and debug or wave mode')
        args.tb = args.tb.resolve()
    if not args.tb and args.mode != 'lint' and args.module not in test_modules:
        parser.error(f'Invalid module {args.module!r}; choose from ' + ', '.join(test_modules))
    if args.mode == 'exercise' and args.module == TOP:
        args.module = 'decoder'  # Preserve the original exercise command's default.
    args.rtl_dir = args.rtl_dir.resolve()
    args.build_dir = args.build_dir.resolve()
    if (args.jobs < 1 or args.random_cases < 0 or not 0 < args.seed <= 0xffffffff
            or args.timeout_cycles < 1 or args.expected_interval < 0):
        parser.error('Invalid case count, seed, job count, timeout, or expected interval')
    if args.mode == 'performance' and args.seed != 115:
        parser.error('Official performance mode requires seed=115')
    if args.mode == 'performance' and args.module != TOP:
        parser.error('This mode applies to the full sorter only')
    if args.mode == 'wave':
        folder = args.build_dir if args.module == TOP else args.build_dir / 'exercises' / args.module
        if args.check_wave:
            sources = sorted(args.rtl_dir.rglob('*.v'))
            return 0 if waveform_is_current(args, sources, folder / 'debug') else 1
        open_wave(folder / 'debug/wave.vcd')
        return 0
    sources = sorted(args.rtl_dir.rglob('*.v'))
    if not sources:
        parser.error('The RTL directory contains no .v source files')
    if args.mode == 'lint':
        require(['verilator'])
        top = args.module
        flags = ['verilator', '--lint-only', '-Wall', '--top-module', top, *map(str, sources)]
        log = args.build_dir / 'lint.log'
        record = args.build_dir / 'lint' / 'success.json'
        with build_lock(record.parent):
            signature = {'command': flags, 'sources': source_hashes(sources),
                         'tool': tool_identity('verilator'), 'version': version(['verilator', '--version']),
                         'runner': sha(Path(__file__))}
            previous = read_record(record)
            cacheable = source_cacheable(sources)
            if (cacheable and previous.get('signature') == signature
                    and files_match(args.build_dir, previous.get('files', {})) and log.is_file()):
                emit(f'PASS lint: {top} is up to date')
                return 0
            record.unlink(missing_ok=True)
            command(flags, log, f'Linting {top} with Verilator')
            if source_hashes(sources) != signature['sources']:
                raise RuntimeError('RTL changed during lint; rerun the command')
            if cacheable:
                write_record(record, {'signature': signature, 'files': {log.name: sha(log)}})
        emit(f'PASS lint: {top} has no Verilator warnings or errors')
        return 0
    mode = 'debug' if args.mode == 'exercise' else args.mode
    folder = args.build_dir if args.module == TOP else args.build_dir / 'exercises' / args.module
    out = folder / mode
    out.mkdir(parents=True, exist_ok=True)
    result_path = out / 'result.json'
    result_path.unlink(missing_ok=True)
    (out / 'performance.txt').unlink(missing_ok=True)
    try:
        if args.mode == 'test' and args.module != TOP:
            result = compiled_exercise(args, sources, out)
        elif args.mode in ('test', 'performance'):
            result = compiled_simulation(args, sources, out)
        else:
            result = icarus_simulation(args, sources, out)
        result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        if mode != 'debug' or VERBOSE:
            emit(f'Result: {result_path}')
        return 0
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as error:
        result_path.write_text(json.dumps({'status': 'failed', 'mode': args.mode, 'error': str(error)}, ensure_ascii=False, indent=2)+'\n')
        emit(f'ERROR: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as error:
        emit(f'ERROR: {error}', file=sys.stderr)
        sys.exit(1)
