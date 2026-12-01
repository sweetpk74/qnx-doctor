# Canonical QNX common.mk (see the SDP 8.0 Programmer's Guide,
# "A single application"). qnx-doctor should report nothing for it.
ifndef QCONFIG
QCONFIG=qconfig.mk
endif
include $(QCONFIG)

INSTALLDIR=usr/bin

define PINFO
PINFO DESCRIPTION=Count words, lines, and bytes
endef

USEFILE=$(PROJECT_ROOT)/wc.c

include $(MKFILES_ROOT)/qtargets.mk
