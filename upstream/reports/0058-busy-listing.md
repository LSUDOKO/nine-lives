# One SlowDown on the listing at a new bucket pool's first open fails the open, and the storage server's start

**virtax 0.1.29**, and `main` at 613ed00a, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

A storage server opens a new bucket pool volume on S3. There is no layout marker yet, so it lists the prefix once to see that the pool is new. If the store answers that one listing with a 503 SlowDown, or the connection is cut, the open fails:

`the layout of the pool under p could not be asked: the store cannot be reached or keeps failing: the store asks for fewer requests (SlowDown)`

"Keeps failing" is not so: it was asked once. By reading, this error ends the storage server's start (`worker/storage/src/lib.rs`, line 405), and systemd starts it again.

I expected the listing to be asked again within its 30 seconds, as every other question of the open is. The probe's writes, reads and deletes and the marker's read and write all go through the `Fetcher`, which backs off and asks again. The listing of a zonal bucket of Google Cloud Storage (`zonal.rs`, line 1414) asks again too.

### Why

`Remote::list` in `worker/storage/bucket/src/remote.rs` (line 297) calls the bare `Client`, not the `Fetcher`, and ends at the first error. An error that may be asked again becomes `Failure::Gone`, with most of the time it was given (`ASKED` in `layout.rs`) not used.

### What I ran, and what not

A new test through your stand-in store, for both kinds of bucket: the next two listings are answered SlowDown, and a new pool must still be marked. The stand-in got a `slow_next_lists` for it, beside its `slow_next_heads`.

I did not run this against AWS, and did not start a storage server.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/bbcf050b4a2f4d1246f71069f4b72893fef41530/evidence/found/busy-listing-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/bbcf050b4a2f4d1246f71069f4b72893fef41530/evidence/found/busy-listing-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/bbcf050b4a2f4d1246f71069f4b72893fef41530/docs/media/found/found-busy-listing.png" width="100%" alt="on main the layout is unreachable after one SlowDown; with the mend the test passes">

With the mend, all tests of `virtax-bucket`, its stand-in store and its harness pass.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/bbcf050b4a2f4d1246f71069f4b72893fef41530/upstream/0058-A-listing-of-a-bucket-is-asked-again-to-its-deadline.patch), as `git am` takes it. The `Fetcher` gets a `list` that asks for one page until the deadline, and `Remote::list` uses it. A refusal that asking again cannot change still ends at once.

What it leaves: `Remote::head` also asks once. I did not look into what each of its callers does with a failure, and left it.
