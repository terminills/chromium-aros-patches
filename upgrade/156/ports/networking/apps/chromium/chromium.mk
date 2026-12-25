# Copyright (C) 2026, The AROS Development Team. All rights reserved.
#
# Shared by the makefiles of the Chromium port.

CHROMIUM_VERSION   := 156.0.8078.96

# The source tree: one for all AROS builds, about 32 GB.
CHROMIUM_ROOT      ?= $(PORTSSOURCEDIR)/chromium
CHROMIUM_SRC       := $(CHROMIUM_ROOT)/src
# Compiler for the engine, normally the crosstool of this build.
CHROMIUM_TOOLCHAIN ?= $(CROSSTOOLSDIR)
# Parallel compile jobs. Chromium's ninja does not know make's -j.
CHROMIUM_JOBS      ?= $(shell getconf _NPROCESSORS_ONLN)

# The engine archives, per CPU and variant: builds that share those also
# share the archives (about 8 GB, several hours).
CHROMIUM_FLAVOUR   := $(AROS_TARGET_CPU)$(AROS_TARGET_SUFFIX)
CHROMIUM_SDK       := $(CHROMIUM_ROOT)/sdk-$(CHROMIUM_FLAVOUR)
CHROMIUM_V8_OUT    := $(CHROMIUM_SRC)/out/v8-$(CHROMIUM_FLAVOUR)
CHROMIUM_CEF_OUT   := $(CHROMIUM_SRC)/out/cef-$(CHROMIUM_FLAVOUR)
CHROMIUM_V8_LIB    := $(CHROMIUM_V8_OUT)/obj/v8/libv8_monolith.a
CHROMIUM_CEF_LIB   := $(CHROMIUM_CEF_OUT)/obj/cef/libcef.a

# Other ninja versions reset the build log.
CHROMIUM_NINJA     := $(CHROMIUM_SRC)/third_party/ninja/ninja
CHROMIUM_LLD       := $(CHROMIUM_SRC)/third_party/llvm-build/Release+Asserts/bin/ld.lld

CHROMIUM_PORT      := $(SRCDIR)/ports/networking/apps/chromium
CHROMIUM_COMPAT    := $(GENDIR)/ports/networking/apps/chromium/compat/libchromiumcompat.a
CHROMIUM_DIR       := $(AROS_CONTRIB)/Networking/Chromium

CHROMIUM_CEF_CFLAGS := -DCEF_API_VERSION=15600 -I$(CHROMIUM_SRC)/cef \
    -I$(CHROMIUM_CEF_OUT)/gen/cef -I$(CHROMIUM_SRC)
