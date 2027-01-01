All of them need root, for the monitors are root's. `MACHINE` is an id or the beginning of one.

- `ninelives status` lists every machine on this server that outlives its monitor: its life, the monitor and the keeper it has now, its last death, and whether it runs on the build that is installed. `--json` prints the same as JSON.
- `ninelives watch` shows the status as it changes.
- `ninelives history MACHINE` lists each death: when, whether it was a renewal, how long the machine stood still, how long after the death its disks went on, and how many new monitors were tried in vain. `--json` prints it as JSON.
- `ninelives kill MACHINE` ends the monitor with SIGKILL and waits for the next life. It refuses if the machine has no keeper.
- `ninelives install FILE` loads the kernel module, unless you say `--no-module`, and puts a patched `virtax-vmm` in the place of the one that is there, in one step. It refuses one that is for another release of virtax than the server runs, unless you say `--anyway`.
- `ninelives renew [MACHINE...]` has machines go on under the build that is installed, one after the other. If the new build cannot take a machine on, that machine goes on under the build it had, and the rest are left as they are.
- `tools/exec MACHINE -- COMMAND` runs a command in a machine as `vx machine exec` does, and stays with it when the monitor dies. It needs no root, but it needs `uv` or virtax's Python package.
- `ninelives hold` builds and loads the kernel module alone, after an update of the kernel.
- `ninelives undo` puts virtax's own `virtax-vmm` back, and takes the module away.

For a staged update, use the repository copy of `ninelives`. Preview the order with `sudo ./ninelives renew --dry-run`. Try `sudo ./ninelives renew --limit 1 --max-pause-ms 100` and check your application. If healthy, continue with `sudo ./ninelives renew --max-pause-ms 100`. A pause over 100 ms stops the batch after that machine. It cannot shorten the pause or undo completed renewals.

With a configured host `vx`, add `--guest-check /opt/ready` to require a healthy service and an unchanged Linux boot ID. The guest executable receives `before` and `after` in separate calls. A nonzero exit or 20-second timeout stops further renewals. Completed switches stay in place.
