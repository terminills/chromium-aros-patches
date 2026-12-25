# Native AArch64 Linux shared-object loader

Apply `0001-existing-loader-prerequisites.patch` to the AROS tree at
`13bed72efce401177ae8a7f21e7ee75753bbb962`, then
`0002-aarch64-native-loader.patch`. The first patch preserves the pre-existing
x86-64 loader work in the tested source; the second adds AArch64 and keeps
x86-64 JUMP_SLOT semantics. Then apply, in this order:

- `0003-strict-kernel-probe.patch`: the kernel probe must answer exactly 1.
- `0004-dos-paths.patch`: load modules from AROS paths (`Volume:dir/file`).
- `0005-glibc-data-symbols.patch`: `program_invocation_short_name` and
  `__stack_chk_guard`.
- `0006-relr-relocations.patch`: packed relative relocations (RELR).
- `0007-glibc-calls.patch`: further glibc calls, among them
  `dl_iterate_phdr` and the fortified variants.
- `0008-aarch64-indirect-functions.patch`: IRELATIVE relocations on AArch64.

The surrounding OS/SDK prerequisites described in
this branch still apply. These patches do not replace a complete OS checkout.

Build `linklibs-linuxso` for the selected CPU and rebuild the AArch64 kernel.
Install the matching SDK header/library before linking the engine. The ARM
loader refuses guest execution with a kernel that lacks the SVC hook.

Apply `aros-web-arm64-link.patch` to companion aros-web commit
`e87807c699615d1383c1fa514a13074f142f9daf`. The Chromium native-library adapter
change is already included in the current 22-repository migration snapshot;
do not apply it twice. The same Chromium snapshot contains the existing
x86-64 work and the newly committed stack/cache diagnostics for both CPUs.

Loader commits: `f2cfcc2`, `21c42e6`; companion integration: `e415dee`.
See [native evidence](../../evidence/arm-parity-20261219/README.md) for exact
binary identities, test outcomes and remaining acceptance gaps. `PORT.md`
describes ABI coverage and limits; its local helper/evidence paths refer to
the retained private work lane, while the published evidence is linked above.
