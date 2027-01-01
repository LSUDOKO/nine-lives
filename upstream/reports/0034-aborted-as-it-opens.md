# TypeScript SDK: a signal aborted just after the call is made is not seen: followed logs and an exec never end, and a move is sent all the same

**virtax 0.1.26**, and `main` at 8b14ca6b, the newest as I write, where I ran the tests. The lines are of `main`. The same two gaps are in the SDK of 0.1.24 and 0.1.25, by reading.

### What happens

A caller makes a call with a signal and aborts it a moment later, before the SDK has sent the call:

```ts
const stop = new AbortController();
const moving = client.machine.move(machine, { signal: stop.signal });
stop.abort(new Error("enough"));
await moving; // answers as a success, and the machine is asked to move
```

- `logs` with `follow`, `cluster.leadership`, `exec`, a tunnel that is read and a call to a guest's service go on as if nothing was aborted. Nothing ends them until the other end does.
- `move` is sent, and answers.

I expected what happens on either side of that moment. Aborted before the call, a call asks nothing and fails with the signal's reason (that was #2851, mended). Aborted once the call is under way, it is cancelled. Only the time between is missed. It is short when the connection is up, and as long as the connecting takes when it is not.

### Why

Both are in `sdk/typescript/src/internal/wire.ts`. A listener added to a signal that is aborted already is never called.

- `#ready` waits for the connection, and returns the client without a look at the signal (line 503). `unary` then sends the call and only then adds its listener.
- `#answers` adds its listener first, but the listener is `() => call?.cancel()` (line 823), and `call` is not there until `await open()` is done (line 829). An abort before that cancels nothing, and does not come again.

`follow` looks at `signal?.aborted` once it has its call, so it does not have this.

### What I ran, and what not

- A test of six calls against the SDK's own fake server, over an open connection, each aborted right after it is made. On `main` all six are wrong: `move` is sent and answers, and the other five are still going after one second.
- The whole test suite of the SDK, and `bun run check`.

No real cluster was asked, and I did not try an abort while a first connection is slow to open. That it takes the same way is by reading.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/bc793e5a8cb6db38f61ab6b6b4413e78798648dc/evidence/found/aborted-as-it-opens-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/bc793e5a8cb6db38f61ab6b6b4413e78798648dc/evidence/found/aborted-as-it-opens-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/bc793e5a8cb6db38f61ab6b6b4413e78798648dc/docs/media/found/found-aborted-as-it-opens.png" width="100%" alt="six calls aborted right after they are made: on main move is answered and five others are still going after a second; with the mend the test passes">

With the mend, all 309 tests of the SDK pass.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/bc793e5a8cb6db38f61ab6b6b4413e78798648dc/upstream/0034-A-call-given-up-before-it-is-sent-is-not-sent-and-wh.patch), as `git am` takes it. `#ready` throws the signal's reason when it was aborted meanwhile, so the call is not sent. `#answers` cancels its call when the signal is aborted by the time the call is open. What it leaves: `exec`, a tunnel and a guest's service are sent as they are called, before the signal here, so the API still sees them begin and then be cancelled. A tunnel that nobody reads is not cancelled by this, as its call is only looked at once it is read.
