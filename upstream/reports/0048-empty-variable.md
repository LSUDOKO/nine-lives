# An OpenTelemetry variable that is set and empty stops the worker from starting, telemetry configured or not

**virtax 0.1.28**, and `main` at 31cb8ea8, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25, 0.1.26 and 0.1.27 have the same code: the file is the same.

### What happens

```
$ OTEL_EXPORTER_OTLP_ENDPOINT= virtax-worker --config node.toml
error: invalid telemetry endpoint "": endpoint cannot be empty
$ OTEL_SDK_DISABLED= virtax-worker --config node.toml
error: invalid OTEL_SDK_DISABLED: expected true or false, got ""
```

The worker exits with 1. The configuration has no `telemetry` at all. An environment file with `OTEL_EXPORTER_OTLP_ENDPOINT=`, or a template whose value is not given, is enough.

Nine variables do this: `OTEL_SDK_DISABLED`, `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_PROTOCOL`, `OTEL_TRACES_EXPORTER`, `OTEL_METRICS_EXPORTER`, `OTEL_LOGS_EXPORTER`, `OTEL_TRACES_SAMPLER`, `OTEL_TRACES_SAMPLER_ARG` and `OTEL_METRIC_EXPORT_INTERVAL`. An empty `OTEL_EXPORTER_OTLP_HEADERS` or `OTEL_RESOURCE_ATTRIBUTES` is taken as not set.

I expected that of all of them. OpenTelemetry's [specification of these variables](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/configuration/sdk-environment-variables.md#parsing-empty-value) says: "The SDK MUST interpret an empty value of an environment variable the same way as when the variable is unset."

A value that is wrong, as `ftp://collector`, is refused on purpose, and your tests say so. This is only about the empty one.

### Why

`resolve_with` (`program/src/telemetry/config.rs`, line 205) gives each variable's value to its parser as it is, and the parsers refuse `""`.

### What I ran, and what not

- A test beside your own in `program/src/telemetry/mod.rs`: each variable empty, with and without a configuration, should give the settings of one not set. On `main` nine of the eleven are refused.
- The built `virtax-worker` with a small configuration, no variable set and then two of them empty. With the mend it gets past its telemetry and ends where it does with no variable set: it asks for `--kernel`, which I did not give.

The control node, the ingress and the console call the same function, by reading. I did not start them, and I ran no cluster.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/84e7b620de7efd6557ad0915e702ed51de1acea8/evidence/found/empty-variable-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/84e7b620de7efd6557ad0915e702ed51de1acea8/evidence/found/empty-variable-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/84e7b620de7efd6557ad0915e702ed51de1acea8/docs/media/found/found-empty-variable.png" width="100%" alt="on main nine empty variables are refused and the worker exits with their errors; with the mend the test passes and the worker gets past its telemetry">

With the mend, all 38 tests of the library of `virtax-program` pass, with all its features.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/84e7b620de7efd6557ad0915e702ed51de1acea8/upstream/0048-An-empty-OpenTelemetry-variable-is-as-one-not-set.patch), as `git am` takes it. `resolve_with` takes an empty value as none, in one line, for every variable it reads.

What it leaves: a value of spaces alone is still refused.
