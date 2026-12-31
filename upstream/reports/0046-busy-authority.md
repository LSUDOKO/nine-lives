# An ACME authority that is only busy makes the cluster throw its order away, and order the certificate again

**virtax 0.1.28**, and `main` at 13e7bffd, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25, 0.1.26 and 0.1.27 have the same code, by reading.

### What happens

An order is kept in the cluster's state, so that it is taken up again after a restart, a change of leader, or half an hour without an answer. When it is taken up, the authority is first asked about it.

If the authority turns that one question away because it is busy, as with 503 and "Service busy; retry later.", the order is forgotten. The certificate fails with:

```
the authority no longer has the order made earlier: Service busy; retry later.
```

The authority said no such thing, and it still has the order. In my test it had even issued the certificate. The key kept with the order is lost too, so that certificate can never be used. The next try makes a second order, which counts against the authority's limits, at a time when it is already turning requests away.

I expected the order to be kept and asked about at the next try. The comment on `see_through` in `control/bin/src/acme.rs` (line 433) says: "A second order is made only once the authority has said the first is invalid or no longer has it".

### Why

`seen_through` (line 493) takes every problem document the authority answers with as "no longer has the order". A limit reached and a fault of the authority's own are problem documents as well. The same answer a moment later, while the order is waited for (`issued`, line 402), fails the try and keeps the order.

### What I ran, and what not

- A test beside your own ACME tests, with their stand-in authority. An order is not answered within half an hour and is kept. At the next try the authority answers one question with 503 and `rateLimited`. On `main` the order is gone and the try after makes a second one.
- A test that an order the authority does not have (404) is still forgotten. It passes on `main` and with the mend.
- The tests of the control program (`--bins`), with and without the mend.

No real authority was asked. The words of the 503 are in the stand-in, written as I know them from Let's Encrypt.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/evidence/found/busy-authority-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/evidence/found/busy-authority-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/docs/media/found/found-busy-authority.png" width="100%" alt="on main the new test fails: the order is not kept, two orders are made, and the reason said is that the authority no longer has the order; with the mend it passes">

With the mend, all 324 tests of the control program pass, against 322 on `main` without the two new ones. I did not run its tests in `control/bin/tests`.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/upstream/0046-An-ACME-order-is-kept-while-its-authority-is-only-bu.patch), as `git am` takes it. `rateLimited`, `serverInternal`, `badNonce` and any 429 or 5xx keep the order and give the authority's own words as the reason. Any other problem forgets it, as now.

What it leaves: the next try is still an hour later, as for any failure.
