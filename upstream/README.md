# A mend offered to virtax

Nine Lives does not build what is in this folder. It is a patch for virtax's storage server, which is a program of its own and is taken as virtax ships it. The patch is here because the proofs found the fault, and virtax takes reports and not pull requests from outside ([CONTRIBUTING.md](https://github.com/boxd-sh/virtax/blob/main/CONTRIBUTING.md): "Issues, not pull requests"). The report is [boxd-sh/virtax#2448](https://github.com/boxd-sh/virtax/issues/2448), and it points here. virtax confirmed the fault with a test of its own and is writing its own fix, on the same line: a log that was cut short reads as its end, and a machine's own read of a short file stays an error.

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

## To try it

```
git clone --depth 1 --branch v0.1.23 https://github.com/boxd-sh/virtax && cd virtax
git am ../nine-lives/upstream/0001-*.patch
cargo test --locked -p virtax-storage --test engine restarted::a_disk
cargo test --locked -p virtax-storage --lib engine::store
```
