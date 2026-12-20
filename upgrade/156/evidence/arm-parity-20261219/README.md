# Chromium 156 AArch64 parity and native loader

This work preserves the shared x86-64/AArch64 Chromium source and adds a native
AArch64 Linux shared-object loader. It is development evidence, not a release or
a claim of complete hardware feature parity.

## Source and reproducibility

The current migration snapshot contains all 22 repositories. Main Chromium was
built at `e9c1e2448463c1192d259b4ed34b3f913c3e7d59`, V8 at
`baccf8cd31af4c7e8483b940895b9c942ee7f595`, CEF at
`71ff28ca28ea8caadb91ba4bb2c83802663c8674`, with companion aros-web at
`e87807c699615d1383c1fa514a13074f142f9daf`. `source-pins.json` records every tip.

The snapshot includes the newly committed shared stack-trace/cache diagnostics
and ARM64 native-library adapter. All 22 repository patches replay to the trees
in the snapshot manifest (`publication-replay-result.json`). The main patch
retains upstream gitlinks; each dependency has its own exact source-content
patch, so private development commits are not required. The separate
[AROS and wrapper patches](../../aros/aarch64-linuxso/README.md) replay to the
tested loader/kernel/test files and wrapper integration. The pre-existing
x86-64 loader prerequisites are retained, and x86-64 JUMP_SLOT semantics remain
unchanged. No collaborator source checkout was modified.

Loader implementation commits: `f2cfcc2`, `21c42e6`; integration: `e415dee`.
The patch repository is the portable source handoff; these private commit IDs
identify the tested implementation, not commits that must exist upstream.

## Passed checks

- CEF GN settings and all **119 feature headers** match between architectures,
  allowing CPU/toolchain/sysroot and architecture-specific module-directory
  differences. V8's core feature configuration matches, allowing x86-only
  short builtin calls and SIMD256 revectorization optimizations.
- Seven host tests ensure the audit rejects disabled/missing features and never
  turns configuration equality into runtime proof. Run
  `python3 -m unittest -v test_audit_configuration.py` from `tests/`.
- Fresh ARM CEF/V8 archives and native libraries build from the recorded commits.
  A private archive substitutes only the ARM native-library adapter; the final
  engine links the new loader. Its ELF defines `linuxso_open`, `linuxso_close`
  and `linuxso_sym`, with no unresolved strong symbols.
- **Twelve native AROS AArch64 QEMU loader cases pass:** GNU hash, SysV hash,
  traditional DTPMOD/DTPREL TLS, raw SVC register/FP/flags preservation, native
  entropy API functionality, concurrent repeated loading, concurrent first-use
  TLS, wrong machine, missing import, unsupported initial-exec TLS, relocation
  bounds and malformed RELA entry size. The positive ELF fixtures also cover
  constructors/destructors, initialized/zero-fill TLS, thread isolation, mutexes,
  stat layout, uname and errno.
- A separate old-kernel run rejects the missing SVC hook before guest execution.
- The shared loader sources and original x86-64 assembly compile and link for
  x86-64. This is a build regression check, not a fresh x86 runtime qualification.

The entropy fixture checks API success and pointer behavior; it does not assess
entropy quality. All loader fixtures are ordinary self-written test DSOs.

## Browser acceptance

The final native AROS AArch64 run passes **all 11 checks** with default native
Vulkan/ANGLE selection (`browser-result5.json`). JavaScript/Intl, Wasm with
surviving workers, canvas pixels, local storage, IndexedDB reopen, WebRTC
offer/close, offline WebAudio, **WebGL1 and WebGL2 pixel rendering**, codec
availability, and actual **H.264/AAC playback, seek and replay** pass. The retained
ARM image includes lavapipe. This is native AROS API validation in QEMU, not
physical GPU qualification.

The Vulkan run's completed playback counters are 82 frames / 0 drops on pass one and 152 frames / 8 drops after replay.
Playback is muted; no audible-device output or broad smooth-playback claim is
made. See `media-evidence5.json`, `runtime5__aux-serial.log` and `browser-final.png`.

The forced-software control (`browser-result4.json`) passes nine checks and
reports unavailable WebGL contexts, as expected for that configuration. It
reported 152 frames / 44 drops. Its FAIL suite status and screenshot are retained;
they do not establish an architecture-wide WebGL failure. The final Vulkan run
uses the same engine/kernel and corrected fixture with a fresh profile.

Earlier attempts remain: `browser-result.json` is an interrupted cold startup;
the second boot exposed the `Run`/`DEBUG:` handle-duplication harness error;
`browser-result3.json` records eight passes, two unavailable software-mode
contexts, and a media timeout from a relative URL losing the AROS volume name.
The corrected fixture uses `file:///SYS:ParityMediaCheck.html`.

## Limits

The loader resolves imports through its bounded shim table. It does not load
arbitrary dependency graphs; initial-exec TLS and IFUNC are unsupported. The
eight-module TLS lifetime limit remains, and callers must quiesce guest code
before unloading a module. No proprietary module is distributed or qualified.

Native evidence uses QEMU raspi4b, a retained verified ARM753 OS/BSP, and a
privately rebuilt SVC kernel. It is not a complete fresh OS rebuild or physical
Pi validation. Physical ARM GPU/Vulkan, audible output and network browsing
remain unqualified here. PDF, printing, extensions, clipboard, capture and
multi-profile workflows need native acceptance beyond matching configuration.
Existing x86-64 snapshot results retain their original build identities and
known failures; they are not silently promoted to results for this build.

## Evidence handling

Build-machine paths in published JSON and logs are replaced with placeholders.
`evidence-files.json` records both original and published hashes for those files.
Native artifact hashes and source identities are unchanged. Full raw logs,
binaries, failed attempts, VM images and build commands remain in the registered
private JOB-0254 lane. Binary browser/OS images are not added to this patch queue.
