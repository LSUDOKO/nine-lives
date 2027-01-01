# Found in virtax on the way

63 faults of virtax itself: four that the proofs met, and [six](#six-more-found-by-reading), [fifteen](#fifteen-more-found-by-reading), [four](#four-more-found-by-reading), [two](#two-more-found-by-reading), [two](#two-more-in-how-an-images-layers-are-merged), [two](#two-more-name-servers-and-long-names), [two](#two-more-in-the-typescript-sdk), [two](#two-more-of-the-command-line), [two](#two-more-of-the-installer), [two](#two-more-of-a-single-node), [two](#two-more-of-the-storage-pools), [one](#one-more-of-the-network-fabric), [two](#two-more-of-the-certificates), [two](#two-more-of-the-worker), [two](#two-more-of-the-telemetry-and-the-guest), [two](#two-more-an-images-layers-and-the-command-line), [two](#two-more-the-installers-input-and-a-full-tunnel), [two](#two-more-a-closed-connection-and-a-full-queue), [two](#two-more-a-session-storm-and-a-busy-listing), [two](#two-more-the-python-sdk-and-the-host-services) and [one more](#one-more-a-byte-order-mark) that came from reading its code.

Of the four, the proofs met three on 0.1.22, and all three are in 0.1.23 as well. The fourth was met on 0.1.23, by killing the storage server too. All were reported, and virtax fixed all four in 0.1.24:

| Fault | Issue | What virtax says, as of 28 December 2026 |
| --- | --- | --- |
| [An interrupt that comes while its vector is masked is lost](#an-interrupt-that-comes-while-its-vector-is-masked-is-lost) | [boxd-sh/virtax#2419](https://github.com/boxd-sh/virtax/issues/2419) | Confirmed, for the net's data queues and every disk, on x86-64 and arm64. Fixed in 0.1.24 |
| [A dead monitor's session can end the next one's](#a-dead-monitors-session-can-end-the-next-ones) | [boxd-sh/virtax#2421](https://github.com/boxd-sh/virtax/issues/2421) | Fixed in 0.1.24: deleting the old socket and binding the new one are ordered by one lock |
| [An NMI that KVM gives and does not take back](#an-nmi-that-kvm-gives-and-does-not-take-back) | [boxd-sh/virtax#2422](https://github.com/boxd-sh/virtax/issues/2422) | Confirmed against KVM's own code: a hypervisor under KVM can report such an NMI, a processor never does. The mend here is "KVM's own for that case". virtax adds that a hibernation or a point saved at such a moment by 0.1.22 or 0.1.23 cannot be carried on, and fixed both ends, in 0.1.24 |
| [A storage server killed while it makes a file of a log leaves a volume that is never served again](#a-killed-storage-server-can-leave-a-volume-that-is-never-served-again) | [boxd-sh/virtax#2448](https://github.com/boxd-sh/virtax/issues/2448) | Confirmed with a test of virtax's own on its main branch: "Your reading of the cause is right." Fixed in 0.1.24: a part of a log that was made and not yet sized, or cut short, when its server ended reads as the end of the log, a machine's own read of a short file stays an error, and a volume that is stuck already is served again by the fixed build. Going through the other steps on the worker's own disk, virtax also made a new part's name safe on disk, and stopped several places from taking a file that could not be read for one that is not there |

## A dead monitor's session can end the next one's

`worker/storage/src/blocks.rs`. The storage server serves each volume from a thread, on a socket whose name is made from the volume's. When a monitor dies, two things happen on their own:

- `watch()` sees the death, takes the attachment out of the map, and tells the thread to end. It does not hold `changing`.
- The thread waits for its requests in flight, deletes the socket's file, and ends.

An `Attach` of the same volume in between finds no earlier attachment, so it does not wait for that thread. It binds a new socket at the same path. Then the old thread deletes it, and the new monitor cannot connect: `No such file or directory`, until its five seconds are over.

It was seen in 3 of 100 takeovers in [run 52014449929](https://github.com/LSUDOKO/nine-lives/actions/runs/52014449929). The storage server's own log has both lines, the new attachment first and the failed removal after it.

No write is lost or put over a newer one by it: the storage server counts a volume's writes on their way to the disk across its sessions, and a new session waits until there are none (`Landing` in `vhost/mapped.rs`). An earlier version of this page said otherwise, and was wrong.

In virtax alone this needs a machine started again within milliseconds of its monitor's death, so it is unlikely to be met there. The first thought for a mend in the storage server was for `watch()` to hold `changing` from the release to the end of the thread, as `detach` does. Reading on showed that it would cover less than it should, and [`upstream/`](../upstream) has another, with a test that fails without it: a session's thread deletes the socket only while no later session of the volume is in the map. Nine Lives changes only the monitor, so it does this instead: a monitor that takes a machine on first waits for the old socket's file to be gone. The old thread deletes it only when nothing is in flight.

## An NMI that KVM gives and does not take back

`worker/vmm/src/vm/arch/x86_64/state.rs`. A processor's pending events are read with `KVM_GET_VCPU_EVENTS` and set again with `KVM_SET_VCPU_EVENTS`. On GitHub's Intel runners, where KVM runs under Hyper-V, the first one sometimes says an injected exception of vector 2. Vector 2 is the NMI's, and the second call refuses it with `EINVAL`: the state that KVM gave is one that KVM does not take. The processor stood at an NMI whose delivery an exit had cut short; the same events say that NMIs are masked.

It was seen once in 85 takeovers in [run 52018697498](https://github.com/LSUDOKO/nine-lives/actions/runs/52018697498), and the machine was lost. Killing monitors within 3 ms of their taking a machine on showed it again in [run 52020448125](https://github.com/LSUDOKO/nine-lives/actions/runs/52020448125), with the bytes of the events in the log.

virtax reads and sets the events the same way when it moves a machine or puts it to sleep, so I expect that such a machine cannot be restored there either. I have not tried that. The patch mends it where the events are read, for both: the exception is said as what it is, an NMI to be injected again. The mark that NMIs are blocked goes with it. With that mark left, an Intel host refused to enter the processor, once in some 750 takeovers ([run 52021990437](https://github.com/LSUDOKO/nine-lives/actions/runs/52021990437), `entry failed: 0x80000021`).

## An interrupt that comes while its vector is masked is lost

`worker/vmm/src/vm/interrupts.rs`. The test `an_interrupt_raised_by_the_event_alone_while_masked_comes_once_unmasked` shows it with KVM's own interrupt controller. A net's interrupts are raised by vhost and a disk's by the storage server, both by writing to an eventfd that KVM turns into the message its route says. When a guest masks a vector, the monitor takes the route away. What is written to the eventfd from then until the vector is unmasked goes nowhere, and nobody is told: the pending bit is set only for interrupts that the monitor raises itself.

A guest masks a vector whenever it moves it to another processor, and it moves all of those of a processor that goes. If the answer to the last request comes in that moment, the guest waits for the interrupt and vhost waits for the guest, and the device is silent from then on.

It was first seen with kills, in the shapes of [run 52021989330](https://github.com/LSUDOKO/nine-lives/actions/runs/52021989330), so it looked like a fault of Nine Lives. The log said otherwise: a net fell silent as the machine gave up processors, with no death near it, and the next death brought it back. `prove/shrink` therefore kills nothing:

| Monitor | Rounds of resizing | What fell silent |
| --- | --- | --- |
| virtax's own | 1,194, in 16 tries | The machine's net: no answer for 15 seconds, when the proof gives up, in round 24 of [one of them](https://github.com/LSUDOKO/nine-lives/actions/runs/52025064753) |
| With the mend | 1,230, in 16 tries | Nothing |

One against none is too few to show the mend by itself, and that the one is this fault is my reading of it: when nothing answers, the proof cannot see whether the count and the disk go on. The test `an_interrupt_raised_by_the_event_alone_while_masked_comes_once_unmasked` does: with KVM's own interrupt controller it fails without the mend and passes with it. It needs `/dev/kvm`, so it is run by hand, as virtax's other tests of that file are.

The mend in Nine Lives v0.2.0 was that a vector which gets a route again is raised once. Drivers take an interrupt with nothing behind it for none. virtax [does it more exactly](https://github.com/boxd-sh/virtax/issues/2419) since 0.1.24: it takes the event away from KVM while the vector is masked, so that what is raised stays counted and is delivered once. So our patch is gone.

It had covered one more case, though. What was raised on a masked vector as the monitor died is counted nowhere that outlives the monitor. For that case alone a new monitor still raises such a vector once ([patch 0010](../patches/0010-Raise-a-vector-that-was-masked-as-its-monitor-died.patch)).

## A killed storage server can leave a volume that is never served again

`worker/storage/src/engine/store.rs`. This one needs no monitor to die: it is the storage server's own, and showed when `prove/kills --target storage` killed the server together with the monitor.

A live layer's log is cut into files of 64 MiB. `LayerStore::file()` makes such a file with `create(true)`, and gives it its length with `set_len` by a second call. A server that is killed between the two leaves a file of no bytes. The next server takes any file that exists for a whole segment (`has_ordinal`), reads a block from it while it replays the log, and gets `UnexpectedEof`. That error ends `recovered()` before `cut_past` would have given the file its length again. So nothing changes, and every Attach of the volume fails from then on:

```
a volume cannot be served volume=dsk_104d01b41094e57197c7 cause=reading layer lyr_52afe991379e23948199 locally: failed to fill whole buffer
```

[Run 52085921755](https://github.com/LSUDOKO/nine-lives/actions/runs/52085921755) met it after 58 kills of the storage server, about 1.5 s apart, under synced writes. The machine lived through all 60 kills, and every block it had read back until then was right. Its disk did not come back after the last two. `evidence/2026-12-27-places/storage-lost-volume.txt` has the storage server's lines.

Nothing that was answered is lost by it, as far as the code says: the write that made the file had no answer yet. But what the pool does not have yet is only in these files, so the layer's folder must not be taken away to get the volume back.

Nine Lives does not build the storage server, so nothing is mended here. Until virtax fixed it in 0.1.24, the proof did what an operator would: while the server was down it gave a file that was too short its 64 MiB, and kept each such file and its length in the result (`storage.segments_lengthened`). Since then it only starts the server again. The mend that the server needs is to take the end of a file for the end of the log while it replays its own log, and to let `cut_past` do the rest. [`upstream/`](../upstream) has it as a patch for virtax 0.1.23, with tests that fail without it, and says what it does not cover.

## Six more, found by reading

These six were not met by the proofs. They were found by reading virtax's code, on its main branch of 28 December 2026 (28426232), and the same code is in 0.1.25. Each has a test that fails there and passes with the mend. No test ran on a real cluster, and each report says what was a stand-in. They are not faults of machines that die, so Nine Lives does not carry these mends.

| Fault | Where | What it was shown on | Mend | Reported |
| --- | --- | --- | --- | --- |
| **`vx machine exec --input` and `vx machine tunnel` stand still for good when much data goes both ways** | `cli/src/inside.rs`: while standard input waits for room to send, nothing takes the output or the signals | the real `vx`, against a stand-in for the control node | [0003](../upstream/0003-vx-takes-what-a-command-or-a-tunnel-sends-while-its-.patch) | [#2817](https://github.com/boxd-sh/virtax/issues/2817) |
| **A signal never reaches a command that is not reading its input** | `guest/init/src/exec.rs`: the signal waits in one queue behind the input | virtax's init, run on a laptop | [0004](../upstream/0004-A-signal-reaches-a-command-that-leaves-its-input-unr.patch) | [#2818](https://github.com/boxd-sh/virtax/issues/2818) |
| **`join_again` and `joinAgain` lose the end of a command's input, and the command waits for good** | `inside.py` of the Python SDK and `machines.ts` of the TypeScript one: the bytes are kept, and not that the input was ended | both SDKs, against a stand-in for the control node | [0005](../upstream/0005-A-join-again-types-the-end-that-was-typed-so-a-comma.patch) | [#2819](https://github.com/boxd-sh/virtax/issues/2819) |
| **A guest's `ethtool -L` never returns, and holds the lock that every change of a net needs** | `worker/vmm/src/vm/virtio/net.rs`: the control queue asks for no kick after its first command | a real guest on virtax's monitor | [0006](../upstream/0006-A-net-s-control-queue-asks-its-driver-to-kick-for-ea.patch) | [#2820](https://github.com/boxd-sh/virtax/issues/2820) |
| **A disk grown while its storage server restarts keeps its old size in the running machine** | `worker/vmm/src/vm/virtio/vhost_user.rs`: the new size is read as the link comes back, and the guest is not told | a real guest on virtax's monitor, with a stand-in for the storage server | [0007](../upstream/0007-A-disk-that-grew-while-its-storage-server-was-away-i.patch) | [#2821](https://github.com/boxd-sh/virtax/issues/2821) |
| **A save of memory tried again after one failed write starts over in a second set of places** | `worker/storage/src/engine/memory.rs`: the list of places the layer holds is read once, before the first try | virtax's storage engine, with a pool that refuses one write | [0008](../upstream/0008-A-save-tried-again-goes-on-in-the-places-its-first-t.patch) | [#2822](https://github.com/boxd-sh/virtax/issues/2822) |

<p align="center">
  <img src="media/found/found-both-ways.png" alt="A terminal: the test for #2817 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2817, without the mend and with it. <a href="../evidence/found/both-ways-before.txt">Before</a>, <a href="../evidence/found/both-ways-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="media/found/found-signal.png" alt="A terminal: the test for #2818 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2818, without the mend and with it. <a href="../evidence/found/signal-before.txt">Before</a>, <a href="../evidence/found/signal-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="media/found/found-join-again.png" alt="A terminal: the test for #2819 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2819, without the mend and with it. <a href="../evidence/found/join-again-before.txt">Before</a>, <a href="../evidence/found/join-again-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="media/found/found-channels.png" alt="A terminal: the test for #2820 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2820, without the mend and with it. <a href="../evidence/found/channels-before.txt">Before</a>, <a href="../evidence/found/channels-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="media/found/found-grown.png" alt="A terminal: the test for #2821 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2821, without the mend and with it. <a href="../evidence/found/grown-before.txt">Before</a>, <a href="../evidence/found/grown-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="media/found/found-save.png" alt="A terminal: the test for #2822 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2822, without the mend and with it. <a href="../evidence/found/save-before.txt">Before</a>, <a href="../evidence/found/save-after.txt">after</a></sub>
</p>

## Fifteen more, found by reading

In virtax 0.1.25, and on `main` at 5d1c5bb3. Each has a test that fails on virtax as it is and passes with the mend, run on a laptop. None was tried on a cluster that runs, and each report says what was not tried.

| The fault | The runs | The mend | The report |
| --- | --- | --- | --- |
| A request that the object store timed out, HTTP 408 or S3's 400 RequestTimeout, is taken for a refusal and not asked again | [before](../evidence/found/store-408-before.txt), [after](../evidence/found/store-408-after.txt), [picture](media/found/found-store-408.png) | [0009](../upstream/0009-storage-bucket-a-request-the-store-timed-out-is-aske.patch) | [#2843](https://github.com/boxd-sh/virtax/issues/2843) |
| At a short pool, a loan with one header that cannot be written leaves the rest of its places held: the reserve drains and the disk stops being pushed | [before](../evidence/found/loan-before.txt), [after](../evidence/found/loan-after.txt), [picture](media/found/found-loan.png) | [0010](../upstream/0010-A-loan-whose-header-the-pool-refuses-gives-back-ever.patch) | [#2844](https://github.com/boxd-sh/virtax/issues/2844) |
| The cookies of an HTTP/2 request go on to the machine as several Cookie fields: an app behind an http host can lose the session cookie | [before](../evidence/found/h2-cookies-before.txt), [after](../evidence/found/h2-cookies-after.txt), [picture](media/found/found-h2-cookies.png) | [0011](../upstream/0011-The-ingress-joins-the-Cookie-fields-of-an-HTTP-2-req.patch) | [#2845](https://github.com/boxd-sh/virtax/issues/2845) |
| TypeScript SDK: an exec that is given up answers code 128 and part of the output, as if the command had ended | [before](../evidence/found/exec-given-up-before.txt), [after](../evidence/found/exec-given-up-after.txt), [picture](media/found/found-exec-given-up.png) | [0012](../upstream/0012-TypeScript-SDK-a-command-given-up-fails-with-the-rea.patch) | [#2846](https://github.com/boxd-sh/virtax/issues/2846) |
| A disk that is grown while it is still made from its image is answered with the new size, and has the image's size once it is made | [before](../evidence/found/grow-lost-before.txt), [after](../evidence/found/grow-lost-after.txt), [picture](media/found/found-grow-lost.png) | [0013](../upstream/0013-Keep-the-size-a-disk-is-grown-to-while-it-is-made.patch) | [#2847](https://github.com/boxd-sh/virtax/issues/2847) |
| The ingress cuts a download short when the caller stops reading for more than 60 s near its end | [before](../evidence/found/slow-tail-before.txt), [after](../evidence/found/slow-tail-after.txt), [picture](media/found/found-slow-tail.png) | [0014](../upstream/0014-The-ingress-closes-no-connection-as-idle-while-its-c.patch) | [#2848](https://github.com/boxd-sh/virtax/issues/2848) |
| A memory shrink asked a second time, and again not given up whole by the guest, leaves the record at what was asked and not at what the machine has | [before](../evidence/found/shrink-again-before.txt), [after](../evidence/found/shrink-again-after.txt), [picture](media/found/found-shrink-again.png) | [0015](../upstream/0015-A-shrink-asked-again-and-not-given-up-tells-the-reco.patch) | [#2849](https://github.com/boxd-sh/virtax/issues/2849) |
| vx exits 0 and says nothing when its output cannot be written, as on a full disk: vx machine fs read m /srv/dump.sql > dump.sql leaves no whole file | [before](../evidence/found/vx-full-disk-before.txt), [after](../evidence/found/vx-full-disk-after.txt), [picture](media/found/found-vx-full-disk.png) | [0016](../upstream/0016-vx-what-cannot-be-written-to-standard-output-is-an-e.patch) | [#2850](https://github.com/boxd-sh/virtax/issues/2850) |
| TypeScript SDK: a signal that is aborted already is not looked at: the call is made, and a follow or a wait under it does not end | [before](../evidence/found/aborted-first-before.txt), [after](../evidence/found/aborted-first-after.txt), [picture](media/found/found-aborted-first.png) | [0017](../upstream/0017-TypeScript-SDK-a-signal-aborted-before-the-call-give.patch) | [#2851](https://github.com/boxd-sh/virtax/issues/2851) |
| ssh -L 5173:localhost:5173 through a gateway is refused when the server in the machine listens on ::1 only | [before](../evidence/found/forward-localhost-before.txt), [after](../evidence/found/forward-localhost-after.txt), [picture](media/found/found-forward-localhost.png) | [0018](../upstream/0018-A-forward-to-localhost-over-SSH-reaches-what-listens.patch) | [#2852](https://github.com/boxd-sh/virtax/issues/2852) |
| A draining worker stays draining when the last machine on it leaves before it ran there, as when its start is given up | [before](../evidence/found/drain-never-ends-before.txt), [after](../evidence/found/drain-never-ends-after.txt), [picture](media/found/found-drain-never-ends.png) | [0019](../upstream/0019-Drain-a-worker-once-the-last-start-on-it-ends.patch) | [#2853](https://github.com/boxd-sh/virtax/issues/2853) |
| A host service whose registry does not answer while the worker starts keeps its old image until the worker is started again | [before](../evidence/found/service-old-image-before.txt), [after](../evidence/found/service-old-image-after.txt), [picture](media/found/found-service-old-image.png) | [0020](../upstream/0020-A-host-service-whose-registry-did-not-answer-is-held.patch) | [#2854](https://github.com/boxd-sh/virtax/issues/2854) |
| A machine started from a point, or renamed, loses every other 127.0.0.1 line of its /etc/hosts | [before](../evidence/found/hosts-names-lost-before.txt), [after](../evidence/found/hosts-names-lost-after.txt), [picture](media/found/found-hosts-names-lost.png) | [0021](../upstream/0021-Init-renames-only-the-machine-s-own-line-in-etc-host.patch) | [#2855](https://github.com/boxd-sh/virtax/issues/2855) |
| virtax.worker.cpu.busy counts the time spent running machines twice: a host that is half idle is shown as 67% busy | [before](../evidence/found/cpu-guest-twice-before.txt), [after](../evidence/found/cpu-guest-twice-after.txt), [picture](media/found/found-cpu-guest-twice.png) | [0022](../upstream/0022-The-time-a-worker-s-processors-run-machines-is-count.patch) | [#2856](https://github.com/boxd-sh/virtax/issues/2856) |
| Certificates for example.com and &#42;.example.com that are issued at the same time by dns-01: the first to be proven deletes the other's proof | [before](../evidence/found/proof-wiped-before.txt), [after](../evidence/found/proof-wiped-after.txt), [picture](media/found/found-proof-wiped.png) | [0023](../upstream/0023-Keep-another-certificate-s-proof-under-a-shared-name.patch) | [#2857](https://github.com/boxd-sh/virtax/issues/2857) |

## Four more, found by reading

In virtax 0.1.26, and on `main` at 0fc8f664. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container without KVM. None was tried on a cluster that runs, and each report says what was not tried.

| The fault | The runs | The mend | The report |
| --- | --- | --- | --- |
| One byte in /etc/passwd that is not UTF-8 hides every user of the machine from exec | [before](../evidence/found/passwd-latin1-before.txt), [after](../evidence/found/passwd-latin1-after.txt), [picture](media/found/found-passwd-latin1.png) | [0024](../upstream/0024-A-byte-in-etc-passwd-that-is-not-UTF-8-hides-no-user.patch) | [#2990](https://github.com/boxd-sh/virtax/issues/2990) |
| vx machine fs read --output /dev/null, run as root, replaces /dev/null with a regular file | [before](../evidence/found/read-output-before.txt), [after](../evidence/found/read-output-after.txt), [picture](media/found/found-read-output.png) | [0025](../upstream/0025-vx-machine-fs-read-output-writes-to-a-device-or-a-pi.patch) | [#2991](https://github.com/boxd-sh/virtax/issues/2991) |
| scp -O to a gateway hangs after a file that the client could not read whole | [before](../evidence/found/scp-no-answer-before.txt), [after](../evidence/found/scp-no-answer-after.txt), [picture](media/found/found-scp-no-answer.png) | [0026](../upstream/0026-A-gateway-answers-scp-after-a-file-its-client-could-.patch) | [#2992](https://github.com/boxd-sh/virtax/issues/2992) |
| scp -O -r of a directory without write permission through a gateway leaves out all that is in it, for a user other than root | [before](../evidence/found/scp-read-only-before.txt), [after](../evidence/found/scp-read-only-after.txt), [picture](media/found/found-scp-read-only.png) | [0027](../upstream/0027-A-gateway-gives-a-directory-received-by-scp-its-mode.patch) | [#2993](https://github.com/boxd-sh/virtax/issues/2993) |

## Two more, found by reading

In virtax 0.1.26, and on `main` at 8b6ae71f. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container without KVM. Neither was tried on a cluster that runs, and each report says what was not tried.

| The fault | The runs | The mend | The report |
| --- | --- | --- | --- |
| SFTP through a gateway changes names that are not UTF-8: scp makes one file of two and says nothing, and cannot fetch what it lists | [before](../evidence/found/sftp-names-before.txt), [after](../evidence/found/sftp-names-after.txt), [picture](media/found/found-sftp-names.png) | [0028](../upstream/0028-SFTP-takes-and-gives-a-name-that-is-not-UTF-8-as-it-.patch) | [#3022](https://github.com/boxd-sh/virtax/issues/3022) |
| A directory that an image's layer removes and makes again keeps the old files on the machine's disk: opaque whiteouts are not kept to | [before](../evidence/found/opaque-layer-before.txt), [after](../evidence/found/opaque-layer-after.txt), [picture](media/found/found-opaque-layer.png) | [0029](../upstream/0029-A-directory-an-image-s-layer-empties-holds-nothing-o.patch) | [#3023](https://github.com/boxd-sh/virtax/issues/3023) |

## Two more, in how an image's layers are merged

In virtax 0.1.26, and on `main` at 7fe5cd00. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container without KVM. No machine was started from the disks, and each report says what was not tried.

| The fault | The runs | The mend | The report |
| --- | --- | --- | --- |
| A file with two names in an image loses its content on the machine's disk when a later layer removes or replaces one of them | [before](../evidence/found/kept-links-before.txt), [after](../evidence/found/kept-links-after.txt), [picture](media/found/found-kept-links.png) | [0030](../upstream/0030-A-hard-link-keeps-its-file-when-a-later-layer-takes-.patch) | [#3046](https://github.com/boxd-sh/virtax/issues/3046) |
| An image that replaces a file of a ko image gets no disk, and one that removes a file gets it back: "/app/x" and "app/x" are two files to the layer merge | [before](../evidence/found/rooted-names-before.txt), [after](../evidence/found/rooted-names-after.txt), [picture](media/found/found-rooted-names.png) | [0031](../upstream/0031-A-name-an-image-s-layer-writes-from-the-root-is-the-.patch) | [#3047](https://github.com/boxd-sh/virtax/issues/3047) |

## Two more: name servers and long names

In virtax 0.1.24 to 0.1.26, and on `main` at 8b14ca6b. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container without KVM. No machine was started, and each report says what was not tried.

| The fault | The runs | The mend | The report |
| --- | --- | --- | --- |
| A name server that answers SERVFAIL or REFUSED ends a machine's lookup: the next one of name_servers is never asked | [before](../evidence/found/next-name-server-before.txt), [after](../evidence/found/next-name-server-after.txt), [picture](media/found/found-next-name-server.png) | [0032](../upstream/0032-A-name-server-that-says-it-cannot-answer-is-passed-o.patch) | [#3063](https://github.com/boxd-sh/virtax/issues/3063) |
| A file whose name is near the longest cannot be saved by vx machine fs read --output, nor told to a machine: File name too long | [before](../evidence/found/long-names-before.txt), [after](../evidence/found/long-names-after.txt), [picture](media/found/found-long-names.png) | [0033](../upstream/0033-A-file-of-the-longest-name-is-read-into-a-file-and-t.patch) | [#3064](https://github.com/boxd-sh/virtax/issues/3064) |

## Two more, in the TypeScript SDK

In virtax 0.1.24 to 0.1.26, and on `main` at 8b14ca6b. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container against the SDK's own fake server. No real cluster was asked, and each report says what was not tried.

| The fault | The runs | The mend | The report |
| --- | --- | --- | --- |
| TypeScript SDK: a signal aborted just after the call is made is not seen: followed logs and an exec never end, and a move is sent all the same | [before](../evidence/found/aborted-as-it-opens-before.txt), [after](../evidence/found/aborted-as-it-opens-after.txt), [picture](media/found/found-aborted-as-it-opens.png) | [0034](../upstream/0034-A-call-given-up-before-it-is-sent-is-not-sent-and-wh.patch) | [#3084](https://github.com/boxd-sh/virtax/issues/3084) |
| TypeScript SDK: a device given no name takes one that another device was given, so the machine is refused: name-twice | [before](../evidence/found/device-names-before.txt), [after](../evidence/found/device-names-after.txt), [picture](media/found/found-device-names.png) | [0035](../upstream/0035-A-device-given-no-name-at-a-machine-s-making-takes-n.patch) | [#3085](https://github.com/boxd-sh/virtax/issues/3085) |

## Two more of the command line

In virtax 0.1.24 to 0.1.27, and on `main` at e03ca435; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container against a stand-in for the control node. No real cluster was asked.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| `vx machine call`, `logs`, `tunnel`, `fs read` and `fs list` do nothing on Ctrl-C until their answer begins | [before](../evidence/found/interrupted-early-before.txt), [after](../evidence/found/interrupted-early-after.txt), [picture](media/found/found-interrupted-early.png) | [0036](../upstream/0036-An-interrupt-ends-vx-also-before-the-answer-to-its-c.patch) | [#3097](https://github.com/boxd-sh/virtax/issues/3097) |
| `vx machine tunnel --listen` ends a local connection cleanly when its tunnel breaks, so half a download looks whole | [before](../evidence/found/tunnel-broken-before.txt), [after](../evidence/found/tunnel-broken-after.txt), [picture](media/found/found-tunnel-broken.png) | [0037](../upstream/0037-A-tunnel-that-breaks-resets-the-connection-vx-carrie.patch) | [#3098](https://github.com/boxd-sh/virtax/issues/3098) |

## Two more of the installer

In virtax 0.1.24 to 0.1.27, and on `main` at 4598eeee; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No real host was installed.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| `virtax-install` judges each file pool alone, so two that together take the room a worker keeps free get no warning | [before](../evidence/found/pools-together-before.txt), [after](../evidence/found/pools-together-after.txt), [picture](media/found/found-pools-together.png) | [0038](../upstream/0038-virtax-install-the-file-pools-on-the-layers-file-sys.patch) | [#3114](https://github.com/boxd-sh/virtax/issues/3114) |
| `virtax-install` says "Broken pipe" in place of ssh's own reason when a host cannot be reached at the install step | [before](../evidence/found/ssh-says-why-before.txt), [after](../evidence/found/ssh-says-why-after.txt), [picture](media/found/found-ssh-says-why.png) | [0039](../upstream/0039-virtax-install-a-host-that-cannot-be-reached-is-said.patch) | [#3115](https://github.com/boxd-sh/virtax/issues/3115) |

## Two more of a single node

In virtax 0.1.24 to 0.1.27, and on `main` at 14030a01; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No real host was installed, and no real firewall was on.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| On a single node, the firewall lines `virtax-install` gives leave out the console's port, and the API's when it is not 7400 | [before](../evidence/found/firewall-lines-before.txt), [after](../evidence/found/firewall-lines-after.txt), [picture](media/found/found-firewall-lines.png) | [0040](../upstream/0040-virtax-install-a-single-node-s-firewall-lines-let-in.patch) | [#3123](https://github.com/boxd-sh/virtax/issues/3123) |
| `virtax-install` takes a single node whose console or API listens on a port the ingress node takes, where it is never reached from outside | [before](../evidence/found/console-port-before.txt), [after](../evidence/found/console-port-after.txt), [picture](media/found/found-console-port.png) | [0041](../upstream/0041-virtax-install-a-single-node-s-console-and-API-liste.patch) | [#3124](https://github.com/boxd-sh/virtax/issues/3124) |

## Two more of the storage pools

In virtax 0.1.24 to 0.1.27, and on `main` at b9c4dfc9; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No real NVMe target was reached.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| `virtax-install` takes one pool name for two NVMe namespaces on two workers, which it refuses for buckets | [before](../evidence/found/one-name-two-namespaces-before.txt), [after](../evidence/found/one-name-two-namespaces-after.txt), [picture](media/found/found-one-name-two-namespaces.png) | [0042](../upstream/0042-virtax-install-one-pool-name-is-one-NVMe-namespace-o.patch) | [#3132](https://github.com/boxd-sh/virtax/issues/3132) |
| Two pools that are one NVMe namespace or one file are taken, and the cluster hands out the same bytes twice | [before](../evidence/found/one-volume-twice-before.txt), [after](../evidence/found/one-volume-twice-after.txt), [the harm](../evidence/found/one-volume-twice-shown.txt), [picture](media/found/found-one-volume-twice.png) | [0043](../upstream/0043-virtax-install-two-pool-volumes-of-one-namespace-or-.patch) | [#3133](https://github.com/boxd-sh/virtax/issues/3133) |

## One more of the network fabric

In virtax 0.1.24 to 0.1.28, and on `main` at 9e51d3f8; the tests ran on `main`, the versions are by reading. It has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No real switch was run.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| A fabric link whose BFD check failed once carries nothing ever after when the switch comes back without BFD, and is said to be up | [before](../evidence/found/failed-check-stays-before.txt), [after](../evidence/found/failed-check-stays-after.txt), [picture](media/found/found-failed-check-stays.png) | [0044](../upstream/0044-A-link-s-failed-check-ends-with-the-session-it-faile.patch) | [#3139](https://github.com/boxd-sh/virtax/issues/3139) |

## Two more of the certificates

In virtax 0.1.24 to 0.1.28, and on `main` at 13e7bffd; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No cluster was installed and no real ACME authority was asked.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| Python 3.13 and later refuse every certificate of the cluster's own CA: "Missing Authority Key Identifier" | [before](../evidence/found/signed-by-whom-before.txt), [after](../evidence/found/signed-by-whom-after.txt), [the SDK's check](../evidence/found/signed-by-whom-sdk.txt), [picture](media/found/found-signed-by-whom.png) | [0045](../upstream/0045-A-certificate-of-the-cluster-s-own-CA-says-which-key.patch) | [#3154](https://github.com/boxd-sh/virtax/issues/3154) |
| An ACME authority that is only busy makes the cluster throw its order away, and order the certificate again | [before](../evidence/found/busy-authority-before.txt), [after](../evidence/found/busy-authority-after.txt), [picture](media/found/found-busy-authority.png) | [0046](../upstream/0046-An-ACME-order-is-kept-while-its-authority-is-only-bu.patch) | [#3155](https://github.com/boxd-sh/virtax/issues/3155) |

## Two more of the worker

In virtax 0.1.24 to 0.1.28, and on `main` at 31cb8ea8; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No cluster was installed and no real registry was asked.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| A layer download that is cut fails the disk for good as "no such image", where the same cut of a URL is asked again | [before](../evidence/found/cut-layer-before.txt), [after](../evidence/found/cut-layer-after.txt), [picture](media/found/found-cut-layer.png) | [0047](../upstream/0047-A-layer-whose-download-is-cut-is-asked-for-again-as-.patch) | [#3161](https://github.com/boxd-sh/virtax/issues/3161) |
| An OpenTelemetry variable that is set and empty stops the worker from starting, telemetry configured or not | [before](../evidence/found/empty-variable-before.txt), [after](../evidence/found/empty-variable-after.txt), [picture](media/found/found-empty-variable.png) | [0048](../upstream/0048-An-empty-OpenTelemetry-variable-is-as-one-not-set.patch) | [#3162](https://github.com/boxd-sh/virtax/issues/3162) |

## Two more of the telemetry and the guest

In virtax 0.1.24 to 0.1.29, and on `main` at ec50929e; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No cluster was installed and no machine was started.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| Every duration is counted in buckets made for milliseconds: the dashboards show a p95 of 4.75 s for calls that take 2 ms | [before](../evidence/found/second-buckets-before.txt), [after](../evidence/found/second-buckets-after.txt), [picture](media/found/found-second-buckets.png) | [0049](../upstream/0049-Durations-told-in-seconds-are-counted-in-buckets-for.patch) | [#3181](https://github.com/boxd-sh/virtax/issues/3181) |
| A guest service that has not had its config yet when init's library is replaced never gets it | [before](../evidence/found/owed-config-before.txt), [after](../evidence/found/owed-config-after.txt), [picture](media/found/found-owed-config.png) | [0050](../upstream/0050-A-guest-service-not-configured-yet-is-configured-by-.patch) | [#3182](https://github.com/boxd-sh/virtax/issues/3182) |

## Two more: an image's layers and the command line

In virtax 0.1.24 to 0.1.29, and on `main` at 3fc9a517; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No cluster was installed and no machine was started.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| A directory an image's layer removes comes back with its old files when a later layer makes it again: `RUN rm -rf /app`, then `COPY . /app` | [before](../evidence/found/removed-again-before.txt), [after](../evidence/found/removed-again-after.txt), [picture](media/found/found-removed-again.png) | [0051](../upstream/0051-What-a-layer-removes-stays-removed-when-a-layer-abov.patch) | [#3221](https://github.com/boxd-sh/virtax/issues/3221) |
| In bash, `vx` completes nothing after a `:` or a `=`: `--label env=`, `--block data=` and `--to MACHINE:` get no answer | [before](../evidence/found/bash-words-before.txt), [after](../evidence/found/bash-words-after.txt), [picture](media/found/found-bash-words.png) | [0052](../upstream/0052-vx-completes-the-parts-of-a-word-in-bash.patch) | [#3222](https://github.com/boxd-sh/virtax/issues/3222) |

## Two more: the installer's input and a full tunnel

In virtax 0.1.24 to 0.1.29, and on `main` at 9cb41d2f; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No cluster was installed and no machine was started.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| `virtax-install up` hands its own standard input to ssh: in a `while read` loop over cluster files, only the first cluster is installed | [before](../evidence/found/installer-input-before.txt), [after](../evidence/found/installer-input-after.txt), [picture](media/found/found-installer-input.png) | [0053](../upstream/0053-The-installer-hands-ssh-an-empty-input-never-its-own.patch) | [#3244](https://github.com/boxd-sh/virtax/issues/3244) |
| `vx machine tunnel --listen` out of open files writes some 290,000 warnings a second and takes a whole processor | [before](../evidence/found/tunnel-full-before.txt), [after](../evidence/found/tunnel-full-after.txt), [picture](media/found/found-tunnel-full.png) | [0054](../upstream/0054-vx-waits-a-moment-before-it-tries-again-to-take-a-co.patch) | [#3245](https://github.com/boxd-sh/virtax/issues/3245) |

## Two more: a closed connection and a full queue

In virtax 0.1.24 to 0.1.29, and on `main` at 068ff2b7; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container. No cluster was installed and no machine was started.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| A server that closes the connection before it answers fails the disk for good, as "no such image" or an unreadable URL; so does a name server's SERVFAIL | [before](../evidence/found/closed-early-before.txt), [after](../evidence/found/closed-early-after.txt), [picture](media/found/found-closed-early.png) | [0055](../upstream/0055-A-connection-closed-with-no-answer-and-a-name-server.patch) | [#3265](https://github.com/boxd-sh/virtax/issues/3265) |
| A tunnel to a unix socket whose queue is full never ends, and holds a thread of init after the caller has gone: after 520 of them another socket is not reached either | [before](../evidence/found/full-queue-before.txt), [after](../evidence/found/full-queue-after.txt), [picture](media/found/found-full-queue.png) | [0056](../upstream/0056-A-tunnel-to-a-socket-whose-queue-is-full-is-answered.patch) | [#3266](https://github.com/boxd-sh/virtax/issues/3266) |

## Two more: a session storm and a busy listing

In virtax 0.1.24 to 0.1.29, and on `main` at 613ed00a; the tests ran on `main`, the versions are by reading. Each has a test that fails on virtax as it is and passes with the mend, run in a cloud container against virtax's own stand-in store. No cluster was installed and AWS was not asked.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| S3 Express: a session refused because the key has ended is asked for again with no pause: 7,542 times in five seconds against a stand-in store | [before](../evidence/found/session-storm-before.txt), [after](../evidence/found/session-storm-after.txt), [picture](media/found/found-session-storm.png) | [0057](../upstream/0057-A-session-refused-for-an-ended-key-is-asked-for-agai.patch) | [#3293](https://github.com/boxd-sh/virtax/issues/3293) |
| One SlowDown on the listing at a new bucket pool's first open fails the open: of all its questions only the listing is asked once | [before](../evidence/found/busy-listing-before.txt), [after](../evidence/found/busy-listing-after.txt), [picture](media/found/found-busy-listing.png) | [0058](../upstream/0058-A-listing-of-a-bucket-is-asked-again-to-its-deadline.patch) | [#3294](https://github.com/boxd-sh/virtax/issues/3294) |

## Two more: the Python SDK and the host services

In virtax 0.1.24 to 0.1.29, and on `main` at ffa62d95; the tests ran on `main`, the versions are by reading. Each has tests that fail on virtax as it is and pass with the mend, run in a cloud container. No cluster was installed: the SDK ran against virtax's own fake of its control API.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| Python SDK, blocking client: a command given by `join_again` is waited on for good when it is read once more after its call broke | [before](../evidence/found/joined-hang-before.txt), [after](../evidence/found/joined-hang-after.txt), [picture](media/found/found-joined-hang.png) | [0059](../upstream/0059-A-joined-command-read-after-its-call-broke-ends-in-t.patch) | [#3309](https://github.com/boxd-sh/virtax/issues/3309) |
| What a host service's program started outlives it: three starts of a service that keeps ending leave three helpers running on the worker | [before](../evidence/found/host-helpers-before.txt), [after](../evidence/found/host-helpers-after.txt), [picture](media/found/found-host-helpers.png) | [0060](../upstream/0060-What-a-host-service-started-is-ended-with-it.patch) | [#3310](https://github.com/boxd-sh/virtax/issues/3310) |

## One more: a byte-order mark

In virtax 0.1.11 to 0.1.29, and on `main` at f8aa223a; the tests ran on `main`, the versions are by reading. Three tests fail on virtax as it is and pass with the mend, run in a cloud container against virtax's own fake of its control API. The console was not opened, and no cluster was installed.

| The fault | The runs | The mend | The report |
|---|---|---|---|
| TypeScript SDK and console: a byte-order mark is dropped from a file's text, a listed name and a shown path | [before](../evidence/found/byte-order-mark-before.txt), [after](../evidence/found/byte-order-mark-after.txt), [picture](media/found/found-byte-order-mark.png) | [0061](../upstream/0061-A-byte-order-mark-in-a-file-or-a-name-is-kept.patch) | [#3318](https://github.com/boxd-sh/virtax/issues/3318) |
