# A directory that an image's layer removes and makes again keeps the old files on the machine's disk: opaque whiteouts are not kept to

**virtax 0.1.26**, and `main` at 8b6ae71f, where I ran the tests. The code named here is the same in 0.1.25 and in `main` at 49bfb33f; the lines are of `main` at 49bfb33f, the newest as I write.

### What happens

An image built with this Dockerfile has one file in `/app`:

```
RUN mkdir -p /app/sub && echo old > /app/old.conf && echo older > /app/sub/older.conf
RUN rm -rf /app && mkdir /app && echo new > /app/new.conf
```

```
$ docker run --rm app find /app
/app
/app/new.conf
```

The disk that virtax makes of the same layers has all that was removed as well: `/app/old.conf` and `/app/sub/older.conf`. Nothing is said of it. A program that reads every file of a directory, as many do with a `conf.d`, then reads the old ones too.

I expected the files that `docker run` shows.

### Why

For a directory that a step removes and makes again, Docker writes an opaque whiteout into the layer, `app/.wh..wh..opq`. The [OCI image specification](https://github.com/opencontainers/image-spec/blob/main/layer.md#opaque-whiteout) has it hide all that the layers below have in that directory.

`worker/images/checked.go`: `extracted` (line 148) merges the layers with `mutate.Extract` of go-containerregistry (line 169). In 0.20.2, the version in `go.mod`, that knows only the whiteout of one file: it cuts `.wh.` off the name, takes `app/.wh..opq` for the file that is removed, and leaves the rest of `app` in place. Nothing else in virtax looks for opaque whiteouts.

The files of a service that runs from an image are read through the same `extracted`. I did not try those.

### What I ran, and what not

- A test with two layers and the whiteout, first in its layer and last, served by the tests' own registry and turned into a disk by `convert`.
- An image that Docker 29.10.2 built from the Dockerfile above, on overlay2, with BuildKit and without: both wrote the opaque whiteout. The layers of the one BuildKit made went through the same `convert`.

I read the disks with `debugfs`. No machine was started from one. The test binary ran in a network of its own with a private address, for in this container's own network the tests' registry did not answer.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/8f2caecf97f456526c38cc7f3df25b5b1368a6a4/evidence/found/opaque-layer-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/8f2caecf97f456526c38cc7f3df25b5b1368a6a4/evidence/found/opaque-layer-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/8f2caecf97f456526c38cc7f3df25b5b1368a6a4/docs/media/found/found-opaque-layer.png" width="100%" alt="a Dockerfile that removes and makes /app again, the opaque whiteout in its layer, and the disk virtax makes: on main it has old.conf and sub/older.conf too; with the mend only new.conf">

With the mend, 75 of the 79 tests of `virtax-images` that ran pass. The other four are in `reach_tests` and fail here without it too, as this container has no IPv6.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/8f2caecf97f456526c38cc7f3df25b5b1368a6a4/upstream/0029-A-directory-an-image-s-layer-empties-holds-nothing-o.patch), as `git am` takes it. It merges the layers in a file of its own, `worker/images/merged.go`, as `mutate.Extract` does, and keeps to opaque whiteouts. For 3,000 made-up images with whiteouts of single files and none that is opaque, its tar was the same as `mutate.Extract`'s, byte for byte. What it leaves: a disk that was made before keeps the files that came back.
