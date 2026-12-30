# virtax-install takes one pool name for two NVMe namespaces on two workers, which it refuses for buckets

**virtax 0.1.27**, and `main` at b9c4dfc9, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25 and 0.1.26 have the same code, by reading.

### What happens

Two workers whose files name a pool `data`, each with a `nguid` of its own:

```toml
[[worker]]
name = "worker-0"
[worker.storage.pools.data]
nguid = "00000000-0000-4000-8000-0000000000aa"

[[worker]]
name = "worker-1"
[worker.storage.pools.data]
nguid = "00000000-0000-4000-8000-0000000000bb"
```

One wrong digit in a `nguid` is enough for it, if a namespace with that number is on the target. `virtax-install` takes the file.

The cluster holds one volume `data`. What worker-0 writes goes into namespace aa. When a machine moves to worker-1, or starts there from a point, its disk is looked for in namespace bb, at a place nobody wrote it.

I expected the file to be refused, as it is when `data` is a different bucket on the two workers.

### Why

`check_one_volume` in `installer/src/spec.rs` (line 1117) compares a pool across the workers by what `bucket_said` gives, which is nothing for a namespace. Two namespaces meet the arm `(None, None) => {}` (line 1147) and are not compared.

Its comment says what comes of it for a bucket: "the cluster holds one volume `NAME`, so a segment one worker wrote to its bucket would be looked for in another's, and a disk opened there would be read as new and empty". `cluster.example.toml` says of all pools: "which every worker of a cluster names alike".

### What I ran, and what not

- A test that parses a cluster file with two workers, `data` being namespace aa on one and bb on the other. On `main` it is taken. It also checks that the same `nguid` in capitals and without dashes is still taken as the same.
- The whole test suite of the installer.

No real target was reached and no machine was moved: what becomes of the disk is by reading, and from the comment above.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/701280d5cbc2fabdbc33320310d3ab6167c23c6a/evidence/found/one-name-two-namespaces-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/701280d5cbc2fabdbc33320310d3ab6167c23c6a/evidence/found/one-name-two-namespaces-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/701280d5cbc2fabdbc33320310d3ab6167c23c6a/docs/media/found/found-one-name-two-namespaces.png" width="100%" alt="a cluster file with pool data in one NVMe namespace on worker-2 and in another on worker-3: on main it is taken and the test fails; with the mend it is refused and the test passes">

With the mend, all 452 tests of the installer that run here pass. 21 more are marked `ignore`, as on `main`, and were not run: most need root.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/701280d5cbc2fabdbc33320310d3ab6167c23c6a/upstream/0042-virtax-install-one-pool-name-is-one-NVMe-namespace-o.patch), as `git am` takes it. `virtax-install` compares the `nguid` of each pool name across the workers and refuses two, naming both workers. The target's paths are not compared, as two workers may reach one namespace by different ones.
