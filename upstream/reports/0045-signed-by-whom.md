# Python 3.13 and later refuse every certificate of the cluster's own CA: "Missing Authority Key Identifier"

**virtax 0.1.28**, and `main` at 13e7bffd, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25, 0.1.26 and 0.1.27 have the same code, by reading.

### What happens

A cluster that names no issuer gets a CA of its own from `virtax-install`, "so TLS works immediately for testing" (`installer/cluster.example.toml`, line 149). It signs the certificates of the hosts, the API and the console.

A Python 3.13 program that trusts this CA, and connects as Python does by default, is refused:

```
[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Missing Authority Key Identifier
```

Python 3.11 and 3.12 take the same certificate from the same server. So a program that worked stops when its Python is upgraded, though the CA is trusted and the name is right. Any `kind = "ca"` issuer has this, as they all sign in the same place.

virtax's Python SDK meets it too. When the API does not answer within a second, the SDK looks at its certificate to say why (`sdk/python/src/virtax/_async/_wire.py`, line 214), with Python's default checks. On Python 3.13 that look says "untrusted" of a good certificate. By reading, the SDK then raises `CertificateRefused`, "a certificate that is not trusted here", in place of waiting for the API. The connection itself goes through gRPC, which I did not test.

I expected a certificate that a client with the CA takes. RFC 5280, section 4.2.1.1, says that every certificate a CA signs must have this extension.

### Why

`issued` in `control/bin/src/issue.rs` (line 23) makes the certificate from rcgen's defaults, which leave the authority key identifier out, and does not turn it on. Python turned on OpenSSL's strict checks in `ssl.create_default_context()` in 3.13, and those want it.

### What I ran, and what not

- A test that has `issued` sign a certificate with a CA made the way the installer makes one, and looks for the extension.
- That certificate served by a local HTTPS server, to Python 3.12 and 3.13 that trust the CA ([the script](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/evidence/found/signed-by-whom-shake.py)). Also `openssl verify -x509_strict`.
- The SDK's own `_certificate` function on `main`, asked of such a server, on Python 3.12 and 3.13 ([script](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/evidence/found/signed-by-whom-sdk.py), [what it said](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/evidence/found/signed-by-whom-sdk.txt)).
- The tests of the control program (`--bins`), with and without the mend.

No cluster was installed, and no ingress node served the certificate.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/evidence/found/signed-by-whom-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/evidence/found/signed-by-whom-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/docs/media/found/found-signed-by-whom.png" width="100%" alt="on main the new test fails, Python 3.12 gets the page and Python 3.13 refuses the certificate: Missing Authority Key Identifier; with the mend both get the page">

With the mend, all 323 tests of the control program pass, against 322 on `main` without the new one. I did not run its tests in `control/bin/tests`.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/b7aecbaba8e99ac3f968cd47733aee8ced262ed9/upstream/0045-A-certificate-of-the-cluster-s-own-CA-says-which-key.patch), as `git am` takes it. It is one line: `params.use_authority_key_identifier_extension = true`.

What it leaves:

- A certificate already issued stays as it is until it is renewed.
- The subject of these certificates is rcgen's default, `CN = rcgen self signed cert`, though they are not self-signed. The ACME path clears it, this one does not. It breaks nothing I know of.
