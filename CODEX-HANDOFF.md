# Nine Lives engineering handoff

Fetch main and inspect current pull requests and checks before editing. The [README](README.md) distinguishes released builds, the patched Virtax source and the two-server experiment. Check the upstream pin in [tools/release](tools/release).

Run `./try --offline` and `python3 -m unittest discover -s tests` with loopback TCP. Use the prove workflow on disposable KVM for live tests. Check [watchdog acceptance criteria](WATCHDOG.md), preserve failed attempts and compare client wait separately from monitor standstill. See [the operator reference](REFERENCE.md) for previous series and limits.
