# Found in virtax 0.1.22 on the way

## A dead monitor's session can end the next one's

`worker/storage/src/blocks.rs`. The storage server serves each volume from a thread, on a socket whose name is made from the volume's. When a monitor dies, two things happen on their own:

- `watch()` sees the death, takes the attachment out of the map, and tells the thread to end. It does not hold `changing`.
- The thread waits for its requests in flight, deletes the socket's file, and ends.

An `Attach` of the same volume in between finds no earlier attachment, so it does not wait for that thread. It binds a new socket at the same path. Then the old thread deletes it, and the new monitor cannot connect: `No such file or directory`, until its five seconds are over.

It was seen in 3 of 100 takeovers in [run 52014449929](https://github.com/LSUDOKO/nine-lives/actions/runs/52014449929). The storage server's own log has both lines, the new attachment first and the failed removal after it.

From the code there is a second effect, which I have not seen: a write that the old thread still has in flight can land after the new session has served later writes to the same place.

In virtax alone this needs a machine started again within milliseconds of its monitor's death, so it is unlikely to be met there. The mend in the storage server would be for `watch()` to hold `changing` from the release to the end of the thread, as `detach` does. Nine Lives changes only the monitor, so it does this instead: a monitor that takes a machine on first waits for the old socket's file to be gone. The old thread deletes it only when nothing is in flight.
