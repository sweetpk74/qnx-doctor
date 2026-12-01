# A common.mk full of deliberate mistakes.
# (Used by the test suite and the demo.)

# MK008: qconfig.mk included without the QCONFIG guard
include $(QCONFIG)

# MK003: C++ flags in CCFLAGS (SDP 7.1+: CCFLAGS is C-only)
CCFLAGS=-O2 -std=c++17 -Wall

# MK005: hardcoded absolute SDP path
CFLAGS += -I/opt/qnx800/target/qnx/usr/include

# MK006: native compiler instead of qcc (file mentions QNX_TARGET)
CC=gcc
CFLAGS += -I$(QNX_TARGET)/usr/include

# MK007: unknown qcc -V variant
CC2=qcc -Vgcc_ntoarmv9

# MK001: no include of $(MKFILES_ROOT)/qtargets.mk at all
# MK004: no INSTALLDIR
# MK010: no PINFO block
