# A directory an image's layer removes comes back with its old files when a later layer makes it again: `RUN rm -rf /app`, then `COPY . /app`

**virtax 0.1.29**, and `main` at 3fc9a517, where I ran the tests. The lines are of `main`. 0.1.27 and 0.1.28 have the same code, by reading; 0.1.24 to 0.1.26 use `mutate.Extract` of go-containerregistry, which does the same, by reading.

### What happens

An image has `/app` in a base layer. A second layer removes it, and a third makes it again with other files:

```
RUN rm -rf /app
COPY . /app
```

The machine's disk then has the new files and all the old ones. With `app/old.conf` and `app/sub/older.conf` below, and only `app/new.conf` in the last layer:

```
the disk holds app/new.conf=new app/old.conf=old app/sub/older.conf=older app/sub=/ app=/ etc/kept=kept,
          not  app/new.conf=new app=/ etc/kept=kept
```

No error is said. A program that reads every file of a directory (`conf.d`, migrations, plugins) reads the ones that were removed.

It is the same when the layer between has a file in the directory's place.

And when one layer has both the whiteout `.wh.app` and a new `app/`, the result hangs on their order: with the whiteout first, the new directory is lost too, and the disk has no `app` at all; with it last, the old files stay.

I expected what the image specification says in its `layer.md`: "Whiteout files MUST only apply to resources in lower/parent layers", and "Files that are present in the same layer as a whiteout file can only be hidden by whiteout files in subsequent layers".

This is not #3023, which was about the opaque marker `.wh..wh..opq`: that one is kept to.

### Why

`merge` in `worker/images/merge.go` reads the layers from the topmost down, and keeps each name it took in `taken`, with whether it hides what is below.

- The last layer's `app/` is a directory, so `taken["app"]` is false: it hides nothing (line 121).
- The whiteout `.wh.app` of the layer below is then the name `app`, which is taken already, so it is passed over (line 108). That the directory was removed is noted nowhere.
- `app/old.conf` of the base layer is not taken, and nothing above it hides it, so it is written.

Within one layer, the whiteout sets `taken["app"]` to true at once, and that layer's own `app/` is then hidden by it.

### What I ran, and what not

Three tests beside yours in `merge_test.go`, made with your own `layerOf` and `files`: they read the tar a disk is made from. The layers are made in the test. I built no image with Docker and started no machine.

I know of no tool that writes a whiteout and the same name into one layer; the specification allows it. The first case needs only the two lines above, in two layers.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/37be525d17255b6c327e36741eebedbf0cdd55e4/evidence/found/removed-again-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/37be525d17255b6c327e36741eebedbf0cdd55e4/evidence/found/removed-again-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/37be525d17255b6c327e36741eebedbf0cdd55e4/docs/media/found/found-removed-again.png" width="100%" alt="on main the disk holds app/old.conf and app/sub/older.conf, which a layer removed; with the mend the three tests pass">

With the mend, all 41 tests of `worker/images` pass, the one that compares the tar with `mutate.Extract`'s byte for byte among them.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/37be525d17255b6c327e36741eebedbf0cdd55e4/upstream/0051-What-a-layer-removes-stays-removed-when-a-layer-abov.patch), as `git am` takes it. What a layer removes, or has as anything but a directory, is kept aside while the layer is read, as you do for opaque directories. When the layer ends, those names hide what the layers below have of them and under them.

What it leaves: a disk that was made from such an image before keeps the old files until it is made again.
