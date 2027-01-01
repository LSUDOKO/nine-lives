/* SPDX-License-Identifier: GPL-2.0 */
/* What a monitor says to the module that outlives it. */
#ifndef NINELIVES_H
#define NINELIVES_H
#include <linux/ioctl.h>
#include <linux/types.h>

/* Where a process that is made in the monitor's memory begins. */
struct kept_hold {
	__u64 entry;
	__u64 stack;
	__u64 id; /* answered */
};

/* The caller's memory and descriptors are held from now on, whoever dies. */
#define KEPT_HOLD _IOWR('9', 1, struct kept_hold)
/* The caller, which shares that memory, is its keeper. ESTALE: another one is.
 * Answered is when the one that held it began to end, on the monotonic clock:
 * 0 while it lives. */
#define KEPT_KEEPER _IOWR('9', 2, __u64)
/* They are let go of. Only who shares the memory may say so. */
#define KEPT_DROP _IOW('9', 3, __u64)
#endif
