# A file with two names in an image loses its content on the machine's disk when a later layer removes or replaces one of them

**virtax 0.1.26**, and `main` at 7fe5cd00, the newest as I write, where I ran the tests. The lines are of `main`. In 0.1.25 and 0.1.26 the merge is `mutate.Extract` of go-containerregistry 0.20.2, which does the same here.

### What happens

One step of a Dockerfile makes a file with two names, and a later step changes one of them:

```
RUN mkdir /app && echo old > /app/tool && ln /app/tool /app/tool-1.0
RUN echo new > /app/tool
```

In a container the other name keeps the old file:

```
/app/tool: new
/app/tool-1.0: old
```

On the disk that virtax makes of the same layers `/app/tool-1.0` holds `new`. Nothing is said of it.

If the later step is `RUN rm /app/tool`, a container still has `/app/tool-1.0`, and virtax makes no disk of the image at all: `no such image: ... making a disk of the image failed in the image library, in words not said (*errors.errorString)`.

I expected the files that `docker run` shows.

### Why

A layer's tar holds such a file once, under the name that comes first, and each other name as a hard link to that one.

`worker/images/merge.go`: `merge` (line 41) leaves out every entry whose name a layer above has taken (line 97), and with `app/tool` go the only bytes of the file. The link `app/tool-1.0` is not taken, so it is written as it is (line 107). It then points to the file of the layer above, or to nothing, and the ext4 writer refuses a link to nothing.

### What I ran, and what not

- A test of the merge with a file and two links to it, and a layer above that removes the file or replaces it.
- Two images that Docker 29.10.2 built with BuildKit on overlay2 from the lines above. Their layers were served by the tests' own registry and turned into a disk by `convert`.

I read the disks with `debugfs`. No machine was started from one. The files of a guest service's image come through the same merge; I did not try those. The test binary ran in a network of its own with a private address, for in this container's own network the tests' registry did not answer.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/524ea5c0fd6cc3a61307acc724187efe91c8f97f/evidence/found/kept-links-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/524ea5c0fd6cc3a61307acc724187efe91c8f97f/evidence/found/kept-links-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/524ea5c0fd6cc3a61307acc724187efe91c8f97f/docs/media/found/found-kept-links.png" width="100%" alt="two Dockerfiles that change one name of a file with two: on main the other name holds the new file, or no disk is made; with the mend it holds the old file, as in a container">

With the mend, 74 of the 78 tests of `virtax-images` that ran pass. The other four are in `reach_tests` and fail here without it too, as this container has no IPv6.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/524ea5c0fd6cc3a61307acc724187efe91c8f97f/upstream/0030-A-hard-link-keeps-its-file-when-a-later-layer-takes-.patch), as `git am` takes it. The file is written under the first of its links that stay, and the other links are made to that one. For that the layer is read a second time, held to its diff id again and counted apart, so that the most an image may unpack to stays as it is. It applies to 7fe5cd00 by itself, and so does the one of my report on names written from the root; the two touch the same lines, and joined by hand the Go tests pass with both. What it leaves: a layer with such a link is read from the registry twice, and a disk that was made before keeps what it has.
