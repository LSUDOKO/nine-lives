# Decisions

| What | Why |
| --- | --- |
| The keeper shares the monitor's memory by `clone`, and is not a process that is passed descriptors | KVM refuses calls on a machine from another address space |
| The new monitor makes a new KVM machine and restores into it | It uses virtax's own restore, and the keeper need not stay |
| Queue positions are not journaled | The machine's memory says them; journaling each would cost every request |
| A keeper has an allocator of its own | The C library's may be locked for ever by a thread that died in it |
| SIGTERM marks the end before anything else runs | A monitor that is told to end and then hangs is killed by the worker, and must not come back |
| The keeper believes the machine over what the monitor last said of it | The monitor can die between a change and the word of it |
| A machine that cannot have a keeper runs all the same, and the log says so | A safety net that stops the work it is there for is worse than none |
| No core dump of a monitor whose machine outlives it | The machine would stand still until it is written |
| A write that crashes its monitor is left out for the next one | Each monitor after it would crash there too, and the machine would end |
| The machine runs before its disks are joined | In the slowest takeovers of the early runs nearly all of the time was the storage server's, ending the old session |
| The places at which a proof has the monitor die are in a build of their own | Nothing that runs machines should have a way to be told to crash |
| `tools/exec` joins its command again by virtax's own init, and the patch leaves streams alone | init keeps the command and counts the bytes already; the monitor could add nothing |
| Patches to virtax, not a fork | What is new stays readable, and the licence asks to pass its terms on |
| A monitor that takes a machine on waits for the old disk session's socket to be deleted | The thread that serves that session deletes it by a name that the next session's socket has too; see [found.md](found.md) |
