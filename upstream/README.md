# Mends offered to virtax

Nine Lives does not build what is in this folder. There are 61 patches here. The last thirty-eight are at the end: [24 to 27](#24-to-27-four-more-found-by-reading), [28 and 29](#28-and-29-two-more-found-by-reading), [30 and 31](#30-and-31-two-more-in-how-an-images-layers-are-merged), [32 and 33](#32-and-33-name-servers-and-long-names), [34 and 35](#34-and-35-the-typescript-sdk), [36 and 37](#36-and-37-the-command-line), [38 and 39](#38-and-39-the-installer), [40 and 41](#40-and-41-a-single-node), [42 and 43](#42-and-43-the-storage-pools), [44](#44-the-network-fabric), [45 and 46](#45-and-46-the-certificates), [47 and 48](#47-and-48-the-worker), [49 and 50](#49-and-50-the-telemetry-and-the-guest), [51 and 52](#51-and-52-an-images-layers-and-the-command-line), [53 and 54](#53-and-54-the-installers-input-and-a-full-tunnel), [55 and 56](#55-and-56-a-closed-connection-and-a-full-queue), [57 and 58](#57-and-58-a-session-storm-and-a-busy-listing), [59 and 60](#59-and-60-the-python-sdk-and-the-host-services), and [61](#61-a-byte-order-mark). The first two are for faults of the storage server that the proofs met, and are for virtax 0.1.23. 21 more are for faults found by reading its main branch: 3 to 8 are [below](#3-to-8-six-found-by-reading), and 9 to 23 [at the end](#9-to-23-fifteen-more-found-by-reading). They are here because virtax takes reports and not pull requests from outside ([CONTRIBUTING.md](https://github.com/boxd-sh/virtax/blob/main/CONTRIBUTING.md): "Issues, not pull requests"). The report of the first is [boxd-sh/virtax#2448](https://github.com/boxd-sh/virtax/issues/2448), and it points here. virtax confirmed the fault with a test of its own and has its own fix in 0.1.24, on the same line: a log that was cut short reads as its end, and a machine's own read of a short file stays an error. The patch here is kept as what was offered.

# 1. A volume that a killed storage server leaves stuck

## The fault

A storage server that is killed while it makes a file of a live layer's log leaves a volume that no storage server serves again. [docs/found.md](../docs/found.md#a-killed-storage-server-can-leave-a-volume-that-is-never-served-again) has the lines of code and the run that met it.

<p align="center">
  <img src="../docs/media/found/found-segment.png" alt="prove/kills --target storage: 60 of 60 kills survived, every block right, but the disk did not go on after the last kill; the storage server says 21 times that the volume cannot be served" width="100%">
  <br><sub>The run that met it. <a href="../evidence/found/segment.txt">Text</a></sub>
</p>

## The mend

[`0001-Take-the-end-of-a-log-s-file-for-the-end-of-the-log.patch`](0001-Take-the-end-of-a-log-s-file-for-the-end-of-the-log.patch), for virtax 0.1.23: 16 lines in `worker/storage/src/engine/layer.rs`, 37 in `store.rs`, and 136 of tests.

While a layer's own log is read back, the log now ends where its file ends. A batch that would begin there is absent, which is how a log ends anyway. A batch whose payload runs past the end is torn. The server then cuts a live layer's log there, as it did before, and that gives the file its length again. A volume that is stuck already opens with it too.

After a kill of the program no answered write lies past such an end: `file()` gives a file its length before anything is written to it, and `cut_past` makes its cut safe before anything is appended.

A file that ends before the place where the replay begins within it, which is a checkpoint inside that segment, has lost batches that were answered, and is still refused. A first try that took any short file for the end of the log opened such a volume and read back wrong data, and one of the tests below is there to keep that from coming back.

## The tests

Four in `worker/storage/tests/engine/restarted.rs`, and one in `store.rs`:

| Test | What it leaves behind, and what it asks |
| --- | --- |
| `a_disk_opens_after_a_kill_left_its_logs_next_file_empty` | An empty file named as the next segment, as a kill between `create` and `set_len` leaves it. The disk opens and reads as written |
| `a_disk_opens_after_a_kill_left_its_logs_last_file_cut_at_the_logs_end` | The last file cut where the log ends, as a kill inside `cut_past` leaves it. The same |
| `a_disk_opens_when_its_logs_last_file_ends_inside_a_batch` | A file that ends within a batch's payload, when the pool has all of the log. The disk opens and reads as written |
| `a_disk_whose_logs_file_ends_below_its_checkpoint_is_refused_and_gives_no_zeros` | A file that lost answered batches. It is refused, as before. A guard: it passes without the mend too |
| `a_read_past_the_end_of_a_short_local_file_fails_and_gives_no_zeros` | A read past the end of a short file fails, for the log and for the guest. A guard as well |

On virtax 0.1.23 as it is, the first three fail with the words of the report. With the mend all pass:

<p align="center">
  <img src="../docs/media/found/found-segment-mend.png" alt="cargo test of the storage engine: three tests FAILED with 'reading layer v-0 locally ... failed to fill whole buffer' on virtax 0.1.23 as it is, and all pass with the mend" width="100%">
  <br><sub>The tests without the mend and with it, on a laptop. <a href="../evidence/found/segment-mend-before.txt">Before</a>, <a href="../evidence/found/segment-mend-after.txt">after</a></sub>
</p>

The rest of the storage engine's tests with the mend, on the same laptop: the 46 unit tests of the engine pass, and `cargo clippy --all-targets` says nothing. Of the 384 wider tests that ran, 368 passed in one run while the laptop was busy with other work. Of the 16 that failed, 15 ran out of time ("too slow to tell", "not on the disk within 5 s") and passed when run again two at a time. The last, `bound::a_volume_rewritten_over_and_over_at_full_speed_holds_its_bound_in_the_pool_at_every_instant`, holds the pool to a bound at full speed, and fails on this laptop on virtax 0.1.23 without the mend as well. virtax's own CI is the place to run them properly.

## What is not known, and what a second reader found

Someone who had not written the mend read it against every caller of the replay. Their verdict was that it is right for a program that is killed, with these limits, which the commit's message says too:

- **After a loss of power a refusal can become a shorter log.** If a file is short, a later file holds batches, and the pool does not have the batch at the cut, the replay ends at the cut and `cut_past` deletes the later file. Before, the error left both in place. A file that is whole and reads as zeros there already behaves so (virtax's own test `a_later_batch_kept_past_a_torn_one_is_never_read_on_into`), so it fits how the engine is made, but a warning that names the file's length and the cut would be right. A kill of the program cannot leave that state. Whether a filesystem can after a loss of power was not looked into.
- **The refusal is narrow.** It holds only where the replay begins inside the short file. A file cut down to its first block, whose checkpoint is in an earlier file, reads as the end of the log.
- **Sealed layers are not cut**, so a short file of one stays short. One that ends below its record of being frozen now opens and is never told whole, where it failed before.
- **No test yet** for a short tail that the pool does not have, for a short file with a later file present, for a file that ends inside a descriptor, or for a sealed layer.
- **It was not tried on a server that runs.** The proof `prove/kills --target storage` met the fault once in four runs of 60 kills each, so a run with the mend would say little. The tests make the files that a kill leaves.

# 2. A session that ends late deletes the next one's socket

The report is [boxd-sh/virtax#2421](https://github.com/boxd-sh/virtax/issues/2421), and virtax fixed it in 0.1.24 with one lock that orders the two steps. The patch here is kept as what was offered. Nine Lives itself only waits the fault out: a new monitor waits until the old socket is gone. This is a mend at the place of the fault.

## The fault

`worker/storage/src/blocks.rs`. The watcher of a vmm that is gone takes the attachment out of the map and only then ends its session. A vmm that attaches the same volume in between finds no earlier attachment to wait for, and binds its socket at the same path, which is made from the volume's name. The first session's thread, once its requests in flight are done, deletes that path: the socket of the new session. [docs/found.md](../docs/found.md#a-dead-monitors-session-can-end-the-next-ones) has the run that met it, 3 times in 100.

## The mend

[`0002-Leave-the-next-session-s-socket-when-an-earlier-one-.patch`](0002-Leave-the-next-session-s-socket-when-an-earlier-one-.patch), for virtax 0.1.23: some 20 lines in `blocks.rs`, and a test with a small cluster of its own.

A session's thread deletes the socket only while no later session of the volume is in the map. An attach holds the map from before it binds the socket until its attachment is in it, so the thread cannot look in between.

The report had proposed that the watcher hold the lock of attach and detach until the thread has ended. Reading on showed that this would cover less: a volume that is let go by an order takes no part in that lock, a thread whose requests take longer than the five seconds it is waited for ends by itself later, and one slow write would hold up every other volume's attach.

## The test

`a_session_that_ends_after_the_next_one_began_leaves_the_next_ones_socket` takes the watcher's two steps by hand, the release and then the end, with a second attach between them. It needs no sleep and no hook. Then it connects to the second session's socket, detaches, and asks that the socket is gone.

<p align="center">
  <img src="../docs/media/found/found-session-mend.png" alt="cargo test of the storage server: the test FAILED with 'the second session is reached at its socket: No such file or directory' on virtax 0.1.23 as it is, and passes with the mend" width="100%">
  <br><sub>The test without the mend and with it, on a laptop. <a href="../evidence/found/session-mend-before.txt">Before</a>, <a href="../evidence/found/session-mend-after.txt">after</a></sub>
</p>

`cargo fmt --check` and `cargo clippy --all-targets` say nothing, and the eight tests of the server that attach and detach pass.

## What is not known

- It was not tried with a vmm that dies with a write in flight, which is how the run met it. The test makes the order by hand.
- The three cases beside the watcher's (a volume let go by an order, a thread that outlives its five seconds, and the moment between bind and insert) are covered by reading the code, not by tests.
- If the later session has left the map again by the time the earlier thread looks, that thread deletes the path, and the later thread finds nothing to delete and says so in the log. No session is harmed by that.
- An attach that fails after its bind can leave a file behind, as before. The next attach of the volume removes it.

## To try it

```
git clone --depth 1 --branch v0.1.23 https://github.com/boxd-sh/virtax && cd virtax
git am ../nine-lives/upstream/000[12]-*.patch
cargo test --locked -p virtax-storage --test engine _logs_
cargo test --locked -p virtax-storage --lib short_local_file
cargo test --locked -p virtax-storage --lib a_session_that_ends_after_the_next_one_began
```

# 3 to 8. Six found by reading

These six were not met by the proofs. They were found by reading virtax's code, on its main branch of 28 December 2026 (28426232), and the same code is in 0.1.25. Each has a test that fails there and passes with the mend. No test ran on a real cluster, and each report says what was a stand-in. They are not faults of machines that die, so Nine Lives does not carry these mends.

| Fault | Where | What it was shown on | Mend | Reported |
| --- | --- | --- | --- | --- |
| **`vx machine exec --input` and `vx machine tunnel` stand still for good when much data goes both ways** | `cli/src/inside.rs`: while standard input waits for room to send, nothing takes the output or the signals | the real `vx`, against a stand-in for the control node | [0003](0003-vx-takes-what-a-command-or-a-tunnel-sends-while-its-.patch) | [#2817](https://github.com/boxd-sh/virtax/issues/2817) |
| **A signal never reaches a command that is not reading its input** | `guest/init/src/exec.rs`: the signal waits in one queue behind the input | virtax's init, run on a laptop | [0004](0004-A-signal-reaches-a-command-that-leaves-its-input-unr.patch) | [#2818](https://github.com/boxd-sh/virtax/issues/2818) |
| **`join_again` and `joinAgain` lose the end of a command's input, and the command waits for good** | `inside.py` of the Python SDK and `machines.ts` of the TypeScript one: the bytes are kept, and not that the input was ended | both SDKs, against a stand-in for the control node | [0005](0005-A-join-again-types-the-end-that-was-typed-so-a-comma.patch) | [#2819](https://github.com/boxd-sh/virtax/issues/2819) |
| **A guest's `ethtool -L` never returns, and holds the lock that every change of a net needs** | `worker/vmm/src/vm/virtio/net.rs`: the control queue asks for no kick after its first command | a real guest on virtax's monitor | [0006](0006-A-net-s-control-queue-asks-its-driver-to-kick-for-ea.patch) | [#2820](https://github.com/boxd-sh/virtax/issues/2820) |
| **A disk grown while its storage server restarts keeps its old size in the running machine** | `worker/vmm/src/vm/virtio/vhost_user.rs`: the new size is read as the link comes back, and the guest is not told | a real guest on virtax's monitor, with a stand-in for the storage server | [0007](0007-A-disk-that-grew-while-its-storage-server-was-away-i.patch) | [#2821](https://github.com/boxd-sh/virtax/issues/2821) |
| **A save of memory tried again after one failed write starts over in a second set of places** | `worker/storage/src/engine/memory.rs`: the list of places the layer holds is read once, before the first try | virtax's storage engine, with a pool that refuses one write | [0008](0008-A-save-tried-again-goes-on-in-the-places-its-first-t.patch) | [#2822](https://github.com/boxd-sh/virtax/issues/2822) |

What each mend leaves open is in its report. All six apply together to virtax's main of 28 December 2026 (28426232, and 08f62091):

```
git clone https://github.com/boxd-sh/virtax && cd virtax && git checkout 28426232
git am ../nine-lives/upstream/000[3-8]-*.patch
cargo test -p virtax-cli --test both_ways
cargo build -p virtax-init && cargo test -p virtax-init --test exec
cargo test -p virtax-vmm --lib a_driver_that_kicks_only_when_asked -- --ignored
cargo test -p virtax-vmm --lib a_block_that_grew_while -- --ignored
cargo test -p virtax-storage --test engine a_save_tried_again_after_a_failed_write
```

The tests of the two SDKs are `sdk/python/tests/test_join_again_end.py`, with pytest, and `sdk/typescript/test/kept-join.test.ts`, with `bun test`. [`evidence/found/rig`](../evidence/found/rig) has the programs that ran the two real guests.

# 9 to 23. Fifteen more, found by reading

For virtax 0.1.25, on `main` at 5d1c5bb3. Each patch has a test in it that fails on virtax as it is and passes with the mend, run on a laptop. Each applies alone, and all fifteen apply together. None was tried on a cluster that runs.

| Patch | The fault | The runs | The report |
| --- | --- | --- | --- |
| [09](0009-storage-bucket-a-request-the-store-timed-out-is-aske.patch) | A request that the object store timed out, HTTP 408 or S3's 400 RequestTimeout, is taken for a refusal and not asked again | [before](../evidence/found/store-408-before.txt), [after](../evidence/found/store-408-after.txt), [picture](../docs/media/found/found-store-408.png) | [#2843](https://github.com/boxd-sh/virtax/issues/2843) |
| [10](0010-A-loan-whose-header-the-pool-refuses-gives-back-ever.patch) | At a short pool, a loan with one header that cannot be written leaves the rest of its places held: the reserve drains and the disk stops being pushed | [before](../evidence/found/loan-before.txt), [after](../evidence/found/loan-after.txt), [picture](../docs/media/found/found-loan.png) | [#2844](https://github.com/boxd-sh/virtax/issues/2844) |
| [11](0011-The-ingress-joins-the-Cookie-fields-of-an-HTTP-2-req.patch) | The cookies of an HTTP/2 request go on to the machine as several Cookie fields: an app behind an http host can lose the session cookie | [before](../evidence/found/h2-cookies-before.txt), [after](../evidence/found/h2-cookies-after.txt), [picture](../docs/media/found/found-h2-cookies.png) | [#2845](https://github.com/boxd-sh/virtax/issues/2845) |
| [12](0012-TypeScript-SDK-a-command-given-up-fails-with-the-rea.patch) | TypeScript SDK: an exec that is given up answers code 128 and part of the output, as if the command had ended | [before](../evidence/found/exec-given-up-before.txt), [after](../evidence/found/exec-given-up-after.txt), [picture](../docs/media/found/found-exec-given-up.png) | [#2846](https://github.com/boxd-sh/virtax/issues/2846) |
| [13](0013-Keep-the-size-a-disk-is-grown-to-while-it-is-made.patch) | A disk that is grown while it is still made from its image is answered with the new size, and has the image's size once it is made | [before](../evidence/found/grow-lost-before.txt), [after](../evidence/found/grow-lost-after.txt), [picture](../docs/media/found/found-grow-lost.png) | [#2847](https://github.com/boxd-sh/virtax/issues/2847) |
| [14](0014-The-ingress-closes-no-connection-as-idle-while-its-c.patch) | The ingress cuts a download short when the caller stops reading for more than 60 s near its end | [before](../evidence/found/slow-tail-before.txt), [after](../evidence/found/slow-tail-after.txt), [picture](../docs/media/found/found-slow-tail.png) | [#2848](https://github.com/boxd-sh/virtax/issues/2848) |
| [15](0015-A-shrink-asked-again-and-not-given-up-tells-the-reco.patch) | A memory shrink asked a second time, and again not given up whole by the guest, leaves the record at what was asked and not at what the machine has | [before](../evidence/found/shrink-again-before.txt), [after](../evidence/found/shrink-again-after.txt), [picture](../docs/media/found/found-shrink-again.png) | [#2849](https://github.com/boxd-sh/virtax/issues/2849) |
| [16](0016-vx-what-cannot-be-written-to-standard-output-is-an-e.patch) | vx exits 0 and says nothing when its output cannot be written, as on a full disk: vx machine fs read m /srv/dump.sql > dump.sql leaves no whole file | [before](../evidence/found/vx-full-disk-before.txt), [after](../evidence/found/vx-full-disk-after.txt), [picture](../docs/media/found/found-vx-full-disk.png) | [#2850](https://github.com/boxd-sh/virtax/issues/2850) |
| [17](0017-TypeScript-SDK-a-signal-aborted-before-the-call-give.patch) | TypeScript SDK: a signal that is aborted already is not looked at: the call is made, and a follow or a wait under it does not end | [before](../evidence/found/aborted-first-before.txt), [after](../evidence/found/aborted-first-after.txt), [picture](../docs/media/found/found-aborted-first.png) | [#2851](https://github.com/boxd-sh/virtax/issues/2851) |
| [18](0018-A-forward-to-localhost-over-SSH-reaches-what-listens.patch) | ssh -L 5173:localhost:5173 through a gateway is refused when the server in the machine listens on ::1 only | [before](../evidence/found/forward-localhost-before.txt), [after](../evidence/found/forward-localhost-after.txt), [picture](../docs/media/found/found-forward-localhost.png) | [#2852](https://github.com/boxd-sh/virtax/issues/2852) |
| [19](0019-Drain-a-worker-once-the-last-start-on-it-ends.patch) | A draining worker stays draining when the last machine on it leaves before it ran there, as when its start is given up | [before](../evidence/found/drain-never-ends-before.txt), [after](../evidence/found/drain-never-ends-after.txt), [picture](../docs/media/found/found-drain-never-ends.png) | [#2853](https://github.com/boxd-sh/virtax/issues/2853) |
| [20](0020-A-host-service-whose-registry-did-not-answer-is-held.patch) | A host service whose registry does not answer while the worker starts keeps its old image until the worker is started again | [before](../evidence/found/service-old-image-before.txt), [after](../evidence/found/service-old-image-after.txt), [picture](../docs/media/found/found-service-old-image.png) | [#2854](https://github.com/boxd-sh/virtax/issues/2854) |
| [21](0021-Init-renames-only-the-machine-s-own-line-in-etc-host.patch) | A machine started from a point, or renamed, loses every other 127.0.0.1 line of its /etc/hosts | [before](../evidence/found/hosts-names-lost-before.txt), [after](../evidence/found/hosts-names-lost-after.txt), [picture](../docs/media/found/found-hosts-names-lost.png) | [#2855](https://github.com/boxd-sh/virtax/issues/2855) |
| [22](0022-The-time-a-worker-s-processors-run-machines-is-count.patch) | virtax.worker.cpu.busy counts the time spent running machines twice: a host that is half idle is shown as 67% busy | [before](../evidence/found/cpu-guest-twice-before.txt), [after](../evidence/found/cpu-guest-twice-after.txt), [picture](../docs/media/found/found-cpu-guest-twice.png) | [#2856](https://github.com/boxd-sh/virtax/issues/2856) |
| [23](0023-Keep-another-certificate-s-proof-under-a-shared-name.patch) | Certificates for example.com and &#42;.example.com that are issued at the same time by dns-01: the first to be proven deletes the other's proof | [before](../evidence/found/proof-wiped-before.txt), [after](../evidence/found/proof-wiped-after.txt), [picture](../docs/media/found/found-proof-wiped.png) | [#2857](https://github.com/boxd-sh/virtax/issues/2857) |

# 24 to 27. Four more, found by reading

For `main` at 0fc8f664. Each applies by itself.

| | The fault | The runs | The report |
| --- | --- | --- | --- |
| [24](0024-A-byte-in-etc-passwd-that-is-not-UTF-8-hides-no-user.patch) | One byte in /etc/passwd that is not UTF-8 hides every user of the machine from exec | [before](../evidence/found/passwd-latin1-before.txt), [after](../evidence/found/passwd-latin1-after.txt), [picture](../docs/media/found/found-passwd-latin1.png) | [#2990](https://github.com/boxd-sh/virtax/issues/2990) |
| [25](0025-vx-machine-fs-read-output-writes-to-a-device-or-a-pi.patch) | vx machine fs read --output /dev/null, run as root, replaces /dev/null with a regular file | [before](../evidence/found/read-output-before.txt), [after](../evidence/found/read-output-after.txt), [picture](../docs/media/found/found-read-output.png) | [#2991](https://github.com/boxd-sh/virtax/issues/2991) |
| [26](0026-A-gateway-answers-scp-after-a-file-its-client-could-.patch) | scp -O to a gateway hangs after a file that the client could not read whole | [before](../evidence/found/scp-no-answer-before.txt), [after](../evidence/found/scp-no-answer-after.txt), [picture](../docs/media/found/found-scp-no-answer.png) | [#2992](https://github.com/boxd-sh/virtax/issues/2992) |
| [27](0027-A-gateway-gives-a-directory-received-by-scp-its-mode.patch) | scp -O -r of a directory without write permission through a gateway leaves out all that is in it, for a user other than root | [before](../evidence/found/scp-read-only-before.txt), [after](../evidence/found/scp-read-only-after.txt), [picture](../docs/media/found/found-scp-read-only.png) | [#2993](https://github.com/boxd-sh/virtax/issues/2993) |

# 28 and 29. Two more, found by reading

For `main` at 8b6ae71f. Each applies by itself.

| | The fault | The runs | The report |
| --- | --- | --- | --- |
| [28](0028-SFTP-takes-and-gives-a-name-that-is-not-UTF-8-as-it-.patch) | SFTP through a gateway changes names that are not UTF-8: scp makes one file of two and says nothing, and cannot fetch what it lists | [before](../evidence/found/sftp-names-before.txt), [after](../evidence/found/sftp-names-after.txt), [picture](../docs/media/found/found-sftp-names.png) | [#3022](https://github.com/boxd-sh/virtax/issues/3022) |
| [29](0029-A-directory-an-image-s-layer-empties-holds-nothing-o.patch) | A directory that an image's layer removes and makes again keeps the old files on the machine's disk: opaque whiteouts are not kept to | [before](../evidence/found/opaque-layer-before.txt), [after](../evidence/found/opaque-layer-after.txt), [picture](../docs/media/found/found-opaque-layer.png) | [#3023](https://github.com/boxd-sh/virtax/issues/3023) |

# 30 and 31. Two more, in how an image's layers are merged

For `main` at 7fe5cd00. Each applies by itself. The two touch the same lines; joined by hand, the Go tests pass with both.

| | The fault | The runs | The report |
| --- | --- | --- | --- |
| [30](0030-A-hard-link-keeps-its-file-when-a-later-layer-takes-.patch) | A file with two names in an image loses its content on the machine's disk when a later layer removes or replaces one of them | [before](../evidence/found/kept-links-before.txt), [after](../evidence/found/kept-links-after.txt), [picture](../docs/media/found/found-kept-links.png) | [#3046](https://github.com/boxd-sh/virtax/issues/3046) |
| [31](0031-A-name-an-image-s-layer-writes-from-the-root-is-the-.patch) | An image that replaces a file of a ko image gets no disk, and one that removes a file gets it back: "/app/x" and "app/x" are two files to the layer merge | [before](../evidence/found/rooted-names-before.txt), [after](../evidence/found/rooted-names-after.txt), [picture](../docs/media/found/found-rooted-names.png) | [#3047](https://github.com/boxd-sh/virtax/issues/3047) |

## 32 and 33: name servers and long names

For `main` at 8b14ca6b. Each applies by itself, and both together.

| | The fault | The runs | The report |
| --- | --- | --- | --- |
| [32](0032-A-name-server-that-says-it-cannot-answer-is-passed-o.patch) | A name server that answers SERVFAIL or REFUSED ends a machine's lookup: the next one of name_servers is never asked | [before](../evidence/found/next-name-server-before.txt), [after](../evidence/found/next-name-server-after.txt), [picture](../docs/media/found/found-next-name-server.png) | [#3063](https://github.com/boxd-sh/virtax/issues/3063) |
| [33](0033-A-file-of-the-longest-name-is-read-into-a-file-and-t.patch) | A file whose name is near the longest cannot be saved by vx machine fs read --output, nor told to a machine: File name too long | [before](../evidence/found/long-names-before.txt), [after](../evidence/found/long-names-after.txt), [picture](../docs/media/found/found-long-names.png) | [#3064](https://github.com/boxd-sh/virtax/issues/3064) |

## 34 and 35: the TypeScript SDK

For `main` at 8b14ca6b. Each applies by itself, and both together.

| | The fault | The runs | The report |
| --- | --- | --- | --- |
| [34](0034-A-call-given-up-before-it-is-sent-is-not-sent-and-wh.patch) | TypeScript SDK: a signal aborted just after the call is made is not seen: followed logs and an exec never end, and a move is sent all the same | [before](../evidence/found/aborted-as-it-opens-before.txt), [after](../evidence/found/aborted-as-it-opens-after.txt), [picture](../docs/media/found/found-aborted-as-it-opens.png) | [#3084](https://github.com/boxd-sh/virtax/issues/3084) |
| [35](0035-A-device-given-no-name-at-a-machine-s-making-takes-n.patch) | TypeScript SDK: a device given no name takes one that another device was given, so the machine is refused: name-twice | [before](../evidence/found/device-names-before.txt), [after](../evidence/found/device-names-after.txt), [picture](../docs/media/found/found-device-names.png) | [#3085](https://github.com/boxd-sh/virtax/issues/3085) |

## 36 and 37: the command line

For `main` at e03ca435. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [36](0036-An-interrupt-ends-vx-also-before-the-answer-to-its-c.patch) | `vx machine call`, `logs`, `tunnel`, `fs read` and `fs list` do nothing on Ctrl-C until their answer begins | [before](../evidence/found/interrupted-early-before.txt), [after](../evidence/found/interrupted-early-after.txt), [picture](../docs/media/found/found-interrupted-early.png) | [#3097](https://github.com/boxd-sh/virtax/issues/3097) |
| [37](0037-A-tunnel-that-breaks-resets-the-connection-vx-carrie.patch) | `vx machine tunnel --listen` ends a local connection cleanly when its tunnel breaks, so half a download looks whole | [before](../evidence/found/tunnel-broken-before.txt), [after](../evidence/found/tunnel-broken-after.txt), [picture](../docs/media/found/found-tunnel-broken.png) | [#3098](https://github.com/boxd-sh/virtax/issues/3098) |

## 38 and 39: the installer

For `main` at 4598eeee. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [38](0038-virtax-install-the-file-pools-on-the-layers-file-sys.patch) | `virtax-install` judges each file pool alone, so two that together take the room a worker keeps free get no warning | [before](../evidence/found/pools-together-before.txt), [after](../evidence/found/pools-together-after.txt), [picture](../docs/media/found/found-pools-together.png) | [#3114](https://github.com/boxd-sh/virtax/issues/3114) |
| [39](0039-virtax-install-a-host-that-cannot-be-reached-is-said.patch) | `virtax-install` says "Broken pipe" in place of ssh's own reason when a host cannot be reached at the install step | [before](../evidence/found/ssh-says-why-before.txt), [after](../evidence/found/ssh-says-why-after.txt), [picture](../docs/media/found/found-ssh-says-why.png) | [#3115](https://github.com/boxd-sh/virtax/issues/3115) |

## 40 and 41: a single node

For `main` at 14030a01. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [40](0040-virtax-install-a-single-node-s-firewall-lines-let-in.patch) | On a single node, the firewall lines `virtax-install` gives leave out the console's port, and the API's when it is not 7400 | [before](../evidence/found/firewall-lines-before.txt), [after](../evidence/found/firewall-lines-after.txt), [picture](../docs/media/found/found-firewall-lines.png) | [#3123](https://github.com/boxd-sh/virtax/issues/3123) |
| [41](0041-virtax-install-a-single-node-s-console-and-API-liste.patch) | `virtax-install` takes a single node whose console or API listens on a port the ingress node takes, where it is never reached from outside | [before](../evidence/found/console-port-before.txt), [after](../evidence/found/console-port-after.txt), [picture](../docs/media/found/found-console-port.png) | [#3124](https://github.com/boxd-sh/virtax/issues/3124) |

## 42 and 43: the storage pools

For `main` at b9c4dfc9. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [42](0042-virtax-install-one-pool-name-is-one-NVMe-namespace-o.patch) | `virtax-install` takes one pool name for two NVMe namespaces on two workers, which it refuses for buckets | [before](../evidence/found/one-name-two-namespaces-before.txt), [after](../evidence/found/one-name-two-namespaces-after.txt), [picture](../docs/media/found/found-one-name-two-namespaces.png) | [#3132](https://github.com/boxd-sh/virtax/issues/3132) |
| [43](0043-virtax-install-two-pool-volumes-of-one-namespace-or-.patch) | Two pools that are one NVMe namespace or one file are taken, and the cluster hands out the same bytes twice | [before](../evidence/found/one-volume-twice-before.txt), [after](../evidence/found/one-volume-twice-after.txt), [the harm](../evidence/found/one-volume-twice-shown.txt), [picture](../docs/media/found/found-one-volume-twice.png) | [#3133](https://github.com/boxd-sh/virtax/issues/3133) |

## 44: the network fabric

For `main` at 9e51d3f8.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [44](0044-A-link-s-failed-check-ends-with-the-session-it-faile.patch) | A fabric link whose BFD check failed once carries nothing ever after when the switch comes back without BFD, and is said to be up | [before](../evidence/found/failed-check-stays-before.txt), [after](../evidence/found/failed-check-stays-after.txt), [picture](../docs/media/found/found-failed-check-stays.png) | [#3139](https://github.com/boxd-sh/virtax/issues/3139) |

## 45 and 46: the certificates

For `main` at 13e7bffd. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [45](0045-A-certificate-of-the-cluster-s-own-CA-says-which-key.patch) | Python 3.13 and later refuse every certificate of the cluster's own CA: "Missing Authority Key Identifier" | [before](../evidence/found/signed-by-whom-before.txt), [after](../evidence/found/signed-by-whom-after.txt), [the SDK's check](../evidence/found/signed-by-whom-sdk.txt), [picture](../docs/media/found/found-signed-by-whom.png) | [#3154](https://github.com/boxd-sh/virtax/issues/3154) |
| [46](0046-An-ACME-order-is-kept-while-its-authority-is-only-bu.patch) | An ACME authority that is only busy makes the cluster throw its order away, and order the certificate again | [before](../evidence/found/busy-authority-before.txt), [after](../evidence/found/busy-authority-after.txt), [picture](../docs/media/found/found-busy-authority.png) | [#3155](https://github.com/boxd-sh/virtax/issues/3155) |

## 47 and 48: the worker

For `main` at 31cb8ea8. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [47](0047-A-layer-whose-download-is-cut-is-asked-for-again-as-.patch) | A layer download that is cut fails the disk for good as "no such image", where the same cut of a URL is asked again | [before](../evidence/found/cut-layer-before.txt), [after](../evidence/found/cut-layer-after.txt), [picture](../docs/media/found/found-cut-layer.png) | [#3161](https://github.com/boxd-sh/virtax/issues/3161) |
| [48](0048-An-empty-OpenTelemetry-variable-is-as-one-not-set.patch) | An OpenTelemetry variable that is set and empty stops the worker from starting, telemetry configured or not | [before](../evidence/found/empty-variable-before.txt), [after](../evidence/found/empty-variable-after.txt), [picture](../docs/media/found/found-empty-variable.png) | [#3162](https://github.com/boxd-sh/virtax/issues/3162) |

## 49 and 50: the telemetry and the guest

For `main` at ec50929e. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [49](0049-Durations-told-in-seconds-are-counted-in-buckets-for.patch) | Every duration is counted in buckets made for milliseconds: the dashboards show a p95 of 4.75 s for calls that take 2 ms | [before](../evidence/found/second-buckets-before.txt), [after](../evidence/found/second-buckets-after.txt), [picture](../docs/media/found/found-second-buckets.png) | [#3181](https://github.com/boxd-sh/virtax/issues/3181) |
| [50](0050-A-guest-service-not-configured-yet-is-configured-by-.patch) | A guest service that has not had its config yet when init's library is replaced never gets it | [before](../evidence/found/owed-config-before.txt), [after](../evidence/found/owed-config-after.txt), [picture](../docs/media/found/found-owed-config.png) | [#3182](https://github.com/boxd-sh/virtax/issues/3182) |

## 51 and 52: an image's layers and the command line

For `main` at 3fc9a517. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [51](0051-What-a-layer-removes-stays-removed-when-a-layer-abov.patch) | A directory an image's layer removes comes back with its old files when a later layer makes it again: `RUN rm -rf /app`, then `COPY . /app` | [before](../evidence/found/removed-again-before.txt), [after](../evidence/found/removed-again-after.txt), [picture](../docs/media/found/found-removed-again.png) | [#3221](https://github.com/boxd-sh/virtax/issues/3221) |
| [52](0052-vx-completes-the-parts-of-a-word-in-bash.patch) | In bash, `vx` completes nothing after a `:` or a `=`: `--label env=`, `--block data=` and `--to MACHINE:` get no answer | [before](../evidence/found/bash-words-before.txt), [after](../evidence/found/bash-words-after.txt), [picture](../docs/media/found/found-bash-words.png) | [#3222](https://github.com/boxd-sh/virtax/issues/3222) |

## 53 and 54: the installer's input and a full tunnel

For `main` at 9cb41d2f. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [53](0053-The-installer-hands-ssh-an-empty-input-never-its-own.patch) | `virtax-install up` hands its own standard input to ssh: in a `while read` loop over cluster files, only the first cluster is installed | [before](../evidence/found/installer-input-before.txt), [after](../evidence/found/installer-input-after.txt), [picture](../docs/media/found/found-installer-input.png) | [#3244](https://github.com/boxd-sh/virtax/issues/3244) |
| [54](0054-vx-waits-a-moment-before-it-tries-again-to-take-a-co.patch) | `vx machine tunnel --listen` out of open files writes some 290,000 warnings a second and takes a whole processor | [before](../evidence/found/tunnel-full-before.txt), [after](../evidence/found/tunnel-full-after.txt), [picture](../docs/media/found/found-tunnel-full.png) | [#3245](https://github.com/boxd-sh/virtax/issues/3245) |

## 55 and 56: a closed connection and a full queue

For `main` at 068ff2b7. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [55](0055-A-connection-closed-with-no-answer-and-a-name-server.patch) | A server that closes the connection before it answers fails the disk for good, as "no such image" or an unreadable URL; so does a name server's SERVFAIL | [before](../evidence/found/closed-early-before.txt), [after](../evidence/found/closed-early-after.txt), [picture](../docs/media/found/found-closed-early.png) | [#3265](https://github.com/boxd-sh/virtax/issues/3265) |
| [56](0056-A-tunnel-to-a-socket-whose-queue-is-full-is-answered.patch) | A tunnel to a unix socket whose queue is full never ends, and holds a thread of init after the caller has gone: after 520 of them another socket is not reached either | [before](../evidence/found/full-queue-before.txt), [after](../evidence/found/full-queue-after.txt), [picture](../docs/media/found/found-full-queue.png) | [#3266](https://github.com/boxd-sh/virtax/issues/3266) |

## 57 and 58: a session storm and a busy listing

For `main` at 613ed00a. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [57](0057-A-session-refused-for-an-ended-key-is-asked-for-agai.patch) | S3 Express: a session refused because the key has ended is asked for again with no pause: 7,542 times in five seconds against a stand-in store | [before](../evidence/found/session-storm-before.txt), [after](../evidence/found/session-storm-after.txt), [picture](../docs/media/found/found-session-storm.png) | [#3293](https://github.com/boxd-sh/virtax/issues/3293) |
| [58](0058-A-listing-of-a-bucket-is-asked-again-to-its-deadline.patch) | One SlowDown on the listing at a new bucket pool's first open fails the open: of all its questions only the listing is asked once | [before](../evidence/found/busy-listing-before.txt), [after](../evidence/found/busy-listing-after.txt), [picture](../docs/media/found/found-busy-listing.png) | [#3294](https://github.com/boxd-sh/virtax/issues/3294) |

## 59 and 60: the Python SDK and the host services

For `main` at ffa62d95. Each applies by itself, and both together.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [59](0059-A-joined-command-read-after-its-call-broke-ends-in-t.patch) | Python SDK, blocking client: a command given by `join_again` is waited on for good when it is read once more after its call broke | [before](../evidence/found/joined-hang-before.txt), [after](../evidence/found/joined-hang-after.txt), [picture](../docs/media/found/found-joined-hang.png) | [#3309](https://github.com/boxd-sh/virtax/issues/3309) |
| [60](0060-What-a-host-service-started-is-ended-with-it.patch) | What a host service's program started outlives it: three starts of a service that keeps ending leave three helpers running on the worker | [before](../evidence/found/host-helpers-before.txt), [after](../evidence/found/host-helpers-after.txt), [picture](../docs/media/found/found-host-helpers.png) | [#3310](https://github.com/boxd-sh/virtax/issues/3310) |

## 61: a byte-order mark

For `main` at f8aa223a.

| Patch | The fault | The runs | The report |
|---|---|---|---|
| [61](0061-A-byte-order-mark-in-a-file-or-a-name-is-kept.patch) | TypeScript SDK and console: a byte-order mark is dropped from a file's text, a listed name and a shown path | [before](../evidence/found/byte-order-mark-before.txt), [after](../evidence/found/byte-order-mark-after.txt), [picture](../docs/media/found/found-byte-order-mark.png) | [#3318](https://github.com/boxd-sh/virtax/issues/3318) |
