# Chromium

Chromium 156 with CEF 8078 as AROS libraries, and a small browser window on
top. AArch64 only, built with the LLVM toolchain.

- `libs/v8` - v8.library, the JavaScript engine.
- `libs/cef-blink` - cef-blink.library, CEF and Blink in one module.
- `libs/cef` - cef.library, the C functions programs use.
- `tools/CEFHost` - CEFHost, the process the engine runs in, and its helpers.
- `tools/Chromium` - the browser window, its icons and start scripts.
- `compat` - two parts of LLVM's libc++ that the AROS build leaves out.
- `args` - the GN arguments of the two engine archives.
- `chromium-156.0.8078.96-aros.diff` - our changes to Chromium's source, on
  top of the patches from github.com/terminills/chromium-aros-patches.

The libraries and tools started out in github.com/terminills/aros-web.

## Building

    make ports-networking-apps-chromium

This is not part of `ports-networking`. The first build fetches about 32 GB to
`$(PORTSSOURCEDIR)/chromium`, compiles about 60000 files for some hours and
needs another 8 GB for the results. Later builds are incremental. Everything
is installed in `Extras/Networking/Chromium`.

These can be set in the environment or on the make command line:

- `CHROMIUM_ROOT` - where the source tree is.
- `CHROMIUM_TOOLCHAIN` - the compiler for the engine, if not this build's own.
- `CHROMIUM_JOBS` - parallel compile jobs, all processors by default.

AROS builds with the same CPU and variant share the source tree and the engine
archives. Do not build Chromium in two of them at the same time.

ninja does not see changes in the AROS headers. After an incompatible one, run
`make ports-networking-apps-chromium-clean` first.

### Clang 20.1.0

It gives some static tables wrong pointers in C++23, and the browser crashes.
The build checks for that and stops. Apply
`clang-20.1.0-p2280-static-init.diff` to Clang and rebuild it, or point
`CHROMIUM_TOOLCHAIN` to a toolchain that has the fix.

## Running

Start `Chromium` from its drawer. A heavy page such as YouTube
uses about 2 GB of memory, and 3 GB in total has been too little for it.
`SetEnv ChromiumGL 1` before the start draws with OpenGL instead of the CPU.
The profile is in `RAM:Chromium` and is gone after a reboot.

## Updating the Chromium diff

Upstream's patches are staged in `src` and its nested repositories; our
changes are not. After an edit, write the diff again from all of them (new files
need a `git add -N` first):

    cd $(PORTSSOURCEDIR)/chromium/src
    for r in . v8 third_party/{farmhash/src,re2/src,ffmpeg,openh264/src,angle,skia}; do
        p=${r#.}; p=${p:+$p/}
        git -C $r diff --ignore-submodules --src-prefix=a/$p --dst-prefix=b/$p
    done > chromium-156.0.8078.96-aros.diff

Copy the result over the one here and to `.aros-applied.diff` next to `src`.
