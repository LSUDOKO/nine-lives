# A server that closes the connection before it answers fails the disk for good, as "no such image" or an unreadable URL; so does a name server's SERVFAIL

**virtax 0.1.29**, and `main` at 068ff2b7, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

A disk is made from an image or a URL while the server, or a proxy before it, restarts. It takes the connection and closes it without a word. The disk then fails for good:

- from an image: `no such image: …: Get "http://…/manifests/latest": EOF`
- from a URL: `… could not be read: Get "http://…/disk.raw": EOF`

The same happens when the name server answers SERVFAIL ("server misbehaving"), its word for "I could not find out now".

I expected both to be asked again, as a refused or a reset connection is. `ImageError::Busy` is documented as "too many requests, an error of its own, a timeout, a cut connection", and `worker/bin/src/work.rs` (line 1522) says the same.

For a URL, one closed connection is enough. For an image, the registry client tries a few times by itself first, within about a second.

### Why

`passing` in `worker/images/images.go` (line 126) decides what is asked again. Its comment names "a connection cut or refused", and it knows the errors of the system, such as `ECONNRESET`. But a connection closed in order has no such error. Go's client gives a `*url.Error` around `io.EOF`, which `passing` does not know.

A SERVFAIL is a `*net.DNSError` that is temporary but not a timeout, and `passing` asks only for `Timeout()`.

### What I ran, and what not

- Three new Rust tests, against a server on the same computer that closes its first connections: a URL, a registry, and a disk made from a URL whose server closes two connections and then serves it.
- A new Go test with a small name server: SERVFAIL is to be asked again, and "no such name" is not.

I did not install a cluster, and did not meet this at a real registry.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/4e0dbc05cf016126a9fb93036dbe714b1678ad8c/evidence/found/closed-early-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/4e0dbc05cf016126a9fb93036dbe714b1678ad8c/evidence/found/closed-early-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/4e0dbc05cf016126a9fb93036dbe714b1678ad8c/docs/media/found/found-closed-early.png" width="100%" alt="on main the URL is unreadable, the image is no such image and SERVFAIL is final; with the mend the four tests pass">

With the mend, the package's other tests pass too, but for four that need IPv6. My container has none, and they fail there without the mend as well.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/4e0dbc05cf016126a9fb93036dbe714b1678ad8c/upstream/0055-A-connection-closed-with-no-answer-and-a-name-server.patch), as `git am` takes it. `passing` also says yes to an `io.EOF` inside a `*url.Error`, and to a `*net.DNSError` that is temporary.

A registry whose certificate is not trusted still fails at once, also when it closes plain http: I checked that apart from the tests.

What it leaves: a manifest that is cut in the middle of its body is a bare `unexpected EOF`, and still "no such image". #3161 is about the same cut in a layer.
