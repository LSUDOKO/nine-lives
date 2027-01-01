# Python SDK, blocking client: a command given by join_again is waited on for good when it is read once more after its call broke

**virtax 0.1.29**, and `main` at ffa62d95, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

A kept command is joined with `join_again`. Its call breaks too, and `next` raises `Unavailable` (`ConnectionLost`), as it should. Reading the command once more then never returns: no item, no error, no time limit. It does not return when the API answers again either.

A program gets there with the plain loop around `join_again`: read until the call breaks, join again, and go round when the join is refused because the API is still away. The first outage is survived. In a second one, one refused join is enough to hang the program.

I expected the read to end, as it does in the asyncio client, and in the blocking client for a command that `exec` gave. Then the loop joins again and goes on.

### Why

`Pending` in `sdk/python/src/virtax/_io/blocking.py` (line 296) reads the call on a thread of its own, which puts the end or the error in a queue once and is done. `next` (line 318) takes it out, and the `next` after that waits on a queue that nothing fills any more.

The asyncio `Pending` asks the call itself each time, and the call answers that it has ended.

### What I ran, and what not

Four new tests in `tests/test_inside.py`, against your fake of control, through a small TCP relay in the test that can cut its connections:

- a joined command read again after its call broke, blocking: waits for good, given up after 10 s;
- the same with asyncio: ends;
- the same with a command that `exec` gave, blocking: ends;
- the loop above, with the API away for one join: still waiting after 45 s, with the API back.

I did not run this against a real cluster.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/49977270f7d87c1b390fdf3cd0926cf82f17ec9f/evidence/found/joined-hang-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/49977270f7d87c1b390fdf3cd0926cf82f17ec9f/evidence/found/joined-hang-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/49977270f7d87c1b390fdf3cd0926cf82f17ec9f/docs/media/found/found-joined-hang.png" width="100%" alt="on main two of the four tests fail, as the joined command waits for good; with the mend all four pass">

With the mend, all 198 tests of the Python SDK pass.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/49977270f7d87c1b390fdf3cd0926cf82f17ec9f/upstream/0059-A-joined-command-read-after-its-call-broke-ends-in-t.patch), as `git am` takes it. `Pending` remembers that it has given the end or an error, and from then on says the end.

What it leaves: two threads that read one command at the same time. One of them can still be waiting when the other takes the end.
