# A layer download that is cut fails the disk for good as "no such image", where the same cut of a URL is asked again

**virtax 0.1.28**, and `main` at 31cb8ea8, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25, 0.1.26 and 0.1.27 have the same code, by reading.

### What happens

A disk is made from an image. While a layer comes from the registry, the connection closes half way. The disk fails at once, and for good, with:

```
no such image: 10.77.0.2:44967/test/image:latest: unexpected EOF
```

The image is there. Asked again, the same registry gives it whole.

I expected the registry to be asked again, with a growing pause, for as long as the disk is wanted. That is what happens when the body of a URL is cut in the same way (`a_url_whose_body_is_cut_short_of_its_length_is_busy`). `ImageError::Busy` in `worker/images/src/lib.rs` is documented as "too many requests, an error of its own, a timeout, a cut connection", and `passing` in `images.go` (line 121) also names "a connection cut or refused".

### Why

Go's HTTP client says a body that ends before its Content-Length as `io.ErrUnexpectedEOF`. `passing` (`worker/images/images.go`, line 126) does not know that error. It knows `cutShort`, and only the download of a URL wraps the error in one (line 596). A layer's download does not, so the failure is taken as one that cannot get better.

`passing` cannot simply take every `io.ErrUnexpectedEOF`: a layer whose tar stops inside a file ends in the same error, and asking again does not mend that one.

### What I ran, and what not

- A test beside your own in `served_tests.rs`: the test registry closes the connection after half of the layer, once. On `main` the answer is `NoSuchImage`. The same image then converts when asked again.
- A test beside those of `make`: the layer is cut twice, and the disk should be made after waiting. On `main` it fails at the first cut.
- A gzip layer cut half way, once, with a throwaway Go test: the same on `main`, and mended by the patch.

I ran no cluster and no real registry. The cut is a connection closed over plain HTTP/1.1.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/84e7b620de7efd6557ad0915e702ed51de1acea8/evidence/found/cut-layer-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/84e7b620de7efd6557ad0915e702ed51de1acea8/evidence/found/cut-layer-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/84e7b620de7efd6557ad0915e702ed51de1acea8/docs/media/found/found-cut-layer.png" width="100%" alt="on main the test of a cut URL passes and the two new tests of a cut layer fail with NoSuchImage, unexpected EOF; with the mend all three pass">

With the mend, 81 tests of `virtax-images` pass, against 79 on `main` without the two new ones. Four tests of `reach_tests.rs` fail here with and without it, as this container has no IPv6. Ten are ignored, as on `main`.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/84e7b620de7efd6557ad0915e702ed51de1acea8/upstream/0047-A-layer-whose-download-is-cut-is-asked-for-again-as-.patch), as `git am` takes it. The transport that asks a registry wraps each answer's body, and a read that ends in `io.ErrUnexpectedEOF` gives a `cutShort`. Only the network's own early end is marked so. Your tests of a tar that stops too early still say `NoSuchImage`.

What it leaves: a stream that HTTP/2 resets is another error, which I did not test. The layer is downloaded from its start again, as after any other pause.
