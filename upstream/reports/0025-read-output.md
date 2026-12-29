# vx machine fs read --output /dev/null, run as root, replaces /dev/null with a regular file

Release: 0.1.26, and `main` at 0fc8f664. 0.1.25 has the same code.

## What happens

`vx machine fs read m-1 hello.txt --output FILE` writes to a new file beside `FILE` and renames it over `FILE`, whatever `FILE` is. Run as root with `--output /dev/null`, it takes the null device away from every program of that computer and leaves a regular file there. vx says `Saved 11 B` and exits 0:

```
$ ls -l null
crw-rw-rw- 1 root root 1, 3 null
$ vx machine fs read m-1 hello.txt --output null
Saved 11 B of hello.txt in the machine m-1 to null.
$ ls -l null
-rw-r--r-- 1 root root 11 null
```

(A null device made for the test stood for `/dev/null`. Paths are shortened.)

Two more of the same kind:

- A named pipe is replaced by a regular file, and nothing arrives in the pipe.
- A symlink is replaced by the file, and the file it leads to keeps its old contents.

## What I expected

A device or a pipe is written to and stays what it is, and a write to a symlink reaches the file behind it.

## Why

`cli/src/files.rs`: `Read::open` looks only at whether the target is a directory, and the end of `Read::run` calls `rename(&part, &target)`.

The mend writes straight to a target that is there and is neither a file nor a directory, and follows a link to the file before it makes the part beside it. A regular file is still replaced only once all has come.

## The test

`a_file_read_into_a_pipe_leaves_it_a_pipe` and `a_file_read_through_a_link_leaves_the_link` in `cli/tests/machine.rs` run the real `vx` against the fake control node of your tests. Both fail on main and pass with the mend:

```
the pipe was replaced: FileType { is_file: true, is_dir: false, is_symlink: false, .. }

assertion `left == right` failed
  left: (false, "before")
 right: (true, "hello world")
```

Whole output: [before](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/read-output-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/read-output-after.txt).

## A mend

[The patch, with the test in it](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/upstream/0025-vx-machine-fs-read-output-writes-to-a-device-or-a-pi.patch). It applies to 0fc8f664 by itself.

## What was not tried

Windows and macOS were not tried, nor a real cluster. A read that is cut short has by then written its beginning to the device or pipe, as it does to standard output. A link that leads nowhere is replaced, as now. The mode of a regular file that is replaced becomes that of a new file, as now.

With the mend all 287 tests of `virtax-cli` pass, and clippy says nothing.
