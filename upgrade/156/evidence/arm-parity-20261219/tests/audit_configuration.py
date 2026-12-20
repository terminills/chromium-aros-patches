#!/usr/bin/env python3
"""Compare existing Chromium outputs without regenerating or building them.

This checks configuration only. Matching flags do not prove source freshness,
successful linking, installed dependencies, or runtime feature parity.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_args(path):
    values = {}
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        match = re.fullmatch(r'\s*(\w+)\s*=\s*(true|false|-?\d+|"[^"\\]*")\s*(?:#.*)?', line)
        if not match:
            raise ValueError(f'{path}:{number}: unsupported GN expression; use evaluated GN arguments')
        key, raw = match.groups()
        if key in values:
            raise ValueError(f'{path}:{number}: duplicate argument {key}')
        values[key] = json.loads(raw)
    return values


def compare(x64, arm64, mode='cef'):
    builds = {'x64': Path(x64), 'arm64': Path(arm64)}
    args = {arch: read_args(path / 'args.gn') for arch, path in builds.items()}
    differences, expected = [], []
    for arch, values in args.items():
        if values.get('target_os') != 'aros' or values.get('target_cpu') != arch:
            differences.append({'kind': 'target', 'arch': arch, 'values': values})
    for key in sorted(args['x64'].keys() | args['arm64'].keys()):
        left, right = args['x64'].get(key), args['arm64'].get(key)
        if left == right:
            continue
        item = {'kind': 'argument', 'name': key, 'x64': left, 'arm64': right}
        # Toolchain/sysroot contents need their own ABI and dependency checks.
        allowed = key in {'target_cpu', 'aros_toolchain_root', 'aros_sysroot'} and left is not None and right is not None
        (expected if allowed else differences).append(item)
    headers = {arch: {str(p.relative_to(path / 'gen')): p
                      for p in (path / 'gen').rglob('*buildflag*.h')}
               for arch, path in builds.items()}
    if mode == 'cef' and (not headers['x64'] or not headers['arm64']):
        differences.append({'kind': 'missing_generated_buildflags'})
    inputs = {arch: {'args_sha256': sha(path / 'args.gn'), 'headers': {}}
              for arch, path in builds.items()}
    for name in sorted(headers['x64'].keys() | headers['arm64'].keys()):
        texts = {}
        for arch in builds:
            path = headers[arch].get(name)
            if path is not None:
                inputs[arch]['headers'][name] = sha(path)
                texts[arch] = path.read_text()
        if len(texts) != 2:
            differences.append({'kind': 'missing_header', 'name': name, 'present': sorted(texts)})
            continue
        if texts['x64'] == texts['arm64']:
            continue
        # Only the architecture-specific package directory is equivalent.
        # No broad x64/arm64 substitution: that would conceal real flags.
        if name == 'media/media_buildflags.h':
            for arch in builds:
                old = f'#define BUILDFLAG_INTERNAL_CDM_PLATFORM_SPECIFIC_PATH() ("_platform_specific/aros_{arch}")'
                texts[arch] = texts[arch].replace(old, '#define BUILDFLAG_INTERNAL_CDM_PLATFORM_SPECIFIC_PATH() ("<target package path>")')
        item = {'kind': 'generated_header', 'name': name}
        (expected if texts['x64'] == texts['arm64'] else differences).append(item)
    if mode == 'v8':
        definitions = {}
        for arch, path in builds.items():
            ninja = path / 'obj/v8/v8_base_without_compiler.ninja'
            inputs[arch]['v8_core_ninja_sha256'] = sha(ninja)
            lines = [line for line in ninja.read_text().splitlines() if line.startswith('defines = ')]
            if len(lines) != 1:
                raise ValueError(f'{ninja}: expected exactly one defines line')
            definitions[arch] = {word for word in lines[0].split()[2:]
                                 if word.startswith(('-DV8_', '-DCPPGC_'))}
            required = {'-DV8_ENABLE_WEBASSEMBLY', '-DV8_ENABLE_TURBOFAN', '-DV8_INTL_SUPPORT',
                        '-DV8_TARGET_OS_AROS', '-DV8_TARGET_ARCH_' + ('X64' if arch == 'x64' else 'ARM64')}
            if required - definitions[arch]:
                differences.append({'kind': 'missing_v8_baseline', 'arch': arch,
                                    'definitions': sorted(required - definitions[arch])})
        allowed = {'x64': {'-DV8_TARGET_ARCH_X64', '-DV8_SHORT_BUILTIN_CALLS', '-DV8_ENABLE_WASM_SIMD256_REVEC'},
                   'arm64': {'-DV8_TARGET_ARCH_ARM64'}}
        for arch, other in [('x64', 'arm64'), ('arm64', 'x64')]:
            for definition in sorted(definitions[arch] - definitions[other]):
                item = {'kind': 'v8_definition', 'arch': arch, 'definition': definition}
                (expected if definition in allowed[arch] else differences).append(item)
    return {'configuration_parity': 'PASS' if not differences else 'FAIL',
            'runtime_parity': 'NOT_ASSESSED', 'source_and_binary_freshness': 'NOT_ASSESSED',
            'builds': {a: str(p.resolve()) for a, p in builds.items()},
            'generated_header_counts': {a: len(h) for a, h in headers.items()},
            'expected_architecture_differences': expected, 'unexpected_differences': differences,
            'input_hashes': inputs}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--x64', type=Path, required=True)
    parser.add_argument('--arm64', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mode', choices=['cef', 'v8'], default='cef')
    opts = parser.parse_args()
    result = compare(opts.x64, opts.arm64, opts.mode)
    opts.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'input_hashes'}, indent=2))
    raise SystemExit(result['configuration_parity'] != 'PASS')
