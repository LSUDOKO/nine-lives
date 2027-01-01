`tools/one-server` makes a cluster of one, and `. ~/virtax/env` sets what the proofs need. Then:

```
sudo -E env "PATH=$PATH" python3 prove/kills --kills 1000 --target mixed
sudo -E env "PATH=$PATH" python3 prove/renew NEW_BUILD
sudo -E env "PATH=$PATH" python3 prove/cost out/virtax-vmm
```

`prove/kills` makes two machines. One counts in its memory, writes and reads its disk past the cache, and answers. The other asks it over one TCP connection, and stops at the first answer that is lost, repeated or out of order. It asks until the last kill is over, and says how long it waited after each. Then the first one's monitor is killed at random moments. `--target` says what is killed: the `monitor`, the `keeper`, the `heir`, which is the new monitor in the middle of its work, a `young` monitor within 3 ms of having the machine, a `mixed` choice of the four, `crash` for a monitor that ends by a fault of its own, `storage` for the monitor and the storage server at once, or `both` monitor and keeper at once. That ends the machine, unless `ninelives hold` has loaded the kernel module. With it, `group` has the kernel kill both in one step, `oom` leaves it to the out-of-memory killer, and `torn` kills the keeper in the middle of its work too.

`prove/everything` ends every process that virtax has on the server, all at once and ten times over: the worker, the storage server, the control node, the ingress, each monitor and each keeper. Two machines go on under it, one asking the other over one TCP connection.

`prove/many` does the same to many machines at once: first to the monitors alone, in the same few milliseconds, and with `--all-of-virtax` to all that virtax runs. Each machine counts, and one more asks all of them over connections that stay open from the first round to the last.

Each block that is read from the disk is compared with what was written, and the proof fails if one block is not as it was written, if the machine has booted again, or if a later monitor holds more descriptors than an earlier one.

`prove/points` takes chance out of it. It has the monitor die at 26 named places, each between two stores that could be torn apart, by SIGKILL, a bad address, an abort and a panic. Meanwhile four processors write to and read from a device that counts how often.

`prove/stream` types to a command in the machine through 50 deaths, and compares every byte in both directions.

`prove/shrink` kills nothing. It gives a machine that works processors and takes them back, and fails when a part of it falls silent. On virtax's own monitor one try of 16 failed, with the patch none of 16.

`prove/publish` turns the results into the file that this site shows. The same proofs run on GitHub's servers for every change to the patch.
