`tools/one-server` makes a cluster of one, and `. ~/virtax/env` sets what the proofs need. Then:

```
sudo -E env "PATH=$PATH" python3 prove/kills --kills 1000 --target mixed
sudo -E env "PATH=$PATH" python3 prove/renew NEW_BUILD
sudo -E env "PATH=$PATH" python3 prove/cost out/virtax-vmm
```

`prove/kills` makes two machines. One counts in its memory, writes and reads its disk past the cache, and answers. The other asks it over one TCP connection, and stops at the first answer that is late, lost, repeated or out of order. Then the first one's monitor is killed at random moments. `--target` says what is killed: the `monitor`, the `keeper`, the `heir`, which is the new monitor in the middle of its work, a `mixed` choice of the three, or `both` monitor and keeper at once, which ends the machine.

At the end the disk is read back and compared, and the proof fails if one block is not as it was written, if the machine has booted again, or if a later monitor holds more descriptors than an earlier one.

`prove/shrink` kills nothing. It gives a machine that works processors and takes them back, and fails when a part of it falls silent. Virtax's own monitor can fail it.

`prove/publish` turns the results into the file that this site shows. The same proofs run on GitHub's servers for every change to the patch.
