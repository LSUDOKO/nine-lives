# A file whose name is near the longest cannot be saved by vx machine fs read --output, nor told to a machine: File name too long

**virtax 0.1.26**, and `main` at 8b14ca6b, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24 and 0.1.25 have the same code.

### What happens

Linux takes a file's name of up to 255 bytes. That is 85 characters of Chinese or Japanese, so such a name need not look long. `vx machine fs read` cannot save a file of that name, though the directory takes it:

```
error: the file here cannot be used: File name too long (os error 36)
```

It exits 7. As I read the code, `vx machine fs write` does put such a file into a machine, for there init gives it a short name of its own first (`Temporary` in `guest/init/src/files/ops.rs`).

Init has the same fault for the files a machine is told, such as a secret's file. As I read `tell`, one such name among them stops it before any of them is put in place.

This is a small fault: only names of more than about 240 bytes meet it.

### Why

Both write the file beside its place first, under its own name with more on both ends:

- `cli/src/files.rs`, line 482: `.NAME.vx-PID`
- `guest/init/src/machine.rs`, line 947: `.NAME.virtax-PID`

So the name is too long before the file is. How many bytes are left depends on the digits of the process number.

### What I ran, and what not

- The real `vx` against the stand-in for the API that your tests use, with names of 240 bytes, 85 characters of three bytes each, and 255 bytes. The file system took each of them in the same test. The first is saved on `main`, the second is not.
- Init's `tell` on a directory, with two names of 255 bytes and a short one.

No machine was started. Windows and macOS were not tried.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/ab48b0a2724b07add9a221eba6519fbbb1b1c7b7/evidence/found/long-names-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/ab48b0a2724b07add9a221eba6519fbbb1b1c7b7/evidence/found/long-names-after.txt), as text; the picture shortens the names).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/ab48b0a2724b07add9a221eba6519fbbb1b1c7b7/docs/media/found/found-long-names.png" width="100%" alt="cargo test of vx and of init: on main a file with a name of 255 bytes is refused as File name too long by both; with the mend both tests pass">

With the mend all 289 tests of `virtax-cli` pass. Of `virtax-init`, 329 pass and 7 fail; the same 7 fail here without it.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/ab48b0a2724b07add9a221eba6519fbbb1b1c7b7/upstream/0033-A-file-of-the-longest-name-is-read-into-a-file-and-t.patch), as `git am` takes it. The part file of `vx` is `.vx-PID-N`, with the next N where one is taken. Init keeps its name for the staged file where that fits, and puts a digest in the place of the name's end where it does not, so a copy that a stop left is still found and cleared. A name of more than 255 bytes is refused as before, with nothing put in place.
