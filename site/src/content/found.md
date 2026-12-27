The proofs found three faults that are in virtax 0.1.22 itself. The patch deals with each of them.

- **An interrupt that comes while its vector is masked is lost.** A guest masks a vector to move it to another processor, as it does when one is taken from the machine. If vhost or the storage server raises it in that moment, the device stays silent. A test shows it on KVM itself. It also fits what one of five tries showed on virtax's own monitor: a machine that was only resized gave no answer over its net for 15 seconds, when the proof gave up.
- **An NMI that was cut short cannot be set again.** On Intel hosts under Hyper-V, KVM can report it as an exception that KVM then refuses. The state of such a processor can be read, but not restored.
- **A dead monitor's session can end the next one's.** The storage server names a session's socket after the volume. The old session can delete the socket that the new one has just made.

[docs/found.md](https://github.com/LSUDOKO/nine-lives/blob/main/docs/found.md) has the code, the runs and the tests.
