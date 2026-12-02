#!/usr/bin/env python3
"""Nangate45 mapped-cell area and OpenSTA timing; Python standard library only."""
from build_cache import build_lock, digest, file_hashes, files_match, read_record, source_cacheable, tool_identity, write_record
from terminal import ArgumentParser, emit, emit_diagnostics, plain_environment
from toolchain import find_opensta
from collections import Counter
import csv
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TOP = 'sorter'
CLOCK_CONSTRAINTS = ROOT / 'config/timing.sdc'
COMBINATIONAL_CONSTRAINTS = ROOT / 'config/timing_comb.sdc'


def quote(path):
    return '"' + str(path).replace('\\', '\\\\').replace('"', '\\"') + '"'


def opensta_executable():
    executable = find_opensta()
    if not executable:
        raise RuntimeError('OpenSTA not found; install the opensta package or set OPENSTA to its executable')
    return executable


def timing_signature(constraints=CLOCK_CONSTRAINTS):
    return {
        'constraints_sha256': digest(constraints),
        'timing_script_sha256': digest(ROOT / 'config/timing.tcl'),
        'library_sha256': digest(ROOT / 'config/nangate45/NangateOpenCellLibrary_typical.lib'),
        'opensta_version': subprocess.check_output([opensta_executable(), '-version'], text=True).strip(),
        'opensta_executable': tool_identity(opensta_executable()),
    }


def analyze_timing(out, library, module, top, constraints):
    # Restrict evaluation to the contract's single rising-edge clock. Otherwise
    # unconstrained latches or generated clocks could yield an invalid score.
    combinational = constraints == COMBINATIONAL_CONSTRAINTS
    clock_bit = None
    if not combinational:
        clock = module['ports'].get('clk', {})
        if clock.get('direction') != 'input' or len(clock.get('bits', [])) != 1:
            raise ValueError('Expected a one-bit clk input')
        clock_bit = clock['bits'][0]
    if any(port['direction'] == 'inout' for port in module['ports'].values()):
        raise ValueError('Inout ports are not supported')
    for name, cell in module['cells'].items():
        kind = cell['type']
        if kind == '$scopeinfo':
            continue
        if kind.startswith(('DFF', 'SDFF', 'DFFR', 'DFFS')):
            if combinational:
                raise ValueError(f'Sequential timing requires a one-bit clk input: {name}')
            if kind != 'DFF_X1' or cell['connections'].get('CK') != [clock_bit]:
                raise ValueError(f'Only ordinary rising-edge DFFs driven by clk are supported: {name}')
        elif kind.startswith(('DLH', 'DLL')):
            raise ValueError(f'Latches are not supported: {name}')
        for port, bits in cell['connections'].items():
            if port != 'CK' and clock_bit in bits:
                raise ValueError(f'Clock used as data or gated clock: {name}/{port}')
        if any(bit in ('x', 'z') for bits in cell['connections'].values() for bit in bits):
            raise ValueError(f'Unknown or undriven mapped signal: {name}')
    # Pass the file paths to OpenSTA through environment variables.
    env = plain_environment()
    env.update(STA_LIBRARY=str(library), STA_NETLIST=str(out / 'netlist.v'),
               STA_CONSTRAINTS=str(constraints), STA_TOP=top)
    with (out / 'timing.log').open('w') as log:
        completed = subprocess.run([opensta_executable(), '-no_init', '-exit',
                                    str(ROOT / 'config/timing.tcl')],
                                   stdout=log, stderr=subprocess.STDOUT, env=env)
    text = (out / 'timing.log').read_text()
    if completed.returncode or 'STA_COMPLETE' not in text or re.search(r'(?im)^\s*(error|warning)\b', text):
        emit_diagnostics(text, out / 'timing.log')
        raise RuntimeError(f'OpenSTA failed or found timing coverage issues; see {out / "timing.log"}')
    match = re.search(r'^STA_PERIOD_NS ([0-9.eE+-]+)$', text, re.MULTILINE)
    if not match:
        raise ValueError('OpenSTA did not report a constrained timing path')
    period = float(match.group(1))
    if not math.isfinite(period) or period <= 0:
        raise ValueError(f'Invalid OpenSTA timing estimate: {period}')
    (out / 'critical_path.txt').write_text(text)
    if combinational:
        return {'max_input_to_output_delay_ns': period, 'timing_unit': 'ns',
                'analysis': 'OpenSTA Nangate45 typical, combinational pre-layout'}
    return {'clock_period_ns': period, 'estimated_fmax_mhz': 1000 / period,
            'reference_period_ns': 100.0, 'worst_setup_slack_ns': 100.0 - period,
            'timing_unit': 'ns', 'analysis': 'OpenSTA Nangate45 typical, pre-layout'}


def analyze_area(module, library_modules):
    """Sum mapped cell areas parsed from Liberty by Yosys, never RTL attributes."""
    counts = Counter()
    cell_areas = {}
    for cell in module['cells'].values():
        kind = cell['type']
        if kind == '$scopeinfo':
            continue
        if kind not in library_modules:
            raise ValueError(f'Cell is not mapped to Nangate45: {kind}')
        area = float(library_modules[kind]['attributes']['area'])
        if not math.isfinite(area) or area <= 0:
            raise ValueError(f'Invalid Nangate45 area for {kind}: {area}')
        cell_areas[kind] = area
        counts[kind] += 1
    return {'cell_counts': dict(sorted(counts.items())),
            'cell_areas_um2': dict(sorted(cell_areas.items())),
            'cell_count': sum(counts.values()),
            'area_um2': sum(n * cell_areas[k] for k, n in counts.items()),
            'area_unit': 'um^2'}


def write_reports(out, result, mode):
    (out / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    if mode == 'area':
        rows = [(k, n, result['cell_areas_um2'][k], n * result['cell_areas_um2'][k])
                for k, n in result['cell_counts'].items()]
        with (out / 'cells.csv').open('w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(['cell_type', 'count', 'cell_area_um2', 'total_area_um2'])
            writer.writerows(rows)
        lines = ['# Area evaluation', '', '**Nangate45 typical (1.10 V, 25 C); standard-cell area in um^2.**', '',
                 f"Cell area: **{result['area_um2']:.3f} um^2**; mapped cells: {result['cell_count']}.", '',
                 'This is the sum of mapped cell areas, not core or die area. No placement or routing is performed.', '',
                 '| Cell | Count | Cell area (um^2) | Total area (um^2) |', '|---|---:|---:|---:|']
        lines.extend(f'| `{k}` | {n} | {w:g} | {a:g} |' for k, n, w, a in rows)
    elif 'max_input_to_output_delay_ns' in result:
        lines = ['# Combinational timing evaluation', '', '**OpenSTA; Nangate45 typical (1.10 V, 25 C).**', '',
                 f"Maximum input-to-output delay: **{result['max_input_to_output_delay_ns']:.6f} ns**.", '',
                 'Fixed constraints: 0.05 ns input transition, 5 fF output load, zero I/O delays, virtual clock.',
                 'This is a pre-layout estimate.']
    else:
        lines = ['# Timing evaluation', '', '**OpenSTA; Nangate45 typical (1.10 V, 25 C).**', '',
                 f"Estimated clock period: **{result['clock_period_ns']:.6f} ns**.",
                 f"Estimated maximum frequency: {result['estimated_fmax_mhz']:.3f} MHz.", '',
                 'The period includes Liberty clock-to-Q, load/slew-dependent cell delays and setup checks.',
                 'Fixed constraints: 0.05 ns input/clock transition, 5 fF output load, zero I/O delays, ideal clock.',
                 'All non-clock inputs (including synchronous reset) and all outputs are constrained.',
                 'No false paths, multicycle paths, placement, routing or interconnect parasitics.',
                 'This is a pre-layout estimate.']
    if mode == 'timing':
        lines.extend(['', 'See [critical_path.txt](critical_path.txt) for path signals and delays and '
                          '[netlist.v](netlist.v) for mapped cell connections.'])
    lines.extend(['', 'This report does not establish functional correctness; run `make test` separately.', ''])
    (out / 'summary.md').write_text('\n'.join(lines))


SYNTHESIS_FILES = ('library.json', 'netlist.json', 'netlist.v', 'synth.ys', 'synth.log')


def module_dir(path, top):
    path = path.resolve()
    return path if top == TOP else path / top


def verify_sources(metadata, top, sources, library_info):
    if (metadata['top_module'] != top or metadata['library'] != library_info
            or metadata['flow_sha256'] != digest(ROOT / 'config/synth.ys')
            or metadata['abc_script_sha256'] != digest(ROOT / 'config/abc_fast.script')
            or metadata['sources_sha256'] != {str(path): digest(path) for path in sources}):
        raise RuntimeError('Synthesis inputs changed; rerun make syn with the same MODULE and RTL_DIR')


def synthesis_metadata(top, sources, yosys, library_info):
    executable = shutil.which(yosys)
    if not executable:
        raise RuntimeError('Yosys not found; install Yosys with ABC and put it on PATH')
    bundled_abc = Path(executable).resolve().with_name('yosys-abc')
    return {
        'top_module': top,
        'yosys_version': subprocess.check_output([executable, '-V'], text=True).strip(),
        'yosys_executable': tool_identity(executable),
        'abc_executable': tool_identity(str(bundled_abc)) or tool_identity('yosys-abc'),
        'sources_sha256': {str(path): digest(path) for path in sources},
        'synthesis_strategy': 'nangate45-unified-v2',
        'abc_script_sha256': digest(ROOT / 'config/abc_fast.script'),
        'abc_script': (ROOT / 'config/abc_fast.script').read_text(),
        'flow_sha256': digest(ROOT / 'config/synth.ys'),
        'library': library_info,
        'abc_mapping': 'abc -liberty NangateOpenCellLibrary_typical.lib -script abc_fast.script',
        'evaluator_sha256': digest(Path(__file__)),
    }


def synthesize(out, top, sources, executable, library):
    abc_script = ROOT / 'config/abc_fast.script'
    flow = ROOT / 'config/synth.ys'
    script = 'read_liberty -lib ' + quote(library) + '\n'
    script += 'write_json ' + quote(out / 'library.json') + '\n'
    flow_text = flow.read_text().replace('@LIBERTY@', quote(library))
    flow_text = flow_text.replace('@ABC_SCRIPT@', quote(abc_script)).replace('@TOP@', top)
    script += 'read_verilog ' + ' '.join(quote(p) for p in sources) + '\n'
    script += flow_text + '\n'
    script += 'write_json ' + quote(out / 'netlist.json') + '\n'
    script += 'write_verilog -noattr -noexpr -simple-lhs ' + quote(out / 'netlist.v') + '\n'
    script += ('stat -liberty ' + quote(library)) + '\n'
    (out / 'synth.ys').write_text(script)
    emit(f'[synthesis] Synthesizing {top} and mapping to Nangate45...', flush=True)
    with (out / 'synth.log').open('w') as log:
        completed = subprocess.run([executable, '-Q', '-T', '-s', str(out / 'synth.ys')],
                                   stdout=log, stderr=subprocess.STDOUT, env=plain_environment())
    log_text = (out / 'synth.log').read_text()
    if completed.returncode:
        emit_diagnostics(log_text, out / 'synth.log')
        raise RuntimeError(f'Synthesis failed; see {out / "synth.log"}')
    if re.search(r'^Warning:', log_text, re.MULTILINE):
        emit_diagnostics(log_text, out / 'synth.log')
        raise RuntimeError(f'Synthesis warnings; inspect {out / "synth.log"}')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('syn', 'area', 'timing'))
    parser.add_argument('--rtl-dir', type=Path, default=ROOT / 'rtl')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--syn-dir', type=Path, help='Read artifacts from a completed synthesis')
    parser.add_argument('--yosys', default='yosys')
    parser.add_argument('--module', default=TOP, help='Verilog top module (default: sorter)')
    args = parser.parse_args()
    top = args.module
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_$]*', top):
        parser.error('--module must be a Verilog module name')
    sources = sorted(args.rtl_dir.resolve().rglob('*.v'))
    if not sources:
        parser.error(f'No .v files under {args.rtl_dir}')
    if args.mode == 'syn' and args.syn_dir:
        parser.error('--syn-dir applies to area and timing only')
    out = module_dir(args.out or ROOT / 'build' / args.mode, top)
    if args.syn_dir and out == module_dir(args.syn_dir, top):
        parser.error('Use a different output directory from --syn-dir')
    library_dir = ROOT / 'config' / 'nangate45'
    library_info = json.loads((library_dir / 'source.json').read_text())
    library = library_dir / library_info['file']
    if digest(library) != library_info['sha256']:
        raise ValueError('Nangate45 library checksum mismatch; restore the supplied library')
    with build_lock(out):
        evaluate(args, top, sources, out, library, library_info)


def evaluate(args, top, sources, out, library, library_info):
    cacheable = source_cacheable(sources)
    if args.syn_dir:
        syn_dir = module_dir(args.syn_dir, top)
        with build_lock(syn_dir):
            synthesis = read_record(syn_dir / 'metadata.json')
            if not synthesis:
                raise RuntimeError(f'No completed synthesis in {syn_dir}; run make syn')
            metadata = dict(synthesis['metadata'])
            verify_sources(metadata, top, sources, library_info)
            netlist_hashes = synthesis['files_sha256']
            if not files_match(syn_dir, netlist_hashes):
                raise RuntimeError('Synthesis artifacts changed; rerun make syn')
            report_signature = {
                'synthesis': synthesis,
                'mode': args.mode,
                'evaluator': digest(Path(__file__)),
            }
            if args.mode == 'timing':
                report_signature.update(timing_signature(), combinational_sdc=digest(COMBINATIONAL_CONSTRAINTS))
            previous = read_record(out / 'report-cache.json')
            if cacheable and previous.get('signature') == report_signature and files_match(out, previous.get('files')):
                emit(f'Report is up to date: {out / "summary.md"}')
                print_result(out, json.loads((out / 'summary.json').read_text()), args.mode)
                return
            clear_reports(out)
            for name in SYNTHESIS_FILES:
                shutil.copyfile(syn_dir / name, out / name)
    else:
        metadata = synthesis_metadata(top, sources, args.yosys, library_info)
        marker = out / 'metadata.json'
        previous = read_record(marker)
        if (args.mode == 'syn' and cacheable and previous.get('metadata') == metadata
                and files_match(out, previous.get('files_sha256'))):
            emit(f'PASS synthesis: {top} is up to date')
            emit(f'Mapped netlist: {out / "netlist.v"}')
            return
        clear_reports(out)
        marker.unlink(missing_ok=True)
        synthesize(out, top, sources, shutil.which(args.yosys), library)
        verify_sources(metadata, top, sources, library_info)

    module = json.loads((out / 'netlist.json').read_text())['modules'][top]
    library_modules = json.loads((out / 'library.json').read_text())['modules']
    mapped_area = analyze_area(module, library_modules)
    if args.mode == 'syn':
        synthesis = {'metadata': metadata, 'files_sha256': file_hashes(out, SYNTHESIS_FILES)}
        write_record(out / 'metadata.json', synthesis)
        emit(f'PASS synthesis: {top}')
        emit(f'Mapped netlist: {out / "netlist.v"}')
        emit(f'Report: {out / "synth.log"}')
        return
    result = mapped_area
    if args.mode == 'timing':
        constraints = CLOCK_CONSTRAINTS
        if top != TOP and 'clk' not in module['ports']:
            constraints = COMBINATIONAL_CONSTRAINTS
        metadata.update(timing_signature(constraints), timing_constraints=constraints.read_text())
        result = analyze_timing(out, library, module, top, constraints)
    result['mode'] = args.mode
    result['metadata'] = metadata
    write_reports(out, result, args.mode)
    if args.syn_dir and cacheable:
        reports = ('cells.csv',) if args.mode == 'area' else ('critical_path.txt', 'timing.log')
        files = file_hashes(out, SYNTHESIS_FILES + reports + ('summary.json', 'summary.md'))
        write_record(out / 'report-cache.json', {'signature': report_signature, 'files': files})
    print_result(out, result, args.mode)


def clear_reports(out):
    for name in ('summary.json', 'summary.md', 'cells.csv', 'critical_path.txt', 'report-cache.json'):
        (out / name).unlink(missing_ok=True)


def print_result(out, result, mode):
    if mode == 'area':
        emit(f"Area = {result['area_um2']:.3f} um^2 (Nangate45 cell area); Cells = {result['cell_count']}")
    elif 'max_input_to_output_delay_ns' in result:
        emit(f"Maximum input-to-output delay = {result['max_input_to_output_delay_ns']:.6f} ns (Nangate45, pre-layout)",
             kind='metric')
    else:
        emit(f"Clock period = {result['clock_period_ns']:.6f} ns (Nangate45, pre-layout)")
    if mode == 'timing':
        emit(f'Critical path: {out / "critical_path.txt"}')
        emit(f'Mapped netlist: {out / "netlist.v"}')
    emit(f'Report: {out / "summary.md"}')



if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, RuntimeError) as error:
        emit(f'ERROR: {error}', file=sys.stderr)
        sys.exit(1)
