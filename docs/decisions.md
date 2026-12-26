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
| Patches to virtax, not a fork | What is new stays readable, and the licence asks to pass its terms on |
| A monitor that takes a machine on waits for the old disk session's socket to be deleted | It is the one sign that no write of the dead monitor's is in flight; see [found.md](found.md) |
