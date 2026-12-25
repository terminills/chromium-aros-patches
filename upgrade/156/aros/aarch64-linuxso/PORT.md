# Native AArch64 Linux shared objects on AROS

This is a private JOB-0254 implementation. `BASELINE.json` identifies the exact
AROS source and hashes copied before editing. `baseline-working-tree.patch`
records the pre-existing loader changes in that source. Those changes are
prerequisites, not changes authored by this port. No collaborator source tree
was edited.

## Implemented

- Native ELF64 little-endian AArch64 ET_DYN loading with ABS64, GLOB_DAT,
  JUMP_SLOT, RELATIVE, DTPMOD, DTPREL and TLSDESC relocations.
- GNU and SysV dynamic symbol hashes; bounded symbol and relocation tables.
- Thread-local initialized data and zero-fill through the task-local DTV.
  TLSDESC preserves integer and SIMD registers and returns the offset from
  TPIDR_EL0 without replacing AROS's thread pointer.
- Instruction/data cache synchronization before guest constructors execute.
- AArch64 Linux syscall numbers, stat layout, pthread object sizes, uname and
  baseline CPU capability reporting. The ARM entropy path uses the native
  getentropy API and reports failure when it cannot obtain bytes.
- AArch64 raw SVC emulation in task context. The kernel's exception-0 extension
  runs registered handlers before its normal immediate-number dispatch. The
  loader claims `svc #0` only within its registered guest executable ranges.
  A return SVC restores every integer register and condition flags; the
  trampoline preserves SIMD state. Unclaimed SVCs retain normal AROS behavior.
- A loader/kernel handshake rejects an older kernel before running guest code.
- SMP-safe first initialization and TLS ID allocation. Exception callbacks read
  numeric executable ranges without following freed object pointers, blocking,
  or using FP/NEON registers.
- Per-CPU build selection for both x86_64 and AArch64. Unsupported CPUs remain
  outside the native loader build.

## Scope and existing limits

This is an ABI compatibility loader, not a complete Linux process environment.
It resolves dependencies against its existing shim table; it does not recursively
load arbitrary DT_NEEDED libraries. Initial-exec TLS and
unsupported relocations fail explicitly. IFUNC resolution works on AArch64 since
`0008` and still fails on x86-64. The existing eight-module TLS lifetime
limit remains. RELR relocations and AROS paths are supported since `0004` and
`0006`; a module loaded from an AROS path must be smaller than 2 GiB. Stop all guest callers before unloading their module. The current
shim's syscall and libc coverage remains bounded by its implementation.

This implementation does not establish any proprietary module's compatibility,
protected-media playback, hardware GPU operation, audio-device output, or
physical Raspberry Pi correctness.

## Validation

`build_probe.py` compiles and links the native ARM loader and probe programs.
`build_fixtures.py` builds small ordinary Linux ARM64 DSOs using the installed
Linux cross compiler and creates rejection fixtures. `check_x64.py` verifies
that the shared source still compiles and links for x86_64.

Native AROS QEMU evidence is retained in the parent directory:

- `loader-vm/result.json`: first GNU/SysV and raw-SVC execution tests.
- `loader-vm2/result.json`: wrong-machine, unresolved-import, unsupported-TLS,
  out-of-bounds-relocation and malformed-relocation-table rejection tests.
- `loader-vm-old-kernel/result.json`: required-kernel-hook rejection.
- `loader-vm3/result.json`: repeated tests after SMP initialization changes.
- `loader-vm9/result.json`: final twelve-case native ABI/concurrency suite,
  including traditional DTPMOD/DTPREL TLS and TLSDESC.
- `loader-vm-traditional/result.json`: separate traditional-TLS execution test.

The positive fixtures check constructors/destructors, exported data pointers,
initialized and zero-fill TLS in multiple threads, recursive mutexes, stat
layout with boundary canaries, uname, and syscall errno translation. The raw-SVC
fixture checks integer/SIMD registers, condition flags, and ENOSYS behavior.
Concurrency fixtures exercise parallel first opens and repeated load/call/close.

`build_kernel.py` compiles the private SVC change and links it with the recovered
build's kernel/exec/task objects and bootstrap objects. Its input hashes and
commands are in `kernel-build/result.json`. This is a controlled integration
kernel, not evidence of a complete fresh operating-system build. VM BSP and
stage files come from the previously verified ARM753 baseline.

The separate `../integration` repository enables the ARM64 path in Chromium's
native-library adapter and links linuxso into cef-blink. Its compile/link and
browser runtime results are tracked separately from these loader tests.

## ABI references

- [Arm ELF64 ABI](https://github.com/ARM-software/abi-aa/blob/main/aaelf64/aaelf64.rst)
- [Arm System V ABI](https://github.com/ARM-software/abi-aa/blob/main/sysvabi64/sysvabi64.rst)
- [glibc AArch64 TLS descriptor implementation](https://github.com/bminor/glibc/blob/master/sysdeps/aarch64/dl-tlsdesc.S)
- Installed `/usr/aarch64-linux-gnu/include` headers supplied the Linux syscall,
  pthread and stat definitions used for comparison; the test DSOs compile
  against those headers independently of the loader's definitions.
