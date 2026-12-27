# How a machine outlives its monitor

virtax runs each machine in a process of its own, `virtax-vmm`: the monitor. When that
process dies, the machine is gone, whatever it was doing. Nine Lives is a patch to it after
which the machine goes on.

## What a machine is made of

| Part | Who holds it | After the monitor's death |
| --- | --- | --- |
| Memory | virtax's host module, by name | stays |
| Registers, interrupt controllers, clock | KVM, for as long as somebody has the descriptors | stays, if somebody has them |
| Disks | virtax's storage server; requests in flight are marked in a shared region | stays |
| Packets on their way | the tap's queues | stays, if somebody has the descriptors |
| What the devices were told: ring addresses, features, interrupt vectors, the PCI window | the monitor's own memory | **gone** |

So two things are missing: somebody who has the descriptors, and a copy of the last row.

## The keeper

KVM and vhost answer the *memory* that made a machine, not the process. A pidfd or a passed
descriptor does not help: `ioctl` on a processor from another address space is refused.

The keeper is made with `clone(CLONE_VM | CLONE_FILES)`. It has the monitor's memory and its
descriptors, but it is a process of its own, so a SIGKILL of the monitor does not touch it. It
sleeps on the monitor's pidfd. It costs one stack.

When the monitor is dead, its threads may have left any lock held. So the keeper takes none:
it calls the kernel without the C library, and the monitor's allocator switches to a stretch
that was set aside for it.

## The journal

Every device writes what it was told to the journal before the machine goes on from the write.
A part of the journal has two pages; one store of a number puts the new one in use. A monitor
that dies at any instruction leaves each part as it was, or as it is.

A page also says for which exit of which processor it was written. That settles the one hard
question: a processor stopped at a write to a device. Did the device have it?

- The journal has that exit: the device has it. Nothing is made again.
- It does not: the keeper takes the write from the page that KVM shares, and the new monitor
  makes it on its devices.
- It was a read: it is dropped. KVM moves a processor past a read only once it has the answer,
  so the machine reads again. A few registers change when they are read, such as the one that a
  typed character comes from. Their answer is kept beside the journal, and the machine gets that.

Two devices change something on threads of their own: the memory that is plugged, and the
queue pairs of a net. They have parts of their own, written before the guest has its answer.

## Taking over

1. The keeper sees the death. It brings each processor to the boundary of an instruction,
   reads the registers and the interrupt controllers, and joins them with the journal into the
   very format in which virtax moves a machine to another server.
2. It closes the disks' sessions, takes the taps from vhost, and starts a new monitor with
   the taps, the regions of requests in flight, the listening socket, and the state in a file in
   memory.
3. The new monitor builds the machine by virtax's own `prepare` and `restore`. Each queue goes on
   from the last request the machine has an answer for.
4. One compare-and-swap in that file says whose the machine is. Until then it is the keeper's,
   which tries another monitor if this one fails. After it, the new monitor has a keeper itself.
   Only then do the processors run.

A new monitor may fail for a reason that passes, such as a storage server that is being started
again. The keeper goes on trying for 40 seconds, half a second apart at most, and the machine
stands still meanwhile.

The worker connects to the same socket and finds the same machine.

## Which build takes over

The keeper has the file of its own monitor's program open, so it can start that very build again
even when another is installed at its path.

- After a death it starts the build that ran. Every third try is the one at the path: if the build
  that ran can take the machine on no more, the installed one may.
- For a renewal (`ninelives renew` sends SIGUSR2, whose handler ends the monitor with SIGKILL) the
  first try is the build at the path. If that one fails, the build that ran goes on with the
  machine, `renew` says so, and leaves the other machines alone.

So an update takes the way of a death, and is proven by each kill.

## What the times mean

The machine stands still from the kill to the moment the new monitor has it. The keeper cannot
take the start of that from the monitor's pidfd: with a vhost, the process counts as gone only once
the kernel's own threads of it are, 4 ms later on a GitHub runner and up to 15 ms on a laptop. So it
also watches the thread that made it, an ordinary one of the monitor's, which ends with the
processors, within 0.1 ms of the signal.

A client waits longer than that. The machine starts in a new KVM machine whose page tables are
empty, and answers more slowly until they are filled; I expect that to be most of the difference,
and have not measured it apart. `prove/kills` therefore says both: how long the machine stood
still, and how long the other machine waited for the answer that the kill held up.

When the new monitor is killed at its work, both deaths are one standstill. When it is killed just
after it had the machine, they are two, and the last is the one that is told.

## A death in the middle of an order

The monitor also dies while it adds a processor or takes a disk away. What it last said of the
machine is then older than the machine. So the keeper goes by the machine: by the processors that
are there and the devices that are journaled. A disk that is to be plugged is said before the
machine has it, so that the keeper knows its volume; if it did not get there, it is dropped.
What the machine was yet to be told, such as that a device came, is in the journal too, and the
new monitor tells it.

The write by which a machine switches itself off is kept until the monitor has heeded it. Else a
death in between would leave a machine that is said to run and does nothing.

A machine whose state was given out, to move or to sleep, does not outlive its monitor until it is
resumed. It may already run elsewhere.

## What ends a machine still

- The monitor and its keeper killed in the same instant.
- The kernel's out-of-memory killer, which kills all that share a memory.
- The host's kernel.
- Nine monitors in a row that live less than 250 ms each: then the machine itself is what
  kills them.
- An order to stop it. SIGTERM ends a monitor and its machine, as before; also a new monitor that
  has not taken the machine on yet.
- A death while the machine is being made or restarts itself: it does not run then.

What does not survive a death: streams over vsock, such as an open `vx machine exec`, and console
output that the monitor had not passed on yet.

Two things to know. An order that the worker gives in the milliseconds of a takeover can fail, and
is to be given again. And a guest that has found a way to crash its monitor gets a new one each
time, so it may try more often than it could on stock virtax; only lives under 250 ms are counted
against it.
