# vx machine fs read --output /dev/null, run as root, replaces /dev/null with a regular file

**virtax 0.1.26**, and `main` at 0fc8f664, where I ran the tests. The code named here is the same in `main` at 8a60f95d; the lines are of `main` at 8a60f95d, the newest as I write. 0.1.25 renames over the target in the same way.

### What happens

`vx machine fs read m-1 hello.txt --output FILE` writes a new file beside `FILE` and renames it over `FILE`, whatever `FILE` is. Run as root with `--output /dev/null`, it takes the null device away from every program of that computer and leaves a regular file there. `vx` says `Saved 11 B` and exits 0.

Two more of the same kind:

- A named pipe is replaced by a regular file, and nothing arrives in the pipe.
- A symlink is replaced by the file, and the file it leads to keeps its old contents.

I expected a device or a pipe to be written to and to stay what it is, and a write to a symlink to reach the file behind it.

### Why

`cli/src/files.rs`: the only thing looked at is whether the target is a directory (line 326), and the end of the read calls `rename(&part, &target)` (line 299).

### What I ran, and what not

The real `vx` against the stand-in for the API that your tests use, on Linux. A null device made for the test stood for `/dev/null`. Windows, macOS and a real cluster were not tried. With the mend all 287 tests of `virtax-cli` pass.

### As a terminal shows it

The test on `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/read-output-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/read-output-after.txt), as text):

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/52dd4bb7da8a388ce4e792fbb3352837e16a1587/docs/media/found/found-read-output.png" width="100%" alt="cargo test of vx: on main a pipe, a symlink and a null device are each replaced by a regular file; with the mend each stays what it is">

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/upstream/0025-vx-machine-fs-read-output-writes-to-a-device-or-a-pi.patch), as `git am` takes it. A target that is there and is neither a file nor a directory is written to directly, and a link is followed to its file first. A regular file is still replaced only once all has come. What it leaves: a read that is cut short has by then written its beginning to the device or pipe, and a link that leads nowhere is replaced, as now.
