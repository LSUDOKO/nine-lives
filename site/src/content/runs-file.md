[Watch it die](/runs) shows one file and nothing else: `site/src/data/runs.json`. The site refuses a real build while that file is marked as a sample, or while it has no run of stock virtax or none of Nine Lives.

```json
{
  "sample": false,
  "generated": "ISO date",
  "source": { "commit": "", "run_url": "", "runner": "", "virtax": "" },
  "runs": [
    {
      "id": "",
      "title": "",
      "kind": "stock or nine",
      "workload": "",
      "kills": [
        { "t_ms": 0, "target": "monitor, keeper, heir, young, crash, storage, both, group, oom or torn", "pid": 0, "standstill_ms": null, "survived": false }
      ],
      "client": [{ "t_ms": 0, "ok": true, "ms": 0 }],
      "summary": {
        "kills": 0,
        "survived": 0,
        "connections_reset": 0,
        "checksum_ok": null,
        "standstill_ms": { "p50": null, "p99": null, "max": null },
        "waited_ms": { "p50": null, "p99": null, "max": null }
      }
    }
  ]
}
```

Runs with the same `workload` are shown together. `kills` and `client` are in order of time. `standstill_ms` is `null` for a kill that the machine did not survive. The checks are in `site/src/data/runs.ts`, and a file that breaks one of them stops the build with the path of the wrong value.
