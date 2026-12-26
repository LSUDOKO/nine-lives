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
  so the machine reads again.

Two devices change something on threads of their own: the memory that is plugged, and the
queue pairs of a net. They have parts of their own, written before the guest has its answer.

## Taking over

1. The keeper sees the death. It brings each processor to the boundary of an instruction,
   reads the registers and the interrupt controllers, and joins them with the journal into the
   very format in which virtax moves a machine to another server.
2. It closes the disks' sessions and vhost's part of the nets, and starts a new monitor with
   the taps, the regions of requests in flight, the listening socket, and the state in a file in
   memory.
3. The new monitor builds the machine by virtax's own `prepare` and `restore`. Each queue goes on
   from the last request the machine has an answer for.
4. One compare-and-swap in that file says whose the machine is. Until then it is the keeper's,
   which tries another monitor if this one fails. After it, the new monitor has a keeper itself.
   Only then do the processors run.

The worker connects to the same socket and finds the same machine.

## What ends a machine still

- The monitor and its keeper killed in the same instant.
- The kernel's out-of-memory killer, which kills all that share a memory.
- The host's kernel.
- Nine monitors in a row that live less than a second each: then the machine itself is what
  kills them.
- An order to stop it. SIGTERM ends a monitor and its machine, as before.

What does not survive a death: streams over vsock, such as an open `vx machine exec`.
