- **Both processes die in the same instant, and the kernel module is not loaded.** If the monitor and its keeper are killed together, no process is left to read the processors. `ninelives install` loads a small kernel module that keeps what they leave and starts a new keeper in it. A server without the kernel's headers, or with Secure Boot and its own key not enrolled, goes without.
- **The host kernel crashes.** KVM, the memory and the keeper all live on that kernel. Use failover for a dead server.
- **The kernel runs out of memory and picks the monitor, again without the module.** Linux ends every process that shares an address space, so the keeper goes too.
- **Nine monitors in a row die within 250 ms each.** Then the machine itself is what kills them, and the keeper stops trying.
- **You tell it to stop.** SIGTERM ends a monitor and its machine, as before.
- **The machine is just being made, or restarts itself.** It does not run at that moment, so there is nothing to carry on.

Open streams over vsock, such as a running `vx machine exec`, end with the monitor. So does console output it had not passed on yet. The machine goes on without them. A command that was started with `tools/exec` is joined again: virtax's own init keeps it, and no byte is lost.
