# Chromium 156 AROS migration snapshot

Snapshot **782** targets Chromium **156.0.8078.96 / CEF 8078**. It is in progress,
not an RC. The repository root queues retain Chromium 124.

The manifest contains patches for 22 modified repositories, including Chromium,
CEF, V8 and FFmpeg. Each patch was replayed against its exact recorded commit in
an independent Git index. SHA-256 values and resulting Git trees are recorded.
Unchanged dependencies follow Chromium DEPS; CEF is an additional src/cef checkout.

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

## Changes in snapshot 782

All of these concern the resident engine, where a renderer is a task that
returns instead of a process that exits:

- `chrome/browser/global_features.{cc,h}`: create `DefaultBrowserManager` on AROS.
  The startup info bar and the Settings page use it on every desktop platform;
  without it the host faulted on any run that was not a first run.
- `third_party/webrtc/system_wrappers/include/metrics.h`: look WebRTC histograms
  up per call instead of caching the pointer in a static, which outlived the
  renderer that owned it.
- `third_party/blink/renderer/modules/peerconnection/peer_connection_dependency_factory.*`,
  `controller/blink_initializer.cc`: stop the renderer's WebRTC signaling and
  network threads when its heap is retired.
- `third_party/blink/renderer/platform/scheduler/main_thread/frame_scheduler_impl.cc`:
  leave task queues alone that the scheduler shutdown has already detached.
- `third_party/blink/renderer/core/page/page.*`: destroy internal pages still
  registered at heap retirement and make page destruction idempotent. In the
  test run no such page was ever found, so this change is unproven.
- `third_party/webrtc/rtc_base/platform_thread.cc`, `thread.cc`: threads WebRTC
  creates itself inherit their creator's process identity. Unproven: the fault
  it was written for had another cause.
- `third_party/blink/renderer/platform/peerconnection/video_codec_factory.cc`:
  logged guard for a thread without a `Platform`; it has not fired since the
  thread stop above went in.
- Also included from the working tree, not from this round: the image decoder
  histogram arrays made per call, and failure-only diagnostics in the block
  file and memory disk cache.

Tested on x86-64 in QEMU (2 cores, 8 GiB, software rendering) with engine build
781: 16 of 17 sites render, among them YouTube playback, Twitch, Reddit,
Discord, Slack, ChatGPT, WhatsApp Web, Prime Video, Gmail and the WebGL
aquarium; the remaining site was unreachable from the build host too. One
fault is open: a renderer shutting down after a page that uses WebRTC faults in
`webrtc::TaskQueueBase::PostTask`. Netflix playback through the external CDM
passed on an earlier build of this series and was not repeated on 781. ARM was
not rebuilt. The companion `aros-web` branch needs commit `e87807c` or later
for `CEFHost --platform`.
