# Every duration is counted in buckets made for milliseconds: the dashboards show a p95 of 4.75 s for calls that take 2 ms

**virtax 0.1.29**, and `main` at ec50929e, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same, by reading.

### What happens

The programs give every duration in seconds, and set no buckets for it. OpenTelemetry's SDK then takes its own, which are made for milliseconds: 0, 5, 10, 25, 50 and so on up to 10000. Everything that takes less than 5 s is counted in the first of them, 0 to 5 s.

So a quantile says nothing of how long things took. 100 calls of 2 ms each, and 100 of 2 s each, asked as Prometheus's `histogram_quantile` reckons it:

```
rpc.server.duration: every one took 0.002 s, its p95 is 4.750 s
rpc.server.duration: every one took 2.000 s, its p95 is 4.750 s
http.server.request.duration: every one took 0.002 s, its p95 is 4.750 s
```

The dashboards in `monitoring/dashboards` ask for such a quantile in 15 places: calls between the nodes, the console's requests, the ingress's requests and DNS answers, starts of a vmm, a machine's begin, chunks fetched and pushed, images made. As long as all of it takes less than 5 s, the p95 stays at 4.75 s: a cluster that gets a thousand times slower, from 2 ms to 2 s, draws the same line.

I expected the p95 to be near what the calls took.

### Why

The one meter provider (`program/src/telemetry/setup.rs`, line 429) has no view, and none of the histograms has boundaries of its own. The SDK's default is in `opentelemetry_sdk` 0.33.1, `src/metrics/pipeline.rs`, line 514.

OpenTelemetry's conventions give [`http.server.request.duration`](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/http/http-metrics.md#metric-httpserverrequestduration) boundaries of its own for this: 0.005 to 10.

### What I ran, and what not

A test that starts the telemetry with `telemetry::init`, as the programs do, with a small collector on loopback. It records the calls with your own `record_server_metrics` and `record_http_server_metrics`, and reads what the collector was sent.

The other duration histograms are made through the same provider, by reading; I did not record into them. I ran no cluster, no Prometheus and no Grafana: the test reckons the quantile itself.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/5cfb3f703632fa6a82451689700d4689ddd962e5/evidence/found/second-buckets-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/5cfb3f703632fa6a82451689700d4689ddd962e5/evidence/found/second-buckets-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/5cfb3f703632fa6a82451689700d4689ddd962e5/docs/media/found/found-second-buckets.png" width="100%" alt="on main calls of 2 ms and of 2 s both have a p95 of 4.750 s; with the mend they have 0.002 s and 2.425 s">

With the mend, all the other tests of `virtax-program` pass too, with all its features: 39 of its library and 3 beside it.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/5cfb3f703632fa6a82451689700d4689ddd962e5/upstream/0049-Durations-told-in-seconds-are-counted-in-buckets-for.patch), as `git am` takes it. One view in `setup.rs` gives every histogram whose unit is `s` boundaries from 1 ms to 10 minutes, 18 of them; the SDK's default has 15.

What it leaves: the boundaries are my choice, one set for a DNS answer and for a move alike. What was collected before keeps its old buckets.
