# An image built on top of a ko image gets no disk, or gets a removed file back: "/app/x" and "app/x" are two files to the layer merge

**virtax 0.1.26**, and `main` at 7fe5cd00, the newest as I write, where I ran the tests. The lines are of `main`. In 0.1.25 and 0.1.26 the merge is `mutate.Extract` of go-containerregistry 0.20.2, which does the same here.

### What happens

[ko](https://github.com/ko-build/ko) writes the files of its layers from the root: `/ko-app/app`, `/var/run/ko/greeting`. Docker writes `var/run/ko/greeting`. I built an image with ko 0.17.1, and two on top of it with Docker.

One replaces a file. `docker run` shows the new one, and virtax makes no disk of the image:

```
FROM app
COPY greeting /var/run/ko/greeting
```

```
no such image: ... making a disk of the image failed in the image library, in words not said (*errors.errorString)
```

The other removes a file. In a container it is gone. On virtax's disk it is there, and nothing is said of it:

```
FROM app
RUN rm /var/run/ko/sample
```

It is the same the other way round, when the upper layer is the one that writes from the root. Such a layer by itself is fine: the disk of ko's own files is as it should be.

One more case has the same cause. A hard link whose target is written from the root, as `etc/alias` to `/etc/config`, is not found when an image's files are unpacked into a directory, as for a guest service: `the image's entry 2 cannot be unpacked: entity not found`.

I expected the files that `docker run` shows. #2149 was about directories written from the root in `unpack_tar`, and is mended; this is another place.

### Why

`worker/images/merge.go`: `merge` takes each name as `filepath.Clean` leaves it (line 71), which keeps a `/` in front. `taken` (lines 97 and 103), `under` and `within` then compare `/var/run/ko/sample` with `var/run/ko/sample` and find two files. So a whiteout removes nothing, and a replaced file is in the tar twice. The ext4 writer does take both for one name, and refuses the second: `cannot overwrite file with non-inline data`.

The target of a hard link is passed on as it is, and `unpack_in` of the `tar` crate looks for it from the root of the host, not of the directory.

### What I ran, and what not

- A test of the merge with layers that write from the root over ones that do not, and the other way round: a file replaced, one removed, a directory made opaque, and a hard link.
- The two images above, built by Docker 29.10.2 with BuildKit on overlay2. Their layers were served by the tests' own registry and turned into a disk by `convert`.
- `unpack` of an image of one layer, made by hand, with the hard link.

I read the disks with `debugfs`. No machine and no guest service was started. The test binary ran in a network of its own with a private address, for in this container's own network the tests' registry did not answer.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/6910d4a9e2e4ffa63bba3c65897dbb4ac7a784cc/evidence/found/rooted-names-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/6910d4a9e2e4ffa63bba3c65897dbb4ac7a784cc/evidence/found/rooted-names-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/6910d4a9e2e4ffa63bba3c65897dbb4ac7a784cc/docs/media/found/found-rooted-names.png" width="100%" alt="two images built on a ko image: on main the one that replaces a file gets no disk and the one that removes a file keeps it; with the mend both disks hold what docker run shows">

With the mend, 74 of the 78 tests of `virtax-images` that ran pass. The other four are in `reach_tests` and fail here without it too, as this container has no IPv6.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/6910d4a9e2e4ffa63bba3c65897dbb4ac7a784cc/upstream/0031-A-name-an-image-s-layer-writes-from-the-root-is-the-.patch), as `git am` takes it. The merge takes every name, and the target of every hard link, without the root. What it leaves: a disk that was made before keeps the files that came back.
