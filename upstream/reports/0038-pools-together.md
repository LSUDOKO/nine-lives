# virtax-install judges each file pool alone, so two that together take a worker's kept room get no warning

**virtax 0.1.27**, and `main` at 4598eeee, where I ran the tests; the installer is the same at 6d0c7cd9, the newest as I write. The lines are of `main`. 0.1.24, 0.1.25 and 0.1.26 have the same check, by reading.

### What happens

The only worker of a cluster has two file pools on the file system it keeps its layers on:

```toml
[worker.storage.pools.a]
file = "/var/lib/virtax/a.img"
size = "16GiB"

[worker.storage.pools.b]
file = "/var/lib/virtax/b.img"
size = "16GiB"
```

The file system has 40 GiB free, and the worker keeps 20 GiB of it free. Once both files have grown, 8 GiB are left, and the machines' writes wait for room. The preflight says nothing of it.

With one pool of 32 GiB in their place, the same host is warned of: "may still grow by 32 GiB, which would leave 8 GiB of the 20 GiB the worker keeps free".

I expected the same warning for two pools that take the same room.

### Why

In `installer/src/disk.rs`, `disk_judged` looks at each pool as if it were the only one (line 158):

```rust
.filter(|pool| pool.same && look.free.saturating_sub(pool.grows) < kept)
```

Here each pool leaves 24 GiB, which is enough, so neither is said.

The put_away file is judged otherwise, since 0.1.26: `away_said`, below it, first takes off what all the pools on that file system may still take. The test `a_pool_file_and_a_put_away_file_are_counted_together` holds it to that. A worker with a put_away file on that file system is therefore warned, in the put_away file's name. One without is not.

### What I ran, and what not

- A test that gives `disk_judged` the host's answer above. On `main` it says nothing. The same test finds no warning with 60 GiB free, where both fit.
- Two file pools on the only worker are accepted by the cluster file's check and written into the storage server's configuration.
- The whole test suite of the installer.

No real host was installed, and no pool file was grown until writes waited.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/3c7f83c0d3994dbdb5a9cf0565386eaa2b9c20ea/evidence/found/pools-together-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/3c7f83c0d3994dbdb5a9cf0565386eaa2b9c20ea/evidence/found/pools-together-after.txt), as text). The `[]` is the list of warnings.

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/3c7f83c0d3994dbdb5a9cf0565386eaa2b9c20ea/docs/media/found/found-pools-together.png" width="100%" alt="two pools of 16 GiB on a file system with 40 GiB free, of which 20 are kept: on main the list of warnings is empty and the test fails; with the mend it passes">

With the mend, all 443 tests of the installer that run here pass. 20 more are marked `ignore`, as on `main`, and were not run: most need root.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/3c7f83c0d3994dbdb5a9cf0565386eaa2b9c20ea/upstream/0038-virtax-install-the-file-pools-on-the-layers-file-sys.patch), as `git am` takes it. What the pools on that file system may still take is added up and judged once. One pool is said in the words it has now. Several are said in one line that names each file and what they take together. The put_away file's own warning is left as it is.
