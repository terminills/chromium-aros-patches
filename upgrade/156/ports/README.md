# Building Chromium 156 from the AROS build tree

`networking/apps/chromium` is an AROS port with ordinary `mmakefile.src` files.
It fetches the pinned sources, applies this repository's snapshot and an
overlay for Clang, builds the V8 and CEF archives and then links `v8.library`,
`cef-blink.library`, `cef.library`, `CEFHost` and a browser window.

Copy the directory to `ports/networking/apps/chromium` in the AROS source tree:

    make ports-networking-apps-chromium

Its [README](networking/apps/chromium/README.md) covers settings, disk use and
updating the overlay. The port is not hooked into `ports-networking`.

The libraries and tools come from aros-web `e1a3322`, with the changes Clang,
OpenGL and the build tree need.

## Scope

- AArch64 with the AROS LLVM 20 toolchain and libc++. The build stops on
  anything else. x86-64 and GCC keep using the existing instructions.
- The snapshot is not changed. The overlay goes on top of it, and is for Clang
  only: it replaces the V8 import list with the symbols Clang uses.
- The port is pinned to the snapshot of commit `a6d174d`. The later change for
  customized built-in elements is not needed with the Clang fix below.

## AROS prerequisites

From `../aros`: all but the two GCC 16 patches, `child-storage-drain-order`,
`native-directory-descriptor` and `sqlite-sandboxed-native-lock`, which the
tested build did not have. Also `../evidence/master682/aros-prerequisites.patch`
and `../evidence/dns700/aros-resolver.patch`; these overlap with the others, so
they do not all apply in sequence. New here:

- `../aros/fd-setsize-1024.patch`: descriptor numbers are shared by all
  programs, so a browser with many open files pushes others past 64 and
  `FD_SET` writes outside their `fd_set`. Rebuild programs that use `select()`.
  Needs the resolver patch.
- `../aros/egl-mesa-config-attributes.patch`: buffer size and pbuffer limits in
  the EGL config. ANGLE refuses to start without them. Only needed for OpenGL.

## Clang 20.1.0

Clang 20.1.0 has a bug in C++23 (P2280): a static table that takes the address
of an `extern const T&` gets the address of the reference itself, not of what
it refers to. No warning is given. In this build 13 object files were affected,
`html_element_type_helpers` among them; the others include the HTML, SVG and
MathML element factories, `event_target` and the sanitizer tables.

`networking/apps/chromium/clang-20.1.0-p2280-static-init.diff` fixes the
compiler. The port compiles `args/clang-p2280.cpp` first and stops if the
compiler has the bug.
