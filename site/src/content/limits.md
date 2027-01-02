- **To outlive a monitor that is killed, crashes or is replaced.** `ninelives install`, and nothing else.
- **To outlive a monitor that hangs.** The same, with the watchdog switched on.
- **To outlive monitor and keeper killed in the same instant, and all of virtax at once.** The kernel module as well. `ninelives install` builds it from the kernel's headers and loads it. With Secure Boot its key is enrolled once.
- **To outlive the loss of a whole server.** virtax on a second server, with the control node, the ingress and the object storage on a third. The machine has the label `standby=true`, and `ninelives guard` has the next server stand by after each loss.
- **To go on with a command that was under way.** Start it with `tools/exec`. virtax's own init keeps it, and no byte is lost. A plain `vx machine exec` ends with the monitor.

It is for x86-64, and each release is for one release of virtax.
