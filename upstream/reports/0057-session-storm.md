# S3 Express: a session refused with ExpiredToken is asked for again with no pause, some 1,500 times a second

**virtax 0.1.29**, and `main` at 613ed00a, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

A bucket pool volume is in a directory bucket (S3 Express One Zone), and its key is the host's own, from the instance role. The role's key ends and no new one has come, for instance because the metadata service is out of reach. The store then answers `CreateSession` with `ExpiredToken`.

From then on the client asks for a session again the moment it is refused, without any wait, until the host has a new key. Against a stand-in store on the same computer that was 7,542 requests in five seconds. Against a real store the limit is the time of one round trip.

I expected one a second. The comment on `sessions` says so: "asked again each second while the store refuses".

Each refusal also writes the warning "a new session was not made; the last is used while it lasts".

### Why

All in `worker/storage/bucket/src/client.rs`. `sessions` (line 983) waits for its timer or for `renew`. When `CreateSession` itself is refused, `session` hands the answer to `failed` (line 961), and `failed` calls `renew.notify_one()` for an `ExpiredToken` (line 925). So the refusal leaves a wake-up for the very loop that asked, and the next wait ends at once.

The host's key has a floor for this: `refreshing` in `host.rs` never asks sooner than ten seconds after its last ask, by either way. The session has none.

### What I ran, and what not

A new test with your stand-in store and metadata service: a session of two seconds, and then the host's key ended with `end_key`. It counts the requests of five seconds. Then the metadata service gives a new key, and a session must be made with it.

I did not run this against AWS, and did not install a cluster.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/bbcf050b4a2f4d1246f71069f4b72893fef41530/evidence/found/session-storm-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/bbcf050b4a2f4d1246f71069f4b72893fef41530/evidence/found/session-storm-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/bbcf050b4a2f4d1246f71069f4b72893fef41530/docs/media/found/found-session-storm.png" width="100%" alt="on main a session is asked for 7542 times in five seconds and the test fails; with the mend it passes">

With the mend, all tests of `virtax-bucket`, its stand-in store and its harness pass.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/bbcf050b4a2f4d1246f71069f4b72893fef41530/upstream/0057-A-session-refused-for-an-ended-key-is-asked-for-agai.patch), as `git am` takes it. `sessions` remembers when it last asked, and a wake-up waits until a second after that.

What it leaves: a session that the store ends within a second of its making is renewed only once that second is over.
