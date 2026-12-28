All of them need root, for the monitors are root's. `MACHINE` is an id or the beginning of one.

- `ninelives status` lists every machine on this server that outlives its monitor: its life, the monitor and the keeper it has now, its last death, and whether it runs on the build that is installed. `--json` prints the same as JSON.
- `ninelives watch` shows the status as it changes.
- `ninelives history MACHINE` lists each death: when, whether it was a renewal, how long the machine stood still, how long after the death its disks went on, and how many new monitors were tried in vain. `--json` prints it as JSON.
- `ninelives kill MACHINE` ends the monitor with SIGKILL and waits for the next life. It refuses if the machine has no keeper.
- `ninelives install FILE` puts a patched `virtax-vmm` in the place of the one that is there, in one step. It refuses one that is for another release of virtax than the server runs, unless you say `--anyway`.
- `ninelives renew [MACHINE...]` has machines go on under the build that is installed, one after the other. If the new build cannot take a machine on, that machine goes on under the build it had, and the rest are left as they are.
- `tools/exec MACHINE -- COMMAND` runs a command in a machine as `vx machine exec` does, and stays with it when the monitor dies. It needs no root, but it needs `uv` or virtax's Python package.
- `ninelives undo` puts virtax's own `virtax-vmm` back.
