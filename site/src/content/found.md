The proofs found four faults that are in virtax itself. virtax has fixed all four in its release 0.1.24, and Nine Lives has dropped its own patches for the first two since.

- **An interrupt that comes while its vector is masked is lost.** A guest masks a vector to move it to another processor, as it does when one is taken from the machine. If vhost or the storage server raises it in that moment, the device stays silent. A test shows it on KVM itself. It also fits what one of 16 tries showed on virtax's own monitor: a machine that was only resized gave no answer over its net for 15 seconds, when the proof gave up. virtax has [confirmed it](https://github.com/boxd-sh/virtax/issues/2419), for the net and every disk, and fixed it in 0.1.24.
- **An NMI that was cut short cannot be set again.** On Intel hosts under Hyper-V, KVM can report it as an exception that KVM then refuses. The state of such a processor can be read, but not restored. virtax has [confirmed it](https://github.com/boxd-sh/virtax/issues/2422) against KVM's own code, found that it also stops a hibernation saved at such a moment from being carried on, and fixed it in 0.1.24.
- **A dead monitor's session can end the next one's.** The storage server names a session's socket after the volume. The old session can delete the socket that the new one has just made. virtax [fixed it](https://github.com/boxd-sh/virtax/issues/2421) in 0.1.24.
- **A killed storage server can leave a volume that is never served again.** It makes each file of its log by two calls. Killed between them, it leaves an empty file that every later start fails to read. It needs no monitor to die. virtax has [confirmed it](https://github.com/boxd-sh/virtax/issues/2448) with a test of its own and fixed it in 0.1.24; a mend with tests was offered beside the report.

The rest came from reading virtax's code, not from the proofs. Each is reported with a test that fails on virtax as it was, and a mend. As of 1 January 2027 that makes 63 reports, and virtax has [closed 56 of them as completed](https://github.com/boxd-sh/virtax/issues?q=author%3ALSUDOKO). The first six:

- `vx machine exec` and `tunnel` stand still for good when much data goes both ways ([#2817](https://github.com/boxd-sh/virtax/issues/2817)).
- A signal never reaches a command that is not reading its input ([#2818](https://github.com/boxd-sh/virtax/issues/2818)).
- Joining a command again loses the end of its input ([#2819](https://github.com/boxd-sh/virtax/issues/2819)).
- A guest's `ethtool -L` never returns ([#2820](https://github.com/boxd-sh/virtax/issues/2820)).
- A disk grown while its storage server restarts keeps its old size in the running machine ([#2821](https://github.com/boxd-sh/virtax/issues/2821)).
- A save of memory tried again after one failed write starts over in a second set of places ([#2822](https://github.com/boxd-sh/virtax/issues/2822)).

[docs/found.md](https://github.com/LSUDOKO/nine-lives/blob/main/docs/found.md) has the code, the runs and the tests.
