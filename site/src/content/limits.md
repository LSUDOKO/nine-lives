- **Both processes die in the same instant.** If the monitor and its keeper are killed together, nobody is left to read the processors. The machine is lost, as it is on stock virtax.
- **The host kernel crashes.** KVM, the memory and the keeper all live on that kernel. Use failover for a dead server.
- **The kernel runs out of memory and picks the monitor.** Linux ends every process that shares an address space, so the keeper goes too.
- **Nine monitors in a row die within 250 ms each.** Then the machine itself is what kills them, and the keeper stops trying.
- **You tell it to stop.** SIGTERM ends a monitor and its machine, as before.
- **The machine is just being made, or restarts itself.** It does not run at that moment, so there is nothing to carry on.

Open streams over vsock, such as a running `vx machine exec`, end with the monitor. So does console output it had not passed on yet. The machine goes on without them. A command that was started with `tools/exec` is joined again: virtax's own init keeps it, and no byte is lost.
