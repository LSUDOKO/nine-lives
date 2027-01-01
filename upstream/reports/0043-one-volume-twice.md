# Two pools that are one NVMe namespace or one file are taken, and the cluster hands out the same bytes twice

**virtax 0.1.27**, and `main` at b9c4dfc9, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25 and 0.1.26 have the same code, by reading.

### What happens

A cluster file with two pools, the second copied from the first and its `nguid` left as it was:

```toml
[cluster.worker.storage.pools.fast]
nguid = "00000000-0000-4000-8000-0000000000aa"

[cluster.worker.storage.pools.large]
nguid = "00000000-0000-4000-8000-0000000000aa"
```

`virtax-install` takes it, and so it does two file pools with one `file`. The cluster then hands out the room of `fast` and of `large` as if they were apart:

```
worker-0 is handed fast from 0 to 64 GiB
worker-1 is handed large from 0 to 64 GiB
```

Those are the same bytes. By reading, the machines' disks then overwrite one another, and nothing says so.

I expected the file to be refused, as it is for two bucket pools with one prefix: "they would write over each other".

### Why

`check_buckets` in `installer/src/spec.rs` (line 1252) looks for two volumes that meet among the buckets only. The check of namespaces (from line 934) compares only the `stretches` the file gives, which `cluster.example.toml` says may be left out. File pools are only counted against the number of workers (`check_file_pools`, line 1414).

The cluster cannot see it either: `overlaps` in `cluster/src/apply/room.rs` (line 6) tells two pieces apart by the pool's name, and it never learns what the pool is.

### What I ran, and what not

- A test that parses a cluster file with two pools of one namespace, and one with two pools of one file. On `main` both are taken. It also checks that two pools apart are taken.
- On `main` as it is, a test that has two workers ask the cluster's own state for room, with two volumes of one size. It printed the two lines above.
- On `main` as it is, a test that has the storage server's own code read a configuration with two pools of one file and open them. It writes at 0 of `fast`, then at 0 of `large`. A read at 0 of `fast` gives what was written to `large`.
- The whole test suite of the installer.

The two tests on `main` as it is are [here](https://github.com/LSUDOKO/nine-lives/blob/701280d5cbc2fabdbc33320310d3ab6167c23c6a/evidence/found/one-volume-twice-shown.diff), and [what they printed](https://github.com/LSUDOKO/nine-lives/blob/701280d5cbc2fabdbc33320310d3ab6167c23c6a/evidence/found/one-volume-twice-shown.txt). No real NVMe target was reached and no machine was run.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/701280d5cbc2fabdbc33320310d3ab6167c23c6a/evidence/found/one-volume-twice-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/701280d5cbc2fabdbc33320310d3ab6167c23c6a/evidence/found/one-volume-twice-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/701280d5cbc2fabdbc33320310d3ab6167c23c6a/docs/media/found/found-one-volume-twice.png" width="100%" alt="two pools of one volume on main: the cluster hands two workers the same bytes, a read of one pool gives what was written to the other, and the test that the cluster file is refused fails; with the mend it passes">

With the mend, all 452 tests of the installer that run here pass. 21 more are marked `ignore`, as on `main`, and were not run: most need root.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/701280d5cbc2fabdbc33320310d3ab6167c23c6a/upstream/0043-virtax-install-two-pool-volumes-of-one-namespace-or-.patch), as `git am` takes it. `virtax-install` refuses two pools of one worker that have one `nguid`, however it is written, or one `file`, and names both.

What it leaves:

- One file reached by two paths, as through a link, is not seen.
- Two workers that give one namespace two different names are not refused. A test of the installer has such a file, with `stretches`, so I left it.
- The storage server takes such a configuration still when it is written by hand: `refuse_shared_prefixes` in `worker/storage/src/config.rs` (line 186) judges buckets only, too.
