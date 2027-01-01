# TypeScript SDK and console: a byte-order mark is dropped from a file's text, a listed name and a shown path

**virtax 0.1.29**, and `main` at f8aa223a, where I ran the tests. The lines are of `main`. 0.1.11 to 0.1.28 have the same code, by reading.

### What happens

- `fs.readText` gives a file's text without the byte-order mark it begins with. Text read and written back is three bytes shorter, and nothing says so. A CSV file that Excel saved as UTF-8 has such a mark.
- `fs.list` and `fs.stat` give a `name` without the mark when the name begins with one. With `a.txt` beside it, the two entries have the same `name`, and removing by directory and `name` asks for the removal of the other file. `nameBytes`, `path` and `pathBytes` are right.
- The console loses a mark anywhere in a path: what `shown` says, `bytes` reads back as another path.

I expected the mark to be kept, as the SDK's own codec keeps it in every string of the API.

### Why

`TextDecoder` drops a mark at the start of what it decodes, unless it is given `ignoreBOM: true`. `codec.ts` (line 188) gives it, and says why. `sdk/typescript/src/internal/fs.ts` (line 13) does not, nor does `console/spa/src/console/machines/file-words.ts` (line 19), which decodes a path a character at a time, so that each one is at a start.

### What I ran, and what not

Three new tests, two of them against your fake of control:

- a file with a mark, read by `readText` and written back: the three bytes are gone;
- `a.txt` and the same name with a mark before it, listed as control sends them, and the second removed by its `name`: the request names `a.txt`;
- a path with a mark, through the console's `shown` and `bytes`: another path.

By reading only: the console opens an entry's details, and then acts, by such a path. I did not open the console, and did not run this against a real cluster.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/344bc6a76217acf4642095761fbdb6c1bc2ad9e4/evidence/found/byte-order-mark-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/344bc6a76217acf4642095761fbdb6c1bc2ad9e4/evidence/found/byte-order-mark-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/344bc6a76217acf4642095761fbdb6c1bc2ad9e4/docs/media/found/found-byte-order-mark.png" width="100%" alt="on main all three tests fail; with the mend all three pass">

With the mend, all 254 tests of the console pass, and 337 of the 339 of the SDK. The other two, in `closed.test.ts`, fail here without the mend too.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/344bc6a76217acf4642095761fbdb6c1bc2ad9e4/upstream/0061-A-byte-order-mark-in-a-file-or-a-name-is-kept.patch), as `git am` takes it. It gives `ignoreBOM: true` in both places.

What it leaves: a program that now parses `readText`'s answer as it is will meet the mark, as it does with the bytes of `read`. Your fake in `testing/control.ts` (line 303) decodes paths in the same way, and I left it.
