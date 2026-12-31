# Chromium 156 AROS migration snapshot

Snapshot **2026-12-20 ARM parity** targets Chromium **156.0.8078.96 / CEF 8078**. It is in progress,
not an RC. The repository root queues retain Chromium 124.

The manifest contains patches for 22 modified repositories, including Chromium,
CEF, V8 and FFmpeg. Each patch was replayed against its exact recorded commit in
an independent Git index. SHA-256 values and resulting Git trees are recorded.
Unchanged dependencies follow Chromium DEPS; CEF is an additional src/cef checkout.
The main patch keeps upstream dependency gitlinks. Apply each dependency patch
from this manifest; private development commit objects are not required.

Apply each manifest patch in its corresponding recorded repository. Do not layer
the Chromium 124 queues or historical Chromium delta patches over this snapshot.
The separately documented AROS OS prerequisites still apply; they are not part
of these Chromium repository patches.

This snapshot adds the native FFmpeg task adapter and configuration, preserves
AROS static large-model flags, and makes the CDM module local to each logical
native process with exit cleanup. It retains the shared engine code image and
2 MiB PartitionAlloc superpages. See [current media evidence](../evidence/media729/README.md)
for tested build identities and unresolved DRM/session failures.

Only matched companion modules should be loaded. QEMU tests do not establish
physical-device qualification or commercial streaming-service compatibility.

## Cast tables under GCC — 2026-12-30

`cast_util::EnumTable` keeps a span of the array behind the braced list it is
constructed from. Clang gives that array static storage. GCC builds it in the
frame of the function that constructs the table, so each function-local static
table in the Cast code (eight of them) pointed into a dead stack frame, and a
lookup compared against whatever lay there. The result was an intermittent
"illegal address" fault in `memcmp` on `Chrome_IOThread`, seen on YouTube when
a `cast:` source URL was parsed.

`enum_table.h` now copies the entries to storage that lives as long as the
process when built with GCC, unless the table is constant-initialized.
[The test page](../tests/cast-lookups.html) makes 600 presentation requests
with `cast:` URLs. Open it as a `file:` URL (the Presentation API needs a
secure context). Before the change the browser failed within the first few
dozen requests on x86-64; with it the page reaches "CAST DONE 600".

## Changes of 2026-12-31 for x86-64 release candidate 5

Only `src.patch` changed; all 22 patches replay to the trees in the manifest.

AROS master of 2026-12-30 (`fd.library` 52, `posixc.library` 0.58) gives each
program its own descriptor numbers. A program is a task together with the
tasks it creates that have no CLI; a process with a CLI is a program of its
own. Chromium's child processes are started with a CLI, and the browser passes
them descriptor numbers on the command line and over the IPC channel, so a
child closed, read or polled numbers that meant nothing in its own table:
`base/files/scoped_file.cc:70`, `Check failed: 0 == ret. : Bad file number`.

`base/aros/descriptor_program.{h,cc}`: every task of a child calls
`FD_ThreadAttach()` for the browser's main task and so uses the browser's
table. Process main tasks do it from `CommandLine::Init()`, threads from the
native task entry in `base/threading/aros_native_task.cc`, and a thread
detaches before it ends. The call is made by vector number and only when
`fd.library` 52 opens, so the engine builds against an SDK from before the
change and does nothing on a system from before it, where numbers are
system-wide.

`posixc.library` 0.58 also removes `select()` and `pselect()` from its vector
table. The engine holds one call of the old `select()` entry, in
`webrtc::PhysicalSocketServer::WaitSelect()`. `tests/webrtc-loopback.html`
(two peer connections in one page, 200 messages over a data channel) passes
with `fd.library` 51 and 52, so that path does not reach it; whether any other
WebRTC path does is not known. `v8.library` was not examined.

## Changes of 2026-12-30 for x86-64 release candidate 4

Only `src.patch` changed; all 22 patches replay to the trees in the manifest.

Browser and renderers are tasks in one address space on AROS and share the
engine image. Three things that Chromium keeps per process were therefore
shared, or cost more than they do elsewhere:

- Site isolation. `ChromeContentBrowserClient::ShouldDisableSiteIsolation()`
  returns true on AROS (`--site-per-process` still enables it), and
  `RenderProcessHost::GetMaxRendererProcessCount()` is the installed memory
  divided by 512 MiB, between 2 and 16. A renderer per cross-site frame
  separated nothing here, each one took real memory, and an exited renderer's
  memory is not returned to the system.
- `mojo::SyncCallRestrictions`: the browser's `DisableSyncCallInterrupts()`
  also applied to renderers, so a renderer's `[Sync]` call waited exclusively.
  `URL.createObjectURL()` (`BlobURLStore.Register`) made after the browser had
  closed its end of the frame's interface then waited for ever: the tab showed
  "Page Unresponsive". The flag now belongs to the logical process that set it.
- `blink::JavaScriptCallStackGenerator` was one object for all renderers. The
  browser binds it on a renderer's I/O thread when a page is unresponsive; a
  second renderer rebound it from another thread and a sequence check aborted
  the task. It is now one per logical renderer.

Memory:

- `components/memory_pressure/system_memory_pressure_evaluator_aros.{h,cc}`
  votes from Exec's free memory and largest free block every two seconds.
- `gin/isolate_holder.cc`: the V8 code range has a 64 MiB floor on machines
  with 3 GiB or less (it is real memory on AROS).
- `partition_alloc/page_allocator_internals_aros.h`: self-aligned power-of-two
  regions from 64 KiB to 2 MiB share arena blocks, as superpages already did,
  instead of each keeping its alignment slack; and a request that would leave
  the system less than 64 MiB is refused.

Tests: `tests/blob-url-frame-churn.html` creates frames that register blob
URLs in a loop and removes them while they run; it must reach "BLOB CHURN
DONE". `tests/cast-lookups.html` now reports "CAST NOT RUN" when it is opened
where the Presentation API does not exist (plain http).

## Changes of 2026-12-29 for the x86-64 release candidate

Two patches changed; the other 20 are as before, and all 22 replay to the
trees in the manifest.

- `src.patch`: `net/base/features.cc` enables the built-in DNS client by
  default on AROS.
- `third_party--angle.patch`: `aros/DisplayVkAros.cpp` gains
  `BindArosDisplayDriver()`, called from `vk_renderer.cpp` before the physical
  devices are enumerated. It makes a surface on a one-pixel window so that
  vulkan.library attaches the display's driver to the instance.

As with the AArch64 fix below, the Chromium entry keeps its original source
head and source tree for provenance; its size, SHA-256 and applied tree
include the change. The ANGLE entry records the new source head.

## Customized built-in elements on AROS AArch64

The Chromium patch includes an AArch64 fix on top of the ARM parity export.
The manifest retains the original export date, source head and source tree
for provenance. The patch size, SHA-256 and applied tree include the fix.

On this target the generated HTML type table held addresses of reference
slots. Blink could fault on the first lookup of a built-in tag during
`customElements.define()`. The template now reads each tag's local name
when it builds the map on AROS AArch64. Other targets keep the static table.

Regenerate the HTML element type helpers and rebuild the engine. Open
[the standalone test](../tests/custom-elements.html) in a fresh browser
process. It registers and constructs customized button, video and div
elements and checks that an unknown tag raises `NotSupportedError`.
Expect a PASS heading and `TAGTEST PASS` on the console.

## Wake-ups during a zero-timeout poll

`WaitSelect()` clears every signal of the mask it is given, also when it only
polls. The AROS message pump polled with its own wake-up signal in the mask
after `DoWork()`. A wake-up that arrived in between was consumed, and the pump
then slept for the delay computed before it. The poll now passes the window
port signals only, so the wake-up stays pending for the blocking wait. The
blocking wait itself is unchanged. The code is shared by x86-64 and AArch64.
## Printable characters from the active keymap

Printable characters now come from the current AROS keymap through
`MapRawKey()`, with Shift, Caps Lock, AltGr and dead keys. The DOM code still
names the physical key, and keys without a printable character keep the
previous path. A character at or above 0xA0 is taken as ISO-8859-1. The code is
shared by x86-64 and AArch64.

To check it, load a French keymap, open [the test page](../tests/azerty.html)
and type `azerty@m.fréèçàê`. Expect PASS on the page and `AZERTY PASS` on the
console.

## Changes in the 2026-12-20 ARM parity snapshot

The current snapshot preserves the shared x86-64/AArch64 source and adds the
newly committed stack-trace and cache-error diagnostics, plus ARM64 native-library
load/close/symbol integration. All 22 patches replay against their recorded bases
to their recorded trees. Fresh ARM CEF/V8 archives and native libraries build;
the integrated engine contains the native loader without unresolved strong symbols.

The native AArch64 loader and its kernel hook are separate
[AROS prerequisites](../aros/aarch64-linuxso/README.md). They include the retained
x86-64 loader prerequisites and a build check preserving x86-64 compatibility.
Twelve native AROS QEMU loader cases pass. See the
[current evidence and remaining gaps](../evidence/arm-parity-20261219/README.md).
The final native ARM Vulkan run passes all 11 browser checks, including
WebGL1/2 pixel rendering and H.264/AAC play/seek/replay. Forced-software control
results remain separate. Physical hardware, broader browser workflows and
release qualification remain open. The older
snapshot results below keep their original build identities and limitations.

## Changes in snapshot 793

- **Shared V8 code range sized from physical memory.** On AROS all isolates of
  the resident engine (every renderer's main thread, every worker) share one
  code range, and it was a fixed 64 MiB, a figure from when each isolate had
  its own. A handful of script-heavy tabs exhausted it and V8 aborted in code
  allocation (`FatalProcessOutOfMemory` under `RegExpMacroAssembler::GetCode`).
  It is now 1/32 of physical memory, between 128 MiB and 512 MiB. The memory
  is really taken at start on AROS.
- **Thread names reach the task list again.** Chromium threads are native AROS
  processes here and were all named "Chromium worker"; the 124 port published
  thread names through pthread. Each thread is now created with a full-width
  name buffer and writes its Chromium name into it (31 characters).
- **Thread accounting.** When a child's main function returns, one line
  `[Chromium:AROS:Owner] return ...` reports how many of its threads are still
  alive, how many belong to owners that already returned, and the count per
  owner. Observed: returning renderers leave 0 threads, a few leave 1; most
  idle threads belong to renderers of earlier pages that have not exited.

Validation of 793: see `manifest.json`. One unexplained fault was seen in the
second site pass of a long boot (memcmp on the browser IO thread while a
cookie list was destroyed); it is not understood and not fixed.

## Changes in snapshot 787

Five more singletons that were one object for every renderer of the resident
engine. These were found by reading the code after the WebRTC fault, not from a
failure: no fault was tied to any of them, and the site run below shows only
that nothing regressed.

- `AudioOutputIPCFactory` kept the IO task runner of the first renderer; it is
  now per renderer.
- The hyphenation service remote was bound to the first renderer's broker; it
  is now per renderer.
- `WebrtcDecodingInfoHandler` and `WebrtcEncodingInfoHandler` kept the first
  renderer's GPU factories; they are now per renderer.
- `MediaSourceRegistryImpl` stays one registry, used by every renderer's main
  thread; its map is now guarded by a lock.

Still shared and left as they are: the timezone listener (only the newest
renderer hears a timezone change), the preload scanner thread and the
experimental RtcTransport network thread.

Also removed: build-machine paths in `build/config/aros/chrome_args.gn` (now
placeholders) and in an experimental link configuration in `chrome/BUILD.gn`.

Validation of 787 (engine build 786, x86-64, QEMU, 2 cores, 8 GiB, software
rendering): 17 sites in one boot with no fault and no renderer abort. 15 render;
one address was mistyped by the test harness and one site is down. Prime Video
played signed in with the external CDM on build 784. Two protected streams at
once did not keep up on 2 cores. Netflix playback was not re-run. ARM was not
rebuilt.

## Changes in snapshots 782 and 785

All of these concern the resident engine, where a renderer is a task that
returns instead of a process that exits, and where a function-local static of
an ordinary type is one object for every renderer.

- `third_party/blink/renderer/modules/peerconnection/peer_connection_dependency_factory.cc`
  (785): `PeerConnectionStaticDeps`, which owns the WebRTC signaling and
  network threads, is now one per renderer. It was a single static shared by
  all renderers: the threads belonged to the first renderer that used WebRTC
  and outlived it, which left later users without a `Platform`. This is the
  root cause of the WebRTC faults; snapshot 782 only stopped the threads at
  renderer retirement, which with the shared object took them away from other
  live renderers too.
- Same file, `peer_connection_dependency_factory.h`, `controller/blink_initializer.cc`
  (782): stop the renderer's own WebRTC threads when its heap is retired.
  `ContextDestroyed()` returns, with a log line, when there is no network
  thread to notify (785).
- `chrome/browser/global_features.{cc,h}` (782): create `DefaultBrowserManager`
  on AROS. The startup info bar and the Settings page use it on every desktop
  platform; without it the host faulted on any run that was not a first run.
- `third_party/webrtc/system_wrappers/include/metrics.h` (782): look WebRTC
  histograms up per call instead of caching the pointer in a static.
- `third_party/blink/renderer/platform/scheduler/main_thread/frame_scheduler_impl.cc`
  (782): leave task queues alone that the scheduler shutdown has already
  detached.
- `third_party/blink/renderer/core/page/page.*` (782): destroy internal pages
  still registered at heap retirement and make page destruction idempotent.
  The log shows no such page was ever found, so this change is unproven.
- `third_party/webrtc/rtc_base/platform_thread.cc`, `thread.cc` (782): threads
  WebRTC creates itself inherit their creator's process identity. Unproven.
- `third_party/blink/renderer/platform/peerconnection/video_codec_factory.cc`
  (782): logged guard for a thread without a `Platform`; it has not fired.
- Also included from the working tree, not from these rounds: the image
  decoder histogram arrays made per call, and failure-only diagnostics in the
  block file and memory disk cache.

Tested on x86-64 in QEMU (2 cores, 8 GiB, software rendering) with engine build
784: 17 sites in one boot with no fault and no renderer abort. 16 render, among
them YouTube playback, Twitch, Reddit, Discord, Slack, the claude.ai login
page, ChatGPT, WhatsApp Web, Prime Video, Gmail and the WebGL aquarium; the
remaining site was unreachable from the build host too. Four cycles of pages
using WebRTC followed by navigation, which faulted every time before, pass.
Open: a scheduler check failure (`page_schedulers_.empty()` in
`~AgentGroupSchedulerImpl`) was seen twice in an earlier build and not since,
and is unexplained. Netflix playback through the external CDM passed on an
earlier build of this series and was not repeated on 784. ARM was not rebuilt.
The companion `aros-web` branch needs commit `e87807c` or later for
`CEFHost --platform`.
