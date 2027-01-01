# A guest service that has not had its config yet when init's library is replaced never gets it

**virtax 0.1.29**, and `main` at ec50929e, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

Init starts a guest service, and gives it its config once it listens. When init's library is replaced in between, the next library takes the service as configured, and the config is never given.

1. **A service that has just started.** One that takes a second to listen is started, and the library is replaced. The service runs on, listens, and is never configured.
2. **A config that has just changed.** The service had `{"a":1}`, is to have `{"a":2}`, and the library is replaced before it was told. It keeps `{"a":1}`.

Nothing is logged. It stays so until the service ends or its config changes again: being told the same config again changes nothing, as init believes the service has it.

I expected the next library to give what the one before had not given.

### Why

`hand_off` (`guest/init/src/services.rs`, line 310) hands on each service's pid and the config it is **to have**, not whether it has it. `resume` (line 192) then says of every service with a pid that it is configured with just that, so `watch` (line 628) finds nothing to do.

A replace comes close behind a new config by design: after an upgrade of the worker, it tells the machine what it is to have, its guest services among it, and checks and replaces the library right after (`worker/bin/src/work.rs`, line 11337).

### What I ran, and what not

Three tests beside your own in `services.rs`, with your stand-in guest service: the two cases above, and a service that has its config and must not be given it twice. Each hands off from one `Services` and resumes in another, as the libraries do. On `main` the first two wait 20 s for the config and fail.

There is no `/dev/kvm` where I ran this, so I started no machine and replaced no library in one. How often a replace falls in that gap on a real cluster, I have not measured.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/5cfb3f703632fa6a82451689700d4689ddd962e5/evidence/found/owed-config-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/5cfb3f703632fa6a82451689700d4689ddd962e5/evidence/found/owed-config-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/5cfb3f703632fa6a82451689700d4689ddd962e5/docs/media/found/found-owed-config.png" width="100%" alt="on main the two tests fail: one service keeps its old config and the other has none; with the mend all pass">

In the whole library of `virtax-init`, 268 tests pass on `main` and 5 fail here. With the mend and the three new tests 271 pass, and the same 5 fail.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/5cfb3f703632fa6a82451689700d4689ddd962e5/upstream/0050-A-guest-service-not-configured-yet-is-configured-by-.patch), as `git am` takes it. The handoff also says what each service was last configured with, in a new field, and `resume` starts from that. A service handed on by an older library, which does not say, is taken as configured, as now.

What it leaves: it is the library that hands off that has to say it, so it helps from the first replace of a library that has the mend.
