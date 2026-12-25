#!/usr/bin/env python3
"""Fetch the pinned Chromium and CEF sources and bring them to the AROS state.

The tree is shared between AROS builds (about 32 GB). Every step checks its own
result, so an interrupted run continues where it stopped.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

CHROMIUM_URL = 'https://chromium.googlesource.com/chromium/src.git'
DEPOT_TOOLS_URL = 'https://chromium.googlesource.com/chromium/tools/depot_tools.git'
CEF_URL = 'https://github.com/chromiumembedded/cef.git'
GCLIENT = f'''solutions = [
  {{
    "name": "src",
    "url": "{CHROMIUM_URL}",
    "managed": False,
    "custom_deps": {{}},
    "custom_vars": {{
      "checkout_pgo_profiles": False,
      "checkout_nacl": False,
      "source_tarball": False,
    }},
  }},
]
'''


def run(*cmd, **kw):
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def output(*cmd):
    return subprocess.run([str(c) for c in cmd], check=True, text=True,
                          stdout=subprocess.PIPE).stdout.strip()


def head(repo):
    r = subprocess.run(['git', '-C', str(repo), 'rev-parse', '-q', '--verify', 'HEAD'],
                       text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return r.stdout.strip() if (repo / '.git').exists() else ''


def checkout(repo, url, commit):
    """Shallow checkout of one commit."""
    if head(repo) == commit:
        return
    if head(repo):
        sys.exit(f'{repo} is at {head(repo)}, not the pinned {commit}')
    print(f'Fetching   {url} {commit[:12]}', flush=True)
    run('git', 'init', '-q', repo)
    run('git', '-C', repo, 'fetch', '-q', '--no-tags', '--depth', '1', url, commit)
    run('git', '-C', repo, 'checkout', '-q', '--detach', 'FETCH_HEAD')


def write_env(root):
    """env.sh for GN and ninja. Without Xcode, wrap the Command Line Tools."""
    path = [root / 'depot_tools']
    text = 'export DEPOT_TOOLS_METRICS=0 DEPOT_TOOLS_UPDATE=0\n'
    if sys.platform == 'darwin' and subprocess.run(
            ['/usr/bin/xcodebuild', '-version'], capture_output=True).returncode:
        shim = root / 'xcode-shim'
        dev = shim / 'Contents/Developer'
        platform = dev / 'Platforms/MacOSX.platform'
        clt = Path('/Library/Developer/CommandLineTools')
        for link, target in ((platform / 'Developer/SDKs', clt / 'SDKs'),
                             (dev / 'Toolchains/XcodeDefault.xctoolchain/usr', clt / 'usr')):
            link.parent.mkdir(parents=True, exist_ok=True)
            if not link.is_symlink():
                link.symlink_to(target)
        (shim / 'bin').mkdir(exist_ok=True)
        for name, body in (
                ('xcodebuild', 'echo "Xcode 27.0"\necho "Build version 27A000"\n'),
                ('xcrun', f'case "$*" in\n*--show-sdk-platform-path*) echo "{platform}" ;;\n'
                          '*) unset DEVELOPER_DIR; exec /usr/bin/xcrun "$@" ;;\nesac\n')):
            tool = shim / 'bin' / name
            tool.write_text('#!/bin/sh\n' + body)
            tool.chmod(0o755)
        path.insert(0, shim / 'bin')
        text += f'export DEVELOPER_DIR="{dev}"\n'
    text += 'export PATH="' + ':'.join(map(str, path)) + ':$PATH"\n'
    (root / 'env.sh').write_text(text)


def in_env(root, cwd, command):
    run('/bin/sh', '-c', f'. "{root}/env.sh" && {command}', cwd=cwd)


def apply_snapshot(src, snapshot, repositories):
    """The upstream AROS patches, staged, checked against the recorded trees."""
    for r in repositories:
        repo = src if r['path'] == 'src' else src / r['path']
        if head(repo) != r['base']:
            sys.exit(f'{repo} is at {head(repo)}, not the pinned {r["base"]}')
        if output('git', '-C', repo, 'write-tree') == r['applied_tree']:
            continue
        print(f'Patching   {r["path"]}', flush=True)
        run('git', '-C', repo, 'apply', '--index', '--whitespace=nowarn', snapshot / r['patch'])
        if output('git', '-C', repo, 'write-tree') != r['applied_tree']:
            sys.exit(f'{repo} does not match the recorded tree after patching')


def patch_rust(src, rust):
    std = src / 'third_party/rust-toolchain/lib/rustlib/src/rust'
    files = json.loads((rust / 'files.json').read_text())

    def matches(field):
        for f in files:
            p = std / f['path']
            if (hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None) != f[field]:
                return False
        return True

    if matches('after_sha256'):
        return
    if not matches('before_sha256'):
        sys.exit(f'{std} is neither the pinned nor the patched Rust library')
    print('Patching   the Rust standard library', flush=True)
    # Not in a repository of its own: keep git from finding Chromium's.
    run('git', 'apply', rust / 'std-aros.patch', cwd=std,
        env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(std.parent)))


def apply_port_diff(src, diff, applied):
    """Our own changes on top; an older version of them is taken out first."""
    def git_apply(*args):
        return subprocess.run(['git', 'apply', '--whitespace=nowarn', *map(str, args)], cwd=src,
                              capture_output=True, text=True)

    if applied.exists():
        if applied.read_bytes() == diff.read_bytes():
            return
        r = git_apply('-R', applied)
        if r.returncode:
            sys.exit(f'Local edits in {src} touch the port patch; save them first:\n{r.stderr}')
        applied.unlink()
    if git_apply('--check', '-R', diff).returncode:
        print(f'Patching   {diff.name}', flush=True)
        r = git_apply(diff)
        if r.returncode:
            sys.exit(f'{diff} does not apply:\n{r.stderr}')
    applied.write_bytes(diff.read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True, type=Path)
    p.add_argument('--patches', required=True, type=Path, help='chromium-aros-patches/upgrade/156')
    p.add_argument('--diff', required=True, type=Path)
    a = p.parse_args()
    root = a.root.resolve() if a.root.exists() else a.root.absolute()
    src = root / 'src'
    snapshot = a.patches / 'snapshot'
    manifest = json.loads((snapshot / 'manifest.json').read_text())['repositories']
    base = {r['path']: r['base'] for r in manifest}
    # Same commit for the depot_tools that does the fetching as for the one in DEPS.
    depot_tools = root / 'depot_tools'
    synced, hooked = root / '.aros-synced', root / '.aros-hooked'
    applied = root / '.aros-applied.diff'

    root.mkdir(parents=True, exist_ok=True)
    checkout(depot_tools, DEPOT_TOOLS_URL, base['third_party/depot_tools'])
    write_env(root)
    if not (depot_tools / 'python3_bin_reldir.txt').exists():
        in_env(root, depot_tools, f'"{depot_tools}/ensure_bootstrap"')

    checkout(src, CHROMIUM_URL, base['src'])
    if not synced.exists() or synced.read_text() != base['src']:
        (root / '.gclient').write_text(GCLIENT)
        in_env(root, root, 'gclient sync --nohooks --no-history --shallow '
                           f'--revision src@{base["src"]}')
        synced.write_text(base['src'])
    checkout(src / 'cef', CEF_URL, base['cef'])
    apply_snapshot(src, snapshot, manifest)
    if not hooked.exists() or hooked.read_text() != base['src']:
        in_env(root, root, 'gclient runhooks')
        hooked.write_text(base['src'])
    if not (src / 'cef/cef_paths.gypi').exists():
        in_env(root, src / 'cef', 'python3 tools/version_manager.py -u --fast-check')
    patch_rust(src, a.patches / 'rust')
    apply_port_diff(src, a.diff, applied)


main()
